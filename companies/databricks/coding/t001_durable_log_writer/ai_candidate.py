"""Durable multi-threaded log writer with group commit, crash recovery and rotation.

Callers queue their records and block. One background thread writes the queued records in
batches, forces each batch to disk with a single sync, and then releases the callers.
"""
from __future__ import annotations

import contextlib
import errno
import fcntl
import io
import math
import os
import re
import struct
import threading
import zlib
from collections import deque
from collections.abc import Callable, Iterable, Iterator
from typing import BinaryIO

MAX_PAYLOAD_BYTES = 1024

# Record layout: payload length (4 bytes), CRC-32 of the payload (4 bytes), payload.
# Integers are big-endian.
_HEADER = struct.Struct(">II")

_DEFAULT_OPTIONS = {"max_batch_records": 1000, "max_batch_bytes": 4 * 1024 * 1024,
                    "linger_seconds": 0.0}


class WriterFailedError(RuntimeError):
    """Writing or syncing the log failed, so the record is not known to be durable."""


class WriterClosedError(RuntimeError):
    """push was called on a writer that is already closed."""


class CorruptLogError(RuntimeError):
    """The log is damaged in a way that a crash cannot explain."""


# ---------------------------------------------------------------- record format


def encode_record(payload: bytes) -> bytes:
    """Return the bytes that the log file stores for one payload."""
    return _HEADER.pack(len(payload), zlib.crc32(payload)) + payload


def _read_records(stream: BinaryIO) -> Iterator[bytes]:
    """Yield intact payloads from the start of the stream until the first bad record."""
    while True:
        header = stream.read(_HEADER.size)
        if len(header) < _HEADER.size:
            return
        length, checksum = _HEADER.unpack(header)
        if length > MAX_PAYLOAD_BYTES:
            return
        payload = stream.read(length)
        if len(payload) < length or zlib.crc32(payload) != checksum:
            return
        yield payload


def _stored_size(payloads: Iterable[bytes]) -> int:
    return sum(_HEADER.size + len(payload) for payload in payloads)


def scan_records(data: bytes) -> tuple[list[bytes], int]:
    """Return (payloads, valid_length) for the intact records at the start of data."""
    payloads = list(_read_records(io.BytesIO(data)))
    return payloads, _stored_size(payloads)


# ---------------------------------------------------------------- recovery


def recover_file(path: str | os.PathLike[str]) -> list[bytes]:
    """Return the intact payloads and remove everything after them from the file."""
    with open(path, "rb") as stream:
        payloads = list(_read_records(stream))
    _truncate_and_sync(path, _stored_size(payloads))
    return payloads


def _repair_tail(path: str | os.PathLike[str]) -> None:
    """Remove a torn tail while holding only one payload in memory at a time."""
    with open(path, "rb") as stream:
        size = _stored_size(_read_records(stream))
    _truncate_and_sync(path, size)


def _truncate_and_sync(path: str | os.PathLike[str], size: int) -> None:
    fd = os.open(path, os.O_RDWR)
    try:
        if os.fstat(fd).st_size != size:
            os.ftruncate(fd, size)
        _full_sync(fd)
    finally:
        os.close(fd)


# ---------------------------------------------------------------- file helpers


def _full_sync(fd: int) -> None:
    """Force the file to the device, using F_FULLFSYNC where the platform has it."""
    if hasattr(fcntl, "F_FULLFSYNC"):
        try:
            fcntl.fcntl(fd, fcntl.F_FULLFSYNC)
            return
        except OSError as error:
            if error.errno not in (errno.ENOTSUP, errno.EINVAL, errno.ENOTTY):
                raise
    os.fsync(fd)


def _sync_directory(path: str) -> None:
    """Make newly created file names in the directory durable."""
    fd = os.open(path or ".", os.O_RDONLY)
    try:
        _full_sync(fd)
    finally:
        os.close(fd)


def _write_fully(write: Callable[[int, memoryview], int], fd: int, data: bytes) -> None:
    """Call write until every byte has been accepted."""
    remaining = memoryview(data)
    while remaining:
        written = write(fd, remaining)
        if written <= 0:
            raise OSError(errno.EIO, "write made no progress")
        remaining = remaining[written:]


class _Request:
    """One blocked push call and its outcome."""

    __slots__ = ("record", "done", "error")

    def __init__(self, record: bytes) -> None:
        self.record = record
        self.done = threading.Event()
        self.error: BaseException | None = None

    def finish(self, error: BaseException | None = None) -> None:
        self.error = error
        self.done.set()


# ---------------------------------------------------------------- the writer


class DataWriter:
    """An append-only log file that many threads can share."""

    def __init__(self, path: str | os.PathLike[str], *,
                 sync: Callable[[int], None] | None = None,
                 write: Callable[[int, memoryview], int] | None = None,
                 **options: float) -> None:
        unknown = sorted(options.keys() - _DEFAULT_OPTIONS.keys())
        if unknown:
            raise TypeError(f"unknown options: {', '.join(unknown)}")
        settings = {**_DEFAULT_OPTIONS, **options}
        if settings["max_batch_records"] < 1 or settings["max_batch_bytes"] < 1:
            raise ValueError("batch limits must be at least 1")
        linger = settings["linger_seconds"]
        if not math.isfinite(linger) or linger < 0:
            raise ValueError("linger_seconds must be finite and not negative")
        self._max_records = settings["max_batch_records"]
        self._max_bytes = settings["max_batch_bytes"]
        self._linger = linger
        self._sync = sync or _full_sync
        self._write = write or os.write

        # The condition guards the queue and the state flags. File I/O runs outside of it.
        self._changed = threading.Condition()
        self._queue: deque[_Request] = deque()
        self._queued_bytes = 0
        self._closing = False
        self._error: BaseException | None = None

        self._fd = self._open(os.fspath(path))
        self._thread = threading.Thread(target=self._run, name="log-writer", daemon=True)
        self._thread.start()

    def push(self, data: bytes | bytearray | memoryview) -> None:
        """Append one record and return once it is durable."""
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError("data must be bytes, bytearray or memoryview")
        if len(data) > MAX_PAYLOAD_BYTES:
            raise ValueError(f"payload exceeds {MAX_PAYLOAD_BYTES} bytes")
        request = _Request(encode_record(bytes(data)))
        with self._changed:
            if self._error is not None:
                raise WriterFailedError("the log writer has failed") from self._error
            if self._closing:
                raise WriterClosedError("the log writer is closed")
            self._queue.append(request)
            self._queued_bytes += len(request.record)
            if len(self._queue) == 1 or self._batch_is_full():
                self._changed.notify()
        request.done.wait()
        if request.error is not None:
            raise WriterFailedError("the record may not be durable") from request.error

    def close(self) -> None:
        """Refuse new records, finish the accepted ones, and release the file."""
        with self._changed:
            self._closing = True
            self._changed.notify()
        self._thread.join()

    def __enter__(self) -> DataWriter:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def _run(self) -> None:
        """Body of the writer thread: take a batch, commit it, release its callers."""
        try:
            while batch := self._take_batch():
                try:
                    self._append(b"".join(request.record for request in batch))
                except BaseException as error:
                    self._fail(batch, error)
                    return
                for request in batch:
                    request.finish()
        finally:
            with contextlib.suppress(OSError):
                os.close(self._fd)

    def _batch_is_full(self) -> bool:
        return (len(self._queue) >= self._max_records
                or self._queued_bytes >= self._max_bytes)

    def _take_batch(self) -> list[_Request]:
        """Wait for records and take a batch in arrival order. Empty means closed."""
        with self._changed:
            self._changed.wait_for(lambda: self._queue or self._closing)
            if self._linger and not self._closing:
                self._changed.wait_for(
                    lambda: self._closing or self._batch_is_full(), timeout=self._linger)
            batch: list[_Request] = []
            size = 0
            while self._queue and len(batch) < self._max_records:
                record_size = len(self._queue[0].record)
                if batch and size + record_size > self._max_bytes:
                    break
                batch.append(self._queue.popleft())
                size += record_size
            self._queued_bytes -= size
            return batch

    def _fail(self, batch: list[_Request], error: BaseException) -> None:
        """Stop the writer permanently and report the error to the blocked callers."""
        with self._changed:
            self._error = error
        for request in batch:
            request.finish(error)

    def _open(self, path: str) -> int:
        """Open the log for appending, after repairing what an earlier crash left behind."""
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        try:
            _repair_tail(path)
            _sync_directory(os.path.dirname(path))
        except BaseException:
            os.close(fd)
            raise
        return fd

    def _append(self, data: bytes) -> None:
        _write_fully(self._write, self._fd, data)
        self._sync(self._fd)


# ---------------------------------------------------------------- rotation

_SEGMENT_NAME = re.compile(r"segment-([0-9]{8})\.log")


def _segment_path(directory: str, number: int) -> str:
    return os.path.join(directory, f"segment-{number:08d}.log")


def _segment_numbers(directory: str) -> list[int]:
    matches = (_SEGMENT_NAME.fullmatch(name) for name in os.listdir(directory))
    return sorted(int(match[1]) for match in matches if match)


class RotatingDataWriter(DataWriter):
    """A DataWriter that splits the log over files of limited size."""

    def __init__(self, directory: str | os.PathLike[str], max_segment_bytes: int, *,
                 sync: Callable[[int], None] | None = None,
                 write: Callable[[int, memoryview], int] | None = None,
                 **options: float) -> None:
        if max_segment_bytes < _HEADER.size + MAX_PAYLOAD_BYTES:
            raise ValueError("max_segment_bytes must fit one record of the largest size")
        self._max_segment_bytes = max_segment_bytes
        # A batch is written to a single segment, so it must fit into one.
        batch_bytes = options.get("max_batch_bytes", _DEFAULT_OPTIONS["max_batch_bytes"])
        options["max_batch_bytes"] = min(batch_bytes, max_segment_bytes)
        super().__init__(directory, sync=sync, write=write, **options)

    def _open(self, path: str) -> int:
        self._directory = path
        with contextlib.suppress(FileExistsError):
            os.mkdir(path)
        _sync_directory(os.path.dirname(os.path.abspath(path)))
        self._number = max(_segment_numbers(path), default=1)
        fd = super()._open(_segment_path(path, self._number))
        self._segment_bytes = os.fstat(fd).st_size
        return fd

    def _append(self, data: bytes) -> None:
        if self._segment_bytes and self._segment_bytes + len(data) > self._max_segment_bytes:
            self._rotate()
        super()._append(data)
        self._segment_bytes += len(data)

    def _rotate(self) -> None:
        """Switch to a new segment. The old one is already synced."""
        path = _segment_path(self._directory, self._number + 1)
        new_fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_APPEND, 0o644)
        old_fd, self._fd = self._fd, new_fd
        self._number += 1
        self._segment_bytes = 0
        os.close(old_fd)
        _sync_directory(self._directory)


def recover_directory(directory: str | os.PathLike[str]) -> list[bytes]:
    """Return the intact payloads of all segments and repair the newest one."""
    folder = os.fspath(directory)
    numbers = _segment_numbers(folder)
    payloads: list[bytes] = []
    for expected, number in enumerate(numbers, start=numbers[0] if numbers else 1):
        if number != expected:
            raise CorruptLogError(f"segment {expected} is missing")
        path = _segment_path(folder, number)
        if number == numbers[-1]:
            payloads += recover_file(path)
            continue
        with open(path, "rb") as stream:
            data = stream.read()
        found, valid_length = scan_records(data)
        if valid_length != len(data):
            raise CorruptLogError(f"segment {number} is damaged at byte {valid_length}")
        payloads += found
    return payloads

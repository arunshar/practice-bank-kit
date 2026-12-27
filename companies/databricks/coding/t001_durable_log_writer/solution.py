"""t001: Durable multi-threaded log writer.

Many threads call push. One background thread owns the file, writes a whole batch with
one sync, and then wakes the callers of that batch. Linux and macOS only.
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
from collections.abc import Callable, Iterator
from typing import BinaryIO

MAX_PAYLOAD_BYTES = 1024

# On-disk record: payload length (4 bytes), CRC-32 (4 bytes), payload. Integers are big-endian.
# The CRC covers the length field too, so a run of zero bytes is not a valid empty record.
_LENGTH = struct.Struct(">I")
_HEADER = struct.Struct(">II")

# The options of follow-up 1. They arrive through **options, so that the signature of the
# writer in the blank exercise does not show them before the reader has a design.
_DEFAULT_OPTIONS = {"max_batch_records": 1000, "max_batch_bytes": 4 * 1024 * 1024,
                    "linger_seconds": 0.0}


class WriterFailedError(RuntimeError):
    """The record is not known to be durable, because writing or syncing the log failed."""


class WriterClosedError(RuntimeError):
    """The writer was already closed when push was called."""


class CorruptLogError(RuntimeError):
    """The log is damaged in a place where a crash cannot have caused the damage."""


# ---------------------------------------------------------------- record format and recovery


def encode_record(payload: bytes) -> bytes:
    """Return the exact bytes that the log file holds for one payload."""
    length = _LENGTH.pack(len(payload))
    checksum = zlib.crc32(payload, zlib.crc32(length))
    return length + _LENGTH.pack(checksum) + payload


def _valid_payloads(stream: BinaryIO) -> Iterator[bytes]:
    """Yield payloads from the start of the stream and stop at the first bad record."""
    while True:
        header = stream.read(_HEADER.size)
        if len(header) < _HEADER.size:
            return
        length, checksum = _HEADER.unpack(header)
        if length > MAX_PAYLOAD_BYTES:  # a garbage length must not drive a huge read
            return
        payload = stream.read(length)
        if len(payload) < length:
            return
        if zlib.crc32(payload, zlib.crc32(header[:_LENGTH.size])) != checksum:
            return
        yield payload


def scan_records(data: bytes) -> tuple[list[bytes], int]:
    """Return (payloads, valid_length) for the intact records at the start of data."""
    payloads = list(_valid_payloads(io.BytesIO(data)))
    return payloads, sum(_HEADER.size + len(payload) for payload in payloads)


def recover_file(path: str | os.PathLike[str]) -> list[bytes]:
    """Return the intact payloads of the file, and cut everything after them from the file."""
    with open(path, "rb") as stream:
        payloads = list(_valid_payloads(stream))
    _cut_and_sync(path, sum(_HEADER.size + len(payload) for payload in payloads))
    return payloads


def _repair(path: str | os.PathLike[str]) -> int:
    """Cut a torn tail without keeping the payloads in memory. Return the new file size."""
    with open(path, "rb") as stream:
        size = sum(_HEADER.size + len(payload) for payload in _valid_payloads(stream))
    _cut_and_sync(path, size)
    return size


def _cut_and_sync(path: str | os.PathLike[str], size: int) -> None:
    fd = os.open(path, os.O_RDWR)
    try:
        if os.fstat(fd).st_size != size:
            os.ftruncate(fd, size)
        # Sync even without a cut. The records we just read may exist only in the page cache.
        _full_sync(fd)
    finally:
        os.close(fd)


# ---------------------------------------------------------------- small file helpers


def _full_sync(fd: int) -> None:
    """Force the file to the device. Plain fsync on macOS can stop at the drive's own cache."""
    if hasattr(fcntl, "F_FULLFSYNC"):
        try:
            fcntl.fcntl(fd, fcntl.F_FULLFSYNC)
            return
        except OSError as error:
            # Fall back only when the file system lacks the call. A real I/O error must surface.
            if error.errno not in (errno.ENOTSUP, errno.EINVAL, errno.ENOTTY):
                raise
    os.fsync(fd)


def _sync_folder(path: str) -> None:
    """Make a new file name durable. The name lives in the folder and not in the file."""
    fd = os.open(path or ".", os.O_RDONLY)
    try:
        _full_sync(fd)
    finally:
        os.close(fd)


def _write_all(write: Callable[[int, memoryview], int], fd: int, data: bytes) -> None:
    """Repeat the raw write, because one call may accept only part of the bytes."""
    rest = memoryview(data)
    while rest:
        written = write(fd, rest)
        if written <= 0:
            raise OSError(errno.EIO, "the write made no progress")
        rest = rest[written:]


class _Request:
    """One waiting push call."""

    __slots__ = ("record", "done", "error")

    def __init__(self, record: bytes) -> None:
        self.record = record
        self.done = threading.Event()
        self.error: BaseException | None = None


# ---------------------------------------------------------------- the writer


class DataWriter:
    """Base problem: a log file that many threads can append to."""

    def __init__(self, path: str | os.PathLike[str], *,
                 sync: Callable[[int], None] | None = None,
                 write: Callable[[int, memoryview], int] | None = None,
                 **options: float) -> None:
        unknown = sorted(options.keys() - _DEFAULT_OPTIONS.keys())
        if unknown:
            raise TypeError(f"unknown options: {', '.join(unknown)}")
        max_batch_records, max_batch_bytes, linger_seconds = (
            options.get(name, default) for name, default in _DEFAULT_OPTIONS.items())
        if max_batch_records < 1 or max_batch_bytes < 1:
            raise ValueError("batch limits must be at least 1")
        if not (linger_seconds >= 0 and math.isfinite(linger_seconds)):
            raise ValueError("linger_seconds must be a finite number that is not negative")
        self._max_records = max_batch_records
        self._max_bytes = max_batch_bytes
        self._linger = linger_seconds
        self._sync = sync or _full_sync
        self._write = write or os.write

        # The condition guards the four fields below it. No file call happens under this lock.
        self._changed = threading.Condition()
        self._pending: deque[_Request] = deque()
        self._pending_bytes = 0
        self._closing = False
        self._error: BaseException | None = None

        self._fd = self._open(os.fspath(path))
        # A daemon thread cannot keep the process alive when the owner forgets close. That is
        # safe, because every push that returned is already on disk.
        self._thread = threading.Thread(target=self._run, name="log-writer", daemon=True)
        self._thread.start()

    # ---- called by any thread

    def push(self, data: bytes | bytearray | memoryview) -> None:
        """Append one record. Return only after the record is durable."""
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError("data must be bytes-like")  # bytes(5) would silently give 5 zeros
        payload = bytes(data)
        if len(payload) > MAX_PAYLOAD_BYTES:
            raise ValueError(f"the payload is larger than {MAX_PAYLOAD_BYTES} bytes")
        request = _Request(encode_record(payload))  # checksum work stays outside the lock
        with self._changed:
            if self._error is not None:
                raise WriterFailedError("the log writer has stopped") from self._error
            if self._closing:
                raise WriterClosedError("the log writer is closed")
            self._pending.append(request)
            self._pending_bytes += len(request.record)
            # Only the writer thread waits here, and it needs a wake-up in just two cases: the
            # first record arrived, or a batch limit was reached.
            if len(self._pending) == 1 or self._batch_is_full():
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

    # ---- called by the writer thread only

    def _run(self) -> None:
        try:
            while batch := self._take_batch():
                try:
                    self._append(b"".join(request.record for request in batch))
                except BaseException as error:  # a waiter must never be left behind
                    self._fail(batch, error)
                    return
                for request in batch:
                    request.done.set()
        finally:
            with contextlib.suppress(OSError):  # every acknowledged byte is already synced
                os.close(self._fd)

    def _batch_is_full(self) -> bool:
        return (len(self._pending) >= self._max_records
                or self._pending_bytes >= self._max_bytes)

    def _take_batch(self) -> list[_Request]:
        """Wait for work and take a batch in arrival order. An empty list means closed."""
        with self._changed:
            self._changed.wait_for(lambda: self._pending or self._closing)
            if self._linger and not self._closing:
                self._changed.wait_for(
                    lambda: self._closing or self._batch_is_full(), timeout=self._linger)
            batch: list[_Request] = []
            size = 0
            while self._pending and len(batch) < self._max_records:
                next_size = len(self._pending[0].record)
                if batch and size + next_size > self._max_bytes:
                    break
                batch.append(self._pending.popleft())
                size += next_size
            self._pending_bytes -= size
            return batch

    def _fail(self, batch: list[_Request], error: BaseException) -> None:
        """Stop for good, and release this batch and every queued request with the error."""
        with self._changed:
            self._error = error
            waiting = batch + list(self._pending)
            self._pending.clear()
            self._pending_bytes = 0
        for request in waiting:
            request.error = error
            request.done.set()

    # ---- file handling, replaced by the rotating writer

    def _open(self, path: str) -> int:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        try:
            _repair(path)  # new records behind a torn tail would never be found again
            _sync_folder(os.path.dirname(path))
        except BaseException:
            os.close(fd)
            raise
        return fd

    def _append(self, data: bytes) -> None:
        _write_all(self._write, self._fd, data)
        self._sync(self._fd)


# ---------------------------------------------------------------- follow-up: rotation

_SEGMENT_NAME = re.compile(r"segment-([0-9]{8})\.log")


def _segment_path(directory: str, number: int) -> str:
    return os.path.join(directory, f"segment-{number:08d}.log")


def _segment_numbers(directory: str) -> list[int]:
    matches = map(_SEGMENT_NAME.fullmatch, os.listdir(directory))
    return sorted(int(match[1]) for match in matches if match)


class RotatingDataWriter(DataWriter):
    """Follow-up 5: a log that is split over several files of limited size."""

    def __init__(self, directory: str | os.PathLike[str], max_segment_bytes: int, *,
                 sync: Callable[[int], None] | None = None,
                 write: Callable[[int, memoryview], int] | None = None,
                 **options: float) -> None:
        if max_segment_bytes < _HEADER.size + MAX_PAYLOAD_BYTES:
            raise ValueError("a segment must have room for one record of the largest size")
        self._max_segment_bytes = max_segment_bytes
        # A batch never spans two files, so a batch may not be larger than one file.
        batch_bytes = options.get("max_batch_bytes", _DEFAULT_OPTIONS["max_batch_bytes"])
        options["max_batch_bytes"] = min(batch_bytes, max_segment_bytes)
        super().__init__(directory, sync=sync, write=write, **options)

    def _open(self, path: str) -> int:
        self._directory = path
        with contextlib.suppress(FileExistsError):
            os.mkdir(path)
        _sync_folder(os.path.dirname(os.path.abspath(path)))
        self._number = max(_segment_numbers(path), default=1)
        segment = _segment_path(path, self._number)
        fd = super()._open(segment)
        self._segment_bytes = os.fstat(fd).st_size
        return fd

    def _append(self, data: bytes) -> None:
        if self._segment_bytes and self._segment_bytes + len(data) > self._max_segment_bytes:
            self._start_next_segment()
        super()._append(data)
        self._segment_bytes += len(data)

    def _start_next_segment(self) -> None:
        # The old file is fully synced here, because every earlier batch ended with a sync.
        path = _segment_path(self._directory, self._number + 1)
        new_fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_APPEND, 0o644)
        old_fd, self._fd = self._fd, new_fd
        self._number += 1
        self._segment_bytes = 0
        os.close(old_fd)
        _sync_folder(self._directory)


def recover_directory(directory: str | os.PathLike[str]) -> list[bytes]:
    """Return the intact payloads of all the log files, and repair the newest file."""
    folder = os.fspath(directory)
    numbers = _segment_numbers(folder)
    payloads: list[bytes] = []
    for position, number in enumerate(numbers):
        if number != numbers[0] + position:
            raise CorruptLogError(f"segment {numbers[0] + position} is missing")
        path = _segment_path(folder, number)
        if number == numbers[-1]:
            payloads += recover_file(path)  # only the newest file can have a torn tail
            continue
        with open(path, "rb") as stream:
            data = stream.read()
        found, valid_length = scan_records(data)
        if valid_length != len(data):
            raise CorruptLogError(f"segment {number} is damaged at byte {valid_length}")
        payloads += found
    return payloads

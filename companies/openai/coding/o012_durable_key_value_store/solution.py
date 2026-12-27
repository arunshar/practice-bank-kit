"""o012: a key-value store that saves string pairs to files and reads them back exactly.

Snapshot layout, repeated for each pair:
    <key length: 4 bytes><key: UTF-8><value length: 4 bytes><value: UTF-8>

The decoder reads a length and then takes exactly that many bytes. It never searches
the content, so the content can hold any character.
"""
from __future__ import annotations

import zlib
from typing import Iterator, List, Optional, Protocol

MAX_FILE_SIZE = 1024  # bytes that one file may hold in the size-limited variants


# ------------------------------------------------------------------ what the interviewer gives
class FileSystem(Protocol):
    """A mock file system that holds one blob."""

    def save_blob(self, data: bytes) -> None: ...

    def get_blob(self) -> bytes: ...


class MultiFileSystem(Protocol):
    """A mock file system that holds named files of at most MAX_FILE_SIZE bytes each."""

    def save_blob(self, filename: str, data: bytes) -> None: ...

    def get_blob(self, filename: str) -> bytes: ...

    def list_files(self) -> List[str]: ...


class LogFile(Protocol):
    """A file that can be read whole, extended at its end, and cut to a shorter size."""

    def append(self, data: bytes) -> None: ...

    def read(self) -> bytes: ...

    def truncate(self, size: int) -> None: ...


def serialize_int(value: int) -> bytes:
    """Return the value as exactly 4 bytes."""
    if not 0 <= value < 2**32:
        raise ValueError("the integer must fit in 4 unsigned bytes")
    return value.to_bytes(4, "big")


def deserialize_int(data: bytes) -> int:
    """Return the integer that serialize_int turned into these 4 bytes."""
    if len(data) != 4:
        raise ValueError("an integer needs exactly 4 bytes")
    return int.from_bytes(data, "big")


def serialize_str(value: str) -> bytes:
    """Return the UTF-8 bytes of the string."""
    return value.encode("utf-8")  # half of a surrogate pair raises a ValueError subclass


def deserialize_str(data: bytes) -> str:
    """Return the string that these UTF-8 bytes stand for."""
    return data.decode("utf-8")  # bad UTF-8 raises a ValueError subclass


# ------------------------------------------------------------------ shared private helpers
_INT_SIZE = len(serialize_int(0))


def _take(data: bytes, position: int, size: int) -> tuple[bytes, int]:
    """Return size bytes and the next position. A bare slice would be silently short."""
    end = position + size
    if end > len(data):
        raise ValueError(f"the data is cut short at byte {position}")
    return data[position:end], end


def _read_text(data: bytes, position: int) -> tuple[str, int]:
    """Read one length and the string after it."""
    size, position = _take(data, position, _INT_SIZE)
    raw, position = _take(data, position, deserialize_int(size))
    return deserialize_str(raw), position


def _encode_pairs(pairs: dict[str, str]) -> bytes:
    parts: list[bytes] = []
    for pair in pairs.items():
        for text in pair:
            raw = serialize_str(text)
            parts += (serialize_int(len(raw)), raw)  # the length counts bytes
    return b"".join(parts)  # one join keeps the work linear


def _decode_pairs(data: bytes) -> dict[str, str]:
    pairs: dict[str, str] = {}
    position = 0
    while position < len(data):
        key, position = _read_text(data, position)
        value, position = _read_text(data, position)
        if key in pairs:
            raise ValueError("a key appears twice in the snapshot")
        pairs[key] = value
    return pairs


def _check_text(text: str) -> None:
    """Reject bad input early, so that one bad pair cannot make a later save fail."""
    if not isinstance(text, str):
        raise ValueError("keys and values must be strings")
    serialize_str(text)


# ------------------------------------------------------------------ base problem
class KVStore:
    def __init__(self, file_system: FileSystem) -> None:
        self._file_system = file_system
        self._pairs: dict[str, str] = {}

    def put(self, key: str, value: str) -> None:
        """Keep the pair in memory. A second put on the same key replaces the value."""
        _check_text(key)
        _check_text(value)
        self._pairs[key] = value

    def get(self, key: str) -> Optional[str]:
        """Return the value of the key, or None when the key is absent."""
        _check_text(key)
        return self._pairs.get(key)

    def shutdown(self) -> None:
        """Save every pair to the file system."""
        self._file_system.save_blob(_encode_pairs(self._pairs))

    def restore(self) -> None:
        """Replace the pairs in memory with the saved ones."""
        # Decode fully before the assignment, so bad data leaves the memory as it was.
        self._pairs = _decode_pairs(self._file_system.get_blob())


# ------------------------------------------------------------------ variant 1: 1 KB files
_METADATA = "_metadata"


def _pieces(blob: bytes) -> Iterator[bytes]:
    for start in range(0, len(blob), MAX_FILE_SIZE):
        yield blob[start:start + MAX_FILE_SIZE]


class KVStoreChunked(KVStore):
    """Variant 1: the same store on files of at most MAX_FILE_SIZE bytes."""

    def __init__(self, file_system: MultiFileSystem) -> None:
        self._files = file_system
        self._pairs: dict[str, str] = {}

    def shutdown(self) -> None:
        """Save every pair to the file system."""
        count = 0
        for piece in _pieces(_encode_pairs(self._pairs)):
            self._files.save_blob(f"chunk_{count}", piece)
            count += 1
        # Chunks of a longer, older save may remain. The count tells restore to ignore them.
        self._files.save_blob(_METADATA, serialize_int(count))

    def restore(self) -> None:
        """Replace the pairs in memory with the saved ones."""
        try:
            count = deserialize_int(self._files.get_blob(_METADATA))
        except FileNotFoundError:  # nothing was ever saved
            self._pairs = {}
            return
        self._pairs = _decode_pairs(self._read_chunks("chunk_", count))

    def _read_chunks(self, prefix: str, count: int) -> bytes:
        try:
            return b"".join([self._files.get_blob(f"{prefix}{i}") for i in range(count)])
        except FileNotFoundError as error:
            raise ValueError("a chunk file is missing") from error


# ------------------------------------------------------------------ variant 2: safe save
class KVStoreCrashSafe(KVStoreChunked):
    """Variant 2: a save that stops halfway leaves the previous save readable."""

    # There are two sets of chunk files. A save writes only the set that the metadata does
    # not name, and then one metadata write switches to it.
    # Metadata: <set 0 or 1><chunk count><total bytes><CRC-32 of all bytes>

    def shutdown(self) -> None:
        """Save every pair to the file system."""
        try:
            active = self._read_metadata()
        except ValueError:  # unreadable metadata names no save, so either set is free
            active = None
        target = 0 if active is None else 1 - active[0]

        blob = _encode_pairs(self._pairs)
        count = 0
        for piece in _pieces(blob):
            self._files.save_blob(f"chunk_{target}_{count}", piece)
            count += 1
        fields = (target, count, len(blob), zlib.crc32(blob))
        self._files.save_blob(_METADATA, b"".join(map(serialize_int, fields)))

    def restore(self) -> None:
        """Replace the pairs in memory with the saved ones."""
        metadata = self._read_metadata()
        if metadata is None:
            self._pairs = {}
            return
        active, count, total, checksum = metadata
        blob = self._read_chunks(f"chunk_{active}_", count)
        if len(blob) != total or zlib.crc32(blob) != checksum:
            raise ValueError("the chunk files do not match the metadata")
        self._pairs = _decode_pairs(blob)

    def _read_metadata(self) -> Optional[tuple[int, int, int, int]]:
        try:
            raw = self._files.get_blob(_METADATA)
        except FileNotFoundError:
            return None
        if len(raw) != 4 * _INT_SIZE:
            raise ValueError("the metadata has the wrong size")
        active, count, total, checksum = (
            deserialize_int(raw[i:i + _INT_SIZE]) for i in range(0, len(raw), _INT_SIZE))
        if active > 1 or count != (total + MAX_FILE_SIZE - 1) // MAX_FILE_SIZE:
            raise ValueError("the metadata is damaged")
        return active, count, total, checksum


# ------------------------------------------------------------------ variant 3: log recovery
# Record: <operation: 1 byte><key size><value size><CRC-32 of these 9 bytes>
#         <key><value><CRC-32 of key and value>
_PUT, _DELETE = b"P", b"D"
_SIZES_END = 1 + 2 * _INT_SIZE
_HEADER_SIZE = _SIZES_END + _INT_SIZE


def _encode_record(operation: bytes, key: str, value: str) -> bytes:
    raw_key, raw_value = serialize_str(key), serialize_str(value)
    header = operation + serialize_int(len(raw_key)) + serialize_int(len(raw_value))
    body = raw_key + raw_value
    return header + serialize_int(zlib.crc32(header)) + body + serialize_int(zlib.crc32(body))


class KVStoreLog:
    """Variant 3: a store that records each change in a log before it answers."""

    def __init__(self, log: LogFile) -> None:
        self._log = log
        self._pairs: dict[str, str] = {}
        self._size = 0            # bytes of the log that hold complete records
        self._append_failed = False
        self.restore()

    def put(self, key: str, value: str) -> None:
        """Set the value of the key and record the change."""
        _check_text(key)
        _check_text(value)
        self._append(_encode_record(_PUT, key, value))
        self._pairs[key] = value

    def delete(self, key: str) -> bool:
        """Return True when the key was present and is now removed, else False."""
        _check_text(key)
        if key not in self._pairs:
            return False
        self._append(_encode_record(_DELETE, key, ""))
        del self._pairs[key]
        return True

    def get(self, key: str) -> Optional[str]:
        """Return the value of the key, or None when the key is absent."""
        _check_text(key)
        return self._pairs.get(key)

    def restore(self) -> None:
        """Rebuild the pairs in memory from the log."""
        data = self._log.read()
        pairs: dict[str, str] = {}
        position = 0
        while len(data) - position >= _HEADER_SIZE:
            sizes_end = position + _SIZES_END
            body_start = position + _HEADER_SIZE
            header = data[position:sizes_end]
            # Check the sizes before using them. A damaged size could otherwise look like
            # an unfinished last record and hide every record after it.
            if zlib.crc32(header) != deserialize_int(data[sizes_end:body_start]):
                raise ValueError(f"the record header at byte {position} is damaged")
            operation = header[:1]
            key_end = body_start + deserialize_int(header[1:1 + _INT_SIZE])
            value_end = key_end + deserialize_int(header[1 + _INT_SIZE:])
            record_end = value_end + _INT_SIZE
            if record_end > len(data):
                break  # the last append stopped halfway
            body = data[body_start:value_end]
            if zlib.crc32(body) != deserialize_int(data[value_end:record_end]):
                raise ValueError(f"the record body at byte {position} is damaged")
            key = deserialize_str(data[body_start:key_end])
            if operation == _PUT:
                pairs[key] = deserialize_str(data[key_end:value_end])
            elif operation == _DELETE:
                pairs.pop(key, None)
            else:
                raise ValueError(f"unknown operation at byte {position}")
            position = record_end

        if position < len(data):
            # Remove the unfinished record, or the next append would land behind it.
            self._log.truncate(position)
        self._pairs = pairs
        self._size = position
        self._append_failed = False

    def _append(self, record: bytes) -> None:
        if self._append_failed:  # an earlier append may have left part of a record
            self._log.truncate(self._size)
            self._append_failed = False
        try:
            self._log.append(record)
        except BaseException:
            self._append_failed = True
            raise
        self._size += len(record)


# ------------------------------------------------------------------ variant 4: 1 KB log files
class SizeLimitedLog:
    """Variant 4: a LogFile made of files of at most MAX_FILE_SIZE bytes."""

    # The files log_0, log_1, ... are full except the last one. The log ends at the first
    # file that is missing or not full, because the file system cannot delete files.

    def __init__(self, file_system: MultiFileSystem) -> None:
        self._files = file_system
        self._touched = 0   # files 0 .. _touched - 1 may hold bytes
        self._size = 0
        self._last = b""    # content of file number _size // MAX_FILE_SIZE
        self.read()

    def _stored(self) -> Iterator[bytes]:
        index = 0
        while True:
            try:
                piece = self._files.get_blob(f"log_{index}")
            except FileNotFoundError:
                return
            yield piece
            if len(piece) < MAX_FILE_SIZE:
                return
            index += 1

    def read(self) -> bytes:
        """Return every byte of the log."""
        # Refresh the cached position too. After a failed append only the files know it.
        pieces = list(self._stored())
        data = b"".join(pieces)
        self._touched = len(pieces)
        self._size = len(data)
        self._last = data[len(data) - len(data) % MAX_FILE_SIZE:]
        return data

    def append(self, data: bytes) -> None:
        """Add the bytes at the end of the log."""
        # If this raises, the caller must call truncate or read before the next append.
        index = self._size // MAX_FILE_SIZE
        last = self._last
        # Write from front to back, so an interruption leaves a prefix of the new bytes.
        for piece in _pieces(last + data):
            self._touched = max(self._touched, index + 1)
            self._files.save_blob(f"log_{index}", piece)
            last = piece if len(piece) < MAX_FILE_SIZE else b""
            index += 1
        self._size += len(data)
        self._last = last

    def truncate(self, size: int) -> None:
        """Keep only the first size bytes of the log."""
        if not 0 <= size <= self._size:
            raise ValueError("the new size must lie between 0 and the current size")
        index, kept = divmod(size, MAX_FILE_SIZE)
        # Empty the later files from back to front, so the log stays one unbroken prefix.
        for later in range(self._touched - 1, index, -1):
            self._files.save_blob(f"log_{later}", b"")
        # A failed first write may have left no file here, so read it only when it holds bytes.
        last = self._files.get_blob(f"log_{index}")[:kept] if kept else b""
        if index < self._touched:
            self._files.save_blob(f"log_{index}", last)
        self._touched = min(self._touched, index + 1)
        self._size = size
        self._last = last

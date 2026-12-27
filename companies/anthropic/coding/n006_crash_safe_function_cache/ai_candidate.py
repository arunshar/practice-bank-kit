"""Function-result caching with least-recently-used eviction and crash recovery.

LRU             in-memory cache keyed on the function name and its arguments
DurableLRU      LRU backed by an append-only log that is replayed at startup
AccessLogLRU    durable cache that logs one {key, value} record per access
BoundedLogLRU   durable cache that compacts its log to a bounded length
simple_key      three-part key built from the function name and sorted JSON
"""

from __future__ import annotations

import json
import os
from collections import OrderedDict
from typing import Any, Callable

Key = tuple[str, str]

# Deepest container nesting that a stored result may have.
MAX_DEPTH = 100


def simple_key(func_name: str, args: tuple, kwargs: dict[str, Any]) -> tuple[str, str, str]:
    """Return the function name, the JSON of args and the key-sorted JSON of kwargs."""
    return (func_name, json.dumps(args), json.dumps(kwargs, sort_keys=True))


def _has_surrogate(text: str) -> bool:
    return any("\ud800" <= ch <= "\udfff" for ch in text)


def _encode(value: Any, canonical: bool, depth: int = 0) -> Any:
    """Convert a value to JSON-safe data in which every container carries a type tag.

    With canonical=True, dictionaries that are equal but were built in a
    different order encode identically.
    """
    containers = (list, tuple, dict, set, frozenset)
    if not canonical and depth >= MAX_DEPTH and isinstance(value, containers):
        raise TypeError("the result is nested too deeply to store")
    depth += 1
    if value is None or isinstance(value, (bool, float)):
        return value
    if isinstance(value, int):
        # Very long integers go through hex, which has no digit limit.
        return ["int", hex(value)] if value.bit_length() > 1000 else value
    if isinstance(value, str):
        if _has_surrogate(value):
            return ["str", value.encode("utf-8", "surrogatepass").hex()]
        return value
    if isinstance(value, bytes):
        return ["bytes", value.hex()]
    if isinstance(value, list):
        return ["list", *(_encode(item, canonical, depth) for item in value)]
    if isinstance(value, tuple):
        return ["tuple", *(_encode(item, canonical, depth) for item in value)]
    if isinstance(value, dict):
        pairs = [[_encode(k, canonical, depth), _encode(v, canonical, depth)] for k, v in value.items()]
        if canonical:
            pairs.sort(key=json.dumps)
        return ["dict", *pairs]
    if isinstance(value, (set, frozenset)):
        tag = "set" if isinstance(value, set) else "frozenset"
        # Set iteration order varies between processes, so sort by encoded text.
        return [tag, *sorted((_encode(item, canonical, depth) for item in value), key=json.dumps)]
    raise TypeError(f"unsupported type: {type(value).__name__}")


_CONTAINERS: dict[str, Callable] = {
    "list": list,
    "tuple": tuple,
    "set": set,
    "frozenset": frozenset,
}


def _decode(data: Any) -> Any:
    """Invert _encode. Malformed data raises ValueError or TypeError."""
    if isinstance(data, dict):
        raise ValueError("unexpected JSON object")
    if not isinstance(data, list):
        return data
    if not data:
        raise ValueError("missing type tag")
    tag, *items = data
    if tag == "dict":
        return {_decode(k): _decode(v) for k, v in items}
    if tag in ("int", "str", "bytes"):
        (text,) = items
        if tag == "int":
            return int(text, 16)
        raw = bytes.fromhex(text)
        return raw if tag == "bytes" else raw.decode("utf-8", "surrogatepass")
    if tag not in _CONTAINERS:
        raise ValueError(f"unknown type tag: {tag!r}")
    return _CONTAINERS[tag](_decode(item) for item in items)


class LRU:
    """In-memory cache of function results with least-recently-used eviction."""

    def __init__(self, capacity: int) -> None:
        if type(capacity) is not int or capacity < 1:
            raise ValueError("capacity must be an int of at least 1")
        self.capacity = capacity
        self._entries: OrderedDict[Key, Any] = OrderedDict()  # oldest first

    def generate_key(self, /, *args: Any, **kwargs: Any) -> str:
        """Return a deterministic, hashable key for the given arguments.

        Keyword order and dictionary order do not affect the key. Arguments of
        an unsupported type raise TypeError.
        """
        return json.dumps([_encode(args, True), _encode(kwargs, True)], separators=(",", ":"))

    def call(self, func: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Any:
        """Return func(*args, **kwargs), running func only on a cache miss."""
        name = getattr(func, "__name__", None)
        if not isinstance(name, str):
            raise TypeError("func must have a __name__")
        key = (name, self.generate_key(*args, **kwargs))

        if key in self._entries:
            self._log_hit(key)
            self._entries.move_to_end(key)
            result = self._load(self._entries[key])
        else:
            result = func(*args, **kwargs)
            stored = self._store(result)
            # Write-ahead: the record reaches the log before memory changes.
            self._log_miss(key, stored)
            self._entries[key] = stored
            self._entries.move_to_end(key)
            self._evict()
        self._after_call()
        return result

    def items(self) -> list[tuple[Any, Any]]:
        """Return (key, value) pairs, least recently used first."""
        return [(key, self._load(stored)) for key, stored in self._entries.items()]

    def __len__(self) -> int:
        return len(self._entries)

    def _evict(self) -> None:
        while len(self._entries) > self.capacity:
            self._entries.popitem(last=False)

    # Extension points for the durable subclasses.
    def _store(self, value: Any) -> Any:
        return value

    def _load(self, stored: Any) -> Any:
        return stored

    def _log_miss(self, key: Key, stored: Any) -> None:
        pass

    def _log_hit(self, key: Key) -> None:
        pass

    def _after_call(self) -> None:
        pass


def _fsync_directory(path: str) -> None:
    """Flush the directory entry of path, so that a new file name is durable."""
    fd = os.open(os.path.dirname(os.path.abspath(path)), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _to_line(record: dict[str, Any]) -> bytes:
    """Serialize one record. JSON escapes newlines, so b"\\n" only ends records."""
    return json.dumps(record, separators=(",", ":")).encode("ascii") + b"\n"


class DurableLRU(LRU):
    """LRU cache that logs every access and rebuilds itself from the log.

    A miss appends a "set" record and a hit appends a "touch" record. With
    sync=True each record is fsynced before call returns.
    """

    def __init__(self, capacity: int, file_path: str | os.PathLike[str], sync: bool = True) -> None:
        super().__init__(capacity)
        self.file_path = os.fspath(file_path)
        self.sync = sync
        self._record_count = 0
        self._recover()

    # Entries are held encoded, so callers never share mutable state with the cache.
    def _store(self, value: Any) -> Any:
        return _encode(value, False)

    def _load(self, stored: Any) -> Any:
        return _decode(stored)

    def _log_miss(self, key: Key, stored: Any) -> None:
        self._append({"op": "set", "key": list(key), "value": stored})

    def _log_hit(self, key: Key) -> None:
        self._append({"op": "touch", "key": list(key)})

    def _append(self, record: dict[str, Any]) -> None:
        """Append one record, rolling the file back if the write or sync fails."""
        line = _to_line(record)
        with open(self.file_path, "ab", buffering=0) as log:
            start = log.seek(0, os.SEEK_END)
            try:
                if log.write(line) != len(line):
                    raise OSError("short write")
                if self.sync:
                    os.fsync(log.fileno())
                    if start == 0:
                        _fsync_directory(self.file_path)
            except BaseException:
                log.truncate(start)
                raise
        self._record_count += 1

    def _recover(self) -> None:
        """Replay the log in order, ignoring a final record that a crash cut short."""
        if not os.path.exists(self.file_path):
            return
        with open(self.file_path, "rb") as log:
            for number, line in enumerate(log, start=1):
                try:
                    if not line.endswith(b"\n"):
                        raise ValueError("incomplete record")
                    self._replay(json.loads(line.decode("ascii")))
                except (ValueError, TypeError, KeyError) as error:
                    if log.read(1):
                        raise ValueError(f"corrupt record on line {number}") from error
                    break
                self._record_count += 1
        self._evict()

    def _replay(self, record: Any) -> None:
        """Apply one log record to memory."""
        name, text = record["key"]
        if not (isinstance(name, str) and isinstance(text, str)):
            raise ValueError("malformed key")
        key = (name, text)
        if record["op"] == "set":
            _decode(record["value"])  # validate before accepting the record
            self._entries[key] = record["value"]
        elif record["op"] == "touch":
            self._entries.move_to_end(key)
        else:
            raise ValueError("unknown operation")


class AccessLogLRU(DurableLRU):
    """Durable cache whose log holds one {"key", "value"} record per access."""

    def _log_miss(self, key: Key, stored: Any) -> None:
        self._append({"key": list(key), "value": stored})

    def _log_hit(self, key: Key) -> None:
        self._log_miss(key, self._entries[key])

    def _replay(self, record: Any) -> None:
        super()._replay({"op": "set", "key": record["key"], "value": record["value"]})


class BoundedLogLRU(DurableLRU):
    """Durable cache whose log never holds more than max_records lines after a call."""

    def __init__(self, capacity: int, file_path: str | os.PathLike[str],
                 max_records: int, sync: bool = True) -> None:
        if type(max_records) is not int or (type(capacity) is int and max_records < 2 * capacity):
            raise ValueError("max_records must be an int of at least 2 * capacity")
        super().__init__(capacity, file_path, sync)
        self.max_records = max_records
        self._compact_if_needed()

    def _after_call(self) -> None:
        self._compact_if_needed()

    def _compact_if_needed(self) -> None:
        """Atomically replace an overlong log with one "set" record per entry."""
        if self._record_count <= self.max_records:
            return
        temp_path = self.file_path + ".tmp"
        with open(temp_path, "wb") as temp:
            for key, stored in self._entries.items():
                temp.write(_to_line({"op": "set", "key": list(key), "value": stored}))
            temp.flush()
            if self.sync:
                os.fsync(temp.fileno())
        os.replace(temp_path, self.file_path)
        self._record_count = len(self._entries)
        if self.sync:
            _fsync_directory(self.file_path)

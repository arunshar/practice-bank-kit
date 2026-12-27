"""n006: a function cache with a correct key that survives a crash.

LRU             Part 1. It lives in memory only.
DurableLRU      Part 2. It recovers its contents and their order from a file.
AccessLogLRU    Variant. Every access writes one {key, value} record.
BoundedLogLRU   Variant. The file never holds more than a set number of records.
simple_key      The three-part key of one reported starter version.
"""

from __future__ import annotations

import json
import os
from collections import OrderedDict
from typing import Any, Callable

Key = tuple[str, str]

# A stored result may nest containers this deep. Reading one back takes more
# Python stack than writing it, so an unlimited result could be saved and then
# never loaded again.
MAX_DEPTH = 100


def simple_key(func_name: str, args: tuple, kwargs: dict[str, Any]) -> tuple[str, str, str]:
    """Return (func_name, JSON text of args, JSON text of kwargs).

    Two calls that differ only in the order of their keyword arguments return
    equal tuples. Values that JSON cannot write raise TypeError.
    """
    return (func_name, json.dumps(args), json.dumps(kwargs, sort_keys=True))


# --------------------------------------------------------------------------
# One private codec serves both the keys and the stored values.
# Every container becomes a list that starts with its type name, and every
# ordinary scalar stays as it is. A tuple and a list therefore stay different, and so
# do the dictionary keys 1 and "1".
# --------------------------------------------------------------------------

def _to_plain(value: Any, for_key: bool, depth: int = 0) -> Any:
    """Turn value into tagged JSON data. for_key also ignores dict order."""
    kind = type(value)
    if not for_key and depth >= MAX_DEPTH and kind in (list, tuple, dict, set, frozenset):
        raise TypeError("the result is nested too deeply to store")
    depth += 1
    if kind is int and value.bit_length() > 1000:
        return ["int", hex(value)]  # Python limits the length of decimal text
    if kind is str and any("\ud800" <= ch <= "\udfff" for ch in value):
        # JSON writes two lone surrogates like the one character they could
        # form, so such a string needs a form of its own.
        return ["str", value.encode("utf-8", "surrogatepass").hex()]
    if value is None or kind in (bool, int, float, str):
        return value
    if kind in (list, tuple):
        return [kind.__name__] + [_to_plain(item, for_key, depth) for item in value]
    if kind is dict:
        pairs = [[_to_plain(k, for_key, depth), _to_plain(v, for_key, depth)] for k, v in value.items()]
        if for_key:
            pairs.sort(key=json.dumps)  # whole pair, so NaN keys cannot tie
        return ["dict"] + pairs
    if kind in (set, frozenset):
        # Set order can change between two runs, so sort by the written text.
        # Inner dictionaries cannot occur here, because they are not hashable.
        return [kind.__name__] + sorted((_to_plain(x, for_key, depth) for x in value), key=json.dumps)
    if kind is bytes:
        return ["bytes", value.hex()]
    raise TypeError(f"cannot store a value of type {kind.__name__}")


def _from_plain(plain: Any) -> Any:
    """Undo _to_plain. Raise ValueError or TypeError on data it never writes."""
    if isinstance(plain, dict):
        raise ValueError("unexpected JSON object")
    if not isinstance(plain, list):
        return plain
    if not plain:
        raise ValueError("container without a type name")
    tag, items = plain[0], plain[1:]
    if tag in ("bytes", "str", "int"):
        (text,) = items
        if tag == "int":
            return int(text, 16)
        raw = bytes.fromhex(text)
        return raw if tag == "bytes" else raw.decode("utf-8", "surrogatepass")
    if tag == "dict":
        return {_from_plain(k): _from_plain(v) for k, v in items}
    makers: dict[str, Callable] = {"list": list, "tuple": tuple, "set": set, "frozenset": frozenset}
    if tag not in makers:
        raise ValueError(f"unknown type name {tag!r}")
    return makers[tag](_from_plain(item) for item in items)


# --------------------------------------------------------------------------
# Part 1
# --------------------------------------------------------------------------

class LRU:
    """Remember the results of function calls, up to `capacity` of them.

    When a new result does not fit, the one whose last use is oldest goes.
    Raise ValueError unless capacity is an int of at least 1.
    """

    def __init__(self, capacity: int) -> None:
        if type(capacity) is not int or capacity < 1:
            raise ValueError("capacity must be an int of at least 1")
        self.capacity = capacity
        self._entries: OrderedDict[Key, Any] = OrderedDict()  # oldest first

    # The slash lets a cached function have parameters named self or func.
    def generate_key(self, /, *args: Any, **kwargs: Any) -> str:
        """Return a hashable key for these arguments.

        The same arguments give the same key in every run of the program,
        whatever the order of the keyword arguments. Arguments that differ in
        value or in type give different keys. Supported types are None, bool,
        int, float, str, bytes, list, tuple, dict, set and frozenset, nested in
        any way. Any other type raises TypeError.
        """
        plain = [_to_plain(args, True), _to_plain(kwargs, True)]
        return json.dumps(plain, separators=(",", ":"))

    def call(self, func: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Any:
        """Return func(*args, **kwargs), running func only when needed.

        Functions are told apart by __name__. A callable without a __name__
        raises TypeError. When func raises, nothing is remembered.
        """
        name = getattr(func, "__name__", None)
        if not isinstance(name, str):
            raise TypeError("the callable needs a __name__")
        key = (name, self.generate_key(*args, **kwargs))

        if key in self._entries:  # a cached None is still a hit
            self._save_hit(key)
            self._entries.move_to_end(key)
            self._after_access()
            return self._unpack(self._entries[key])

        value = func(*args, **kwargs)
        stored = self._pack(value)
        self._save_set(key, stored)  # disk first, so a failed write changes nothing
        self._entries[key] = stored
        self._entries.move_to_end(key)
        self._trim()
        self._after_access()
        return value

    def items(self) -> list[tuple[Any, Any]]:
        """Return (key, value) pairs, least recently used first.

        This is not a use of any entry.
        """
        return [(key, self._unpack(stored)) for key, stored in self._entries.items()]

    def __len__(self) -> int:
        """Return the number of remembered results."""
        return len(self._entries)

    def _trim(self) -> None:
        while len(self._entries) > self.capacity:
            self._entries.popitem(last=False)

    # Hooks that the durable classes replace.
    def _pack(self, value: Any) -> Any:
        return value

    def _unpack(self, stored: Any) -> Any:
        return stored

    def _save_set(self, key: Key, stored: Any) -> None:
        pass

    def _save_hit(self, key: Key) -> None:
        pass

    def _after_access(self) -> None:
        pass


# --------------------------------------------------------------------------
# Part 2
# --------------------------------------------------------------------------

def _sync_folder(path: str) -> None:
    """Make a new or renamed file name itself durable (POSIX)."""
    fd = os.open(os.path.dirname(os.path.abspath(path)), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _to_line(record: dict[str, Any]) -> bytes:
    # JSON escapes a newline inside a string, so the only raw newline byte is
    # the one that ends the record.
    return json.dumps(record, separators=(",", ":")).encode("ascii") + b"\n"


class DurableLRU(LRU):
    """An LRU whose contents and order of use come back from file_path.

    Creating a second object on the same file, after the first one stopped at
    any moment, gives the same items() in the same order. With sync=True each
    access also passes os.fsync before call returns.

    An incomplete or unreadable last record is dropped. An unreadable record
    anywhere else raises ValueError. Results must use the types that
    generate_key supports, nested at most MAX_DEPTH containers deep, and any
    other result raises TypeError.
    """

    def __init__(self, capacity: int, file_path: str | os.PathLike[str], sync: bool = True) -> None:
        super().__init__(capacity)
        self.file_path = os.fspath(file_path)
        self.sync = sync
        self._record_count = 0
        self._recover()

    # Memory holds a private tagged copy. A caller who changes a returned list
    # therefore cannot make memory differ from the file.
    def _pack(self, value: Any) -> Any:
        return _to_plain(value, False)

    def _unpack(self, stored: Any) -> Any:
        return _from_plain(stored)

    def _save_set(self, key: Key, stored: Any) -> None:
        self._append({"op": "set", "key": list(key), "value": stored})

    def _save_hit(self, key: Key) -> None:
        self._append({"op": "touch", "key": list(key)})  # the value is known already

    def _append(self, record: dict[str, Any]) -> None:
        line = _to_line(record)
        with open(self.file_path, "ab", buffering=0) as log:
            start = log.seek(0, os.SEEK_END)
            try:
                if log.write(line) != len(line):
                    raise OSError("short write")
                if self.sync:
                    os.fsync(log.fileno())
                    if start == 0:
                        _sync_folder(self.file_path)
            except BaseException:
                # Remove the partial record, or the next one would be glued to it.
                log.truncate(start)
                raise
        self._record_count += 1

    def _recover(self) -> None:
        if not os.path.exists(self.file_path):
            return
        good_end = 0
        with open(self.file_path, "rb") as log:
            for line in log:  # binary files split at b"\n" only
                try:
                    if not line.endswith(b"\n"):
                        raise ValueError("the record has no end")
                    self._replay(json.loads(line.decode("ascii")))
                except (ValueError, TypeError, KeyError) as error:
                    if log.read(1):
                        raise ValueError(f"damaged record at byte {good_end}") from error
                    break  # a crash cut the last write short
                good_end += len(line)
                self._record_count += 1
        if good_end < os.path.getsize(self.file_path):
            # Cut the bad tail off now, or the next append would extend it.
            with open(self.file_path, "r+b") as log:
                log.truncate(good_end)
                if self.sync:
                    os.fsync(log.fileno())
        # Trim once at the end. This is right even if the capacity has changed.
        self._trim()

    def _replay(self, record: Any) -> None:
        name, text = record["key"]
        if not (isinstance(name, str) and isinstance(text, str)):
            raise ValueError("bad key")
        key = (name, text)  # JSON gave a list, and a list is not hashable
        if record["op"] == "set":
            _from_plain(record["value"])  # raises on damaged data
            self._entries[key] = record["value"]
        elif record["op"] != "touch":
            raise ValueError("unknown record")
        # Assignment to an existing key keeps its old place, so move it. This
        # raises KeyError for a touch of a key that was never set.
        self._entries.move_to_end(key)


class AccessLogLRU(DurableLRU):
    """A DurableLRU whose file gets one line per access, on hits and misses.

    Each line is a JSON object with exactly the fields "key" and "value".
    """

    def _save_set(self, key: Key, stored: Any) -> None:
        self._append({"key": list(key), "value": stored})

    def _save_hit(self, key: Key) -> None:
        self._save_set(key, self._entries[key])

    def _replay(self, record: Any) -> None:
        super()._replay({"op": "set", "key": record["key"], "value": record["value"]})


class BoundedLogLRU(DurableLRU):
    """A DurableLRU whose file holds at most max_records lines after each call.

    Raise ValueError unless max_records is an int of at least 2 * capacity.
    """

    def __init__(self, capacity: int, file_path: str | os.PathLike[str],
                 max_records: int, sync: bool = True) -> None:
        # Check before recovery, so that a rejected call leaves the file alone.
        if type(max_records) is not int or (type(capacity) is int and max_records < 2 * capacity):
            raise ValueError("max_records must be an int of at least 2 * capacity")
        super().__init__(capacity, file_path, sync)
        self.max_records = max_records
        self._compact_if_long()

    def _after_access(self) -> None:
        self._compact_if_long()

    def _compact_if_long(self) -> None:
        if self._record_count <= self.max_records:
            return
        # Write the new file beside the old one, then swap the names in one
        # step. A crash leaves either the full old file or the full new file.
        temp_path = self.file_path + ".tmp"
        with open(temp_path, "wb") as temp:
            for key, stored in self._entries.items():  # oldest first keeps the order
                temp.write(_to_line({"op": "set", "key": list(key), "value": stored}))
            temp.flush()
            if self.sync:
                os.fsync(temp.fileno())
        os.replace(temp_path, self.file_path)
        self._record_count = len(self._entries)
        if self.sync:
            _sync_folder(self.file_path)

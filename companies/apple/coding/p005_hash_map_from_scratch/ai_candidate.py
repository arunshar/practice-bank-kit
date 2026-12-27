"""Hash maps built from scratch, without dict or set.

MyHashMap uses separate chaining and doubles its table when the load passes 0.75.
SteadyHashMap spreads each resize over later calls to bound the delay of any one call.
FlatHashMap uses open addressing with linear probing and tombstones.
MyIntMap is the fixed integer version. All operations take O(1) time on average.
"""
from __future__ import annotations

from typing import Generic, Hashable, Iterator, Optional, TypeVar

K = TypeVar("K", bound=Hashable)
V = TypeVar("V")

DEFAULT_CAPACITY = 16
MAX_MOVED_PER_CALL = 4
MAX_INT_KEY = 1_000_000

_HASH_MASK = 0xFFFFFFFFFFFFFFFF


def _validate_capacity(capacity: int) -> None:
    if type(capacity) is not int or capacity <= 0 or capacity & (capacity - 1) != 0:
        raise ValueError("capacity must be a positive power of two")


def _spread(hash_value: int, capacity: int) -> int:
    """Fold the high bits of the hash into the low bits and mask to the table size."""
    h = hash_value & _HASH_MASK
    h ^= h >> 16
    return h & (capacity - 1)


def bucket_index(hash_value: int, capacity: int) -> int:
    """Return the table position, from 0 to capacity - 1, for a hash value."""
    _validate_capacity(capacity)
    return _spread(hash_value, capacity)


class _Entry(Generic[K, V]):
    """A node in a bucket's linked list."""

    __slots__ = ("key", "value", "hash", "next")

    def __init__(self, key: K, value: V, hash_value: int) -> None:
        self.key = key
        self.value = value
        self.hash = hash_value
        self.next: Optional[_Entry[K, V]] = None

    def matches(self, key: object, hash_value: int) -> bool:
        return self.hash == hash_value and (self.key is key or self.key == key)


class _Buckets(Generic[K, V]):
    """A fixed-length array of linked lists."""

    __slots__ = ("heads",)

    def __init__(self, capacity: int) -> None:
        self.heads: list[Optional[_Entry[K, V]]] = [None] * capacity

    def __len__(self) -> int:
        return len(self.heads)

    def find(self, key: object, hash_value: int) -> Optional[_Entry[K, V]]:
        entry = self.heads[_spread(hash_value, len(self.heads))]
        while entry is not None and not entry.matches(key, hash_value):
            entry = entry.next
        return entry

    def insert(self, entry: _Entry[K, V]) -> None:
        """Link an entry whose key is not in the table yet."""
        index = _spread(entry.hash, len(self.heads))
        entry.next = self.heads[index]
        self.heads[index] = entry

    def delete(self, key: object, hash_value: int) -> bool:
        """Unlink the key and return whether it was present."""
        index = _spread(hash_value, len(self.heads))
        previous: Optional[_Entry[K, V]] = None
        entry = self.heads[index]
        while entry is not None:
            if entry.matches(key, hash_value):
                if previous is None:
                    self.heads[index] = entry.next
                else:
                    previous.next = entry.next
                return True
            previous, entry = entry, entry.next
        return False

    def drain(self, index: int) -> Iterator[_Entry[K, V]]:
        """Empty one bucket and yield the entries it held."""
        entry = self.heads[index]
        self.heads[index] = None
        while entry is not None:
            following = entry.next
            yield entry
            entry = following


class MyHashMap(Generic[K, V]):
    """A generic key-value map with separate chaining."""

    def __init__(self, capacity: int = DEFAULT_CAPACITY) -> None:
        _validate_capacity(capacity)
        self._buckets: _Buckets[K, V] = _Buckets(capacity)
        self._size = 0

    def put(self, key: K, value: V) -> None:
        """Store the pair, or replace the value when the key is present."""
        h = hash(key)
        entry = self._buckets.find(key, h)
        if entry is not None:
            entry.value = value
            return
        self._buckets.insert(_Entry(key, value, h))
        self._size += 1
        if self._size * 4 > len(self._buckets) * 3:
            self._resize()

    def get(self, key: K) -> Optional[V]:
        """Return the stored value, or None when the key is absent."""
        entry = self._buckets.find(key, hash(key))
        return entry.value if entry is not None else None

    def remove(self, key: K) -> None:
        """Delete the key if it is present."""
        if self._buckets.delete(key, hash(key)):
            self._size -= 1

    def contains_key(self, key: K) -> bool:
        """Return whether the key is present, even when its value is None."""
        return self._buckets.find(key, hash(key)) is not None

    def size(self) -> int:
        """Return the number of keys."""
        return self._size

    def capacity(self) -> int:
        """Return the current table length."""
        return len(self._buckets)

    def _resize(self) -> None:
        old = self._buckets
        self._buckets = _Buckets(2 * len(old))
        for index in range(len(old)):
            for entry in old.drain(index):
                self._buckets.insert(entry)


class SteadyHashMap(Generic[K, V]):
    """A chained map that resizes incrementally.

    During a resize the old and new tables are both live. New keys go into the
    new table, and each put or remove carries part of the old table across.
    """

    def __init__(self, capacity: int = DEFAULT_CAPACITY) -> None:
        _validate_capacity(capacity)
        self._new: _Buckets[K, V] = _Buckets(capacity)
        self._old: Optional[_Buckets[K, V]] = None
        self._next_bucket = 0
        self._size = 0
        self._last_moved = 0

    def put(self, key: K, value: V) -> None:
        """Store the pair, or replace the value when the key is present."""
        h = hash(key)
        self._advance_resize()
        entry = self._find(key, h)
        if entry is not None:
            entry.value = value
            return
        self._new.insert(_Entry(key, value, h))
        self._size += 1
        if self._old is None and self._size * 4 > len(self._new) * 3:
            self._old = self._new
            self._new = _Buckets(2 * len(self._old))
            self._next_bucket = 0

    def get(self, key: K) -> Optional[V]:
        """Return the stored value, or None when the key is absent."""
        entry = self._find(key, hash(key))
        return entry.value if entry is not None else None

    def remove(self, key: K) -> None:
        """Delete the key if it is present in either table."""
        h = hash(key)
        self._advance_resize()
        removed = self._new.delete(key, h)
        if not removed and self._old is not None:
            removed = self._old.delete(key, h)
        if removed:
            self._size -= 1

    def contains_key(self, key: K) -> bool:
        """Return whether the key is present, even when its value is None."""
        return self._find(key, hash(key)) is not None

    def size(self) -> int:
        """Return the number of keys."""
        return self._size

    def capacity(self) -> int:
        """Return the length of the newest table."""
        return len(self._new)

    def last_moved(self) -> int:
        """Return the number of entries that the latest put or remove moved."""
        return self._last_moved

    def _find(self, key: K, h: int) -> Optional[_Entry[K, V]]:
        entry = self._new.find(key, h)
        if entry is None and self._old is not None:
            entry = self._old.find(key, h)
        return entry

    def _advance_resize(self) -> None:
        self._last_moved = 0
        if self._old is None:
            return
        for _ in range(MAX_MOVED_PER_CALL):
            for entry in self._old.drain(self._next_bucket):
                self._new.insert(entry)
                self._last_moved += 1
            self._next_bucket += 1
            if self._next_bucket == len(self._old):
                self._old = None
                return


_EMPTY = object()
_DELETED = object()


class FlatHashMap(Generic[K, V]):
    """A map that keeps every entry in flat arrays, with linear probing."""

    def __init__(self, capacity: int = DEFAULT_CAPACITY) -> None:
        _validate_capacity(capacity)
        self._allocate(capacity)

    def _allocate(self, capacity: int) -> None:
        self._keys: list[object] = [_EMPTY] * capacity
        self._values: list[Optional[V]] = [None] * capacity
        self._hashes: list[int] = [0] * capacity
        self._size = 0
        self._occupied = 0  # live entries plus tombstones

    def put(self, key: K, value: V) -> None:
        """Store the pair, or replace the value when the key is present."""
        h = hash(key)
        mask = len(self._keys) - 1
        i = _spread(h, len(self._keys))
        while self._keys[i] is not _EMPTY:
            if self._keys[i] is _DELETED:
                self._store(i, key, value, h)
                return
            if self._matches(i, key, h):
                self._values[i] = value
                return
            i = (i + 1) & mask
        if 2 * (self._occupied + 1) > len(self._keys):
            self._rehash()
            i = self._first_empty(h)
        self._store(i, key, value, h)
        self._occupied += 1

    def get(self, key: K) -> Optional[V]:
        """Return the stored value, or None when the key is absent."""
        i = self._slot_of(key, hash(key))
        return self._values[i] if i >= 0 else None

    def remove(self, key: K) -> None:
        """Replace the key with a tombstone so that later probes keep going."""
        i = self._slot_of(key, hash(key))
        if i >= 0:
            self._keys[i] = _DELETED
            self._values[i] = None
            self._size -= 1

    def contains_key(self, key: K) -> bool:
        """Return whether the key is present, even when its value is None."""
        return self._slot_of(key, hash(key)) >= 0

    def size(self) -> int:
        """Return the number of keys."""
        return self._size

    def capacity(self) -> int:
        """Return the current table length."""
        return len(self._keys)

    def _matches(self, i: int, key: object, h: int) -> bool:
        stored = self._keys[i]
        return self._hashes[i] == h and (stored is key or stored == key)

    def _slot_of(self, key: K, h: int) -> int:
        """Return the slot that holds the key, or -1."""
        mask = len(self._keys) - 1
        i = _spread(h, len(self._keys))
        while self._keys[i] is not _EMPTY:
            if self._keys[i] is not _DELETED and self._matches(i, key, h):
                return i
            i = (i + 1) & mask
        return -1

    def _first_empty(self, h: int) -> int:
        mask = len(self._keys) - 1
        i = _spread(h, len(self._keys))
        while self._keys[i] is not _EMPTY:
            i = (i + 1) & mask
        return i

    def _store(self, i: int, key: K, value: V, h: int) -> None:
        self._keys[i] = key
        self._values[i] = value
        self._hashes[i] = h
        self._size += 1

    def _rehash(self) -> None:
        """Drop the tombstones, and double the table when live entries need room."""
        keys, values, hashes = self._keys, self._values, self._hashes
        capacity = len(keys)
        if 4 * (self._size + 1) > capacity:
            capacity *= 2
        self._allocate(capacity)
        for key, value, h in zip(keys, values, hashes):
            if key is not _EMPTY and key is not _DELETED:
                self._store(self._first_empty(h), key, value, h)
                self._occupied += 1


class MyIntMap:
    """A map from int to int, both from 0 to 1,000,000, where -1 means absent."""

    def __init__(self) -> None:
        self._map: MyHashMap[int, int] = MyHashMap()

    @staticmethod
    def _validate(number: int) -> None:
        if type(number) is not int or number < 0 or number > MAX_INT_KEY:
            raise ValueError("keys and values must be integers from 0 to 1,000,000")

    def put(self, key: int, value: int) -> None:
        """Store the pair, or replace the value when the key is present."""
        self._validate(key)
        self._validate(value)
        self._map.put(key, value)

    def get(self, key: int) -> int:
        """Return the stored value, or -1 when the key is absent."""
        self._validate(key)
        value = self._map.get(key)
        return -1 if value is None else value

    def remove(self, key: int) -> None:
        """Delete the key if it is present."""
        self._validate(key)
        self._map.remove(key)

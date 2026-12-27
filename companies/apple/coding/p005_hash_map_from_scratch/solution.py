"""p005: a key-value map written from scratch, and three variants of it.

No class here uses dict or set. Each map is meant for one thread at a time.
"""
from __future__ import annotations

from typing import Generic, Hashable, Optional, TypeVar

K = TypeVar("K", bound=Hashable)
V = TypeVar("V")

DEFAULT_CAPACITY = 16
MAX_MOVED_PER_CALL = 4  # the most stored entries one SteadyHashMap call may move
MAX_INT_KEY = 1_000_000

_WORD = (1 << 64) - 1


def _check_capacity(capacity: int) -> None:
    if type(capacity) is not int or capacity < 1 or capacity & (capacity - 1):
        raise ValueError("capacity must be a positive power of two")


def _index(hash_value: int, capacity: int) -> int:
    """Mix the high bits into the low bits, then keep the low bits."""
    h = hash_value & _WORD  # a negative hash becomes a 64-bit unsigned value
    h ^= h >> 32
    h ^= h >> 16
    return h & (capacity - 1)


def _same_key(a: object, b: object) -> bool:
    # Identity first, so that a NaN key can find itself. This matches dict.
    return a is b or a == b


def bucket_index(hash_value: int, capacity: int) -> int:
    """Return a position from 0 to capacity - 1 for hash_value."""
    _check_capacity(capacity)
    return _index(hash_value, capacity)


class _Node(Generic[K, V]):
    """One entry in a chain. The stored hash saves work on lookups and moves."""

    __slots__ = ("key", "value", "hash", "next")

    def __init__(self, key: K, value: V, hash_value: int, next_node: Optional["_Node[K, V]"]) -> None:
        self.key = key
        self.value = value
        self.hash = hash_value
        self.next = next_node


def _find(table: list, key: object, h: int) -> Optional[_Node]:
    node = table[_index(h, len(table))]
    while node is not None:
        if node.hash == h and _same_key(node.key, key):
            return node
        node = node.next
    return None


def _unlink(table: list, key: object, h: int) -> bool:
    """Remove the key from its chain and report whether it was there."""
    i = _index(h, len(table))
    previous, node = None, table[i]
    while node is not None:
        if node.hash == h and _same_key(node.key, key):
            if previous is None:
                table[i] = node.next
            else:
                previous.next = node.next
            return True
        previous, node = node, node.next
    return False


def _push(table: list, node: _Node) -> None:
    i = _index(node.hash, len(table))
    node.next = table[i]
    table[i] = node


class MyHashMap(Generic[K, V]):
    """Base problem: a generic key-value map."""

    # Separate chaining, with one full rehash when the table grows.

    def __init__(self, capacity: int = DEFAULT_CAPACITY) -> None:
        _check_capacity(capacity)
        self._table: list[Optional[_Node[K, V]]] = [None] * capacity
        self._size = 0

    def put(self, key: K, value: V) -> None:
        h = hash(key)
        node = _find(self._table, key, h)
        if node is not None:
            node.value = value
            return
        _push(self._table, _Node(key, value, h, None))
        self._size += 1
        if 4 * self._size > 3 * len(self._table):  # load above 0.75, in integers
            self._grow()

    def get(self, key: K) -> Optional[V]:
        """Return the value stored under key, or None when the key is absent."""
        node = _find(self._table, key, hash(key))
        return None if node is None else node.value

    def remove(self, key: K) -> None:
        if _unlink(self._table, key, hash(key)):
            self._size -= 1

    def contains_key(self, key: K) -> bool:
        """Return True when key is present, even when its value is None."""
        return _find(self._table, key, hash(key)) is not None

    def size(self) -> int:
        """Return the number of keys in the map."""
        return self._size

    def capacity(self) -> int:
        """Return the current length of the table."""
        return len(self._table)

    def _grow(self) -> None:
        old = self._table
        self._table = [None] * (2 * len(old))
        for node in old:
            while node is not None:
                following = node.next  # _push overwrites node.next
                _push(self._table, node)
                node = following


class SteadyHashMap(Generic[K, V]):
    """Variant 1: the same map, in which no call moves more than MAX_MOVED_PER_CALL entries."""

    # While the table grows, an old and a new table are both live. Each put or
    # remove runs at most MAX_MOVED_PER_CALL steps. A step moves one entry or
    # skips one empty old bucket. New keys go only into the new table.

    def __init__(self, capacity: int = DEFAULT_CAPACITY) -> None:
        _check_capacity(capacity)
        self._table: list[Optional[_Node[K, V]]] = [None] * capacity
        self._old: Optional[list[Optional[_Node[K, V]]]] = None
        self._cursor = 0  # every old bucket before the cursor is empty
        self._size = 0
        self._moved = 0

    def put(self, key: K, value: V) -> None:
        h = hash(key)
        self._migrate()
        node = self._lookup(key, h)
        if node is not None:
            node.value = value
            return
        _push(self._table, _Node(key, value, h, None))
        self._size += 1
        # The move ends before the next growth is due. solution.md has the proof.
        if self._old is None and 4 * self._size > 3 * len(self._table):
            self._old, self._cursor = self._table, 0
            self._table = [None] * (2 * len(self._old))

    def get(self, key: K) -> Optional[V]:
        """Return the value stored under key, or None when the key is absent."""
        node = self._lookup(key, hash(key))
        return None if node is None else node.value

    def remove(self, key: K) -> None:
        h = hash(key)
        self._migrate()
        if _unlink(self._table, key, h) or (self._old is not None and _unlink(self._old, key, h)):
            self._size -= 1

    def contains_key(self, key: K) -> bool:
        """Return True when key is present, even when its value is None."""
        return self._lookup(key, hash(key)) is not None

    def size(self) -> int:
        """Return the number of keys in the map."""
        return self._size

    def capacity(self) -> int:
        """Return the length of the newest table."""
        return len(self._table)

    def last_moved(self) -> int:
        """Return how many stored entries the latest put or remove moved."""
        return self._moved

    def _lookup(self, key: K, h: int) -> Optional[_Node[K, V]]:
        node = _find(self._table, key, h)
        if node is None and self._old is not None:
            node = _find(self._old, key, h)
        return node

    def _migrate(self) -> None:
        self._moved = 0
        if self._old is None:
            return
        for _ in range(MAX_MOVED_PER_CALL):
            node = self._old[self._cursor]
            if node is not None:
                # Take one entry, not the whole chain, so a long chain cannot break the limit.
                self._old[self._cursor] = node.next
                _push(self._table, node)
                self._moved += 1
            else:
                self._cursor += 1
                if self._cursor == len(self._old):
                    self._old = None
                    return


class _Marker:
    """A private slot state that no caller key can equal by identity."""


_EMPTY = _Marker()
_DELETED = _Marker()


class FlatHashMap(Generic[K, V]):
    """Variant 2: the same map, with every entry stored in flat arrays."""

    # Open addressing with linear probing and tombstones.

    def __init__(self, capacity: int = DEFAULT_CAPACITY) -> None:
        _check_capacity(capacity)
        self._reset(capacity)

    def _reset(self, capacity: int) -> None:
        self._keys: list[object] = [_EMPTY] * capacity
        self._values: list[Optional[V]] = [None] * capacity
        self._hashes: list[int] = [0] * capacity
        self._size = 0  # live entries
        self._used = 0  # live entries plus tombstones

    def _probe(self, key: K, h: int) -> tuple[bool, int]:
        """Return (True, slot of key) or (False, slot where key should go).

        The loop ends because at least one slot is empty at all times.
        """
        mask = len(self._keys) - 1
        i = _index(h, len(self._keys))
        reusable = -1
        while True:
            stored = self._keys[i]
            if stored is _EMPTY:
                return False, (i if reusable < 0 else reusable)
            if stored is _DELETED:
                if reusable < 0:
                    reusable = i
            elif self._hashes[i] == h and _same_key(stored, key):
                return True, i
            i = (i + 1) & mask

    def put(self, key: K, value: V) -> None:
        h = hash(key)
        found, i = self._probe(key, h)
        if found:
            self._values[i] = value
            return
        if self._keys[i] is _EMPTY:
            if 2 * (self._used + 1) > len(self._keys):  # tombstones count too
                self._rebuild()
                _, i = self._probe(key, h)
            self._used += 1
        self._write(i, key, value, h)

    def get(self, key: K) -> Optional[V]:
        """Return the value stored under key, or None when the key is absent."""
        found, i = self._probe(key, hash(key))
        return self._values[i] if found else None

    def remove(self, key: K) -> None:
        found, i = self._probe(key, hash(key))
        if found:
            self._keys[i] = _DELETED  # keep later entries of this run reachable
            self._values[i] = None
            self._size -= 1

    def contains_key(self, key: K) -> bool:
        """Return True when key is present, even when its value is None."""
        return self._probe(key, hash(key))[0]

    def size(self) -> int:
        """Return the number of keys in the map."""
        return self._size

    def capacity(self) -> int:
        """Return the current length of the table."""
        return len(self._keys)

    def _write(self, i: int, key: K, value: V, h: int) -> None:
        self._keys[i], self._values[i], self._hashes[i] = key, value, h
        self._size += 1

    def _rebuild(self) -> None:
        """Drop all tombstones. Double the table only when live entries need it."""
        keys, values, hashes = self._keys, self._values, self._hashes
        capacity = len(keys)
        if 4 * (self._size + 1) > capacity:
            capacity *= 2
        self._reset(capacity)
        mask = capacity - 1
        for key, value, h in zip(keys, values, hashes):
            if key is _EMPTY or key is _DELETED:
                continue
            i = _index(h, capacity)
            while self._keys[i] is not _EMPTY:  # keys are distinct, so skip equality
                i = (i + 1) & mask
            self._write(i, key, value, h)
            self._used += 1


class MyIntMap:
    """Variant 3: fixed int-to-int map in which -1 means absent."""

    def __init__(self) -> None:
        self._map: MyHashMap[int, int] = MyHashMap()

    @staticmethod
    def _check(number: int) -> None:
        if type(number) is not int or not 0 <= number <= MAX_INT_KEY:
            raise ValueError("keys and values must be integers from 0 to 1,000,000")

    def put(self, key: int, value: int) -> None:
        self._check(key)
        self._check(value)
        self._map.put(key, value)

    def get(self, key: int) -> int:
        """Return the value stored under key, or -1 when the key is absent."""
        self._check(key)
        value = self._map.get(key)
        return -1 if value is None else value

    def remove(self, key: int) -> None:
        self._check(key)
        self._map.remove(key)

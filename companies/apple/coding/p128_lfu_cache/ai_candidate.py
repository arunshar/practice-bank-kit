"""LFU cache with O(1) get and put.

Keys are grouped into buckets by use count. Each bucket is an OrderedDict that runs
from the least to the most recently used key, and `_min_count` names the lowest bucket.

LFUCache             get, put and len
AdjustableLFUCache   adds delete and resize
ThreadSafeLFUCache   guards every call with a lock
"""
from __future__ import annotations

import threading
from collections import OrderedDict, defaultdict
from typing import Any, Hashable


def _check_capacity(capacity: int) -> None:
    if isinstance(capacity, bool) or not isinstance(capacity, int):
        raise TypeError("capacity must be an integer")
    if capacity < 0:
        raise ValueError("capacity must not be negative")


class LFUCache:
    """A fixed-size cache that evicts the least frequently used key.

    Ties are broken by evicting the least recently used key.
    """

    def __init__(self, capacity: int) -> None:
        _check_capacity(capacity)
        self._capacity = capacity
        self._values: dict[Hashable, Any] = {}
        self._counts: dict[Hashable, int] = {}
        self._buckets: defaultdict[int, OrderedDict[Hashable, None]] = defaultdict(OrderedDict)
        self._min_count = 0

    def __len__(self) -> int:
        """Return the number of stored keys."""
        return len(self._values)

    def get(self, key: Hashable) -> Any:
        """Return the value of key and count one use, or return -1 if key is absent."""
        if key not in self._values:
            return -1
        self._touch(key)
        return self._values[key]

    def put(self, key: Hashable, value: Any) -> None:
        """Insert or update key, and count one use of it."""
        if self._capacity == 0:
            return
        if key in self._values:
            self._values[key] = value
            self._touch(key)
            return
        if len(self._values) >= self._capacity:
            self._evict()
        self._values[key] = value
        self._counts[key] = 1
        self._buckets[1][key] = None
        self._min_count = 1

    def _touch(self, key: Hashable) -> None:
        """Move key from its current bucket to the end of the next one."""
        count = self._counts[key]
        self._unlink(key, count)
        if count == self._min_count and not self._buckets.get(count):
            self._min_count = count + 1
        self._counts[key] = count + 1
        self._buckets[count + 1][key] = None

    def _unlink(self, key: Hashable, count: int) -> None:
        """Take key out of the bucket for count."""
        bucket = self._buckets[count]
        del bucket[key]

    def _evict(self) -> None:
        """Remove the least recently used key of the lowest bucket."""
        victim = next(iter(self._buckets[self._min_count]))
        self._unlink(victim, self._counts.pop(victim))
        del self._values[victim]


class AdjustableLFUCache(LFUCache):
    """An LFUCache that supports deletion and a changing capacity."""

    def delete(self, key: Hashable) -> bool:
        """Remove key and its use count. Return True if key was present."""
        value = self._values.pop(key, None)
        if value is None:
            return False
        self._unlink(key, self._counts.pop(key))
        return True

    def resize(self, capacity: int) -> None:
        """Set a new capacity and evict in the usual order until the keys fit."""
        _check_capacity(capacity)
        self._capacity = capacity
        for count in sorted(self._buckets):
            if len(self._values) <= capacity:
                break
            self._min_count = count
            bucket = self._buckets[count]
            while bucket and len(self._values) > capacity:
                self._evict()


class ThreadSafeLFUCache:
    """An LFU cache that several threads can share."""

    def __init__(self, capacity: int) -> None:
        self._cache = LFUCache(capacity)
        self._lock = threading.Lock()

    def __len__(self) -> int:
        """Return the number of stored keys."""
        with self._lock:
            return len(self._cache)

    def get(self, key: Hashable) -> Any:
        """Return the value of key and count one use, or return -1 if key is absent."""
        with self._lock:
            return self._cache.get(key)

    def put(self, key: Hashable, value: Any) -> None:
        """Insert or update key, and count one use of it."""
        with self._lock:
            self._cache.put(key, value)

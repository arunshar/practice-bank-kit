"""p128: cache that evicts the least frequently used key. Reference solution.

LFUCache             base problem
AdjustableLFUCache   follow-up: delete a key and change the capacity
ThreadSafeLFUCache   follow-up: several threads share one cache
"""
from __future__ import annotations

import threading
from typing import Any, Hashable


def _check_capacity(capacity: int) -> None:
    # bool is a subclass of int, and accepting it would hide a caller's mistake.
    if isinstance(capacity, bool) or not isinstance(capacity, int):
        raise TypeError("capacity must be an integer")
    if capacity < 0:
        raise ValueError("capacity must not be negative")


class _Node:
    """One cached entry. It sits in the bucket of its current use count."""

    __slots__ = ("key", "value", "count", "prev", "next")

    def __init__(self, key: Hashable = None, value: Any = None) -> None:
        self.key = key
        self.value = value
        self.count = 1
        self.prev: _Node = self
        self.next: _Node = self


class _Bucket:
    """All entries with the same use count, from least to most recently used.

    The list is circular around one sentinel, so no link is ever None.
    """

    __slots__ = ("_end",)

    def __init__(self) -> None:
        self._end = _Node()

    def is_empty(self) -> bool:
        return self._end.next is self._end

    def oldest(self) -> _Node:
        return self._end.next

    def append(self, node: _Node) -> None:
        last, end = self._end.prev, self._end
        last.next, node.prev = node, last
        node.next, end.prev = end, node

    @staticmethod
    def unlink(node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev


class LFUCache:
    """A cache that holds at most `capacity` entries.

    When a new key needs room, the key with the fewest uses leaves. Among keys with
    equally few uses, the one that was used longest ago leaves.
    Raises TypeError if capacity is not an integer and ValueError if it is negative.
    """

    # Invariants between public calls:
    #   1. _nodes[k].count is the number of uses of k since it was last inserted.
    #   2. _buckets[c] exists only if some key has count c.
    #   3. Whenever the cache is full, _min_count is the smallest count present.

    def __init__(self, capacity: int) -> None:
        _check_capacity(capacity)
        self._capacity = capacity
        self._nodes: dict[Hashable, _Node] = {}
        self._buckets: dict[int, _Bucket] = {}
        self._min_count = 0

    def __len__(self) -> int:
        """Return the number of stored keys."""
        return len(self._nodes)

    def get(self, key: Hashable) -> Any:
        """Return the value of key and count one use, or return -1 if key is absent."""
        node = self._nodes.get(key)
        if node is None:
            return -1
        self._record_use(node)
        return node.value

    def put(self, key: Hashable, value: Any) -> None:
        """Insert key, or replace its value. Either way, count one use of key."""
        if self._capacity == 0:
            return
        node = self._nodes.get(key)
        if node is not None:
            node.value = value
            self._record_use(node)
            return
        # Evict first. If the new key went in first, it could be its own victim.
        if len(self._nodes) == self._capacity:
            self._remove(self._buckets[self._min_count].oldest())
        node = _Node(key, value)
        self._nodes[key] = node
        self._add_to_bucket(node)
        self._min_count = 1  # No count is lower than that of a brand new key.

    def _add_to_bucket(self, node: _Node) -> None:
        bucket = self._buckets.get(node.count)
        if bucket is None:
            bucket = self._buckets[node.count] = _Bucket()
        bucket.append(node)

    def _leave_bucket(self, node: _Node) -> bool:
        """Unlink node, and return True if that emptied and dropped its bucket."""
        bucket = self._buckets[node.count]
        bucket.unlink(node)
        if not bucket.is_empty():
            return False
        # A hot key would otherwise leave one empty bucket behind per use.
        del self._buckets[node.count]
        return True

    def _record_use(self, node: _Node) -> None:
        emptied = self._leave_bucket(node)
        if emptied and node.count == self._min_count:
            self._min_count += 1  # This node itself now holds the smallest count.
        node.count += 1
        self._add_to_bucket(node)

    def _remove(self, node: _Node) -> None:
        self._leave_bucket(node)
        del self._nodes[node.key]


class AdjustableLFUCache(LFUCache):
    """An LFUCache that can also delete a key and change its capacity."""

    def delete(self, key: Hashable) -> bool:
        """Remove key and forget its uses. Return True if key was present."""
        node = self._nodes.get(key)
        if node is None:
            return False
        # _min_count may now be stale. That is safe, because the cache has a free
        # slot, and the insertion that fills the slot sets _min_count to 1.
        self._remove(node)
        return True

    def resize(self, capacity: int) -> None:
        """Set a new capacity. Evict in the usual order until the entries fit."""
        _check_capacity(capacity)
        self._capacity = capacity
        # The scan runs even when nothing is evicted. After a delete, a smaller
        # capacity can make the cache full while _min_count is still stale.
        for count in sorted(self._buckets):
            self._min_count = count
            bucket = self._buckets[count]
            while len(self._nodes) > capacity and not bucket.is_empty():
                self._remove(bucket.oldest())
            if not bucket.is_empty():
                return


class ThreadSafeLFUCache:
    """An LFUCache whose single calls are atomic when several threads share it."""

    def __init__(self, capacity: int) -> None:
        self._cache = LFUCache(capacity)
        self._lock = threading.Lock()

    def __len__(self) -> int:
        """Return the number of stored keys."""
        with self._lock:
            return len(self._cache)

    def get(self, key: Hashable) -> Any:
        """Return the value of key and count one use, or return -1 if key is absent."""
        with self._lock:  # A read changes the use count, so it needs the lock too.
            return self._cache.get(key)

    def put(self, key: Hashable, value: Any) -> None:
        """Insert key, or replace its value. Either way, count one use of key."""
        with self._lock:
            self._cache.put(key, value)

"""LRU cache with O(1) get and put, plus idle, TTL, thread-safe and median variants.

LRUCache and TTLCache pair a dictionary (key to node) with a doubly linked list
ordered from the most recently used entry to the least recently used entry.
"""

from __future__ import annotations

import heapq
import math
import threading
import time
from bisect import bisect_left, insort
from collections import OrderedDict, deque
from collections.abc import Callable, Hashable
from typing import Any

MISSING = -1


def _validate_count(name: str, value: int) -> None:
    """Raise ValueError unless value is a positive integer."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


def _fits_finite_float(value: float) -> bool:
    """Return whether value is finite and can be represented as a float."""
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _validate_ttl(ttl: float) -> None:
    """Raise ValueError unless ttl is a positive finite number."""
    if isinstance(ttl, bool) or not _fits_finite_float(ttl) or ttl <= 0:
        raise ValueError("ttl must be a positive finite number")


class _Node:
    """A cache entry that is also a link in the recency list."""

    __slots__ = ("key", "value", "prev", "next", "used_at", "expires_at", "version")

    def __init__(self, key: Any = None, value: Any = None) -> None:
        self.key = key
        self.value = value
        self.prev: _Node = self
        self.next: _Node = self
        self.used_at: float = 0.0
        self.expires_at: float | None = None
        self.version: int | None = None


class _LinkedList:
    """Circular doubly linked list with one sentinel, most recent node first."""

    def __init__(self) -> None:
        self._root = _Node()

    def add_first(self, node: _Node) -> None:
        root = self._root
        node.prev, node.next = root, root.next
        root.next.prev = node
        root.next = node

    def unlink(self, node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev

    def touch(self, node: _Node) -> None:
        """Mark node as the most recently used one."""
        self.unlink(node)
        self.add_first(node)

    def last(self) -> _Node:
        """Return the least recently used node of a non-empty list."""
        return self._root.prev

    def keys(self) -> list[Hashable]:
        """Return the keys, most recently used first."""
        keys = []
        node = self._root.next
        while node is not self._root:
            keys.append(node.key)
            node = node.next
        return keys


class LRUCache:
    """Fixed-capacity cache that evicts the least recently used key."""

    def __init__(self, capacity: int) -> None:
        _validate_count("capacity", capacity)
        self._capacity = capacity
        self._nodes: dict[Hashable, _Node] = {}
        self._order = _LinkedList()

    def get(self, key: Hashable) -> Any:
        """Return the value for key and mark it as used, or return MISSING."""
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        self._order.touch(node)
        return node.value

    def put(self, key: Hashable, value: Any) -> None:
        """Insert or update key, evicting the least recently used key if full."""
        node = self._nodes.get(key)
        if node is not None:
            node.value = value
            self._order.touch(node)
            return
        if len(self._nodes) >= self._capacity:
            self._discard(self._order.last())
        node = _Node(key, value)
        self._nodes[key] = node
        self._order.add_first(node)

    def peek(self, key: Hashable) -> Any:
        """Return the value for key without marking it as used, or MISSING."""
        node = self._nodes.get(key)
        return MISSING if node is None else node.value

    def keys_by_recency(self) -> list[Hashable]:
        """Return all keys, most recently used first."""
        return self._order.keys()

    def __contains__(self, key: Hashable) -> bool:
        return key in self._nodes

    def __len__(self) -> int:
        return len(self._nodes)

    def _discard(self, node: _Node) -> None:
        self._order.unlink(node)
        del self._nodes[node.key]


class WarmupLRUCache:
    """The same get and put contract, built on OrderedDict."""

    def __init__(self, capacity: int) -> None:
        _validate_count("capacity", capacity)
        self._capacity = capacity
        self._items: OrderedDict[Hashable, Any] = OrderedDict()

    def get(self, key: Hashable) -> Any:
        """Return the value for key and mark it as used, or return MISSING."""
        if key not in self._items:
            return MISSING
        self._items.move_to_end(key)
        return self._items[key]

    def put(self, key: Hashable, value: Any) -> None:
        """Insert or update key, evicting the least recently used key if full."""
        if key in self._items:
            self._items.move_to_end(key)
        elif len(self._items) >= self._capacity:
            self._items.popitem(last=False)
        self._items[key] = value


class IdleLRUCache(LRUCache):
    """LRUCache that can also drop entries that have been idle for a while."""

    def __init__(
        self, capacity: int, clock: Callable[[], float] = time.monotonic
    ) -> None:
        super().__init__(capacity)
        self._clock = clock

    def get(self, key: Hashable) -> Any:
        """Return the value for key and mark it as used, or return MISSING."""
        value = super().get(key)
        if key in self._nodes:
            self._nodes[key].used_at = self._clock()
        return value

    def put(self, key: Hashable, value: Any) -> None:
        """Insert or update key and mark it as used."""
        super().put(key, value)
        self._nodes[key].used_at = self._clock()

    def evict_if_idle(self, ttl: float) -> list[Hashable]:
        """Remove idle entries and return their keys, longest idle first.

        The recency list is already sorted by last use, so the scan starts at
        the least recently used entry and stops at the first one to keep.
        """
        _validate_ttl(ttl)
        now = self._clock()
        evicted: list[Hashable] = []
        while self._nodes and now - self._order.last().used_at > ttl:
            node = self._order.last()
            self._discard(node)
            evicted.append(node.key)
        return evicted


class TTLCache:
    """LRU cache in which each entry can have its own time to live.

    Deadlines are kept in a min-heap, so cleanup never scans the whole table.
    A heap record is ignored once its version no longer matches its entry.
    """

    def __init__(
        self, capacity: int, clock: Callable[[], float] = time.monotonic
    ) -> None:
        _validate_count("capacity", capacity)
        self._capacity = capacity
        self._clock = clock
        self._nodes: dict[Hashable, _Node] = {}
        self._order = _LinkedList()
        self._deadlines: list[tuple[float, Hashable, int]] = []
        self._version = 0

    def get(self, key: Hashable) -> Any:
        """Return the live value for key and mark it as used, or MISSING."""
        node = self._find_live(key)
        if node is None:
            return MISSING
        self._order.touch(node)
        return node.value

    def peek(self, key: Hashable) -> Any:
        """Return the live value for key without marking it as used."""
        node = self._find_live(key)
        return MISSING if node is None else node.value

    def put(self, key: Hashable, value: Any, ttl: float | None = None) -> None:
        """Insert or update key. It lives for ttl seconds, or forever if None."""
        if ttl is not None:
            _validate_ttl(ttl)
        expires_at = None if ttl is None else self._clock() + ttl
        node = self._nodes.get(key)
        if node is not None:
            node.value = value
            self._order.touch(node)
        else:
            if len(self._nodes) >= self._capacity:
                self._discard(self._order.last())
            node = _Node(key, value)
            self._nodes[key] = node
            self._order.add_first(node)
        self._schedule(node, expires_at)

    def expire(self, key: Hashable, ttl: float) -> bool:
        """Give a live key a new deadline and return whether it was live."""
        _validate_ttl(ttl)
        node = self._find_live(key)
        if node is None:
            return False
        self._schedule(node, self._clock() + ttl)
        return True

    def purge_expired(self) -> int:
        """Remove every expired entry and return the number removed."""
        now = self._clock()
        removed = 0
        while self._deadlines and self._deadlines[0][0] <= now:
            record = heapq.heappop(self._deadlines)
            if self._is_current(record):
                self._discard(self._nodes[record[1]])
                removed += 1
        return removed

    def keys_by_recency(self) -> list[Hashable]:
        """Return the live keys, most recently used first."""
        self.purge_expired()
        return self._order.keys()

    def __len__(self) -> int:
        self.purge_expired()
        return len(self._nodes)

    def _find_live(self, key: Hashable) -> _Node | None:
        node = self._nodes.get(key)
        if node is None:
            return None
        if node.expires_at is not None and self._clock() >= node.expires_at:
            self._discard(node)
            return None
        return node

    def _schedule(self, node: _Node, expires_at: float | None) -> None:
        """Set the deadline of node and invalidate its earlier heap records."""
        self._version += 1
        node.version = self._version
        node.expires_at = expires_at
        if expires_at is not None:
            heapq.heappush(self._deadlines, (expires_at, node.key, node.version))
        self._compact()

    def _is_current(self, record: tuple[float, Hashable, int]) -> bool:
        _, key, version = record
        node = self._nodes.get(key)
        return node is not None and node.version == version

    def _discard(self, node: _Node) -> None:
        self._order.unlink(node)
        del self._nodes[node.key]
        self._compact()

    def _compact(self) -> None:
        """Rebuild the heap when most of its records are out of date."""
        if len(self._deadlines) > 2 * len(self._nodes) + 16:
            self._deadlines = [r for r in self._deadlines if self._is_current(r)]
            heapq.heapify(self._deadlines)


class ThreadSafeLRUCache:
    """LRUCache in which one lock makes every method call atomic."""

    def __init__(self, capacity: int) -> None:
        self._cache = LRUCache(capacity)
        self._lock = threading.Lock()

    def get(self, key: Hashable) -> Any:
        """Return the value for key and mark it as used, or return MISSING."""
        with self._lock:
            return self._cache.get(key)

    def put(self, key: Hashable, value: Any) -> None:
        """Insert or update key, evicting the least recently used key if full."""
        with self._lock:
            self._cache.put(key, value)

    def peek(self, key: Hashable) -> Any:
        """Return the value for key without marking it as used, or MISSING."""
        with self._lock:
            return self._cache.peek(key)

    def keys_by_recency(self) -> list[Hashable]:
        """Return all keys, most recently used first."""
        with self._lock:
            return self._cache.keys_by_recency()

    def __len__(self) -> int:
        with self._lock:
            return len(self._cache)


class RecentMedian:
    """Median score of the last n comments."""

    def __init__(self, n: int) -> None:
        _validate_count("n", n)
        self._n = n
        self._window: deque[float] = deque()
        self._sorted: list[float] = []

    def add(self, score: float) -> None:
        """Record the score of the newest comment."""
        if not _fits_finite_float(score):
            raise ValueError("score must be finite")
        if len(self._window) == self._n:
            oldest = self._window.popleft()
            self._sorted.pop(bisect_left(self._sorted, oldest))
        self._window.append(score)
        insort(self._sorted, score)

    def median(self) -> float:
        """Return the middle score, or the mean of the two middle scores."""
        if not self._sorted:
            raise ValueError("no comments yet")
        mid = len(self._sorted) // 2
        if len(self._sorted) % 2:
            return self._sorted[mid]
        low, high = self._sorted[mid - 1], self._sorted[mid]
        mean = (low + high) / 2
        return mean if math.isfinite(mean) else low / 2 + high / 2

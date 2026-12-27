"""Reference solution for a003: a cache that evicts the least recently used key."""

from __future__ import annotations

import heapq
import math
import threading
import time
from bisect import bisect_left, insort
from collections import OrderedDict
from collections.abc import Callable, Hashable
from typing import Any

MISSING = -1  # The value that a lookup returns when the key is absent.


def _check_positive_int(name: str, number: int) -> None:
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(number, bool) or not isinstance(number, int) or number <= 0:
        raise ValueError(f"{name} must be a positive integer")


def _is_finite(number: float) -> bool:
    try:
        return math.isfinite(number)
    except OverflowError:  # An int that is too large for a float.
        return False


def _check_duration(ttl: float) -> None:
    # The finite check also rejects NaN, which would pass a plain ttl <= 0 test.
    if isinstance(ttl, bool) or not _is_finite(ttl) or ttl <= 0:
        raise ValueError("ttl must be a positive finite number of seconds")


class _Node:
    """One cache entry, which is also one link in the recency list."""

    __slots__ = ("key", "value", "prev", "next", "last_used", "deadline", "ticket")

    def __init__(self, key: Any = None, value: Any = None) -> None:
        self.key = key
        self.value = value
        self.prev: _Node | None = None
        self.next: _Node | None = None
        self.last_used = 0.0  # Only IdleLRUCache uses this field.
        self.deadline: float | None = None  # Only TTLCache uses the last two.
        self.ticket: int | None = None


class _RecencyList:
    """Doubly linked list. The front is the most recent node.

    Two sentinels stand at the ends, so every real node has two neighbors and
    the pointer code needs no None checks.
    """

    def __init__(self) -> None:
        self.head = _Node()
        self.tail = _Node()
        self.head.next = self.tail
        self.tail.prev = self.head

    def push_front(self, node: _Node) -> None:
        first = self.head.next
        node.prev = self.head
        node.next = first
        self.head.next = node
        first.prev = node

    def detach(self, node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev
        # Clearing the links makes an accidental second detach fail loudly.
        node.prev = node.next = None

    def move_to_front(self, node: _Node) -> None:
        self.detach(node)
        self.push_front(node)

    def oldest(self) -> _Node:
        """Return the next node to evict. The list must not be empty."""
        return self.tail.prev

    def keys(self) -> list[Any]:
        result = []
        node = self.head.next
        while node is not self.tail:
            result.append(node.key)
            node = node.next
        return result


class LRUCache:
    """Hold at most capacity entries and evict the least recently used key.

    Raise ValueError when capacity is not a positive integer.
    """

    def __init__(self, capacity: int) -> None:
        _check_positive_int("capacity", capacity)
        self._capacity = capacity
        self._nodes: dict[Hashable, _Node] = {}
        self._order = _RecencyList()

    def get(self, key: Hashable) -> Any:
        """Return the value of key and count a use, or return MISSING."""
        node = self._nodes.get(key)
        if node is None:
            return MISSING
        self._order.move_to_front(node)
        return node.value

    def put(self, key: Hashable, value: Any) -> None:
        """Store or replace the value of key and count a use.

        When a new key does not fit, evict the least recently used key.
        """
        node = self._nodes.get(key)
        if node is not None:
            node.value = value
            self._order.move_to_front(node)
            return
        if len(self._nodes) == self._capacity:
            self._remove(self._order.oldest())
        node = _Node(key, value)
        self._nodes[key] = node
        self._order.push_front(node)

    def peek(self, key: Hashable) -> Any:
        """Return the value of key without counting a use, or return MISSING."""
        node = self._nodes.get(key)
        return MISSING if node is None else node.value

    def keys_by_recency(self) -> list[Hashable]:
        """Return all keys, the most recently used key first."""
        return self._order.keys()

    def __contains__(self, key: Hashable) -> bool:
        """Return whether key is stored, without counting a use."""
        return key in self._nodes

    def __len__(self) -> int:
        """Return the number of stored entries."""
        return len(self._nodes)

    def _remove(self, node: _Node) -> None:
        # The node stores its key, so the map entry can be found from the list.
        self._order.detach(node)
        del self._nodes[node.key]


class WarmupLRUCache:
    """Offer the same get and put contract as LRUCache, as a quick warm-up.

    Raise ValueError when capacity is not a positive integer.
    """

    def __init__(self, capacity: int) -> None:
        _check_positive_int("capacity", capacity)
        self._capacity = capacity
        self._data: OrderedDict[Hashable, Any] = OrderedDict()  # Oldest first.

    def get(self, key: Hashable) -> Any:
        """Return the value of key and count a use, or return MISSING."""
        if key not in self._data:
            return MISSING
        self._data.move_to_end(key)
        return self._data[key]

    def put(self, key: Hashable, value: Any) -> None:
        """Store or replace the value of key, count a use, and evict if needed."""
        self._data[key] = value
        self._data.move_to_end(key)
        if len(self._data) > self._capacity:
            self._data.popitem(last=False)


class IdleLRUCache(LRUCache):
    """Act as LRUCache and also drop entries that nobody has used for a while.

    clock returns the current time in seconds and must never go backward.
    """

    def __init__(
        self, capacity: int, clock: Callable[[], float] = time.monotonic
    ) -> None:
        super().__init__(capacity)
        self._clock = clock

    def get(self, key: Hashable) -> Any:
        """Return the value of key and count a use, or return MISSING."""
        value = super().get(key)
        self._stamp(key)
        return value

    def put(self, key: Hashable, value: Any) -> None:
        """Store or replace the value of key and count a use now."""
        super().put(key, value)
        self._stamp(key)

    def evict_if_idle(self, ttl: float) -> list[Hashable]:
        """Remove every entry whose last use was at least ttl seconds ago.

        Return the removed keys, the longest idle key first. Raise ValueError
        when ttl is not a positive finite number.
        """
        _check_duration(ttl)
        now = self._clock()
        removed = []
        # The list is sorted by last use, so the first fresh node ends the loop.
        while self._nodes:
            node = self._order.oldest()
            if now - node.last_used < ttl:
                break
            self._remove(node)
            removed.append(node.key)
        return removed

    def _stamp(self, key: Hashable) -> None:
        node = self._nodes.get(key)
        if node is not None:
            node.last_used = self._clock()


class TTLCache:
    """Hold at most capacity entries, each with an optional time to live.

    An entry is gone at the exact moment its time to live has passed. Expired
    entries give up their places before any live entry is evicted. After that
    the least recently used key goes. clock returns the current time in seconds
    and must never go backward. Raise ValueError when capacity is not a
    positive integer.
    """

    def __init__(
        self, capacity: int, clock: Callable[[], float] = time.monotonic
    ) -> None:
        _check_positive_int("capacity", capacity)
        self._capacity = capacity
        self._clock = clock
        self._nodes: dict[Hashable, _Node] = {}
        self._order = _RecencyList()
        # Min-heap of (deadline, ticket, node). A record is current only while
        # its ticket equals node.ticket. Tickets are unique, so the heap never
        # has to compare two nodes.
        self._heap: list[tuple[float, int, _Node]] = []
        self._next_ticket = 0

    def get(self, key: Hashable) -> Any:
        """Return the live value of key and count a use, or return MISSING.

        A use does not extend the time to live.
        """
        node = self._live_node(key)
        if node is None:
            return MISSING
        self._order.move_to_front(node)
        return node.value

    def peek(self, key: Hashable) -> Any:
        """Return the live value of key without counting a use, or MISSING."""
        node = self._live_node(key)
        return MISSING if node is None else node.value

    def put(self, key: Hashable, value: Any, ttl: float | None = None) -> None:
        """Store or replace key and count a use.

        The entry lives for ttl seconds from now. None means that it does not
        expire. Raise ValueError, and change nothing, when ttl is not a positive
        finite number.
        """
        if ttl is not None:
            _check_duration(ttl)
        now = self._clock()
        # Compute this before any change, so a failed sum leaves the cache alone.
        deadline = None if ttl is None else now + ttl
        node = self._nodes.get(key)
        if node is not None:
            node.value = value
            self._order.move_to_front(node)
        else:
            if len(self._nodes) == self._capacity:
                self._purge(now)
            if len(self._nodes) == self._capacity:
                self._remove(self._order.oldest())
            node = _Node(key, value)
            self._nodes[key] = node
            self._order.push_front(node)
        self._set_deadline(node, deadline)

    def expire(self, key: Hashable, ttl: float) -> bool:
        """Make a live key expire ttl seconds from now, without counting a use.

        Return True when the key is live and False otherwise. Raise ValueError
        when ttl is not a positive finite number.
        """
        _check_duration(ttl)
        node = self._live_node(key)
        if node is None:
            return False
        self._set_deadline(node, self._clock() + ttl)
        return True

    def purge_expired(self) -> int:
        """Remove all expired entries and return how many this call removed."""
        return self._purge(self._clock())

    def keys_by_recency(self) -> list[Hashable]:
        """Return the live keys, the most recently used key first."""
        self._purge(self._clock())
        return self._order.keys()

    def __len__(self) -> int:
        """Return the number of live entries."""
        self._purge(self._clock())
        return len(self._nodes)

    def _live_node(self, key: Hashable) -> _Node | None:
        node = self._nodes.get(key)
        if node is None:
            return None
        if node.deadline is not None and node.deadline <= self._clock():
            self._remove(node)
            return None
        return node

    def _remove(self, node: _Node) -> None:
        self._order.detach(node)
        del self._nodes[node.key]
        node.ticket = None  # Any heap record of this node is now stale.
        self._drop_stale_records()

    def _set_deadline(self, node: _Node, deadline: float | None) -> None:
        node.deadline = deadline
        node.ticket = None
        if deadline is not None:
            node.ticket = self._next_ticket
            self._next_ticket += 1
            heapq.heappush(self._heap, (deadline, node.ticket, node))
        self._drop_stale_records()

    def _purge(self, now: float) -> int:
        removed = 0
        while self._heap and self._heap[0][0] <= now:
            _, ticket, node = heapq.heappop(self._heap)
            if node.ticket == ticket:
                self._remove(node)
                removed += 1
        return removed

    def _drop_stale_records(self) -> None:
        # A rebuild costs O(len(heap)). It runs only when more than half of the
        # records are stale, so earlier operations have already paid for it.
        if len(self._heap) <= 2 * len(self._nodes) + 16:
            return
        self._heap = [rec for rec in self._heap if rec[2].ticket == rec[1]]
        heapq.heapify(self._heap)


class ThreadSafeLRUCache:
    """Offer the LRUCache contract to many threads at the same time.

    Each method call takes effect as one indivisible step. Raise ValueError
    when capacity is not a positive integer.
    """

    def __init__(self, capacity: int) -> None:
        self._cache = LRUCache(capacity)
        self._lock = threading.Lock()

    def get(self, key: Hashable) -> Any:
        """Return the value of key and count a use, or return MISSING."""
        # A get changes the recency order, so it needs the exclusive lock too.
        with self._lock:
            return self._cache.get(key)

    def put(self, key: Hashable, value: Any) -> None:
        """Store or replace the value of key, count a use, and evict if needed."""
        with self._lock:
            self._cache.put(key, value)

    def peek(self, key: Hashable) -> Any:
        """Return the value of key without counting a use, or return MISSING."""
        with self._lock:
            return self._cache.peek(key)

    def keys_by_recency(self) -> list[Hashable]:
        """Return all keys, the most recently used key first."""
        with self._lock:
            return self._cache.keys_by_recency()

    def __len__(self) -> int:
        """Return the number of stored entries."""
        with self._lock:
            return len(self._cache)


class RecentMedian:
    """Report the median score of the last n comments.

    Raise ValueError when n is not a positive integer.
    """

    def __init__(self, n: int) -> None:
        _check_positive_int("n", n)
        self._limit = n
        self._ring: list[float] = []  # Arrival order, reused in a circle.
        self._oldest = 0  # The slot to overwrite once the ring is full.
        self._sorted: list[float] = []  # The same scores in sorted order.

    def add(self, score: float) -> None:
        """Record the score of the newest comment.

        Raise ValueError when score is not finite.
        """
        if not _is_finite(score):
            raise ValueError("score must be finite")
        if len(self._ring) < self._limit:
            self._ring.append(score)
        else:
            leaving = self._ring[self._oldest]
            del self._sorted[bisect_left(self._sorted, leaving)]
            self._ring[self._oldest] = score
            self._oldest = (self._oldest + 1) % self._limit
        insort(self._sorted, score)

    def median(self) -> float:
        """Return the middle score, or the mean of the two middle scores.

        Raise ValueError when no comment has been recorded.
        """
        if not self._sorted:
            raise ValueError("no comments yet")
        middle = len(self._sorted) // 2
        if len(self._sorted) % 2 == 1:
            return self._sorted[middle]
        low, high = self._sorted[middle - 1], self._sorted[middle]
        mean = (low + high) / 2
        # The sum of two very large floats can overflow, although the mean fits.
        return mean if math.isfinite(mean) else low / 2 + high / 2

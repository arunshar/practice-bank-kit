"""l032: Cache that evicts the lowest rank. Reference solution.

RankCache              base problem (the source's baseline: map plus lazy min-heap)
RecencyRankCache       follow-up: equal ranks leave in last-seen order
CompetingRankCache     variant: the new entry may be the one that leaves
RefreshableRankCache   follow-up: ranks change and the caller says so
LiveRankCache          follow-up: ranks change and nobody says so
StrictRankCache        follow-up: O(log n) eviction in the worst case
"""
from __future__ import annotations

import heapq
import math
from collections import OrderedDict
from typing import Any, Hashable, Protocol


class Ranked(Protocol):
    """A cacheable value. Its rank() returns an int or a float."""

    def rank(self) -> float: ...


def _check_capacity(capacity: int) -> None:
    # bool is a subclass of int, and accepting it would hide a caller's mistake.
    if isinstance(capacity, bool) or not isinstance(capacity, int):
        raise TypeError("capacity must be an integer")
    if capacity < 0:
        raise ValueError("capacity must not be negative")


def _read_rank(value: Any) -> float:
    method = getattr(value, "rank", None)
    if not callable(method):
        raise TypeError("a cached value must have a rank() method")
    rank = method()
    if isinstance(rank, bool) or not isinstance(rank, (int, float)):
        raise TypeError("rank() must return an int or a float")
    if isinstance(rank, float) and math.isnan(rank):
        raise ValueError("rank() must not return NaN")
    return rank


class _Entry:
    __slots__ = ("value", "rank", "seen", "serial")

    def __init__(self, value: Any, rank: float, seen: int) -> None:
        self.value = value
        self.rank = rank
        self.seen = seen    # logical time at which the key was last seen
        self.serial = -1    # number of the one heap record that is valid


class RankCache:
    """Cache of at most `capacity` entries that drops a lowest rank to make room.

    A new key is always stored unless the capacity is 0.
    Among equal lowest ranks, any one entry may be dropped.
    Raises TypeError for a non-integer capacity and ValueError for a negative one.
    """

    # A heap record is (rank, seen, serial, key). The serial is unique, so a
    # comparison never reaches the key. A record is valid when its serial equals
    # the serial of the entry that is stored under its key.
    #
    # Invariant: every entry has exactly one valid record. That record has the
    # entry's rank, and a `seen` that is equal to or older than the entry's.

    def __init__(self, capacity: int) -> None:
        _check_capacity(capacity)
        self._capacity = capacity
        self._entries: dict[Hashable, _Entry] = {}
        self._heap: list[tuple[float, int, int, Hashable]] = []
        self._clock = 0

    def __len__(self) -> int:
        """Return the number of stored keys."""
        return len(self._entries)

    def __contains__(self, key: Hashable) -> bool:
        """Return whether `key` is stored. This does not count as seeing it."""
        return key in self._entries

    def get(self, key: Hashable) -> Any:
        """Return the value stored under `key`, or None when it is absent."""
        entry = self._entries.get(key)
        return None if entry is None else entry.value

    def put(self, key: Hashable, value: Ranked) -> None:
        """Store `value` under `key`, and drop an earlier entry if the cache is full.

        Replacing the value of a stored key drops nothing.
        Raises TypeError or ValueError for a bad rank and then changes nothing.
        """
        rank = _read_rank(value)  # may raise, so it comes before any change
        entry = self._entries.get(key)
        if entry is None:
            if self._capacity > 0:
                if len(self._entries) == self._capacity:
                    self._evict()  # before the insert, so the new key is safe
                self._add(key, value, rank)
            return
        entry.value = value
        entry.seen = self._tick()
        if rank != entry.rank:
            entry.rank = rank
            self._push(key, entry)

    # Internal helpers.

    def _tick(self) -> int:
        self._clock += 1
        return self._clock

    def _add(self, key: Hashable, value: Any, rank: float) -> None:
        entry = _Entry(value, rank, self._tick())
        self._entries[key] = entry
        self._push(key, entry)

    def _push(self, key: Hashable, entry: _Entry) -> None:
        """Give the entry a new valid record. Its old record becomes stale."""
        entry.serial = self._tick()
        heapq.heappush(self._heap, (entry.rank, entry.seen, entry.serial, key))
        # Stale records with high ranks would otherwise stay for a long time.
        if len(self._heap) > 2 * len(self._entries):
            self._heap = [
                (e.rank, e.seen, e.serial, k) for k, e in self._entries.items()
            ]
            heapq.heapify(self._heap)

    def _evict(self) -> None:
        while True:
            rank, seen, serial, key = self._heap[0]
            entry = self._entries.get(key)
            if entry is None or entry.serial != serial:
                heapq.heappop(self._heap)  # stale record
            elif entry.seen != seen:
                # The key was seen after this record was written. Correct the
                # record now, which lets get() run without touching the heap.
                heapq.heapreplace(self._heap, (rank, entry.seen, serial, key))
            else:
                heapq.heappop(self._heap)
                del self._entries[key]
                return


class RecencyRankCache(RankCache):
    """RankCache in which the entry seen longest ago is dropped among equal ranks.

    An insert, a replacement and a successful get count as seeing a key.
    """

    def get(self, key: Hashable) -> Any:
        """Return the value and count the key as seen, or None when it is absent."""
        entry = self._entries.get(key)
        if entry is None:
            return None
        entry.seen = self._tick()
        return entry.value


class CompetingRankCache(RecencyRankCache):
    """RecencyRankCache in which the new entry can itself be the one that is dropped."""

    def put(self, key: Hashable, value: Ranked) -> None:
        """Store `value` under `key`, and drop one entry if there are then too many.

        Replacing the value of a stored key drops nothing.
        Raises TypeError or ValueError for a bad rank and then changes nothing.
        """
        if key in self._entries or self._capacity == 0:
            super().put(key, value)
            return
        rank = _read_rank(value)  # may raise, so it comes before any change
        self._add(key, value, rank)
        if len(self._entries) > self._capacity:
            self._evict()


class RefreshableRankCache(RecencyRankCache):
    """RecencyRankCache whose stored values may change rank, followed by refresh."""

    def refresh(self, key: Hashable) -> bool:
        """Read the rank of the stored value again. Return whether `key` is stored.

        This does not count as seeing the key.
        Raises TypeError or ValueError for a bad rank and then changes nothing.
        """
        entry = self._entries.get(key)
        if entry is None:
            return False
        rank = _read_rank(entry.value)
        if rank != entry.rank:
            entry.rank = rank
            self._push(key, entry)
        return True


class LiveRankCache:
    """Cache that makes room by dropping the entry whose rank is lowest at that moment.

    Ranks may change at any time without notice. A new key is always stored
    unless the capacity is 0.
    Among equal lowest ranks, the entry seen longest ago is dropped.
    Raises TypeError for a non-integer capacity and ValueError for a negative one.
    """

    def __init__(self, capacity: int) -> None:
        _check_capacity(capacity)
        self._capacity = capacity
        self._values: dict[Hashable, Any] = {}  # ordered from oldest seen to newest

    def __len__(self) -> int:
        """Return the number of stored keys."""
        return len(self._values)

    def __contains__(self, key: Hashable) -> bool:
        """Return whether `key` is stored. This does not count as seeing it."""
        return key in self._values

    def get(self, key: Hashable) -> Any:
        """Return the value and count the key as seen, or None when it is absent."""
        if key not in self._values:
            return None
        value = self._values.pop(key)
        self._values[key] = value  # move to the newest end
        return value

    def put(self, key: Hashable, value: Ranked) -> None:
        """Store `value` under `key`, and drop an earlier entry if the cache is full.

        Replacing the value of a stored key drops nothing.
        Raises TypeError or ValueError for a bad rank and then changes nothing.
        """
        _read_rank(value)  # reject a bad value even though the rank is not kept
        if key in self._values:
            del self._values[key]
        elif self._capacity == 0:
            return
        elif len(self._values) == self._capacity:
            # Read every rank before any change, because a read may raise.
            ranks = {k: _read_rank(v) for k, v in self._values.items()}
            # min() returns the first of several equal minima: the oldest seen.
            del self._values[min(ranks, key=ranks.__getitem__)]
        self._values[key] = value


class _RankHeap:
    """Min-heap of distinct ranks that can also remove any rank in O(log d).

    `_where` maps each rank to its index in `_items`.
    """

    def __init__(self) -> None:
        self._items: list[float] = []
        self._where: dict[float, int] = {}

    def lowest(self) -> float:
        return self._items[0]

    def add(self, rank: float) -> None:
        self._items.append(rank)
        self._sift_up(len(self._items) - 1, rank)

    def remove(self, rank: float) -> None:
        index = self._where.pop(rank)
        last = self._items.pop()
        if index == len(self._items):
            return  # the removed rank was in the last slot
        # The last rank fills the hole. It may belong higher or lower.
        if index > 0 and last < self._items[(index - 1) // 2]:
            self._sift_up(index, last)
        else:
            self._sift_down(index, last)

    def _place(self, index: int, rank: float) -> None:
        self._items[index] = rank
        self._where[rank] = index

    def _sift_up(self, index: int, rank: float) -> None:
        while index > 0:
            parent = (index - 1) // 2
            if not rank < self._items[parent]:
                break
            self._place(index, self._items[parent])
            index = parent
        self._place(index, rank)

    def _sift_down(self, index: int, rank: float) -> None:
        size = len(self._items)
        while 2 * index + 1 < size:
            child = 2 * index + 1
            if child + 1 < size and self._items[child + 1] < self._items[child]:
                child += 1
            if not self._items[child] < rank:
                break
            self._place(index, self._items[child])
            index = child
        self._place(index, rank)


class StrictRankCache:
    """Cache with the behavior of RecencyRankCache whose limits hold for every single call.

    Raises TypeError for a non-integer capacity and ValueError for a negative one.
    """

    # One bucket of keys per distinct rank, each ordered from oldest to newest
    # seen. An OrderedDict is a hash map over a doubly linked list. This is the
    # Python form of a tree map of linked lists. No bucket is ever left empty.

    def __init__(self, capacity: int) -> None:
        _check_capacity(capacity)
        self._capacity = capacity
        self._entries: dict[Hashable, tuple[Any, float]] = {}  # key -> (value, rank)
        self._buckets: dict[float, OrderedDict[Hashable, None]] = {}
        self._ranks = _RankHeap()

    def __len__(self) -> int:
        """Return the number of stored keys."""
        return len(self._entries)

    def __contains__(self, key: Hashable) -> bool:
        """Return whether `key` is stored. This does not count as seeing it."""
        return key in self._entries

    def get(self, key: Hashable) -> Any:
        """Return the value and count the key as seen, or None when it is absent."""
        if key not in self._entries:
            return None
        value, rank = self._entries[key]
        self._buckets[rank].move_to_end(key)
        return value

    def put(self, key: Hashable, value: Ranked) -> None:
        """Store `value` under `key`, and drop an earlier entry if the cache is full.

        Replacing the value of a stored key drops nothing.
        Raises TypeError or ValueError for a bad rank and then changes nothing.
        """
        rank = _read_rank(value)  # may raise, so it comes before any change
        if key in self._entries:
            old_rank = self._entries[key][1]
            del self._buckets[old_rank][key]
            self._drop_if_empty(old_rank)
        elif self._capacity == 0:
            return
        elif len(self._entries) == self._capacity:
            lowest = self._ranks.lowest()
            victim, _ = self._buckets[lowest].popitem(last=False)
            del self._entries[victim]
            self._drop_if_empty(lowest)
        if rank not in self._buckets:
            self._buckets[rank] = OrderedDict()
            self._ranks.add(rank)
        self._buckets[rank][key] = None
        self._entries[key] = (value, rank)

    def _drop_if_empty(self, rank: float) -> None:
        if not self._buckets[rank]:
            del self._buckets[rank]
            self._ranks.remove(rank)

"""Tally service: record events and count how many fall in a time range.

The module provides four thread-safe classes:

* TallyService keeps the exact history in a sorted list.
* BoundedTallyService keeps running totals for a fixed number of time buckets.
* ConcurrentTallyService splits the bounded service into shards for parallel writers.
* CounterService counts the events of the trailing 60 minutes.
"""
from __future__ import annotations

import threading
import time
from bisect import bisect_left, bisect_right, insort
from typing import Callable, List, Optional

SECONDS_PER_MINUTE = 60
WINDOW_MINUTES = 60


def _require_int(name: str, value: int, minimum: int) -> None:
    """Raise ValueError unless value is a plain integer of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}, got {value}")


def _require_range(start_time: int, end_time: int) -> None:
    """Raise ValueError unless both times are valid and in order."""
    _require_int("start_time", start_time, 0)
    _require_int("end_time", end_time, 0)
    if start_time > end_time:
        raise ValueError("start_time must not be after end_time")


class TallyService:
    """Exact event counts over the full history."""

    def __init__(self) -> None:
        self._events: List[int] = []
        self._lock = threading.Lock()

    def bump(self, timestamp: int) -> None:
        """Record one event. Events may arrive in any order."""
        _require_int("timestamp", timestamp, 0)
        with self._lock:
            insort(self._events, timestamp)

    def query(self, start_time: int, end_time: int) -> int:
        """Return the number of events in the closed range [start_time, end_time]."""
        _require_range(start_time, end_time)
        with self._lock:
            first = bisect_left(self._events, start_time)
            last = bisect_right(self._events, end_time)
        return last - first


class _RunningTotals:
    """Circular array of running totals for the newest `capacity` buckets.

    The slot of bucket b holds the number of events in all buckets up to b. There is one
    slot more than there are buckets, for the total just before the oldest bucket.
    Callers must hold a lock.
    """

    def __init__(self, capacity: int) -> None:
        self._capacity = capacity
        self._totals = [0] * (capacity + 1)
        self.newest: Optional[int] = None

    def _slot(self, bucket: int) -> int:
        return bucket % len(self._totals)

    def add(self, bucket: int) -> None:
        """Record one event in bucket, or ignore it when the bucket has expired."""
        if self.newest is None:
            self.newest = bucket
        if bucket <= self.newest - self._capacity:
            return
        if bucket > self.newest:
            carried = self._totals[self._slot(self.newest)]
            for skipped in range(max(self.newest + 1, bucket - self._capacity), bucket + 1):
                self._totals[self._slot(skipped)] = carried
            self.newest = bucket
        for later in range(bucket, self.newest + 1):
            self._totals[self._slot(later)] += 1

    def count(self, low: int, high: int) -> int:
        """Return the number of events in the retained buckets from low to high."""
        if self.newest is None:
            return 0
        low = max(low, self.newest - self._capacity + 1)
        high = min(high, self.newest)
        if low > high:
            return 0
        return self._totals[self._slot(high)] - self._totals[self._slot(low - 1)]


class BoundedTallyService:
    """Event counts per time bucket with a fixed memory limit."""

    def __init__(self, bucket_seconds: int, bucket_count: int) -> None:
        _require_int("bucket_seconds", bucket_seconds, 1)
        _require_int("bucket_count", bucket_count, 1)
        self._bucket_seconds = bucket_seconds
        self._bucket_count = bucket_count
        self._totals = _RunningTotals(bucket_count)
        self._lock = threading.Lock()

    def bump(self, timestamp: int) -> None:
        """Record one event. An event older than the retained period is ignored."""
        _require_int("timestamp", timestamp, 0)
        with self._lock:
            self._totals.add(timestamp // self._bucket_seconds)

    def query(self, start_time: int, end_time: int) -> int:
        """Return the number of events in every retained bucket that the range touches."""
        _require_range(start_time, end_time)
        low = start_time // self._bucket_seconds
        high = end_time // self._bucket_seconds
        with self._lock:
            return self._totals.count(low, high)

    def oldest_retained_time(self) -> Optional[int]:
        """Return the first remembered second, or None before the first event."""
        with self._lock:
            newest = self._totals.newest
        if newest is None:
            return None
        return max(0, newest - self._bucket_count + 1) * self._bucket_seconds


class ConcurrentTallyService:
    """Bounded event counts for many simultaneous writers.

    Each writer thread is assigned one shard, and every shard has its own lock, so writers
    on different shards never wait for each other. A query adds up the shards.
    """

    _thread_state = threading.local()

    def __init__(self, bucket_seconds: int, bucket_count: int, parallelism: int = 8) -> None:
        _require_int("bucket_seconds", bucket_seconds, 1)
        _require_int("bucket_count", bucket_count, 1)
        _require_int("parallelism", parallelism, 1)
        self._bucket_seconds = bucket_seconds
        self._bucket_count = bucket_count
        self._shards = [_RunningTotals(bucket_count) for _ in range(parallelism)]
        self._locks = [threading.Lock() for _ in range(parallelism)]
        self._assignment_lock = threading.Lock()
        self._assigned = 0

    def _shard_index(self) -> int:
        """Return the calling thread's shard, assigned round-robin on first use."""
        index = getattr(self._thread_state, "index", None)
        if index is None:
            with self._assignment_lock:
                index = self._assigned % len(self._shards)
                self._assigned += 1
            self._thread_state.index = index
        return index

    def bump(self, timestamp: int) -> None:
        """Record one event in the calling thread's shard."""
        _require_int("timestamp", timestamp, 0)
        index = self._shard_index()
        with self._locks[index]:
            self._shards[index].add(timestamp // self._bucket_seconds)

    def query(self, start_time: int, end_time: int) -> int:
        """Return the number of events in every retained bucket that the range touches.

        All shard locks are taken in index order, so the result is a consistent snapshot
        and two queries cannot deadlock.
        """
        _require_range(start_time, end_time)
        low = start_time // self._bucket_seconds
        high = end_time // self._bucket_seconds
        for lock in self._locks:
            lock.acquire()
        try:
            return sum(shard.count(low, high) for shard in self._shards)
        finally:
            for lock in reversed(self._locks):
                lock.release()


def _system_clock() -> int:
    return int(time.time())


class CounterService:
    """Number of events in the trailing 60 minutes, with one-minute accuracy.

    Counts live in a fixed circular array with one slot per minute. The array covers the
    window plus max_skew_minutes, so a query may lag behind the newest event.
    """

    def __init__(self, clock: Optional[Callable[[], int]] = None, max_skew_minutes: int = 60) -> None:
        _require_int("max_skew_minutes", max_skew_minutes, 0)
        self._clock = clock if clock is not None else _system_clock
        self._max_skew = max_skew_minutes
        self._size = WINDOW_MINUTES + max_skew_minutes
        self._slot_minute = [-1] * self._size
        self._slot_count = [0] * self._size
        self._newest = -1
        self._lock = threading.Lock()

    def _current_minute(self) -> int:
        now = self._clock()
        _require_int("clock value", now, 0)
        return now // SECONDS_PER_MINUTE

    def bump(self) -> None:
        """Record one event at the current clock time."""
        with self._lock:
            minute = self._current_minute()
            if minute < self._newest - self._size:
                return
            self._newest = max(self._newest, minute)
            slot = minute % self._size
            if self._slot_minute[slot] != minute:
                self._slot_minute[slot] = minute
                self._slot_count[slot] = 0
            self._slot_count[slot] += 1

    def query(self) -> int:
        """Return the number of events in the current minute and the 59 before it.

        Raise ValueError when the clock is more than max_skew_minutes behind the newest
        event.
        """
        with self._lock:
            minute = self._current_minute()
            if minute < self._newest - self._max_skew:
                raise ValueError("the clock is too far behind the newest event")
            oldest = minute - WINDOW_MINUTES + 1
            return sum(
                count
                for held, count in zip(self._slot_minute, self._slot_count)
                if oldest <= held <= minute
            )

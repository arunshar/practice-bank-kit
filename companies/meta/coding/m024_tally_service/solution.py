"""Reference solution for m024: tally service."""
from __future__ import annotations

import threading
import time
from bisect import bisect_left, bisect_right, insort
from typing import Callable, List, Optional

SECONDS_PER_MINUTE = 60
WINDOW_MINUTES = 60


def _check_int(value: int, name: str, minimum: int) -> None:
    """Raise ValueError unless value is a plain int that is at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")


def _check_range(start_time: int, end_time: int) -> None:
    """Raise ValueError unless 0 <= start_time <= end_time, both plain ints."""
    _check_int(start_time, "start_time", 0)
    _check_int(end_time, "end_time", 0)
    if start_time > end_time:
        raise ValueError("start_time must not be after end_time")


class TallyService:
    """Count events exactly and keep the full history. Safe to call from many threads."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._times: List[int] = []  # sorted, one entry per event

    def bump(self, timestamp: int) -> None:
        """Record one event at timestamp (integer seconds, 0 or more).

        Events may arrive in any order, and equal timestamps are separate events.
        Raise ValueError when timestamp is negative or is not an integer.
        """
        _check_int(timestamp, "timestamp", 0)
        with self._lock:
            # insort lands at the end for in-order events, so nothing shifts.
            insort(self._times, timestamp)

    def query(self, start_time: int, end_time: int) -> int:
        """Return the number of events t with start_time <= t <= end_time.

        Raise ValueError when start_time > end_time, or when either one is
        negative or is not an integer.
        """
        _check_range(start_time, end_time)
        with self._lock:
            return bisect_right(self._times, end_time) - bisect_left(self._times, start_time)


class _PrefixRing:
    """Running totals for the newest `size` buckets. It has no lock of its own.

    For each retained bucket b, _totals[b % slots] is the number of accepted events in
    all buckets up to and including b. One extra slot holds the total just before the
    oldest retained bucket, so any retained range is a difference of two slots.
    """

    def __init__(self, size: int) -> None:
        self._size = size
        self._slots = size + 1
        self._totals = [0] * self._slots
        self.newest: Optional[int] = None

    def add(self, bucket: int) -> None:
        if self.newest is None:
            self.newest = bucket
        elif bucket > self.newest:
            # Time moved forward: the skipped buckets are empty, so they copy the total.
            total = self._totals[self.newest % self._slots]
            first = max(self.newest + 1, bucket - self._size)
            for b in range(first, bucket + 1):
                self._totals[b % self._slots] = total
            self.newest = bucket
        elif bucket <= self.newest - self._size:
            return  # The event is older than the retained period.
        # An event in the newest bucket touches one slot. A late one touches a few more.
        for b in range(bucket, self.newest + 1):
            self._totals[b % self._slots] += 1

    def count(self, low: int, high: int) -> int:
        """Return the events in buckets low to high, limited to the retained buckets."""
        if self.newest is None:
            return 0
        low = max(low, self.newest - self._size + 1)
        high = min(high, self.newest)
        if low > high:
            return 0
        return self._totals[high % self._slots] - self._totals[(low - 1) % self._slots]


class BoundedTallyService:
    """Count events with a fixed memory limit. Safe to call from many threads.

    Bucket i covers the seconds from i * bucket_seconds to (i + 1) * bucket_seconds - 1.
    The service retains bucket_count consecutive buckets, and the last of them is the
    newest bucket that has received an event. Older events are forgotten.
    """

    def __init__(self, bucket_seconds: int, bucket_count: int) -> None:
        """Raise ValueError unless both arguments are integers of at least 1."""
        _check_int(bucket_seconds, "bucket_seconds", 1)
        _check_int(bucket_count, "bucket_count", 1)
        self._width = bucket_seconds
        self._count = bucket_count
        self._ring = _PrefixRing(bucket_count)
        self._lock = threading.Lock()

    def bump(self, timestamp: int) -> None:
        """Record one event at timestamp (integer seconds, 0 or more).

        A late event is counted when its bucket is retained, and ignored otherwise.
        Raise ValueError when timestamp is negative or is not an integer.
        """
        _check_int(timestamp, "timestamp", 0)
        with self._lock:
            self._ring.add(timestamp // self._width)

    def query(self, start_time: int, end_time: int) -> int:
        """Return the number of events in every retained bucket that the range touches.

        The range includes both ends. With bucket_seconds = 1 the count is exact for the
        retained period. Raise ValueError for the same inputs as TallyService.query.
        """
        _check_range(start_time, end_time)
        with self._lock:
            return self._ring.count(start_time // self._width, end_time // self._width)

    def oldest_retained_time(self) -> Optional[int]:
        """Return the first second of the oldest retained bucket, never below 0.

        Return None before the first event. A query that starts earlier than this time
        may miss events that the service has forgotten.
        """
        with self._lock:
            newest = self._ring.newest
        if newest is None:
            return None
        return max(0, newest - self._count + 1) * self._width


class ConcurrentTallyService:
    """Give the same answers as BoundedTallyService, for many threads that write at once."""

    def __init__(self, bucket_seconds: int, bucket_count: int, parallelism: int = 8) -> None:
        """parallelism is the expected number of simultaneous writers.

        Raise ValueError unless all three arguments are integers of at least 1.
        """
        _check_int(bucket_seconds, "bucket_seconds", 1)
        _check_int(bucket_count, "bucket_count", 1)
        _check_int(parallelism, "parallelism", 1)
        self._width = bucket_seconds
        self._count = bucket_count
        self._rings = [_PrefixRing(bucket_count) for _ in range(parallelism)]
        self._locks = [threading.Lock() for _ in range(parallelism)]
        self._local = threading.local()
        self._assign_lock = threading.Lock()
        self._next_shard = 0

    def _shard(self) -> int:
        """Return this thread's shard. Threads receive shards in turn on first use."""
        shard = getattr(self._local, "shard", None)
        if shard is None:
            with self._assign_lock:
                shard = self._next_shard
                self._next_shard = (shard + 1) % len(self._rings)
            self._local.shard = shard
        return shard

    def bump(self, timestamp: int) -> None:
        """Record one event, with the same rules as BoundedTallyService.bump."""
        _check_int(timestamp, "timestamp", 0)
        shard = self._shard()
        with self._locks[shard]:
            self._rings[shard].add(timestamp // self._width)

    def query(self, start_time: int, end_time: int) -> int:
        """Return the same count as BoundedTallyService.query, over all threads' events.

        Every bump that returned before this call started is taken into account.
        """
        _check_range(start_time, end_time)
        # Every query takes the locks in index order, and a bump holds only one of them,
        # so no cycle of waiting threads can form.
        for lock in self._locks:
            lock.acquire()
        try:
            seen = [ring.newest for ring in self._rings if ring.newest is not None]
            if not seen:
                return 0
            # A quiet shard may still hold buckets that are too old for the whole service.
            low = max(start_time // self._width, max(seen) - self._count + 1)
            high = end_time // self._width
            return sum(ring.count(low, high) for ring in self._rings)
        finally:
            for lock in reversed(self._locks):
                lock.release()


def _wall_clock() -> int:
    return int(time.time())


class CounterService:
    """Count the events of the trailing 60 minutes, with one-minute accuracy.

    The time comes from clock, which returns integer seconds (0 or more). Second s is in
    minute s // 60. Safe to call from many threads.
    """

    def __init__(self, clock: Optional[Callable[[], int]] = None, max_skew_minutes: int = 60) -> None:
        """max_skew_minutes says how far a query may lag behind the newest event.

        Raise ValueError unless max_skew_minutes is an integer of at least 0.
        """
        _check_int(max_skew_minutes, "max_skew_minutes", 0)
        self._clock = _wall_clock if clock is None else clock
        self._skew = max_skew_minutes
        self._slots = WINDOW_MINUTES + max_skew_minutes
        self._minutes = [-1] * self._slots  # minute held by each slot, -1 if unused
        self._counts = [0] * self._slots
        self._newest = -1
        self._lock = threading.Lock()

    def _now_minute(self) -> int:
        now = self._clock()
        _check_int(now, "clock value", 0)
        return now // SECONDS_PER_MINUTE

    def bump(self) -> None:
        """Record one event at the current clock time.

        Ignore an event that is so old that no allowed query could count it.
        Raise ValueError when the clock value is negative or is not an integer.
        """
        with self._lock:
            # Read the clock under the lock. A thread that read it earlier and then waited
            # would bring an old minute, although the clock never moved back.
            minute = self._now_minute()
            if minute <= self._newest - self._slots:
                return
            self._newest = max(self._newest, minute)
            slot = minute % self._slots
            if self._minutes[slot] != minute:  # The slot holds an expired minute.
                self._minutes[slot] = minute
                self._counts[slot] = 0
            self._counts[slot] += 1

    def query(self) -> int:
        """Return the number of events in the current minute and the 59 minutes before it.

        Events later than the current minute are not counted. Raise ValueError when the
        current minute is more than max_skew_minutes before the newest event's minute,
        or when the clock value is negative or is not an integer.
        """
        with self._lock:
            minute = self._now_minute()
            if minute < self._newest - self._skew:
                raise ValueError("the clock is too far behind the newest event")
            # The number of slots is fixed, so this loop does constant work.
            return sum(
                count
                for held, count in zip(self._minutes, self._counts)
                if minute - WINDOW_MINUTES < held <= minute
            )

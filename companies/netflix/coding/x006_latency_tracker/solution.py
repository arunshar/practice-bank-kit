"""x006: Thread-safe latency tracker with a P99 query.

LatencyTracker             exact answers
WriteHeavyLatencyTracker   same answers, for a load that is mostly writes
ApproxLatencyTracker       approximate answers in memory that ignores traffic
"""

from __future__ import annotations

import math
import random
import threading
from bisect import bisect_left, bisect_right
from fractions import Fraction
from typing import Callable, Optional, Union

Percentile = Union[int, float]

#: ApproxLatencyTracker reports a latency below this value as 0.0.
MIN_TRACKABLE_LATENCY = 1e-9
#: ApproxLatencyTracker rejects a latency above this value.
MAX_TRACKABLE_LATENCY = 1e12
#: ApproxLatencyTracker rejects a relative_error below this value.
MIN_RELATIVE_ERROR = 1e-6


def _nearest_rank(count: int, percentile: Percentile) -> int:
    """Return ceil(percentile / 100 * count) without rounding error.

    count is a positive integer and percentile lies in (0, 100]. A float is
    read as the decimal that it prints as, so 99.9 means exactly 999/10.
    Raise ValueError for any other input.
    """
    _check_int("count", count)
    if count < 1:
        raise ValueError("count must be at least 1")
    if isinstance(percentile, bool) or not isinstance(percentile, (int, float)):
        raise ValueError("percentile must be a number")
    if not 0 < percentile <= 100:  # This comparison also rejects NaN.
        raise ValueError("percentile must be in (0, 100]")
    exact = Fraction(str(percentile)) if isinstance(percentile, float) else Fraction(percentile)
    return math.ceil(exact * count / 100)


class LatencyTracker:
    """Records latency samples and answers percentile queries, thread-safely.

    retention is the largest window that a query may ask for. "Now" is the
    largest timestamp recorded so far, or, when clock is given, the largest
    value that clock() has returned. empty_value is returned when the window
    holds no sample. Raise ValueError if retention is not a non-negative int.
    """

    def __init__(
        self,
        retention: int,
        clock: Optional[Callable[[], int]] = None,
        empty_value: float = math.nan,
    ) -> None:
        _check_span("retention", retention)
        self._retention = retention
        self._clock = clock
        self._empty_value = empty_value
        self._lock = threading.Lock()
        self._log = _SampleLog()
        self._now: Optional[int] = None

    def set_latency(self, timestamp: int, latency: float) -> None:
        """Record one sample.

        Samples may arrive in any timestamp order. A sample older than
        now - retention is ignored. Raise ValueError if timestamp is not an
        int, or if latency is not a finite number that is at least 0.
        """
        _check_sample(timestamp, latency)
        with self._lock:
            self._advance_now(timestamp)
            cutoff = self._now - self._retention
            if timestamp >= cutoff:
                self._log.add(timestamp, latency)
            self._log.evict_before(cutoff)

    def get_p99_latency(self, window_size: int) -> float:
        """Return the P99 of the samples in [now - window_size, now].

        Raise ValueError unless 0 <= window_size <= retention.
        """
        return self.get_percentile_latency(window_size, 99)

    def get_percentile_latency(self, window_size: int, percentile: Percentile) -> float:
        """Return the given percentile of the samples in [now - window_size, now].

        The answer is the sample at 1-indexed position
        ceil(percentile / 100 * N) in ascending order. Raise ValueError unless
        0 <= window_size <= retention and 0 < percentile <= 100.
        """
        _check_window(window_size, self._retention)
        _nearest_rank(1, percentile)  # Reject a bad percentile even when empty.
        with self._lock:
            self._advance_now(None)
            if self._now is None:
                return self._empty_value
            self._log.evict_before(self._now - self._retention)
            values = self._log.copy_window(self._now - window_size, self._now)
        # The copy is private to this call, so the slow part needs no lock.
        if not values:
            return self._empty_value
        return _select(values, _nearest_rank(len(values), percentile))

    def sample_count(self) -> int:
        """Return how many samples are held in memory at this moment."""
        with self._lock:
            return len(self._log)

    def _advance_now(self, timestamp: Optional[int]) -> None:
        """Move now forward. The caller holds the lock."""
        self._now = _later(self._now, self._clock() if self._clock else timestamp)


class WriteHeavyLatencyTracker:
    """Same contract as LatencyTracker, for a load that is mostly writes.

    writers is a positive int that says how many threads are expected to
    write at once. Raise ValueError for a bad retention or writers. If a clock
    is given, several threads may call it at the same moment.
    """

    def __init__(
        self,
        retention: int,
        writers: int = 8,
        clock: Optional[Callable[[], int]] = None,
        empty_value: float = math.nan,
    ) -> None:
        _check_span("retention", retention)
        _check_int("writers", writers)
        if writers < 1:
            raise ValueError("writers must be at least 1")
        self._retention = retention
        self._clock = clock
        self._empty_value = empty_value
        self._stripes = [_Stripe() for _ in range(writers)]
        self._local = threading.local()
        self._assign_lock = threading.Lock()
        self._assigned = 0

    def set_latency(self, timestamp: int, latency: float) -> None:
        """Record one sample, with the same rules as LatencyTracker."""
        _check_sample(timestamp, latency)
        stripe = self._my_stripe()
        with stripe.lock:
            stripe.now = _later(stripe.now, self._clock() if self._clock else timestamp)
            # stripe.now never exceeds the global now, so this cutoff is safe:
            # it can keep a sample too long, but it cannot drop one too early.
            cutoff = stripe.now - self._retention
            if timestamp >= cutoff:
                stripe.log.add(timestamp, latency)
            stripe.log.evict_before(cutoff)

    def get_p99_latency(self, window_size: int) -> float:
        """Return the P99 of the samples in [now - window_size, now].

        Raise ValueError unless 0 <= window_size <= retention.
        """
        return self.get_percentile_latency(window_size, 99)

    def get_percentile_latency(self, window_size: int, percentile: Percentile) -> float:
        """Return a percentile, with the same rules as LatencyTracker."""
        _check_window(window_size, self._retention)
        _nearest_rank(1, percentile)
        # Every reader takes the locks in index order, and a writer holds only
        # one, so there is no cycle of waiting threads. Holding all of them at
        # once makes the copy a true snapshot across stripes.
        for stripe in self._stripes:
            stripe.lock.acquire()
        try:
            now = self._clock() if self._clock else None
            for stripe in self._stripes:
                now = _later(now, stripe.now)
            if now is None:
                return self._empty_value
            values: list[float] = []
            for stripe in self._stripes:
                stripe.now = now
                stripe.log.evict_before(now - self._retention)
                values += stripe.log.copy_window(now - window_size, now)
        finally:
            for stripe in reversed(self._stripes):
                stripe.lock.release()
        if not values:
            return self._empty_value
        return _select(values, _nearest_rank(len(values), percentile))

    def sample_count(self) -> int:
        """Return how many samples are held in memory, summed over all threads.

        A query must leave no sample older than now - retention in memory.
        """
        total = 0
        for stripe in self._stripes:
            with stripe.lock:
                total += len(stripe.log)
        return total

    def _my_stripe(self) -> _Stripe:
        """Give each new thread the next stripe in turn, then remember it."""
        stripe = getattr(self._local, "stripe", None)
        if stripe is None:
            with self._assign_lock:
                stripe = self._stripes[self._assigned % len(self._stripes)]
                self._assigned += 1
            self._local.stripe = stripe
        return stripe


class ApproxLatencyTracker:
    """Percentile queries in memory that does not depend on the sample count.

    "Now" is the largest timestamp recorded so far. Time is divided into
    buckets [k * bucket_width, (k + 1) * bucket_width), and a query covers
    every bucket that touches [now - window_size, now]. An answer differs from
    the exact percentile of the covered samples by at most relative_error
    times that percentile, apart from float rounding. A percentile below MIN_TRACKABLE_LATENCY is
    reported as 0.0.
    Raise ValueError unless retention is a non-negative int, bucket_width is a
    positive int and MIN_RELATIVE_ERROR <= relative_error < 1.
    """

    def __init__(
        self,
        retention: int,
        bucket_width: int = 1,
        relative_error: float = 0.01,
        empty_value: float = math.nan,
    ) -> None:
        _check_span("retention", retention)
        _check_int("bucket_width", bucket_width)
        if bucket_width < 1:
            raise ValueError("bucket_width must be at least 1")
        # Near 1e-16 gamma would round to 1, and the bins would have no width.
        if not MIN_RELATIVE_ERROR <= relative_error < 1:
            raise ValueError("relative_error must be in [MIN_RELATIVE_ERROR, 1)")
        self._retention = retention
        self._width = bucket_width
        self._empty_value = empty_value
        self._gamma = (1 + relative_error) / (1 - relative_error)
        self._log_gamma = math.log(self._gamma)
        self._lock = threading.Lock()
        self._now: Optional[int] = None
        self._oldest: Optional[int] = None  # Index of the oldest kept bucket.
        self._buckets: dict[int, dict[Optional[int], int]] = {}

    def set_latency(self, timestamp: int, latency: float) -> None:
        """Record one sample.

        A sample whose whole bucket is older than now - retention is ignored.
        Raise ValueError for a bad timestamp, or if latency is not a number in
        [0, MAX_TRACKABLE_LATENCY].
        """
        _check_sample(timestamp, latency)
        if latency > MAX_TRACKABLE_LATENCY:
            raise ValueError("latency is above MAX_TRACKABLE_LATENCY")
        # Bin i holds the values in (gamma**(i - 1), gamma**i]. None is zero.
        value_bin = None
        if latency >= MIN_TRACKABLE_LATENCY:
            value_bin = math.ceil(math.log(latency) / self._log_gamma)
        index = timestamp // self._width
        with self._lock:
            self._now = _later(self._now, timestamp)
            oldest = (self._now - self._retention) // self._width
            if oldest != self._oldest:  # Scan only when the edge has moved.
                self._oldest = oldest
                for old in [k for k in self._buckets if k < oldest]:
                    del self._buckets[old]
            if index >= oldest:
                counts = self._buckets.setdefault(index, {})
                counts[value_bin] = counts.get(value_bin, 0) + 1

    def get_p99_latency(self, window_size: int) -> float:
        """Return the approximate P99 of the covered samples.

        Raise ValueError unless 0 <= window_size <= retention.
        """
        return self.get_percentile_latency(window_size, 99)

    def get_percentile_latency(self, window_size: int, percentile: Percentile) -> float:
        """Return the approximate percentile of the covered samples.

        Raise ValueError unless 0 <= window_size <= retention and
        0 < percentile <= 100.
        """
        _check_window(window_size, self._retention)
        _nearest_rank(1, percentile)
        merged: dict[Optional[int], int] = {}
        with self._lock:
            if self._now is None:
                return self._empty_value
            first = (self._now - window_size) // self._width
            for index, counts in self._buckets.items():
                if index >= first:
                    for value_bin, count in counts.items():
                        merged[value_bin] = merged.get(value_bin, 0) + count
        # The newest sample is always covered, so merged is not empty here.
        remaining = _nearest_rank(sum(merged.values()), percentile)
        remaining -= merged.pop(None, 0)
        if remaining <= 0:
            return 0.0
        for value_bin in sorted(merged):
            remaining -= merged[value_bin]
            if remaining <= 0:
                # This point has equal relative distance to both bin edges.
                return 2 * self._gamma ** value_bin / (self._gamma + 1)
        raise AssertionError("the rank never exceeds the number of samples")

    def stored_count(self) -> int:
        """Return how many separate counters are held in memory now."""
        with self._lock:
            return sum(len(counts) for counts in self._buckets.values())


# --------------------------------------------------------------------------
# Private helpers
# --------------------------------------------------------------------------


class _SampleLog:
    """Samples in timestamp order. It has no lock, so the caller must hold one.

    The live samples are at positions [_head, len). Eviction only moves _head,
    and the dead prefix is cut once it is more than half of the list, so each
    sample pays for O(1) moves.
    """

    def __init__(self) -> None:
        self._times: list[int] = []
        self._latencies: list[float] = []
        self._head = 0

    def __len__(self) -> int:
        return len(self._times) - self._head

    def add(self, timestamp: int, latency: float) -> None:
        # An in-order sample lands at the end, so nothing shifts.
        position = bisect_right(self._times, timestamp, self._head)
        self._times.insert(position, timestamp)
        self._latencies.insert(position, latency)

    def evict_before(self, cutoff: int) -> None:
        """Drop every sample with timestamp < cutoff."""
        times = self._times
        while self._head < len(times) and times[self._head] < cutoff:
            self._head += 1
        if self._head * 2 > len(times):
            del self._times[: self._head]
            del self._latencies[: self._head]
            self._head = 0

    def copy_window(self, first: int, last: int) -> list[float]:
        """Return the latencies with first <= timestamp <= last."""
        start = bisect_left(self._times, first, self._head)
        stop = bisect_right(self._times, last, start)
        return self._latencies[start:stop]


class _Stripe:
    """One lock with the samples that it protects."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.log = _SampleLog()
        self.now: Optional[int] = None


def _select(values: list[float], rank: int) -> float:
    """Return the rank-th smallest value, 1-indexed, by quickselect."""
    while True:
        pivot = values[random.randrange(len(values))]
        smaller = [v for v in values if v < pivot]
        if rank <= len(smaller):
            values = smaller
            continue
        larger = [v for v in values if v > pivot]
        not_larger = len(values) - len(larger)
        if rank <= not_larger:  # The rank falls among the copies of pivot.
            return pivot
        rank -= not_larger
        values = larger


def _later(a: Optional[int], b: Optional[int]) -> Optional[int]:
    """Return the larger time, where None means that no time is known."""
    if a is None or b is None:
        return b if a is None else a
    return max(a, b)


def _check_int(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int")


def _check_span(name: str, value: int) -> None:
    _check_int(name, value)
    if value < 0:
        raise ValueError(f"{name} must not be negative")


def _check_window(window_size: int, retention: int) -> None:
    _check_span("window_size", window_size)
    if window_size > retention:
        raise ValueError("window_size must not exceed retention")


def _check_sample(timestamp: int, latency: float) -> None:
    _check_int("timestamp", timestamp)
    if isinstance(latency, bool) or not isinstance(latency, (int, float)):
        raise ValueError("latency must be a number")
    try:
        finite = math.isfinite(latency)
    except OverflowError:  # An int that is too large for a float.
        finite = False
    if not finite or latency < 0:
        raise ValueError("latency must be finite and at least 0")

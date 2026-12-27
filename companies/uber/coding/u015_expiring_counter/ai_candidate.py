"""Expiring counters: every copy of an element lives for a fixed number of seconds.

Counter            timestamps are passed in, one record per live copy
HighRateCounter    timestamps are passed in, copies grouped by second and element
ConcurrentCounter  reads its own clock and is safe to call from many threads

All three classes answer in amortized constant time and free memory as copies expire.
"""
from __future__ import annotations

import threading
import time
from collections import deque
from typing import Callable


def _require_positive_int(name: str, value: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


def _require_element(element: str) -> None:
    if not isinstance(element, str) or element == "":
        raise ValueError(f"element must be a non-empty string, got {element!r}")


class _Timeline:
    """Validates caller-supplied timestamps and remembers the latest one."""

    def __init__(self) -> None:
        self._latest = 1

    def advance(self, timestamp: int) -> None:
        """Move to `timestamp`, which must not be earlier than the latest one."""
        _require_positive_int("timestamp", timestamp)
        if timestamp < self._latest:
            raise ValueError(f"timestamp {timestamp} is before the latest one, {self._latest}")
        self._latest = timestamp


class Counter:
    """Counts the copies that are younger than `window` seconds."""

    def __init__(self, window: int) -> None:
        _require_positive_int("window", window)
        self._window = window
        self._timeline = _Timeline()
        self._queue: deque[tuple[int, str]] = deque()
        self._live: dict[str, int] = {}

    def _move_to(self, timestamp: int) -> None:
        """Advance the time and remove the copies that have expired."""
        self._timeline.advance(timestamp)
        while self._queue and timestamp - self._queue[0][0] >= self._window:
            _, element = self._queue.popleft()
            self._live[element] -= 1
            if self._live[element] == 0:
                del self._live[element]

    def put(self, timestamp: int, element: str) -> None:
        """Add one copy of `element` at `timestamp`."""
        _require_element(element)
        self._move_to(timestamp)
        self._queue.append((timestamp, element))
        self._live[element] = self._live.get(element, 0) + 1

    def getCount(self, timestamp: int, element: str) -> int:
        """Return how many copies of `element` are live at `timestamp`."""
        _require_element(element)
        self._move_to(timestamp)
        return self._live.get(element, 0)

    def getTotalCount(self, timestamp: int) -> int:
        """Return how many copies are live at `timestamp`, over all elements."""
        self._move_to(timestamp)
        return len(self._queue)


class _SecondBuckets:
    """Live copies grouped by second, with a running count for each element."""

    def __init__(self, window: int) -> None:
        self._window = window
        self._buckets: deque[tuple[int, dict[str, int]]] = deque()
        self._live: dict[str, int] = {}

    def _expire(self, now: int) -> None:
        while self._buckets and now - self._buckets[0][0] >= self._window:
            _, bucket = self._buckets.popleft()
            for element, copies in bucket.items():
                self._live[element] -= copies
                if self._live[element] == 0:
                    del self._live[element]

    def add(self, now: int, element: str, copies: int = 1) -> None:
        """Add `copies` copies of `element` to the bucket for second `now`."""
        self._expire(now)
        _require_positive_int("copies", copies)
        if not self._buckets or self._buckets[-1][0] != now:
            self._buckets.append((now, {}))
        bucket = self._buckets[-1][1]
        bucket[element] = bucket.get(element, 0) + copies
        self._live[element] = self._live.get(element, 0) + copies

    def count(self, now: int, element: str) -> int:
        """Return the live copies of `element` at second `now`."""
        self._expire(now)
        return self._live.get(element, 0)

    def total(self, now: int) -> int:
        """Return the live copies of all elements at second `now`."""
        self._expire(now)
        return sum(self._live.values())


class HighRateCounter:
    """Same contract as Counter, with memory bounded by distinct (second, element) pairs."""

    def __init__(self, window: int) -> None:
        _require_positive_int("window", window)
        self._timeline = _Timeline()
        self._buckets = _SecondBuckets(window)

    def put(self, timestamp: int, element: str, copies: int = 1) -> None:
        """Add `copies` copies of `element` at `timestamp`."""
        _require_element(element)
        self._timeline.advance(timestamp)
        self._buckets.add(timestamp, element, copies)

    def getCount(self, timestamp: int, element: str) -> int:
        """Return how many copies of `element` are live at `timestamp`."""
        _require_element(element)
        self._timeline.advance(timestamp)
        return self._buckets.count(timestamp, element)

    def getTotalCount(self, timestamp: int) -> int:
        """Return how many copies are live at `timestamp`, over all elements."""
        self._timeline.advance(timestamp)
        return self._buckets.total(timestamp)


class _Shard:
    """One independently locked part of a ConcurrentCounter."""

    def __init__(self, window: int, clock: Callable[[], float]) -> None:
        self._lock = threading.Lock()
        self._clock = clock
        self._latest: int | None = None
        self._buckets = _SecondBuckets(window)

    def _current_second(self) -> int:
        """Return the current whole second, never earlier than a previous result."""
        second = int(self._clock())
        if self._latest is None or second > self._latest:
            self._latest = second
        return self._latest

    def add(self, element: str) -> None:
        with self._lock:
            self._buckets.add(self._current_second(), element)

    def count(self, element: str) -> int:
        with self._lock:
            return self._buckets.count(self._current_second(), element)

    def total(self) -> int:
        with self._lock:
            return self._buckets.total(self._current_second())


class ConcurrentCounter:
    """Thread-safe counter that spreads its writers over `parallelism` shards."""

    def __init__(self, window: int, clock: Callable[[], float] = time.monotonic,
                 parallelism: int = 8) -> None:
        _require_positive_int("window", window)
        _require_positive_int("parallelism", parallelism)
        self._shards = [_Shard(window, clock) for _ in range(parallelism)]
        self._assigned = 0
        self._assign_lock = threading.Lock()
        self._local = threading.local()

    def _shard_for_this_thread(self) -> _Shard:
        """Return the calling thread's shard, assigned round robin on first use."""
        if not hasattr(self._local, "shard"):
            with self._assign_lock:
                self._local.shard = self._shards[self._assigned % len(self._shards)]
                self._assigned += 1
        return self._local.shard

    def put(self, element: str) -> None:
        """Add one copy of `element` at the current second."""
        _require_element(element)
        self._shard_for_this_thread().add(element)

    def get_count(self, element: str) -> int:
        """Return how many copies of `element` are live at the current second."""
        _require_element(element)
        return sum(shard.count(element) for shard in self._shards)

    def get_total_count(self) -> int:
        """Return how many copies are live at the current second, over all elements."""
        return sum(shard.total() for shard in self._shards)

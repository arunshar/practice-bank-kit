"""Counter whose entries expire after a time window: base problem and variants."""
from __future__ import annotations

import itertools
import math
import threading
import time
from collections import deque
from typing import Callable


def _check_positive_int(name: str, value: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1, got {value!r}")


def _check_element(element: str) -> None:
    if not isinstance(element, str) or not element:
        raise ValueError(f"element must be a non-empty string, got {element!r}")


def _check_time(timestamp: int, latest: int) -> None:
    _check_positive_int("timestamp", timestamp)
    if timestamp < latest:
        raise ValueError(f"timestamp {timestamp} is earlier than {latest}")


class Counter:
    """Base problem: count the copies whose age is less than `window` seconds."""

    def __init__(self, window: int) -> None:
        _check_positive_int("window", window)
        self._window = window
        self._latest = 1
        self._entries: deque[tuple[int, str]] = deque()  # live copies, oldest first
        self._counts: dict[str, int] = {}                # live copies per element, never zero

    def _advance(self, timestamp: int) -> None:
        """Move the time to `timestamp` and drop every copy that has expired."""
        _check_time(timestamp, self._latest)
        self._latest = timestamp
        while self._entries and timestamp - self._entries[0][0] >= self._window:
            _, element = self._entries.popleft()
            if self._counts[element] == 1:
                del self._counts[element]  # a zero left behind would leak memory
            else:
                self._counts[element] -= 1

    def put(self, timestamp: int, element: str) -> None:
        """Add one copy of `element` at `timestamp`. Raise ValueError for bad input."""
        _check_element(element)
        self._advance(timestamp)  # expiring here bounds memory even with no queries
        self._entries.append((timestamp, element))
        self._counts[element] = self._counts.get(element, 0) + 1

    def getCount(self, timestamp: int, element: str) -> int:
        """Return the number of live copies of `element` at `timestamp`."""
        _check_element(element)
        self._advance(timestamp)
        return self._counts.get(element, 0)

    def getTotalCount(self, timestamp: int) -> int:
        """Return the number of live copies of all elements at `timestamp`."""
        self._advance(timestamp)
        return len(self._entries)


class _Buckets:
    """One bucket per active second. The caller supplies seconds that never decrease."""

    def __init__(self, window: int) -> None:
        self._window = window
        self._buckets: deque[tuple[int, dict[str, int]]] = deque()  # oldest first
        self._counts: dict[str, int] = {}  # sum of all buckets, per element, never zero
        self._total = 0                    # sum of all buckets

    def expire(self, now: int) -> None:
        """Drop every bucket whose age has reached the window."""
        while self._buckets and now - self._buckets[0][0] >= self._window:
            _, bucket = self._buckets.popleft()
            for element, copies in bucket.items():
                left = self._counts[element] - copies
                if left:
                    self._counts[element] = left
                else:
                    del self._counts[element]
                self._total -= copies

    def add(self, now: int, element: str, copies: int) -> None:
        self.expire(now)
        if not self._buckets or self._buckets[-1][0] != now:
            self._buckets.append((now, {}))
        bucket = self._buckets[-1][1]
        bucket[element] = bucket.get(element, 0) + copies
        self._counts[element] = self._counts.get(element, 0) + copies
        self._total += copies

    def count(self, now: int, element: str) -> int:
        self.expire(now)
        return self._counts.get(element, 0)

    def total(self, now: int) -> int:
        self.expire(now)
        return self._total


class HighRateCounter:
    """Variant 1: the same contract as Counter, for very many puts per second."""

    def __init__(self, window: int) -> None:
        _check_positive_int("window", window)
        self._latest = 1
        self._live = _Buckets(window)

    def _accept(self, timestamp: int) -> None:
        _check_time(timestamp, self._latest)
        self._latest = timestamp

    def put(self, timestamp: int, element: str, copies: int = 1) -> None:
        """Add `copies` copies of `element` at `timestamp`. Raise ValueError for bad input."""
        _check_element(element)
        _check_positive_int("copies", copies)
        self._accept(timestamp)
        self._live.add(timestamp, element, copies)

    def getCount(self, timestamp: int, element: str) -> int:
        """Return the number of live copies of `element` at `timestamp`."""
        _check_element(element)
        self._accept(timestamp)
        return self._live.count(timestamp, element)

    def getTotalCount(self, timestamp: int) -> int:
        """Return the number of live copies of all elements at `timestamp`."""
        self._accept(timestamp)
        return self._live.total(timestamp)


class _Shard:
    """Buckets with their own lock and their own latest second."""

    def __init__(self, window: int, clock: Callable[[], float]) -> None:
        self._lock = threading.Lock()
        self._clock = clock
        self._latest: int | None = None
        self._live = _Buckets(window)

    def _now(self) -> int:
        """Read the clock in whole seconds. The caller must hold the lock."""
        now = math.floor(self._clock())
        # If the clock steps back, stay at the latest second so the buckets stay in order.
        self._latest = now if self._latest is None else max(self._latest, now)
        return self._latest

    def add(self, element: str) -> None:
        with self._lock:  # the clock read and the update are one step
            self._live.add(self._now(), element, 1)

    def count(self, element: str) -> int:
        with self._lock:
            return self._live.count(self._now(), element)

    def total(self) -> int:
        with self._lock:
            return self._live.total(self._now())


class ConcurrentCounter:
    """Variant 2: the object reads the clock itself, and many threads may call it."""

    def __init__(self, window: int, clock: Callable[[], float] = time.monotonic,
                 parallelism: int = 8) -> None:
        _check_positive_int("window", window)
        _check_positive_int("parallelism", parallelism)
        self._shards = [_Shard(window, clock) for _ in range(parallelism)]
        self._next_shard = itertools.count()
        self._assign_lock = threading.Lock()
        self._local = threading.local()

    def _my_shard(self) -> _Shard:
        # Each thread gets one shard, dealt round robin on its first write.
        shard = getattr(self._local, "shard", None)
        if shard is None:
            with self._assign_lock:
                shard = self._shards[next(self._next_shard) % len(self._shards)]
            self._local.shard = shard
        return shard

    def put(self, element: str) -> None:
        """Add one copy of `element` at the current second."""
        _check_element(element)
        self._my_shard().add(element)

    def get_count(self, element: str) -> int:
        """Return the number of live copies of `element` at the current second."""
        _check_element(element)
        return sum(shard.count(element) for shard in self._shards)

    def get_total_count(self) -> int:
        """Return the number of live copies of all elements at the current second."""
        return sum(shard.total() for shard in self._shards)

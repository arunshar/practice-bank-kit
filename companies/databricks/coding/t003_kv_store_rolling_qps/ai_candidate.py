"""Rolling load counters and a key-value store that reports its own put and get QPS.

Every counter groups hits by whole second, so memory follows the number of active
seconds and not the number of hits.
"""
from __future__ import annotations

import itertools
import math
import threading
import time
from bisect import bisect_right
from collections import deque
from typing import Any, Callable, Hashable

DEFAULT_WINDOW_SECONDS = 300
MAX_WINDOW_SECONDS = 10**9
NANOS_PER_SECOND = 10**9
SHARD_COUNT = 8


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_window(seconds: int, limit: int = MAX_WINDOW_SECONDS) -> None:
    if not _is_int(seconds) or not 1 <= seconds <= limit:
        raise ValueError(f"window must be an integer in 1..{limit}, got {seconds!r}")


class _Timeline:
    """Tracks the latest timestamp and rejects bad or decreasing ones."""

    def __init__(self) -> None:
        self.latest = 0

    def advance(self, timestamp: int) -> None:
        if not _is_int(timestamp) or timestamp < 0:
            raise ValueError(f"timestamp must be an integer >= 0, got {timestamp!r}")
        if timestamp < self.latest:
            raise ValueError(f"timestamp {timestamp} is earlier than {self.latest}")
        self.latest = timestamp


class HitCounter:
    """Counts hits and answers load queries for any window up to `max_window` seconds.

    Each active second stores the number of hits recorded before it. A query is one
    binary search and one subtraction.
    """

    def __init__(self, max_window: int = MAX_WINDOW_SECONDS) -> None:
        _validate_window(max_window)
        self._max_window = max_window
        self._timeline = _Timeline()
        self._seconds: list[int] = []
        self._hits_before: list[int] = []
        self._head = 0
        self._total = 0

    def hit(self, timestamp: int) -> None:
        """Record one hit at `timestamp`."""
        self._timeline.advance(timestamp)
        if not self._seconds or self._seconds[-1] != timestamp:
            self._seconds.append(timestamp)
            self._hits_before.append(self._total)
            self._compact(timestamp)
        self._total += 1

    def _compact(self, now: int) -> None:
        """Skip expired seconds, and free them once they fill half of the lists."""
        cutoff = now - self._max_window
        while self._seconds[self._head] <= cutoff:
            self._head += 1
        if self._head * 2 >= len(self._seconds):
            del self._seconds[:self._head]
            del self._hits_before[:self._head]
            self._head = 0

    def get_load(self, seconds: int, now: int | None = None) -> int:
        """Return the number of hits in (now - seconds, now].

        `now` defaults to the latest time the counter has seen.
        """
        _validate_window(seconds, self._max_window)
        if now is not None:
            self._timeline.advance(now)
        cutoff = self._timeline.latest - seconds
        index = bisect_right(self._seconds, cutoff, lo=self._head)
        if index == len(self._seconds):
            return 0
        return self._total - self._hits_before[index]

    def get_qps(self, seconds: int, now: int | None = None) -> float:
        """Return the average number of hits per second over the last `seconds` seconds."""
        return self.get_load(seconds, now) / seconds


def effective_window(now: int, start: int, window: int) -> int:
    """Return the span to report on: the time since `start`, clamped to 1..window."""
    return min(max(1, now - start), window)


class KeyValueStore:
    """In-memory key-value store that reports put QPS and get QPS separately.

    `clock()` returns the current time in seconds and is the only source of time.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic,
                 window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _validate_window(window_seconds)
        self._clock = clock
        self._window = window_seconds
        self._data: dict[Hashable, Any] = {}
        self._puts = HitCounter(window_seconds)
        self._gets = HitCounter(window_seconds)
        self._start: int | None = None
        self._latest = 0

    def _now(self) -> int:
        """Return the current whole second. It never decreases."""
        self._latest = max(self._latest, math.floor(self._clock()))
        return self._latest

    def _record(self, counter: HitCounter) -> None:
        now = self._now()
        if self._start is None:
            self._start = now
        counter.hit(now)

    def _rate(self, counter: HitCounter) -> float:
        now = self._now()
        if self._start is None:
            return 0.0
        load = counter.get_load(self._window, now)
        return load / effective_window(now, self._start, self._window)

    def put(self, key: Hashable, value: Any) -> None:
        """Store `value` under `key` and count one write."""
        self._data[key] = value
        self._record(self._puts)

    def get(self, key: Hashable) -> Any:
        """Return the value under `key`, or None if it is missing. Counts one read."""
        value = self._data.get(key)
        self._record(self._gets)
        return value

    def delete(self, key: Hashable) -> bool:
        """Remove `key` and return whether it was present. Counts as neither read nor write."""
        removed = self._data.pop(key, None)
        return removed is not None

    def put_qps(self) -> float:
        """Return the write QPS over the effective window."""
        return self._rate(self._puts)

    def get_qps(self) -> float:
        """Return the read QPS over the effective window."""
        return self._rate(self._gets)


class RecentHitCounter:
    """Counts the hits of the last `window_seconds` seconds with a deque of per-second groups."""

    def __init__(self, window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _validate_window(window_seconds)
        self._window = window_seconds
        self._timeline = _Timeline()
        self._groups: deque[list[int]] = deque()  # [second, count]
        self._total = 0

    def _move_to(self, now: int) -> None:
        self._timeline.advance(now)
        while self._groups and self._groups[0][0] <= now - self._window:
            self._total -= self._groups.popleft()[1]

    def hit(self, timestamp: int) -> None:
        """Record one hit at `timestamp`."""
        self._move_to(timestamp)
        if self._groups and self._groups[-1][0] == timestamp:
            self._groups[-1][1] += 1
        else:
            self._groups.append([timestamp, 1])
        self._total += 1

    def getHits(self, timestamp: int) -> int:
        """Return the number of hits in the window that ends at `timestamp`."""
        self._move_to(timestamp)
        return self._total


class _RingBuffer:
    """One slot per second of the window, plus a running total."""

    def __init__(self, window_seconds: int) -> None:
        self._window = window_seconds
        self._slots = [0] * window_seconds
        self._total = 0
        self._latest = 0

    def _advance(self, second: int) -> None:
        """Move the ring to `second` and clear the slots that expired on the way."""
        if second - self._latest >= self._window:
            self._slots = [0] * self._window
            self._total = 0
        else:
            for passed in range(self._latest + 1, second):
                slot = passed % self._window
                self._total -= self._slots[slot]
                self._slots[slot] = 0
        self._latest = second

    def add(self, second: int) -> None:
        self._advance(second)
        self._slots[second % self._window] += 1
        self._total += 1

    def total(self, second: int) -> int:
        self._advance(second)
        return self._total


class RecentHitCounterAlternative:
    """Same contract as RecentHitCounter, built on a fixed-size ring buffer."""

    def __init__(self, window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _validate_window(window_seconds)
        self._timeline = _Timeline()
        self._ring = _RingBuffer(window_seconds)

    def hit(self, timestamp: int) -> None:
        """Record one hit at `timestamp`."""
        self._timeline.advance(timestamp)
        self._ring.add(timestamp)

    def getHits(self, timestamp: int) -> int:
        """Return the number of hits in the window that ends at `timestamp`."""
        self._timeline.advance(timestamp)
        return self._ring.total(timestamp)


class LatencyWindow:
    """Average duration of the calls that finished in the last `window_seconds` seconds."""

    def __init__(self, window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _validate_window(window_seconds)
        self._window = window_seconds
        self._timeline = _Timeline()
        self._groups: deque[list[int]] = deque()  # [second, count, duration sum]
        self._count = 0
        self._sum = 0

    def _move_to(self, now: int) -> None:
        self._timeline.advance(now)
        while self._groups and self._groups[0][0] <= now - self._window:
            _, count, duration_sum = self._groups.popleft()
            self._count -= count
            self._sum -= duration_sum

    def record(self, timestamp: int, duration: int) -> None:
        """Record a call that finished at `timestamp` and took `duration` time units."""
        if not _is_int(duration) or duration < 0:
            raise ValueError(f"duration must be an integer >= 0, got {duration!r}")
        self._move_to(timestamp)
        if not self._groups or self._groups[-1][0] != timestamp:
            self._groups.append([timestamp, 0, 0])
        group = self._groups[-1]
        group[1] += 1
        group[2] += duration
        self._count += 1
        self._sum += duration

    def average(self, timestamp: int) -> float | None:
        """Return the mean duration in the window, or None if it holds no call."""
        self._move_to(timestamp)
        if self._count == 0:
            return None
        return self._sum / self._count


class LatencyKeyValueStore:
    """Key-value store that reports the average latency of its recent puts and gets.

    `clock_ns()` returns the current time in whole nanoseconds.
    """

    def __init__(self, clock_ns: Callable[[], int] = time.monotonic_ns,
                 window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        self._clock_ns = clock_ns
        self._data: dict[Hashable, Any] = {}
        self._puts = LatencyWindow(window_seconds)
        self._gets = LatencyWindow(window_seconds)
        self._latest = 0

    def _now(self) -> int:
        self._latest = max(self._latest, self._clock_ns())
        return self._latest

    def _finish(self, window: LatencyWindow, started: int) -> None:
        ended = self._now()
        window.record(ended // NANOS_PER_SECOND, ended - started)

    def put(self, key: Hashable, value: Any) -> None:
        """Store `value` under `key` and record the latency of the call."""
        started = self._now()
        self._data[key] = value
        self._finish(self._puts, started)

    def get(self, key: Hashable) -> Any:
        """Return the value under `key` or None, and record the latency of the call."""
        started = self._now()
        value = self._data.get(key)
        self._finish(self._gets, started)
        return value

    def average_put_ns(self) -> float | None:
        """Return the mean put latency in nanoseconds, or None without recent puts."""
        return self._puts.average(self._now() // NANOS_PER_SECOND)

    def average_get_ns(self) -> float | None:
        """Return the mean get latency in nanoseconds, or None without recent gets."""
        return self._gets.average(self._now() // NANOS_PER_SECOND)


class _Shard:
    """A ring buffer with its own lock. The lock also covers the clock reading."""

    def __init__(self, window_seconds: int, clock: Callable[[], float]) -> None:
        self._lock = threading.Lock()
        self._clock = clock
        self._ring = _RingBuffer(window_seconds)
        self._latest = 0

    def _now(self) -> int:
        self._latest = max(self._latest, math.floor(self._clock()))
        return self._latest

    def add(self) -> None:
        with self._lock:
            self._ring.add(self._now())

    def total(self) -> int:
        with self._lock:
            return self._ring.total(self._now())


class ConcurrentHitCounter:
    """Thread-safe hit counter. Each thread writes to one shard, and a read sums all shards."""

    def __init__(self, clock: Callable[[], float] = time.monotonic,
                 window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _validate_window(window_seconds)
        self._shards = [_Shard(window_seconds, clock) for _ in range(SHARD_COUNT)]
        self._assign_lock = threading.Lock()
        self._next_shard = itertools.cycle(self._shards)
        self._local = threading.local()

    def _shard(self) -> _Shard:
        shard = getattr(self._local, "shard", None)
        if shard is None:
            with self._assign_lock:
                shard = next(self._next_shard)
            self._local.shard = shard
        return shard

    def hit(self) -> None:
        """Record one hit at the current second."""
        self._shard().add()

    def get_load(self) -> int:
        """Return the number of hits in the last `window_seconds` whole seconds."""
        return sum(shard.total() for shard in self._shards)

"""Key-value store with rolling put and get QPS: base problem and variants."""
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
_NANOS_PER_SECOND = 10**9
_LANES = 8


def _check_window(seconds: int, largest: int = MAX_WINDOW_SECONDS) -> None:
    """Reject a window that is not a whole number of seconds in 1..largest."""
    # bool is a subclass of int, so it needs its own test.
    if isinstance(seconds, bool) or not isinstance(seconds, int) or not 1 <= seconds <= largest:
        raise ValueError(f"window must be an integer in 1..{largest}, got {seconds!r}")


class _OrderGuard:
    """Checks that timestamps are integers of at least 0 that never decrease."""

    def __init__(self) -> None:
        self.latest = 0

    def accept(self, timestamp: int) -> None:
        if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp < 0:
            raise ValueError(f"timestamp must be an integer of at least 0, got {timestamp!r}")
        if timestamp < self.latest:
            raise ValueError(f"timestamp {timestamp} is earlier than {self.latest}")
        self.latest = timestamp


class HitCounter:
    """Record hits, and report the load and QPS of any window up to `max_window` seconds."""

    def __init__(self, max_window: int = MAX_WINDOW_SECONDS) -> None:
        _check_window(max_window)
        self._max_window = max_window
        self._order = _OrderGuard()
        # Entry i describes one active second: _seconds[i] is that second, and
        # _before[i] is the number of hits recorded before it. Entries below _head expired.
        self._seconds: list[int] = []
        self._before: list[int] = []
        self._head = 0
        self._total = 0  # every hit ever recorded, expired hits included

    def hit(self, timestamp: int) -> None:
        """Record one hit at `timestamp`. Raise ValueError for a bad or earlier timestamp."""
        self._order.accept(timestamp)
        if not self._seconds or self._seconds[-1] != timestamp:
            self._seconds.append(timestamp)
            self._before.append(self._total)
            self._drop_expired(timestamp)
        self._total += 1

    def _drop_expired(self, now: int) -> None:
        # The entry for `now` was just added, so this loop stops before the end.
        while self._seconds[self._head] <= now - self._max_window:
            self._head += 1
        # Cutting only when half is dead moves at most as many entries as it removes.
        if 2 * self._head >= len(self._seconds):
            del self._seconds[:self._head]
            del self._before[:self._head]
            self._head = 0

    def get_load(self, seconds: int, now: int | None = None) -> int:
        """Return the number of hits at times in (now - seconds, now].

        Without `now`, use the latest time that any call has given. Return 0 before any hit.
        Raise ValueError for a bad window, or for a `now` that is bad or goes back in time.
        """
        _check_window(seconds, self._max_window)
        if now is not None:
            self._order.accept(now)
        first = bisect_right(self._seconds, self._order.latest - seconds, lo=self._head)
        if first == len(self._seconds):
            return 0
        return self._total - self._before[first]

    def get_qps(self, seconds: int, now: int | None = None) -> float:
        """Return get_load(seconds, now) / seconds."""
        return self.get_load(seconds, now) / seconds


def effective_window(now: int, start: int, window: int) -> int:
    """Return min(max(1, now - start), window)."""
    return min(max(1, now - start), window)


class KeyValueStore:
    """An in-memory store that reports its own put load and get load.

    `clock()` returns the current time in seconds. It is the only source of time.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic,
                 window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _check_window(window_seconds)
        self._clock = clock
        self._window = window_seconds
        self._data: dict[Hashable, Any] = {}
        self._puts = HitCounter(window_seconds)
        self._gets = HitCounter(window_seconds)
        self._start: int | None = None  # second of the first put or get
        self._latest = 0

    def _now(self) -> int:
        """Read the clock in whole seconds, and never go back."""
        self._latest = max(self._latest, math.floor(self._clock()))
        return self._latest

    def _record(self, counter: HitCounter) -> None:
        now = self._now()
        if self._start is None:
            self._start = now
        counter.hit(now)

    def _qps(self, counter: HitCounter) -> float:
        now = self._now()
        if self._start is None:
            return 0.0
        # One span picks the requests and divides them.
        return counter.get_qps(effective_window(now, self._start, self._window), now)

    def put(self, key: Hashable, value: Any) -> None:
        """Store `value` under `key`, and record one put."""
        self._data[key] = value
        self._record(self._puts)

    def get(self, key: Hashable) -> Any:
        """Return the value under `key`, or None if it is missing. Record one get either way."""
        value = self._data.get(key)
        self._record(self._gets)
        return value

    def delete(self, key: Hashable) -> bool:
        """Remove `key` and return whether it was there. This records no load."""
        if key not in self._data:
            return False
        del self._data[key]
        return True

    def put_qps(self) -> float:
        """Return the puts in the effective window divided by that window, or 0.0 before any load."""
        return self._qps(self._puts)

    def get_qps(self) -> float:
        """Return the gets in the effective window divided by that window, or 0.0 before any load."""
        return self._qps(self._gets)


class RecentHitCounter:
    """Bare form: count the hits of the last `window_seconds` seconds."""

    def __init__(self, window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _check_window(window_seconds)
        self._window = window_seconds
        self._order = _OrderGuard()
        self._groups: deque[list[int]] = deque()  # [second, count], oldest first
        self._total = 0                           # sum of the counts in _groups

    def _evict(self, now: int) -> None:
        while self._groups and self._groups[0][0] <= now - self._window:
            self._total -= self._groups.popleft()[1]

    def hit(self, timestamp: int) -> None:
        """Record one hit at `timestamp`. Raise ValueError for a bad or earlier timestamp."""
        self._order.accept(timestamp)
        self._evict(timestamp)  # evicting here bounds memory even when nobody reads
        if self._groups and self._groups[-1][0] == timestamp:
            self._groups[-1][1] += 1
        else:
            self._groups.append([timestamp, 1])
        self._total += 1

    def getHits(self, timestamp: int) -> int:
        """Return the number of hits in [timestamp - window_seconds + 1, timestamp]."""
        self._order.accept(timestamp)
        self._evict(timestamp)
        return self._total


class _SecondRing:
    """One count per second of the window, plus a running total. Seconds must not decrease."""

    def __init__(self, window_seconds: int) -> None:
        self._window = window_seconds
        self._counts = [0] * window_seconds
        self._total = 0
        self._latest = 0

    def _advance(self, second: int) -> None:
        if second - self._latest >= self._window:
            self._counts = [0] * self._window
            self._total = 0
        else:
            # The slot of second s still holds second s - window, which has just expired.
            for s in range(self._latest + 1, second + 1):
                slot = s % self._window
                self._total -= self._counts[slot]
                self._counts[slot] = 0
        self._latest = second

    def add(self, second: int) -> None:
        self._advance(second)
        self._counts[second % self._window] += 1
        self._total += 1

    def total(self, second: int) -> int:
        self._advance(second)
        return self._total


class RecentHitCounterAlternative:
    """The same contract as RecentHitCounter, built in a second way."""

    def __init__(self, window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _check_window(window_seconds)
        self._order = _OrderGuard()
        self._ring = _SecondRing(window_seconds)

    def hit(self, timestamp: int) -> None:
        """Record one hit at `timestamp`. Raise ValueError for a bad or earlier timestamp."""
        self._order.accept(timestamp)
        self._ring.add(timestamp)

    def getHits(self, timestamp: int) -> int:
        """Return the number of hits in [timestamp - window_seconds + 1, timestamp]."""
        self._order.accept(timestamp)
        return self._ring.total(timestamp)


class LatencyWindow:
    """Average duration of the calls that finished in the last `window_seconds` seconds."""

    def __init__(self, window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _check_window(window_seconds)
        self._window = window_seconds
        self._order = _OrderGuard()
        self._groups: deque[list[int]] = deque()  # [second, count, duration sum]
        self._count = 0
        self._sum = 0

    def _evict(self, now: int) -> None:
        while self._groups and self._groups[0][0] <= now - self._window:
            _, count, duration_sum = self._groups.popleft()
            self._count -= count
            self._sum -= duration_sum

    def record(self, timestamp: int, duration: int) -> None:
        """Record a call that finished at `timestamp` and took `duration` whole time units.

        Raise ValueError for a bad or earlier timestamp, or a duration that is not an integer >= 0.
        """
        if isinstance(duration, bool) or not isinstance(duration, int) or duration < 0:
            raise ValueError(f"duration must be an integer of at least 0, got {duration!r}")
        self._order.accept(timestamp)
        self._evict(timestamp)
        if not self._groups or self._groups[-1][0] != timestamp:
            self._groups.append([timestamp, 0, 0])
        self._groups[-1][1] += 1
        self._groups[-1][2] += duration
        self._count += 1
        self._sum += duration

    def average(self, timestamp: int) -> float | None:
        """Return the mean duration over (timestamp - window_seconds, timestamp], or None if empty."""
        self._order.accept(timestamp)
        self._evict(timestamp)
        return self._sum / self._count if self._count else None


class LatencyKeyValueStore:
    """A store that reports the average latency of its recent puts and gets.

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
        window.record(ended // _NANOS_PER_SECOND, ended - started)

    def put(self, key: Hashable, value: Any) -> None:
        """Store `value` under `key`, and record how long the call took."""
        started = self._now()
        self._data[key] = value
        self._finish(self._puts, started)

    def get(self, key: Hashable) -> Any:
        """Return the value under `key` or None, and record how long the call took."""
        started = self._now()
        value = self._data.get(key)
        self._finish(self._gets, started)
        return value

    def average_put_ns(self) -> float | None:
        """Return the mean put latency in nanoseconds over the window, or None without puts."""
        return self._puts.average(self._now() // _NANOS_PER_SECOND)

    def average_get_ns(self) -> float | None:
        """Return the mean get latency in nanoseconds over the window, or None without gets."""
        return self._gets.average(self._now() // _NANOS_PER_SECOND)


class _Lane:
    """A ring with its own lock and its own latest second."""

    def __init__(self, window_seconds: int, clock: Callable[[], float]) -> None:
        self._lock = threading.Lock()
        self._clock = clock
        self._ring = _SecondRing(window_seconds)
        self._latest = 0

    def _now(self) -> int:
        """Read the clock in whole seconds. The caller must hold the lock."""
        self._latest = max(self._latest, math.floor(self._clock()))
        return self._latest

    def add(self) -> None:
        with self._lock:
            self._ring.add(self._now())

    def total(self) -> int:
        with self._lock:
            return self._ring.total(self._now())


class ConcurrentHitCounter:
    """A hit counter that reads the clock itself and that many threads may call at once."""

    def __init__(self, clock: Callable[[], float] = time.monotonic,
                 window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _check_window(window_seconds)
        self._lanes = [_Lane(window_seconds, clock) for _ in range(_LANES)]
        self._next_lane = itertools.count()
        self._assign_lock = threading.Lock()
        self._local = threading.local()

    def _my_lane(self) -> _Lane:
        # Each thread gets one lane, dealt round robin on its first write. Thread ids are
        # often multiples of 8 or more, so id % 8 could send every thread to one lane.
        lane = getattr(self._local, "lane", None)
        if lane is None:
            with self._assign_lock:
                lane = self._lanes[next(self._next_lane) % len(self._lanes)]
            self._local.lane = lane
        return lane

    def hit(self) -> None:
        """Record one hit at the current second."""
        self._my_lane().add()

    def get_load(self) -> int:
        """Return the number of hits in the last `window_seconds` whole seconds."""
        return sum(lane.total() for lane in self._lanes)

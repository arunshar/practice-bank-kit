"""u111: hit counter over the last five minutes, and two counters that read a clock."""
from __future__ import annotations

import itertools
import math
import threading
import time
from collections import deque
from typing import Callable

DEFAULT_WINDOW_SECONDS = 300


def _check_window(window_seconds: int) -> None:
    """Reject a window that is not a positive whole number of seconds."""
    if isinstance(window_seconds, bool) or not isinstance(window_seconds, int) or window_seconds < 1:
        raise ValueError(f"window must be a positive integer, got {window_seconds!r}")


class _OrderGuard:
    """Checks that timestamps are positive integers that never decrease."""

    def __init__(self) -> None:
        self._latest = 1

    def accept(self, timestamp: int) -> None:
        # bool is a subclass of int, so it needs its own test.
        if isinstance(timestamp, bool) or not isinstance(timestamp, int) or timestamp < 1:
            raise ValueError(f"timestamp must be an integer of at least 1, got {timestamp!r}")
        if timestamp < self._latest:
            raise ValueError(f"timestamp {timestamp} is earlier than {self._latest}")
        self._latest = timestamp


class _SecondRing:
    """One (second, count) slot per second of the window. The caller supplies ordered seconds."""

    def __init__(self, window_seconds: int) -> None:
        self._window = window_seconds
        self._seconds = [0] * window_seconds  # which second each slot describes
        self._counts = [0] * window_seconds   # a zero count makes an unused slot harmless

    def add(self, second: int) -> None:
        slot = second % self._window
        if self._seconds[slot] == second:
            self._counts[slot] += 1
        else:
            # The old second is at least one full window earlier, so it has expired.
            self._seconds[slot] = second
            self._counts[slot] = 1

    def total(self, second: int) -> int:
        oldest = second - self._window + 1
        return sum(c for s, c in zip(self._seconds, self._counts) if s >= oldest)


class HitCounter:
    """Base problem: count the hits of the last `window_seconds` seconds."""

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


class HitCounterAlternative:
    """Alternative: the same contract as HitCounter, built in a second way."""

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
        self._evict(timestamp)  # evicting here keeps memory bounded with no reads at all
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


class _Lane:
    """A ring with its own lock and its own latest second."""

    def __init__(self, window_seconds: int, clock: Callable[[], float]) -> None:
        self._lock = threading.Lock()
        self._clock = clock
        self._ring = _SecondRing(window_seconds)
        self._latest: int | None = None

    def _now(self) -> int:
        """Read the clock in whole seconds. The caller must hold the lock."""
        now = math.floor(self._clock())
        # If the clock steps back, stay at the latest second so slots remain in order.
        self._latest = now if self._latest is None else max(self._latest, now)
        return self._latest

    def add(self) -> None:
        with self._lock:
            self._ring.add(self._now())

    def total(self) -> int:
        with self._lock:
            return self._ring.total(self._now())


class WallClockCounter:
    """Variant 1: the counter reads the clock itself, and many threads may call it."""

    def __init__(self, clock: Callable[[], float] = time.monotonic,
                 window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _check_window(window_seconds)
        self._lane = _Lane(window_seconds, clock)

    def increment(self) -> None:
        """Record one hit at the current second."""
        self._lane.add()

    def getValue(self) -> int:
        """Return the number of hits in the last `window_seconds` whole seconds."""
        return self._lane.total()


_LANES = 8


class HighRateCounter:
    """Variant 2: the same contract as WallClockCounter, for very many writers."""

    def __init__(self, clock: Callable[[], float] = time.monotonic,
                 window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _check_window(window_seconds)
        self._lanes = [_Lane(window_seconds, clock) for _ in range(_LANES)]
        self._next_lane = itertools.count()
        self._assign_lock = threading.Lock()
        self._local = threading.local()

    def _my_lane(self) -> _Lane:
        # Each thread gets one lane, dealt round robin on its first write. Thread ids
        # are often multiples of 8 or more, so id % 8 could send every thread to one lane.
        lane = getattr(self._local, "lane", None)
        if lane is None:
            with self._assign_lock:
                lane = self._lanes[next(self._next_lane) % len(self._lanes)]
            self._local.lane = lane
        return lane

    def increment(self) -> None:
        """Record one hit at the current second."""
        self._my_lane().add()

    def getValue(self) -> int:
        """Return the number of hits in the last `window_seconds` whole seconds."""
        return sum(lane.total() for lane in self._lanes)

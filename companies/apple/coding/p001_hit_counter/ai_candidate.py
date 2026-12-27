"""Sliding-window hit counters.

The module holds two interchangeable timestamped counters, a command-line form,
clock-driven counters for one or many writer threads, and a thread-safe event log.
All counters aggregate hits per second, so memory never depends on traffic volume.
"""
from __future__ import annotations

import itertools
import math
import threading
import time
from collections import deque
from typing import Any, Callable

DEFAULT_WINDOW_SECONDS = 300
_LANE_COUNT = 8

Clock = Callable[[], float]


def _is_whole(value: object) -> bool:
    """Return True for real integers and False for booleans and everything else."""
    return isinstance(value, int) and not isinstance(value, bool)


def _require_window(window_seconds: int) -> int:
    """Return the window unchanged, or raise ValueError if it is not a positive integer."""
    if not _is_whole(window_seconds) or window_seconds < 1:
        raise ValueError(f"window_seconds must be a positive integer, got {window_seconds!r}")
    return window_seconds


class _Timeline:
    """Validates timestamps and enforces one non-decreasing order across all calls."""

    def __init__(self) -> None:
        self._latest = 1

    def advance(self, timestamp: int) -> None:
        if not _is_whole(timestamp) or timestamp < 1:
            raise ValueError(f"timestamp must be a positive integer, got {timestamp!r}")
        if timestamp < self._latest:
            raise ValueError(f"timestamp {timestamp} is before {self._latest}")
        self._latest = timestamp


class _RingBuffer:
    """Fixed-size buffer with one (second, count) slot per second of the window."""

    def __init__(self, window_seconds: int) -> None:
        self._size = window_seconds
        self._seconds = [0] * window_seconds
        self._counts = [0] * window_seconds

    def add(self, second: int) -> None:
        """Add one hit, recycling the slot if it still describes an older second."""
        slot = second % self._size
        if self._seconds[slot] != second:
            self._seconds[slot] = second
            self._counts[slot] = 0
        self._counts[slot] += 1

    def total(self, now: int) -> int:
        """Sum the slots that are still inside the window ending at `now`."""
        window_start = now - self._size
        return sum(
            count
            for second, count in zip(self._seconds, self._counts)
            if second >= window_start
        )


class HitCounter:
    """Counts the hits of the last `window_seconds` seconds with a ring buffer.

    hit is O(1), getHits is O(window_seconds), and memory is O(window_seconds).
    """

    def __init__(self, window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        self._ring = _RingBuffer(_require_window(window_seconds))
        self._timeline = _Timeline()

    def hit(self, timestamp: int) -> None:
        """Record one hit at `timestamp`."""
        self._timeline.advance(timestamp)
        self._ring.add(timestamp)

    def getHits(self, timestamp: int) -> int:
        """Return the number of hits in the window that ends at `timestamp`."""
        self._timeline.advance(timestamp)
        return self._ring.total(timestamp)


class HitCounterAlternative:
    """Same contract as HitCounter, built on a deque of per-second groups.

    Both methods are amortized O(1). Memory is O(min(window_seconds, active seconds)).
    """

    def __init__(self, window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        self._window = _require_window(window_seconds)
        self._timeline = _Timeline()
        self._groups: deque[list[int]] = deque()
        self._total = 0

    def _evict(self, now: int) -> None:
        """Drop the groups that have left the window ending at `now`."""
        while self._groups and now - self._groups[0][0] >= self._window:
            _, count = self._groups.popleft()
            self._total -= count

    def hit(self, timestamp: int) -> None:
        """Record one hit at `timestamp`."""
        self._timeline.advance(timestamp)
        if self._groups and self._groups[-1][0] == timestamp:
            self._groups[-1][1] += 1
        else:
            self._groups.append([timestamp, 1])
        self._total += 1

    def getHits(self, timestamp: int) -> int:
        """Return the number of hits in the window that ends at `timestamp`."""
        self._timeline.advance(timestamp)
        self._evict(timestamp)
        return self._total


def _parse_number(token: str) -> int:
    """Parse a non-negative integer written in ASCII digits."""
    if not (token.isascii() and token.isdigit()):
        raise ValueError(f"expected a whole number, got {token!r}")
    return int(token)


def run_commands(text: str) -> list[int]:
    """Run the `hit t` and `get t` lines in `text` and return the result of every get."""
    rows = [line.split() for line in text.splitlines() if line.strip()]
    if not rows or len(rows[0]) != 1:
        raise ValueError("the first line must be the number of operations")
    header, operations = rows[0], rows[1:]
    if _parse_number(header[0]) != len(operations):
        raise ValueError("the header does not match the number of operations")

    counter = HitCounter()
    results: list[int] = []
    for row in operations:
        if len(row) != 2:
            raise ValueError(f"malformed operation: {' '.join(row)!r}")
        name, timestamp = row[0], _parse_number(row[1])
        if name == "hit":
            counter.hit(timestamp)
        elif name == "get":
            results.append(counter.getHits(timestamp))
        else:
            raise ValueError(f"unknown operation: {name!r}")
    return results


class _Lane:
    """A ring buffer with its own lock and its own view of the latest second."""

    def __init__(self, window_seconds: int, clock: Clock) -> None:
        self._ring = _RingBuffer(window_seconds)
        self._clock = clock
        self._lock = threading.Lock()
        self._latest: int | None = None

    def _current_second(self) -> int:
        """Read the clock in whole seconds, never moving backwards. Requires the lock."""
        second = math.floor(self._clock())
        if self._latest is None or second > self._latest:
            self._latest = second
        return self._latest

    def add(self) -> None:
        with self._lock:
            self._ring.add(self._current_second())

    def total(self) -> int:
        with self._lock:
            return self._ring.total(self._current_second())


class WallClockCounter:
    """Thread-safe counter that reads the clock itself."""

    def __init__(self, clock: Clock = time.monotonic,
                 window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        self._lane = _Lane(_require_window(window_seconds), clock)

    def increment(self) -> None:
        """Record one hit at the current second."""
        self._lane.add()

    def getValue(self) -> int:
        """Return the number of hits in the window that ends now."""
        return self._lane.total()


class EventWindow:
    """Thread-safe log of the events younger than `window_seconds`."""

    def __init__(self, window_seconds: float, clock: Clock = time.monotonic) -> None:
        if not 0 < window_seconds < math.inf:
            raise ValueError(f"window_seconds must be positive and finite, got {window_seconds!r}")
        self._window = window_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._entries: deque[tuple[float, Any]] = deque()
        self._latest = -math.inf

    def _refresh(self) -> float:
        """Read the clock, drop expired events and return the time. Requires the lock."""
        self._latest = max(self._latest, self._clock())
        while self._entries and self._latest - self._entries[0][0] >= self._window:
            self._entries.popleft()
        return self._latest

    def record(self, event: Any) -> None:
        """Store `event` with the current time."""
        with self._lock:
            now = self._refresh()
            self._entries.append((now, event))

    def count(self) -> int:
        """Return the number of live events."""
        with self._lock:
            self._refresh()
            return len(self._entries)

    def events(self) -> list[Any]:
        """Return the live events, oldest first."""
        with self._lock:
            self._refresh()
            return [event for _, event in self._entries]


class HighRateCounter:
    """Same contract as WallClockCounter, sharded into lanes for many writer threads.

    Each thread writes to one lane, so writers rarely wait for each other. A read
    adds up all lanes.
    """

    _thread_state = threading.local()

    def __init__(self, clock: Clock = time.monotonic,
                 window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _require_window(window_seconds)
        self._lanes = [_Lane(window_seconds, clock) for _ in range(_LANE_COUNT)]
        self._tickets = itertools.count()
        self._ticket_lock = threading.Lock()

    def _lane_for_thread(self) -> _Lane:
        """Return the calling thread's lane, assigning one round robin on first use."""
        lane = getattr(self._thread_state, "lane", None)
        if lane is None:
            with self._ticket_lock:
                lane = self._lanes[next(self._tickets) % len(self._lanes)]
            self._thread_state.lane = lane
        return lane

    def increment(self) -> None:
        """Record one hit at the current second."""
        self._lane_for_thread().add()

    def getValue(self) -> int:
        """Return the number of hits in the window that ends now."""
        return sum(lane.total() for lane in self._lanes)


if __name__ == "__main__":
    import sys

    for result in run_commands(sys.stdin.read()):
        print(result)

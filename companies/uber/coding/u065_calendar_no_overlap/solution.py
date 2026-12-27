"""u065: Booking calendar that rejects overlaps.

All intervals are half-open [start, end). Two intervals [a, b) and [c, d)
overlap exactly when a < d and c < b.
"""
from __future__ import annotations

import sys
from bisect import bisect_left, bisect_right

Interval = tuple[int, int]


def _check_interval(start: int, end: int) -> None:
    """Raise ValueError unless 0 <= start < end."""
    if start < 0:
        raise ValueError("start must not be negative")
    if start >= end:
        raise ValueError("start must be smaller than end")


class MyCalendar:
    """A calendar whose stored bookings never overlap each other."""

    def __init__(self) -> None:
        # Booking i is [_starts[i], _ends[i]). The bookings are disjoint and
        # sorted by start, so the ends are sorted as well.
        self._starts: list[int] = []
        self._ends: list[int] = []

    def book(self, start: int, end: int) -> bool:
        """Store [start, end) and return True if it overlaps no stored booking.

        Otherwise return False and change nothing. Raise ValueError unless
        0 <= start < end.
        """
        _check_interval(start, end)
        # Bookings before i start at or before `start`. The rest start after it.
        i = bisect_right(self._starts, start)
        if i > 0 and self._ends[i - 1] > start:
            return False  # the left neighbor is still running at `start`
        if i < len(self._starts) and self._starts[i] < end:
            return False  # the right neighbor begins before `end`
        self._starts.insert(i, start)
        self._ends.insert(i, end)
        return True

    def bookings(self) -> list[Interval]:
        """Return the stored bookings as (start, end) pairs in time order."""
        return list(zip(self._starts, self._ends))

    def cancel(self, start: int, end: int) -> bool:
        """Remove the booking [start, end) and return True.

        Return False and change nothing if no booking has exactly these
        endpoints. Raise ValueError unless 0 <= start < end.
        """
        _check_interval(start, end)
        i = bisect_left(self._starts, start)
        if i == len(self._starts) or (self._starts[i], self._ends[i]) != (start, end):
            return False
        del self._starts[i]
        del self._ends[i]
        return True

    def earliest_free(self, not_before: int, duration: int) -> int:
        """Return the smallest t >= not_before with [t, t + duration) free.

        The calendar does not change. Raise ValueError if not_before is
        negative or duration is smaller than 1.
        """
        if not_before < 0:
            raise ValueError("not_before must not be negative")
        if duration < 1:
            raise ValueError("duration must be at least 1")
        t = not_before
        i = bisect_right(self._starts, t)
        if i > 0 and self._ends[i - 1] > t:
            t = self._ends[i - 1]  # t falls inside a booking, so wait for its end
        # Skip every gap that is too short.
        while i < len(self._starts) and self._starts[i] < t + duration:
            t = self._ends[i]
            i += 1
        return t


class _LoadProfile:
    """How many bookings cover each moment, stored as a step function.

    _levels[i] is the count on [_points[i], _points[i + 1]), and the last
    level runs on without end. The point 0 is present from the beginning.
    """

    def __init__(self) -> None:
        self._points: list[int] = [0]
        self._levels: list[int] = [0]

    def highest(self, start: int, end: int) -> int:
        """Return the largest count at any moment in [start, end)."""
        first = bisect_right(self._points, start) - 1  # step that contains start
        stop = bisect_left(self._points, end)  # first step that begins at or after end
        return max(self._levels[first:stop])

    def add(self, start: int, end: int) -> None:
        """Raise the count by one on [start, end)."""
        first = self._split(start)
        stop = self._split(end)
        for i in range(first, stop):
            self._levels[i] += 1

    def _split(self, time: int) -> int:
        """Make sure that a step begins at `time`, and return its index."""
        i = bisect_left(self._points, time)
        if i == len(self._points) or self._points[i] != time:
            # i >= 1 here, because the point 0 exists and time is not negative.
            self._points.insert(i, time)
            self._levels.insert(i, self._levels[i - 1])
        return i


class CapacityCalendar:
    """A calendar in which at most `capacity` bookings cover any moment."""

    def __init__(self, capacity: int) -> None:
        """Start empty. Raise ValueError if capacity is smaller than 1."""
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self._capacity = capacity
        self._load = _LoadProfile()

    def book(self, start: int, end: int) -> bool:
        """Store [start, end) and return True if the capacity still holds.

        Return False and change nothing if some moment would be covered by
        more than `capacity` bookings. Raise ValueError unless
        0 <= start < end.
        """
        _check_interval(start, end)
        if self._load.highest(start, end) >= self._capacity:
            return False
        self._load.add(start, end)
        return True


class PeakCalendar:
    """A calendar that accepts every booking and reports its busiest moment."""

    def __init__(self) -> None:
        self._load = _LoadProfile()
        self._peak = 0

    def book(self, start: int, end: int) -> int:
        """Store [start, end) and return the largest count at any moment so far.

        The count at a moment is the number of stored bookings that cover it.
        Raise ValueError unless 0 <= start < end.
        """
        _check_interval(start, end)
        self._load.add(start, end)
        # Only the moments inside the new booking gained load.
        self._peak = max(self._peak, self._load.highest(start, end))
        return self._peak


def solve(text: str) -> str:
    """Answer the text form of the base problem.

    The input holds q and then q pairs "start end". Return q lines of "true"
    or "false" joined by newlines. Raise ValueError if the input is malformed.
    """
    tokens = text.split()
    # str.isdigit alone also accepts digits outside ASCII.
    if not tokens or not all(t.isascii() and t.isdigit() for t in tokens):
        raise ValueError("the input must hold non-negative whole numbers")
    q, *times = map(int, tokens)
    if len(times) != 2 * q:
        raise ValueError("the input must hold exactly q pairs")
    calendar = MyCalendar()
    answers = [calendar.book(times[i], times[i + 1]) for i in range(0, 2 * q, 2)]
    return "\n".join("true" if ok else "false" for ok in answers)


if __name__ == "__main__":
    print(solve(sys.stdin.read()))

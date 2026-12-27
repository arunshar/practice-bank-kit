"""h048: Maximum concurrent bookings.

A booking (start, end) is active from start up to, but not including, end,
unless a function says otherwise.
"""

from __future__ import annotations

import heapq
from bisect import bisect_left
from collections.abc import Iterable, Sequence

Booking = tuple[int, int]


def _checked(entry: Sequence[int], allow_zero_length: bool = False) -> Booking:
    """Return one booking as a tuple, or raise ValueError."""
    try:
        start, end = entry
    except (TypeError, ValueError):
        raise ValueError(f"each booking must be a pair: {entry!r}") from None
    if type(start) is not int or type(end) is not int:
        raise ValueError(f"times must be integers: {entry!r}")
    if start > end or (start == end and not allow_zero_length):
        raise ValueError(f"the start must come before the end: {entry!r}")
    return start, end


def _peak(bookings: list[Booking], closed: bool) -> tuple[int, int | None]:
    """Return the largest overlap and the earliest time that reaches it."""
    starts = sorted(start for start, _ in bookings)
    ends = sorted(end for _, end in bookings)
    best, best_time = 0, None
    finished = 0  # how many ends the sweep has passed
    for opened, start in enumerate(starts, 1):
        # The booking that owns this start has not finished yet, so its end
        # stops the loop and the index stays inside the list.
        while ends[finished] < start or (ends[finished] == start and not closed):
            finished += 1
        active = opened - finished
        if active > best:  # keep the best count, because active can fall later
            best, best_time = active, start
    return best, best_time


def max_concurrent_bookings(
    bookings: Iterable[Sequence[int]], *, closed: bool = False
) -> int:
    """Return the largest number of bookings that are active at one time.

    If closed is False, a booking is not active at its end, and start == end
    raises ValueError. If closed is True, a booking is still active at its
    end, and start == end is allowed. Return 0 if there are no bookings.
    Raise ValueError for an entry that is not a pair of integers, or for a
    start after its end.
    """
    return _peak([_checked(b, allow_zero_length=closed) for b in bookings], closed)[0]


def first_busiest_time(bookings: Iterable[Sequence[int]]) -> int | None:
    """Return the earliest time at which the most bookings are active.

    A booking is not active at its end. Return None if there are no bookings.
    Raise ValueError unless every entry is a pair of integers with start < end.
    """
    return _peak([_checked(b) for b in bookings], closed=False)[1]


def assign_units(bookings: Iterable[Sequence[int]]) -> list[int]:
    """Return a unit number for each booking, in input order.

    Handle bookings by start, with equal starts in input order. Give each one
    the lowest unit number, counting from 0, that is free at its start. A unit
    is free again at the end of its booking.
    Raise ValueError unless every entry is a pair of integers with start < end.
    """
    checked = [_checked(b) for b in bookings]
    units = [0] * len(checked)
    free: list[int] = []  # heap of unit numbers that were used and are free now
    busy: list[tuple[int, int]] = []  # heap of (time the unit frees up, unit)
    opened = 0
    for index in sorted(range(len(checked)), key=lambda i: checked[i][0]):
        start, end = checked[index]
        while busy and busy[0][0] <= start:
            heapq.heappush(free, heapq.heappop(busy)[1])
        if free:
            unit = heapq.heappop(free)
        else:
            unit = opened
            opened += 1
        units[index] = unit
        heapq.heappush(busy, (end, unit))
    return units


class BookingCalendar:
    """Bookings that arrive one at a time, in any order.

    A booking is not active at its end.
    """

    def __init__(self) -> None:
        # active[i] is the count from times[i] up to times[i + 1]. The last
        # count is 0, because no booking is active after the last end.
        self._times: list[int] = []
        self._active: list[int] = []
        self._best = 0

    def _split_at(self, time: int) -> int:
        """Make time a boundary and return its index."""
        index = bisect_left(self._times, time)
        if index == len(self._times) or self._times[index] != time:
            # The new piece has the same count as the piece that it splits.
            count = self._active[index - 1] if index > 0 else 0
            self._times.insert(index, time)
            self._active.insert(index, count)
        return index

    def book(self, start: int, end: int) -> int:
        """Add a booking and return the largest overlap among all so far.

        Raise ValueError unless start and end are integers with start < end.
        A call that raises does not change the calendar.
        """
        _checked((start, end))
        first = self._split_at(start)
        last = self._split_at(end)  # end > start, so first is still correct
        for index in range(first, last):
            self._active[index] += 1
            self._best = max(self._best, self._active[index])
        return self._best

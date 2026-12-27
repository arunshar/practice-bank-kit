"""s062: Fewest meeting rooms (Meeting Rooms II variant).

A meeting (start, end) uses its room from start up to, but not including, end.
"""

from __future__ import annotations

import heapq
from collections.abc import Iterable, Sequence

Interval = tuple[int, int]


def _checked_intervals(
    intervals: Iterable[Sequence[int]], allow_zero_length: bool = False
) -> list[Interval]:
    """Return the intervals as tuples, or raise ValueError."""
    checked: list[Interval] = []
    for entry in intervals:
        try:
            start, end = entry
        except (TypeError, ValueError):
            raise ValueError(f"each interval must be a pair: {entry!r}") from None
        if type(start) is not int or type(end) is not int:
            raise ValueError(f"times must be integers: {entry!r}")
        if start > end or (start == end and not allow_zero_length):
            raise ValueError(f"the start must come before the end: {entry!r}")
        checked.append((start, end))
    return checked


def _peak(intervals: list[Interval], closed: bool) -> tuple[int, int | None]:
    """Return the largest overlap and the earliest time that reaches it."""
    starts = sorted(start for start, _ in intervals)
    ends = sorted(end for _, end in intervals)
    best, best_time = 0, None
    finished = 0  # how many ends the sweep has passed
    for opened, start in enumerate(starts, 1):
        # The interval that owns this start has not finished yet, so its end
        # stops the loop and the index stays inside the list.
        while ends[finished] < start or (ends[finished] == start and not closed):
            finished += 1
        running = opened - finished
        if running > best:  # keep the best count, because running can fall later
            best, best_time = running, start
    return best, best_time


def min_meeting_rooms(intervals: Iterable[Sequence[int]]) -> int:
    """Return the fewest rooms that can hold every meeting.

    A meeting that ends at time t frees its room for one that starts at t.
    Raise ValueError unless every entry is a pair of integers with start < end.
    """
    room_ends: list[int] = []  # min-heap: when each opened room frees up
    for start, end in sorted(_checked_intervals(intervals)):
        if room_ends and room_ends[0] <= start:
            heapq.heapreplace(room_ends, end)  # reuse the room that frees first
        else:
            heapq.heappush(room_ends, end)  # every opened room is in use
    return len(room_ends)


def min_rooms_inclusive_ends(intervals: Iterable[Sequence[int]]) -> int:
    """Return the fewest rooms when a meeting also uses its end moment.

    A meeting that ends at t and one that starts at t need different rooms.
    A meeting with start == end is allowed and uses that single moment.
    Raise ValueError if a start is after its end.
    """
    return _peak(_checked_intervals(intervals, allow_zero_length=True), closed=True)[0]


def min_rooms_with_gap(intervals: Iterable[Sequence[int]], gap: int) -> int:
    """Return the fewest rooms when a room needs a break after each meeting.

    A room whose meeting ends at time t can take a meeting that starts at
    t + gap or later. Raise ValueError if gap is not an integer of at least 0,
    or unless every entry has start < end.
    """
    if type(gap) is not int or gap < 0:
        raise ValueError(f"gap must be an integer of at least 0: {gap!r}")
    # The break counts as part of the time that the meeting holds its room.
    held = [(start, end + gap) for start, end in _checked_intervals(intervals)]
    return _peak(held, closed=False)[0]


def can_attend_all(intervals: Iterable[Sequence[int]]) -> bool:
    """Return True if one person can attend every meeting, and False if not.

    A person can go straight from a meeting that ends at t to one that starts
    at t. Raise ValueError unless every entry has start < end.
    """
    ordered = sorted(_checked_intervals(intervals))
    return all(
        earlier[1] <= later[0] for earlier, later in zip(ordered, ordered[1:])
    )


def busiest_room(num_rooms: int, meetings: Iterable[Sequence[int]]) -> int:
    """Return the number of the room that holds the most meetings.

    Rooms are numbered 0 to num_rooms - 1. Each meeting takes the free room
    with the lowest number. If no room is free, the meeting waits for one and
    keeps its length. Waiting meetings go in order of their original start,
    and equal starts go in input order. A tie returns the lowest room number.
    Raise ValueError if num_rooms is not an integer of at least 1, or unless
    every meeting has start < end.
    """
    if type(num_rooms) is not int or num_rooms < 1:
        raise ValueError(f"num_rooms must be an integer of at least 1: {num_rooms!r}")
    checked = _checked_intervals(meetings)
    # With n meetings, no room numbered n or higher is ever reached.
    usable = max(1, min(num_rooms, len(checked)))
    held = [0] * usable
    free = list(range(usable))  # an increasing list is already a valid heap
    busy: list[tuple[int, int]] = []  # (time the room frees up, room)
    for start, end in sorted(checked, key=lambda meeting: meeting[0]):
        while busy and busy[0][0] <= start:
            heapq.heappush(free, heapq.heappop(busy)[1])
        if free:
            room, release = heapq.heappop(free), end
        else:
            freed_at, room = heapq.heappop(busy)
            release = freed_at + (end - start)
        heapq.heappush(busy, (release, room))
        held[room] += 1
    return held.index(max(held))


def assign_rooms(intervals: Iterable[Sequence[int]]) -> list[int]:
    """Return a room number for each meeting, in input order.

    Handle meetings by start time, with equal starts in input order. Give each
    one the lowest room number, counting from 0, that is free at its start.
    Raise ValueError unless every entry has start < end.
    """
    checked = _checked_intervals(intervals)
    rooms = [0] * len(checked)
    free: list[int] = []
    busy: list[tuple[int, int]] = []
    opened = 0
    for index in sorted(range(len(checked)), key=lambda i: checked[i][0]):
        start, end = checked[index]
        while busy and busy[0][0] <= start:
            heapq.heappush(free, heapq.heappop(busy)[1])
        if free:
            room = heapq.heappop(free)
        else:
            room = opened
            opened += 1
        rooms[index] = room
        heapq.heappush(busy, (end, room))
    return rooms


def first_busiest_time(intervals: Iterable[Sequence[int]]) -> int | None:
    """Return the earliest time at which the most meetings are running.

    A meeting is not running at its end time. Return None if there are no
    meetings. Raise ValueError unless every entry has start < end.
    """
    return _peak(_checked_intervals(intervals), closed=False)[1]

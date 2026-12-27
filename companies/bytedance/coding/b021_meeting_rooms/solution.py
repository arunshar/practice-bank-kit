"""b021: the meeting rooms family.

Every meeting is half-open, [start, end), so a meeting may begin at the exact
moment another one ends. The input may be in any order and is never changed.
"""

from __future__ import annotations

import heapq
from collections.abc import Sequence
from itertools import accumulate

Meeting = Sequence[int]


def _check_meetings(meetings: Sequence[Meeting]) -> None:
    """Raise ValueError unless every meeting is a pair with 0 <= start < end."""
    for meeting in meetings:
        if len(meeting) != 2:
            raise ValueError(f"a meeting needs exactly two values: {meeting!r}")
        start, end = meeting
        if not 0 <= start < end:
            raise ValueError(f"a meeting needs 0 <= start < end: {meeting!r}")


def can_attend_all(meetings: Sequence[Meeting]) -> bool:
    """Part one: return True if no two meetings overlap. O(n log n) time."""
    _check_meetings(meetings)
    ordered = sorted(meetings, key=lambda meeting: meeting[0])
    for previous, current in zip(ordered, ordered[1:]):
        if current[0] < previous[1]:
            return False
    return True


def min_meeting_rooms(meetings: Sequence[Meeting]) -> int:
    """Part two: return the fewest rooms, with a min-heap. O(n log n) time."""
    _check_meetings(meetings)
    # The heap has one entry per opened room: the end of its latest meeting.
    room_ends: list[int] = []
    for start, end in sorted(meetings, key=lambda meeting: meeting[0]):
        if room_ends and room_ends[0] <= start:
            heapq.heapreplace(room_ends, end)  # reuse the room that freed first
        else:
            heapq.heappush(room_ends, end)  # every opened room is busy
    return len(room_ends)


def min_meeting_rooms_two_lists(meetings: Sequence[Meeting]) -> int:
    """Part two again, with sorted starts and sorted ends and no heap."""
    _check_meetings(meetings)
    starts = sorted(start for start, _ in meetings)
    ends = sorted(end for _, end in meetings)
    rooms = 0
    next_end = 0  # ends[next_end] is the earliest end that is not used up yet
    for start in starts:
        if ends[next_end] <= start:
            next_end += 1  # this end pays for the new meeting's room
        else:
            rooms += 1
    return rooms


def busiest_room(room_count: int, meetings: Sequence[Meeting]) -> int:
    """Part three: return the room that holds the most meetings.

    The lowest number wins a tie. O(n log n) time for n meetings.
    """
    if room_count < 1:
        raise ValueError("room_count must be at least 1")
    _check_meetings(meetings)
    if not meetings:
        return 0

    # n meetings never reach a room numbered n or higher, because at most
    # n - 1 rooms can be busy when a meeting needs a room.
    usable = min(room_count, len(meetings))
    free_rooms = list(range(usable))  # an increasing list is a valid min-heap
    busy_rooms: list[tuple[int, int]] = []  # (time the room frees, room)
    held = [0] * usable

    # sorted() is stable, so equal starts keep their input order.
    for start, end in sorted(meetings, key=lambda meeting: meeting[0]):
        while busy_rooms and busy_rooms[0][0] <= start:
            _, room = heapq.heappop(busy_rooms)
            heapq.heappush(free_rooms, room)
        if free_rooms:
            room = heapq.heappop(free_rooms)
            finish = end
        else:
            # The tuple order picks the earliest time, then the lowest room.
            free_at, room = heapq.heappop(busy_rooms)
            finish = free_at + (end - start)  # the length does not change
        heapq.heappush(busy_rooms, (finish, room))
        held[room] += 1

    return held.index(max(held))  # index() returns the lowest tied room


def assign_rooms(meetings: Sequence[Meeting]) -> list[int]:
    """Variant 1: return a room per meeting, in input order, with fewest rooms.

    Each meeting gets the lowest free number at its start. O(n log n) time.
    """
    _check_meetings(meetings)
    rooms = [0] * len(meetings)
    free_rooms: list[int] = []
    busy_rooms: list[tuple[int, int]] = []  # (end, room)
    opened = 0
    for index in sorted(range(len(meetings)), key=lambda i: meetings[i][0]):
        start, end = meetings[index]
        while busy_rooms and busy_rooms[0][0] <= start:
            _, room = heapq.heappop(busy_rooms)
            heapq.heappush(free_rooms, room)
        if free_rooms:
            room = heapq.heappop(free_rooms)
        else:
            room = opened
            opened += 1
        rooms[index] = room
        heapq.heappush(busy_rooms, (end, room))
    return rooms


def min_meeting_rooms_small_times(meetings: Sequence[Meeting]) -> int:
    """Variant 2: part two with a difference array.

    It takes O(n + T) time and O(T) space, where T is the largest end time.
    """
    _check_meetings(meetings)
    if not meetings:
        return 0
    change = [0] * (max(end for _, end in meetings) + 1)
    for start, end in meetings:
        change[start] += 1
        change[end] -= 1  # the end moment is not part of the meeting
    return max(accumulate(change))


def max_meetings_for_one_person(meetings: Sequence[Meeting]) -> int:
    """Follow-up 1: return the most whole meetings one person can attend."""
    _check_meetings(meetings)
    attended = 0
    free_from = 0  # valid because no meeting starts before 0
    for start, end in sorted(meetings, key=lambda meeting: meeting[1]):
        if start >= free_from:
            attended += 1
            free_from = end
    return attended

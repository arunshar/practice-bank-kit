"""b021: meeting rooms, from a yes/no overlap check to a full room simulation.

Meetings are pairs [start, end) in any order. The end moment is not used, so
back-to-back meetings can share a room. No function modifies its input.
"""

from __future__ import annotations

import heapq
from collections.abc import Sequence
from itertools import accumulate
from operator import itemgetter

Meeting = Sequence[int]

_by_start = itemgetter(0)
_by_end = itemgetter(1)


def _validate(meetings: Sequence[Meeting]) -> None:
    """Raise ValueError if any meeting is not a pair with 0 <= start < end."""
    for meeting in meetings:
        if len(meeting) != 2:
            raise ValueError(f"expected a [start, end] pair, got {meeting!r}")
        if meeting[0] < 0 or meeting[0] >= meeting[1]:
            raise ValueError(f"expected 0 <= start < end, got {meeting!r}")


def can_attend_all(meetings: Sequence[Meeting]) -> bool:
    """Return True if one person can attend every meeting. O(n log n) time."""
    _validate(meetings)
    ordered = sorted(meetings, key=_by_start)
    return all(
        earlier[1] <= later[0] for earlier, later in zip(ordered, ordered[1:])
    )


def min_meeting_rooms(meetings: Sequence[Meeting]) -> int:
    """Return the fewest rooms that hold all meetings. O(n log n) time.

    A min-heap stores the end times of the meetings that are still running, and
    the answer is its largest size.
    """
    _validate(meetings)
    running: list[int] = []
    most = 0
    for start, end in sorted(meetings, key=_by_start):
        while running and running[0] <= start:
            heapq.heappop(running)
        heapq.heappush(running, end)
        most = max(most, len(running))
    return most


def min_meeting_rooms_two_lists(meetings: Sequence[Meeting]) -> int:
    """Return the fewest rooms with two sorted lists and two pointers."""
    _validate(meetings)
    starts = sorted(start for start, _ in meetings)
    ends = sorted(end for _, end in meetings)
    in_use = most = 0
    finished = 0
    for start in starts:
        in_use += 1
        while ends[finished] <= start:
            in_use -= 1
            finished += 1
        most = max(most, in_use)
    return most


def busiest_room(room_count: int, meetings: Sequence[Meeting]) -> int:
    """Return the lowest-numbered room among those that hold the most meetings.

    One heap holds the free room numbers, and the other holds the busy rooms as
    (time the room becomes free, room number). O(n log n) time for n meetings.
    """
    if room_count < 1:
        raise ValueError("room_count must be at least 1")
    _validate(meetings)
    if not meetings:
        return 0

    rooms = min(room_count, len(meetings))
    free = list(range(rooms))
    busy: list[tuple[int, int]] = []
    counts = [0] * rooms

    for start, end in sorted(meetings, key=_by_start):
        while busy and busy[0][0] <= start:
            heapq.heappush(free, heapq.heappop(busy)[1])

        if free:
            room = heapq.heappop(free)
        else:
            # Every room is taken, so wait for the one that becomes free first.
            _, room = heapq.heappop(busy)

        heapq.heappush(busy, (end, room))
        counts[room] += 1

    return max(range(rooms), key=lambda room: (counts[room], -room))


def assign_rooms(meetings: Sequence[Meeting]) -> list[int]:
    """Return a room number for each meeting, in input order, with fewest rooms.

    A new room is opened only when every opened room is busy. O(n log n) time.
    """
    _validate(meetings)
    plan = [0] * len(meetings)
    free: list[int] = []
    busy: list[tuple[int, int]] = []
    opened = 0

    order = sorted(range(len(meetings)), key=lambda i: meetings[i][0])
    for i in order:
        start, end = meetings[i]
        while busy and busy[0][0] <= start:
            _, room = heapq.heappop(busy)
            free.append(room)

        if free:
            room = free.pop()
        else:
            room = opened
            opened += 1

        plan[i] = room
        heapq.heappush(busy, (end, room))
    return plan


def min_meeting_rooms_small_times(meetings: Sequence[Meeting]) -> int:
    """Return the fewest rooms with a difference array over the time range.

    It takes O(n + T) time and O(T) space, where T is the largest end time.
    """
    _validate(meetings)
    if not meetings:
        return 0
    latest = max(end for _, end in meetings)
    delta = [0] * (latest + 2)
    for start, end in meetings:
        delta[start] += 1
        delta[end + 1] -= 1
    return max(accumulate(delta))


def max_meetings_for_one_person(meetings: Sequence[Meeting]) -> int:
    """Return the most whole meetings that one person can attend.

    Greedy by earliest end time. O(n log n) time.
    """
    _validate(meetings)
    count = 0
    available_from = 0
    for start, end in sorted(meetings, key=_by_end):
        if start >= available_from:
            count += 1
            available_from = end
    return count

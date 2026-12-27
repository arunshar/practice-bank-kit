"""u002: Meeting room scheduler and minimum rooms.

A meeting (start, end) uses its room from start up to, but not including, end.
"""

from __future__ import annotations

import heapq
import threading
from bisect import bisect_left
from collections import OrderedDict
from collections.abc import Iterable, Sequence
from itertools import islice

Interval = tuple[int, int]

NO_ROOM = "No available room"
MAX_TIME = 10**9


def _checked_interval(entry: Sequence[int]) -> Interval:
    """Return the interval as a tuple, or raise ValueError."""
    try:
        start, end = entry
    except (TypeError, ValueError):
        raise ValueError(f"each interval must be a pair: {entry!r}") from None
    if type(start) is not int or type(end) is not int:
        raise ValueError(f"times must be integers: {entry!r}")
    if start >= end:
        raise ValueError(f"the start must come before the end: {entry!r}")
    return start, end


def _checked_intervals(intervals: Iterable[Sequence[int]]) -> list[Interval]:
    return [_checked_interval(entry) for entry in intervals]


# ---------------------------------------------------------------------------
# Base problem: the stateful scheduler
# ---------------------------------------------------------------------------


class MeetingScheduler:
    """Book meetings into a fixed list of rooms.

    room_ids holds different strings, and its order is the order of preference.
    Raise ValueError if an id is not a string, repeats, or equals NO_ROOM.
    """

    def __init__(self, room_ids: Iterable[str]) -> None:
        self._starts: dict[str, list[int]] = {}  # room -> sorted booked starts
        for room in room_ids:
            if type(room) is not str or room == NO_ROOM or room in self._starts:
                raise ValueError(f"bad or repeated room id: {room!r}")
            self._starts[room] = []
        # (room, start) -> end, oldest booking first. Bookings in one room never
        # overlap, so room and start identify a booking.
        self._ends: OrderedDict[tuple[str, int], int] = OrderedDict()
        self._lock = threading.Lock()

    def book_meeting(self, start: int, end: int) -> str:
        """Book the first room, in declared order, that is free in [start, end).

        Record the booking and return the room id. Return NO_ROOM and record
        nothing if every room is taken. Raise ValueError unless start and end
        are integers with start < end.
        """
        start, end = _checked_interval((start, end))
        with self._lock:  # the check and the write must be one step
            for room, starts in self._starts.items():
                # Only the two neighbors in this room can overlap the request.
                spot = bisect_left(starts, start)
                if spot < len(starts) and starts[spot] < end:
                    continue
                if spot > 0 and self._ends[room, starts[spot - 1]] > start:
                    continue
                starts.insert(spot, start)
                self._ends[room, start] = end
                return room
            return NO_ROOM

    def cancel_meeting(self, room_id: str, start: int) -> bool:
        """Remove the booking in room_id that begins exactly at start.

        Return True if a booking was removed, and False if none begins then.
        Raise ValueError if the room is unknown or start is not an integer.
        """
        if type(room_id) is not str or room_id not in self._starts:
            raise ValueError(f"unknown room id: {room_id!r}")
        if type(start) is not int:
            raise ValueError(f"start must be an integer: {start!r}")
        with self._lock:
            if self._ends.pop((room_id, start), None) is None:
                return False
            starts = self._starts[room_id]
            del starts[bisect_left(starts, start)]
            return True

    def last_n_scheduled(self, n: int) -> list[tuple[str, int, int]]:
        """Return the n most recently made bookings, newest first.

        Each item is (room_id, start, end). Cancelled bookings are left out.
        Return all bookings if there are fewer than n. Raise ValueError if n is
        not an integer of at least 0.
        """
        if type(n) is not int or n < 0:
            raise ValueError(f"n must be an integer of at least 0: {n!r}")
        with self._lock:
            newest_first = reversed(self._ends.items())
            wanted = min(n, len(self._ends))
            return [(room, s, e) for (room, s), e in islice(newest_first, wanted)]


# ---------------------------------------------------------------------------
# Variants: every meeting is known up front
# ---------------------------------------------------------------------------


def can_attend_all(intervals: Iterable[Sequence[int]]) -> bool:
    """Return True if one person can attend every meeting, and False if not.

    A person can go straight from a meeting that ends at t to one that starts
    at t. Raise ValueError unless every entry has start < end.
    """
    ordered = sorted(_checked_intervals(intervals))
    return all(
        earlier[1] <= later[0] for earlier, later in zip(ordered, ordered[1:])
    )


def min_meeting_rooms(intervals: Iterable[Sequence[int]]) -> int:
    """Return the fewest rooms that can hold every meeting.

    A meeting that ends at time t frees its room for one that starts at t.
    Raise ValueError unless every entry is a pair of integers with start < end.
    """
    checked = _checked_intervals(intervals)
    starts = sorted(start for start, _ in checked)
    ends = sorted(end for _, end in checked)
    best = finished = 0
    for opened, start in enumerate(starts, 1):
        # The interval that owns this start has not finished yet, so its end
        # stops the loop and the index stays inside the list.
        while ends[finished] <= start:
            finished += 1
        best = max(best, opened - finished)
    return best


def assign_rooms(intervals: Iterable[Sequence[int]]) -> tuple[int, list[int]]:
    """Return the fewest rooms and a room number for each meeting.

    The numbers follow the input order. Handle meetings by start time, with
    equal starts in input order. Give each one the lowest room number, counting
    from 0, that is free at its start. Raise ValueError unless every entry has
    start < end.
    """
    checked = _checked_intervals(intervals)
    rooms = [0] * len(checked)
    free: list[int] = []  # heap of room numbers
    busy: list[tuple[int, int]] = []  # heap of (end, room)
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
    return opened, rooms


def _parse(text: str) -> list[Interval]:
    """Read n and then exactly n pairs."""
    numbers: list[int] = []
    for token in text.split():
        # str.isdigit would also accept digits from other scripts.
        if any(char not in "0123456789" for char in token):
            raise ValueError(f"not a non-negative integer: {token!r}")
        numbers.append(int(token))
    if not numbers or len(numbers) != 1 + 2 * numbers[0]:
        raise ValueError("expected n followed by exactly n pairs")
    return list(zip(numbers[1::2], numbers[2::2]))


def rooms_from_text(text: str) -> str:
    """Return the fewest rooms, as text, for input given as text.

    The text holds n and then n pairs "start end", separated by whitespace.
    Raise ValueError if a token is not made of the digits 0 to 9, if the
    number of tokens does not match n, or if a start is not before its end.
    """
    return str(min_meeting_rooms(_parse(text)))


def assignment_from_text(text: str) -> str:
    """Return the result of assign_rooms as two lines of text.

    The first line is the room count. The second line holds the room numbers,
    separated by spaces. The input format and errors match rooms_from_text.
    """
    count, rooms = assign_rooms(_parse(text))
    return f"{count}\n{' '.join(map(str, rooms))}"


# ---------------------------------------------------------------------------
# Follow-ups
# ---------------------------------------------------------------------------


def busy_profile(intervals: Iterable[Sequence[int]]) -> list[tuple[int, int, int]]:
    """Return (from, to, rooms in use) for each stretch of time, in time order.

    Leave out stretches with no meeting. The number changes between two
    stretches that touch, so each stretch is as long as possible. Raise
    ValueError unless every entry has start < end.
    """
    change: dict[int, int] = {}
    for start, end in _checked_intervals(intervals):
        change[start] = change.get(start, 0) + 1
        change[end] = change.get(end, 0) - 1
    profile: list[tuple[int, int, int]] = []
    running = since = 0
    for time in sorted(change):
        if change[time] == 0:
            continue  # one meeting ends as another starts
        if running:
            profile.append((since, time, running))
        running += change[time]
        since = time
    return profile


def merge_meetings(intervals: Iterable[Sequence[int]]) -> list[Interval]:
    """Return the blocks of time covered by at least one meeting, in time order.

    Meetings that overlap or touch belong to one block. Raise ValueError unless
    every entry has start < end.
    """
    blocks: list[Interval] = []
    for start, end in sorted(_checked_intervals(intervals)):
        if blocks and start <= blocks[-1][1]:
            blocks[-1] = (blocks[-1][0], max(blocks[-1][1], end))
        else:
            blocks.append((start, end))
    return blocks


class StreamingRooms:
    """Track the fewest rooms while meetings arrive one at a time, in any order."""

    _LEAVES = 1 << 30  # the first power of two above MAX_TIME

    def __init__(self) -> None:
        # A segment tree that stores only the nodes it has touched. Node p has
        # the children 2p and 2p + 1, and the leaf for time t is _LEAVES + t.
        self._most: dict[int, int] = {}  # largest count inside the node
        self._whole: dict[int, int] = {}  # meetings that cover the whole node

    def add(self, start: int, end: int) -> int:
        """Add a meeting and return the fewest rooms for all meetings so far.

        Raise ValueError, and add nothing, unless start and end are integers
        with 0 <= start < end <= MAX_TIME.
        """
        start, end = _checked_interval((start, end))
        if start < 0 or end > MAX_TIME:
            raise ValueError(f"times must be from 0 to {MAX_TIME}")
        most, whole = self._most, self._whole
        low, high = start + self._LEAVES, end + self._LEAVES
        while low < high:  # split [start, end) into O(log MAX_TIME) nodes
            if low & 1:
                most[low] = most.get(low, 0) + 1
                whole[low] = whole.get(low, 0) + 1
                low += 1
            if high & 1:
                high -= 1
                most[high] = most.get(high, 0) + 1
                whole[high] = whole.get(high, 0) + 1
            low >>= 1
            high >>= 1
        for leaf in (start + self._LEAVES, end - 1 + self._LEAVES):
            node = leaf >> 1
            while node:  # refresh every ancestor of the two edge leaves
                most[node] = whole.get(node, 0) + max(
                    most.get(2 * node, 0), most.get(2 * node + 1, 0)
                )
                node >>= 1
        return most[1]


if __name__ == "__main__":
    import sys

    print(assignment_from_text(sys.stdin.read()))

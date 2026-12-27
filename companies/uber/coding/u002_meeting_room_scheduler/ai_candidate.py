"""Meeting room scheduler, minimum rooms, and the related follow-ups.

Meetings are half-open: (start, end) uses its room from start up to, but not
including, end.
"""

from __future__ import annotations

import heapq
import threading
from bisect import bisect_left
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


class MeetingScheduler:
    """Book meetings into a fixed list of rooms, in the declared room order."""

    def __init__(self, room_ids: Iterable[str]) -> None:
        # Each room keeps its bookings as (start, end) pairs sorted by start.
        self._rooms: dict[str, list[Interval]] = {}
        for room in room_ids:
            if type(room) is not str or room == NO_ROOM or room in self._rooms:
                raise ValueError(f"bad or repeated room id: {room!r}")
            self._rooms[room] = []
        # (room, start) -> end. A dict keeps insertion order, so this is also
        # the booking history.
        self._history: dict[tuple[str, int], int] = {}
        self._active: set[tuple[str, int]] = set()
        self._lock = threading.Lock()

    def book_meeting(self, start: int, end: int) -> str:
        """Book the first free room and return its id, or return NO_ROOM."""
        start, end = _checked_interval((start, end))
        with self._lock:
            for room, bookings in self._rooms.items():
                spot = bisect_left(bookings, (start, end))
                if spot > 0 and bookings[spot - 1][1] > start:
                    continue
                if spot < len(bookings) and bookings[spot][0] < end:
                    continue
                bookings.insert(spot, (start, end))
                self._history[room, start] = end
                self._active.add((room, start))
                return room
            return NO_ROOM

    def cancel_meeting(self, room_id: str, start: int) -> bool:
        """Remove the booking in room_id that begins exactly at start.

        Return True if a booking was removed, and False if none begins then.
        """
        if type(room_id) is not str or room_id not in self._rooms:
            raise ValueError(f"unknown room id: {room_id!r}")
        if type(start) is not int:
            raise ValueError(f"start must be an integer: {start!r}")
        with self._lock:
            if (room_id, start) not in self._active:
                return False
            bookings = self._rooms[room_id]
            del bookings[bisect_left(bookings, (start,))]
            self._active.remove((room_id, start))
            return True

    def last_n_scheduled(self, n: int) -> list[tuple[str, int, int]]:
        """Return the n most recently made bookings, newest first.

        Each item is (room_id, start, end). Cancelled bookings are left out.
        """
        if type(n) is not int or n < 0:
            raise ValueError(f"n must be an integer of at least 0: {n!r}")
        with self._lock:
            newest_first = (
                (room, start, end)
                for (room, start), end in reversed(self._history.items())
                if (room, start) in self._active
            )
            return list(islice(newest_first, min(n, len(self._active))))


def can_attend_all(intervals: Iterable[Sequence[int]]) -> bool:
    """Return True if one person can attend every meeting, and False if not."""
    free_from = 0
    for start, end in sorted(_checked_intervals(intervals)):
        if start < free_from:
            return False
        free_from = end
    return True


def min_meeting_rooms(intervals: Iterable[Sequence[int]]) -> int:
    """Return the fewest rooms that can hold every meeting.

    Runs in O(n log n) time with a min-heap that holds one end time per room.
    """
    ends: list[int] = []
    for start, end in sorted(_checked_intervals(intervals)):
        if ends and ends[0] <= start:
            heapq.heapreplace(ends, end)
        else:
            heapq.heappush(ends, end)
    return len(ends)


def assign_rooms(intervals: Iterable[Sequence[int]]) -> tuple[int, list[int]]:
    """Return the fewest rooms and a room number for each meeting.

    The numbers start at 0 and follow the input order. Runs in O(n log n) time.
    """
    checked = _checked_intervals(intervals)
    rooms = [0] * len(checked)
    heap: list[tuple[int, int]] = []  # (end of the last meeting, room number)
    for index in sorted(range(len(checked)), key=lambda i: checked[i][0]):
        start, end = checked[index]
        if heap and heap[0][0] <= start:
            room = heap[0][1]
            heapq.heapreplace(heap, (end, room))
        else:
            room = len(heap)
            heapq.heappush(heap, (end, room))
        rooms[index] = room
    return len(heap), rooms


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
    """Return the fewest rooms, as text, for input given as text."""
    return str(min_meeting_rooms(_parse(text)))


def assignment_from_text(text: str) -> str:
    """Return the room count and the room numbers as two lines of text."""
    count, rooms = assign_rooms(_parse(text))
    return f"{count}\n{' '.join(map(str, rooms))}"


def busy_profile(intervals: Iterable[Sequence[int]]) -> list[tuple[int, int, int]]:
    """Return (from, to, rooms in use) for each busy stretch, in time order."""
    change: dict[int, int] = {}
    for start, end in _checked_intervals(intervals):
        change[start] = change.get(start, 0) + 1
        change[end] = change.get(end, 0) - 1
    times = sorted(time for time, delta in change.items() if delta)
    profile: list[tuple[int, int, int]] = []
    running = 0
    for time, following in zip(times, times[1:]):
        running += change[time]
        if running:
            profile.append((time, following, running))
    return profile


def merge_meetings(intervals: Iterable[Sequence[int]]) -> list[Interval]:
    """Return the blocks of time that hold at least one meeting, in time order."""
    blocks: list[Interval] = []
    for start, end in sorted(_checked_intervals(intervals)):
        if blocks and start <= blocks[-1][1]:
            block_start, block_end = blocks[-1]
            blocks[-1] = (block_start, max(block_end, end))
        else:
            blocks.append((start, end))
    return blocks


class StreamingRooms:
    """Track the fewest rooms while meetings arrive one at a time, in any order.

    This is a segment tree over [0, 2**30) that creates nodes on demand, so
    each add takes O(log MAX_TIME) time.
    """

    _SPAN = 1 << 30

    def __init__(self) -> None:
        self._cover: dict[int, int] = {}  # meetings that cover the whole node
        self._peak: dict[int, int] = {}  # largest count inside the node

    def add(self, start: int, end: int) -> int:
        """Add a meeting and return the fewest rooms for all meetings so far."""
        start, end = _checked_interval((start, end))
        if start < 0 or end > MAX_TIME:
            raise ValueError(f"times must be from 0 to {MAX_TIME}")
        self._add(1, 0, self._SPAN, start, end)
        return self._peak[1]

    def _add(self, node: int, low: int, high: int, start: int, end: int) -> None:
        if start <= low and high <= end:
            self._cover[node] = self._cover.get(node, 0) + 1
            self._peak[node] = self._peak.get(node, 0) + 1
            return
        middle = (low + high) // 2
        if start < middle:
            self._add(2 * node, low, middle, start, end)
        if end > middle:
            self._add(2 * node + 1, middle, high, start, end)
        self._peak[node] = self._cover.get(node, 0) + max(
            self._peak.get(2 * node, 0), self._peak.get(2 * node + 1, 0)
        )


if __name__ == "__main__":
    import sys

    print(assignment_from_text(sys.stdin.read()))

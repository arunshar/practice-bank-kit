"""Earliest free slot for a new meeting: base problem and variants."""

from bisect import bisect_left, bisect_right
from math import inf
from random import random
from threading import Lock
from typing import Callable, Iterable, List, Optional, Tuple

Interval = Tuple[int, int]


def _check_int(value: int, name: str) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")


def _check_request(not_before: int, duration: int) -> None:
    _check_int(not_before, "not_before")
    _check_int(duration, "duration")
    if duration < 1:
        raise ValueError("duration must be at least 1")


def _check_interval(start: int, end: int) -> None:
    _check_int(start, "start")
    _check_int(end, "end")
    if start > end:
        raise ValueError("a meeting must not end before it starts")


def _sorted_meetings(meetings: Iterable[Interval]) -> List[Interval]:
    """Validate every meeting, drop the zero-length ones and sort the rest."""
    kept = []
    for start, end in meetings:
        _check_interval(start, end)
        if start < end:
            kept.append((start, end))
    kept.sort()
    return kept


def _merge(meetings: Iterable[Interval]) -> Tuple[List[int], List[int]]:
    """Return the starts and ends of the disjoint, non-touching busy blocks."""
    starts: List[int] = []
    ends: List[int] = []
    for start, end in _sorted_meetings(meetings):
        if ends and start <= ends[-1]:
            ends[-1] = max(ends[-1], end)
        else:
            starts.append(start)
            ends.append(end)
    return starts, ends


def earliest_start(
    meetings: Iterable[Interval], not_before: int, duration: int
) -> int:
    """Return the earliest start >= not_before at which the meeting fits.

    Raise ValueError for duration < 1 or a meeting that ends before it starts.
    Raise TypeError for a time or duration that is not an integer.
    """
    _check_request(not_before, duration)
    candidate = not_before
    # Invariant: no start in [not_before, candidate) works.
    for start, end in _sorted_meetings(meetings):
        if start - candidate >= duration:
            break  # Every later meeting starts at or after this one.
        candidate = max(candidate, end)  # max ignores past and nested ones.
    return candidate


def earliest_start_by(
    meetings: Iterable[Interval],
    not_before: int,
    duration: int,
    latest_end: int,
) -> Optional[int]:
    """Return the earliest start whose meeting ends by latest_end, or None.

    Ending exactly at latest_end is allowed.
    """
    _check_int(latest_end, "latest_end")
    start = earliest_start(meetings, not_before, duration)
    # The earliest start also has the earliest end, so one test is enough.
    return start if start + duration <= latest_end else None


class SlotFinder:
    """Answer many earliest-start questions about a fixed set of meetings."""

    def __init__(self, meetings: Iterable[Interval]) -> None:
        """Prepare for questions about these meetings."""
        self._starts, self._ends = _merge(meetings)
        count = len(self._starts)
        self._size = 1
        while self._size < count:
            self._size *= 2
        # Leaf i holds the free time right after block i. Each parent holds
        # the larger child. The time after the last block is unlimited.
        self._tree: List[float] = [0] * (2 * self._size)
        for i in range(count):
            is_last = i == count - 1
            gap = inf if is_last else self._starts[i + 1] - self._ends[i]
            self._tree[self._size + i] = gap
        for node in range(self._size - 1, 0, -1):
            self._tree[node] = max(self._tree[2 * node], self._tree[2 * node + 1])

    def earliest_start(self, not_before: int, duration: int) -> int:
        """Return the earliest start >= not_before at which the meeting fits."""
        _check_request(not_before, duration)
        i = bisect_right(self._ends, not_before)  # First block still ahead.
        if i == len(self._ends) or self._starts[i] - not_before >= duration:
            return not_before
        return self._ends[self._first_gap(i, duration)]

    def _first_gap(self, i: int, duration: int) -> int:
        """Return the first block index >= i with enough free time after it."""
        node = self._size + i
        while self._tree[node] < duration:
            while node % 2 == 1:  # A right child: its parent is used up.
                node //= 2
            node += 1  # Move to the subtree just to the right.
        while node < self._size:
            node *= 2
            if self._tree[node] < duration:
                node += 1
        return node - self._size


class MeetingCalendar:
    """A calendar that answers earliest-start questions and takes bookings."""

    def __init__(self, meetings: Iterable[Interval] = ()) -> None:
        """Start with these meetings, which may overlap each other."""
        self._starts, self._ends = _merge(meetings)

    def earliest_start(self, not_before: int, duration: int) -> int:
        """Return the earliest start >= not_before at which the meeting fits."""
        _check_request(not_before, duration)
        candidate = not_before
        i = bisect_right(self._ends, not_before)
        while i < len(self._starts) and self._starts[i] - candidate < duration:
            candidate = self._ends[i]
            i += 1
        return candidate

    def add(self, start: int, end: int) -> None:
        """Put a meeting on the calendar, even if it overlaps others."""
        _check_interval(start, end)
        if start == end:
            return
        # Blocks lo..hi-1 overlap or touch the new meeting. Join them all.
        lo = bisect_left(self._ends, start)
        hi = bisect_right(self._starts, end)
        if lo < hi:
            start = min(start, self._starts[lo])
            end = max(end, self._ends[hi - 1])
        self._starts[lo:hi] = [start]
        self._ends[lo:hi] = [end]

    def book(self, not_before: int, duration: int) -> int:
        """Book the earliest start that fits and return that start."""
        start = self.earliest_start(not_before, duration)
        self.add(start, start + duration)
        return start

    def reserve(self, start: int, duration: int) -> bool:
        """Book exactly this start and return True, or return False if busy."""
        _check_request(start, duration)
        # Only the first block that ends after start can overlap the meeting.
        i = bisect_right(self._ends, start)
        if i < len(self._starts) and self._starts[i] - start < duration:
            return False
        self.add(start, start + duration)
        return True

    def busy_blocks(self) -> List[Interval]:
        """Return sorted busy blocks, with overlapping and touching ones joined."""
        return list(zip(self._starts, self._ends))


class ThreadSafeCalendar:
    """A MeetingCalendar whose single calls are safe from several threads."""

    def __init__(self, meetings: Iterable[Interval] = ()) -> None:
        """Start with these meetings, which may overlap each other."""
        self._lock = Lock()
        self._calendar = MeetingCalendar(meetings)

    def earliest_start(self, not_before: int, duration: int) -> int:
        """Return the earliest start >= not_before at which the meeting fits."""
        with self._lock:
            return self._calendar.earliest_start(not_before, duration)

    def add(self, start: int, end: int) -> None:
        """Put a meeting on the calendar, even if it overlaps others."""
        with self._lock:
            self._calendar.add(start, end)

    def book(self, not_before: int, duration: int) -> int:
        """Book the earliest start that fits and return that start."""
        # The search and the write share one lock hold, so no thread can
        # take the slot between them.
        with self._lock:
            return self._calendar.book(not_before, duration)

    def reserve(self, start: int, duration: int) -> bool:
        """Book exactly this start and return True, or return False if busy."""
        with self._lock:
            return self._calendar.reserve(start, duration)

    def busy_blocks(self) -> List[Interval]:
        """Return sorted busy blocks, with overlapping and touching ones joined."""
        with self._lock:
            return self._calendar.busy_blocks()


class Scheduler:
    """A booking calendar that starts empty."""

    def __init__(self) -> None:
        """Start with no bookings."""
        self._calendar = MeetingCalendar()

    def add_booking(self, start: int, end: int) -> None:
        """Record a booking from start up to, but not including, end."""
        self._calendar.add(start, end)

    def find_earliest_slot(self, after: int, duration: int) -> int:
        """Return the earliest start >= after at which the booking fits."""
        return self._calendar.earliest_start(after, duration)


class ThreadSafeScheduler:
    """A Scheduler that several threads can share."""

    def __init__(self) -> None:
        """Start with no bookings."""
        self._lock = Lock()
        self._scheduler = Scheduler()

    def add_booking(self, start: int, end: int) -> None:
        """Record a booking from start up to, but not including, end."""
        with self._lock:
            self._scheduler.add_booking(start, end)

    def find_earliest_slot(self, after: int, duration: int) -> int:
        """Return the earliest start >= after at which the booking fits."""
        with self._lock:
            return self._scheduler.find_earliest_slot(after, duration)

    def book_earliest_slot(self, after: int, duration: int) -> int:
        """Return the earliest start >= after that fits, and book it."""
        # One lock hold covers the question and the write.
        with self._lock:
            start = self._scheduler.find_earliest_slot(after, duration)
            self._scheduler.add_booking(start, start + duration)
            return start


class _Node:
    """One busy block in a treap ordered by start, with subtree summaries.

    Blocks never overlap or touch, so their ends are in the same order.
    """

    __slots__ = ("start", "end", "priority", "left", "right",
                 "min_start", "max_end", "max_gap")

    def __init__(self, start: int, end: int) -> None:
        self.start, self.end = start, end
        self.priority = random()
        self.left: Optional["_Node"] = None
        self.right: Optional["_Node"] = None
        self.update()

    def update(self) -> None:
        """Recompute the summaries from the two children."""
        self.min_start, self.max_end, self.max_gap = self.start, self.end, 0
        left, right = self.left, self.right
        if left is not None:
            self.min_start = left.min_start
            self.max_gap = max(left.max_gap, self.start - left.max_end)
        if right is not None:
            self.max_end = right.max_end
            self.max_gap = max(self.max_gap, right.max_gap,
                               right.min_start - self.end)


def _split(
    node: Optional[_Node], goes_left: Callable[[_Node], bool]
) -> Tuple[Optional[_Node], Optional[_Node]]:
    """Cut a treap in two. goes_left must be true for a prefix of the blocks."""
    if node is None:
        return None, None
    if goes_left(node):
        node.right, rest = _split(node.right, goes_left)
        node.update()
        return node, rest
    rest, node.left = _split(node.left, goes_left)
    node.update()
    return rest, node


def _join(a: Optional[_Node], b: Optional[_Node]) -> Optional[_Node]:
    """Join two treaps where every block of a lies before every block of b."""
    if a is None:
        return b
    if b is None:
        return a
    if a.priority > b.priority:
        a.right = _join(a.right, b)
        a.update()
        return a
    b.left = _join(a, b.left)
    b.update()
    return b


def _advance(node: Optional[_Node], candidate: int, duration: int) -> Tuple[bool, int]:
    """Move candidate past the blocks of one subtree.

    Return (True, answer) if the meeting fits before one of these blocks.
    Return (False, new candidate) if it does not.
    """
    if node is None or node.max_end <= candidate:
        return False, candidate  # Every block here is over.
    if node.min_start - candidate >= duration:
        return True, candidate
    if node.max_gap < duration:
        return False, node.max_end  # No room anywhere inside.
    found, candidate = _advance(node.left, candidate, duration)
    if found:
        return True, candidate
    if node.start - candidate >= duration:
        return True, candidate
    return _advance(node.right, max(candidate, node.end), duration)


class LargeScheduler:
    """A Scheduler for a very large number of bookings."""

    def __init__(self) -> None:
        """Start with no bookings."""
        self._root: Optional[_Node] = None

    def add_booking(self, start: int, end: int) -> None:
        """Record a booking from start up to, but not including, end."""
        _check_interval(start, end)
        if start == end:
            return
        before, rest = _split(self._root, lambda block: block.end < start)
        joined, after = _split(rest, lambda block: block.start <= end)
        if joined is not None:  # These blocks overlap or touch the new one.
            start = min(start, joined.min_start)
            end = max(end, joined.max_end)
        self._root = _join(_join(before, _Node(start, end)), after)

    def find_earliest_slot(self, after: int, duration: int) -> int:
        """Return the earliest start >= after at which the booking fits."""
        _check_request(after, duration)
        return _advance(self._root, after, duration)[1]

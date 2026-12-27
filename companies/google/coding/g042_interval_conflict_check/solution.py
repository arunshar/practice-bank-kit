"""g042: Interval conflict check for one target interval.

All intervals are half-open [a, b). Two intervals [a, b) and [c, d)
overlap exactly when a < d and c < b.
"""
from __future__ import annotations

import bisect
import sys
from typing import Iterable, List, Optional, Sequence, Tuple

Interval = Tuple[int, int]


def overlaps(x: Interval, y: Interval) -> bool:
    """Return True when half-open intervals x and y share at least one point.

    An empty interval [a, a) holds no point, so it never overlaps anything.
    """
    return x[0] < x[1] and y[0] < y[1] and x[0] < y[1] and y[0] < x[1]


def has_conflict(target: Interval, intervals: Iterable[Interval]) -> bool:
    """Base problem: one linear scan, O(n) time and O(1) extra space.

    The answer is an OR over independent pair tests, so order does not matter
    and no sorting is needed. any() stops at the first conflict.
    """
    s, e = target
    if s >= e:
        return False  # an empty target holds no point
    return any(s < b and a < e and a < b for a, b in intervals)


def first_conflict(target: Interval, intervals: Iterable[Interval]) -> Optional[Interval]:
    """Variant 1a: return the first overlapping interval, or None."""
    for iv in intervals:
        if overlaps(target, iv):
            return iv
    return None


def all_conflicts(target: Interval, intervals: Iterable[Interval]) -> List[Interval]:
    """Variant 1b: return every overlapping interval in input order."""
    return [iv for iv in intervals if overlaps(target, iv)]


def has_conflict_closed(target: Interval, intervals: Iterable[Interval]) -> bool:
    """Variant 2: closed intervals [a, b]. A shared endpoint now conflicts."""
    s, e = target
    return any(s <= b and a <= e for a, b in intervals)


class ConflictIndex:
    """Variant 3: many queries against a fixed list.

    Build: sort by start and merge overlapping intervals into disjoint blocks,
    O(n log n). Query: binary search for the last block whose start is below
    the target end, then check whether that block reaches past the target start,
    O(log n). Merging is safe because the question is only yes or no.
    """

    def __init__(self, intervals: Iterable[Interval]) -> None:
        merged: List[List[int]] = []
        for a, b in sorted(intervals):
            if a >= b:
                continue  # an empty interval can never overlap anything
            if merged and a < merged[-1][1]:
                # Strictly overlapping: extend. Touching blocks stay separate,
                # which is still correct, since the query checks one block.
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        self._starts = [m[0] for m in merged]
        self._ends = [m[1] for m in merged]

    def query(self, target: Interval) -> bool:
        s, e = target
        if s >= e:
            return False  # an empty target holds no point
        # Index of the last block with start < e.
        i = bisect.bisect_left(self._starts, e) - 1
        # Blocks are disjoint and sorted, so ends grow with starts. If the
        # block i ends at or before s, every earlier block does too.
        return i >= 0 and self._ends[i] > s


class Calendar:
    """Variant 4: accept a booking only if it conflicts with no stored booking.

    Stored bookings are pairwise disjoint and kept sorted by start, so only the
    two neighbors of the insertion point can conflict. The check is O(log n).
    Insertion into a Python list is O(n) in the worst case. A balanced tree
    (for example sortedcontainers.SortedList) makes it O(log n).
    """

    def __init__(self) -> None:
        self._starts: List[int] = []
        self._ends: List[int] = []

    def book(self, start: int, end: int) -> bool:
        if start >= end:
            return False
        i = bisect.bisect_right(self._starts, start)
        if i > 0 and self._ends[i - 1] > start:
            return False  # left neighbor runs into the new booking
        if i < len(self._starts) and self._starts[i] < end:
            return False  # right neighbor starts before the new booking ends
        self._starts.insert(i, start)
        self._ends.insert(i, end)
        return True

    def bookings(self) -> List[Interval]:
        return list(zip(self._starts, self._ends))


def solve(text: str) -> str:
    """Parse the practice-page format and return "true" or "false"."""
    data = text.split()
    if len(data) < 2:
        raise ValueError("input needs a target start and end")
    s, e = int(data[0]), int(data[1])
    n = int(data[2]) if len(data) > 2 else 0
    if n < 0 or len(data) < 3 + 2 * n:
        raise ValueError("input is truncated or n is negative")
    vals = list(map(int, data[3:3 + 2 * n]))
    pairs: Sequence[Interval] = [(vals[2 * i], vals[2 * i + 1]) for i in range(n)]
    return "true" if has_conflict((s, e), pairs) else "false"


if __name__ == "__main__":
    print(solve(sys.stdin.read()))

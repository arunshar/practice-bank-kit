"""b018: overlaps between two interval lists.

Base problem: interval_overlaps (closed endpoints, sorted lists, two pointers).
Variants: unsorted_overlaps, half_open_overlaps, all_pair_overlaps.
Follow-up 1: short_list_overlaps. Text format of the report: solve.
"""

import re
import sys
from bisect import bisect_left
from typing import List, Sequence

Interval = Sequence[int]


def _check_intervals(intervals: Sequence[Interval]) -> None:
    """Raise ValueError unless every item is a pair with start <= end."""
    for interval in intervals:
        if len(interval) != 2:
            raise ValueError(f"expected [start, end], got {interval!r}")
        if interval[0] > interval[1]:
            raise ValueError(f"start is after end in {interval!r}")


def _check_sorted_disjoint(intervals: Sequence[Interval], closed: bool) -> None:
    """Raise ValueError unless the list is sorted and shares no point with itself."""
    _check_intervals(intervals)
    for i in range(1, len(intervals)):
        previous_end = intervals[i - 1][1]
        start = intervals[i][0]
        # Closed neighbors that touch share a point. Half-open ones do not.
        if start < previous_end or (closed and start == previous_end):
            raise ValueError("a list must be sorted and must not overlap itself")


def interval_overlaps(
    first: Sequence[Interval], second: Sequence[Interval]
) -> List[List[int]]:
    """Return all overlaps of two sorted lists of closed intervals.

    Time O(m + n). Extra space O(1) without the output.
    """
    _check_sorted_disjoint(first, closed=True)
    _check_sorted_disjoint(second, closed=True)

    overlaps: List[List[int]] = []
    i = j = 0
    while i < len(first) and j < len(second):
        start = max(first[i][0], second[j][0])
        end = min(first[i][1], second[j][1])
        if start <= end:  # Equality is a one-point overlap.
            overlaps.append([start, end])
        # The interval that ends first cannot meet any later interval of the
        # other list, so it is finished. On a tie, either one may move.
        if first[i][1] < second[j][1]:
            i += 1
        else:
            j += 1
    return overlaps


def unsorted_overlaps(
    first: Sequence[Interval], second: Sequence[Interval]
) -> List[List[int]]:
    """Variant 1: the lists may be in any order, but neither overlaps itself.

    Time O(m log m + n log n). Extra space O(m + n) for the sorted copies.
    """
    _check_intervals(first)
    _check_intervals(second)
    return interval_overlaps(sorted(first, key=tuple), sorted(second, key=tuple))


def half_open_overlaps(
    first: Sequence[Interval], second: Sequence[Interval]
) -> List[List[int]]:
    """Variant 2: sorted lists of [start, end), where end is not included.

    Time O(m + n). Extra space O(1) without the output.
    """
    _check_sorted_disjoint(first, closed=False)
    _check_sorted_disjoint(second, closed=False)

    overlaps: List[List[int]] = []
    i = j = 0
    while i < len(first) and j < len(second):
        start = max(first[i][0], second[j][0])
        end = min(first[i][1], second[j][1])
        if start < end:  # The strict test drops touches and empty intervals.
            overlaps.append([start, end])
        if first[i][1] < second[j][1]:
            i += 1
        else:
            j += 1
    return overlaps


def all_pair_overlaps(
    first: Sequence[Interval], second: Sequence[Interval]
) -> List[List[int]]:
    """Variant 3: closed intervals in any order that may overlap inside a list.

    Returns one overlap per pair that meets. With N = m + n and k overlaps,
    the time is O(N log N + k) and the extra space is O(N) without the output.
    """
    _check_intervals(first)
    _check_intervals(second)
    arrivals = [(start, end, 0) for start, end in first]
    arrivals += [(start, end, 1) for start, end in second]
    arrivals.sort()

    overlaps: List[List[int]] = []
    # active_ends[s] holds the ends of intervals from list s that may still be
    # open. A finished interval is removed when the other list next scans it.
    active_ends: List[List[int]] = [[], []]
    for start, end, side in arrivals:
        # Everything active started at or before this start, so an active
        # interval meets this one exactly when it has not ended yet.
        still_open = [other for other in active_ends[1 - side] if other >= start]
        for other in still_open:
            overlaps.append([start, min(end, other)])
        active_ends[1 - side] = still_open
        active_ends[side].append(end)
    return overlaps


def short_list_overlaps(
    short: Sequence[Interval], long: Sequence[Interval]
) -> List[List[int]]:
    """Follow-up 1: closed sorted lists, where short has far fewer intervals.

    The caller must guarantee that long is sorted and does not overlap itself.
    This function does not check that, because a check would read all of long.
    With m = len(short), n = len(long) and k overlaps, the time is
    O(m log n + k). Extra space is O(1) without the output.
    The key argument of bisect_left needs Python 3.10 or later.
    """
    _check_sorted_disjoint(short, closed=True)
    overlaps: List[List[int]] = []
    position = 0
    for start, end in short:
        # The ends of long increase, so find the first one that reaches start.
        position = bisect_left(long, start, lo=position, key=lambda item: item[1])
        index = position
        while index < len(long) and long[index][0] <= end:
            overlaps.append([max(start, long[index][0]), min(end, long[index][1])])
            index += 1
    return overlaps


def solve(text: str) -> str:
    """Read the text format of the report and return the text to print."""
    tokens = text.split()
    for token in tokens:
        # int() alone would also accept "1_000" and non-ASCII digits.
        if not re.fullmatch(r"-?[0-9]+", token):
            raise ValueError(f"not an integer: {token!r}")
    values = [int(token) for token in tokens]

    position = 0
    lists: List[List[List[int]]] = []
    for _ in range(2):
        if position >= len(values):
            raise ValueError("a list length is missing")
        count = values[position]
        position += 1
        if count < 0:
            raise ValueError("a list length is negative")
        stop = position + 2 * count
        if stop > len(values):
            raise ValueError("an interval value is missing")
        lists.append([[values[p], values[p + 1]] for p in range(position, stop, 2)])
        position = stop
    if position != len(values):
        raise ValueError("there are extra values after the second list")

    overlaps = interval_overlaps(lists[0], lists[1])
    lines = [str(len(overlaps))]
    lines += [f"{start} {end}" for start, end in overlaps]
    return "\n".join(lines)


if __name__ == "__main__":
    print(solve(sys.stdin.read()))

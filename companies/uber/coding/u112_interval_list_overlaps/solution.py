"""u112: overlaps between two sorted lists of closed intervals.

Base problem: interval_overlaps.
Variants: stream_overlaps, unsorted_overlaps, half_open_overlaps, all_pair_overlaps.
Follow-up 2: short_list_overlaps.
"""

from bisect import bisect_left
from typing import Iterable, Iterator, List, Sequence, Tuple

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
    """Return every overlap [start, end] of two lists of closed intervals, by start.

    Each list is sorted, and its intervals share no point. Raise ValueError for a
    list that breaks this rule.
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


def _checked_stream(intervals: Iterable[Interval]) -> Iterator[Tuple[int, int]]:
    """Yield (start, end) one at a time, and check each item when it is read."""
    previous_end = None
    for interval in intervals:
        _check_intervals([interval])
        start, end = interval
        if previous_end is not None and start <= previous_end:
            raise ValueError("a stream must be sorted and must not overlap itself")
        previous_end = end
        yield start, end


def stream_overlaps(
    first: Iterable[Interval], second: Iterable[Interval]
) -> Iterator[List[int]]:
    """Variant 1: Return an iterator over the same results, for inputs read once.

    It keeps one interval from each input. An item that breaks the rules raises
    ValueError when it is read, so earlier results may already have been returned.
    """
    left, right = _checked_stream(first), _checked_stream(second)
    a, b = next(left, None), next(right, None)
    while a is not None and b is not None:
        start, end = max(a[0], b[0]), min(a[1], b[1])
        if start <= end:
            yield [start, end]
        if a[1] < b[1]:
            a = next(left, None)
        else:
            b = next(right, None)


def unsorted_overlaps(
    first: Sequence[Interval], second: Sequence[Interval]
) -> List[List[int]]:
    """Variant 2: Return every overlap by start when the lists are in any order.

    Neither list may overlap itself.
    """
    _check_intervals(first)
    _check_intervals(second)
    return interval_overlaps(sorted(first, key=tuple), sorted(second, key=tuple))


def half_open_overlaps(
    first: Sequence[Interval], second: Sequence[Interval]
) -> List[List[int]]:
    """Variant 3: Return every overlap by start for intervals that exclude their end.

    Each list is sorted, and neighbors may touch. An interval with start == end is
    empty and never overlaps anything.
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
    """Variant 4: Return one overlap per pair that meets, with one interval per list.

    The intervals are closed, come in any order, and may overlap inside a list. The
    starts of the result never decrease.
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
    """Follow-up 2: Return the same list as interval_overlaps(short, long).

    The caller must guarantee that long is sorted and does not overlap itself.
    This function does not check that, because a check would read all of long.
    """
    _check_sorted_disjoint(short, closed=True)
    overlaps: List[List[int]] = []
    position = 0
    for start, end in short:
        # The ends of long increase, so find the first one that reaches start.
        # The key argument of bisect_left needs Python 3.10 or later.
        position = bisect_left(long, start, lo=position, key=lambda item: item[1])
        index = position
        while index < len(long) and long[index][0] <= end:
            overlaps.append([max(start, long[index][0]), min(end, long[index][1])])
            index += 1
    return overlaps

"""Reference solution for m048: merge two sorted lists of disjoint intervals."""
from __future__ import annotations

import heapq
from typing import Iterable, Iterator, List, Optional, Sequence, Tuple

Interval = Tuple[int, int]


def _checked(intervals: Iterable[Sequence[int]]) -> Iterator[Interval]:
    """Yield each interval as a tuple, or raise ValueError at the first bad one."""
    previous_end: Optional[int] = None
    for item in intervals:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ValueError("each interval must be a (start, end) pair")
        start, end = item
        # type() is used because bool is a subclass of int.
        if type(start) is not int or type(end) is not int:
            raise ValueError("endpoints must be integers")
        if start > end:
            raise ValueError("an interval must not start after it ends")
        if previous_end is not None and start < previous_end:
            raise ValueError("intervals in one list must be sorted and disjoint")
        previous_end = end
        yield start, end


def _by_start(
    first: Iterator[Interval], second: Iterator[Interval]
) -> Iterator[Interval]:
    """Yield intervals of both inputs by increasing start, holding one of each."""
    a = next(first, None)
    b = next(second, None)
    while a is not None or b is not None:
        if b is None or (a is not None and a[0] <= b[0]):
            yield a
            a = next(first, None)
        else:
            yield b
            b = next(second, None)


def _fuse(ordered: Iterable[Interval]) -> Iterator[Interval]:
    """Join overlapping or touching intervals that arrive by increasing start."""
    current: Optional[Interval] = None
    for start, end in ordered:
        if current is None:
            current = (start, end)
        elif start <= current[1]:
            # max matters: the new interval may lie inside the current one.
            current = (current[0], max(current[1], end))
        else:
            # Later starts are at least this start, so current is final.
            yield current
            current = (start, end)
    if current is not None:
        yield current


def merge_interval_lists(
    first: Sequence[Sequence[int]], second: Sequence[Sequence[int]]
) -> List[Interval]:
    """Return the sorted, disjoint intervals that cover both lists.

    Both ends of an interval belong to it. Intervals that overlap or share an
    endpoint become one interval. The inputs stay unchanged.
    Raise ValueError when an interval is malformed or a list is not sorted
    and disjoint. Touching intervals inside one list are allowed.
    """
    # This is written out with indices, as you would on a whiteboard.
    a = list(_checked(first))
    b = list(_checked(second))
    i = j = 0
    merged: List[Interval] = []
    while i < len(a) or j < len(b):
        if j == len(b) or (i < len(a) and a[i][0] <= b[j][0]):
            start, end = a[i]
            i += 1
        else:
            start, end = b[j]
            j += 1
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def merge_keep_touching(
    first: Sequence[Sequence[int]], second: Sequence[Sequence[int]]
) -> List[Interval]:
    """Return the merged intervals, leaving intervals that only touch separate.

    Intervals become one only when they overlap by a positive length.
    The inputs stay unchanged. Raise ValueError for the same bad input as
    merge_interval_lists, and also for an interval of length zero.
    """
    merged: List[Interval] = []
    for start, end in _by_start(_checked(first), _checked(second)):
        if start == end:
            raise ValueError("an interval must have a positive length")
        if merged and start < merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def iter_merged_intervals(
    first: Iterable[Sequence[int]], second: Iterable[Sequence[int]]
) -> Iterator[Interval]:
    """Yield the intervals of merge_interval_lists one at a time, in order.

    The inputs may be endless. Yield an interval as soon as the intervals read
    so far prove that it cannot change.
    Raise ValueError when a bad interval is read.
    """
    return _fuse(_by_start(_checked(first), _checked(second)))


def merge_many_interval_lists(
    lists: Sequence[Sequence[Sequence[int]]],
) -> List[Interval]:
    """Return the sorted, disjoint intervals that cover every given list.

    The joining rules and errors match merge_interval_lists. No lists, or only
    empty lists, give an empty result. The inputs stay unchanged.
    """
    return list(_fuse(heapq.merge(*(_checked(one) for one in lists))))


def intersect_interval_lists(
    first: Sequence[Sequence[int]], second: Sequence[Sequence[int]]
) -> List[Interval]:
    """Return the sorted, disjoint intervals covered by both lists.

    Both ends count, so a shared endpoint gives an interval of length zero.
    Result intervals that touch become one. The inputs stay unchanged.
    Raise ValueError for the same bad input as merge_interval_lists.
    """
    a = list(_checked(first))
    b = list(_checked(second))
    i = j = 0
    common: List[Interval] = []
    while i < len(a) and j < len(b):
        start = max(a[i][0], b[j][0])
        end = min(a[i][1], b[j][1])
        if start <= end:
            if common and start <= common[-1][1]:
                common[-1] = (common[-1][0], max(common[-1][1], end))
            else:
                common.append((start, end))
        # The interval that ends first has nothing new to offer.
        if a[i][1] <= b[j][1]:
            i += 1
        else:
            j += 1
    return common

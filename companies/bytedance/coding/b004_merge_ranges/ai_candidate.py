"""Merge overlapping closed intervals.

Three entry points are provided:

* merge_ranges: accepts intervals in any order, O(n log n) time.
* merge_sorted_ranges: accepts intervals already sorted by start, O(n) time.
* merge_sorted_ranges_in_place: compacts a sorted list, O(n) time and O(1) extra space.

Endpoints are inclusive, so [1, 4] and [4, 5] merge into [1, 5], while [1, 2] and
[3, 4] stay separate. Invalid input raises ValueError.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from itertools import pairwise
from operator import itemgetter


def _validate(intervals: Sequence[Sequence[int]]) -> None:
    """Raise ValueError unless every interval is a [start, end] pair with start <= end."""
    for interval in intervals:
        if len(interval) != 2:
            raise ValueError(f"expected a [start, end] pair, got {interval!r}")
        start, end = interval
        if not start <= end:
            raise ValueError(f"start must not exceed end, got {interval!r}")


def _validate_sorted(intervals: Sequence[Sequence[int]]) -> None:
    """Raise ValueError unless the intervals are valid and sorted by start."""
    _validate(intervals)
    if any(current < previous for previous, current in pairwise(intervals)):
        raise ValueError("intervals must be sorted by start")


def _coalesce(ordered: Iterable[list[int]]) -> list[list[int]]:
    """Merge valid intervals that arrive in order of their start."""
    merged: list[list[int]] = []
    for interval in ordered:
        if merged and interval[0] <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], interval[1])
        else:
            merged.append(interval)
    return merged


def merge_ranges(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return the merged intervals sorted by start. The input may be in any order."""
    _validate(intervals)
    ordered = sorted((list(interval) for interval in intervals), key=itemgetter(0))
    return _coalesce(ordered)


def merge_sorted_ranges(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return the merged intervals for input that is already sorted by start."""
    _validate_sorted(intervals)
    return _coalesce(intervals)


def merge_sorted_ranges_in_place(intervals: list[Sequence[int]]) -> None:
    """Merge a list that is sorted by start, modifying the list itself.

    Validation runs before any change, so a rejected list is left untouched.
    """
    _validate_sorted(intervals)
    index = 0
    while index < len(intervals):
        start, end = intervals[index]
        if index > 0 and start <= intervals[index - 1][1]:
            previous = intervals[index - 1]
            intervals[index - 1] = [previous[0], max(previous[1], end)]
            del intervals[index]
        else:
            intervals[index] = [start, end]
            index += 1

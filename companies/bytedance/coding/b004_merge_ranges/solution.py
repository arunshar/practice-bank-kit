"""b004: merge overlapping closed intervals.

merge_ranges                  any order, the input is not changed, O(n log n) time
merge_sorted_ranges           input already sorted by start, O(n) time
merge_sorted_ranges_in_place  same promise, compacts the caller's list, O(1) extra space

Intervals are closed, so [1, 4] and [4, 5] share the point 4 and merge. [1, 2] and
[3, 4] share no point and stay apart. A zero-length interval such as [3, 3] is valid.
"""
from __future__ import annotations

from collections.abc import Sequence


def _check_interval(interval: Sequence[int]) -> None:
    """Raise ValueError unless the interval is a pair with start <= end."""
    if len(interval) != 2:
        raise ValueError(f"an interval needs exactly two values, got {interval!r}")
    start, end = interval
    if not start <= end:  # written this way so that NaN is refused too
        raise ValueError(f"the start is after the end in {interval!r}")


def _check_sorted(intervals: Sequence[Sequence[int]]) -> None:
    """Raise ValueError unless every interval is valid and the starts never decrease."""
    for index, interval in enumerate(intervals):
        _check_interval(interval)
        if index > 0 and interval[0] < intervals[index - 1][0]:
            raise ValueError(f"interval {index} starts before the one in front of it")


def _scan(ordered: Sequence[Sequence[int]]) -> list[list[int]]:
    """Merge intervals that are valid and ordered by start.

    Invariant: `merged` is the answer for the intervals read so far, and only its last
    interval can still grow, because every later start is at least as large.
    """
    merged: list[list[int]] = []
    for start, end in ordered:
        if merged and start <= merged[-1][1]:
            # max keeps the earlier end when the new interval lies inside the last one.
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])  # a fresh list, so the input is never shared
    return merged


def merge_ranges(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return the merged intervals sorted by start. The input may be in any order."""
    for interval in intervals:
        _check_interval(interval)
    # The order among equal starts does not matter, because the scan takes the max end.
    return _scan(sorted(intervals, key=lambda interval: interval[0]))


def merge_sorted_ranges(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Merge intervals that the caller promises are sorted by start.

    A broken promise raises ValueError, because the scan would give a wrong answer.
    """
    _check_sorted(intervals)
    return _scan(intervals)


def merge_sorted_ranges_in_place(intervals: list[Sequence[int]]) -> None:
    """Merge a list sorted by start inside the list itself, with O(1) extra space.

    All checks run before the first write, so a rejected list is left unchanged.
    """
    _check_sorted(intervals)
    if not intervals:
        return
    write = 0  # intervals[0..write] holds the merged answer so far
    for read in range(1, len(intervals)):
        start, end = intervals[read]
        last_start, last_end = intervals[write]
        if start <= last_end:
            intervals[write] = [last_start, max(last_end, end)]
        else:
            write += 1
            intervals[write] = [start, end]
    intervals[0] = list(intervals[0])  # one list type in the result, even for tuple input
    del intervals[write + 1:]

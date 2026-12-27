"""s006: merge closed intervals, and report the intervals that overlap another one."""
from __future__ import annotations

from collections.abc import Sequence


def _check_intervals(intervals: Sequence[Sequence[int]]) -> None:
    """Raise ValueError unless every interval is a pair with start <= end."""
    for interval in intervals:
        if len(interval) != 2:
            raise ValueError(f"an interval needs exactly two values, got {interval!r}")
        if not interval[0] <= interval[1]:  # written this way so that NaN is refused too
            raise ValueError(f"the start is after the end in {interval!r}")


def merge_intervals(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return the disjoint intervals that cover the same points, sorted by start.

    Both ends are included, so a shared endpoint counts as an overlap.
    Raise ValueError for a malformed interval.
    """
    _check_intervals(intervals)
    merged: list[list[int]] = []
    for start, end in sorted(intervals, key=lambda interval: interval[0]):
        if merged and start <= merged[-1][1]:
            # max keeps the earlier end when the new interval lies inside the last one.
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])  # a fresh list, so the input is never shared
    return merged


def _group_positions(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return the input positions behind each merged interval, in order of start.

    This is the scan of merge_intervals, but it remembers who joined each group.
    """
    groups: list[list[int]] = []
    reach = 0  # largest end in the last group, read only when a group exists
    for position in sorted(range(len(intervals)), key=lambda i: intervals[i][0]):
        start, end = intervals[position]
        if groups and start <= reach:
            groups[-1].append(position)
            reach = max(reach, end)
        else:
            groups.append([position])
            reach = end
    return groups


def overlapping_intervals(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return every original interval that shares a point with another one.

    Keep the input order and keep duplicates. Two equal intervals overlap each other.
    Raise ValueError for a malformed interval.
    """
    _check_intervals(intervals)
    # In a group of two or more, every member overlaps some other member.
    positions = [p for group in _group_positions(intervals) if len(group) > 1 for p in group]
    return [list(intervals[p]) for p in sorted(positions)]


def overlapping_ranges(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return the merged intervals that combine two or more originals, sorted by start.

    Raise ValueError for a malformed interval.
    """
    _check_intervals(intervals)
    return [
        [intervals[group[0]][0], max(intervals[p][1] for p in group)]
        for group in _group_positions(intervals)
        if len(group) > 1
    ]

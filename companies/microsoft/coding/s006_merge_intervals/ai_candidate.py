"""Merge closed intervals, and report which intervals overlap another one.

All three functions sort by start and then make a single left-to-right scan.
"""
from __future__ import annotations

from collections.abc import Sequence


def _validate(intervals: Sequence[Sequence[int]]) -> None:
    """Raise ValueError unless every interval is a [start, end] pair with start <= end."""
    for interval in intervals:
        if len(interval) != 2:
            raise ValueError(f"expected [start, end], got {interval!r}")
        start, end = interval
        if not start <= end:
            raise ValueError(f"start must not exceed end: {interval!r}")


def merge_intervals(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return the union of the intervals as disjoint intervals sorted by start.

    Intervals that share an endpoint are merged.
    """
    _validate(intervals)
    merged: list[list[int]] = []
    for interval in sorted(intervals, key=lambda pair: pair[0]):
        if merged and interval[0] <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], interval[1])
        else:
            merged.append(interval)
    return merged


def _overlap_groups(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Group the indices of intervals that end up in the same merged range."""
    groups: list[list[int]] = []
    order = sorted(range(len(intervals)), key=lambda i: intervals[i][0])
    for index in order:
        start = intervals[index][0]
        if groups and start <= max(intervals[i][1] for i in groups[-1]):
            groups[-1].append(index)
        else:
            groups.append([index])
    return groups


def overlapping_intervals(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return every original interval that overlaps at least one other interval.

    Duplicates are separate intervals, so equal intervals overlap each other.
    """
    _validate(intervals)
    return [
        list(intervals[index])
        for group in _overlap_groups(intervals)
        if len(group) > 1
        for index in group
    ]


def overlapping_ranges(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return the merged ranges that were built from two or more intervals."""
    _validate(intervals)
    ranges: list[list[int]] = []
    for group in _overlap_groups(intervals):
        if len(group) > 1:
            start = intervals[group[0]][0]
            end = max(intervals[index][1] for index in group)
            ranges.append([start, end])
    return ranges

"""Merge overlapping intervals, plus the small-range, gap, half-open and stream variants.

The list functions sort by start and sweep once, so they run in O(n log n) time.
The small-range variant replaces the sort with an array and runs in O(n + max_value).
The stream variant holds a single open block and uses O(1) extra space.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence


def _validate(interval: Sequence[int]) -> tuple[int, int]:
    """Unpack an interval, raising ValueError if it is not a valid [start, end]."""
    if len(interval) != 2:
        raise ValueError(f"interval must have exactly two values: {interval!r}")
    start, end = interval
    if not start <= end:
        raise ValueError(f"interval start is greater than its end: {interval!r}")
    return start, end


def merge_intervals(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Merge closed intervals. A shared endpoint counts as an overlap."""
    merged: list[list[int]] = []
    for start, end in sorted(_validate(interval) for interval in intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def merge_intervals_in_range(
    intervals: Sequence[Sequence[int]], max_value: int
) -> list[list[int]]:
    """Merge closed intervals whose integer endpoints lie in 0..max_value.

    Uses an array indexed by start in place of a sort.
    Raises ValueError for a malformed or out-of-range interval.
    """
    if max_value < 0:
        raise ValueError("max_value must be non-negative")

    end_by_start = [-1] * (max_value + 1)
    for interval in intervals:
        start, end = _validate(interval)
        if start < 0 or end > max_value:
            raise ValueError(f"interval outside 0..{max_value}: {interval!r}")
        end_by_start[start] = end

    merged: list[list[int]] = []
    for start, end in enumerate(end_by_start):
        if end < 0:
            continue
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def merge_with_gap(
    intervals: Sequence[Sequence[int]], max_gap: int
) -> list[list[int]]:
    """Merge closed intervals that overlap or lie at most max_gap apart.

    Raises ValueError for a malformed interval or a negative max_gap.
    """
    if not max_gap >= 0:
        raise ValueError("max_gap must be non-negative")

    merged: list[list[int]] = []
    for start, end in sorted(_validate(interval) for interval in intervals):
        if merged and start - merged[-1][1] <= max_gap:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def merge_half_open(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Merge half-open intervals [start, end).

    Back-to-back intervals share no point, so they are kept separate.
    """
    merged: list[list[int]] = []
    for start, end in sorted(_validate(interval) for interval in intervals):
        if merged and start < merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def merge_sorted_stream(stream: Iterable[Sequence[int]]) -> Iterator[list[int]]:
    """Lazily merge closed intervals that arrive in order of start.

    Each merged interval is yielded as soon as a later start passes its end.
    Raises ValueError for a malformed interval or a decreasing start.
    """
    current: list[int] | None = None
    last_start: int | None = None
    for interval in stream:
        start, end = _validate(interval)
        if last_start is not None and start < last_start:
            raise ValueError("stream must be ordered by start")
        last_start = start

        if current is None:
            current = interval
        elif start <= current[1]:
            current[1] = max(current[1], end)
        else:
            yield current
            current = interval

    if current is not None:
        yield current

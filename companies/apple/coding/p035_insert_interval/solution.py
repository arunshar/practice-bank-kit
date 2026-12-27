"""p035: Insert an interval into a sorted list, with four variants."""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Iterator, Sequence
from heapq import merge


def _checked_pair(interval: Sequence[int]) -> tuple[int, int]:
    """Return (start, end), or raise ValueError when the pair is malformed."""
    if len(interval) != 2:
        raise ValueError(f"expected [start, end], got {interval!r}")
    start, end = interval
    # Written as "not <=" so that a NaN endpoint is rejected as well.
    if not start <= end:
        raise ValueError(f"start must not exceed end, got {interval!r}")
    return start, end


def _closed_entries(intervals: Sequence[Sequence[int]]) -> Iterator[tuple[int, int]]:
    """Yield the stored pairs, checking that they are ordered and disjoint."""
    previous_end = None
    for item in intervals:
        start, end = _checked_pair(item)
        # Both ends are included, so a shared endpoint is already an overlap.
        if previous_end is not None and start <= previous_end:
            raise ValueError(f"entries out of order or overlapping at {item!r}")
        previous_end = end
        yield start, end


def _half_open_entries(
    intervals: Sequence[Sequence[int]],
) -> Iterator[tuple[int, int]]:
    """Yield the stored [start, end) pairs, checking order and overlap."""
    previous_end = None
    for item in intervals:
        start, end = _checked_pair(item)
        if start == end:
            raise ValueError(f"empty entry {item!r}")
        # The end is not included, so start == previous_end is allowed here.
        if previous_end is not None and start < previous_end:
            raise ValueError(f"entries out of order or overlapping at {item!r}")
        previous_end = end
        yield start, end


def insert_interval(
    intervals: Sequence[Sequence[int]], new_interval: Sequence[int]
) -> list[list[int]]:
    """Return the ordered, non-overlapping list after adding new_interval.

    Both ends are included, so a shared endpoint counts as an overlap.
    The inputs are not changed. Raise ValueError for a malformed pair and for
    stored entries that are out of order or that overlap.
    """
    merged_start, merged_end = _checked_pair(new_interval)
    result: list[list[int]] = []
    placed = False  # becomes True once the merged interval is in result

    for start, end in _closed_entries(intervals):
        if end < merged_start:
            result.append([start, end])  # entirely to the left
        elif start > merged_end:
            if not placed:
                result.append([merged_start, merged_end])
                placed = True
            result.append([start, end])  # entirely to the right
        else:
            merged_start = min(merged_start, start)
            merged_end = max(merged_end, end)

    if not placed:  # nothing was to the right of the new interval
        result.append([merged_start, merged_end])
    return result


def insert_in_place(intervals: list[list[int]], new_interval: Sequence[int]) -> None:
    """Add new_interval to the caller's list and return None.

    The rules match insert_interval. The function reads only a small number
    of entries, so it does not check the stored ones. Raise ValueError for a
    malformed new_interval, and leave the list unchanged in that case.
    """
    start, end = _checked_pair(new_interval)
    # Disjoint ordered entries have increasing starts AND increasing ends, so
    # both searches are valid. Entries low..high-1 are the ones that overlap.
    low = bisect_left(intervals, start, key=lambda pair: pair[1])
    high = bisect_right(intervals, end, key=lambda pair: pair[0])
    if low < high:
        start = min(start, intervals[low][0])
        end = max(end, intervals[high - 1][1])
    intervals[low:high] = [[start, end]]


def insert_half_open(
    intervals: Sequence[Sequence[int]], new_interval: Sequence[int]
) -> list[list[int]]:
    """Return the ordered list after adding new_interval, with ends excluded.

    Intervals that only touch stay separate. An empty new_interval changes
    nothing. The inputs are not changed. Raise ValueError for a malformed
    pair, an empty stored entry, or stored entries that are out of order or
    that overlap.
    """
    merged_start, merged_end = _checked_pair(new_interval)
    if merged_start == merged_end:
        return [[start, end] for start, end in _half_open_entries(intervals)]

    result: list[list[int]] = []
    placed = False
    for start, end in _half_open_entries(intervals):
        if end <= merged_start:
            result.append([start, end])
        elif start >= merged_end:
            if not placed:
                result.append([merged_start, merged_end])
                placed = True
            result.append([start, end])
        else:
            merged_start = min(merged_start, start)
            merged_end = max(merged_end, end)
    if not placed:
        result.append([merged_start, merged_end])
    return result


def insert_many(
    intervals: Sequence[Sequence[int]], new_intervals: Sequence[Sequence[int]]
) -> list[list[int]]:
    """Return the ordered, non-overlapping list after adding every new interval.

    new_intervals may come in any order and may overlap each other. Both ends
    are included. The inputs are not changed. Raise ValueError for a malformed
    pair and for stored entries that are out of order or that overlap.
    """
    # Only the new intervals need sorting. The stored ones are in order.
    added = sorted(_checked_pair(item) for item in new_intervals)
    result: list[list[int]] = []
    for start, end in merge(_closed_entries(intervals), added):
        if result and start <= result[-1][1]:
            result[-1][1] = max(result[-1][1], end)
        else:
            result.append([start, end])
    return result


def remove_range(
    intervals: Sequence[Sequence[int]], removed: Sequence[int]
) -> list[list[int]]:
    """Return the ordered list that is left after removed is cut out.

    Ends are excluded. An empty removed range changes nothing. The inputs are
    not changed. Raise ValueError for a malformed pair, an empty stored entry,
    or stored entries that are out of order or that overlap.
    """
    cut_start, cut_end = _checked_pair(removed)
    result: list[list[int]] = []
    for start, end in _half_open_entries(intervals):
        # The first test also covers an empty cut inside an entry, which would
        # otherwise split that entry into two touching pieces.
        if cut_start == cut_end or end <= cut_start or start >= cut_end:
            result.append([start, end])
            continue
        if start < cut_start:
            result.append([start, cut_start])
        if cut_end < end:
            result.append([cut_end, end])
    return result

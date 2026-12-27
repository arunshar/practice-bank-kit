"""p009: Merge overlapping intervals, with four variants."""
from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence


def _checked_pair(interval: Sequence[int]) -> tuple[int, int]:
    """Return (start, end), or raise ValueError when the entry is malformed."""
    if len(interval) != 2:
        raise ValueError(f"expected [start, end], got {interval!r}")
    start, end = interval
    # Written as "not <=" so that a NaN endpoint is rejected as well.
    if not start <= end:
        raise ValueError(f"start must not exceed end, got {interval!r}")
    return start, end


def merge_intervals(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return non-overlapping [start, end] pairs that cover the same points.

    Both ends are included, so a shared endpoint counts as an overlap.
    Any output order is accepted. Raise ValueError for a malformed interval.
    """
    merged: list[list[int]] = []
    for start, end in sorted(_checked_pair(item) for item in intervals):
        if merged and start <= merged[-1][1]:
            # max() matters: the new interval may lie inside the last block.
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def merge_intervals_in_range(
    intervals: Sequence[Sequence[int]], max_value: int
) -> list[list[int]]:
    """Return the same result as merge_intervals for integers in 0..max_value.

    Raise ValueError for a malformed interval, for an endpoint outside
    0..max_value, and for a negative max_value.
    """
    if max_value < 0:
        raise ValueError("max_value must not be negative")

    # furthest[s] is the largest end among intervals that start at s, or -1.
    furthest = [-1] * (max_value + 1)
    for item in intervals:
        start, end = _checked_pair(item)
        # Without this check a negative start would index from the list's end.
        if start < 0 or end > max_value:
            raise ValueError(f"endpoint outside 0..{max_value}: {item!r}")
        furthest[start] = max(furthest[start], end)

    merged: list[list[int]] = []
    for start, end in enumerate(furthest):
        if end == -1:
            continue  # no interval starts here
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def merge_with_gap(
    intervals: Sequence[Sequence[int]], max_gap: int
) -> list[list[int]]:
    """Return merged pairs, also joining intervals at most max_gap apart.

    A gap of exactly max_gap joins. Any output order is accepted.
    Raise ValueError for a malformed interval or a negative max_gap.
    """
    if not max_gap >= 0:
        raise ValueError("max_gap must not be negative")
    merged: list[list[int]] = []
    for start, end in sorted(_checked_pair(item) for item in intervals):
        if merged and start - merged[-1][1] <= max_gap:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def merge_half_open(intervals: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return merged pairs when each interval holds its start but not its end.

    Intervals that only touch stay separate, and empty intervals are dropped.
    Any output order is accepted. Raise ValueError for a malformed interval.
    """
    merged: list[list[int]] = []
    for start, end in sorted(_checked_pair(item) for item in intervals):
        if start == end:
            continue  # [5, 5) holds no point
        if merged and start < merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def merge_sorted_stream(stream: Iterable[Sequence[int]]) -> Iterator[list[int]]:
    """Yield merged [start, end] pairs from intervals ordered by start.

    Both ends are included. Yield each pair as soon as a later start proves
    that it is finished, and yield the last pair when the stream ends.
    Raise ValueError for a malformed interval or a start that decreases.
    """
    current: list[int] | None = None
    previous_start: int | None = None
    for item in stream:
        start, end = _checked_pair(item)
        if previous_start is not None and start < previous_start:
            raise ValueError("starts must not decrease")
        previous_start = start
        if current is None:
            current = [start, end]
        elif start <= current[1]:
            current[1] = max(current[1], end)
        else:
            yield current
            current = [start, end]
    if current is not None:
        yield current

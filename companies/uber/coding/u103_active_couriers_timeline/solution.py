"""u103: timeline of how many couriers are active.

A shift (start, end) is active from start up to, but not including, end.
"""

from __future__ import annotations

import heapq
from bisect import bisect_right
from collections.abc import Iterable, Iterator, Sequence
from itertools import groupby

Segment = list[int]  # [segment start, segment end, count]


def _checked(entry: Sequence[int], size: int) -> tuple[int, ...]:
    """Return the entry as a tuple, or raise ValueError."""
    if not isinstance(entry, (list, tuple)) or len(entry) != size:
        raise ValueError(f"expected {size} integers, got {entry!r}")
    if any(isinstance(x, bool) or not isinstance(x, int) for x in entry):
        raise ValueError(f"every value must be an integer: {entry!r}")
    if not 0 <= entry[0] < entry[1]:
        raise ValueError(f"expected 0 <= start < end: {entry!r}")
    return tuple(entry)


def _segments(changes: Iterable[tuple[int, int]]) -> Iterator[Segment]:
    """Turn (time, net change) pairs with increasing times into segments."""
    running = since = 0
    for time, change in changes:
        if change == 0:
            continue  # the count stays the same, so the open segment goes on
        if running > 0:
            yield [since, time, running]
        running += change
        since = time


def active_couriers_timeline(couriers: Iterable[Sequence[int]]) -> list[Segment]:
    """Return [start, end, count] for each stretch with an active courier.

    The segments are in time order, and the count differs between two segments
    that touch. An empty input gives []. Raise ValueError unless every entry
    holds two integers with 0 <= start < end.
    """
    change: dict[int, int] = {}
    for entry in couriers:
        start, end = _checked(entry, 2)
        change[start] = change.get(start, 0) + 1
        change[end] = change.get(end, 0) - 1
    return list(_segments(sorted(change.items())))


def capacity_timeline(shifts: Iterable[Sequence[int]]) -> list[Segment]:
    """Return [start, end, total capacity] for each stretch with a courier.

    Each shift is (start, end, capacity). The total differs between two
    segments that touch. Raise ValueError for a bad shift or for a capacity
    that is not an integer of at least 1.
    """
    change: dict[int, int] = {}
    for entry in shifts:
        start, end, capacity = _checked(entry, 3)
        if capacity < 1:
            raise ValueError(f"the capacity must be at least 1: {entry!r}")
        change[start] = change.get(start, 0) + capacity
        change[end] = change.get(end, 0) - capacity
    return list(_segments(sorted(change.items())))


def active_groups_timeline(
    couriers: Iterable[Sequence[int]],
) -> list[tuple[int, int, list[int]]]:
    """Return (start, end, ids) for each stretch with an unchanged, non-empty group.

    The ids are input positions in increasing order. A new segment begins when
    the group changes, even if its size does not. Raise ValueError for an entry
    that active_couriers_timeline would reject.
    """
    starting: dict[int, list[int]] = {}
    stopping: dict[int, list[int]] = {}
    for index, entry in enumerate(couriers):
        start, end = _checked(entry, 2)
        starting.setdefault(start, []).append(index)
        stopping.setdefault(end, []).append(index)
    result: list[tuple[int, int, list[int]]] = []
    active: set[int] = set()
    since = 0
    for time in sorted(starting.keys() | stopping.keys()):
        if active:
            result.append((since, time, sorted(active)))
        active.difference_update(stopping.get(time, ()))
        active.update(starting.get(time, ()))
        since = time
    return result


def _ordered_changes(shifts: Iterable[Sequence[int]]) -> Iterator[tuple[int, int]]:
    """Yield (time, change) with times that never decrease, for shifts in start order."""
    ends: list[int] = []  # heap with the end of each shift that is still open
    last_start = 0
    for entry in shifts:
        start, end = _checked(entry, 2)
        if start < last_start:
            raise ValueError(f"start {start} comes after start {last_start}")
        last_start = start
        # No later shift can add a change before this start, so these are final.
        while ends and ends[0] <= start:
            yield heapq.heappop(ends), -1
        heapq.heappush(ends, end)
        yield start, 1
    while ends:
        yield heapq.heappop(ends), -1


def _joined(changes: Iterable[tuple[int, int]]) -> Iterator[tuple[int, int]]:
    """Add up neighboring changes that share one time."""
    for time, group in groupby(changes, key=lambda item: item[0]):
        yield time, sum(change for _, change in group)


def timeline_from_ordered_shifts(shifts: Iterable[Sequence[int]]) -> Iterator[Segment]:
    """Return an iterator over the segments of active_couriers_timeline.

    The shifts must arrive in order of start. Raise ValueError, while iterating,
    at the first bad shift or the first one that starts before an earlier one.
    """
    return _segments(_joined(_ordered_changes(shifts)))


class CourierTimeline:
    """Answer how many couriers are active at a given time."""

    def __init__(self, couriers: Iterable[Sequence[int]]) -> None:
        """Raise ValueError for an entry that active_couriers_timeline rejects."""
        self._segments = active_couriers_timeline(couriers)
        self._starts = [segment[0] for segment in self._segments]

    def count_at(self, time: int) -> int:
        """Return the number of couriers active at `time`, or 0 if there are none.

        Raise ValueError if time is not an integer.
        """
        if isinstance(time, bool) or not isinstance(time, int):
            raise ValueError(f"time must be an integer, got {time!r}")
        spot = bisect_right(self._starts, time) - 1  # last segment that has begun
        if spot < 0:
            return 0
        _, end, count = self._segments[spot]
        return count if time < end else 0

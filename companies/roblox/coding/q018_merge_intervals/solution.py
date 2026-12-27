"""q018: Merge overlapping intervals."""

from bisect import bisect_left, bisect_right
from typing import List, Sequence, Tuple


def _is_int(value: object) -> bool:
    """Return True for a real int. A bool does not count."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_interval(interval: Sequence[int]) -> Tuple[int, int]:
    """Return (start, end), or raise ValueError when the pair is invalid."""
    if not isinstance(interval, (list, tuple)) or len(interval) != 2:
        raise ValueError("an interval must be a list or tuple of two values")
    start, end = interval
    if not _is_int(start) or not _is_int(end):
        raise ValueError("both endpoints must be ints")
    if start > end:
        raise ValueError("start must not be greater than end")
    return start, end


def merge_intervals(intervals: Sequence[Sequence[int]]) -> List[List[int]]:
    """Return the shortest ordered list of intervals covering the same points.

    Both ends of an interval are included, so intervals that touch are joined.
    The input is not changed. An invalid interval raises ValueError.
    """
    return merge_with_gap(intervals, 0)


def merge_with_gap(
    intervals: Sequence[Sequence[int]], max_gap: int
) -> List[List[int]]:
    """Return the merged list, also joining across gaps of at most max_gap.

    The input is not changed. An invalid interval, or a max_gap that is not an
    int of at least 0, raises ValueError.
    """
    if not _is_int(max_gap) or max_gap < 0:
        raise ValueError("max_gap must be an int that is at least 0")
    merged: List[List[int]] = []
    # sorted() builds a new list, so the caller's list keeps its order.
    for start, end in sorted(_check_interval(item) for item in intervals):
        if merged and start - merged[-1][1] <= max_gap:
            # The new interval may end inside the current one, so take the max.
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def merge_half_open(slots: Sequence[Sequence[int]]) -> List[List[int]]:
    """Return the ordered merged slots, where a slot excludes its end.

    Slots that only touch stay separate. The input is not changed. An invalid
    or empty slot (start equal to end) raises ValueError.
    """
    pairs = [_check_interval(slot) for slot in slots]
    if any(start == end for start, end in pairs):
        raise ValueError("a slot must have start < end")
    merged: List[List[int]] = []
    for start, end in sorted(pairs):
        if merged and start < merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def total_covered(intervals: Sequence[Sequence[int]]) -> int:
    """Return the total length covered, counting shared parts once.

    The length of one interval is end - start. An invalid interval raises
    ValueError.
    """
    return sum(end - start for start, end in merge_intervals(intervals))


def insert_interval(
    merged: Sequence[Sequence[int]], new: Sequence[int]
) -> List[List[int]]:
    """Return the merged list that covers everything in merged and in new.

    merged must be in increasing order, and no two of its intervals may share
    a point. Anything else raises ValueError. The input is not changed.
    """
    pairs = [_check_interval(item) for item in merged]
    for (_, left_end), (right_start, _) in zip(pairs, pairs[1:]):
        if right_start <= left_end:
            raise ValueError("merged must be ordered and must not overlap")
    start, end = _check_interval(new)

    before: List[List[int]] = []
    after: List[List[int]] = []
    for left, right in pairs:
        if right < start:
            before.append([left, right])
        elif left > end:
            after.append([left, right])
        else:  # This interval shares a point with the growing one.
            start = min(start, left)
            end = max(end, right)
    return before + [[start, end]] + after


class IntervalSet:
    """Holds the points covered by all intervals added so far."""

    def __init__(self) -> None:
        """Create a set that covers nothing."""
        # The stored intervals are disjoint and ordered, so each of these two
        # lists is strictly increasing.
        self._starts: List[int] = []
        self._ends: List[int] = []

    def add(self, start: int, end: int) -> None:
        """Add one interval with both ends included.

        An invalid interval raises ValueError and changes nothing.
        """
        start, end = _check_interval((start, end))
        # Stored intervals low .. high - 1 share a point with the new one.
        low = bisect_left(self._ends, start)  # first with stored end >= start
        high = bisect_right(self._starts, end)  # first with stored start > end
        if low < high:
            start = min(start, self._starts[low])
            end = max(end, self._ends[high - 1])
        self._starts[low:high] = [start]
        self._ends[low:high] = [end]

    def intervals(self) -> List[List[int]]:
        """Return the current merged intervals in increasing order."""
        return [[s, e] for s, e in zip(self._starts, self._ends)]

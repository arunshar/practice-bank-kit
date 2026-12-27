"""Fewest intervals to delete so that no two of the remaining ones overlap.

Deleting the fewest intervals is the same as keeping the most, so the base question is
solved with the classic greedy scan over intervals sorted by end. The two length goals
use weighted interval scheduling with a binary search. Every function runs in
O(n log n) time, except that the capacity version also pays O(capacity) per interval to
maintain its list of open rooms.

Intervals are half-open pairs (start, end) with start < end. No function modifies its
input.
"""
from __future__ import annotations

import re
import sys
from bisect import bisect_left, bisect_right, insort
from collections.abc import Iterable, Sequence

Interval = Sequence[int]

_INTEGER = re.compile(r"-?[0-9]+")


def _validate(interval: Interval) -> tuple[int, int]:
    """Return the interval as a (start, end) tuple, or raise ValueError."""
    if len(interval) != 2:
        raise ValueError(f"expected a (start, end) pair, got {interval!r}")
    start, end = interval
    if start >= end:
        raise ValueError(f"start must be smaller than end, got {interval!r}")
    return start, end


def _greedy_keep(intervals: Sequence[Interval], closed: bool = False) -> list[int]:
    """Return the positions of a largest set of compatible intervals."""
    pairs = [_validate(interval) for interval in intervals]
    order = sorted(range(len(pairs)), key=lambda i: pairs[i][1])
    kept: list[int] = []
    last_end: int | None = None
    for i in order:
        start, end = pairs[i]
        if last_end is not None:
            conflict = start <= last_end if closed else start < last_end
            if conflict:
                continue
        kept.append(i)
        last_end = end
    return kept


def fewest_removals(intervals: Sequence[Interval]) -> int:
    """Return the minimum number of deletions that leaves no overlap."""
    return len(intervals) - len(_greedy_keep(intervals))


def fewest_removals_closed(intervals: Sequence[Interval]) -> int:
    """Return the minimum number of deletions when touching counts as overlap."""
    return len(intervals) - len(_greedy_keep(intervals, closed=True))


def intervals_to_remove(intervals: Sequence[Interval]) -> list[int]:
    """Return the sorted positions of one minimum set of intervals to delete."""
    kept = _greedy_keep(intervals)
    return [i for i in range(len(intervals)) if i not in kept]


def _schedule(intervals: Sequence[Interval], by_length: bool) -> tuple[int, int]:
    """Run weighted interval scheduling and return (kept count, kept length).

    Each score is a (goal, other) pair, where the goal is the kept length if
    `by_length` is true and the kept count otherwise.
    """
    pairs = sorted((_validate(interval) for interval in intervals), key=lambda p: p[1])
    ends = [end for _, end in pairs]
    best: list[tuple[int, int]] = [(0, 0)]
    for i, (start, end) in enumerate(pairs):
        length = end - start
        goal, other = best[bisect_right(ends, start)]
        if by_length:
            take = (goal + length, other + 1)
        else:
            take = (goal + 1, other + length)
        skip = best[i]
        best.append(take if take[0] > skip[0] else skip)
    goal, other = best[-1]
    return (other, goal) if by_length else (goal, other)


def longest_total_length(intervals: Sequence[Interval]) -> tuple[int, int]:
    """Return (total length, removals) for the largest remaining total length."""
    count, length = _schedule(intervals, by_length=True)
    return length, len(intervals) - count


def fewest_removals_longest_rest(intervals: Sequence[Interval]) -> tuple[int, int]:
    """Return (removals, total length) for the fewest removals."""
    count, length = _schedule(intervals, by_length=False)
    return len(intervals) - count, length


def fewest_removals_sorted_by_start(intervals: Iterable[Interval]) -> int:
    """Solve the base question in one pass and O(1) space for input sorted by start.

    Raises ValueError if the input is not sorted by start.
    """
    removals = 0
    prev_start: int | None = None
    last_end: int | None = None
    for interval in intervals:
        start, end = _validate(interval)
        if prev_start is not None and start < prev_start:
            raise ValueError("intervals must be sorted by start")
        prev_start = start
        if last_end is None or start >= last_end:
            last_end = end
        else:
            removals += 1
            last_end = min(last_end, end)
    return removals


def fewest_removals_with_capacity(intervals: Sequence[Interval], capacity: int) -> int:
    """Return the minimum deletions so that `capacity` rooms can host the rest.

    Sweeps by start and keeps the end times of the occupied rooms in sorted order. When
    there are too many, the interval that ends last is deleted.
    """
    if capacity < 1:
        raise ValueError("capacity must be at least 1")
    pairs = sorted((_validate(interval) for interval in intervals), key=lambda p: p[0])
    removals = 0
    open_ends: list[int] = []
    for start, end in pairs:
        finished = bisect_left(open_ends, start)
        del open_ends[:finished]
        insort(open_ends, end)
        if len(open_ends) > capacity:
            open_ends.pop()
            removals += 1
    return removals


def solve(text: str) -> str:
    """Parse `n` followed by n `start end` pairs and return the answer as a string."""
    tokens = text.split()
    if not all(_INTEGER.fullmatch(token) for token in tokens):
        raise ValueError("the input must contain only integers")
    values = [int(token) for token in tokens]
    if not values or values[0] < 0:
        raise ValueError("the input must start with a non-negative count")
    n, rest = values[0], values[1:]
    if len(rest) != 2 * n:
        raise ValueError(f"expected {2 * n} values after the count, got {len(rest)}")
    return str(fewest_removals([(rest[i], rest[i + 1]) for i in range(0, 2 * n, 2)]))


if __name__ == "__main__":
    print(solve(sys.stdin.read()))

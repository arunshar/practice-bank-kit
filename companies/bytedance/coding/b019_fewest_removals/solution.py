"""b019: fewest intervals to delete so that no two of the rest overlap.

fewest_removals                  base question, half-open intervals, O(n log n)
solve                            the same answer for the reported text input
longest_total_length             variant 1: largest kept length, then fewest removals
fewest_removals_longest_rest     variant 2: fewest removals, then largest kept length
fewest_removals_closed           variant 3: touching counts as overlap
intervals_to_remove              follow-up 1: positions of one smallest set to delete
fewest_removals_sorted_by_start  follow-up 3: input sorted by start, O(1) extra space
fewest_removals_with_capacity    follow-up 4: up to `capacity` intervals may overlap

An interval needs start < end. Except in fewest_removals_closed, intervals that only
touch do not overlap. Every function is iterative and leaves its input unchanged.
"""
from __future__ import annotations

import re
import sys
from bisect import bisect_right, insort
from collections.abc import Iterable, Sequence

Interval = Sequence[int]

# [0-9] matches only the ten ASCII digits, while \d and str.isdigit accept more.
_INTEGER = re.compile(r"-?[0-9]+")


def _check_interval(interval: Interval) -> None:
    """Raise ValueError unless the interval is a pair with start < end."""
    if len(interval) != 2:
        raise ValueError(f"an interval needs exactly two values, got {interval!r}")
    start, end = interval
    if not start < end:
        raise ValueError(f"the start must be before the end in {interval!r}")


def _kept_positions(intervals: Sequence[Interval], touching_overlaps: bool) -> list[int]:
    """Return the positions that the greedy scan keeps, in order of end."""
    for interval in intervals:
        _check_interval(interval)
    kept: list[int] = []
    last_end: int | None = None
    # The order among equal ends does not change how many intervals are kept.
    for position in sorted(range(len(intervals)), key=lambda i: intervals[i][1]):
        start, end = intervals[position]
        fits = (
            last_end is None
            or start > last_end
            or (start == last_end and not touching_overlaps)
        )
        if fits:
            kept.append(position)
            last_end = end
    return kept


def fewest_removals(intervals: Sequence[Interval]) -> int:
    """Return the smallest number of deletions that leaves no overlap."""
    return len(intervals) - len(_kept_positions(intervals, touching_overlaps=False))


def fewest_removals_closed(intervals: Sequence[Interval]) -> int:
    """Same as fewest_removals, but two intervals that touch also overlap."""
    return len(intervals) - len(_kept_positions(intervals, touching_overlaps=True))


def intervals_to_remove(intervals: Sequence[Interval]) -> list[int]:
    """Return the positions of one smallest set of deletions, in increasing order."""
    kept = set(_kept_positions(intervals, touching_overlaps=False))
    return [position for position in range(len(intervals)) if position not in kept]


def _best_selection(intervals: Sequence[Interval], length_first: bool) -> tuple[int, int]:
    """Weighted interval scheduling with a two-part score. Return (count, length).

    A tuple comparison ranks the first part and uses the second part to break ties.
    """
    for interval in intervals:
        _check_interval(interval)
    ordered = sorted(intervals, key=lambda interval: interval[1])
    ends = [interval[1] for interval in ordered]
    # best[i] is the highest score that uses only the first i intervals by end.
    best: list[tuple[int, int]] = [(0, 0)]
    for index, (start, end) in enumerate(ordered):
        gain = (end - start, 1) if length_first else (1, end - start)
        # The first `usable` intervals end at or before this start. Since start < end,
        # `usable` is never larger than `index`, so best[usable] is already known.
        usable = bisect_right(ends, start)
        previous = best[usable]
        take = (previous[0] + gain[0], previous[1] + gain[1])
        best.append(max(best[index], take))
    first, second = best[-1]
    return (second, first) if length_first else (first, second)


def longest_total_length(intervals: Sequence[Interval]) -> tuple[int, int]:
    """Return (total length, removals): largest kept length, then fewest removals."""
    count, length = _best_selection(intervals, length_first=True)
    return length, len(intervals) - count


def fewest_removals_longest_rest(intervals: Sequence[Interval]) -> tuple[int, int]:
    """Return (removals, total length): fewest removals, then largest kept length."""
    count, length = _best_selection(intervals, length_first=False)
    return len(intervals) - count, length


def fewest_removals_sorted_by_start(intervals: Iterable[Interval]) -> int:
    """Answer in one pass over intervals sorted by start, with O(1) extra space.

    Any iterable works, including a generator. An unsorted input raises ValueError.
    """
    removed = 0
    previous_start: int | None = None
    last_end: int | None = None
    for interval in intervals:
        _check_interval(interval)
        start, end = interval
        if previous_start is not None and start < previous_start:
            raise ValueError("the intervals must be sorted by start")
        previous_start = start
        if last_end is None or start >= last_end:
            last_end = end
        else:
            # One of the two must go. Keep the one that ends first.
            removed += 1
            last_end = min(last_end, end)
    return removed


def fewest_removals_with_capacity(intervals: Sequence[Interval], capacity: int) -> int:
    """Return the fewest deletions so that at most `capacity` intervals ever overlap."""
    if capacity < 1:
        raise ValueError("the capacity must be at least 1")
    for interval in intervals:
        _check_interval(interval)
    removed = 0
    running: list[int] = []  # the ends of the kept intervals still open, in order
    for start, end in sorted(intervals, key=lambda interval: interval[0]):
        del running[:bisect_right(running, start)]  # these ended at or before start
        insort(running, end)
        if len(running) > capacity:
            running.pop()  # drop the interval that ends last
            removed += 1
    return removed


def solve(text: str) -> str:
    """Read `n` and then n `start end` pairs, and return the answer as text."""
    tokens = text.split()
    for token in tokens:
        if not _INTEGER.fullmatch(token):
            raise ValueError(f"not an integer: {token!r}")
    numbers = [int(token) for token in tokens]
    if not numbers or numbers[0] < 0:
        raise ValueError("the input must start with a count that is not negative")
    if len(numbers) != 1 + 2 * numbers[0]:
        raise ValueError("the number of values does not match the count")
    return str(fewest_removals(list(zip(numbers[1::2], numbers[2::2]))))


if __name__ == "__main__":
    print(solve(sys.stdin.read()))

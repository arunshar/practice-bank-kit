"""l028: count distinct values in a huge sorted array."""

from __future__ import annotations

from typing import Any, Sequence


def _run_end(values: Sequence[Any], start: int, high: int) -> int:
    """Return the first index in start + 1 .. high whose entry differs from values[start].

    The caller promises that index high is past the run, or equals len(values).
    Index high itself is never read.
    """
    current = values[start]
    low = start + 1
    # Invariant: entries before low equal current, and the answer is in low .. high.
    while low < high:
        middle = (low + high) // 2
        if values[middle] == current:
            low = middle + 1
        else:
            high = middle
    return low


def _near_run_end(values: Sequence[Any], start: int) -> int:
    """Return the same index as _run_end, with a cost that depends on the run length."""
    n = len(values)
    current = values[start]
    low = start + 1  # every entry before low equals current
    step = 1
    high = start + step
    # Double the step until the probe leaves the run or the array.
    while high < n and values[high] == current:
        low = high + 1
        step *= 2
        high = start + step
    high = min(high, n)
    # The run ends somewhere in low .. high, so finish with a plain binary search.
    while low < high:
        middle = (low + high) // 2
        if values[middle] == current:
            low = middle + 1
        else:
            high = middle
    return low


def count_distinct(values: Sequence[Any]) -> int:
    """Return the number of distinct values in the sorted array values.

    An empty array returns 0.
    """
    n = len(values)
    count = 0
    start = 0
    while start < n:
        count += 1
        start = _run_end(values, start, n)  # first index of the next value, or n
    return count


def count_distinct_in_range(values: Sequence[Any], start: int, end: int) -> int:
    """Return the number of distinct values in positions start to end, both included.

    The array values is sorted. A range with start > end is empty and returns 0.
    Raise ValueError unless both positions are ints (not bools), start is in
    0 .. len(values) and end is in -1 .. len(values) - 1.
    """
    n = len(values)
    if type(start) is not int or type(end) is not int:
        raise ValueError("start and end must be ints")
    if not 0 <= start <= n or not -1 <= end <= n - 1:
        raise ValueError("start or end is outside the array")
    if start > end:
        return 0

    def count(low: int, high: int, first: Any, last: Any) -> int:
        # first and last are values[low] and values[high], so no entry is read twice.
        if first == last:  # this also covers low == high
            return 1
        middle = (low + high) // 2
        left_last = values[middle] if middle > low else first
        right_first = values[middle + 1] if middle + 1 < high else last
        total = count(low, middle, first, left_last)
        total += count(middle + 1, high, right_first, last)
        # Both halves counted the value that crosses the middle, so remove one.
        return total - 1 if left_last == right_first else total

    # The range halves at each level, so the depth is about log2(n).
    return count(start, end, values[start], values[end])


def count_distinct_any_k(values: Sequence[Any]) -> int:
    """Return the number of distinct values in the sorted array values.

    The number of distinct values may be anything from 0 to len(values).
    The function reads at most 3 * len(values) entries on every input.
    """
    n = len(values)
    count = 0
    start = 0
    while start < n:
        count += 1
        start = _near_run_end(values, start)
    return count


def value_counts(values: Sequence[Any]) -> list[tuple[Any, int]]:
    """Return a (value, count) pair for each distinct value, in array order.

    The array values is sorted. The value in a pair is the first entry of its group.
    An empty array returns an empty list.
    """
    n = len(values)
    pairs: list[tuple[Any, int]] = []
    start = 0
    while start < n:
        next_start = _near_run_end(values, start)
        pairs.append((values[start], next_start - start))
        start = next_start
    return pairs

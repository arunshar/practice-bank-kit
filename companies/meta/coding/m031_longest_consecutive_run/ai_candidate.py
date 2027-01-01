"""Longest run of consecutive integers, with bounds, streaming and ordered variants.

The batch functions use hash lookups and run in expected linear time.
RunTracker keeps run lengths at the run ends, so runs merge as values arrive.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple


def _check_int(value: int) -> None:
    """Raise ValueError unless value is a plain int (bool is rejected)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("every value must be an integer")


def longest_consecutive_run(nums: Sequence[int]) -> int:
    """Return how many members the longest consecutive run in nums has."""
    bounds = longest_run_bounds(nums)
    if bounds is None:
        return 0
    first, last = bounds
    return last - first + 1


def longest_run_bounds(nums: Sequence[int]) -> Optional[Tuple[int, int]]:
    """Return (first, last) of the longest run, or None for an empty list.

    When several runs share the longest length, the smallest first value wins.
    """
    for value in nums:
        _check_int(value)
    present = set(nums)
    best: Optional[Tuple[int, int]] = None
    best_length = 0
    for first in present:
        if first - 1 in present:
            continue
        last = first
        while last + 1 in present:
            last += 1
        length = last - first + 1
        if length > best_length:
            best = (first, last)
            best_length = length
    return best


class RunTracker:
    """Track the longest run of consecutive integers while values arrive."""

    def __init__(self) -> None:
        """Start with no values."""
        self._length_at: Dict[int, int] = {}

    def add(self, value: int) -> int:
        """Record value and return the longest run length so far.

        Each call merges the runs on both sides of value in O(1) expected time.
        """
        _check_int(value)
        if value not in self._length_at:
            left = self._length_at.get(value - 1, 0)
            right = self._length_at.get(value + 1, 0)
            length = left + 1 + right
            self._length_at[value] = length
            self._length_at[value - left] = length
            self._length_at[value + right] = length
        return max(self._length_at.values())


def longest_ordered_run(nums: Sequence[int]) -> int:
    """Return the length of the longest run whose members appear left to right.

    best_ending maps each value to the longest ordered run that ends with it.
    """
    best_ending: Dict[int, int] = {}
    for value in nums:
        _check_int(value)
        if value in best_ending:
            continue
        best_ending[value] = best_ending.get(value - 1, 0) + 1
    return max(best_ending.values(), default=0)


def longest_run_members(nums: Sequence[int]) -> List[int]:
    """Return the members of the longest run, from smallest to largest.

    The tie rule is the one of longest_run_bounds. An empty list gives [].
    """
    bounds = longest_run_bounds(nums)
    if bounds is None:
        return []
    first, last = bounds
    return list(range(first, last + 1))

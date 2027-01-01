"""Reference solution for m031: longest run of consecutive integers."""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Set, Tuple


def _check_int(value: int) -> None:
    """Raise ValueError unless value is a plain int (bool is rejected)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("every value must be an integer")


def longest_consecutive_run(nums: Sequence[int]) -> int:
    """Return how many members the longest consecutive run in nums has.

    The members may appear anywhere in nums, and repeats count once.
    Return 0 for an empty list. nums stays unchanged.
    Raise ValueError when a value is not an integer.
    """
    bounds = longest_run_bounds(nums)
    return 0 if bounds is None else bounds[1] - bounds[0] + 1


def longest_run_bounds(nums: Sequence[int]) -> Optional[Tuple[int, int]]:
    """Return the (first, last) members of the longest consecutive run in nums.

    When several runs share the longest length, return the one with the
    smallest first value. Return None for an empty list. nums stays unchanged.
    Raise ValueError when a value is not an integer.
    """
    for value in nums:
        _check_int(value)
    present: Set[int] = set(nums)
    best: Optional[Tuple[int, int]] = None
    best_length = 0
    # Loop over the set, not the list. A repeated run start in the list would
    # otherwise walk the same run again and again.
    for first in present:
        if first - 1 in present:
            continue  # first is inside a run, and that run's start handles it.
        last = first
        while last + 1 in present:
            last += 1
        length = last - first + 1
        # Set order is arbitrary, so the tie rule must be explicit.
        if best is None or length > best_length or (
            length == best_length and first < best[0]
        ):
            best = (first, last)
            best_length = length
    return best


def longest_run_members(nums: Sequence[int]) -> List[int]:
    """Return the members of the longest run in nums, in ascending order.

    When several runs share the longest length, return the one with the
    smallest first value. Return [] for an empty list. nums stays unchanged.
    Raise ValueError when a value is not an integer.
    """
    bounds = longest_run_bounds(nums)
    return [] if bounds is None else list(range(bounds[0], bounds[1] + 1))


class RunTracker:
    """Track the longest run of consecutive integers while values arrive."""

    def __init__(self) -> None:
        """Start with no values."""
        # Every value seen is a key. The stored length is kept correct only at
        # the two ends of each run, and interior entries may be out of date.
        self._length_at: Dict[int, int] = {}
        self._best = 0

    def add(self, value: int) -> int:
        """Record value and return the longest run length among all values so far.

        Adding a value that is already recorded changes nothing.
        Raise ValueError when value is not an integer, and record nothing.
        """
        _check_int(value)
        if value in self._length_at:
            return self._best
        # value is new, so value - 1 can only be the right end of its run and
        # value + 1 can only be the left end of its run.
        left = self._length_at.get(value - 1, 0)
        right = self._length_at.get(value + 1, 0)
        length = left + 1 + right
        self._length_at[value] = length
        self._length_at[value - left] = length
        self._length_at[value + right] = length
        self._best = max(self._best, length)
        return self._best


def longest_ordered_run(nums: Sequence[int]) -> int:
    """Return the length of the longest run whose members appear left to right.

    Each member is 1 larger than the previous member and sits at a later
    position in nums. Other values may sit between them.
    Return 0 for an empty list. nums stays unchanged.
    Raise ValueError when a value is not an integer.
    """
    # best_ending[v] = longest ordered run that ends with value v so far.
    best_ending: Dict[int, int] = {}
    best = 0
    for value in nums:
        _check_int(value)
        # best_ending[value - 1] never decreases, so the newest result for
        # value is at least as long as any older one and may replace it.
        best_ending[value] = best_ending.get(value - 1, 0) + 1
        best = max(best, best_ending[value])
    return best

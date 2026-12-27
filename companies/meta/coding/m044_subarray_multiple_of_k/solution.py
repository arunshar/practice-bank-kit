"""Reference solution for m044: subarray whose sum is a multiple of k."""
from __future__ import annotations

from typing import Dict, Optional, Sequence, Tuple


def _check_positive_int(value: int, name: str) -> None:
    """Raise ValueError unless value is a plain int of at least 1."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1")


def _first_match(
    nums: Sequence[int], k: int, min_length: int
) -> Optional[Tuple[int, int]]:
    """Return the match with the smallest end, then the smallest start."""
    # first_cut[r] = smallest number of leading elements whose sum leaves
    # remainder r. Zero elements have the sum 0.
    first_cut: Dict[int, int] = {0: 0}
    remainder = 0
    for end, value in enumerate(nums, start=1):
        # In Python the result is in 0..k-1, even for a negative value.
        remainder = (remainder + value) % k
        # setdefault keeps the earliest cut, which gives the longest subarray.
        start = first_cut.setdefault(remainder, end)
        if end - start >= min_length:
            return start, end
    return None


def has_multiple_subarray(nums: Sequence[int], k: int) -> bool:
    """Return True when a subarray of 2 or more elements sums to a multiple of k.

    A sum of 0 is a multiple of every k. Values may be negative.
    nums stays unchanged.
    Raise ValueError when k is not an integer of at least 1.
    """
    _check_positive_int(k, "k")
    return _first_match(nums, k, 2) is not None


def find_multiple_subarray(
    nums: Sequence[int], k: int
) -> Optional[Tuple[int, int]]:
    """Return (start, end) so that nums[start:end] qualifies, or None.

    A subarray qualifies when it has 2 or more elements and its sum is a
    multiple of k. Return the one with the smallest end, and break ties by
    the smallest start. nums stays unchanged.
    Raise ValueError when k is not an integer of at least 1.
    """
    _check_positive_int(k, "k")
    return _first_match(nums, k, 2)


def has_multiple_subarray_of_length(
    nums: Sequence[int], k: int, min_length: int
) -> bool:
    """Return True when a subarray of min_length or more elements qualifies.

    A subarray qualifies when its sum is a multiple of k. nums stays unchanged.
    Raise ValueError when k or min_length is not an integer of at least 1.
    """
    _check_positive_int(k, "k")
    _check_positive_int(min_length, "min_length")
    return _first_match(nums, k, min_length) is not None


def shortest_multiple_subarray(nums: Sequence[int], k: int) -> int:
    """Return the length of the shortest qualifying subarray, or 0 if none.

    A subarray qualifies when it has 2 or more elements and its sum is a
    multiple of k. nums stays unchanged.
    Raise ValueError when k is not an integer of at least 1.
    """
    _check_positive_int(k, "k")
    # last_cut[r] = latest cut with remainder r among the cuts that are at
    # least 2 positions behind the current end.
    last_cut: Dict[int, int] = {}
    best = 0
    previous = 0  # remainder of the cut at end - 1
    for end, value in enumerate(nums, start=1):
        remainder = (previous + value) % k
        start = last_cut.get(remainder)
        if start is not None and (best == 0 or end - start < best):
            best = end - start
            if best == 2:  # no qualifying subarray can be shorter
                return best
        # The cut at end - 1 becomes usable from the next end onward.
        last_cut[previous] = end - 1
        previous = remainder
    return best

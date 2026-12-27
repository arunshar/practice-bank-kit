"""Reference solution for m016: count subarrays whose sum equals k."""
from __future__ import annotations

from typing import Dict, Sequence


def _check_int(k: int) -> None:
    """Raise ValueError unless k is a plain int (bool is rejected)."""
    if isinstance(k, bool) or not isinstance(k, int):
        raise ValueError("k must be an integer")


def count_subarrays_with_sum(nums: Sequence[int], k: int) -> int:
    """Return how many non-empty contiguous subarrays of nums add up to k.

    Values may be negative. nums stays unchanged.
    Raise ValueError when k is not an integer.
    """
    _check_int(k)
    # seen[p] = number of earlier cut points whose prefix sum is p.
    # The cut before index 0 has prefix sum 0.
    seen: Dict[int, int] = {0: 1}
    prefix = 0
    total = 0
    for value in nums:
        prefix += value
        # Look up before inserting, so the empty subarray is never counted.
        total += seen.get(prefix - k, 0)
        seen[prefix] = seen.get(prefix, 0) + 1
    return total


def longest_subarray_with_sum(nums: Sequence[int], k: int) -> int:
    """Return the length of the longest non-empty subarray that adds up to k.

    Return 0 when no subarray does. nums stays unchanged.
    Raise ValueError when k is not an integer.
    """
    _check_int(k)
    # first_cut[p] = smallest number of leading elements whose sum is p.
    first_cut: Dict[int, int] = {0: 0}
    prefix = 0
    best = 0
    for end, value in enumerate(nums, start=1):
        prefix += value
        start = first_cut.get(prefix - k)
        if start is not None:
            best = max(best, end - start)
        # Keep the earliest cut only, because it gives the longest subarray.
        first_cut.setdefault(prefix, end)
    return best


def count_subarrays_divisible_by(nums: Sequence[int], k: int) -> int:
    """Return how many non-empty subarrays of nums have a sum that is a multiple of k.

    Zero and negative multiples count. nums stays unchanged.
    Raise ValueError when k is not an integer or is below 1.
    """
    _check_int(k)
    if k < 1:
        raise ValueError("k must be at least 1")
    seen: Dict[int, int] = {0: 1}
    remainder = 0
    total = 0
    for value in nums:
        # Python's % is in [0, k) for k > 0, even when the sum is negative.
        remainder = (remainder + value) % k
        matches = seen.get(remainder, 0)
        total += matches
        seen[remainder] = matches + 1
    return total


def _count_at_most(nums: Sequence[int], limit: int) -> int:
    """Count non-empty subarrays with sum <= limit. All values must be >= 0."""
    if limit < 0:
        return 0
    start = 0
    window = 0
    total = 0
    for end, value in enumerate(nums):
        window += value
        # limit >= 0, so the loop stops at the latest when the window is empty.
        while window > limit:
            window -= nums[start]
            start += 1
        # Every start in [start, end] gives a sum within the limit.
        total += end - start + 1
    return total


def count_subarrays_with_sum_nonnegative(nums: Sequence[int], k: int) -> int:
    """Return how many non-empty subarrays of nums add up to k.

    Every value in nums must be zero or positive. nums stays unchanged.
    Raise ValueError when k is not an integer or when a value is negative.
    """
    _check_int(k)
    if any(value < 0 for value in nums):
        raise ValueError("every value must be zero or positive")
    return _count_at_most(nums, k) - _count_at_most(nums, k - 1)

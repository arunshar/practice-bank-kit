"""Count subarrays by sum, using prefix sums and sliding windows.

Every function runs in linear expected time and leaves its input unchanged.
"""
from __future__ import annotations

from collections import Counter
from itertools import accumulate
from typing import Dict, Sequence


def _require_int(k: int) -> None:
    """Raise ValueError unless k is a plain integer."""
    if isinstance(k, bool) or not isinstance(k, int):
        raise ValueError("k must be an integer")


def count_subarrays_with_sum(nums: Sequence[int], k: int) -> int:
    """Return the number of non-empty subarrays of nums that add up to k."""
    _require_int(k)
    prefix_counts: Dict[int, int] = {0: 1}
    prefix = 0
    total = 0
    for value in nums:
        prefix += value
        total += prefix_counts.get(prefix - k, 0)
        prefix_counts[prefix] = prefix_counts.get(prefix, 0) + 1
    return total


def longest_subarray_with_sum(nums: Sequence[int], k: int) -> int:
    """Return the length of the longest subarray that adds up to k, or 0."""
    _require_int(k)
    cut_at: Dict[int, int] = {0: 0}
    prefix = 0
    longest = 0
    for end, value in enumerate(nums, start=1):
        prefix += value
        if prefix - k in cut_at:
            longest = max(longest, end - cut_at[prefix - k])
        cut_at[prefix] = end
    return longest


def count_subarrays_divisible_by(nums: Sequence[int], k: int) -> int:
    """Return the number of non-empty subarrays whose sum is a multiple of k.

    Two prefix sums with the same remainder enclose a divisible subarray, so
    each group of c equal remainders contributes c * (c - 1) / 2 subarrays.
    """
    _require_int(k)
    if k < 1:
        raise ValueError("k must be at least 1")
    remainders = Counter(prefix % k for prefix in accumulate(nums))
    return sum(c * (c - 1) // 2 for c in remainders.values())


def _count_at_most(nums: Sequence[int], limit: int) -> int:
    """Return the number of non-empty subarrays with sum at most limit."""
    if limit < 0:
        return 0
    start = 0
    window = 0
    total = 0
    for end, value in enumerate(nums):
        window += value
        while window > limit:
            window -= nums[start]
            start += 1
        total += end - start + 1
    return total


def count_subarrays_with_sum_nonnegative(nums: Sequence[int], k: int) -> int:
    """Return the number of subarrays that add up to k, in constant extra memory.

    Raise ValueError when nums contains a negative value.
    """
    _require_int(k)
    if k < 0:
        return 0
    if any(value < 0 for value in nums):
        raise ValueError("every value must be zero or positive")
    return _count_at_most(nums, k) - _count_at_most(nums, k - 1)

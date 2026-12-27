"""Subarray sum variants built on prefix sums.

The sum of nums[i..j] equals prefix[j + 1] - prefix[i], so every variant scans
the array once and looks up the earlier prefix that would complete a match.
Each function runs in O(n) expected time and O(n) space. Bounds are 0-based and
inclusive.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence


def count_subarrays_with_sum(nums: Sequence[int], k: int) -> int:
    """Return the number of non-empty subarrays whose sum is exactly k."""
    counts: defaultdict[int, int] = defaultdict(int)
    counts[0] = 1
    prefix = 0
    total = 0
    for value in nums:
        prefix += value
        counts[prefix] += 1
        total += counts[prefix - k]
    return total


def has_subarray_with_sum(nums: Sequence[int], k: int) -> bool:
    """Return True if at least one non-empty subarray sums to k."""
    prefixes = [0]
    for value in nums:
        current = prefixes[-1] + value
        if current - k in prefixes:
            return True
        prefixes.append(current)
    return False


def find_subarray_with_sum(nums: Sequence[int], k: int) -> tuple[int, int] | None:
    """Return the inclusive bounds of a subarray that sums to k, or None.

    The smallest end wins, and the smallest start breaks a tie on the end.
    """
    start_after: dict[int, int] = {0: 0}
    prefix = 0
    for end, value in enumerate(nums):
        prefix += value
        if prefix - k in start_after:
            return start_after[prefix - k], end
        start_after[prefix] = end + 1
    return None


def longest_subarray_bounds(nums: Sequence[int], k: int) -> tuple[int, int] | None:
    """Return the inclusive bounds of the longest subarray that sums to k, or None.

    The smallest start wins when several subarrays share the greatest length.
    """
    earliest: dict[int, int] = {0: 0}
    prefix = 0
    best: tuple[int, int] | None = None
    best_length = 0
    for end, value in enumerate(nums):
        prefix += value
        start = earliest.get(prefix - k)
        if start is not None:
            length = end - start + 1
            if length > best_length:
                best_length = length
                best = (start, end)
        if prefix not in earliest:
            earliest[prefix] = end + 1
    return best


def longest_subarray_with_sum(nums: Sequence[int], k: int) -> int:
    """Return the length of the longest subarray that sums to k, or 0."""
    bounds = longest_subarray_bounds(nums, k)
    if bounds is None:
        return 0
    start, end = bounds
    return end - start + 1


def count_subarrays_divisible_by(nums: Sequence[int], k: int) -> int:
    """Return the number of non-empty subarrays whose sum is a multiple of k.

    Raise ValueError if k is less than 1.
    """
    if k < 1:
        raise ValueError("k must be a positive integer")
    counts: defaultdict[int, int] = defaultdict(int)
    counts[0] = 1
    remainder = 0
    total = 0
    for value in nums:
        remainder = (remainder + value) % k
        total += counts[remainder]
        counts[remainder] += 1
    return total


def longest_balanced_subarray(bits: Sequence[int]) -> int:
    """Return the length of the longest subarray with equally many 0s and 1s, or 0.

    Raise ValueError if any element is not 0 or 1.
    """
    if any(bit not in (0, 1) for bit in bits):
        raise ValueError("bits must contain only 0 and 1")
    return longest_subarray_with_sum([1 if bit else -1 for bit in bits], 0)

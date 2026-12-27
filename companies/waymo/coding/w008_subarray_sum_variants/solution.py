"""Subarray sum variants: reference solutions.

A subarray is a non-empty run of neighboring elements. Bounds are 0-based and
inclusive at both ends.
"""

from __future__ import annotations

from collections.abc import Sequence


def count_subarrays_with_sum(nums: Sequence[int], k: int) -> int:
    """Return how many non-empty subarrays of nums have a sum of exactly k."""
    # prefix_count[p] is the number of earlier prefixes whose sum is p.
    # The empty prefix has sum 0, so it is already there once at the start.
    prefix_count: dict[int, int] = {0: 1}
    prefix = 0
    total = 0
    for value in nums:
        prefix += value
        # Look up before inserting. Otherwise k == 0 would count empty runs.
        total += prefix_count.get(prefix - k, 0)
        prefix_count[prefix] = prefix_count.get(prefix, 0) + 1
    return total


def has_subarray_with_sum(nums: Sequence[int], k: int) -> bool:
    """Return True if some non-empty subarray of nums has a sum of exactly k."""
    seen = {0}
    prefix = 0
    for value in nums:
        prefix += value
        if prefix - k in seen:
            return True
        seen.add(prefix)
    return False


def find_subarray_with_sum(nums: Sequence[int], k: int) -> tuple[int, int] | None:
    """Return the bounds (start, end) of a non-empty subarray with sum k.

    Choose the smallest end, and then the smallest start for that end.
    Return None if no such subarray exists.
    """
    # first_seen[p] is the smallest number of elements whose prefix sum is p.
    # A prefix of length m ends just before index m, so m is also the start index.
    first_seen: dict[int, int] = {0: 0}
    prefix = 0
    for end, value in enumerate(nums):
        prefix += value
        start = first_seen.get(prefix - k)
        if start is not None:
            return start, end
        first_seen.setdefault(prefix, end + 1)
    return None


def longest_subarray_with_sum(nums: Sequence[int], k: int) -> int:
    """Return the length of the longest non-empty subarray with sum k, or 0 if none exists."""
    bounds = longest_subarray_bounds(nums, k)
    return 0 if bounds is None else bounds[1] - bounds[0] + 1


def longest_subarray_bounds(nums: Sequence[int], k: int) -> tuple[int, int] | None:
    """Return the bounds (start, end) of the longest non-empty subarray with sum k.

    Choose the smallest start when several subarrays share the greatest length.
    Return None if no such subarray exists.
    """
    first_seen: dict[int, int] = {0: 0}
    prefix = 0
    best: tuple[int, int] | None = None
    best_length = 0
    for end, value in enumerate(nums):
        prefix += value
        start = first_seen.get(prefix - k)
        # The strict comparison keeps the leftmost of equally long answers.
        if start is not None and end - start + 1 > best_length:
            best = (start, end)
            best_length = end - start + 1
        # Keep only the earliest position, because it gives the longest run.
        first_seen.setdefault(prefix, end + 1)
    return best


def count_subarrays_divisible_by(nums: Sequence[int], k: int) -> int:
    """Return how many non-empty subarrays of nums have a sum divisible by k.

    A sum of 0 is divisible by every k. Raise ValueError if k is less than 1.
    """
    if k < 1:
        raise ValueError("k must be at least 1")
    remainder_count: dict[int, int] = {0: 1}
    remainder = 0
    total = 0
    for value in nums:
        # Python's % gives a result in [0, k) for k > 0, even for a negative sum.
        # C++ and Java need ((r % k) + k) % k here.
        remainder = (remainder + value) % k
        earlier = remainder_count.get(remainder, 0)
        total += earlier
        remainder_count[remainder] = earlier + 1
    return total


def longest_balanced_subarray(bits: Sequence[int]) -> int:
    """Return the length of the longest subarray with equally many 0s and 1s, or 0 if none exists.

    Raise ValueError if any element is not 0 or 1.
    """
    signed: list[int] = []
    for bit in bits:
        if bit not in (0, 1):
            raise ValueError("every element must be 0 or 1")
        signed.append(1 if bit == 1 else -1)
    # With 0 read as -1, a run is balanced exactly when its sum is 0.
    return longest_subarray_with_sum(signed, 0)

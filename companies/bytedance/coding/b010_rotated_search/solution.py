"""b010: find a target in an ascending list that was rotated by an unknown amount.

Every function is iterative, uses O(1) extra space, and does not change its input.
The input must be a rotation of an ascending list. The code does not check this,
because the check reads all n values and would break the O(log n) bound.
"""
from __future__ import annotations

from typing import Sequence

NOT_FOUND = -1


def search_rotated(nums: Sequence[int], target: int) -> int:
    """Base problem: Return the index of target in nums, or -1 when it is absent.

    The values are distinct. Time O(log n), extra space O(1).
    """
    lo, hi = 0, len(nums) - 1
    # Invariant: if target is in nums, its index is in the closed range [lo, hi].
    while lo <= hi:
        mid = lo + (hi - lo) // 2
        if nums[mid] == target:
            return mid
        if nums[lo] <= nums[mid]:
            # nums[lo..mid] is sorted. The "=" covers lo == mid, a half of one element.
            if nums[lo] <= target < nums[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        else:
            # The drop is inside (lo, mid], so nums[mid..hi] is sorted.
            if nums[mid] < target <= nums[hi]:
                lo = mid + 1
            else:
                hi = mid - 1
    return NOT_FOUND


def search_rotated_with_duplicates(nums: Sequence[int], target: int) -> int:
    """Variant 1: Return any index that holds target, or -1 when it is absent.

    Values may repeat. Time O(log n + s), where s is the number of shrink
    steps. That is O(n) in the worst case. Extra space O(1).
    """
    lo, hi = 0, len(nums) - 1
    # The invariant is the same: if target is in nums, some copy is in [lo, hi].
    while lo <= hi:
        mid = lo + (hi - lo) // 2
        if nums[mid] == target:
            return mid
        if nums[lo] == nums[mid] == nums[hi]:
            # The drop can be on either side. Both ends equal nums[mid], which is
            # not the target, so removing both ends is safe.
            lo += 1
            hi -= 1
        elif nums[lo] <= nums[mid]:
            if nums[lo] <= target < nums[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        else:
            if nums[mid] < target <= nums[hi]:
                lo = mid + 1
            else:
                hi = mid - 1
    return NOT_FOUND


def find_rotation_start(nums: Sequence[int]) -> int:
    """Variant 2: Return the index i with nums[i - 1] > nums[i], or 0 when none exists.

    Values may repeat. Time O(log n) for distinct values and O(n) in the worst
    case with repeats. Extra space O(1).
    """
    lo, hi = 0, len(nums) - 1
    # Invariant: the answer is in [lo, hi] whenever nums is not empty.
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if nums[mid] > nums[hi]:
            lo = mid + 1  # The drop is to the right of mid.
        elif nums[mid] < nums[hi]:
            hi = mid  # The drop is at mid or to its left.
        elif nums[hi - 1] > nums[hi]:
            return hi  # The drop is exactly at hi, so hi must not be thrown away.
        else:
            hi -= 1  # There is no drop at hi, so hi is not needed.
    return lo


def search_rotated_two_step(nums: Sequence[int], target: int) -> int:
    """Variant 3: Return the index of target in nums, or -1 when it is absent.

    The values are distinct. Find the rotation point, then run a plain binary
    search on the original sorted order. Time O(log n), extra space O(1).
    """
    n = len(nums)
    start = find_rotation_start(nums)
    lo, hi = 0, n - 1
    while lo <= hi:
        rank = lo + (hi - lo) // 2  # A position in the original sorted list.
        index = (start + rank) % n  # The same element's position in nums.
        if nums[index] == target:
            return index
        if nums[index] < target:
            lo = rank + 1
        else:
            hi = rank - 1
    return NOT_FOUND


def _lower_bound(nums: Sequence[int], target: int, lo: int, hi: int) -> int:
    """Return the first index in the sorted slice [lo, hi) with value >= target, or hi."""
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def first_index_with_duplicates(nums: Sequence[int], target: int) -> int:
    """Variant 4: Return the smallest index in nums that holds target, or -1.

    Values may repeat. The rotation point splits nums into two sorted slices, and
    the left slice is searched first. The worst case is O(n), from finding the
    rotation point. Extra space O(1).
    """
    n = len(nums)
    start = find_rotation_start(nums)
    for lo, hi in ((0, start), (start, n)):
        index = _lower_bound(nums, target, lo, hi)
        if index < hi and nums[index] == target:
            return index
    return NOT_FOUND

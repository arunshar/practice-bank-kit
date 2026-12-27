"""Reference solution for m063: find a value in a rotated sorted array."""
from __future__ import annotations

from typing import Sequence


def search_rotated(nums: Sequence[int], target: int) -> int:
    """Return the index of target in nums, or -1 when it is absent.

    nums holds distinct values. It was sorted in increasing order, and then a
    block of values (possibly empty) moved from the front to the back.
    """
    lo, hi = 0, len(nums) - 1
    # Invariant: if target is in nums, its index lies in [lo, hi].
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[lo] <= nums[mid]:  # [lo, mid] is sorted; equal means lo == mid
            if nums[lo] <= target < nums[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        else:  # the drop lies in [lo, mid], so [mid, hi] is sorted
            if nums[mid] < target <= nums[hi]:
                lo = mid + 1
            else:
                hi = mid - 1
    return -1


def search_sorted(nums: Sequence[int], target: int) -> int:
    """Return the smallest index that holds target, or -1 when it is absent.

    nums is in nondecreasing order and may repeat values.
    """
    lo, hi = 0, len(nums)
    # Invariant: values before lo are < target, and values from hi on are >= target.
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo if lo < len(nums) and nums[lo] == target else -1


def find_rotation(nums: Sequence[int]) -> int:
    """Return the index of the smallest value in nums.

    nums follows the same rules as in search_rotated.
    Raise ValueError when nums is empty.
    """
    if len(nums) == 0:
        raise ValueError("an empty list has no smallest value")
    lo, hi = 0, len(nums) - 1
    # Invariant: the smallest value lies in [lo, hi].
    while lo < hi:
        mid = (lo + hi) // 2  # mid < hi, so the two values below differ
        if nums[mid] > nums[hi]:
            lo = mid + 1  # the drop is to the right of mid
        else:
            hi = mid  # [mid, hi] is sorted, so mid is its smallest
    return lo


def contains_rotated(nums: Sequence[int], target: int) -> bool:
    """Return whether target occurs in nums.

    nums was in nondecreasing order and may repeat values. A block of values
    (possibly empty) then moved from the front to the back.
    """
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return True
        if nums[lo] == nums[mid] == nums[hi]:
            # Neither side is known to be sorted. Both ends equal nums[mid],
            # which is not target, so dropping them is safe.
            lo += 1
            hi -= 1
        elif nums[lo] <= nums[mid]:  # [lo, mid] is sorted
            if nums[lo] <= target < nums[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        else:  # [mid, hi] is sorted
            if nums[mid] < target <= nums[hi]:
                lo = mid + 1
            else:
                hi = mid - 1
    return False


def search_from_start(nums: Sequence[int], start: int, target: int) -> int:
    """Return the index of target in nums, or -1 when it is absent.

    nums follows the same rules as in search_rotated, and start is the index of
    its smallest value. Use start = 0 for an empty list.
    Raise ValueError when start is not a valid index.
    """
    n = len(nums)
    if not 0 <= start < max(n, 1):
        raise ValueError("start must be a valid index of nums")
    lo, hi = 0, n - 1  # positions in sorted order, not indices of nums
    while lo <= hi:
        mid = (lo + hi) // 2
        index = (start + mid) % n
        value = nums[index]
        if value == target:
            return index
        if value < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1

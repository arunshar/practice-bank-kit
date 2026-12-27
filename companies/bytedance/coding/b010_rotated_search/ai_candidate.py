"""Search in an ascending list that was rotated by an unknown amount.

Each function moves indexes only, uses O(1) extra space, and never
modifies its input. A missing target is reported as -1.
"""
from __future__ import annotations

from typing import Sequence

NOT_FOUND = -1


def search_rotated(nums: Sequence[int], target: int) -> int:
    """Return the index of target in nums, or -1 when it is absent.

    The values are distinct. Time O(log n), extra space O(1).
    """
    left, right = 0, len(nums) - 1
    while left <= right:
        mid = left + (right - left) // 2
        if nums[mid] == target:
            return mid
        if nums[left] < nums[mid]:
            # The left half is sorted.
            if nums[left] <= target < nums[mid]:
                right = mid - 1
            else:
                left = mid + 1
        else:
            # The right half is sorted.
            if nums[mid] < target <= nums[right]:
                left = mid + 1
            else:
                right = mid - 1
    return NOT_FOUND


def search_rotated_with_duplicates(nums: Sequence[int], target: int) -> int:
    """Return any index that holds target, or -1 when it is absent.

    Values may repeat. Time O(log n) when few probes are equal and O(n) in the
    worst case. Extra space O(1).
    """
    left, right = 0, len(nums) - 1
    while left <= right:
        mid = left + (right - left) // 2
        if nums[mid] == target:
            return mid
        if nums[left] == nums[mid] == nums[right]:
            # The three probes give no direction, so shrink the range.
            left += 1
            right -= 1
        elif nums[left] <= nums[mid]:
            if nums[left] <= target < nums[mid]:
                right = mid - 1
            else:
                left = mid + 1
        else:
            if nums[mid] < target <= nums[right]:
                left = mid + 1
            else:
                right = mid - 1
    return NOT_FOUND


def find_rotation_start(nums: Sequence[int]) -> int:
    """Return the index where the original sorted list starts, or 0 without rotation.

    Values may repeat. Time O(log n) for distinct values and O(n) in the worst
    case with repeats. Extra space O(1).
    """
    left, right = 0, len(nums) - 1
    while left < right:
        mid = left + (right - left) // 2
        if nums[mid] > nums[right]:
            left = mid + 1
        elif nums[mid] < nums[right]:
            right = mid
        else:
            # Equal values give no direction, so drop the last element.
            right -= 1
    return left


def search_rotated_two_step(nums: Sequence[int], target: int) -> int:
    """Return the index of target in nums, or -1 when it is absent.

    The values are distinct. Find the rotation point, then run a standard binary
    search over the original order. Time O(log n), extra space O(1).
    """
    n = len(nums)
    start = find_rotation_start(nums)
    left, right = 0, n - 1
    while left <= right:
        mid = left + (right - left) // 2
        index = (start + mid) % n
        if nums[index] == target:
            return index
        if nums[index] < target:
            left = mid + 1
        else:
            right = mid - 1
    return NOT_FOUND


def _search_sorted_slice(nums: Sequence[int], target: int, left: int, right: int) -> int:
    """Return the first index of target in the sorted slice [left, right), or -1."""
    low, high = left, right - 1
    while low <= high:
        mid = low + (high - low) // 2
        if nums[mid] == target:
            while mid > left and nums[mid - 1] == target:
                mid -= 1
            return mid
        if nums[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return NOT_FOUND


def first_index_with_duplicates(nums: Sequence[int], target: int) -> int:
    """Return the smallest index in nums that holds target, or -1.

    Values may repeat. The rotation point splits nums into two sorted slices, and
    the left slice is searched first. Finding the rotation point is O(n) in the
    worst case, and the two slice searches after it are O(log n). Extra space O(1).
    """
    start = find_rotation_start(nums)
    for left, right in ((0, start), (start, len(nums))):
        index = _search_sorted_slice(nums, target, left, right)
        if index != NOT_FOUND:
            return index
    return NOT_FOUND

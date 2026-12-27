"""Longest non-decreasing subarray with at most one replacement.

The core idea is to precompute, for every index, the longest non-decreasing
run that ends there and the longest one that starts there. Each index is then
treated as the single edited position. A constant-space scan, the no-edit and
strict variants, and the at-most-k-edits follow-up are included as well.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from typing import List, Sequence, Tuple


def _run_arrays(nums: Sequence[int]) -> Tuple[List[int], List[int]]:
    """Return (left, right) run lengths for the non-decreasing order."""
    n = len(nums)
    left = [1] * n
    right = [1] * n
    for i in range(1, n):
        if nums[i - 1] <= nums[i]:
            left[i] = left[i - 1] + 1
    for i in range(n - 2, -1, -1):
        if nums[i] <= nums[i + 1]:
            right[i] = right[i + 1] + 1
    return left, right


def _shift_by_index(nums: Sequence[int]) -> List[int]:
    """Map strict integer order to non-decreasing order via nums[i] - i."""
    return [x - i for i, x in enumerate(nums)]


def longest_with_one_change_bounds(nums: Sequence[int]) -> Tuple[int, int]:
    """Return half-open bounds (start, end) of a longest block after one edit.

    Time O(n), space O(n).
    """
    n = len(nums)
    if n <= 2:
        return (0, n)
    left, right = _run_arrays(nums)
    best_start, best_end = 0, 1

    for i in range(n):
        candidates: List[Tuple[int, int]] = []
        if i > 0:
            # Overwrite nums[i] with nums[i-1] to extend the run ending at i-1.
            candidates.append((i - left[i - 1], i + 1))
        if 0 < i < n - 1 and nums[i - 1] <= nums[i + 1]:
            # Overwrite nums[i] with a value between its neighbors to join both runs.
            candidates.append((i - left[i - 1], i + 1 + right[i + 1]))
        for start, end in candidates:
            if end - start > best_end - best_start:
                best_start, best_end = start, end
    return (best_start, best_end)


def longest_with_one_change(nums: Sequence[int]) -> int:
    """Length of the longest non-decreasing block after at most one edit."""
    start, end = longest_with_one_change_bounds(nums)
    return end - start


def longest_with_one_change_o1(nums: Sequence[int]) -> int:
    """Constant-space three-state scan for the base problem.

    For a block ending at index i we track:
      keep0: no edit used.
      keep1: the edit was used before i, and nums[i] is unchanged.
      edit1: the edit is at i, where nums[i] is set to nums[i-1].
    Time O(n), space O(1).
    """
    n = len(nums)
    if n <= 2:
        return n
    keep0 = keep1 = edit1 = 1
    best = 1
    for i in range(1, n):
        fits = nums[i - 1] <= nums[i]
        new_keep0 = keep0 + 1 if fits else 1
        extend_keep1 = keep1 + 1 if fits else 1
        if i >= 2 and fits:
            extend_edit1 = edit1 + 1
        else:
            extend_edit1 = 2
        new_keep1 = max(extend_keep1, extend_edit1)
        new_edit1 = keep0 + 1
        keep0, keep1, edit1 = new_keep0, new_keep1, new_edit1
        best = max(best, keep0, keep1, edit1)
    return best


def longest_nondecreasing_no_change(nums: Sequence[int]) -> int:
    """Longest non-decreasing block with no edit. Time O(n), space O(1)."""
    best = cur = 0
    for i, x in enumerate(nums):
        cur = cur + 1 if i > 0 and nums[i - 1] <= x else 1
        best = max(best, cur)
    return best


def longest_increasing_no_change(nums: Sequence[int]) -> int:
    """Longest strictly increasing block with no edit. Time O(n), space O(1)."""
    best = cur = 0
    for i, x in enumerate(nums):
        cur = cur + 1 if i > 0 and nums[i - 1] < x else 1
        best = max(best, cur)
    return best


def longest_strict_one_change_int(nums: Sequence[int]) -> int:
    """Longest strictly increasing block after one integer edit.

    Shifting by index turns strict integer order into non-decreasing order,
    so this reduces to the base problem. Time O(n), space O(n).
    """
    return longest_with_one_change(_shift_by_index(nums))


def longest_strict_one_change_real(nums: Sequence[int]) -> int:
    """Longest strictly increasing block after one real-valued edit.

    Time O(n), space O(n).
    """
    n = len(nums)
    if n <= 2:
        return n
    left = [1] * n
    right = [1] * n
    for i in range(1, n):
        if nums[i - 1] < nums[i]:
            left[i] = left[i - 1] + 1
    for i in range(n - 2, -1, -1):
        if nums[i] < nums[i + 1]:
            right[i] = right[i + 1] + 1
    best = 1
    for i in range(n):
        if i > 0:
            best = max(best, left[i - 1] + 1)
        if i < n - 1:
            best = max(best, right[i + 1] + 1)
        if 0 < i < n - 1 and nums[i - 1] < nums[i + 1]:
            best = max(best, left[i - 1] + 1 + right[i + 1])
    return best


def longest_with_k_changes(nums: Sequence[int], k: int, strict: bool = False) -> int:
    """Longest block that can be made sorted with at most k edits.

    A block needs (length - longest sorted subsequence) edits. For each start
    we extend right and maintain patience-sorting tails, using bisect_right
    for non-decreasing order and bisect_left for strictly increasing order.
    Time O(n^2 log n), space O(n).
    """
    if k < 0:
        raise ValueError("k must be non-negative")
    arr = list(nums)
    n = len(arr)
    place = bisect_left if strict else bisect_right
    best = 0
    for start in range(n):
        if n - start <= best:
            break
        tails: List[int] = []
        for end in range(start, n):
            x = arr[end]
            pos = place(tails, x)
            if pos == len(tails):
                tails.append(x)
            else:
                tails[pos] = x
            length = end - start + 1
            if length - len(tails) > k:
                break
            best = max(best, length)
    return best

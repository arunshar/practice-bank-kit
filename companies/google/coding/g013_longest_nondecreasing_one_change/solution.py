"""g013: longest non-decreasing subarray with at most one replacement.

Every function takes a list of integers and returns a length (or bounds).
All solutions use only the Python standard library.
"""

from __future__ import annotations

from bisect import bisect_right
from typing import List, Sequence, Tuple


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _run_arrays(nums: Sequence[int]) -> Tuple[List[int], List[int]]:
    """Return left[i] and right[i] for the non-decreasing order.

    left[i] is the length of the longest non-decreasing run that ends at i.
    right[i] is the length of the longest non-decreasing run that starts at i.
    """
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
    """Map a strict integer problem to a non-decreasing one.

    For integers, a[j] < a[j+1] holds exactly when a[j] - j <= a[j+1] - (j+1).
    The shift is the same for every element of a window, so a block of nums is
    strictly increasing exactly when the same block of b is non-decreasing.
    An integer edit on nums is also an arbitrary integer edit on b.
    """
    return [x - i for i, x in enumerate(nums)]


# ---------------------------------------------------------------------------
# Base problem: non-decreasing, at most one edit
# ---------------------------------------------------------------------------

def longest_with_one_change_bounds(nums: Sequence[int]) -> Tuple[int, int]:
    """Return half-open bounds (start, end) of a longest block after one edit.

    The block is nums[start:end]. For an empty input the answer is (0, 0).
    Time O(n), space O(n).
    """
    n = len(nums)
    if n <= 2:
        return (0, n)
    left, right = _run_arrays(nums)
    best = (0, 1)

    def consider(start: int, end: int) -> None:
        nonlocal best
        if end - start > best[1] - best[0]:
            best = (start, end)

    for i in range(n):
        # Option 1: edit i to equal nums[i-1], extending the run that ends at i-1.
        if i > 0:
            consider(i - left[i - 1], i + 1)
        # Option 2: edit i to equal nums[i+1], extending the run that starts at i+1.
        if i < n - 1:
            consider(i, i + 1 + right[i + 1])
        # Option 3: edit i to any value in [nums[i-1], nums[i+1]] to bridge both runs.
        if 0 < i < n - 1 and nums[i - 1] <= nums[i + 1]:
            consider(i - left[i - 1], i + 1 + right[i + 1])
    return best


def longest_with_one_change(nums: Sequence[int]) -> int:
    """Length of the longest non-decreasing block after at most one edit.

    Uses left-run and right-run arrays. Time O(n), space O(n).
    """
    start, end = longest_with_one_change_bounds(nums)
    return end - start


def longest_with_one_change_o1(nums: Sequence[int]) -> int:
    """Constant-space three-state scan for the base problem.

    States for a block that ends at index i:
      keep0  : no edit used, nums[i] unchanged (plain run length).
      keep1  : one edit used earlier, nums[i] unchanged.
      edit1  : the edit is at i. We set nums[i] to nums[i-1], the smallest
               value that fits, which helps any later element the most.
    For edit1 at i-1 the edited value is nums[i-2] (or anything if i-1 starts
    the block), so element i fits after it when nums[i-2] <= nums[i].
    Time O(n), space O(1).
    """
    n = len(nums)
    if n <= 2:
        return n
    keep0, keep1, edit1 = 1, 1, 1  # values at i = 0
    best = 1
    for i in range(1, n):
        fits = nums[i - 1] <= nums[i]
        new_keep0 = keep0 + 1 if fits else 1
        # Option a: extend a keep1 block. Option b: extend an edit1 block.
        # Option c: the edited element i-1 starts the block, giving length 2.
        cand_a = keep1 + 1 if fits else 1
        if i >= 2 and nums[i - 2] <= nums[i]:
            cand_b = edit1 + 1
        else:
            cand_b = 2
        new_keep1 = max(cand_a, cand_b)
        new_edit1 = keep0 + 1  # edit i to nums[i-1], after an unedited run
        keep0, keep1, edit1 = new_keep0, new_keep1, new_edit1
        best = max(best, keep0, keep1, edit1)
    return best


# ---------------------------------------------------------------------------
# Variants
# ---------------------------------------------------------------------------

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

    The index shift turns this into the base problem, so the bridge test
    b[i-1] <= b[i+1] becomes nums[i+1] - nums[i-1] >= 2. Time O(n), space O(n).
    """
    return longest_with_one_change(_shift_by_index(nums))


def longest_strict_one_change_real(nums: Sequence[int]) -> int:
    """Longest strictly increasing block after one real-valued edit.

    A real value fits strictly between the neighbors whenever
    nums[i-1] < nums[i+1]. Time O(n), space O(n).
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


# ---------------------------------------------------------------------------
# Follow-up: at most k edits
# ---------------------------------------------------------------------------

def longest_with_k_changes(nums: Sequence[int], k: int, strict: bool = False) -> int:
    """Longest block that becomes non-decreasing after at most k integer edits.

    A block needs exactly (length - LNDS) edits, where LNDS is its longest
    non-decreasing subsequence. The kept elements stay, and every other
    element can be filled in between its kept neighbors. With strict=True the
    index shift reduces strict integer order to the non-decreasing case.

    For each start we extend to the right and update the patience-sorting
    tails online, so the total time is O(n^2 log n) and the space is O(n).
    """
    if k < 0:
        raise ValueError("k must be non-negative")
    arr = _shift_by_index(nums) if strict else list(nums)
    n = len(arr)
    best = 0
    for start in range(n):
        if n - start <= best:
            break  # no longer block can start here
        tails: List[int] = []
        for end in range(start, n):
            x = arr[end]
            pos = bisect_right(tails, x)
            if pos == len(tails):
                tails.append(x)
            else:
                tails[pos] = x
            length = end - start + 1
            if length - len(tails) > k:
                break  # edits needed never decrease as the block grows
            best = max(best, length)
    return best

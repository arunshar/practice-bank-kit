"""g045: LC 674 / LC 3738 subarray coding round.

Base problem (LC 674 style): length of the longest contiguous strictly
increasing subarray.

Variants:
  * longest_non_decreasing_run: the same scan with <= in place of <.
  * longest_non_decreasing_one_change (LC 3738 style): at most one element
    may be replaced by any integer, and the result must be non-decreasing.
  * longest_increasing_one_change_int: the strict form with an integer
    replacement. The new value must fit strictly between its neighbors.
  * longest_increasing_one_change_real: the strict form with a real-valued
    replacement, so any gap between neighbors is wide enough.
  * longest_run_indices: the base scan that also returns where the run is.

Every function runs in O(n) time. The scans use O(1) extra space, and the
one-change functions use O(n) for the left-run and right-run arrays.
"""

from __future__ import annotations

from typing import Callable, Sequence, Tuple

Pair = Callable[[int, int], bool]


def _longest_run(nums: Sequence[int], ok: Pair) -> int:
    """Return the longest run where ok(prev, cur) holds for each adjacent pair."""
    if not nums:
        return 0
    best = cur = 1
    for i in range(1, len(nums)):
        cur = cur + 1 if ok(nums[i - 1], nums[i]) else 1
        best = max(best, cur)
    return best


def longest_increasing_run(nums: Sequence[int]) -> int:
    """Base problem: longest contiguous strictly increasing subarray."""
    return _longest_run(nums, lambda a, b: a < b)


def longest_non_decreasing_run(nums: Sequence[int]) -> int:
    """Longest contiguous non-decreasing subarray, with no change allowed."""
    return _longest_run(nums, lambda a, b: a <= b)


def longest_run_indices(nums: Sequence[int]) -> Tuple[int, int]:
    """Return (start, end) inclusive of the first longest strictly increasing run.

    An empty input returns (-1, -1).
    """
    if not nums:
        return (-1, -1)
    best_start, best_len = 0, 1
    start = 0
    for i in range(1, len(nums)):
        if nums[i - 1] >= nums[i]:
            start = i  # the run breaks, so a new run starts here
        if i - start + 1 > best_len:
            best_start, best_len = start, i - start + 1
    return (best_start, best_start + best_len - 1)


def _one_change(nums: Sequence[int], ok: Pair, bridge: Pair) -> int:
    """Longest run with at most one replaced element.

    ok(a, b) says whether a adjacent to b is valid in the final run.
    bridge(a, b) says whether some replacement value x makes a, x, b valid.
    Extending a run by one replaced element on either end is always possible,
    because integers are unbounded in both directions.
    """
    n = len(nums)
    if n <= 2:
        return n  # one change can always fix a pair
    left = [1] * n  # left[i]: longest valid run ending at i
    for i in range(1, n):
        if ok(nums[i - 1], nums[i]):
            left[i] = left[i - 1] + 1
    right = [1] * n  # right[i]: longest valid run starting at i
    for i in range(n - 2, -1, -1):
        if ok(nums[i], nums[i + 1]):
            right[i] = right[i + 1] + 1

    best = max(left)  # zero changes
    for i in range(n):  # i is the index we replace
        if i > 0:
            best = max(best, left[i - 1] + 1)  # glue onto the run on the left
        if i < n - 1:
            best = max(best, right[i + 1] + 1)  # glue onto the run on the right
        if 0 < i < n - 1 and bridge(nums[i - 1], nums[i + 1]):
            best = max(best, left[i - 1] + 1 + right[i + 1])  # join both runs
    return best


def longest_non_decreasing_one_change(nums: Sequence[int]) -> int:
    """LC 3738 style: non-decreasing, at most one element replaced by any integer."""
    return _one_change(nums, lambda a, b: a <= b, lambda a, b: a <= b)


def longest_increasing_one_change_int(nums: Sequence[int]) -> int:
    """Strictly increasing, at most one element replaced by any integer.

    A bridge a < x < b with integer x needs b - a >= 2.
    """
    return _one_change(nums, lambda a, b: a < b, lambda a, b: b - a >= 2)


def longest_increasing_one_change_real(nums: Sequence[int]) -> int:
    """Strictly increasing, at most one element replaced by any real number."""
    return _one_change(nums, lambda a, b: a < b, lambda a, b: a < b)


def longest_non_decreasing_one_change_dp(nums: Sequence[int]) -> int:
    """O(1)-space two-state DP for the LC 3738 style variant.

    keep: longest valid run ending at i with no change used, ending on nums[i].
    used_here: run ending at i where nums[i] itself was replaced. The replaced
        value is chosen as the previous element's value, so it equals nums[i-1].
    used_before: run ending at i with an earlier change, ending on nums[i].
    """
    n = len(nums)
    if n <= 2:
        return n
    keep = 1
    used_here = 1  # replace nums[0] with anything, run of length 1
    used_before = 0  # impossible at index 0, use 0 as "no run"
    used_here_val = nums[0]
    best = 1
    for i in range(1, n):
        a, x = nums[i - 1], nums[i]
        new_keep = keep + 1 if a <= x else 1
        # Replace nums[i] with nums[i-1]: extends the no-change run ending at i-1.
        new_used_here = keep + 1
        new_used_here_val = a
        # Keep nums[i] after a run that already used its change.
        new_used_before = 0
        if used_before and a <= x:
            new_used_before = used_before + 1
        if used_here and used_here_val <= x:
            new_used_before = max(new_used_before, used_here + 1)
        # Replace nums[i-1] with a very small value and keep nums[i]: length 2.
        new_used_before = max(new_used_before, 2)
        keep, used_here, used_before = new_keep, new_used_here, new_used_before
        used_here_val = new_used_here_val
        best = max(best, keep, used_here, used_before)
    return best

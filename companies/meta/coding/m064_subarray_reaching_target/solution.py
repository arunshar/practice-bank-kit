"""m064: Subarray that sums to a target: existence and longest length."""

import re
import sys
from typing import Dict, List, Optional, Sequence, Tuple

_INTEGER = re.compile(r"[+-]?[0-9]+")


def has_subarray_with_sum(nums: Sequence[int], target: int) -> bool:
    """Return True if some non-empty block of neighbors sums to target."""
    seen = {0}  # The sum of zero elements, so a block may start at index 0.
    running = 0
    for value in nums:
        running += value
        # A block ending here sums to target exactly when an earlier
        # running sum equals running - target.
        if running - target in seen:
            return True
        # Add only after the check. Otherwise target 0 matches an empty block.
        seen.add(running)
    return False


def longest_subarray_length(nums: Sequence[int], target: int) -> int:
    """Return the length of the longest block summing to target, or 0 if none."""
    bounds = longest_subarray_bounds(nums, target)
    return 0 if bounds is None else bounds[1] - bounds[0]


def longest_subarray_bounds(
    nums: Sequence[int], target: int
) -> Optional[Tuple[int, int]]:
    """Return (start, end) of the longest block nums[start:end] summing to target.

    The start is included and the end is excluded. Among blocks of equal
    length, return the one with the smallest start. Return None if no
    non-empty block sums to target.
    """
    # first_end[s] is the smallest count of leading elements that sum to s.
    first_end: Dict[int, int] = {0: 0}
    best: Optional[Tuple[int, int]] = None
    best_length = 0
    running = 0
    for end, value in enumerate(nums, start=1):
        running += value
        start = first_end.get(running - target)
        # Strictly longer only, so the earliest block wins a tie. The current
        # sum is stored after this lookup, so start is always below end.
        if start is not None and end - start > best_length:
            best = (start, end)
            best_length = end - start
        # Keep the earliest position, because it gives the longest block.
        first_end.setdefault(running, end)
    return best


def longest_length_nonnegative(nums: Sequence[int], target: int) -> int:
    """Return the length of the longest block summing to target, or 0 if none.

    Every value must be zero or more. Raise ValueError on a negative value.
    """
    for value in nums:
        if value < 0:
            raise ValueError("every value must be zero or more")
    if target < 0:
        return 0
    best = 0
    left = 0
    window = 0  # The sum of nums[left:right + 1].
    for right, value in enumerate(nums):
        window += value
        # target >= 0, so an empty window (sum 0) stops this loop.
        while window > target:
            window -= nums[left]
            left += 1
        if window == target:
            best = max(best, right - left + 1)
    return best


def answer_from_text(text: str) -> str:
    """Return "True" or "False" for an input of n, target and then n integers.

    Raise ValueError on a malformed integer, on n below 1, or when the
    number of values differs from n.
    """
    tokens = text.split()
    for token in tokens:
        if _INTEGER.fullmatch(token) is None:
            raise ValueError(f"not an integer: {token!r}")
    numbers: List[int] = [int(token) for token in tokens]
    if len(numbers) < 2:
        raise ValueError("the input must start with n and target")
    n, target, nums = numbers[0], numbers[1], numbers[2:]
    if n < 1:
        raise ValueError("n must be at least 1")
    if len(nums) != n:
        raise ValueError(f"expected {n} values and found {len(nums)}")
    return str(has_subarray_with_sum(nums, target))


if __name__ == "__main__":
    print(answer_from_text(sys.stdin.read()))

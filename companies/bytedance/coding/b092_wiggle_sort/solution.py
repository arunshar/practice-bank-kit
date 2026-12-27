"""b092: Wiggle sort.

Base problem (non-strict): reorder a list in place so that
    nums[0] <= nums[1] >= nums[2] <= nums[3] ...

The strict variant uses < and > and does not have an answer for every input.
All functions use loops, so no input length can reach the recursion limit.
Values must have a total order. Integers and strings qualify, and NaN does not.
"""

from __future__ import annotations

import random
from typing import Iterable, Iterator, List, Optional, Sequence


def is_wiggle(
    nums: Sequence[int], strict: bool = False, peak_first: bool = False
) -> bool:
    """Return True when nums follows the wiggle rule on every adjacent pair.

    With peak_first=False, the odd indices are peaks. With peak_first=True,
    the even indices are peaks.
    """
    for i in range(1, len(nums)):
        right_is_peak = (i % 2 == 1) != peak_first
        low, high = (nums[i - 1], nums[i]) if right_is_peak else (nums[i], nums[i - 1])
        if low > high or (strict and low == high):
            return False
    return True


def wiggle_sort(nums: List[int], peak_first: bool = False) -> None:
    """Reorder nums in place into a non-strict wiggle.

    One pass, n - 1 comparisons between values, O(n) time, O(1) extra space.
    An equal pair already satisfies the rule, so it is never swapped.
    """
    for i in range(1, len(nums)):
        right_is_peak = (i % 2 == 1) != peak_first
        if right_is_peak:
            out_of_order = nums[i - 1] > nums[i]
        else:
            out_of_order = nums[i - 1] < nums[i]
        if out_of_order:
            # The pair on the left stays valid: a peak only grows here, and a
            # valley only shrinks.
            nums[i - 1], nums[i] = nums[i], nums[i - 1]


def wiggle_sort_by_sorting(nums: List[int]) -> None:
    """Simple baseline: sort, then swap the pairs (1, 2), (3, 4), and so on.

    O(n log n) time. Python's sort can use O(n) extra space.
    """
    nums.sort()
    for i in range(1, len(nums) - 1, 2):
        nums[i], nums[i + 1] = nums[i + 1], nums[i]


def wiggle_stream(values: Iterable[int]) -> Iterator[int]:
    """Yield the output of wiggle_sort while holding only one value.

    After the greedy step at index i, position i - 1 never changes again, so
    it can be sent out at once.
    """
    iterator = iter(values)
    try:
        held = next(iterator)
    except StopIteration:
        return
    right_is_peak = True
    for value in iterator:
        out_of_order = held > value if right_is_peak else held < value
        if out_of_order:
            held, value = value, held
        yield held
        held = value
        right_is_peak = not right_is_peak
    yield held


def wiggle_sort_strict(nums: List[int]) -> None:
    """Reorder nums in place so that nums[0] < nums[1] > nums[2] < ...

    Sort, then place the lower half on the even indices and the upper half on
    the odd indices, both from large to small. O(n log n) time, O(n) space.

    Raises ValueError when no strict arrangement exists. In that case nums is
    left unchanged.
    """
    n = len(nums)
    ordered = sorted(nums)
    valley_count = (n + 1) // 2
    result = list(nums)
    result[0::2] = ordered[:valley_count][::-1]
    result[1::2] = ordered[valley_count:][::-1]
    # solution.md proves that this layout is strict whenever any layout is.
    if not is_wiggle(result, strict=True):
        raise ValueError("no strict wiggle arrangement exists")
    nums[:] = result


def kth_smallest(
    nums: List[int], k: int, rng: Optional[random.Random] = None
) -> int:
    """Return the k-th smallest value, counting from 0. Reorders nums.

    Iterative quickselect with a random pivot and a three-way partition.
    Expected O(n) time, worst case O(n^2), O(1) extra space.
    Raises ValueError when k is outside 0..len(nums) - 1.
    """
    if not 0 <= k < len(nums):
        raise ValueError(f"k must be in 0..{len(nums) - 1}, got {k}")
    rng = rng or random.Random()
    low, high = 0, len(nums) - 1
    while True:
        pivot = nums[rng.randint(low, high)]
        # Final layout: [low, less) < pivot, [less, more] == pivot,
        # (more, high] > pivot.
        less, i, more = low, low, high
        while i <= more:
            if nums[i] < pivot:
                nums[less], nums[i] = nums[i], nums[less]
                less += 1
                i += 1
            elif nums[i] > pivot:
                nums[i], nums[more] = nums[more], nums[i]
                more -= 1
            else:
                i += 1
        if k < less:
            high = less - 1
        elif k > more:
            low = more + 1
        else:
            return pivot


def wiggle_sort_strict_linear(
    nums: List[int], rng: Optional[random.Random] = None
) -> None:
    """Strict wiggle in expected O(n) time and O(1) extra space.

    Find the median, then run one three-way partition over virtual indices.
    Virtual index v maps to real index (2 * v + 1) % (n | 1), which visits
    1, 3, 5, ... and then 0, 2, 4, ... The partition puts large values first,
    so they land on the peaks.

    Raises ValueError when no strict arrangement exists. In that case nums
    still holds the same values, but their order may have changed.
    """
    n = len(nums)
    if n < 2:
        return
    peak_count = n // 2
    median = kth_smallest(nums, (n - 1) // 2, rng)

    # Only the median can be too frequent. More than n // 2 copies are allowed
    # in one case: n is odd and the copies fill all the valleys as the minimum.
    copies = sum(1 for value in nums if value == median)
    if copies > peak_count:
        fills_valleys = n % 2 == 1 and copies == peak_count + 1
        if not (fills_valleys and median == min(nums)):
            raise ValueError("no strict wiggle arrangement exists")

    modulus = n | 1  # n when n is odd, n + 1 when n is even

    def real(virtual: int) -> int:
        return (2 * virtual + 1) % modulus

    larger, i, smaller = 0, 0, n - 1
    while i <= smaller:
        here = real(i)
        if nums[here] > median:
            there = real(larger)
            nums[here], nums[there] = nums[there], nums[here]
            larger += 1
            i += 1
        elif nums[here] < median:
            there = real(smaller)
            nums[here], nums[there] = nums[there], nums[here]
            smaller -= 1
        else:
            i += 1

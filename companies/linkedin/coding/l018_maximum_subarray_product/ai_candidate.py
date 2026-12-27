"""Maximum product subarray, with an optional report of where it sits.

Both public functions run in linear time in the length of the input.
"""

from itertools import accumulate
from math import prod
from operator import mul
from typing import Iterator, List, Tuple


def _runs_without_zeros(nums: List[int]) -> Iterator[List[int]]:
    """Yield each maximal run of neighboring nonzero values."""
    run: List[int] = []
    for value in nums:
        if value != 0:
            run.append(value)
        elif run:
            yield run
            run = []
    if run:
        yield run


def max_product(nums: List[int]) -> int:
    """Return the largest product of any nonempty contiguous subarray of nums.

    Within a run of nonzero integers the best subarray is always a prefix or
    a suffix of the run, so two passes over each run are enough.
    Raise ValueError when nums is empty.
    """
    if not nums:
        raise ValueError("nums must hold at least one element")

    run_bests = [
        max(max(accumulate(run, mul)), max(accumulate(reversed(run), mul)))
        for run in _runs_without_zeros(nums)
    ]
    return max(run_bests, default=0)


def _window_product(nums: List[int], start: int, end: int) -> int:
    """Return the product of nums[start..end], with end included."""
    return prod(nums[start:end + 1])


def max_product_range(nums: List[int]) -> Tuple[int, int, int]:
    """Return (product, start, end) for a subarray with the largest product.

    Positions count from 0 and end is included. Among subarrays that tie on
    the product, return the smallest start, and then the smallest end.
    Raise ValueError when nums is empty.
    """
    if not nums:
        raise ValueError("nums must hold at least one element")

    # Starts of the windows with the largest and smallest product that end at
    # the current position.
    high_start = low_start = 0
    best_product, best_start, best_end = nums[0], 0, 0

    for end in range(1, len(nums)):
        # A window either extends one of the two previous extremes or starts here.
        windows = [
            (_window_product(nums, start, end), start)
            for start in (high_start, low_start, end)
        ]
        product, high_start = max(windows)
        _, low_start = min(windows)

        if product > best_product or (
            product == best_product and high_start < best_start
        ):
            best_product, best_start, best_end = product, high_start, end

    return best_product, best_start, best_end

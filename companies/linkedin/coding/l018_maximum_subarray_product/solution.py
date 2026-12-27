"""l018: Maximum product subarray."""

from typing import List, Tuple


def max_product(nums: List[int]) -> int:
    """Return the largest product of any nonempty contiguous subarray of nums.

    Raise ValueError when nums is empty.
    """
    if not nums:
        raise ValueError("nums must hold at least one element")

    # highest and lowest are the extreme products over the subarrays that end
    # at the current position. best is the largest product seen anywhere.
    highest = lowest = best = nums[0]
    for index in range(1, len(nums)):
        value = nums[index]
        # Build all candidates from the old states before changing either one.
        candidates = (value, highest * value, lowest * value)
        highest = max(candidates)
        lowest = min(candidates)
        best = max(best, highest)
    return best


def max_product_range(nums: List[int]) -> Tuple[int, int, int]:
    """Return (product, start, end) for a subarray with the largest product.

    Positions count from 0 and end is included. Among subarrays that tie on
    the product, return the smallest start, and then the smallest end.
    Raise ValueError when nums is empty.
    """
    if not nums:
        raise ValueError("nums must hold at least one element")

    # Each state is (product, start). The start is the smallest one that reaches
    # a nonzero product. solution.md explains why a zero product is also safe.
    highest = lowest = (nums[0], 0)
    best_product, best_start, best_end = nums[0], 0, 0

    for end in range(1, len(nums)):
        value = nums[end]
        candidates = (
            (value, end),
            (highest[0] * value, highest[1]),
            (lowest[0] * value, lowest[1]),
        )
        # Compare products first, and prefer the smaller start on a tie.
        highest = max(candidates, key=lambda state: (state[0], -state[1]))
        lowest = min(candidates)

        product, start = highest
        # end only grows, so an equal product with an equal start keeps the
        # earlier end, which is the smaller one.
        if product > best_product or (
            product == best_product and start < best_start
        ):
            best_product, best_start, best_end = product, start, end

    return best_product, best_start, best_end

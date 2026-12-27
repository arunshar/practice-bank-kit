"""Container with most water: the largest area, and the lines that hold it."""

from typing import List, Tuple


def _check(heights: List[int]) -> None:
    """Raise ValueError unless there are two or more non-negative heights."""
    if len(heights) < 2:
        raise ValueError("at least two lines are needed")
    if any(height < 0 for height in heights):
        raise ValueError("heights must be non-negative")


def max_water(heights: List[int]) -> int:
    """Return the largest area of water that two of the lines can hold.

    Raise ValueError for fewer than two lines or for a negative height.
    """
    left, right = max_water_lines(heights)
    return (right - left) * min(heights[left], heights[right])


def max_water_lines(heights: List[int]) -> Tuple[int, int]:
    """Return the indices (i, j), i < j, of the two lines that hold the most water.

    If several pairs hold the same largest area, return the pair that is
    farthest apart. Raise ValueError for fewer than two lines or for a
    negative height.
    """
    _check(heights)
    left, right = 0, len(heights) - 1
    best_area = -1  # Below any real area, so the first pair is always recorded.
    best_pair = (left, right)
    while left < right:
        area = (right - left) * min(heights[left], heights[right])
        # The gap shrinks on every step, so a strict test keeps the widest tie.
        if area > best_area:
            best_area = area
            best_pair = (left, right)
        # The shorter line has already met its best remaining partner.
        if heights[left] <= heights[right]:
            left += 1
        else:
            right -= 1
    return best_pair

"""p138: product of all the other values at each position, with three variants."""

from __future__ import annotations

from typing import List, Sequence


def _is_plain_int(value: object) -> bool:
    """Return True for an int that is not a bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_numbers(nums: Sequence[int]) -> None:
    """Raise ValueError unless nums holds at least two plain integers."""
    if len(nums) < 2:
        raise ValueError("nums must hold at least two elements")
    if not all(_is_plain_int(value) for value in nums):
        raise ValueError("every element must be an int")


def product_except_self(nums: Sequence[int]) -> List[int]:
    """Return a new list whose entry i is the product of all elements but nums[i].

    Raise ValueError if nums has fewer than two elements or holds a non-integer.
    """
    _check_numbers(nums)
    n = len(nums)
    result = [1] * n

    # Pass 1: result[i] becomes the product of everything left of i.
    left = 1
    for i in range(n):
        result[i] = left
        left *= nums[i]

    # Pass 2: multiply in the product of everything right of i.
    right = 1
    for i in range(n - 1, -1, -1):
        result[i] *= right
        right *= nums[i]
    return result


def product_except_self_with_division(nums: Sequence[int]) -> List[int]:
    """Return the same list as product_except_self. Division is allowed here.

    Raise ValueError if nums has fewer than two elements or holds a non-integer.
    """
    _check_numbers(nums)
    zero_count = 0
    nonzero_product = 1
    for value in nums:
        if value == 0:
            zero_count += 1
        else:
            nonzero_product *= value

    if zero_count >= 2:
        # Whichever element is left out, a zero remains.
        return [0] * len(nums)
    if zero_count == 1:
        # Only the position of the zero avoids the zero.
        return [nonzero_product if value == 0 else 0 for value in nums]
    # Each value divides the product exactly, so // is exact for negatives too.
    return [nonzero_product // value for value in nums]


def product_outside_windows(nums: Sequence[int], width: int) -> List[int]:
    """Return, for each window of width neighbors, the product of the rest.

    Entry s belongs to the window that starts at position s. The product of no
    elements is 1. Raise ValueError if nums has fewer than two elements or holds
    a non-integer, or if width is not an int from 1 to len(nums).
    """
    _check_numbers(nums)
    n = len(nums)
    if not _is_plain_int(width) or not 1 <= width <= n:
        raise ValueError("width must be an int from 1 to len(nums)")

    window_count = n - width + 1
    result = [1] * window_count

    left = 1  # product of nums[:start]
    for start in range(window_count):
        result[start] = left
        left *= nums[start]

    right = 1  # product of nums[start + width:]
    for start in range(window_count - 1, -1, -1):
        result[start] *= right
        # The next window ends one step earlier, so its last neighbor on the
        # right is the last element of the current window.
        right *= nums[start + width - 1]
    return result


def grid_product_except_self(
    grid: Sequence[Sequence[int]], modulus: int
) -> List[List[int]]:
    """Return a grid whose cells hold the product of all other cells mod modulus.

    Every returned value lies from 0 to modulus - 1. Raise ValueError if the
    grid is empty, ragged, smaller than two cells or holds a non-integer, or if
    modulus is not an int that is at least 1.
    """
    if not _is_plain_int(modulus) or modulus < 1:
        raise ValueError("modulus must be an int that is at least 1")
    if len(grid) == 0 or len(grid[0]) == 0:
        raise ValueError("grid must not be empty")
    rows, cols = len(grid), len(grid[0])
    if any(len(row) != cols for row in grid):
        raise ValueError("every row must have the same length")
    if rows * cols < 2:
        raise ValueError("grid must hold at least two cells")
    if not all(_is_plain_int(value) for row in grid for value in row):
        raise ValueError("every cell must be an int")

    result = [[1] * cols for _ in range(rows)]

    before = 1  # product of all earlier cells in row-major order
    for r in range(rows):
        for c in range(cols):
            result[r][c] = before
            before = before * grid[r][c] % modulus

    after = 1  # product of all later cells in row-major order
    for r in range(rows - 1, -1, -1):
        for c in range(cols - 1, -1, -1):
            result[r][c] = result[r][c] * after % modulus
            after = after * grid[r][c] % modulus
    return result

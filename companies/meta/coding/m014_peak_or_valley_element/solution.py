"""Reference solution for m014: any peak, or any local minimum, in an array."""
from __future__ import annotations

import re
from typing import Optional, Sequence, Tuple

_INTEGER = re.compile(r"[+-]?[0-9]+")  # ASCII digits only, unlike int() or isdigit()


def _require_values(nums: Sequence[int]) -> None:
    if len(nums) == 0:
        raise ValueError("the input must hold at least one value")


def find_peak(nums: Sequence[int]) -> int:
    """Return any index whose value is strictly larger than each neighbor.

    A missing neighbor counts as negative infinity. Adjacent values must differ.
    Raise ValueError when nums is empty.
    """
    _require_values(nums)
    lo, hi = 0, len(nums) - 1
    # Invariant: the value just left of lo is smaller than nums[lo], and the
    # value just right of hi is smaller than nums[hi]. So [lo, hi] has a peak.
    while lo < hi:
        mid = (lo + hi) // 2  # mid < hi, so mid + 1 is a valid index
        if nums[mid] < nums[mid + 1]:
            lo = mid + 1  # the values rise to the right
        else:
            hi = mid  # the values fall to the right, and mid may be the peak
    return lo


def find_local_minimum(nums: Sequence[int]) -> int:
    """Return any index whose value is strictly smaller than each neighbor.

    A missing neighbor counts as positive infinity. Adjacent values must differ.
    Raise ValueError when nums is empty.
    """
    _require_values(nums)
    lo, hi = 0, len(nums) - 1
    # Invariant: the values just outside [lo, hi] are larger than the ends.
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] > nums[mid + 1]:
            lo = mid + 1
        else:
            hi = mid
    return lo


def find_local_minimum_fewest_branches(nums: Sequence[int]) -> int:
    """Return the same kind of index as find_local_minimum.

    Aim for as few conditional checks as you can.
    Raise ValueError when nums is empty.
    """
    _require_values(nums)
    base, length = 0, len(nums)
    # The window is [base, base + length). The comparison becomes 0 or 1, so the
    # loop test is the only branch, and the round count depends only on len(nums).
    while length > 1:
        half = length // 2
        base += half * (nums[base + half - 1] > nums[base + half])
        length -= half
    return base


def find_strict_local_minimum(nums: Sequence[int]) -> Optional[int]:
    """Return the smallest index whose value is strictly smaller than each neighbor.

    A missing neighbor counts as positive infinity. Adjacent values may be equal.
    Return None when no such index exists. Raise ValueError when nums is empty.
    """
    _require_values(nums)
    came_down = True  # the missing left neighbor of index 0 is infinitely high
    for i in range(len(nums) - 1):
        if came_down and nums[i] < nums[i + 1]:
            return i
        came_down = nums[i] > nums[i + 1]
    return len(nums) - 1 if came_down else None


def find_peak_grid(grid: Sequence[Sequence[int]]) -> Tuple[int, int]:
    """Return (row, column) of any cell strictly larger than its side neighbors.

    The neighbors are the cells above, below, left and right. A cell outside the
    grid counts as negative infinity. Neighboring cells must differ.
    Raise ValueError when the grid has no cells or its rows differ in length.
    """
    if len(grid) == 0 or len(grid[0]) == 0:
        raise ValueError("the grid must hold at least one cell")
    if any(len(row) != len(grid[0]) for row in grid):
        raise ValueError("all rows must have the same length")

    def top_row(col: int) -> int:
        """Row of the first maximum in a column."""
        best_row, best = 0, grid[0][col]
        for r in range(1, len(grid)):
            value = grid[r][col]
            if value > best:
                best_row, best = r, value
        return best_row

    lo, hi = 0, len(grid[0]) - 1
    # Invariant: the maximum of column lo is larger than all of column lo - 1, and
    # the first maximum of column hi is larger than the cell to its right.
    while lo < hi:
        mid = (lo + hi) // 2
        r = top_row(mid)
        if grid[r][mid] < grid[r][mid + 1]:
            lo = mid + 1
        else:
            hi = mid
    return top_row(lo), lo


def solve_local_minimum(text: str) -> str:
    """Read n and then n integers from text, and return a local-minimum index as text.

    The rules are those of find_local_minimum. Raise ValueError when a token is not
    an ASCII decimal integer, when n is below 1, or when n values do not follow.
    """
    tokens = text.split()
    if not tokens or not all(_INTEGER.fullmatch(token) for token in tokens):
        raise ValueError("expected integers written in ASCII digits")
    n, *values = map(int, tokens)
    if n != len(values):
        raise ValueError("n does not match the number of values")
    return str(find_local_minimum(values))

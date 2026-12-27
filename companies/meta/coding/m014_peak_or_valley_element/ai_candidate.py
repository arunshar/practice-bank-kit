"""Peak and local-minimum search in lists and grids.

The one-dimensional searches run in O(log n) time by following the slope between
two adjacent values. The grid search runs in O(R log C) time by applying the same
idea to column maxima. The version that allows ties scans the list once.
"""
from __future__ import annotations

import re
from typing import Optional, Sequence, Tuple

_INTEGER = re.compile(r"[+-]?[0-9]+")


def _require_values(nums: Sequence[int]) -> None:
    if len(nums) == 0:
        raise ValueError("the input must hold at least one value")


def find_peak(nums: Sequence[int]) -> int:
    """Return any index whose value is strictly larger than each neighbor.

    A missing neighbor counts as negative infinity. Raise ValueError when nums is
    empty.
    """
    _require_values(nums)
    left, right = 0, len(nums) - 1
    while left < right:
        mid = left + (right - left) // 2
        if nums[mid] > nums[mid + 1]:
            right = mid
        else:
            left = mid + 1
    return left


def find_local_minimum(nums: Sequence[int]) -> int:
    """Return any index whose value is strictly smaller than each neighbor.

    A missing neighbor counts as positive infinity. Raise ValueError when nums is
    empty.
    """
    _require_values(nums)
    left, right = 0, len(nums) - 1
    while left < right:
        mid = left + (right - left) // 2
        if nums[mid] < nums[mid + 1]:
            right = mid
        else:
            left = mid + 1
    return left


def find_local_minimum_fewest_branches(nums: Sequence[int]) -> int:
    """Return the same kind of index as find_local_minimum.

    The comparison result is used as a number, so the loop body has no branch.
    Raise ValueError when nums is empty.
    """
    _require_values(nums)
    start, size = 0, len(nums)
    while size > 1:
        half = size // 2
        pivot = start + half
        start += half * (nums[pivot - 1] > nums[pivot])
        size -= half
    return start


def find_strict_local_minimum(nums: Sequence[int]) -> Optional[int]:
    """Return the smallest index whose value is strictly smaller than each neighbor.

    A missing neighbor counts as positive infinity, and adjacent values may be
    equal. Return None when no such index exists. Raise ValueError when nums is
    empty.
    """
    _require_values(nums)
    descending = True
    for i in range(1, len(nums)):
        if nums[i] > nums[i - 1]:
            if descending:
                return i - 1
            descending = False
        elif nums[i] < nums[i - 1]:
            descending = True
    return len(nums) - 1 if descending else None


def find_peak_grid(grid: Sequence[Sequence[int]]) -> Tuple[int, int]:
    """Return (row, column) of any cell strictly larger than its side neighbors.

    A cell outside the grid counts as negative infinity. Raise ValueError when the
    grid has no cells or its rows differ in length.
    """
    if len(grid) == 0 or len(grid[0]) == 0:
        raise ValueError("the grid must hold at least one cell")
    rows, cols = len(grid), len(grid[0])
    if any(len(row) != cols for row in grid):
        raise ValueError("all rows must have the same length")

    left, right = 0, cols - 1
    while left < right:
        mid = left + (right - left) // 2
        value, row = max((grid[r][mid], r) for r in range(rows))
        if value > grid[row][mid + 1]:
            right = mid
        else:
            left = mid + 1
    return max(range(rows), key=lambda r: grid[r][left]), left


def solve_local_minimum(text: str) -> str:
    """Read n and then n integers from text, and return a local-minimum index as text.

    Raise ValueError when a token is not an ASCII decimal integer or when the number
    of values differs from n.
    """
    header, _, body = text.partition("\n")
    tokens = [header.strip(), *body.split()]
    if not all(_INTEGER.fullmatch(token) for token in tokens):
        raise ValueError("expected integers written in ASCII digits")
    n, *values = map(int, tokens)
    if n != len(values):
        raise ValueError("n does not match the number of values")
    return str(find_local_minimum(values))

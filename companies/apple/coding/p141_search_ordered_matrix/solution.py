"""p141: find a value in a matrix whose rows continue one sorted order."""

from __future__ import annotations

from bisect import bisect_left
from typing import Optional, Sequence

Matrix = Sequence[Sequence[int]]


def _first_position(matrix: Matrix, target: int, after_equal: bool) -> int:
    """Return how many cells come before target in the joined order of the rows.

    Cells equal to target count as well when after_equal is True.
    """
    cols = len(matrix[0]) if matrix else 0
    low, high = 0, len(matrix) * cols  # half-open range [low, high)
    while low < high:
        middle = (low + high) // 2
        value = matrix[middle // cols][middle % cols]
        if value < target or (after_equal and value == target):
            low = middle + 1
        else:
            high = middle
    return low


# ---------------------------------------------------------------- base problem
def search_ordered_matrix(matrix: Matrix, target: int) -> bool:
    """Return True when some cell holds target, else False.

    Each row ascends, and each row starts above the last value of the row
    before it. Both rules and the equal row lengths are trusted, not checked.
    """
    cols = len(matrix[0]) if matrix else 0
    low, high = 0, len(matrix) * cols  # the target can only be in [low, high)
    while low < high:
        middle = (low + high) // 2
        value = matrix[middle // cols][middle % cols]
        if value == target:
            return True
        if value < target:
            low = middle + 1
        else:
            high = middle
    return False


# -------------------------------------------------------- variant A: position
def find_cell(matrix: Matrix, target: int) -> Optional[tuple[int, int]]:
    """Return the 0-based (row, column) of the leftmost cell with target, or None."""
    position = _first_position(matrix, target, False)
    cols = len(matrix[0]) if matrix else 0
    if position == len(matrix) * cols:
        return None
    row, column = divmod(position, cols)
    return (row, column) if matrix[row][column] == target else None


# ------------------------------------------------- variant B: count in a range
def count_in_range(matrix: Matrix, smallest: int, largest: int) -> int:
    """Return how many cells hold a value from smallest to largest, both included.

    Return 0 when smallest is above largest.
    """
    if smallest > largest:
        return 0
    return _first_position(matrix, largest, True) - _first_position(matrix, smallest, False)


# --------------------------------------------- variant C: rows of any length
def search_uneven_rows(rows: Matrix, target: int) -> bool:
    """Return True when some row holds target, else False.

    The rows follow the same two ordering rules, but their lengths can differ.
    Every row must hold at least one value. None of this is checked.
    """
    # Find the last row whose first value is at most target.
    low, high = 0, len(rows)
    while low < high:
        middle = (low + high) // 2
        if rows[middle][0] <= target:
            low = middle + 1
        else:
            high = middle
    if low == 0:
        return False
    row = rows[low - 1]
    index = bisect_left(row, target)
    return index < len(row) and row[index] == target


# ------------------------------------- variant D: rows and columns each ascend
def search_overlapping_rows(matrix: Matrix, target: int) -> bool:
    """Return True when some cell holds target, else False.

    Each row and each column ascends, but a row may start below the last value
    of the row before it. Both rules and the equal row lengths are trusted.
    """
    row, column = 0, (len(matrix[0]) if matrix else 0) - 1
    while row < len(matrix) and column >= 0:
        value = matrix[row][column]
        if value == target:
            return True
        if value > target:
            column -= 1  # everything below in this column is at least value
        else:
            row += 1  # everything to the left in this row is at most value
    return False

"""b098: Search a 2D matrix whose rows and columns are both sorted.

Every row ascends from left to right and every column ascends from top to
bottom. Equal neighbors are allowed. All functions are loops, so Python's
recursion limit does not matter, and no function changes its input.

The functions check that the matrix is rectangular, because that costs only
O(rows). They trust the sorted order, because checking it would read every cell.
"""

from __future__ import annotations

from bisect import bisect_left
from typing import Callable, Optional, Sequence

Matrix = Sequence[Sequence[int]]


def _shape(matrix: Matrix) -> tuple[int, int]:
    """Return (rows, cols), and raise ValueError when the rows differ in length."""
    rows = len(matrix)
    cols = len(matrix[0]) if rows else 0
    for row in matrix:
        if len(row) != cols:
            raise ValueError("every row must have the same length")
    return rows, cols


# ---------------------------------------------------------------- base problem
def search_matrix(matrix: Matrix, target: int) -> bool:
    """Return True when target is in the matrix. O(rows + cols) time, O(1) space."""
    return find_position(matrix, target) is not None


def find_position(matrix: Matrix, target: int) -> Optional[tuple[int, int]]:
    """Return a 0-based (row, col) that holds target, or None.

    Invariant: if the target is present, it is in rows row..rows-1 and
    columns 0..col. The walk starts at the top right corner, where one
    comparison is enough to drop a full row or a full column.

    With repeated values, the result is the topmost row that holds the target,
    and the rightmost matching column in that row.
    """
    rows, cols = _shape(matrix)
    row, col = 0, cols - 1
    while row < rows and col >= 0:
        value = matrix[row][col]
        if value == target:
            return row, col
        if value > target:
            col -= 1  # everything below in this column is at least value
        else:
            row += 1  # everything to the left in this row is at most value
    return None


# ------------------------------------------------ simpler step: search each row
def search_matrix_by_rows(matrix: Matrix, target: int) -> bool:
    """Binary search in each row. O(rows * log(cols)) time, O(1) space."""
    _, cols = _shape(matrix)
    if cols == 0:
        return False
    for row in matrix:
        if row[0] > target:
            return False  # later rows start with values that are at least as large
        index = bisect_left(row, target)
        if index < cols and row[index] == target:
            return True
    return False


# ------------------------------------------------------ variant: count matches
def _count_in_walk(matrix: Matrix, belongs: Callable[[int], bool]) -> int:
    """Count cells where belongs(value) holds, in O(rows + cols) time.

    belongs must be true for small values and false for large ones. The
    boundary column then never moves right as the row index grows.
    """
    _, cols = _shape(matrix)
    width = cols  # the first width cells of the current row belong
    total = 0
    for row in matrix:
        while width > 0 and not belongs(row[width - 1]):
            width -= 1
        if width == 0:
            break
        total += width
    return total


def count_target(matrix: Matrix, target: int) -> int:
    """Return how many cells equal target. O(rows + cols) time, O(1) space."""
    at_most = _count_in_walk(matrix, lambda value: value <= target)
    below = _count_in_walk(matrix, lambda value: value < target)
    return at_most - below


# ------------------------------- variant: the rows form one long sorted list
def search_fully_sorted(matrix: Matrix, target: int) -> bool:
    """Search when each row also starts at or after the end of the row above.

    The matrix is then one sorted list of rows * cols values, and position p of
    that list is the cell (p // cols, p % cols). It reads O(log(rows * cols))
    cells. The shape check adds O(rows) time, so drop it when the bound matters.
    """
    rows, cols = _shape(matrix)
    lo, hi = 0, rows * cols  # half-open range [lo, hi)
    while lo < hi:
        mid = (lo + hi) // 2
        value = matrix[mid // cols][mid % cols]
        if value == target:
            return True
        if value < target:
            lo = mid + 1
        else:
            hi = mid
    return False


# ----------------------------------- variant: one side is much longer
def search_long_matrix(matrix: Matrix, target: int) -> bool:
    """Read O(s * log(1 + t / s)) cells, with s the short and t the long side.

    This is the same walk as find_position, but it moves along the long side by
    galloping. It tries jumps of 1, 2, 4, ... cells and then binary searches
    inside the last jump. The shape check adds O(rows) time. That is O(t) when
    the rows are the long side, so drop the check when the bound matters.
    """
    rows, cols = _shape(matrix)
    if rows <= cols:
        short, long = rows, cols

        def cell(i: int, j: int) -> int:
            return matrix[i][j]
    else:
        # The transposed matrix is sorted in the same way, so swap the roles.
        short, long = cols, rows

        def cell(i: int, j: int) -> int:
            return matrix[j][i]

    end = long - 1  # the target can only be at long-side positions 0..end
    for i in range(short):
        if end < 0:
            return False
        value = cell(i, end)
        if value == target:
            return True
        if value < target:
            continue  # nothing in this line can be the target

        # value > target. Find the last position whose value is <= target.
        too_big = end  # the cell at this position is > target
        jump = 1
        small = end - jump
        while small >= 0:
            value = cell(i, small)
            if value == target:
                return True
            if value < target:
                break
            too_big = small
            jump *= 2
            small = end - jump
        small = max(small, -1)  # -1 stands for "before the line"

        while too_big - small > 1:
            mid = (small + too_big) // 2
            value = cell(i, mid)
            if value == target:
                return True
            if value < target:
                small = mid
            else:
                too_big = mid
        end = small
    return False


# ------------------------------------------------ variant: k-th smallest value
def kth_smallest(matrix: Matrix, k: int) -> int:
    """Return the k-th smallest value, with k from 1 and repeats counted.

    The values must be integers, because the search halves the value range
    [smallest, largest]. O((rows + cols) * log(largest - smallest + 1)) time.
    """
    rows, cols = _shape(matrix)
    if isinstance(k, bool) or not isinstance(k, int):
        raise ValueError("k must be an integer")
    if not 1 <= k <= rows * cols:
        raise ValueError("k must be between 1 and the number of cells")
    lo, hi = matrix[0][0], matrix[-1][-1]
    while lo < hi:
        mid = (lo + hi) // 2  # floor division, so lo <= mid < hi for negatives too
        if _count_in_walk(matrix, lambda value: value <= mid) >= k:
            hi = mid
        else:
            lo = mid + 1
    return lo

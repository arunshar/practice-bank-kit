"""u030: leftmost column that holds a 1 in a row-sorted matrix of 0s and 1s."""

from __future__ import annotations

import random
from typing import Protocol, Sequence


class MatrixReader(Protocol):
    """Access to a row-sorted matrix of 0s and 1s, one cell at a time."""

    def dimensions(self) -> tuple[int, int]:
        """Return the pair (number of rows, number of columns)."""
        ...

    def get(self, row: int, col: int) -> int:
        """Return the cell at the given row and column."""
        ...


class _ListReader:
    """Wrap a checked list of rows so that it can be read cell by cell."""

    def __init__(self, matrix: Sequence[Sequence[int]]) -> None:
        self._matrix = matrix

    def dimensions(self) -> tuple[int, int]:
        return len(self._matrix), len(self._matrix[0])

    def get(self, row: int, col: int) -> int:
        return self._matrix[row][col]


def _check_shape(matrix: Sequence[Sequence[int]]) -> None:
    """Raise ValueError unless the matrix is a non-empty rectangle."""
    if not isinstance(matrix, (list, tuple)) or not matrix:
        raise ValueError("matrix must be a non-empty list of rows")
    for row in matrix:
        if not isinstance(row, (list, tuple)) or not row:
            raise ValueError("each row must be a non-empty list")
        if len(row) != len(matrix[0]):
            raise ValueError("all rows must have the same length")


def _read_dimensions(reader: MatrixReader) -> tuple[int, int]:
    """Return the sizes, or raise ValueError when one is not a positive int."""
    rows, cols = reader.dimensions()
    if type(rows) is not int or type(cols) is not int or rows < 1 or cols < 1:
        raise ValueError("both dimensions must be integers of at least 1")
    return rows, cols


def _read_cell(reader: MatrixReader, row: int, col: int) -> int:
    """Read one cell, or raise ValueError when it is not the integer 0 or 1."""
    value = reader.get(row, col)
    # type() is used because True == 1 and 1.0 == 1 in Python.
    if type(value) is not int or value not in (0, 1):
        raise ValueError(f"cell ({row}, {col}) must be 0 or 1")
    return value


def leftmost_column_with_one(matrix: Sequence[Sequence[int]]) -> int:
    """Return the smallest column index that holds a 1, or -1 if none does.

    Every row must be in non-decreasing order. Raise ValueError for an empty
    or uneven matrix, and for any value read that is not the integer 0 or 1.
    """
    _check_shape(matrix)
    return leftmost_column_from_reader(_ListReader(matrix))


def leftmost_column_from_reader(reader: MatrixReader) -> int:
    """Return the smallest column index that holds a 1, or -1 if none does.

    The cells are available only through reader.get, and the number of calls
    must stay within the limit that variant 1 states.
    """
    rows, cols = _read_dimensions(reader)
    row, col = 0, cols - 1
    # Invariant: every column right of col holds a 1 in some row, and the rows
    # above row have no 1 in column col or to its left.
    while row < rows and col >= 0:
        if _read_cell(reader, row, col) == 1:
            col -= 1  # Column col is reached, so look for a better one.
        else:
            row += 1  # The rest of this row, to the left, is all 0.
    leftmost = col + 1
    return leftmost if leftmost < cols else -1


def leftmost_column_wide(
    reader: MatrixReader, rng: random.Random | None = None
) -> int:
    """Return the smallest column index that holds a 1, or -1 if none does.

    The number of calls to reader.get must stay within the limit that
    variant 2 states. The answer does not depend on rng.
    """
    rows, cols = _read_dimensions(reader)
    order = list(range(rows))
    if rng is not None:
        rng.shuffle(order)

    best = cols  # The value cols means that no 1 has been seen.
    for row in order:
        if best == 0:
            break  # No column is further left.
        # One read tells whether this row can improve the answer.
        if _read_cell(reader, row, best - 1) == 0:
            continue
        # The first 1 of this row is in columns low..high, and high holds a 1.
        low, high = 0, best - 1
        while low < high:
            middle = (low + high) // 2
            if _read_cell(reader, row, middle) == 1:
                high = middle
            else:
                low = middle + 1
        best = low
    return best if best < cols else -1


def rows_with_leftmost_one(matrix: Sequence[Sequence[int]]) -> list[int]:
    """Return the sorted indices of the rows that hold a 1 in that column.

    The column is the answer of leftmost_column_with_one. Return an empty
    list when the matrix has no 1.
    """
    column = leftmost_column_with_one(matrix)
    if column == -1:
        return []
    reader = _ListReader(matrix)
    return [
        row for row in range(len(matrix)) if _read_cell(reader, row, column) == 1
    ]

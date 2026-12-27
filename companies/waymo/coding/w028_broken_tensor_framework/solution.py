"""w028: a small matrix and tensor framework with every planted bug fixed.

The broken version is in broken_framework.py. Each "Fix" comment marks a changed line.
"""
from __future__ import annotations

from typing import Sequence

import numpy as np

Number = int | float


class Matrix:
    """A two-dimensional grid of numbers with at least one row and one column."""

    def __init__(self, rows: Sequence[Sequence[Number]]) -> None:
        if not rows or not rows[0]:
            raise ValueError("a matrix needs at least one row and one column")
        if any(len(row) != len(rows[0]) for row in rows):
            raise ValueError("all rows must have the same length")
        # Fix 2: copy each row, so the caller's lists and this matrix never share cells.
        self._rows = [list(row) for row in rows]
        self.shape = (len(rows), len(rows[0]))

    @classmethod
    def zeros(cls, height: int, width: int) -> Matrix:
        """Return a matrix of the given shape whose cells are all 0.0."""
        # Fix 1: the comprehension runs [0.0] * width once per row, so each row is a new list.
        return cls([[0.0] * width for _ in range(height)])

    @classmethod
    def from_ndarray(cls, array: np.ndarray) -> Matrix:
        """Return a matrix that holds exactly the values of a two-dimensional array."""
        if array.ndim != 2 or array.dtype.kind not in "iuf":
            raise ValueError("expected a two-dimensional array of real numbers")
        # Fix 3: tolist() alone gives Python ints and floats with the same values.
        return cls(array.tolist())

    def to_ndarray(self) -> np.ndarray:
        """Return a new array of int64 when every cell is an integer, else of float64."""
        whole = all(isinstance(v, (int, np.integer)) for row in self._rows for v in row)
        try:
            return np.array(self._rows, dtype=np.int64 if whole else np.float64)
        except OverflowError as exc:
            raise ValueError("a value does not fit in the array type") from exc

    def to_lists(self) -> list[list[Number]]:
        """Return the cells as a new list of rows."""
        return [list(row) for row in self._rows]

    def _check(self, position: tuple[int, int]) -> tuple[int, int]:
        i, j = position
        if not (0 <= i < self.shape[0] and 0 <= j < self.shape[1]):
            raise ValueError(f"position {position} is outside {self.shape}")
        return i, j

    def __getitem__(self, position: tuple[int, int]) -> Number:
        i, j = self._check(position)
        return self._rows[i][j]

    def __setitem__(self, position: tuple[int, int], value: Number) -> None:
        i, j = self._check(position)
        self._rows[i][j] = value


class Tensor:
    """A two-axis block of numbers (rows, columns) stored in one NumPy array."""

    def __init__(self, values: np.ndarray | Sequence[Sequence[Number]]) -> None:
        self.values = np.array(values)  # np.array copies, so this class never shared memory
        if self.values.ndim != 2 or 0 in self.values.shape or self.values.dtype.kind not in "iuf":
            raise ValueError("expected a non-empty two-dimensional block of real numbers")

    @classmethod
    def from_matrix(cls, matrix: Matrix) -> Tensor:
        """Return a tensor with the same values as the given grid."""
        return cls(matrix.to_ndarray())

    def to_matrix(self) -> Matrix:
        """Return a Matrix with the same values."""
        return Matrix.from_ndarray(self.values)

    def row_sums(self) -> np.ndarray:
        """Return one sum per row, with shape (rows,)."""
        # Fix 4: axis=1 removes the column axis. axis=0 gave one sum per column.
        return self.values.sum(axis=1)

    def center_rows(self) -> Tensor:
        """Return a new Tensor in which each row has its own mean subtracted."""
        # Fix 5: axis=1 gives one mean per row. keepdims makes the shape (rows, 1), which
        # lines up with the rows. A plain (rows,) result would line up with the columns.
        return Tensor(self.values - self.values.mean(axis=1, keepdims=True))


def split_rows(matrix: Matrix, workers: int) -> list[Matrix]:
    """Return one block of consecutive rows per worker, in row order, covering every row."""
    height = matrix.shape[0]
    if not 1 <= workers <= height:
        raise ValueError("workers must be between 1 and the number of rows")
    rows = matrix.to_lists()
    # Fix 6: the first `extra` workers take one more row, so the remainder is not dropped.
    size, extra = divmod(height, workers)
    blocks, start = [], 0
    for worker in range(workers):
        end = start + size + (1 if worker < extra else 0)
        blocks.append(Matrix(rows[start:end]))
        start = end
    return blocks


def distributed_column_means(matrix: Matrix, workers: int) -> np.ndarray:
    """Return the mean of each column of the whole matrix, with shape (columns,)."""
    # Fix 7: blocks can differ in size, so add the block sums and divide once by all rows.
    partial = [block.to_ndarray().sum(axis=0, dtype=np.float64)
               for block in split_rows(matrix, workers)]
    return np.sum(partial, axis=0) / matrix.shape[0]


def scaled_matrix(array: np.ndarray, divisor: Number) -> Matrix:
    """Variant 2: Return a Matrix whose cells are the array's values divided by the divisor."""
    if array.ndim != 2 or array.dtype.kind not in "iuf":
        raise ValueError("expected a two-dimensional array of real numbers")
    if (isinstance(divisor, (bool, np.bool_))
            or not isinstance(divisor, (int, float, np.integer, np.floating))
            or divisor == 0 or not -float("inf") < divisor < float("inf")):
        raise ValueError("the divisor must be a finite real number other than zero")
    try:
        real_divisor = float(divisor)
    except OverflowError as exc:  # a whole number too large for a float
        raise ValueError("the divisor does not fit in a float") from exc
    # Fix: // rounds each quotient down. True division in float64 keeps the fraction.
    return Matrix.from_ndarray(np.true_divide(array.astype(np.float64), real_divisor))


def exact_cast(array: np.ndarray, dtype: np.dtype | type) -> np.ndarray:
    """Variant 1: Return a new array of the given type, or raise ValueError if a value changes."""
    target = np.dtype(dtype)
    if array.dtype.kind not in "iuf" or target.kind not in "iuf":
        raise ValueError("both types must hold real numbers")
    with np.errstate(all="ignore"):  # a bad cast may only warn, and the check below finds it
        result = array.astype(target)
    # Python compares an int with a float exactly, so this check does not round.
    for before, after in zip(array.ravel().tolist(), result.ravel().tolist()):
        both_nan = before != before and after != after
        if before != after and not both_nan:
            raise ValueError(f"{before!r} would become {after!r} in {target}")
    return result

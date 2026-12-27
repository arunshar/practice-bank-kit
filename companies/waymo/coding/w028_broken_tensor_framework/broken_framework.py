"""The framework as it is handed to you. It holds several planted bugs."""
from __future__ import annotations

import numpy as np


class Matrix:
    """A two-dimensional grid of numbers with at least one row and one column."""

    def __init__(self, rows):
        if not rows or not rows[0]:
            raise ValueError("a matrix needs at least one row and one column")
        if any(len(row) != len(rows[0]) for row in rows):
            raise ValueError("all rows must have the same length")
        self._rows = rows
        self.shape = (len(rows), len(rows[0]))

    @classmethod
    def zeros(cls, height, width):
        return cls([[0.0] * width] * height)

    @classmethod
    def from_ndarray(cls, array):
        if array.ndim != 2 or array.dtype.kind not in "iuf":
            raise ValueError("expected a two-dimensional array of real numbers")
        return cls(array.astype(np.int32).tolist())

    def to_ndarray(self):
        whole = all(isinstance(v, (int, np.integer)) for row in self._rows for v in row)
        try:
            return np.array(self._rows, dtype=np.int64 if whole else np.float64)
        except OverflowError as exc:
            raise ValueError("a value does not fit in the array type") from exc

    def to_lists(self):
        return [list(row) for row in self._rows]

    def _check(self, position):
        i, j = position
        if not (0 <= i < self.shape[0] and 0 <= j < self.shape[1]):
            raise ValueError(f"position {position} is outside {self.shape}")
        return i, j

    def __getitem__(self, position):
        i, j = self._check(position)
        return self._rows[i][j]

    def __setitem__(self, position, value):
        i, j = self._check(position)
        self._rows[i][j] = value


class Tensor:
    """A two-axis block of numbers (rows, columns) stored in one NumPy array."""

    def __init__(self, values):
        self.values = np.array(values)
        if self.values.ndim != 2 or 0 in self.values.shape or self.values.dtype.kind not in "iuf":
            raise ValueError("expected a non-empty two-dimensional block of real numbers")

    @classmethod
    def from_matrix(cls, matrix):
        return cls(matrix.to_ndarray())

    def to_matrix(self):
        return Matrix.from_ndarray(self.values)

    def row_sums(self):
        return self.values.sum(axis=0)

    def center_rows(self):
        return Tensor(self.values - self.values.mean())


def split_rows(matrix, workers):
    height = matrix.shape[0]
    if not 1 <= workers <= height:
        raise ValueError("workers must be between 1 and the number of rows")
    rows = matrix.to_lists()
    size = height // workers
    return [Matrix(rows[w * size:(w + 1) * size]) for w in range(workers)]


def distributed_column_means(matrix, workers):
    partial = [block.to_ndarray().mean(axis=0) for block in split_rows(matrix, workers)]
    return np.mean(partial, axis=0)


def exact_cast(array, dtype):
    raise NotImplementedError("variant 1: this function is yours to write")


def scaled_matrix(array, divisor):
    return Matrix.from_ndarray(array // divisor)

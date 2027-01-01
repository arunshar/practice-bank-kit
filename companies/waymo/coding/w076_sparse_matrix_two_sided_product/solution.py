"""w076: sparse matrix times a dense vector from either side."""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence

Number = int | float
Entry = tuple[int, int, Number]


def _check_size(size: int) -> int:
    """Return size. Raise ValueError unless it is an integer of at least 0."""
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ValueError(f"a dimension must be an integer of at least 0, got {size!r}")
    return size


def _check_index(index: int, size: int) -> int:
    """Return index. Raise ValueError unless it is an integer from 0 to size - 1."""
    if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < size:
        raise ValueError(f"expected an index from 0 to {size - 1}, got {index!r}")
    return index


def _check_value(value: Number) -> Number:
    """Return value. Raise ValueError unless it is an int or a finite float."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"expected a number, got {value!r}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("a value must be finite")
    return value


def _check_vector(vector: Sequence[Number], size: int) -> None:
    """Raise ValueError unless vector holds exactly size valid numbers."""
    if len(vector) != size:
        raise ValueError(f"expected a vector of length {size}, got {len(vector)}")
    for value in vector:
        _check_value(value)


class SparseMatrix:
    """A fixed matrix that stores only its nonzero cells."""

    # Cells are stored row by row (compressed sparse rows):
    #   _values[p], _columns[p]   value and column of stored cell p
    #   _row_start[r]             row r owns the cells _row_start[r] up to,
    #                             but not including, _row_start[r + 1]

    def __init__(self, num_rows: int, num_cols: int, entries: Iterable[Entry]) -> None:
        """Build the matrix from (row, column, value) triples in any order.

        Cells that are not named are zero. Raise ValueError for a bad size,
        index or value, and for a cell that is named twice.
        """
        self._num_rows, self._num_cols = _check_size(num_rows), _check_size(num_cols)
        cells = [
            (_check_index(r, num_rows), _check_index(c, num_cols), _check_value(v))
            for r, c, v in entries
        ]
        cells.sort(key=lambda cell: cell[:2])
        for before, after in zip(cells, cells[1:]):
            if before[:2] == after[:2]:
                raise ValueError(f"cell {after[:2]} appears twice")
        cells = [cell for cell in cells if cell[2] != 0]
        self._columns = [c for _, c, _ in cells]
        self._values = [v for _, _, v in cells]
        self._row_start = [0] * (num_rows + 1)
        for r, _, _ in cells:
            self._row_start[r + 1] += 1  # the count of row r, one place later
        for r in range(num_rows):
            self._row_start[r + 1] += self._row_start[r]

    @classmethod
    def from_rows(cls, rows: Sequence[Sequence[Number]]) -> SparseMatrix:
        """Build the matrix from all of its rows, zeros included.

        An empty list gives a 0 by 0 matrix. Raise ValueError when the rows have
        different lengths, and for a value that is not an int or a finite float.
        """
        num_cols = len(rows[0]) if rows else 0
        if any(len(row) != num_cols for row in rows):
            raise ValueError("every row must have the same length")
        return cls(
            len(rows),
            num_cols,
            ((r, c, v) for r, row in enumerate(rows) for c, v in enumerate(row)),
        )

    @property
    def shape(self) -> tuple[int, int]:
        """The pair (number of rows, number of columns)."""
        return self._num_rows, self._num_cols

    def entries(self) -> list[Entry]:
        """Return the nonzero (row, column, value) triples by row, then column."""
        return [
            (r, self._columns[p], self._values[p])
            for r in range(self._num_rows)
            for p in range(self._row_start[r], self._row_start[r + 1])
        ]

    def right_multiply(self, vector: Sequence[Number]) -> list[Number]:
        """Return matrix * vector, one number for each row.

        Raise ValueError unless vector has one valid number for each column.
        """
        _check_vector(vector, self._num_cols)
        result: list[Number] = []
        for r in range(self._num_rows):
            total: Number = 0
            for p in range(self._row_start[r], self._row_start[r + 1]):
                total += self._values[p] * vector[self._columns[p]]
            result.append(total)
        return result

    def left_multiply(self, vector: Sequence[Number]) -> list[Number]:
        """Return vector * matrix, one number for each column.

        Raise ValueError unless vector has one valid number for each row.
        """
        _check_vector(vector, self._num_rows)
        result: list[Number] = [0] * self._num_cols
        for r, factor in enumerate(vector):
            if factor == 0:
                continue  # the whole row adds nothing
            # Spread row r over the result. No column has to be searched.
            for p in range(self._row_start[r], self._row_start[r + 1]):
                result[self._columns[p]] += factor * self._values[p]
        return result

    def transpose(self) -> SparseMatrix:
        """Return a new matrix whose cell (c, r) equals cell (r, c) of this one."""
        start = [0] * (self._num_cols + 1)
        for c in self._columns:
            start[c + 1] += 1
        for c in range(self._num_cols):
            start[c + 1] += start[c]
        free = start[:-1]  # the next free place of each new row
        columns = [0] * len(self._columns)
        values: list[Number] = [0] * len(self._values)
        for r in range(self._num_rows):  # increasing r keeps the new rows sorted
            for p in range(self._row_start[r], self._row_start[r + 1]):
                place = free[self._columns[p]]
                free[self._columns[p]] += 1
                columns[place], values[place] = r, self._values[p]
        flipped = SparseMatrix(self._num_cols, self._num_rows, [])
        flipped._row_start, flipped._columns, flipped._values = start, columns, values
        return flipped

    def multiply(self, other: SparseMatrix) -> SparseMatrix:
        """Return the matrix product self * other.

        Raise ValueError unless other has one row for each column of self.
        """
        if self._num_cols != other._num_rows:
            raise ValueError("the shapes do not match")
        cells: list[Entry] = []
        for r in range(self._num_rows):
            # Row r of the product is a weighted sum of rows of other.
            sums: dict[int, Number] = {}
            for p in range(self._row_start[r], self._row_start[r + 1]):
                factor, k = self._values[p], self._columns[p]
                for q in range(other._row_start[k], other._row_start[k + 1]):
                    c = other._columns[q]
                    sums[c] = sums.get(c, 0) + factor * other._values[q]
            cells.extend((r, c, value) for c, value in sums.items())
        return SparseMatrix(self._num_rows, other._num_cols, cells)


class TwoWaySparseMatrix(SparseMatrix):
    """Variant 1: each output number is one sum over its own row or column."""

    _flipped: SparseMatrix | None = None

    def left_multiply(self, vector: Sequence[Number]) -> list[Number]:
        """Return vector * matrix, one number for each column.

        Raise ValueError unless vector has one valid number for each row.
        """
        if self._flipped is None:
            self._flipped = self.transpose()  # built once, on the first call
        return self._flipped.right_multiply(vector)


class EditableSparseMatrix:
    """Variant 3: single cells can change between products."""

    def __init__(self, num_rows: int, num_cols: int) -> None:
        """Start with zeros only. Raise ValueError for a bad size."""
        self._num_rows, self._num_cols = _check_size(num_rows), _check_size(num_cols)
        self._rows: dict[int, dict[int, Number]] = {}

    def set(self, row: int, column: int, value: Number) -> None:
        """Write one cell. Raise ValueError for a bad index or value."""
        _check_index(row, self._num_rows)
        _check_index(column, self._num_cols)
        if _check_value(value) != 0:
            self._rows.setdefault(row, {})[column] = value
        elif row in self._rows:
            self._rows[row].pop(column, None)  # a zero is not stored
            if not self._rows[row]:
                del self._rows[row]

    def stored_cells(self) -> int:
        """Return the number of nonzero cells."""
        return sum(len(cells) for cells in self._rows.values())

    def right_multiply(self, vector: Sequence[Number]) -> list[Number]:
        """Return matrix * vector, one number for each row."""
        _check_vector(vector, self._num_cols)
        result: list[Number] = [0] * self._num_rows
        for r, cells in self._rows.items():
            result[r] = sum(value * vector[c] for c, value in cells.items())
        return result

    def left_multiply(self, vector: Sequence[Number]) -> list[Number]:
        """Return vector * matrix, one number for each column."""
        _check_vector(vector, self._num_rows)
        result: list[Number] = [0] * self._num_cols
        for r, cells in self._rows.items():
            for c, value in cells.items():
                result[c] += vector[r] * value
        return result

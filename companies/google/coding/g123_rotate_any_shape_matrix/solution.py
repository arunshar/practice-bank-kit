"""g123: rotate a matrix of any shape by 90 degrees, plus the variants in question.md."""

from __future__ import annotations

from typing import Any

Matrix = list[list[Any]]


def _shape(matrix: Matrix) -> tuple[int, int]:
    """Return (rows, cols), or raise ValueError for rows that do not line up."""
    if not matrix:
        return 0, 0
    cols = len(matrix[0])
    if cols == 0 or any(len(row) != cols for row in matrix):
        raise ValueError("rows must be non-empty and have equal lengths")
    return len(matrix), cols


def _require_int(name: str, value: object, least: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < least:
        raise ValueError(f"{name} must be an integer of at least {least}")


def rotated_clockwise(matrix: Matrix) -> Matrix:
    """Return a new matrix: the input turned 90 degrees clockwise.

    An input with m rows and n columns gives n rows and m columns. The input
    does not change. Raise ValueError for rows of different lengths or with
    no cells.
    """
    rows, cols = _shape(matrix)
    # Output row c is input column c, read from the bottom row to the top row.
    return [[matrix[r][c] for r in range(rows - 1, -1, -1)] for c in range(cols)]


def _turn_block(matrix: Matrix, top: int, left: int, size: int) -> None:
    """Turn the size x size block that starts at (top, left) clockwise."""
    for ring in range(size // 2):
        last = size - 1 - ring
        # range stops before last, because the corner at last belongs to the
        # next side and has already moved with k = ring.
        for k in range(ring, last):
            mirror = size - 1 - k
            saved = matrix[top + ring][left + k]
            matrix[top + ring][left + k] = matrix[top + mirror][left + ring]
            matrix[top + mirror][left + ring] = matrix[top + last][left + mirror]
            matrix[top + last][left + mirror] = matrix[top + k][left + last]
            matrix[top + k][left + last] = saved


def rotate_square_in_place(matrix: Matrix) -> None:
    """Turn a square matrix 90 degrees clockwise by changing it directly.

    Raise ValueError, with the matrix unchanged, if it is not square.
    """
    rows, cols = _shape(matrix)
    if rows != cols:
        raise ValueError("the matrix must be square")
    _turn_block(matrix, 0, 0, rows)


def rotate_window_in_place(matrix: Matrix, top: int, left: int, size: int) -> None:
    """Turn one size x size window 90 degrees clockwise, in the matrix itself.

    The window starts at row top and column left. Cells outside it do not
    change. Raise ValueError if the window does not fit in the matrix.
    """
    rows, cols = _shape(matrix)
    _require_int("top", top, 0)
    _require_int("left", left, 0)
    _require_int("size", size, 1)
    if top + size > rows or left + size > cols:
        raise ValueError("the window does not fit in the matrix")
    _turn_block(matrix, top, left, size)


def _check_flat(cells: list[Any], rows: int, cols: int) -> None:
    _require_int("rows", rows, 1)
    _require_int("cols", cols, 1)
    if len(cells) != rows * cols:
        raise ValueError("cells must hold rows * cols values")


def _new_index(index: int, rows: int, cols: int) -> int:
    """Return where the value at a flat index goes in a clockwise turn."""
    r, c = divmod(index, cols)
    return c * rows + (rows - 1 - r)


def _shift_cycle(cells: list[Any], start: int, rows: int, cols: int) -> None:
    """Move every value on the cycle of start to its new index."""
    carried = cells[start]
    index = _new_index(start, rows, cols)
    while index != start:
        cells[index], carried = carried, cells[index]
        index = _new_index(index, rows, cols)
    cells[start] = carried


def rotate_flat_in_place(cells: list[Any], rows: int, cols: int) -> None:
    """Turn a rows x cols matrix, stored row by row in one list, clockwise.

    Afterwards the list holds the cols x rows result, row by row. Only a
    constant number of extra variables is used. Raise ValueError if a size is
    not a positive integer or if the list has the wrong length.
    """
    _check_flat(cells, rows, cols)
    for start in range(len(cells)):
        # Each cycle is moved once, from its smallest index. Walk ahead until
        # the walk returns to start or meets a smaller index.
        index = _new_index(start, rows, cols)
        while index > start:
            index = _new_index(index, rows, cols)
        if index == start:
            _shift_cycle(cells, start, rows, cols)


def rotate_flat_fast(cells: list[Any], rows: int, cols: int) -> None:
    """Give the same result as rotate_flat_in_place, with more memory allowed."""
    _check_flat(cells, rows, cols)
    done = bytearray(len(cells))
    for start in range(len(cells)):
        if done[start]:
            continue
        _shift_cycle(cells, start, rows, cols)
        index = start
        while not done[index]:
            done[index] = 1
            index = _new_index(index, rows, cols)


def rotated_quarter_turns(matrix: Matrix, turns: int) -> Matrix:
    """Return a new matrix: the input after this many clockwise quarter turns.

    A negative number turns counter-clockwise. The input does not change.
    """
    if isinstance(turns, bool) or not isinstance(turns, int):
        raise ValueError("turns must be an integer")
    rows, cols = _shape(matrix)
    turns %= 4  # Python gives 0 to 3, also for a negative number
    if turns == 0:
        return [list(row) for row in matrix]
    if turns == 1:
        return rotated_clockwise(matrix)
    if turns == 2:
        return [row[::-1] for row in reversed(matrix)]
    return [[matrix[r][c] for r in range(rows)] for c in range(cols - 1, -1, -1)]


def reflected(matrix: Matrix, axis: str) -> Matrix:
    """Return a new matrix: the input mirrored across the named line.

    The axis is "vertical", "horizontal", "main diagonal" or "anti-diagonal".
    The input does not change. Raise ValueError for any other axis.
    """
    rows, cols = _shape(matrix)
    if axis == "vertical":
        return [row[::-1] for row in matrix]
    if axis == "horizontal":
        return [list(row) for row in reversed(matrix)]
    if axis == "main diagonal":
        return [[matrix[r][c] for r in range(rows)] for c in range(cols)]
    if axis == "anti-diagonal":
        return [
            [matrix[r][c] for r in range(rows - 1, -1, -1)]
            for c in range(cols - 1, -1, -1)
        ]
    raise ValueError(f"unknown axis: {axis!r}")

"""w074: copy a rectangular block inside a 2-D array with constant extra memory."""

from __future__ import annotations

from typing import Any

Matrix = list[list[Any]]


def _check_ints(*values: int) -> None:
    """Raise ValueError unless every value is an integer. bool is not accepted."""
    for value in values:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"expected an integer, got {value!r}")


def _shape(matrix: Matrix) -> tuple[int, int]:
    """Return (rows, cols). Raise ValueError when rows differ in length."""
    rows = len(matrix)
    cols = len(matrix[0]) if rows else 0
    if any(len(row) != cols for row in matrix):
        raise ValueError("every row must have the same length")
    return rows, cols


def _check_blocks(rows: int, cols: int, r0: int, c0: int, height: int, width: int,
                  dr: int, dc: int) -> None:
    """Raise ValueError unless both blocks lie fully inside a rows by cols array."""
    _check_ints(r0, c0, height, width, dr, dc)
    if height < 0 or width < 0:
        raise ValueError("height and width must not be negative")
    for top, left in ((r0, c0), (dr, dc)):
        # A negative index would silently count from the end of a Python list.
        if top < 0 or left < 0 or top + height > rows or left + width > cols:
            raise ValueError(f"the block at ({top}, {left}) is not inside the array")


def _copy(matrix: Matrix, r0: int, c0: int, height: int, width: int,
          dr: int, dc: int) -> None:
    """Copy the block cell by cell. Both blocks must be inside the matrix."""
    rows, cols = range(height), range(width)
    if (dr, dc) > (r0, c0):  # the target comes later in reading order
        rows, cols = rows[::-1], cols[::-1]  # so start at the last cell
    for i in rows:
        source, target = matrix[r0 + i], matrix[dr + i]
        for j in cols:
            target[dc + j] = source[c0 + j]


def copy_block(matrix: Matrix, r0: int, c0: int, height: int, width: int,
               dr: int, dc: int) -> None:
    """Copy the block at (r0, c0) so that its top left cell lands on (dr, dc).

    Edit matrix in place and return None. The target holds the values that the
    source held before the call. Raise ValueError, with matrix unchanged, when
    rows differ in length, a size is negative, or a block is not fully inside.
    """
    rows, cols = _shape(matrix)
    _check_blocks(rows, cols, r0, c0, height, width, dr, dc)
    _copy(matrix, r0, c0, height, width, dr, dc)


def copy_range(values: list[Any], start: int, length: int, target: int) -> None:
    """Variant 1: copy values[start:start + length] so that it begins at target.

    Edit values in place and return None. Raise ValueError, with values
    unchanged, when length is negative or a range is not fully inside.
    """
    _check_blocks(1, len(values), 0, start, 1, length, 0, target)
    order = range(length)
    if target > start:
        order = order[::-1]
    for i in order:
        values[target + i] = values[start + i]


def copy_block_clipped(matrix: Matrix, r0: int, c0: int, height: int, width: int,
                       dr: int, dc: int) -> None:
    """Variant 2: either block may lie partly or fully outside the matrix.

    Edit matrix in place and return None. Copy exactly the cells whose old and
    new positions both exist. Raise ValueError, with matrix unchanged, when rows
    differ in length or a size is negative.
    """
    rows, cols = _shape(matrix)
    _check_ints(r0, c0, height, width, dr, dc)
    if height < 0 or width < 0:
        raise ValueError("height and width must not be negative")
    # Row i of the block is usable when r0 + i and dr + i are both valid rows.
    first_row, last_row = max(0, -r0, -dr), min(height, rows - r0, rows - dr)
    first_col, last_col = max(0, -c0, -dc), min(width, cols - c0, cols - dc)
    if first_row < last_row and first_col < last_col:
        _copy(matrix, r0 + first_row, c0 + first_col, last_row - first_row,
              last_col - first_col, dr + first_row, dc + first_col)


def copy_block_flat(cells: list[Any], cols: int, r0: int, c0: int, height: int,
                    width: int, dr: int, dc: int) -> None:
    """Variant 3: the array is one flat list, and cell (r, c) is at r * cols + c.

    Edit cells in place and return None. Raise ValueError, with cells unchanged,
    when cols is below 1 or does not divide the length, and as copy_block does.
    """
    _check_ints(cols)
    if cols < 1 or len(cells) % cols:
        raise ValueError("cols must be positive and divide the number of cells")
    _check_blocks(len(cells) // cols, cols, r0, c0, height, width, dr, dc)
    start = r0 * cols + c0
    offset = (dr - r0) * cols + (dc - c0)  # the same for every cell
    rows, columns = range(height), range(width)
    if offset > 0:
        rows, columns = rows[::-1], columns[::-1]
    for i in rows:
        row_start = start + i * cols
        for j in columns:
            cells[row_start + j + offset] = cells[row_start + j]


def move_block(matrix: Matrix, r0: int, c0: int, height: int, width: int,
               dr: int, dc: int, fill: Any = 0) -> None:
    """Variant 4: copy the block, then write fill into the old cells it left.

    Edit matrix in place and return None. An old cell that the new block covers
    keeps the new value. Raise ValueError as copy_block does.
    """
    copy_block(matrix, r0, c0, height, width, dr, dc)
    for r in range(r0, r0 + height):
        row_is_shared = dr <= r < dr + height
        for c in range(c0, c0 + width):
            if not (row_is_shared and dc <= c < dc + width):
                matrix[r][c] = fill


def move_block_keep_all(matrix: Matrix, r0: int, c0: int, height: int, width: int,
                        dr: int, dc: int) -> None:
    """Variant 5: move the block and keep every value that it would overwrite.

    Edit matrix in place and return None. Let d be the move. An old cell p that
    the new block does not cover receives the original value of the first cell
    among p + d, p + 2d, ... that is outside the old block. Raise ValueError as
    copy_block does.
    """
    rows, cols = _shape(matrix)
    _check_blocks(rows, cols, r0, c0, height, width, dr, dc)
    d_row, d_col = dr - r0, dc - c0
    for r in range(r0, r0 + height):
        for c in range(c0, c0 + width):
            if dr <= r < dr + height and dc <= c < dc + width:
                continue  # the walk from another cell passes through here
            carried = matrix[r][c]
            i, j = r, c
            while r0 <= i < r0 + height and c0 <= j < c0 + width:
                i, j = i + d_row, j + d_col
                carried, matrix[i][j] = matrix[i][j], carried
            matrix[r][c] = carried

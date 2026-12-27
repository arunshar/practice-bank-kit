"""s052: move a rectangular block of a matrix to a new position, in place."""

from typing import Any, List, Tuple

Matrix = List[List[Any]]


def _shape(matrix: Matrix) -> Tuple[int, int]:
    """Return (rows, cols), and reject rows of different lengths."""
    rows = len(matrix)
    cols = len(matrix[0]) if rows else 0
    if any(len(row) != cols for row in matrix):
        raise ValueError("every row must have the same length")
    return rows, cols


def _check_inside(rows: int, cols: int, top: int, left: int,
                  height: int, width: int, name: str) -> None:
    """Reject a rectangle that is not fully inside a rows by cols matrix."""
    if height < 0 or width < 0:
        raise ValueError("height and width must not be negative")
    # A negative index would silently count from the end of a Python list.
    if top < 0 or left < 0 or top + height > rows or left + width > cols:
        raise ValueError(f"the {name} block is not inside the matrix")


def _shift(matrix: Matrix, top: int, left: int, height: int, width: int,
           d_row: int, d_col: int) -> None:
    """Copy each cell of the block by (d_row, d_col) without a buffer.

    The scan starts on the side that the block moves toward. A cell is
    therefore read before any other cell is written on top of it.
    """
    row_order = range(top, top + height)
    col_order = range(left, left + width)
    if d_row > 0:
        row_order = row_order[::-1]
    if d_col > 0:
        col_order = col_order[::-1]
    for r in row_order:
        source, target = matrix[r], matrix[r + d_row]
        for c in col_order:
            target[c + d_col] = source[c]


def _fill_vacated(matrix: Matrix, top: int, left: int, height: int,
                  width: int, new_top: int, new_left: int, fill: Any) -> None:
    """Write fill into the old cells that the new rectangle does not cover."""
    for r in range(top, top + height):
        row_is_shared = new_top <= r < new_top + height
        for c in range(left, left + width):
            if not (row_is_shared and new_left <= c < new_left + width):
                matrix[r][c] = fill


def move_block(matrix: Matrix, top: int, left: int, height: int, width: int,
               new_top: int, new_left: int, fill: Any = 0) -> None:
    """Move a block so that its top left cell lands on (new_top, new_left).

    Edit matrix in place and return None. Old cells that the moved block does
    not cover become fill. Raise ValueError, with matrix unchanged, when rows
    differ in length, a size is negative, or either block is not fully inside.
    """
    rows, cols = _shape(matrix)
    _check_inside(rows, cols, top, left, height, width, "source")
    _check_inside(rows, cols, new_top, new_left, height, width, "target")
    _shift(matrix, top, left, height, width, new_top - top, new_left - left)
    _fill_vacated(matrix, top, left, height, width, new_top, new_left, fill)


def copy_block(matrix: Matrix, top: int, left: int, height: int, width: int,
               new_top: int, new_left: int) -> None:
    """Copy a block so that its top left cell lands on (new_top, new_left).

    Edit matrix in place and return None. Old cells that the copy does not
    cover keep their values. Raise ValueError as move_block does.
    """
    rows, cols = _shape(matrix)
    _check_inside(rows, cols, top, left, height, width, "source")
    _check_inside(rows, cols, new_top, new_left, height, width, "target")
    _shift(matrix, top, left, height, width, new_top - top, new_left - left)


def move_block_clipped(matrix: Matrix, top: int, left: int, height: int,
                       width: int, new_top: int, new_left: int,
                       fill: Any = 0) -> None:
    """Move a block whose target may lie partly or fully outside the matrix.

    Edit matrix in place and return None. Values that land outside are lost.
    Old cells that the moved block does not cover become fill. Raise
    ValueError, with matrix unchanged, when rows differ in length, a size is
    negative, or the source block is not fully inside.
    """
    rows, cols = _shape(matrix)
    _check_inside(rows, cols, top, left, height, width, "source")
    d_row, d_col = new_top - top, new_left - left
    # Keep only the source cells whose destination exists.
    first_row = max(top, -d_row)
    last_row = min(top + height, rows - d_row)
    first_col = max(left, -d_col)
    last_col = min(left + width, cols - d_col)
    if first_row < last_row and first_col < last_col:
        _shift(matrix, first_row, first_col, last_row - first_row,
               last_col - first_col, d_row, d_col)
    _fill_vacated(matrix, top, left, height, width, new_top, new_left, fill)


def move_block_keep_all(matrix: Matrix, top: int, left: int, height: int,
                        width: int, new_top: int, new_left: int) -> None:
    """Move a block and keep every value that it would overwrite.

    Edit matrix in place and return None. Let d be the move. An old cell p
    that the moved block does not cover receives the original value of the
    first cell among p + d, p + 2d, ... that is outside the old block. Raise
    ValueError as move_block does.
    """
    rows, cols = _shape(matrix)
    _check_inside(rows, cols, top, left, height, width, "source")
    _check_inside(rows, cols, new_top, new_left, height, width, "target")
    d_row, d_col = new_top - top, new_left - left
    for r in range(top, top + height):
        for c in range(left, left + width):
            if (new_top <= r < new_top + height
                    and new_left <= c < new_left + width):
                continue  # Another chain passes through this cell.
            carried = matrix[r][c]
            i, j = r, c
            while top <= i < top + height and left <= j < left + width:
                i, j = i + d_row, j + d_col
                carried, matrix[i][j] = matrix[i][j], carried
            matrix[r][c] = carried  # The displaced value closes the cycle.

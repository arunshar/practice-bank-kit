"""u051: rotate an image by 90 degrees, plus the variants from question.md."""

import math
from typing import Any, Callable, Iterator

Matrix = list[list[Any]]
ReadPiece = Callable[[int, int, int, int], Matrix]

# Rounding noise below this size is removed from computed pixel positions.
_NOISE = 1e-9


def _check_square(matrix: Matrix) -> int:
    """Return the side length, or raise ValueError before anything changes."""
    size = len(matrix)
    for row in matrix:
        if len(row) != size:
            raise ValueError("the matrix must be square")
    return size


def _transpose(matrix: Matrix, size: int) -> None:
    """Swap each pair of cells that mirror each other across the main diagonal."""
    for r in range(size):
        # Starting at r + 1 visits each pair once. Starting at 0 would swap
        # every pair twice and leave the matrix as it was.
        for c in range(r + 1, size):
            matrix[r][c], matrix[c][r] = matrix[c][r], matrix[r][c]


def rotate_clockwise(matrix: Matrix) -> None:
    """Turn the square matrix 90 degrees clockwise by changing it directly.

    Return None. Every row list object keeps its position in the matrix.
    Raise ValueError, with the matrix unchanged, if it is not square.
    """
    size = _check_square(matrix)
    _transpose(matrix, size)   # (r, c) -> (c, r)
    for row in matrix:         # (c, r) -> (c, size - 1 - r)
        row.reverse()


def rotate_clockwise_single_write(matrix: Matrix) -> None:
    """Turn the square matrix 90 degrees clockwise by changing it directly.

    Return None. Assign to each cell at most once. Every row list object
    keeps its position in the matrix.
    Raise ValueError, with the matrix unchanged, if it is not square.
    """
    size = _check_square(matrix)
    last = size - 1
    for r in range(size // 2):         # one ring at a time, from the outside in
        # Stop before the ring's last corner: the group at c = r moves it.
        for c in range(r, last - r):
            saved = matrix[r][c]
            matrix[r][c] = matrix[last - c][r]
            matrix[last - c][r] = matrix[last - r][last - c]
            matrix[last - r][last - c] = matrix[c][last - r]
            matrix[c][last - r] = saved


def rotate_counterclockwise(matrix: Matrix) -> None:
    """Turn the square matrix 90 degrees counter-clockwise by changing it directly.

    Return None. Every row list object keeps its position in the matrix.
    Raise ValueError, with the matrix unchanged, if it is not square.
    """
    size = _check_square(matrix)
    for row in matrix:         # (r, c) -> (r, size - 1 - c)
        row.reverse()
    _transpose(matrix, size)   # (r, size - 1 - c) -> (size - 1 - c, r)


def rotated_rectangle(matrix: Matrix) -> Matrix:
    """Return a new matrix: the m x n input turned 90 degrees clockwise.

    The result has n rows and m columns, and the input does not change.
    Return [] for []. Raise ValueError for rows of different lengths or for
    rows with no cells.
    """
    if not matrix:
        return []
    rows, cols = len(matrix), len(matrix[0])
    if cols == 0 or any(len(row) != cols for row in matrix):
        raise ValueError("rows must be non-empty and have equal lengths")
    # Output row c is input column c, read from the bottom row to the top row.
    return [[matrix[r][c] for r in range(rows - 1, -1, -1)] for c in range(cols)]


def _check_number(value: Any, name: str) -> None:
    """Raise ValueError unless value is a finite number that fits in a float."""
    try:
        valid = (isinstance(value, (int, float)) and not isinstance(value, bool)
                 and math.isfinite(value))
    except OverflowError:  # an integer such as 10**400 has no float form
        valid = False
    if not valid:
        raise ValueError(f"{name} must be a finite number")


def _remove_noise(position: float) -> float:
    """Move a position onto the nearest whole number when it is almost there."""
    nearest = round(position)
    return float(nearest) if abs(position - nearest) < _NOISE else position


def rotate_by_angle(
    matrix: list[list[float]],
    angle: float,
    background: float = 0.0,
    expand: bool = False,
) -> list[list[float]]:
    """Return a new square matrix: the input turned clockwise about its center.

    The angle is in radians, and a negative angle turns counter-clockwise.
    Cells whose original position falls outside the image get `background`.
    With expand=False the result has the size of the input. With expand=True
    it is large enough to hold the whole turned image. The input does not
    change. question.md gives the exact rules for values and sizes.
    Raise ValueError if the matrix is not square, or if a cell, the angle or
    the background is not a finite number.
    """
    size = _check_square(matrix)
    _check_number(angle, "angle")
    _check_number(background, "background")
    for row in matrix:
        for value in row:
            _check_number(value, "every cell")
    if size == 0:
        return []

    cos_a, sin_a = math.cos(angle), math.sin(angle)
    out_size = size
    if expand:
        # Remove noise before ceil, or a quarter turn could grow by one cell.
        out_size = math.ceil(_remove_noise(size * (abs(cos_a) + abs(sin_a))))

    source_center = (size - 1) / 2
    out_center = (out_size - 1) / 2
    last = size - 1
    result = [[float(background)] * out_size for _ in range(out_size)]

    # Visit every output cell and look up where it came from. No cell is missed.
    for r in range(out_size):
        for c in range(out_size):
            dx, dy = c - out_center, r - out_center
            # x grows to the right and y grows downward, so this undoes a
            # clockwise turn by `angle`.
            x = _remove_noise(cos_a * dx + sin_a * dy + source_center)
            y = _remove_noise(-sin_a * dx + cos_a * dy + source_center)
            if not (0 <= x <= last and 0 <= y <= last):
                continue
            x0, y0 = math.floor(x), math.floor(y)
            # On the last column or row the second neighbor has weight 0.
            x1, y1 = min(x0 + 1, last), min(y0 + 1, last)
            wx, wy = x - x0, y - y0
            top = matrix[y0][x0] * (1 - wx) + matrix[y0][x1] * wx
            bottom = matrix[y1][x0] * (1 - wx) + matrix[y1][x1] * wx
            result[r][c] = top * (1 - wy) + bottom * wy
    return result


def rotate_in_pieces(
    read_piece: ReadPiece, rows: int, cols: int, piece_size: int
) -> Iterator[tuple[int, int, Matrix]]:
    """Return an iterator over pieces of a rows x cols image turned clockwise.

    read_piece(top, left, height, width) returns that rectangle of the input.
    No request is taller or wider than piece_size, and each input cell is
    requested once. Each result (top, left, piece) gives a rectangle of the
    cols x rows output and the position of its first cell. The pieces cover
    every output cell once, in any order. A piece is read only when the
    iterator needs it.
    Raise ValueError at the call if a size is not a positive integer, and
    during iteration if read_piece returns a rectangle of the wrong shape.
    """
    for value in (rows, cols, piece_size):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError("rows, cols and piece_size must be positive integers")
    # The generator is separate so that the checks above run at the call.
    return _pieces(read_piece, rows, cols, piece_size)


def _pieces(
    read_piece: ReadPiece, rows: int, cols: int, piece_size: int
) -> Iterator[tuple[int, int, Matrix]]:
    for top in range(0, rows, piece_size):
        height = min(piece_size, rows - top)
        for left in range(0, cols, piece_size):
            width = min(piece_size, cols - left)
            piece = read_piece(top, left, height, width)
            if len(piece) != height or any(len(row) != width for row in piece):
                raise ValueError("read_piece returned the wrong shape")
            # The bottom row of the piece becomes its first output column.
            yield left, rows - (top + height), rotated_rectangle(piece)

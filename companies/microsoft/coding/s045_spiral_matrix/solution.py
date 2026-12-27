"""s045: read a matrix in spiral order, and fill a matrix in spiral order."""

from typing import Iterator, List, Sequence, Tuple, TypeVar

T = TypeVar("T")
Cell = Tuple[int, int]


def _shape(matrix: Sequence[Sequence[T]]) -> Tuple[int, int]:
    """Return (rows, columns), and reject rows with different lengths."""
    if not matrix:
        return 0, 0
    columns = len(matrix[0])
    for row in matrix:
        if len(row) != columns:
            raise ValueError("all rows must have the same length")
    return len(matrix), columns


def spiral_order(matrix: Sequence[Sequence[T]]) -> List[T]:
    """Return all values in clockwise order, starting right from the top-left.

    Raise ValueError when the rows have different lengths.
    """
    # Invariant at the top of the loop: the unread cells are exactly the block
    # of rows top..bottom and columns left..right.
    rows, columns = _shape(matrix)
    top, bottom = 0, rows - 1
    left, right = 0, columns - 1
    result: List[T] = []
    while top <= bottom and left <= right:
        for column in range(left, right + 1):
            result.append(matrix[top][column])
        top += 1
        for row in range(top, bottom + 1):
            result.append(matrix[row][right])
        right -= 1
        # The two sides above may have used the last row or the last column,
        # so check again before reading the bottom and the left side.
        if top <= bottom:
            for column in range(right, left - 1, -1):
                result.append(matrix[bottom][column])
            bottom -= 1
        if left <= right:
            for row in range(bottom, top - 1, -1):
                result.append(matrix[row][left])
            left += 1
    return result


def spiral_order_counterclockwise(matrix: Sequence[Sequence[T]]) -> List[T]:
    """Follow-up 1: return all values counterclockwise, starting down from the top-left.

    Raise ValueError when the rows have different lengths.
    """
    rows, columns = _shape(matrix)
    top, bottom = 0, rows - 1
    left, right = 0, columns - 1
    result: List[T] = []
    while top <= bottom and left <= right:
        for row in range(top, bottom + 1):
            result.append(matrix[row][left])
        left += 1
        for column in range(left, right + 1):
            result.append(matrix[bottom][column])
        bottom -= 1
        # The order of the sides changed, so the two checks swap places too.
        if left <= right:
            for row in range(bottom, top - 1, -1):
                result.append(matrix[row][right])
            right -= 1
        if top <= bottom:
            for column in range(right, left - 1, -1):
                result.append(matrix[top][column])
            top += 1
    return result


def spiral_fill(n: int) -> List[List[int]]:
    """Follow-up 2: return an n x n matrix holding 1 to n * n in clockwise order.

    Return [] for n = 0, and raise ValueError for a negative n.
    """
    if n < 0:
        raise ValueError("n must not be negative")
    matrix = [[0] * n for _ in range(n)]
    top, bottom = 0, n - 1
    left, right = 0, n - 1
    value = 1
    while top <= bottom and left <= right:
        for column in range(left, right + 1):
            matrix[top][column] = value
            value += 1
        top += 1
        for row in range(top, bottom + 1):
            matrix[row][right] = value
            value += 1
        right -= 1
        # A square block does not need these two checks, but a rectangle does.
        # Keeping them makes the loop the same as in spiral_order.
        if top <= bottom:
            for column in range(right, left - 1, -1):
                matrix[bottom][column] = value
                value += 1
            bottom -= 1
        if left <= right:
            for row in range(bottom, top - 1, -1):
                matrix[row][left] = value
                value += 1
            left += 1
    return matrix


def spiral_order_from_top_right(matrix: Sequence[Sequence[T]]) -> List[T]:
    """Variant 1: return all values counterclockwise, starting left from the top-right.

    Raise ValueError when the rows have different lengths.
    """
    # This is the clockwise walk seen in a mirror, so only the column flips.
    rows, columns = _shape(matrix)
    return [matrix[row][columns - 1 - column]
            for row, column in spiral_positions(rows, columns)]


def spiral_positions(rows: int, columns: int) -> Iterator[Cell]:
    """Variant 2: yield the (row, column) pairs of the clockwise walk one at a time.

    Raise ValueError at the call when a dimension is negative.
    """
    # A generator body would delay the error until the first value is requested,
    # so this plain function checks first and then returns the generator.
    if rows < 0 or columns < 0:
        raise ValueError("dimensions must not be negative")
    return _walk(rows, columns)


def _walk(rows: int, columns: int) -> Iterator[Cell]:
    if rows == 0 or columns == 0:
        return
    # The straight legs have lengths n, m-1, n-1, m-2, n-2, and so on. The
    # next leg has length zero exactly when no unread cell is left.
    leg, other_leg = columns, rows - 1
    row, column = 0, -1  # One step before the first cell.
    row_step, column_step = 0, 1
    while leg > 0:
        for _ in range(leg):
            row += row_step
            column += column_step
            yield row, column
        leg, other_leg = other_leg, leg - 1
        # A clockwise quarter turn maps (0,1) -> (1,0) -> (0,-1) -> (-1,0).
        row_step, column_step = column_step, -row_step


def matrix_from_spiral(values: Sequence[T], rows: int, columns: int) -> List[List[T]]:
    """Variant 3: return the rows x columns matrix whose clockwise list is `values`.

    Raise ValueError for a negative dimension or a wrong number of values.
    """
    cells = spiral_positions(rows, columns)
    if len(values) != rows * columns:
        raise ValueError("the number of values must equal rows * columns")
    if columns == 0:
        return [[] for _ in range(rows)]
    # Every slot is overwritten below, so the first value is only a filler.
    matrix = [[values[0]] * columns for _ in range(rows)]
    for value, (row, column) in zip(values, cells):
        matrix[row][column] = value
    return matrix

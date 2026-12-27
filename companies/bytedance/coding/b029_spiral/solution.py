"""b029: read a matrix in clockwise spiral order.

The main answer is spiral_order. It uses four boundaries, O(1) extra space
besides the output, and it never writes to the input. The other functions are
the first draft with a visited array and the practice variants.
"""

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


def _check_dimensions(rows: int, columns: int) -> None:
    if rows < 0 or columns < 0:
        raise ValueError("dimensions must not be negative")


def spiral_order_visited(matrix: Sequence[Sequence[T]]) -> List[T]:
    """First draft: walk, and turn right at a wall or at a visited cell.

    Time O(m * n), extra space O(m * n). The loop is iterative, because a
    recursive walk would need a call depth of m * n.
    """
    rows, columns = _shape(matrix)
    visited = [[False] * columns for _ in range(rows)]
    result: List[T] = []
    row, column = 0, 0
    row_step, column_step = 0, 1
    for _ in range(rows * columns):
        result.append(matrix[row][column])
        visited[row][column] = True
        next_row, next_column = row + row_step, column + column_step
        inside = 0 <= next_row < rows and 0 <= next_column < columns
        if not inside or visited[next_row][next_column]:
            # A clockwise quarter turn maps (0,1) -> (1,0) -> (0,-1) -> (-1,0).
            row_step, column_step = column_step, -row_step
            next_row, next_column = row + row_step, column + column_step
        row, column = next_row, next_column
    return result


def spiral_order(matrix: Sequence[Sequence[T]]) -> List[T]:
    """Main answer: four boundaries. Time O(m * n), extra space O(1).

    Invariant at the top of the loop: the unread cells are exactly the block
    of rows top..bottom and columns left..right.
    """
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


def spiral_order_layers(matrix: Sequence[Sequence[T]]) -> List[T]:
    """Variant 1: one offset per ring. Time O(m * n), extra space O(1)."""
    rows, columns = _shape(matrix)
    result: List[T] = []
    for offset in range((min(rows, columns) + 1) // 2):
        last_row = rows - 1 - offset
        last_column = columns - 1 - offset
        if offset == last_row:  # The ring is a single row.
            for column in range(offset, last_column + 1):
                result.append(matrix[offset][column])
        elif offset == last_column:  # The ring is a single column.
            for row in range(offset, last_row + 1):
                result.append(matrix[row][offset])
        else:
            # Each side stops one cell early, so each corner is read once.
            for column in range(offset, last_column):
                result.append(matrix[offset][column])
            for row in range(offset, last_row):
                result.append(matrix[row][last_column])
            for column in range(last_column, offset, -1):
                result.append(matrix[last_row][column])
            for row in range(last_row, offset, -1):
                result.append(matrix[row][offset])
    return result


def spiral_positions(rows: int, columns: int) -> Iterator[Cell]:
    """Variant 2: yield the cells of the walk lazily, with O(1) memory.

    This wrapper checks the arguments at the call. A generator body would
    delay the error until the first value is requested.
    """
    _check_dimensions(rows, columns)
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
        row_step, column_step = column_step, -row_step


def _cells_before_layer(rows: int, columns: int, layer: int) -> int:
    """Count the cells in the rings outside the ring number `layer`."""
    return rows * columns - (rows - 2 * layer) * (columns - 2 * layer)


def spiral_position_at(rows: int, columns: int, k: int) -> Cell:
    """Variant 3: the cell at 0-based spiral index k.

    Time O(log min(m, n)), extra space O(1).
    """
    _check_dimensions(rows, columns)
    if not 0 <= k < rows * columns:
        raise ValueError("k is outside the matrix")
    # Binary search for the last ring that starts at or before index k.
    low, high = 0, (min(rows, columns) + 1) // 2 - 1
    while low < high:
        middle = (low + high + 1) // 2
        if _cells_before_layer(rows, columns, middle) <= k:
            low = middle
        else:
            high = middle - 1
    layer = low
    step = k - _cells_before_layer(rows, columns, layer)
    height, width = rows - 2 * layer, columns - 2 * layer
    last_row, last_column = rows - 1 - layer, columns - 1 - layer
    if step < width:
        return layer, layer + step
    step -= width
    if step < height - 1:
        return layer + 1 + step, last_column
    step -= height - 1
    if step < width - 1:
        return last_row, last_column - 1 - step
    step -= width - 1
    return last_row - 1 - step, layer


def spiral_index_of(rows: int, columns: int, row: int, column: int) -> int:
    """Variant 3, reverse task: the 0-based spiral index of a cell, in O(1)."""
    _check_dimensions(rows, columns)
    if not (0 <= row < rows and 0 <= column < columns):
        raise ValueError("the cell is outside the matrix")
    layer = min(row, column, rows - 1 - row, columns - 1 - column)
    height, width = rows - 2 * layer, columns - 2 * layer
    start = _cells_before_layer(rows, columns, layer)
    if row == layer:  # Top side.
        return start + column - layer
    if column == columns - 1 - layer:  # Right side.
        return start + (width - 1) + (row - layer)
    if row == rows - 1 - layer:  # Bottom side.
        return start + (width - 1) + (height - 1) + (columns - 1 - layer - column)
    # Left side.
    return start + 2 * (width - 1) + (height - 1) + (rows - 1 - layer - row)


def spiral_order_counterclockwise(matrix: Sequence[Sequence[T]]) -> List[T]:
    """Variant 4: go down the left column first, then right, up and left.

    This is the clockwise walk of the transposed matrix, so swap the two
    dimensions and swap each pair. The matrix itself is not transposed.
    """
    rows, columns = _shape(matrix)
    return [matrix[row][column] for column, row in spiral_positions(columns, rows)]


def matrix_from_spiral(values: Sequence[T], rows: int, columns: int) -> List[List[T]]:
    """Variant 4: rebuild the matrix whose clockwise spiral list is `values`."""
    _check_dimensions(rows, columns)
    if len(values) != rows * columns:
        raise ValueError("the number of values must equal rows * columns")
    if columns == 0:
        return [[] for _ in range(rows)]
    # Every slot is overwritten below, so the first value is only a filler.
    matrix = [[values[0]] * columns for _ in range(rows)]
    for value, (row, column) in zip(values, spiral_positions(rows, columns)):
        matrix[row][column] = value
    return matrix

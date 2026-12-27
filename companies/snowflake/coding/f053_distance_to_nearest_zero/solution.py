"""f053: distance from every cell of a 0/1 matrix to its nearest zero."""

from collections import deque
from typing import Deque, List, Optional, Sequence, Tuple

WALL = -1

Matrix = List[List[int]]
Cell = Tuple[int, int]

_SIDES: Tuple[Cell, ...] = ((-1, 0), (0, -1), (0, 1), (1, 0))
_ALL_EIGHT: Tuple[Cell, ...] = _SIDES + ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _check(mat: Matrix, allowed: Tuple[int, ...] = (0, 1)) -> None:
    """Raise ValueError unless mat is rectangular and holds allowed values."""
    for row in mat:
        if len(row) != len(mat[0]):
            raise ValueError("all rows must have the same length")
        for value in row:
            # type() is used because False == 0 would pass as a zero.
            if type(value) is not int or value not in allowed:
                raise ValueError(f"unexpected cell value: {value!r}")


def _zeros(mat: Matrix) -> List[Cell]:
    """Return the zeros from top to bottom, and left to right in a row."""
    return [
        (r, c)
        for r, row in enumerate(mat)
        for c, value in enumerate(row)
        if value == 0
    ]


def _required_zeros(mat: Matrix) -> List[Cell]:
    """Return the zeros. Raise ValueError if there are cells but no zero."""
    zeros = _zeros(mat)
    if not zeros and mat and mat[0]:
        raise ValueError("the matrix must hold at least one zero")
    return zeros


def _spread(
    mat: Matrix, zeros: List[Cell], moves: Sequence[Cell]
) -> List[List[Optional[int]]]:
    """Breadth-first search from all zeros at once. Walls are not entered."""
    dist: List[List[Optional[int]]] = [[None] * len(row) for row in mat]
    for r, c in zeros:
        dist[r][c] = 0
    queue: Deque[Tuple[int, int, int]] = deque((r, c, 0) for r, c in zeros)
    while queue:
        row, col, steps = queue.popleft()
        for dr, dc in moves:
            r, c = row + dr, col + dc
            if not (0 <= r < len(mat) and 0 <= c < len(mat[0])):
                continue
            # None means "not reached yet". The first visit is the shortest.
            if dist[r][c] is None and mat[r][c] != WALL:
                dist[r][c] = steps + 1
                queue.append((r, c, steps + 1))
    return dist


def nearest_zero_distances(mat: Matrix) -> Matrix:
    """Return a new matrix with the number of steps to the nearest zero.

    A step goes up, down, left or right. The input does not change.
    Raise ValueError when mat is not a valid 0/1 matrix or when it has cells
    but no zero.
    """
    _check(mat)
    return _spread(mat, _required_zeros(mat), _SIDES)  # type: ignore


def overwrite_with_distances(mat: Matrix) -> None:
    """Replace each value of mat with its number of steps to the nearest zero.

    A step goes up, down, left or right. Return None.
    Raise ValueError, and change nothing, when mat is not a valid 0/1 matrix
    or when it has cells but no zero.
    """
    _check(mat)
    if not mat or not mat[0]:
        return
    if not any(value == 0 for row in mat for value in row):
        raise ValueError("the matrix must hold at least one zero")
    rows, cols = len(mat), len(mat[0])
    far = rows + cols  # larger than every real distance

    # Pass 1: paths that arrive from above or from the left.
    for r in range(rows):
        for c in range(cols):
            if mat[r][c] != 0:
                above = mat[r - 1][c] if r > 0 else far
                left = mat[r][c - 1] if c > 0 else far
                mat[r][c] = min(above, left, far) + 1

    # Pass 2: paths that arrive from below or from the right.
    for r in range(rows - 1, -1, -1):
        for c in range(cols - 1, -1, -1):
            below = mat[r + 1][c] if r + 1 < rows else far
            right = mat[r][c + 1] if c + 1 < cols else far
            mat[r][c] = min(mat[r][c], below + 1, right + 1)


def nearest_zero_positions(mat: Matrix) -> List[List[Cell]]:
    """Return a new matrix with the (row, col) of the nearest zero per cell.

    A step goes up, down, left or right. A zero names itself. On a tie, the
    zero with the smaller row, then the smaller column, is chosen. The input
    does not change. Raise ValueError when mat is not a valid 0/1 matrix or
    when it has cells but no zero.
    """
    _check(mat)
    zeros = _required_zeros(mat)
    owner: List[List[Optional[Cell]]] = [[None] * len(row) for row in mat]
    for r, c in zeros:
        owner[r][c] = (r, c)
    # The zeros enter in (row, col) order, and this order settles the ties.
    queue = deque(zeros)
    while queue:
        row, col = queue.popleft()
        for dr, dc in _SIDES:
            r, c = row + dr, col + dc
            if 0 <= r < len(mat) and 0 <= c < len(mat[0]):
                if owner[r][c] is None:
                    owner[r][c] = owner[row][col]
                    queue.append((r, c))
    return owner  # type: ignore


def nearest_zero_distances_diagonal(mat: Matrix) -> Matrix:
    """Return a new matrix with the number of steps to the nearest zero.

    A step goes to any of the eight cells around a cell. The input does not
    change. Raise ValueError when mat is not a valid 0/1 matrix or when it
    has cells but no zero.
    """
    _check(mat)
    return _spread(mat, _required_zeros(mat), _ALL_EIGHT)  # type: ignore


def nearest_zero_distances_with_walls(
    mat: Matrix,
) -> List[List[Optional[int]]]:
    """Return a new matrix with the number of steps to the nearest zero.

    A step goes up, down, left or right, and never into a WALL cell. Walls
    stay WALL. A cell that cannot reach a zero holds None. The input does not
    change. Raise ValueError when the rows differ in length or when a value
    is not 0, 1 or WALL.
    """
    _check(mat, (0, 1, WALL))
    dist = _spread(mat, _zeros(mat), _SIDES)
    for r, row in enumerate(mat):
        for c, value in enumerate(row):
            if value == WALL:
                dist[r][c] = WALL
    return dist


def add_zero(distances: Matrix, row: int, col: int) -> int:
    """Turn one cell into a zero and correct the distances in place.

    distances must be a correct result for a matrix without walls. Return the
    number of cells whose value changed, including the new zero. Return 0
    when the cell already has the distance 0. Raise ValueError when the cell
    lies outside the matrix.
    """
    if not (0 <= row < len(distances) and 0 <= col < len(distances[row])):
        raise ValueError("the cell lies outside the matrix")
    if distances[row][col] == 0:
        return 0
    distances[row][col] = 0
    changed = 1
    queue = deque([(row, col)])
    while queue:
        at_row, at_col = queue.popleft()
        steps = distances[at_row][at_col] + 1
        for dr, dc in _SIDES:
            r, c = at_row + dr, at_col + dc
            if 0 <= r < len(distances) and 0 <= c < len(distances[0]):
                # Continue only through cells that really improve.
                if distances[r][c] > steps:
                    distances[r][c] = steps
                    changed += 1
                    queue.append((r, c))
    return changed

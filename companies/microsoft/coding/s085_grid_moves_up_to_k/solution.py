"""s085: Fewest moves in a grid when one move covers up to k cells.

Coordinates in every public function are 1-indexed (row, column) pairs.
"""

from __future__ import annotations

from collections import deque
from typing import List, Optional, Sequence, Tuple

Cell = Tuple[int, int]

FREE = "."
OBSTACLE = "#"

# Labels below zero mark positions that never receive a move count.
_WALL = -1
_BORDER = -2


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate(grid: Sequence[str], k: int, start: Cell, target: Cell) -> None:
    """Raise ValueError unless all four arguments follow the problem rules."""
    if not grid or not grid[0]:
        raise ValueError("grid must have at least one row and one column")
    cols = len(grid[0])
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        if any(ch != FREE and ch != OBSTACLE for ch in row):
            raise ValueError("cells must be '.' or '#'")
    if not _is_int(k) or k < 1:
        raise ValueError("k must be an integer of at least 1")
    for name, cell in (("start", start), ("target", target)):
        if not isinstance(cell, (tuple, list)) or len(cell) != 2 or not all(_is_int(part) for part in cell):
            raise ValueError(f"{name} must be a pair of integers")
        row_no, col_no = cell
        # The lower bound matters: index 0 or -1 would silently read the
        # wrong cell after the shift to 0-indexed positions.
        if not (1 <= row_no <= len(grid) and 1 <= col_no <= cols):
            raise ValueError(f"{name} is outside the grid")
        if grid[row_no - 1][col_no - 1] == OBSTACLE:
            raise ValueError(f"{name} is an obstacle")


def _bfs(
    grid: Sequence[str], k: int, start: Cell, target: Cell, jump: bool = False
) -> Tuple[int, List[int], int]:
    """Search from start until target is taken from the queue.

    Returns (moves or -1, parent position per position, padded row width).
    The grid is stored in one flat list with a one-cell border around it, so
    the 1-indexed cell (r, c) sits at position r * width + c.
    """
    rows, cols = len(grid), len(grid[0])
    width = cols + 2
    unseen = rows * cols + 1  # larger than any real move count

    moves = [_BORDER] * width
    for row in grid:
        moves.append(_BORDER)
        moves.extend(unseen if ch == FREE else _WALL for ch in row)
        moves.append(_BORDER)
    moves.extend([_BORDER] * width)

    source = start[0] * width + start[1]
    goal = target[0] * width + target[1]
    parent = [0] * len(moves)
    moves[source] = 0
    queue = deque([source])

    while queue:
        current = queue.popleft()
        if current == goal:
            return moves[current], parent, width
        next_moves = moves[current] + 1
        for delta in (1, -1, width, -width):
            position = current
            for _ in range(k):
                position += delta
                label = moves[position]
                if label < next_moves:
                    # Border, wall, or a cell that is at least as good a
                    # launch point as the current one.
                    if jump and label == _WALL:
                        continue
                    break
                if label > next_moves:  # still unseen
                    moves[position] = next_moves
                    parent[position] = current
                    queue.append(position)
                # label == next_moves: keep walking, do not enqueue again.
    return -1, parent, width


def min_moves(grid: Sequence[str], k: int, start: Cell, target: Cell) -> int:
    """Return the fewest moves from start to target, or -1 if unreachable.

    One move goes 1 to k cells in one of four directions. It may not leave the
    grid, enter an obstacle or pass over one. Cells are 1-indexed (row, column)
    pairs. Raise ValueError for invalid input.
    """
    _validate(grid, k, start, target)
    return _bfs(grid, k, start, target)[0]


def min_moves_from_text(text: str) -> int:
    """Return the answer of min_moves for one input in the text format.

    The lines are "n m k", then n grid rows, then "sx sy tx ty". Blank lines
    are ignored. Raise ValueError for malformed or invalid input.
    """

    def numbers(line: str, count: int) -> List[int]:
        parts = line.split()
        if len(parts) != count:
            raise ValueError(f"expected {count} numbers, got {len(parts)}")
        for part in parts:
            # int() also accepts "+1", "1_0" and non-ASCII digits.
            if any(ch not in "0123456789" for ch in part):
                raise ValueError(f"not a plain decimal number: {part!r}")
        return [int(part) for part in parts]

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("input is empty")
    n, m, k = numbers(lines[0], 3)
    if len(lines) != n + 2:
        raise ValueError("the number of lines does not match n")
    grid = lines[1:-1]
    if any(len(row) != m for row in grid):
        raise ValueError("a grid row does not have m cells")
    sx, sy, tx, ty = numbers(lines[-1], 4)
    return min_moves(grid, k, (sx, sy), (tx, ty))


def shortest_route(
    grid: Sequence[str], k: int, start: Cell, target: Cell
) -> Optional[List[Cell]]:
    """Return the stopping cells of one route with the fewest moves.

    The list begins with start and ends with target, so it has one more entry
    than the number of moves. Return None if target is unreachable. Rules and
    errors are the same as for min_moves.
    """
    _validate(grid, k, start, target)
    count, parent, width = _bfs(grid, k, start, target)
    if count == -1:
        return None
    position = target[0] * width + target[1]
    route: List[Cell] = [(target[0], target[1])]  # A tuple, even for a list input.
    for _ in range(count):
        position = parent[position]
        route.append(divmod(position, width))
    route.reverse()
    return route


def min_moves_with_turns(
    grid: Sequence[str], k: int, start: Cell, target: Cell
) -> int:
    """Return the fewest moves when a move may change direction on the way.

    One move is now 1 to k single steps between side-adjacent free cells, and
    each step may go in any of the four directions. Return -1 if target is
    unreachable. Errors are the same as for min_moves.
    """
    _validate(grid, k, start, target)
    steps = _bfs(grid, 1, start, target)[0]
    return -1 if steps == -1 else (steps + k - 1) // k


def min_moves_jumping(
    grid: Sequence[str], k: int, start: Cell, target: Cell
) -> int:
    """Return the fewest moves when a move may pass over obstacles.

    A move still goes 1 to k cells in one direction and must end on a free cell
    inside the grid. Obstacles that it passes over count toward its length.
    Return -1 if target is unreachable. Errors are the same as for min_moves.
    """
    _validate(grid, k, start, target)
    return _bfs(grid, k, start, target, jump=True)[0]

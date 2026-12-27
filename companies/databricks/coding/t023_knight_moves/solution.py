"""Minimum knight moves on an N x N board, with five variants."""

from collections import deque
from typing import Dict, Iterable, Iterator, List, Optional, Sequence, Set, Tuple

Cell = Tuple[int, int]

_MOVES: Tuple[Cell, ...] = (
    (1, 2), (2, 1), (2, -1), (1, -2),
    (-1, -2), (-2, -1), (-2, 1), (-1, 2),
)

# From this size on, the board edges matter only next to a corner.
# solution.md proves it. Smaller boards are searched directly.
_SMALLEST_REGULAR_BOARD = 5


def _is_int(value: object) -> bool:
    # bool is a subclass of int, so it needs its own check.
    return isinstance(value, int) and not isinstance(value, bool)


def _check_size(n: int) -> None:
    if not _is_int(n) or n < 1:
        raise ValueError("n must be an integer of at least 1")


def _as_cell(cell: Sequence[int]) -> Cell:
    if (
        not isinstance(cell, (tuple, list))
        or len(cell) != 2
        or not all(_is_int(part) for part in cell)
    ):
        raise ValueError("a cell must be a pair of integers")
    return cell[0], cell[1]


def _as_board_cell(n: int, cell: Sequence[int]) -> Cell:
    row, col = _as_cell(cell)
    # Without this check, a negative index would wrap around in a list.
    if not (0 <= row < n and 0 <= col < n):
        raise ValueError("a cell must lie on the board")
    return row, col


def _landings(n: int, cell: Cell) -> Iterator[Cell]:
    """Yield each on-board cell that is one move away from the given cell."""
    row, col = cell
    for d_row, d_col in _MOVES:
        new_row, new_col = row + d_row, col + d_col
        if 0 <= new_row < n and 0 <= new_col < n:
            yield new_row, new_col


def _search(n: int, start: Cell, target: Cell, blocked: Set[Cell]) -> int:
    """Breadth-first search that stops as soon as it generates the target."""
    if start in blocked or target in blocked:
        return -1
    if start == target:
        return 0
    seen = set(blocked)  # a copy, so blocked cells are never entered
    seen.add(start)
    queue = deque([(start, 0)])
    while queue:
        cell, moves = queue.popleft()
        for nxt in _landings(n, cell):
            if nxt in seen:
                continue
            if nxt == target:
                return moves + 1
            seen.add(nxt)  # mark on entry, so a cell is queued only once
            queue.append((nxt, moves + 1))
    return -1


def min_knight_moves(n: int, start: Sequence[int], target: Sequence[int]) -> int:
    """Return the fewest knight moves from start to target on an n x n board.

    Cells are 0-based (row, column) pairs. Return -1 when target cannot be
    reached. Raise ValueError for a bad size or a cell off the board.
    """
    _check_size(n)
    return _search(n, _as_board_cell(n, start), _as_board_cell(n, target), set())


def shortest_knight_path(
    n: int, start: Sequence[int], target: Sequence[int]
) -> Optional[List[Cell]]:
    """Return the cells of one shortest route, from start to target inclusive.

    Return None when target cannot be reached. Any shortest route is valid.
    Raise ValueError for a bad size or a cell off the board.
    """
    _check_size(n)
    source, goal = _as_board_cell(n, start), _as_board_cell(n, target)
    # Search from the goal, so following the links from source reads forward.
    next_cell: Dict[Cell, Optional[Cell]] = {goal: None}
    queue = deque([goal])
    while queue and source not in next_cell:
        cell = queue.popleft()
        for nxt in _landings(n, cell):
            if nxt not in next_cell:
                next_cell[nxt] = cell
                queue.append(nxt)
    if source not in next_cell:
        return None
    path: List[Cell] = []
    step: Optional[Cell] = source
    while step is not None:
        path.append(step)
        step = next_cell[step]
    return path


def min_knight_moves_blocked(
    n: int,
    start: Sequence[int],
    target: Sequence[int],
    blocked: Iterable[Sequence[int]],
) -> int:
    """Return the fewest moves when the knight may not land on blocked cells.

    The knight may jump over blocked cells. Return -1 when target cannot be
    reached, or when start or target is blocked. Raise ValueError for a bad
    size or for any cell off the board.
    """
    _check_size(n)
    source, goal = _as_board_cell(n, start), _as_board_cell(n, target)
    return _search(n, source, goal, {_as_board_cell(n, cell) for cell in blocked})


def knight_distance_table(n: int, start: Sequence[int]) -> List[List[int]]:
    """Return an n x n table of the fewest moves from start to every cell.

    Cells that cannot be reached hold -1. Raise ValueError for a bad size or
    a start off the board.
    """
    _check_size(n)
    row, col = _as_board_cell(n, start)
    table = [[-1] * n for _ in range(n)]
    table[row][col] = 0
    queue = deque([(row, col)])
    while queue:
        cell = queue.popleft()
        moves = table[cell[0]][cell[1]] + 1
        for new_row, new_col in _landings(n, cell):
            if table[new_row][new_col] == -1:
                table[new_row][new_col] = moves
                queue.append((new_row, new_col))
    return table


def _open_distance(d_row: int, d_col: int) -> int:
    """Closed form for a displacement on a board without edges."""
    long, short = sorted((abs(d_row), abs(d_col)), reverse=True)
    if (long, short) == (1, 0):
        return 3
    if (long, short) == (2, 2):
        return 4
    # One move covers at most 2 cells on an axis and at most 3 in total.
    # Integer ceilings keep the result exact for very large values.
    moves = max((long + 1) // 2, (long + short + 2) // 3)
    # Each move flips the color of the cell, so the parity is forced.
    return moves + (moves - long - short) % 2


def min_knight_moves_unbounded(start: Sequence[int], target: Sequence[int]) -> int:
    """Return the fewest knight moves on a board that has no edges.

    Coordinates may be negative and may be as large as 10**18 in size. Raise
    ValueError when a cell is not a pair of integers.
    """
    (row_a, col_a), (row_b, col_b) = _as_cell(start), _as_cell(target)
    return _open_distance(row_b - row_a, col_b - col_a)


def min_knight_moves_huge_board(
    n: int, start: Sequence[int], target: Sequence[int]
) -> int:
    """Return the same value as min_knight_moves, for n as large as 10**18.

    Return -1 when target cannot be reached. Raise ValueError for a bad size
    or a cell off the board.
    """
    _check_size(n)
    source, goal = _as_board_cell(n, start), _as_board_cell(n, target)
    if n < _SMALLEST_REGULAR_BOARD:
        return _search(n, source, goal, set())
    d_row, d_col = goal[0] - source[0], goal[1] - source[1]
    if abs(d_row) == 1 and abs(d_col) == 1:
        # Both two-move routes leave the board when one cell is a corner.
        edges = (0, n - 1)
        if any(row in edges and col in edges for row, col in (source, goal)):
            return 4
    return _open_distance(d_row, d_col)

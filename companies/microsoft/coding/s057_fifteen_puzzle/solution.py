"""s057: fewest moves that solve a sliding tile board.

A board is a list of rows. The number 0 marks the empty cell, and the other
cells hold 1, 2, 3 and so on, each exactly once.
"""

import heapq
from typing import Dict, List, Optional, Sequence, Tuple

Board = Sequence[Sequence[int]]
_State = Tuple[int, ...]


# ---------- helpers ----------

def _flatten(board: Board, name: str) -> Tuple[_State, int, int]:
    """Validate a board and return (cells in row order, rows, columns)."""
    try:
        lines = [tuple(row) for row in board]
    except TypeError:  # None, a number, or a flat list of numbers
        raise ValueError(f"{name} must be a list of rows") from None
    rows = len(lines)
    if rows == 0 or len(lines[0]) == 0:
        raise ValueError(f"{name} must have at least one cell")
    cols = len(lines[0])
    if any(len(row) != cols for row in lines):
        raise ValueError(f"{name} must have rows of equal length")
    cells = tuple(value for row in lines for value in row)
    if any(type(value) is not int for value in cells):
        raise ValueError(f"{name} must hold only integers")
    if sorted(cells) != list(range(rows * cols)):
        raise ValueError(f"{name} must hold 0 to {rows * cols - 1} once each")
    return cells, rows, cols


def _prepare(board: Board, goal: Optional[Board]) -> Tuple[_State, _State, int, int]:
    """Return (start, target, rows, columns) after validating both boards."""
    start, rows, cols = _flatten(board, "board")
    if goal is None:
        return start, tuple(range(1, rows * cols)) + (0,), rows, cols
    target, goal_rows, goal_cols = _flatten(goal, "goal")
    if (goal_rows, goal_cols) != (rows, cols):
        raise ValueError("board and goal must have the same shape")
    return start, target, rows, cols


def _neighbours(rows: int, cols: int) -> List[List[int]]:
    """For each cell index, list the cells that share an edge with it."""
    result: List[List[int]] = []
    for cell in range(rows * cols):
        row, col = divmod(cell, cols)
        near = []
        if row > 0:
            near.append(cell - cols)
        if row < rows - 1:
            near.append(cell + cols)
        if col > 0:
            near.append(cell - 1)
        if col < cols - 1:
            near.append(cell + 1)
        result.append(near)
    return result


def _distance_table(target: _State, cols: int) -> List[List[int]]:
    """table[tile][cell] is the grid distance from cell to the tile's target.

    The row for the blank is all zeros. Counting the blank would break the
    lower bound, because one move shifts the blank and a tile together.
    """
    size = len(target)
    table = [[0] * size for _ in range(size)]
    for home, tile in enumerate(target):
        if tile == 0:
            continue
        home_row, home_col = divmod(home, cols)
        for cell in range(size):
            row, col = divmod(cell, cols)
            table[tile][cell] = abs(row - home_row) + abs(col - home_col)
    return table


def _reachable(start: _State, target: _State, rows: int, cols: int) -> bool:
    if rows == 1 or cols == 1:
        # On a single line no tile can pass another, so the order must match.
        return [t for t in start if t] == [t for t in target if t]

    # Every move swaps the blank with one tile. That flips the parity of the
    # permutation, and it also moves the blank by one cell. So both parities
    # must agree.
    home = {tile: cell for cell, tile in enumerate(target)}
    seen = [False] * len(start)
    swaps = 0
    for first in range(len(start)):
        cell = first
        length = 0
        while not seen[cell]:
            seen[cell] = True
            cell = home[start[cell]]
            length += 1
        if length:
            swaps += length - 1  # a cycle of this length needs length-1 swaps
    row_a, col_a = divmod(start.index(0), cols)
    row_b, col_b = divmod(target.index(0), cols)
    blank_steps = abs(row_a - row_b) + abs(col_a - col_b)
    return swaps % 2 == blank_steps % 2


# ---------- public functions ----------

def min_moves(board: Board, goal: Optional[Board] = None) -> int:
    """Return the fewest moves that turn board into goal, or -1 if none do.

    One move slides one tile by one cell into the empty cell. The default goal
    and the ValueError rules are the same as in is_reachable.
    """
    path = min_move_path(board, goal)
    return -1 if path is None else len(path)


def min_move_path(board: Board, goal: Optional[Board] = None) -> Optional[List[int]]:
    """Return one shortest solution as the list of tile numbers to slide.

    Return [] when the board already equals the goal, and None when the goal
    cannot be reached. Any shortest solution is accepted. The default goal and
    the ValueError rules are the same as in is_reachable.
    """
    start, target, rows, cols = _prepare(board, goal)
    if not _reachable(start, target, rows, cols):
        return None

    near = _neighbours(rows, cols)
    table = _distance_table(target, cols)
    estimate = sum(table[tile][cell] for cell, tile in enumerate(start))

    # A heap entry is (moves + estimate, estimate, state, blank cell).
    # Ties go to the smaller estimate, which is the state nearer to the goal.
    heap = [(estimate, estimate, start, start.index(0))]
    moves_to: Dict[_State, int] = {start: 0}
    came_from: Dict[_State, Tuple[_State, int]] = {}

    while heap:
        total, estimate, state, blank = heapq.heappop(heap)
        moves = total - estimate
        if moves > moves_to[state]:
            continue  # a shorter route to this state was found later
        if state == target:
            path: List[int] = []
            while state != start:
                state, tile = came_from[state]
                path.append(tile)
            path.reverse()
            return path
        for cell in near[blank]:
            tile = state[cell]
            cells = list(state)
            cells[blank], cells[cell] = tile, 0
            following = tuple(cells)
            if moves + 1 < moves_to.get(following, moves + 2):
                moves_to[following] = moves + 1
                came_from[following] = (state, tile)
                # Only one tile moved, so only its distance changes.
                new_estimate = estimate - table[tile][cell] + table[tile][blank]
                heapq.heappush(
                    heap, (moves + 1 + new_estimate, new_estimate, following, cell)
                )
    raise AssertionError("a reachable goal was not found")


def is_reachable(board: Board, goal: Optional[Board] = None) -> bool:
    """Return True when legal moves can turn board into goal.

    When goal is None, the goal holds 1, 2, 3 and so on in row order with the
    empty cell last. Raise ValueError for a malformed board or goal.
    """
    return _reachable(*_prepare(board, goal))


def min_moves_low_memory(board: Board, goal: Optional[Board] = None) -> int:
    """Return the same number as min_moves without remembering visited boards.

    Apart from fixed tables for the board size, the extra memory may grow only
    with the length of the answer.
    """
    start, target, rows, cols = _prepare(board, goal)
    if not _reachable(start, target, rows, cols):
        return -1

    near = _neighbours(rows, cols)
    table = _distance_table(target, cols)
    first_estimate = sum(table[tile][cell] for cell, tile in enumerate(start))
    limit = first_estimate

    while True:
        # Walk every line of moves whose moves + estimate stays within limit.
        cells = list(start)
        # A frame is [blank cell, previous blank cell, estimate, next choice].
        stack = [[start.index(0), -1, first_estimate, 0]]
        while stack:
            frame = stack[-1]
            blank, previous, estimate, choice = frame
            if estimate == 0:  # every tile is home, so the blank is too
                return len(stack) - 1
            if choice == len(near[blank]):
                stack.pop()
                if stack:  # undo the move that led here
                    cells[blank], cells[previous] = cells[previous], 0
                continue
            frame[3] += 1
            cell = near[blank][choice]
            if cell == previous:
                continue  # never slide the same tile straight back
            tile = cells[cell]
            new_estimate = estimate - table[tile][cell] + table[tile][blank]
            if len(stack) + new_estimate > limit:
                continue
            cells[blank], cells[cell] = tile, 0
            stack.append([cell, blank, new_estimate, 0])
        # A move adds 1 and changes the estimate by 1 up or down, so the total
        # rises by 0 or 2. The next total worth trying is therefore limit + 2.
        limit += 2

"""p051: Minesweeper, apply one click (LC 529), plus the variants of this bank entry."""

from __future__ import annotations

from typing import Iterable, Iterator, Sequence

Board = Sequence[Sequence[str]]
Cell = tuple[int, int]

HIDDEN_MINE = "M"
HIDDEN_EMPTY = "E"
BLANK = "B"
HIT_MINE = "X"
COUNTS = "12345678"

WON = "won"
LOST = "lost"
PLAYING = "playing"

_ALLOWED = frozenset(HIDDEN_MINE + HIDDEN_EMPTY + BLANK + HIT_MINE + COUNTS)
_OFFSETS = [(dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dr, dc) != (0, 0)]


def _copy_board(board: Board) -> list[list[str]]:
    """Check the shape and every symbol, then return a fresh list of lists."""
    if not isinstance(board, (list, tuple)) or not board:
        raise ValueError("the board must be a non-empty list of rows")
    if not all(isinstance(row, (list, tuple, str)) for row in board):
        raise ValueError("every row must be a sequence of symbols")
    if len(board[0]) == 0:
        raise ValueError("the board needs at least one column")
    width = len(board[0])
    for row in board:
        if len(row) != width:
            raise ValueError("every row must have the same length")
        for cell in row:
            if not isinstance(cell, str) or cell not in _ALLOWED:
                raise ValueError(f"unknown cell symbol: {cell!r}")
    return [list(row) for row in board]


def _check_cell(grid: list[list[str]], cell: Sequence[int]) -> Cell:
    """Return the cell as a tuple, or raise ValueError when it is not on the grid."""
    if not isinstance(cell, (tuple, list)) or len(cell) != 2:
        raise ValueError(f"a cell must be a (row, column) pair: {cell!r}")
    row, col = cell
    # type() is used so that True and False do not pass as 1 and 0.
    if type(row) is not int or type(col) is not int:
        raise ValueError(f"row and column must be integers: {cell!r}")
    # A negative index would silently read from the end of a Python list.
    if not (0 <= row < len(grid) and 0 <= col < len(grid[0])):
        raise ValueError(f"the cell is outside the board: {cell!r}")
    return row, col


def _neighbors(grid: list[list[str]], row: int, col: int) -> Iterator[Cell]:
    """Yield the cells (at most 8) that touch (row, col) by a side or a corner."""
    for dr, dc in _OFFSETS:
        r, c = row + dr, col + dc
        if 0 <= r < len(grid) and 0 <= c < len(grid[0]):
            yield r, c


def _adjacent_mines(grid: list[list[str]], row: int, col: int) -> int:
    """Count the mines around a cell. A mine that was hit is still a mine."""
    return sum(grid[r][c] in (HIDDEN_MINE, HIT_MINE) for r, c in _neighbors(grid, row, col))


def _open_in_place(
    grid: list[list[str]], start: Cell, flags: frozenset[Cell] = frozenset()
) -> int:
    """Apply one checked click to the grid and return how many empty cells it opened."""
    row, col = start
    if start in flags:
        return 0
    if grid[row][col] == HIDDEN_MINE:
        grid[row][col] = HIT_MINE
        return 0
    if grid[row][col] != HIDDEN_EMPTY:
        return 0  # The cell is already revealed.

    # A cell is written as BLANK at the moment it joins the stack. It stops being
    # HIDDEN_EMPTY there, so no cell can join twice and no visited set is needed.
    grid[row][col] = BLANK
    stack = [start]
    opened = 0
    while stack:
        r, c = stack.pop()
        opened += 1
        mines = _adjacent_mines(grid, r, c)
        if mines:
            grid[r][c] = str(mines)  # A number is a border. The spread stops here.
            continue
        for nr, nc in _neighbors(grid, r, c):
            if grid[nr][nc] == HIDDEN_EMPTY and (nr, nc) not in flags:
                grid[nr][nc] = BLANK
                stack.append((nr, nc))
    return opened


def reveal_click(board: Board, click: Sequence[int]) -> list[list[str]]:
    """Return a new board that shows the state after one click at (row, column).

    The input board is not changed. A click on a revealed cell returns an equal copy.
    Raise ValueError for a malformed board or for a click that is not on the board.
    """
    grid = _copy_board(board)
    _open_in_place(grid, _check_cell(grid, click))
    return grid


def play_clicks(
    board: Board, clicks: Iterable[Sequence[int]]
) -> tuple[list[list[str]], str]:
    """Return (final board, status) after the clicks are applied in order.

    The status is LOST when the board shows a hit mine, WON when no mine was hit and no
    hidden empty cell is left, and PLAYING otherwise. Clicks after LOST or WON have no
    effect. The input board is not changed. Raise ValueError for a malformed board or
    when any click, even one after the end of the game, is not on the board.
    """
    grid = _copy_board(board)
    checked = [_check_cell(grid, click) for click in clicks]
    if any(HIT_MINE in row for row in grid):
        return grid, LOST
    hidden_empty = sum(row.count(HIDDEN_EMPTY) for row in grid)
    for row, col in checked:
        if hidden_empty == 0:
            break
        hidden_empty -= _open_in_place(grid, (row, col))
        if grid[row][col] == HIT_MINE:
            return grid, LOST
    return grid, WON if hidden_empty == 0 else PLAYING


def reveal_click_with_flags(
    board: Board, click: Sequence[int], flags: Iterable[Sequence[int]]
) -> list[list[str]]:
    """Return a new board after one click when the player has flagged some cells.

    A flagged cell is never opened, neither by the click nor by the spread. Flags do not
    change any count. The input board is not changed. Raise ValueError for a malformed
    board or when the click or any flag is not on the board.
    """
    grid = _copy_board(board)
    start = _check_cell(grid, click)
    flagged = frozenset(_check_cell(grid, flag) for flag in flags)
    _open_in_place(grid, start, flagged)
    return grid


def min_clicks_to_win(board: Board) -> int:
    """Return the smallest number of clicks that opens every empty cell of a new board.

    No click may hit a mine. The answer is 0 when the board holds only mines. Raise
    ValueError for a malformed board or when any cell is already revealed.
    """
    grid = _copy_board(board)
    if any(cell not in (HIDDEN_MINE, HIDDEN_EMPTY) for row in grid for cell in row):
        raise ValueError("a new board holds only hidden cells")
    cells = [(r, c) for r in range(len(grid)) for c in range(len(grid[0]))]
    # The mines never change here, so the zero cells can be found before any opening.
    zeros = [
        (r, c)
        for r, c in cells
        if grid[r][c] == HIDDEN_EMPTY and _adjacent_mines(grid, r, c) == 0
    ]
    clicks = 0
    # First spend one click per blank region, which also opens the numbers around it.
    # Every cell that is still hidden after that needs a click of its own.
    for r, c in zeros + cells:
        if grid[r][c] == HIDDEN_EMPTY:
            _open_in_place(grid, (r, c))
            clicks += 1
    return clicks

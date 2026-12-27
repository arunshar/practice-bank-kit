"""u023: Minesweeper, apply one click (LC 529), plus the variants of this bank entry."""

from __future__ import annotations

from typing import Callable, Iterable, Iterator, Sequence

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

_ASCII_DIGITS = frozenset("0123456789")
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


def _parse_number(token: str) -> int:
    """Read a non-negative integer. str.isdigit would also accept non-ASCII digits."""
    if not token or not set(token) <= _ASCII_DIGITS:
        raise ValueError(f"expected a non-negative integer: {token!r}")
    return int(token)


def reveal_click_from_text(text: str) -> str:
    """Return the board after one click, with one row per line and no final newline.

    The text holds "m n", then m rows of n cells that are M or E, then the row and the
    column of the click. Raise ValueError when the text does not follow this format.
    """
    parts = text.split()
    if len(parts) < 2:
        raise ValueError("the text must start with the board size")
    rows, cols = _parse_number(parts[0]), _parse_number(parts[1])
    if len(parts) != rows + 4:
        raise ValueError("the text must hold the size, every row and one click")
    board = parts[2 : 2 + rows]
    if any(len(row) != cols or not set(row) <= {HIDDEN_MINE, HIDDEN_EMPTY} for row in board):
        raise ValueError("every row must hold exactly n cells that are M or E")
    click = _parse_number(parts[-2]), _parse_number(parts[-1])
    return "\n".join("".join(row) for row in reveal_click(board, click))


def count_adjacent_mines(board: Board, cell: Sequence[int]) -> int:
    """Return how many mines, hidden or hit, touch the cell by a side or a corner.

    The cell itself is not counted. Raise ValueError for a malformed board or for a cell
    that is not on the board.
    """
    grid = _copy_board(board)
    row, col = _check_cell(grid, cell)
    return _adjacent_mines(grid, row, col)


def reveal_steps(board: Board, click: Sequence[int]) -> list[list[Cell]]:
    """Return the cells that one click changes, grouped by step.

    The first step holds the clicked cell. Each later step holds the cells that open
    because they touch a blank cell of the step before. Every step is sorted. A click on
    a mine gives one step, and a click on a revealed cell gives an empty list. The input
    board is not changed. Raise ValueError for a malformed board or a click that is not
    on the board.
    """
    grid = _copy_board(board)
    start = _check_cell(grid, click)
    row, col = start
    if grid[row][col] == HIDDEN_MINE:
        return [[start]]
    if grid[row][col] != HIDDEN_EMPTY:
        return []
    # This is a breadth-first search that handles one whole distance at a time.
    grid[row][col] = BLANK
    steps: list[list[Cell]] = []
    current = [start]
    while current:
        steps.append(sorted(current))
        following: list[Cell] = []
        for r, c in current:
            if _adjacent_mines(grid, r, c):
                continue  # A number does not pass the spread on.
            for nr, nc in _neighbors(grid, r, c):
                if grid[nr][nc] == HIDDEN_EMPTY:
                    grid[nr][nc] = BLANK  # Mark on entry, so no cell enters twice.
                    following.append((nr, nc))
        current = following
    return steps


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


def _first_true(low: int, high: int, test: Callable[[int], bool]) -> int:
    """Return the first i in [low, high) with test(i) true, or high if there is none.

    The test must be false up to some point and true after it.
    """
    while low < high:
        mid = (low + high) // 2
        if test(mid):
            high = mid
        else:
            low = mid + 1
    return low


def min_area(image: Sequence[Sequence[str]], row: int, col: int) -> int:
    """Return the area of the smallest upright rectangle around the black region.

    (row, col) must be a black cell, and the black cells must be connected. Raise
    ValueError if the image is empty, if its rows have different lengths or if (row, col)
    is not a black cell inside it. Connectivity is trusted and not checked.
    """
    if not image or not len(image[0]):
        raise ValueError("the image must not be empty")
    rows, cols = len(image), len(image[0])
    if any(len(line) != cols for line in image):
        raise ValueError("every row must have the same length")
    if type(row) is not int or type(col) is not int:
        raise ValueError("row and col must be integers")
    if not (0 <= row < rows and 0 <= col < cols) or image[row][col] != "1":
        raise ValueError("(row, col) must be a black cell of the image")

    def row_black(r: int) -> bool:
        return any(image[r][c] == "1" for c in range(cols))

    def col_black(c: int) -> bool:
        return any(image[r][c] == "1" for r in range(rows))

    # The black rows and the black columns are unbroken runs around the known cell.
    # bottom and right are one past the last black line.
    top = _first_true(0, row, row_black)
    bottom = _first_true(row + 1, rows, lambda r: not row_black(r))
    left = _first_true(0, col, col_black)
    right = _first_true(col + 1, cols, lambda c: not col_black(c))
    return (bottom - top) * (right - left)

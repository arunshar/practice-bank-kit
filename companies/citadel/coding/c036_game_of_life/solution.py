"""c036: Game of Life on fixed, sparse and infinite boards."""

from __future__ import annotations

from collections import Counter
from typing import Iterable, Iterator

Board = list[list[int]]
Cell = tuple[int, int]


def next_board(board: Board) -> Board:
    """Return the next generation of `board` as a new board.

    Every cell outside the board counts as dead. `board` is not changed.
    Raise ValueError for rows of different lengths or a cell that is not the
    integer 0 or 1.
    """
    rows, cols = _check_board(board)
    return [
        [
            _next_state(board[r][c], _count_live_around(board, r, c, rows, cols))
            for c in range(cols)
        ]
        for r in range(rows)
    ]


def advance_in_place(board: Board) -> None:
    """Change `board` itself into its next generation and return None.

    Every cell outside the board counts as dead. Raise ValueError for the same
    bad input as `next_board`, and leave the board unchanged in that case.
    """
    rows, cols = _check_board(board)
    # Bit 0 holds the old state and bit 1 holds the new state.
    for r in range(rows):
        for c in range(cols):
            around = _count_live_around(board, r, c, rows, cols)
            board[r][c] |= _next_state(board[r][c] & 1, around) << 1
    for row in board:
        for c in range(cols):
            row[c] >>= 1


def next_live_cells_bounded(live: Iterable[Cell], rows: int, cols: int) -> set[Cell]:
    """Return the live cells of the next generation on a `rows` by `cols` board.

    `live` holds the (row, column) pairs that are alive now, and it is not
    changed. Every cell outside the board counts as dead. Raise ValueError for
    a negative or non-integer size, a badly formed cell, or a cell that lies
    outside the board.
    """
    _check_whole_number(rows, "rows")
    _check_whole_number(cols, "cols")
    current = _check_cells(live)
    for r, c in current:
        if not (0 <= r < rows and 0 <= c < cols):
            raise ValueError(f"cell {(r, c)} is outside the board")
    return {
        (r, c) for r, c in _step(current) if 0 <= r < rows and 0 <= c < cols
    }


def next_live_cells(live: Iterable[Cell]) -> set[Cell]:
    """Return the live cells of the next generation on a board without borders.

    `live` holds the (row, column) pairs that are alive now, and it is not
    changed. Coordinates can be negative. Raise ValueError for a badly formed
    cell.
    """
    return _step(_check_cells(live))


def live_cells_after(live: Iterable[Cell], generations: int) -> set[Cell]:
    """Return the live cells after `generations` steps on a board without borders.

    Zero generations return the starting cells as a set. Raise ValueError for a
    negative or non-integer `generations`, or for a badly formed cell.
    """
    _check_whole_number(generations, "generations")
    current = _check_cells(live)
    for _ in range(generations):
        if not current:
            break  # An empty board stays empty.
        current = _step(current)
    return current


def next_board_wrapped(board: Board) -> Board:
    """Return the next generation when opposite edges of the board are joined.

    The row above the first row is the last row, and the column left of the
    first column is the last column. All eight neighbour positions are counted,
    even when two of them land on the same cell. `board` is not changed. Raise
    ValueError for the same bad input as `next_board`.
    """
    rows, cols = _check_board(board)
    result: Board = []
    for r in range(rows):
        new_row: list[int] = []
        for c in range(cols):
            around = sum(
                board[(r + dr) % rows][(c + dc) % cols] for dr, dc in _OFFSETS
            )
            new_row.append(_next_state(board[r][c], around))
        result.append(new_row)
    return result


def next_rows(rows: Iterable[list[int]]) -> Iterator[list[int]]:
    """Yield the rows of the next generation, from top to bottom.

    `rows` gives the rows of the current board one at a time, and the board may
    be too large to hold in memory. Every cell outside the board counts as
    dead. Raise ValueError when a bad row is read.
    """
    above: list[int] | None = None
    current: list[int] | None = None
    for incoming in rows:
        _check_row(incoming, len(incoming) if current is None else len(current))
        below = list(incoming)  # The caller may reuse its buffer.
        if current is not None:
            yield _next_row(above, current, below)
        above, current = current, below
    if current is not None:
        yield _next_row(above, current, None)


def next_packed_rows(rows: list[int], width: int) -> list[int]:
    """Return the next generation of a board whose rows are packed into integers.

    Bit c of `rows[r]` is the cell in row r and column c, and bit 0 is column 0.
    The result uses the same format. Every cell outside the board counts as
    dead. Raise ValueError for a negative or non-integer `width`, or for a row
    that is not an integer from 0 to 2**width - 1.
    """
    _check_whole_number(width, "width")
    for row in rows:
        if type(row) is not int or row < 0 or row >> width:
            raise ValueError("each row must be an integer that fits in the width")
    full = (1 << width) - 1
    result: list[int] = []
    for r, row in enumerate(rows):
        above = rows[r - 1] if r > 0 else 0
        below = rows[r + 1] if r + 1 < len(rows) else 0
        # Each plane holds one of the eight neighbours of every column at once.
        planes = (
            above << 1, above, above >> 1,
            row << 1, row >> 1,
            below << 1, below, below >> 1,
        )
        # Bit c of (ones, twos) is the neighbour count of column c modulo 4,
        # and bit c of four_or_more is set once that count has reached 4.
        ones = twos = four_or_more = 0
        for plane in planes:
            carry = ones & plane
            ones ^= plane
            four_or_more |= twos & carry
            twos ^= carry
        # A count of 3 gives life. A count of 2 keeps a live cell alive.
        result.append(twos & ~four_or_more & (ones | row) & full)
    return result


# Private helpers.

_OFFSETS = tuple(
    (dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dr, dc) != (0, 0)
)


def _next_state(alive: int, around: int) -> int:
    """Apply the rules to one cell."""
    return 1 if around == 3 or (alive and around == 2) else 0


def _count_live_around(board: Board, r: int, c: int, rows: int, cols: int) -> int:
    """Count the live neighbours, reading only bit 0 of each cell."""
    total = 0
    for dr, dc in _OFFSETS:
        nr, nc = r + dr, c + dc
        if 0 <= nr < rows and 0 <= nc < cols:
            total += board[nr][nc] & 1
    return total


def _step(live: set[Cell]) -> set[Cell]:
    """Let every live cell add one to each of its eight neighbours."""
    around = Counter((r + dr, c + dc) for r, c in live for dr, dc in _OFFSETS)
    return {
        cell
        for cell, count in around.items()
        if count == 3 or (count == 2 and cell in live)
    }


def _next_row(
    above: list[int] | None, current: list[int], below: list[int] | None
) -> list[int]:
    """Compute one new row from three neighbouring old rows."""
    window = [row for row in (above, current, below) if row is not None]
    result: list[int] = []
    for c, alive in enumerate(current):
        block = sum(sum(row[max(c - 1, 0) : c + 2]) for row in window)
        result.append(_next_state(alive, block - alive))
    return result


def _check_row(row: list[int], width: int) -> None:
    if len(row) != width:
        raise ValueError("all rows must have the same length")
    for cell in row:
        if type(cell) is not int or cell not in (0, 1):
            raise ValueError("each cell must be the integer 0 or 1")


def _check_board(board: Board) -> tuple[int, int]:
    cols = len(board[0]) if board else 0
    for row in board:
        _check_row(row, cols)
    return len(board), cols


def _check_whole_number(value: int, name: str) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be an integer of at least 0")


def _check_cells(live: Iterable[Cell]) -> set[Cell]:
    cells: set[Cell] = set()
    for cell in live:
        if (
            not isinstance(cell, tuple)
            or len(cell) != 2
            or any(type(part) is not int for part in cell)
        ):
            raise ValueError("each live cell must be a (row, column) pair of integers")
        cells.add(cell)
    return cells

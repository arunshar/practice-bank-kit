"""u024: generate a random Minesweeper board, plus four variants."""

from __future__ import annotations

import random
from typing import Iterable, Sequence

MINE = "*"

Cell = tuple[int, int]
Board = list[list[str]]

# The eight steps to a neighbor. (0, 0) is left out: a cell is not its own neighbor.
_STEPS = [(dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dr, dc) != (0, 0)]


def _require_int(name: str, value: int, minimum: int) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _check_size(m: int, n: int) -> None:
    _require_int("m", m, 1)
    _require_int("n", n, 1)


def _check_cell(m: int, n: int, cell: Cell) -> Cell:
    """Return the cell as a tuple. A negative index must not wrap around."""
    try:
        row, col = cell
    except (TypeError, ValueError):
        raise ValueError(f"a cell must be a (row, column) pair, got {cell!r}") from None
    _require_int("row", row, 0)
    _require_int("column", col, 0)
    if row >= m or col >= n:
        raise ValueError(f"cell {cell!r} is outside a {m} by {n} board")
    return row, col


def _mine_set(m: int, n: int, mines: Iterable[Cell]) -> set[Cell]:
    result: set[Cell] = set()
    for item in mines:
        cell = _check_cell(m, n, item)
        if cell in result:
            raise ValueError(f"mine {cell!r} is repeated")
        result.add(cell)
    return result


def _make_rng(seed: int | None) -> random.Random:
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
        raise ValueError(f"seed must be an integer or None, got {seed!r}")
    # A private generator leaves the module-level random state alone.
    return random.Random(seed)


def generate_board(m: int, n: int, k: int, seed: int | None = None) -> Board:
    """Return a random m by n board with exactly k mines and all counts filled in.

    Every set of k cells must be equally likely. The same seed gives the same
    board, and None gives a fresh one. Raise ValueError for a bad size, a bad
    seed, a negative k or a k above m * n.
    """
    return generate_board_with_safe_cells(m, n, k, (), seed)


def board_from_mines(m: int, n: int, mines: Iterable[Cell]) -> Board:
    """Return the m by n board that has mines exactly at the given cells.

    A mine cell holds MINE. Any other cell holds the number of mines among its
    eight neighbors, as a one-character string. Raise ValueError for a bad
    size, a cell outside the board or a repeated mine.
    """
    _check_size(m, n)
    mine_cells = _mine_set(m, n, mines)
    counts = [[0] * n for _ in range(m)]
    for row, col in mine_cells:
        for dr, dc in _STEPS:
            r, c = row + dr, col + dc
            if 0 <= r < m and 0 <= c < n:
                counts[r][c] += 1
    board = [[str(value) for value in line] for line in counts]
    # Mines go in last and replace any count that a mine cell collected.
    for row, col in mine_cells:
        board[row][col] = MINE
    return board


def format_board(board: Sequence[Sequence[str]]) -> str:
    """Return the board as text: one line per row, one space between cells.

    There is no newline at the end.
    """
    return "\n".join(" ".join(row) for row in board)


def sample_distinct(total: int, count: int, rng: random.Random) -> set[int]:
    """Return a set of `count` different integers from 0 to total - 1.

    Every such set must be equally likely. The only random call allowed is
    rng.randrange. Raise ValueError when total or count is negative or is not
    an integer, or when count is larger than total.
    """
    _require_int("total", total, 0)
    _require_int("count", count, 0)
    if count > total:
        raise ValueError(f"cannot choose {count} different values from {total}")
    # Floyd's method. After the step for `top`, `chosen` is a fair random
    # subset of 0..top. If the draw is taken, `top` itself is always free.
    chosen: set[int] = set()
    for top in range(total - count, total):
        draw = rng.randrange(top + 1)
        chosen.add(top if draw in chosen else draw)
    return chosen


def generate_board_with_safe_cells(
    m: int, n: int, k: int, safe_cells: Iterable[Cell], seed: int | None = None
) -> Board:
    """Return a random board with k mines and no mine on any safe cell.

    Every placement that obeys this must be equally likely. A repeated safe
    cell counts once. Raise ValueError for a bad size, a bad seed, a safe cell
    outside the board, a negative k or a k above the number of other cells.
    """
    _check_size(m, n)
    _require_int("k", k, 0)
    rng = _make_rng(seed)
    safe = {_check_cell(m, n, cell) for cell in safe_cells}
    allowed = [(r, c) for r in range(m) for c in range(n) if (r, c) not in safe]
    if k > len(allowed):
        raise ValueError(f"{k} mines do not fit in {len(allowed)} cells")
    return board_from_mines(m, n, [allowed[i] for i in sample_distinct(len(allowed), k, rng)])


def is_valid_board(board: Sequence[Sequence[str]]) -> bool:
    """Return True when every cell is "*" or its exact neighbor count.

    Any other cell content gives False. Raise ValueError for an empty board,
    an empty row or rows of different lengths.
    """
    if not board or not board[0]:
        raise ValueError("the board must have at least one cell")
    m, n = len(board), len(board[0])
    if any(len(row) != n for row in board):
        raise ValueError("all rows must have the same length")
    mines = [(r, c) for r in range(m) for c in range(n) if board[r][c] == MINE]
    return [list(row) for row in board] == board_from_mines(m, n, mines)


def sparse_counts(m: int, n: int, mines: Iterable[Cell]) -> dict[Cell, int]:
    """Return {(row, column): count} for the cells next to at least one mine.

    Mine cells and cells with a count of 0 are left out. It must work for m
    and n of 10**9 when there are few mines. Raise ValueError for a bad size,
    a cell outside the board or a repeated mine.
    """
    _check_size(m, n)
    mine_cells = _mine_set(m, n, mines)
    counts: dict[Cell, int] = {}
    for row, col in mine_cells:
        for dr, dc in _STEPS:
            cell = (row + dr, col + dc)
            if 0 <= cell[0] < m and 0 <= cell[1] < n and cell not in mine_cells:
                counts[cell] = counts.get(cell, 0) + 1
    return counts


if __name__ == "__main__":
    print(format_board(generate_board(3, 4, 2)))

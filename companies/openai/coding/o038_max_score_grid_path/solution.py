"""o038: best path from the top row to the bottom row with a limited number of jumps.

best_score                  the largest score of any path
best_path                   the cells of one best path
count_best_paths            the number of best paths, modulo MOD
first_best_path             the best path that comes first in Python list order
best_score_exact_jumps      the largest score with exactly the given number of jumps
best_score_neighbor_bonus   the largest score when equal grid neighbors add a bonus
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import NamedTuple, Optional

MOD = 1_000_000_007

Board = Sequence[Sequence[int]]
Cell = tuple[int, int]

# (best score from this state to the bottom row, number of ways to reach it % MOD)
_Entry = tuple[int, int]
# table[rose][j][c] is the entry for column c with at most j jumps left, for one
# fixed row. rose is 1 when the path came from a strictly smaller value, else 0.
_RowTable = list[list[list[_Entry]]]

_STEP_OFFSETS = (-1, 0, 1)


class _Rules(NamedTuple):
    """Everything about the moves and the bonuses that stays fixed in one call."""

    equal_bonus: int
    rising_bonus: int
    jump_offsets: Sequence[int]
    jump_earns_bonus: bool


# (next row, next column, jumps left, equal bonus, rises). rises is 1 when the move
# links a strictly smaller value to a larger one, and 0 in every other case.
_Move = tuple[int, int, int, int, int]


def _is_int(value: object) -> bool:
    # bool is a subclass of int, so it needs its own test.
    return isinstance(value, int) and not isinstance(value, bool)


def _check(board: Board, p: int, jumps: int) -> None:
    if not board or not board[0]:
        raise ValueError("the board needs at least one row and one column")
    if any(len(row) != len(board[0]) for row in board):
        raise ValueError("all rows must have the same length")
    if not all(_is_int(value) for row in board for value in row):
        raise ValueError("every board value must be an integer")
    # A negative column would silently index from the right end of a row.
    if not _is_int(p) or not 0 <= p < len(board[0]):
        raise ValueError(f"the start column is outside the board: {p!r}")
    if not _is_int(jumps) or jumps < 0:
        raise ValueError(f"the number of jumps must be an integer >= 0: {jumps!r}")


def _check_rules(rules: _Rules) -> None:
    if not _is_int(rules.equal_bonus) or not _is_int(rules.rising_bonus):
        raise ValueError("X and Y must be integers")
    if not all(_is_int(offset) for offset in rules.jump_offsets):
        raise ValueError("every jump offset must be an integer")
    if len(set(rules.jump_offsets)) != len(rules.jump_offsets):
        raise ValueError("jump offsets must be distinct")


def _useful_jumps(board: Board, K: int) -> int:
    """Each jump uses two rows, so a larger budget cannot matter."""
    return min(K, (len(board) - 1) // 2)


def _moves(board: Board, r: int, c: int, jumps_left: int, rules: _Rules) -> Iterator[_Move]:
    """Yield the legal moves from (r, c), steps first and then jumps."""
    rows, cols = len(board), len(board[0])
    value = board[r][c]
    if r + 1 < rows:
        for offset in _STEP_OFFSETS:
            nc = c + offset
            if 0 <= nc < cols:
                target = board[r + 1][nc]
                equal = rules.equal_bonus if target == value else 0
                yield r + 1, nc, jumps_left, equal, int(target > value)
    if jumps_left > 0 and r + 2 < rows:
        for offset in rules.jump_offsets:
            nc = c + offset
            if 0 <= nc < cols:
                target = board[r + 2][nc]
                linked = rules.jump_earns_bonus
                equal = rules.equal_bonus if linked and target == value else 0
                yield r + 2, nc, jumps_left - 1, equal, int(linked and target > value)


def _row_tables(board: Board, jumps: int, rules: _Rules) -> Iterator[_RowTable]:
    """Yield one table per row, from the bottom row up to row 0.

    Only the two rows below the current one are kept here. A caller that needs
    every table has to store them itself.
    """
    rows, cols = len(board), len(board[0])
    # below[0] is the table of row r + 1, and below[1] is the table of row r + 2.
    below: list[_RowTable] = []
    for r in range(rows - 1, -1, -1):
        table: _RowTable = [[[] for _ in range(jumps + 1)] for _ in range(2)]
        for j in range(jumps + 1):
            for c in range(cols):
                if r == rows - 1:
                    table[0][j].append((board[r][c], 1))
                    table[1][j].append((board[r][c], 1))
                    continue
                moves = list(_moves(board, r, c, j, rules))
                for rose in range(2):
                    best: Optional[int] = None
                    ways = 0
                    rising_bonus = rules.rising_bonus if rose else 0
                    for nr, nc, nj, equal, rises in moves:
                        rest, rest_ways = below[nr - r - 1][rises][nj][nc]
                        total = rest + equal + rises * rising_bonus
                        if best is None or total > best:
                            best, ways = total, rest_ways
                        elif total == best:
                            ways = (ways + rest_ways) % MOD
                    # The step straight down is legal above the bottom row.
                    assert best is not None
                    table[rose][j].append((board[r][c] + best, ways))
        yield table
        below = [table] + below[:1]


def _start_entry(board: Board, p: int, K: int, rules: _Rules) -> _Entry:
    _check(board, p, K)
    _check_rules(rules)
    jumps = _useful_jumps(board, K)
    table: _RowTable = []
    for table in _row_tables(board, jumps, rules):
        pass  # Only the last table, which belongs to row 0, is needed.
    return table[0][jumps][p]  # Nothing comes before the start, so rose is 0.


def best_score(
    board: Board,
    p: int,
    K: int,
    X: int = 0,
    Y: int = 0,
    jump_offsets: Sequence[int] = (0,),
    jump_earns_bonus: bool = True,
) -> int:
    """Return the largest score of a path that uses at most K jumps.

    Two cells in a row on the path with equal values add X. Three cells in a row
    on the path with strictly increasing values add Y. A jump may change the
    column by any value in jump_offsets. With jump_earns_bonus=False, a pair or a
    triple that contains a jump adds nothing. Raise ValueError for invalid input.
    """
    return _start_entry(board, p, K, _Rules(X, Y, jump_offsets, jump_earns_bonus))[0]


def count_best_paths(
    board: Board,
    p: int,
    K: int,
    X: int = 0,
    Y: int = 0,
    jump_offsets: Sequence[int] = (0,),
    jump_earns_bonus: bool = True,
) -> int:
    """Return the number of different paths with the largest score, modulo MOD.

    The arguments are the same as for best_score. Two paths are different when
    their lists of visited cells differ. Raise ValueError for invalid input.
    """
    return _start_entry(board, p, K, _Rules(X, Y, jump_offsets, jump_earns_bonus))[1]


def best_path(
    board: Board,
    p: int,
    K: int,
    X: int = 0,
    Y: int = 0,
    jump_offsets: Sequence[int] = (0,),
    jump_earns_bonus: bool = True,
) -> list[Cell]:
    """Return the (row, column) cells of any one path with the largest score.

    The arguments are the same as for best_score. Raise ValueError for invalid
    input.
    """
    return first_best_path(board, p, K, X, Y, jump_offsets, jump_earns_bonus)


def first_best_path(
    board: Board,
    p: int,
    K: int,
    X: int = 0,
    Y: int = 0,
    jump_offsets: Sequence[int] = (0,),
    jump_earns_bonus: bool = True,
) -> list[Cell]:
    """Return the best path whose list of cells comes first in Python list order.

    The arguments are the same as for best_score. Raise ValueError for invalid
    input.
    """
    _check(board, p, K)
    _check_rules(_Rules(X, Y, jump_offsets, jump_earns_bonus))
    # The order of the moves decides ties, so the jumps go from left to right.
    rules = _Rules(X, Y, sorted(jump_offsets), jump_earns_bonus)
    jumps = _useful_jumps(board, K)
    tables = list(_row_tables(board, jumps, rules))
    tables.reverse()  # tables[r] now belongs to row r.

    r, c, j, rose = 0, p, jumps, 0
    path = [(r, c)]
    while r < len(board) - 1:
        needed = tables[r][rose][j][c][0] - board[r][c]
        rising_bonus = rules.rising_bonus if rose else 0
        # Take the first move that still reaches the best score.
        r, c, j, rose = next(
            (nr, nc, nj, rises)
            for nr, nc, nj, equal, rises in _moves(board, r, c, j, rules)
            if tables[nr][rises][nj][nc][0] + equal + rises * rising_bonus == needed
        )
        path.append((r, c))
    return path


def best_score_exact_jumps(board: Board, p: int, K: int) -> Optional[int]:
    """Return the largest score of a path that uses exactly K jumps.

    A jump keeps the column. Return None when no such path exists. Raise
    ValueError for invalid input.
    """
    _check(board, p, K)
    rows, cols = len(board), len(board[0])
    if K > (rows - 1) // 2:
        return None

    # below1[j][c] and below2[j][c] describe rows r + 1 and r + 2 with exactly j
    # jumps still to make. None marks a state that cannot finish.
    Row = list[list[Optional[int]]]
    below1: Row = []
    below2: Row = []
    for r in range(rows - 1, -1, -1):
        table: Row = []
        for j in range(K + 1):
            line: list[Optional[int]] = []
            for c in range(cols):
                if r == rows - 1:
                    line.append(board[r][c] if j == 0 else None)
                    continue
                options = [
                    below1[j][c + offset]
                    for offset in _STEP_OFFSETS
                    if 0 <= c + offset < cols
                ]
                if j > 0 and r + 2 < rows:
                    options.append(below2[j - 1][c])
                reachable = [value for value in options if value is not None]
                line.append(board[r][c] + max(reachable) if reachable else None)
            table.append(line)
        below1, below2 = table, below1
    return below1[K][p]


def best_score_neighbor_bonus(board: Board, p: int, K: int, bonus: int) -> int:
    """Return the largest score when equal neighbors on the board add a bonus.

    Each visited cell adds bonus once for every cell directly above, below, left
    or right of it with the same value, on the path or not. Raise ValueError for
    invalid input.
    """
    _check(board, p, K)
    if not _is_int(bonus):
        raise ValueError(f"bonus must be an integer: {bonus!r}")
    rows, cols = len(board), len(board[0])

    def equal_neighbors(r: int, c: int) -> int:
        around = ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
        return sum(
            0 <= nr < rows and 0 <= nc < cols and board[nr][nc] == board[r][c]
            for nr, nc in around
        )

    # The bonus of a cell does not depend on the path, so it joins the cell value.
    worth = [
        [board[r][c] + bonus * equal_neighbors(r, c) for c in range(cols)]
        for r in range(rows)
    ]
    return best_score(worth, p, K)

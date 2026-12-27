"""o038: best path from the top row to the bottom row with a limited number of jumps.

best_score                  the largest score of any path
best_path                   the cells of one best path, with a fixed tie rule
count_best_paths            the number of best paths, modulo MOD
best_score_exact_jumps      the largest score with exactly the given number of jumps
best_score_neighbor_bonus   the largest score when equal grid neighbors add a bonus
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import Optional

MOD = 1_000_000_007

Grid = Sequence[Sequence[int]]
Cell = tuple[int, int]

# (best score from this state to the bottom row, number of ways to reach it % MOD)
_Entry = tuple[int, int]
# table[j][c] is the entry for column c with at most j jumps left, for one fixed row.
_RowTable = list[list[_Entry]]

_STEP_OFFSETS = (-1, 0, 1)


def _is_int(value: object) -> bool:
    # bool is a subclass of int, so it needs its own test.
    return isinstance(value, int) and not isinstance(value, bool)


def _check(
    grid: Grid, start_col: int, jumps: int, bonus: int, jump_offsets: Sequence[int]
) -> None:
    if not grid or not grid[0]:
        raise ValueError("the grid needs at least one row and one column")
    if any(len(row) != len(grid[0]) for row in grid):
        raise ValueError("all rows must have the same length")
    if not all(_is_int(value) for row in grid for value in row):
        raise ValueError("every grid value must be an integer")
    # A negative column would silently index from the right end of a row.
    if not _is_int(start_col) or not 0 <= start_col < len(grid[0]):
        raise ValueError(f"start_col is outside the grid: {start_col!r}")
    if not _is_int(jumps) or jumps < 0:
        raise ValueError(f"the number of jumps must be an integer >= 0: {jumps!r}")
    if not _is_int(bonus):
        raise ValueError(f"bonus must be an integer: {bonus!r}")
    if not all(_is_int(offset) for offset in jump_offsets):
        raise ValueError("every jump offset must be an integer")
    if len(set(jump_offsets)) != len(jump_offsets):
        raise ValueError("jump offsets must be distinct")


def _useful_jumps(grid: Grid, max_jumps: int) -> int:
    """Each jump uses two rows, so a larger limit cannot matter."""
    return min(max_jumps, (len(grid) - 1) // 2)


def _moves(
    grid: Grid, r: int, c: int, jumps_left: int, bonus: int, offsets: Sequence[int]
) -> Iterator[tuple[int, int, int, int]]:
    """Yield (next row, next column, jumps left, bonus earned) in tie-rule order."""
    rows, cols = len(grid), len(grid[0])
    if r + 1 < rows:
        for offset in _STEP_OFFSETS:
            nc = c + offset
            if 0 <= nc < cols:
                earned = bonus if grid[r][c] == grid[r + 1][nc] else 0
                yield r + 1, nc, jumps_left, earned
    if jumps_left > 0 and r + 2 < rows:
        for offset in offsets:
            nc = c + offset
            if 0 <= nc < cols:
                yield r + 2, nc, jumps_left - 1, 0


def _row_tables(
    grid: Grid, jumps: int, bonus: int, offsets: Sequence[int]
) -> Iterator[_RowTable]:
    """Yield one table per row, from the bottom row up to row 0.

    Only the two rows below the current one are kept here. A caller that needs
    every table has to store them itself.
    """
    rows, cols = len(grid), len(grid[0])
    # below[0] is the table of row r + 1, and below[1] is the table of row r + 2.
    below: list[_RowTable] = []
    for r in range(rows - 1, -1, -1):
        table: _RowTable = []
        for j in range(jumps + 1):
            line: list[_Entry] = []
            for c in range(cols):
                if r == rows - 1:
                    line.append((grid[r][c], 1))
                    continue
                best: Optional[int] = None
                ways = 0
                for nr, nc, nj, earned in _moves(grid, r, c, j, bonus, offsets):
                    rest, rest_ways = below[nr - r - 1][nj][nc]
                    total = rest + earned
                    if best is None or total > best:
                        best, ways = total, rest_ways
                    elif total == best:
                        ways = (ways + rest_ways) % MOD
                # The step straight down is legal above the bottom row, so best is set.
                assert best is not None
                line.append((grid[r][c] + best, ways))
            table.append(line)
        yield table
        below = [table] + below[:1]


def _start_entry(
    grid: Grid, start_col: int, max_jumps: int, bonus: int, jump_offsets: Sequence[int]
) -> _Entry:
    _check(grid, start_col, max_jumps, bonus, jump_offsets)
    jumps = _useful_jumps(grid, max_jumps)
    table: _RowTable = []
    for table in _row_tables(grid, jumps, bonus, jump_offsets):
        pass  # Only the last table, which belongs to row 0, is needed.
    return table[jumps][start_col]


def best_score(
    grid: Grid,
    start_col: int,
    max_jumps: int,
    bonus: int = 0,
    jump_offsets: Sequence[int] = (0,),
) -> int:
    """Return the largest score of a path that uses at most max_jumps jumps.

    A step between two equal values adds bonus. A jump may change the column by
    any value in jump_offsets. Raise ValueError for invalid input.
    """
    return _start_entry(grid, start_col, max_jumps, bonus, jump_offsets)[0]


def count_best_paths(
    grid: Grid,
    start_col: int,
    max_jumps: int,
    bonus: int = 0,
    jump_offsets: Sequence[int] = (0,),
) -> int:
    """Return the number of different paths with the largest score, modulo MOD.

    Two paths are different when their lists of visited cells differ. Raise
    ValueError for invalid input.
    """
    return _start_entry(grid, start_col, max_jumps, bonus, jump_offsets)[1]


def best_path(
    grid: Grid,
    start_col: int,
    max_jumps: int,
    bonus: int = 0,
    jump_offsets: Sequence[int] = (0,),
) -> list[Cell]:
    """Return the (row, column) cells of a path with the largest score.

    Among several best paths, return the list that is smallest in Python list
    order. Raise ValueError for invalid input.
    """
    _check(grid, start_col, max_jumps, bonus, jump_offsets)
    offsets = sorted(jump_offsets)  # The order of the moves decides ties.
    jumps = _useful_jumps(grid, max_jumps)
    tables = list(_row_tables(grid, jumps, bonus, offsets))
    tables.reverse()  # tables[r] now belongs to row r.

    r, c, j = 0, start_col, jumps
    path = [(r, c)]
    while r < len(grid) - 1:
        needed = tables[r][j][c][0] - grid[r][c]
        # Take the first move that still reaches the best score.
        r, c, j = next(
            (nr, nc, nj)
            for nr, nc, nj, earned in _moves(grid, r, c, j, bonus, offsets)
            if tables[nr][nj][nc][0] + earned == needed
        )
        path.append((r, c))
    return path


def best_score_exact_jumps(grid: Grid, start_col: int, jumps: int) -> Optional[int]:
    """Return the largest score of a path that uses exactly the given number of jumps.

    A jump keeps the column. Return None when no such path exists. Raise
    ValueError for invalid input.
    """
    _check(grid, start_col, jumps, 0, (0,))
    rows, cols = len(grid), len(grid[0])
    if jumps > (rows - 1) // 2:
        return None

    # below1[j][c] and below2[j][c] describe rows r + 1 and r + 2 with exactly j
    # jumps still to make. None marks a state that cannot finish.
    Row = list[list[Optional[int]]]
    below1: Row = []
    below2: Row = []
    for r in range(rows - 1, -1, -1):
        table: Row = []
        for j in range(jumps + 1):
            line: list[Optional[int]] = []
            for c in range(cols):
                if r == rows - 1:
                    line.append(grid[r][c] if j == 0 else None)
                    continue
                options = [
                    below1[j][c + offset]
                    for offset in _STEP_OFFSETS
                    if 0 <= c + offset < cols
                ]
                if j > 0 and r + 2 < rows:
                    options.append(below2[j - 1][c])
                reachable = [value for value in options if value is not None]
                line.append(grid[r][c] + max(reachable) if reachable else None)
            table.append(line)
        below1, below2 = table, below1
    return below1[jumps][start_col]


def best_score_neighbor_bonus(
    grid: Grid, start_col: int, max_jumps: int, bonus: int
) -> int:
    """Return the largest score when equal neighbors in the grid add a bonus.

    Each visited cell adds bonus once for every cell directly above, below, left
    or right of it with the same value, on the path or not. Raise ValueError for
    invalid input.
    """
    _check(grid, start_col, max_jumps, bonus, (0,))
    rows, cols = len(grid), len(grid[0])

    def equal_neighbors(r: int, c: int) -> int:
        around = ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
        return sum(
            0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == grid[r][c]
            for nr, nc in around
        )

    # The bonus of a cell does not depend on the path, so it joins the cell value.
    worth = [
        [grid[r][c] + bonus * equal_neighbors(r, c) for c in range(cols)]
        for r in range(rows)
    ]
    return best_score(worth, start_col, max_jumps)

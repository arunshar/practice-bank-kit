"""p136: count the paths that take a ball out of a grid, with variants."""

from __future__ import annotations

from typing import List, Sequence

MOD = 10**9 + 7
_MOVES = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _check_int(name: str, value: object, low: int) -> None:
    """Raise ValueError unless value is an int of at least low."""
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise ValueError(f"{name} must be an int of at least {low}")


def _check_arguments(m: int, n: int, max_move: int, row: int, column: int) -> None:
    _check_int("m", m, 1)
    _check_int("n", n, 1)
    _check_int("max_move", max_move, 0)
    _check_int("start_row", row, 0)
    _check_int("start_column", column, 0)
    if row >= m or column >= n:
        raise ValueError("the first cell must lie inside the grid")


def count_exit_paths(
    m: int, n: int, max_move: int, start_row: int, start_column: int
) -> int:
    """Return how many paths leave the grid in at most max_move moves, modulo MOD.

    Raise ValueError for a bad size, move limit or first cell.
    """
    _check_arguments(m, n, max_move, start_row, start_column)
    # ways[r][c] is the number of paths that are on cell (r, c) after the moves
    # made so far and have never left the grid.
    ways = [[0] * n for _ in range(m)]
    ways[start_row][start_column] = 1
    total = 0
    for _ in range(max_move):
        following = [[0] * n for _ in range(m)]
        for r in range(m):
            for c in range(n):
                count = ways[r][c]
                if count == 0:
                    continue
                for dr, dc in _MOVES:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < m and 0 <= nc < n:
                        following[nr][nc] = (following[nr][nc] + count) % MOD
                    else:
                        total = (total + count) % MOD
        ways = following
    return total


def count_exit_paths_everywhere(m: int, n: int, max_move: int) -> List[List[int]]:
    """Return an m by n table whose entry (r, c) is the answer for that first cell.

    Every entry is modulo MOD. Raise ValueError for a bad size or move limit.
    """
    _check_arguments(m, n, max_move, 0, 0)
    # best[r][c] is the answer for the moves allowed so far. It starts at 0 moves.
    best = [[0] * n for _ in range(m)]
    for _ in range(max_move):
        longer = [[0] * n for _ in range(m)]
        for r in range(m):
            for c in range(n):
                count = 0
                for dr, dc in _MOVES:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < m and 0 <= nc < n:
                        count += best[nr][nc]  # one move is used, the rest remain
                    else:
                        count += 1  # the path ends here
                longer[r][c] = count % MOD
        best = longer
    return best


def count_exit_paths_with_walls(
    grid: Sequence[str], max_move: int, start_row: int, start_column: int
) -> int:
    """Return how many paths leave the grid in at most max_move moves, modulo MOD.

    A "#" cell cannot be entered and a "." cell is free. Raise ValueError for a bad
    grid, move limit or first cell, or when the first cell is a wall.
    """
    if len(grid) == 0 or any(len(row) != len(grid[0]) for row in grid):
        raise ValueError("the grid needs rows of one length")
    if any(cell not in ".#" for row in grid for cell in row):
        raise ValueError("a cell must be '.' or '#'")
    m, n = len(grid), len(grid[0])
    _check_arguments(m, n, max_move, start_row, start_column)
    if grid[start_row][start_column] == "#":
        raise ValueError("the first cell must be free")

    # Keep only the cells that hold at least one path.
    ways = {(start_row, start_column): 1}
    total = 0
    for _ in range(max_move):
        following: dict[tuple[int, int], int] = {}
        for (r, c), count in ways.items():
            for dr, dc in _MOVES:
                nr, nc = r + dr, c + dc
                if not (0 <= nr < m and 0 <= nc < n):
                    total = (total + count) % MOD
                elif grid[nr][nc] == ".":
                    following[nr, nc] = (following.get((nr, nc), 0) + count) % MOD
        ways = following
    return total


def count_exit_paths_huge_limit(
    m: int, n: int, max_move: int, start_row: int, start_column: int
) -> int:
    """Return the same number as count_exit_paths when max_move is very large.

    The grid should have at most about 16 cells. Raise ValueError for a bad size,
    move limit or first cell.
    """
    _check_arguments(m, n, max_move, start_row, start_column)
    outside = m * n  # one extra state that collects every path that has left
    size = outside + 1
    step = [[0] * size for _ in range(size)]  # step[a][b]: ways from a to b in one move
    step[outside][outside] = 1  # a finished path stays finished
    for r in range(m):
        for c in range(n):
            for dr, dc in _MOVES:
                nr, nc = r + dr, c + dc
                inside = 0 <= nr < m and 0 <= nc < n
                step[r * n + c][nr * n + nc if inside else outside] += 1

    ways = [0] * size
    ways[start_row * n + start_column] = 1
    left = max_move
    while left:
        if left & 1:
            ways = [sum(ways[a] * step[a][b] for a in range(size)) % MOD
                    for b in range(size)]
        left >>= 1
        if left:
            columns = list(zip(*step))
            step = [[sum(x * y for x, y in zip(row, column)) % MOD
                     for column in columns] for row in step]
    return ways[outside]

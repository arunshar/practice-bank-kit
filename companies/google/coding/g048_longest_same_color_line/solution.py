"""g048: Longest same-color straight line in a grid.

The base solution runs a dynamic program over four directions per cell.
Each direction keeps the length of the run that ends at the current cell.
Only the previous row is stored, so extra space is O(cols).
"""

from __future__ import annotations

from collections import deque
from typing import Dict, Hashable, Iterable, List, Optional, Sequence, Tuple

Grid = Sequence[Sequence[Hashable]]
Cell = Tuple[int, int]


def longest_line(grid: Grid) -> int:
    """Return the longest run of equal colors along a row, column or diagonal.

    An empty grid (no rows, or rows with no cells) returns 0.
    Time is O(rows * cols) and extra space is O(cols).
    """
    return longest_line_streaming(grid)


def longest_line_streaming(rows: Iterable[Sequence[Hashable]]) -> int:
    """Same answer as longest_line, but reads one row at a time.

    The function never stores more than the previous row and its run
    lengths, so it suits a grid that arrives as a stream of rows.
    All rows must have the same length.
    """
    best = 0
    prev_row: Optional[Sequence[Hashable]] = None
    # Run lengths for the previous row: vertical, down-right, down-left.
    prev_v: List[int] = []
    prev_d: List[int] = []
    prev_a: List[int] = []
    width = -1
    for row in rows:
        n = len(row)
        if width == -1:
            width = n
        elif n != width:
            raise ValueError("all rows must have the same length")
        cur_v = [1] * n
        cur_d = [1] * n
        cur_a = [1] * n
        h = 0  # horizontal run ending at column c
        for c in range(n):
            color = row[c]
            # Horizontal: extend from the left neighbor in this row.
            h = h + 1 if c > 0 and row[c - 1] == color else 1
            if prev_row is not None:
                # Vertical: extend from the cell directly above.
                if prev_row[c] == color:
                    cur_v[c] = prev_v[c] + 1
                # Down-right diagonal: extend from the upper-left cell.
                if c > 0 and prev_row[c - 1] == color:
                    cur_d[c] = prev_d[c - 1] + 1
                # Down-left diagonal: extend from the upper-right cell.
                if c + 1 < n and prev_row[c + 1] == color:
                    cur_a[c] = prev_a[c + 1] + 1
            best = max(best, h, cur_v[c], cur_d[c], cur_a[c])
        prev_row, prev_v, prev_d, prev_a = row, cur_v, cur_d, cur_a
    return best


# Direction vectors used by the endpoint and per-color variants.
_DIRS: Tuple[Cell, ...] = ((0, 1), (1, 0), (1, 1), (1, -1))


def longest_line_with_endpoints(grid: Grid) -> Tuple[int, Optional[Cell], Optional[Cell]]:
    """Return (length, start, end) for one longest line.

    start and end are (row, col) cells and both are None for an empty grid.
    Ties keep the first line found in row-major order of the end cell,
    checking directions in the order horizontal, vertical, down-right, down-left.
    Uses O(rows * cols) space so it can walk back to the start cell.
    """
    if not grid or not grid[0]:
        return 0, None, None
    rows, cols = len(grid), len(grid[0])
    # run[k][r][c] is the run length ending at (r, c) in direction k.
    run = [[[0] * cols for _ in range(rows)] for _ in _DIRS]
    best, best_end, best_dir = 0, (0, 0), 0
    for r in range(rows):
        for c in range(cols):
            for k, (dr, dc) in enumerate(_DIRS):
                pr, pc = r - dr, c - dc
                if 0 <= pr < rows and 0 <= pc < cols and grid[pr][pc] == grid[r][c]:
                    run[k][r][c] = run[k][pr][pc] + 1
                else:
                    run[k][r][c] = 1
                if run[k][r][c] > best:
                    best, best_end, best_dir = run[k][r][c], (r, c), k
    dr, dc = _DIRS[best_dir]
    start = (best_end[0] - dr * (best - 1), best_end[1] - dc * (best - 1))
    return best, start, best_end


def longest_line_per_color(grid: Grid) -> Dict[Hashable, int]:
    """Return the longest straight run for every color that appears."""
    out: Dict[Hashable, int] = {}
    if not grid or not grid[0]:
        return out
    rows, cols = len(grid), len(grid[0])
    prev: List[List[int]] = [[0] * cols for _ in _DIRS]
    for r in range(rows):
        cur: List[List[int]] = [[1] * cols for _ in _DIRS]
        for c in range(cols):
            color = grid[r][c]
            for k, (dr, dc) in enumerate(_DIRS):
                pr, pc = r - dr, c - dc
                if 0 <= pr < rows and 0 <= pc < cols and grid[pr][pc] == color:
                    # dr is 0 (same row) or 1 (previous row).
                    cur[k][c] = (cur[k][pc] if dr == 0 else prev[k][pc]) + 1
                out[color] = max(out.get(color, 0), cur[k][c])
        prev = cur
    return out


def longest_line_of_color(grid: Grid, color: Hashable) -> int:
    """Return the longest straight run made only of the given color (0 if absent)."""
    return longest_line_per_color(grid).get(color, 0)


def largest_connected_region(grid: Grid, diagonal: bool = False) -> int:
    """Contrast variant: size of the largest same-color connected region.

    Paths may turn. Neighbors are 4-connected by default and 8-connected
    when diagonal is True. Uses BFS in O(rows * cols) time and space.
    """
    if not grid or not grid[0]:
        return 0
    rows, cols = len(grid), len(grid[0])
    steps = [(0, 1), (1, 0), (0, -1), (-1, 0)]
    if diagonal:
        steps += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    seen = [[False] * cols for _ in range(rows)]
    best = 0
    for r in range(rows):
        for c in range(cols):
            if seen[r][c]:
                continue
            seen[r][c] = True
            color, size, queue = grid[r][c], 0, deque([(r, c)])
            while queue:
                x, y = queue.popleft()
                size += 1
                for dx, dy in steps:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < rows and 0 <= ny < cols and not seen[nx][ny] and grid[nx][ny] == color:
                        seen[nx][ny] = True
                        queue.append((nx, ny))
            best = max(best, size)
    return best


def parse_rows(lines: Sequence[str]) -> List[List[str]]:
    """Turn rows like "R R R G" into a list of lists of color strings."""
    return [line.split() for line in lines]

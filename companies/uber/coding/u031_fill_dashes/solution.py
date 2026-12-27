"""u031: fill each dash in a grid with a neighboring letter, plus variants."""

from __future__ import annotations

from collections import deque
from typing import Iterable, Iterator, Optional, Sequence

DASH = "-"

Grid = list[list[str]]


def _checked_row(row: Iterable[str], width: Optional[int]) -> list[str]:
    """Return a copy of the row. Raise ValueError when it is not valid."""
    copy = list(row)
    if width is not None and len(copy) != width:
        raise ValueError("all rows must have the same length")
    for cell in copy:
        is_letter = isinstance(cell, str) and len(cell) == 1 and cell.isalpha()
        if cell != DASH and not is_letter:
            raise ValueError(f"a cell must be a dash or one letter, got {cell!r}")
    return copy


def _checked_copy(grid: Sequence[Sequence[str]]) -> Grid:
    width = len(grid[0]) if grid else None
    return [_checked_row(row, width) for row in grid]


def _neighbors(grid: Grid, row: int, col: int) -> Iterator[tuple[int, int]]:
    """Yield the side neighbors inside the grid. No index is ever negative."""
    if row > 0:
        yield row - 1, col
    if row + 1 < len(grid):
        yield row + 1, col
    if col > 0:
        yield row, col - 1
    if col + 1 < len(grid[0]):
        yield row, col + 1


def fill_adjacent(grid: Sequence[Sequence[str]]) -> Grid:
    """Return a new grid where each dash holds a letter from a side neighbor.

    Any original neighboring letter is allowed. A dash with no neighboring
    letter stays a dash. Raise ValueError when the grid is not valid. The
    input does not change.
    """
    original = _checked_copy(grid)
    result = [row[:] for row in original]
    for r, row in enumerate(original):
        for c, cell in enumerate(row):
            if cell != DASH:
                continue
            # Read from the original, so a filled cell is never a source.
            for nr, nc in _neighbors(original, r, c):
                if original[nr][nc] != DASH:
                    result[r][c] = original[nr][nc]
                    break
    return result


def fill_adjacent_smallest(grid: Sequence[Sequence[str]]) -> Grid:
    """Return a new grid where each dash holds its smallest neighboring letter.

    Only original letters at a side neighbor count. A dash with no neighboring
    letter stays a dash. Raise ValueError when the grid is not valid. The
    input does not change.
    """
    original = _checked_copy(grid)
    result = [row[:] for row in original]
    for r, row in enumerate(original):
        for c, cell in enumerate(row):
            if cell == DASH:
                around = (original[nr][nc] for nr, nc in _neighbors(original, r, c))
                result[r][c] = min((x for x in around if x != DASH), default=DASH)
    return result


def fill_nearest(grid: Sequence[Sequence[str]]) -> Grid:
    """Return a new grid where each dash holds a letter at the least distance.

    Distance is the Manhattan distance to an original letter, and any letter
    is allowed on a tie. A grid with no letters stays the same. Raise
    ValueError when the grid is not valid. The input does not change.
    """
    result = _checked_copy(grid)
    queue = deque(
        (r, c) for r, row in enumerate(result) for c, x in enumerate(row) if x != DASH
    )
    while queue:
        r, c = queue.popleft()
        for nr, nc in _neighbors(result, r, c):
            # A dash also means "not reached yet", so no visited set is needed.
            if result[nr][nc] == DASH:
                result[nr][nc] = result[r][c]
                queue.append((nr, nc))
    return result


def fill_nearest_smallest(grid: Sequence[Sequence[str]]) -> Grid:
    """Return a new grid where each dash holds its nearest letter.

    Distance is the Manhattan distance to an original letter. On a tie, the
    smallest letter is used. A grid with no letters stays the same. Raise
    ValueError when the grid is not valid. The input does not change.
    """
    result = _checked_copy(grid)
    distance = [[-1 if x == DASH else 0 for x in row] for row in result]
    queue = deque(
        (r, c) for r, row in enumerate(result) for c, x in enumerate(row) if x != DASH
    )
    while queue:
        r, c = queue.popleft()
        for nr, nc in _neighbors(result, r, c):
            if distance[nr][nc] == -1:
                distance[nr][nc] = distance[r][c] + 1
                result[nr][nc] = result[r][c]
                queue.append((nr, nc))
            elif distance[nr][nc] == distance[r][c] + 1:
                # Another nearest route. The cell waits in the queue until its
                # whole previous layer is done, so its letter can still improve.
                result[nr][nc] = min(result[nr][nc], result[r][c])
    return result


def fill_rows_smallest(rows: Iterable[Iterable[str]]) -> Iterator[list[str]]:
    """Yield the rows of fill_adjacent_smallest in order, from a row stream.

    Row i is yielded before row i + 2 is read. Raise ValueError when a row
    that was just read is not valid. The input rows do not change.
    """
    above: Optional[list[str]] = None
    current: Optional[list[str]] = None
    for raw in rows:
        below = _checked_row(raw, None if current is None else len(current))
        if current is not None:
            yield _filled_row(above, current, below)
        above, current = current, below
    if current is not None:
        yield _filled_row(above, current, None)


def _filled_row(
    above: Optional[list[str]], current: list[str], below: Optional[list[str]]
) -> list[str]:
    """Return the current row after filling, given the original rows around it."""
    window = [row for row in (above, current, below) if row is not None]
    middle = 0 if above is None else 1
    filled = current[:]
    for c, cell in enumerate(current):
        if cell == DASH:
            around = (window[nr][nc] for nr, nc in _neighbors(window, middle, c))
            filled[c] = min((x for x in around if x != DASH), default=DASH)
    return filled

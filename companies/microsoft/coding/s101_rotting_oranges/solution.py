"""Reference solution for s101: rotting oranges."""

from __future__ import annotations

from typing import Iterable, Sequence

EMPTY = 0
FRESH = 1
ROTTEN = 2

NEVER = -1
NO_ORANGE = -2

_STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _is_int(value: object) -> bool:
    """Return True for a real integer, and False for a boolean."""
    return isinstance(value, int) and not isinstance(value, bool)


def _shape(grid: Sequence[Sequence[int]]) -> tuple[int, int]:
    """Validate the grid and return (rows, cols)."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for cell in row:
            if not _is_int(cell) or cell not in (EMPTY, FRESH, ROTTEN):
                raise ValueError(f"cell must be 0, 1 or 2, got {cell!r}")
    return rows, cols


def minutes_until_all_rotten(grid: Sequence[Sequence[int]]) -> int:
    """Return the number of minutes until no fresh orange is left.

    Return 0 when no orange is fresh at the start, and -1 when some orange
    stays fresh forever. Raise ValueError for rows of unequal length or for a
    cell other than the integers 0, 1 and 2. Do not change the grid.
    """
    rows, cols = _shape(grid)
    state = [list(row) for row in grid]  # work on a copy
    fresh = sum(row.count(FRESH) for row in state)
    # Every rotten orange is a source, so all of them start in layer 0.
    frontier = [
        (r, c) for r in range(rows) for c in range(cols) if state[r][c] == ROTTEN
    ]
    minutes = 0
    # Testing `fresh` avoids counting a last minute in which nothing rots.
    while frontier and fresh:
        minutes += 1
        next_frontier: list[tuple[int, int]] = []
        for row, col in frontier:
            for dr, dc in _STEPS:
                r, c = row + dr, col + dc
                if 0 <= r < rows and 0 <= c < cols and state[r][c] == FRESH:
                    state[r][c] = ROTTEN  # mark now, so it joins only once
                    fresh -= 1
                    next_frontier.append((r, c))
        frontier = next_frontier
    return minutes if fresh == 0 else -1


def rot_minutes(grid: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return a table with the minute in which each orange becomes rotten.

    An orange that is rotten at the start gets 0, an orange that stays fresh
    gets NEVER, and an empty cell gets NO_ORANGE. Return a table with the same
    shape as the grid. Raise ValueError for rows of unequal length or for a
    cell other than the integers 0, 1 and 2. Do not change the grid.
    """
    rows, cols = _shape(grid)
    start_value = {EMPTY: NO_ORANGE, FRESH: NEVER, ROTTEN: 0}
    minute_of = [[start_value[cell] for cell in row] for row in grid]
    frontier = [
        (r, c) for r in range(rows) for c in range(cols) if grid[r][c] == ROTTEN
    ]
    minute = 0
    while frontier:
        minute += 1
        next_frontier: list[tuple[int, int]] = []
        for row, col in frontier:
            for dr, dc in _STEPS:
                r, c = row + dr, col + dc
                if 0 <= r < rows and 0 <= c < cols and minute_of[r][c] == NEVER:
                    minute_of[r][c] = minute
                    next_frontier.append((r, c))
        frontier = next_frontier
    return minute_of


def _cell_set(cells: Iterable[tuple[int, int]]) -> set[tuple[int, int]]:
    """Validate (row, col) pairs and return them as a set."""
    result: set[tuple[int, int]] = set()
    for cell in cells:
        try:
            row, col = cell
        except (TypeError, ValueError):
            raise ValueError(f"expected a (row, col) pair, got {cell!r}") from None
        if not _is_int(row) or not _is_int(col) or row < 0 or col < 0:
            raise ValueError(f"coordinates must be integers >= 0, got {cell!r}")
        result.add((row, col))
    return result


def minutes_from_cells(
    fresh_cells: Iterable[tuple[int, int]], rotten_cells: Iterable[tuple[int, int]]
) -> int:
    """Return the same minute count for a crate given only by its oranges.

    Each argument lists (row, col) pairs, and every other cell is empty. A pair
    that repeats inside one argument counts once. Return 0 when no orange is
    fresh, and -1 when some orange stays fresh forever. Raise ValueError when a
    pair is in both arguments, when a coordinate is negative, or when an entry
    is not a pair of integers.
    """
    fresh = _cell_set(fresh_cells)
    rotten = _cell_set(rotten_cells)
    if fresh & rotten:
        raise ValueError("a cell cannot be both fresh and rotten")
    frontier = list(rotten)
    minutes = 0
    while frontier and fresh:
        minutes += 1
        next_frontier: list[tuple[int, int]] = []
        for row, col in frontier:
            for dr, dc in _STEPS:
                cell = (row + dr, col + dc)
                if cell in fresh:
                    fresh.remove(cell)
                    next_frontier.append(cell)
        frontier = next_frontier
    return -1 if fresh else minutes

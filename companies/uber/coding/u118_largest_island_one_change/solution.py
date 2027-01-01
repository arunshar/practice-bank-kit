"""u118: largest island after turning at most one water cell into land."""
from __future__ import annotations

from typing import List, Optional, Sequence, Set, Tuple

Cell = Tuple[int, int]
Grid = Sequence[Sequence[int]]

_SIDES = ((-1, 0), (1, 0), (0, -1), (0, 1))
_SIDES_AND_CORNERS = _SIDES + ((-1, -1), (-1, 1), (1, -1), (1, 1))
_WATER = -1


def _check_grid(grid: Grid) -> Tuple[int, int]:
    """Validate the grid and return (rows, columns)."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for row in grid:
        if len(row) != cols:
            raise ValueError("every row must have the same length")
        for value in row:
            if value != 0 and value != 1:
                raise ValueError("every cell must be 0 or 1")
    return rows, cols


def _label_islands(grid: Grid, steps: Sequence[Cell]) -> Tuple[List[List[int]], List[int]]:
    """Return (label of each cell, area of each label). Water has the label -1."""
    rows, cols = _check_grid(grid)
    label = [[_WATER] * cols for _ in range(rows)]
    areas: List[int] = []
    for start_row in range(rows):
        for start_col in range(cols):
            if grid[start_row][start_col] == 0 or label[start_row][start_col] != _WATER:
                continue
            island = len(areas)
            label[start_row][start_col] = island
            # The list is both the island and the work queue. A cell gets its
            # label when it is added, so it is added exactly once.
            cells = [(start_row, start_col)]
            for row, col in cells:
                for d_row, d_col in steps:
                    r, c = row + d_row, col + d_col
                    if (
                        0 <= r < rows
                        and 0 <= c < cols
                        and grid[r][c] == 1
                        and label[r][c] == _WATER
                    ):
                        label[r][c] = island
                        cells.append((r, c))
            areas.append(len(cells))
    return label, areas


def _best_change(grid: Grid, steps: Sequence[Cell]) -> Tuple[int, Optional[Cell]]:
    """Return (largest area, cell to change). The cell is None without water."""
    label, areas = _label_islands(grid, steps)
    rows = len(label)
    cols = len(label[0]) if rows else 0
    best, best_cell = max(areas, default=0), None
    for row in range(rows):
        for col in range(cols):
            if label[row][col] != _WATER:
                continue
            # A set, because one island can touch this cell on several sides.
            touching: Set[int] = set()
            for d_row, d_col in steps:
                r, c = row + d_row, col + d_col
                if 0 <= r < rows and 0 <= c < cols and label[r][c] != _WATER:
                    touching.add(label[r][c])
            area = 1 + sum(areas[island] for island in touching)
            if area > best:  # strict, so the first cell in reading order keeps a tie
                best, best_cell = area, (row, col)
    return best, best_cell


def largest_island(grid: Grid) -> int:
    """Return the largest island area after turning at most one 0 into a 1.

    Land cells are joined when they share a side. Raise ValueError when the rows
    differ in length or a cell is not 0 or 1. The grid is not changed.
    """
    return _best_change(grid, _SIDES)[0]


def best_cell_to_change(grid: Grid) -> Optional[Cell]:
    """Return the (row, column) of the 0 whose change gives the largest island.

    On a tie, return the smallest pair. Return None when the grid has no 0. The
    input rules are the same as for largest_island.
    """
    return _best_change(grid, _SIDES)[1]


def largest_island_with_corners(grid: Grid) -> int:
    """Return the same value as largest_island when a shared corner also joins cells."""
    return _best_change(grid, _SIDES_AND_CORNERS)[0]

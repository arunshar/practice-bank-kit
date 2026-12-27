"""Reference solution for m033: largest island area in a grid."""
from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence, Tuple

Cell = Tuple[int, int]

_SIDES = ((-1, 0), (1, 0), (0, -1), (0, 1))
_SIDES_AND_CORNERS = _SIDES + ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _check_row(row: Sequence[int], width: int) -> None:
    if len(row) != width:
        raise ValueError("every row must have the same length")
    for value in row:
        if value != 0 and value != 1:
            raise ValueError("every cell must be 0 or 1")


def _check_grid(grid: Sequence[Sequence[int]]) -> Tuple[int, int]:
    """Validate the grid and return (rows, columns)."""
    if len(grid) == 0:
        return 0, 0
    width = len(grid[0])
    for row in grid:
        _check_row(row, width)
    return len(grid), width


def _islands(
    grid: Sequence[Sequence[int]], steps: Sequence[Cell]
) -> Iterable[List[Cell]]:
    """Yield the cells of each island, by first cell in row-major order."""
    rows, cols = _check_grid(grid)
    seen = [bytearray(cols) for _ in range(rows)]
    for start_row in range(rows):
        for start_col in range(cols):
            if grid[start_row][start_col] != 1 or seen[start_row][start_col]:
                continue
            seen[start_row][start_col] = 1
            # The list is both the island and the work queue. A cell is marked
            # when it is added, so it is added exactly once.
            cells = [(start_row, start_col)]
            for row, col in cells:
                for d_row, d_col in steps:
                    r, c = row + d_row, col + d_col
                    if (
                        0 <= r < rows
                        and 0 <= c < cols
                        and grid[r][c] == 1
                        and not seen[r][c]
                    ):
                        seen[r][c] = 1
                        cells.append((r, c))
            yield cells


def max_area_of_island(grid: Sequence[Sequence[int]]) -> int:
    """Return the number of cells in the largest island, or 0 without land.

    Land cells (1) are joined when they share a side. Raise ValueError when the
    rows differ in length or a cell is not 0 or 1. Do not change the grid.
    """
    return max((len(cells) for cells in _islands(grid, _SIDES)), default=0)


def max_area_eight_way(grid: Sequence[Sequence[int]]) -> int:
    """Return the largest island area when a shared corner also joins cells.

    The input rules are the same as for max_area_of_island.
    """
    return max((len(cells) for cells in _islands(grid, _SIDES_AND_CORNERS)), default=0)


def largest_island_cells(grid: Sequence[Sequence[int]]) -> List[Cell]:
    """Return the sorted (row, column) pairs of a largest island.

    On a tie, return the island whose smallest pair comes first. Return an empty
    list without land. The input rules are the same as for max_area_of_island.
    """
    best: List[Cell] = []
    for cells in _islands(grid, _SIDES):
        if len(cells) > len(best):  # strict, so the earlier island keeps a tie
            best = cells
    return sorted(best)


def max_area_after_one_flip(grid: Sequence[Sequence[int]]) -> int:
    """Return the largest island area after turning at most one 0 into a 1.

    Return 0 for a grid without cells. The input rules are the same as for
    max_area_of_island, and the grid itself is not changed.
    """
    rows, cols = _check_grid(grid)
    label = [[-1] * cols for _ in range(rows)]  # -1 means water
    areas: List[int] = []
    for cells in _islands(grid, _SIDES):
        for row, col in cells:
            label[row][col] = len(areas)
        areas.append(len(cells))

    best = max(areas, default=0)  # the choice to flip nothing
    for row in range(rows):
        for col in range(cols):
            if label[row][col] != -1:
                continue
            touching = set()  # a set, because one island can touch on many sides
            for d_row, d_col in _SIDES:
                r, c = row + d_row, col + d_col
                if 0 <= r < rows and 0 <= c < cols and label[r][c] != -1:
                    touching.add(label[r][c])
            best = max(best, 1 + sum(areas[i] for i in touching))
    return best


def _find(parent: List[int], node: int) -> int:
    while parent[node] != node:
        parent[node] = parent[parent[node]]  # path halving
        node = parent[node]
    return node


def _union(parent: List[int], area: List[int], a: int, b: int) -> int:
    """Join two groups, keep the total area at the root, and return the root."""
    a, b = _find(parent, a), _find(parent, b)
    if a == b:
        return a
    if area[a] < area[b]:
        a, b = b, a
    parent[b] = a
    area[a] += area[b]
    return a


def max_area_from_rows(rows: Iterable[Sequence[int]]) -> int:
    """Return the largest island area of a grid whose rows arrive in order.

    The iterable can be read only once, and the full grid must not be stored.
    Raise ValueError on reaching a row of a different length or a cell that is
    not 0 or 1. Return 0 when there are no rows.
    """
    best = 0
    width: Optional[int] = None
    above: List[int] = []  # group id of each cell in the previous row, or -1
    open_areas: List[int] = []  # area so far of each group in the previous row
    for row in rows:
        if width is None:
            width = len(row)
            above = [-1] * width
        _check_row(row, width)

        parent = list(range(len(open_areas)))
        area = open_areas
        current = [-1] * width
        for col, value in enumerate(row):
            if value != 1:
                continue
            group = len(parent)
            parent.append(group)
            area.append(1)
            if above[col] != -1:
                group = _union(parent, area, group, above[col])
            if col > 0 and current[col - 1] != -1:
                group = _union(parent, area, group, current[col - 1])
            current[col] = group
            best = max(best, area[group])

        # Keep only the groups that reach this row, and renumber them from 0.
        # The other groups are closed, and best already covers them.
        new_id: Dict[int, int] = {}
        open_areas = []
        for col in range(width):
            if current[col] == -1:
                continue
            root = _find(parent, current[col])
            if root not in new_id:
                new_id[root] = len(open_areas)
                open_areas.append(area[root])
            current[col] = new_id[root]
        above = current
    return best


def max_area_after_additions(
    rows: int, cols: int, positions: Iterable[Cell]
) -> List[int]:
    """Return the largest island area after each land cell is added.

    The rows by cols grid starts as all water. Adding an existing land cell
    changes nothing but still reports an answer. Raise ValueError for a negative
    grid size or for a position outside the grid.
    """
    if rows < 0 or cols < 0:
        raise ValueError("the grid size must not be negative")
    group_of: Dict[Cell, int] = {}
    parent: List[int] = []
    area: List[int] = []
    best = 0
    answers: List[int] = []
    for row, col in positions:
        if not (0 <= row < rows and 0 <= col < cols):
            raise ValueError("position is outside the grid")
        if (row, col) not in group_of:
            group = len(parent)
            group_of[(row, col)] = group
            parent.append(group)
            area.append(1)
            for d_row, d_col in _SIDES:
                other = group_of.get((row + d_row, col + d_col))
                if other is not None:
                    group = _union(parent, area, group, other)
            best = max(best, area[group])
        answers.append(best)
    return answers

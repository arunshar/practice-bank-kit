"""a127: shortest path to a treasure in a grid, with three variants."""

from __future__ import annotations

from collections import deque
from typing import Iterator, Sequence

SAFE = "O"
DANGER = "D"
TREASURE = "X"
START = "S"
UNREACHABLE = -1

Cell = tuple[int, int]
Grid = Sequence[Sequence[str]]


def min_steps_to_treasure(grid: Grid) -> int:
    """Return the fewest steps from the top-left cell to the one treasure.

    Dangerous cells may not be entered. Return -1 when no route exists.
    Raise ValueError for a malformed grid.
    """
    _find_single_treasure(grid)
    return _fewest_steps(grid, [(0, 0)])


def shortest_route(grid: Grid) -> list[Cell]:
    """Return the (row, column) cells of one shortest route to the treasure.

    The list starts with (0, 0) and ends with the treasure. Return an empty
    list when no route exists. Raise ValueError for a malformed grid.
    """
    treasure = _find_single_treasure(grid)
    # came_from doubles as the visited set.
    came_from: dict[Cell, Cell | None] = {(0, 0): None}
    queue: deque[Cell] = deque([(0, 0)])
    while queue and treasure not in came_from:
        cell = queue.popleft()
        for neighbor in _neighbors(grid, cell):
            if neighbor in came_from or grid[neighbor[0]][neighbor[1]] == DANGER:
                continue
            came_from[neighbor] = cell
            queue.append(neighbor)

    if treasure not in came_from:
        return []
    # Walk back from the treasure, then turn the list around.
    route: list[Cell] = []
    current: Cell | None = treasure
    while current is not None:
        route.append(current)
        current = came_from[current]
    route.reverse()
    return route


def min_steps_from_any_start(grid: Grid) -> int:
    """Return the fewest steps from any 'S' cell to any 'X' cell.

    Dangerous cells may not be entered. Return -1 when no route exists.
    Raise ValueError for a malformed grid or a missing 'S' or 'X'.
    """
    _check_grid(grid, SAFE + DANGER + TREASURE + START)
    starts = _cells_with(grid, START)
    if not starts:
        raise ValueError("the grid needs at least one start")
    if not _cells_with(grid, TREASURE):
        raise ValueError("the grid needs at least one treasure")
    return _fewest_steps(grid, starts)


def min_steps_with_crossings(grid: Grid, max_crossings: int) -> int:
    """Return the fewest steps to the treasure with limited dangerous entries.

    At most max_crossings entries into dangerous cells are allowed in total.
    Return -1 when no route exists. Raise ValueError for a malformed grid or
    when max_crossings is not a non-negative integer.
    """
    if type(max_crossings) is not int or max_crossings < 0:
        raise ValueError("max_crossings must be a non-negative integer")
    treasure = _find_single_treasure(grid)

    # A route that only moves down and right has this many steps, and it has
    # direct - 1 cells between its ends. With that many crossings nothing can
    # block it, and no route is shorter.
    direct = treasure[0] + treasure[1]
    if max_crossings >= direct - 1:
        return direct

    # most_left[r][c] is the largest number of unused crossings with which we
    # have reached the cell so far. -1 means that we have not reached it.
    most_left = [[-1] * len(grid[0]) for _ in grid]
    most_left[0][0] = max_crossings
    queue: deque[tuple[Cell, int, int]] = deque([((0, 0), max_crossings, 0)])
    while queue:
        cell, left, steps = queue.popleft()
        for neighbor in _neighbors(grid, cell):
            row, col = neighbor
            left_after = left - (grid[row][col] == DANGER)
            # An earlier visit was no later and had at least as many crossings
            # left, so it can do everything that this visit can do. The same
            # test rejects left_after == -1.
            if left_after <= most_left[row][col]:
                continue
            if neighbor == treasure:
                return steps + 1
            most_left[row][col] = left_after
            queue.append((neighbor, left_after, steps + 1))
    return UNREACHABLE


def _fewest_steps(grid: Grid, starts: list[Cell]) -> int:
    """Breadth-first search from all starts at once, one distance at a time."""
    seen = [[False] * len(grid[0]) for _ in grid]
    for row, col in starts:
        seen[row][col] = True
    layer = starts  # every cell at exactly `steps` steps
    steps = 0
    while layer:
        next_layer: list[Cell] = []
        for cell in layer:
            if grid[cell[0]][cell[1]] == TREASURE:
                return steps
            for row, col in _neighbors(grid, cell):
                if seen[row][col] or grid[row][col] == DANGER:
                    continue
                seen[row][col] = True  # mark now, so it is queued only once
                next_layer.append((row, col))
        layer = next_layer
        steps += 1
    return UNREACHABLE


def _neighbors(grid: Grid, cell: Cell) -> Iterator[Cell]:
    """Yield the up, down, left and right neighbors inside the grid."""
    row, col = cell
    if row > 0:
        yield row - 1, col
    if row + 1 < len(grid):
        yield row + 1, col
    if col > 0:
        yield row, col - 1
    if col + 1 < len(grid[0]):
        yield row, col + 1


def _cells_with(grid: Grid, letter: str) -> list[Cell]:
    return [
        (r, c)
        for r, row in enumerate(grid)
        for c, value in enumerate(row)
        if value == letter
    ]


def _check_grid(grid: Grid, letters: str) -> None:
    """Raise ValueError unless grid is a rectangle of the given letters."""
    if not isinstance(grid, (list, tuple)) or not grid:
        raise ValueError("the grid must be a non-empty list of rows")
    allowed = tuple(letters)  # a tuple, so "" and "OD" do not count as members
    for row in grid:
        if not isinstance(row, (str, list, tuple)) or not row:
            raise ValueError("each row must be a non-empty string or list")
        if len(row) != len(grid[0]):
            raise ValueError("all rows must have the same length")
        for value in row:
            if value not in allowed:
                raise ValueError(f"unknown cell {value!r}")


def _find_single_treasure(grid: Grid) -> Cell:
    """Check a grid that starts at the top-left, and return its treasure."""
    _check_grid(grid, SAFE + DANGER + TREASURE)
    if grid[0][0] == DANGER:
        raise ValueError("the top-left cell must be safe")
    treasures = _cells_with(grid, TREASURE)
    if len(treasures) != 1:
        raise ValueError("the grid must hold exactly one treasure")
    return treasures[0]

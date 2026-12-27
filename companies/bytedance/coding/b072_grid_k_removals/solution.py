"""b072: shortest path in a 0/1 grid when up to k obstacles may be removed.

Every search here is iterative, so Python's recursion limit does not matter.
"""

from collections import deque
from typing import Dict, Iterator, List, Optional, Sequence, Tuple

Grid = Sequence[Sequence[int]]
Cell = Tuple[int, int]
State = Tuple[int, int, int]  # (row, column, removals left)

MOVES = ((0, 1), (1, 0), (0, -1), (-1, 0))


def _check_grid(grid: Grid) -> Tuple[int, int]:
    """Return (rows, cols), or raise ValueError for a malformed grid."""
    if not grid or not grid[0]:
        raise ValueError("grid must have at least one row and one column")
    cols = len(grid[0])
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for cell in row:
            if type(cell) is not int or cell not in (0, 1):
                raise ValueError("every cell must be the integer 0 or 1")
    return len(grid), cols


def _check_budget(k: int) -> None:
    if type(k) is not int or k < 0:
        raise ValueError("k must be a non-negative integer")


def _neighbors(row: int, col: int, rows: int, cols: int) -> Iterator[Cell]:
    """Yield the in-bounds cells that share an edge with (row, col)."""
    for d_row, d_col in MOVES:
        r, c = row + d_row, col + d_col
        # The explicit lower bound matters: index -1 would wrap around.
        if 0 <= r < rows and 0 <= c < cols:
            yield r, c


def shortest_path(grid: Grid) -> int:
    """Base question: fewest steps when obstacles block, or -1."""
    rows, cols = _check_grid(grid)
    if grid[0][0] == 1 or grid[-1][-1] == 1:
        return -1
    steps = [[-1] * cols for _ in range(rows)]  # -1 means not reached yet
    steps[0][0] = 0
    queue = deque([(0, 0)])
    while queue:
        row, col = queue.popleft()
        if (row, col) == (rows - 1, cols - 1):
            return steps[row][col]
        for r, c in _neighbors(row, col, rows, cols):
            if grid[r][c] == 0 and steps[r][c] == -1:
                steps[r][c] = steps[row][col] + 1
                queue.append((r, c))
    return -1


def shortest_path_with_removals(grid: Grid, k: int) -> int:
    """Extended question: fewest steps with at most k removals, or -1."""
    rows, cols = _check_grid(grid)
    _check_budget(k)

    # A right-and-down route has rows + cols - 1 cells. If the budget covers
    # its worst case, that route is feasible, and no route is shorter.
    worst_case = rows + cols - 3 + grid[0][0] + grid[-1][-1]
    if k >= worst_case:
        return rows + cols - 2

    left_at_start = k - grid[0][0]
    if left_at_start < 0:
        return -1

    # most_left[r][c] is the largest number of removals left over all visits
    # to (r, c) so far. BFS visits in order of steps, so a later visit is
    # useful only if it has strictly more removals left.
    most_left = [[-1] * cols for _ in range(rows)]
    most_left[0][0] = left_at_start
    queue = deque([(0, 0, left_at_start, 0)])
    while queue:
        row, col, left, steps = queue.popleft()
        if (row, col) == (rows - 1, cols - 1):
            return steps
        for r, c in _neighbors(row, col, rows, cols):
            new_left = left - grid[r][c]
            if new_left > most_left[r][c]:  # also rejects new_left == -1
                most_left[r][c] = new_left
                queue.append((r, c, new_left, steps + 1))
    return -1


def shortest_route_with_removals(grid: Grid, k: int) -> Optional[List[Cell]]:
    """Variant 1: the cells of one shortest route, or None."""
    rows, cols = _check_grid(grid)
    _check_budget(k)
    left_at_start = k - grid[0][0]
    if left_at_start < 0:
        return None

    most_left = [[-1] * cols for _ in range(rows)]
    most_left[0][0] = left_at_start
    start: State = (0, 0, left_at_start)
    # The parent is stored per state. A parent stored per cell could be
    # overwritten by a later visit that has a different budget.
    parent: Dict[State, Optional[State]] = {start: None}
    queue = deque([start])
    while queue:
        state = queue.popleft()
        row, col, left = state
        if (row, col) == (rows - 1, cols - 1):
            route: List[Cell] = []
            step: Optional[State] = state
            while step is not None:
                route.append((step[0], step[1]))
                step = parent[step]
            route.reverse()
            return route
        for r, c in _neighbors(row, col, rows, cols):
            new_left = left - grid[r][c]
            if new_left > most_left[r][c]:
                most_left[r][c] = new_left
                parent[(r, c, new_left)] = state
                queue.append((r, c, new_left))
    return None


def fewest_removals(grid: Grid) -> int:
    """Variant 2: fewest obstacles to remove so that the target is reachable.

    This is 0-1 BFS. Entering a free cell costs 0 and goes to the front of the
    deque. Entering an obstacle costs 1 and goes to the back.
    """
    rows, cols = _check_grid(grid)
    unreached = rows * cols + 1
    cost = [[unreached] * cols for _ in range(rows)]
    cost[0][0] = grid[0][0]
    queue = deque([(grid[0][0], 0, 0)])
    while queue:
        removed, row, col = queue.popleft()
        if removed > cost[row][col]:
            continue  # a cheaper visit has replaced this entry
        for r, c in _neighbors(row, col, rows, cols):
            new_cost = removed + grid[r][c]
            if new_cost < cost[r][c]:
                cost[r][c] = new_cost
                if grid[r][c] == 0:
                    queue.appendleft((new_cost, r, c))
                else:
                    queue.append((new_cost, r, c))
    return cost[-1][-1]

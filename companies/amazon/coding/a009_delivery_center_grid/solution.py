"""a009: smallest worst-case distance after adding one delivery center."""

from typing import List, Optional, Sequence, Tuple

Grid = Sequence[Sequence[int]]
Cell = Tuple[int, int]
# Smallest a, largest a, smallest b, largest b over a set of points (a, b).
_Box = Tuple[int, int, int, int]

_SIDE_STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))
_ALL_STEPS = _SIDE_STEPS + ((-1, -1), (-1, 1), (1, -1), (1, 1))


def min_inconvenience(grid: Grid) -> int:
    """Return the smallest inconvenience after turning at most one 0 into a 1.

    The inconvenience is the largest Chebyshev distance from an empty cell to
    its nearest center, or 0 when no cell is empty.
    Raise ValueError when the grid is empty, ragged, or holds a value that is
    not the integer 0 or 1.
    """
    return best_placement(grid)[0]


def best_placement(grid: Grid) -> Tuple[int, Optional[Cell]]:
    """Return (smallest inconvenience, cell to change) for Chebyshev distance.

    The cell is None when the unchanged grid already reaches the best value.
    Otherwise it is the valid cell with the smallest row, then the smallest
    column. Raise ValueError for the same inputs as min_inconvenience.
    """
    _validate(grid)
    far_boxes = _boxes_beyond(_distances(grid, _ALL_STEPS), diagonal=False)
    for limit, box in enumerate(far_boxes):
        if box is None:  # Every empty cell is already within the limit.
            return limit, None
        r_min, r_max, c_min, c_max = box
        # One center covers a (2 * limit + 1)-wide square, so both spans of
        # the far cells must fit inside it.
        if r_max - r_min <= 2 * limit and c_max - c_min <= 2 * limit:
            return limit, (max(0, r_max - limit), max(0, c_max - limit))
    raise AssertionError("the largest limit covers the whole grid")


def min_inconvenience_manhattan(grid: Grid) -> int:
    """Return the smallest inconvenience when distance is |dr| + |dc|.

    At most one 0 may become a 1, and the result is 0 when no cell is empty.
    Raise ValueError for the same inputs as min_inconvenience.
    """
    _validate(grid)
    far_boxes = _boxes_beyond(_distances(grid, _SIDE_STEPS), diagonal=True)
    for limit, box in enumerate(far_boxes):
        if box is None:
            return limit
        # Here a is u = r + c and b is v = r - c.
        u_min, u_max, v_min, v_max = box
        u_slack = 2 * limit - (u_max - u_min)
        v_slack = 2 * limit - (v_max - v_min)
        if u_slack < 0 or v_slack < 0:
            continue
        # A real cell needs u and v of equal parity. Any slack lets one of them
        # move by 1. Without slack, u is u_max - limit and v is v_max - limit.
        if u_slack > 0 or v_slack > 0 or (u_max - v_max) % 2 == 0:
            return limit
    raise AssertionError("the largest limit covers the whole grid")


def _validate(grid: Grid) -> None:
    """Raise ValueError unless grid is a non-empty rectangle of 0s and 1s."""
    if not grid or not grid[0]:
        raise ValueError("grid must have at least one row and one column")
    cols = len(grid[0])
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for value in row:
            if type(value) is not int or value not in (0, 1):
                raise ValueError("every cell must be the integer 0 or 1")


def _distances(grid: Grid, steps: Sequence[Cell]) -> List[List[int]]:
    """Multi-source BFS distance from every cell to its nearest center.

    Cells keep the value rows + cols when the grid has no center. That value
    is larger than every real distance, so it stands for "unbounded".
    """
    rows, cols = len(grid), len(grid[0])
    unbounded = rows + cols
    dist = [[unbounded] * cols for _ in range(rows)]
    frontier: List[Cell] = []
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 1:
                dist[r][c] = 0
                frontier.append((r, c))
    level = 0
    while frontier:
        level += 1
        next_frontier: List[Cell] = []
        for r, c in frontier:
            for dr, dc in steps:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and dist[nr][nc] == unbounded:
                    dist[nr][nc] = level
                    next_frontier.append((nr, nc))
        frontier = next_frontier
    return dist


def _boxes_beyond(dist: List[List[int]], diagonal: bool) -> List[Optional[_Box]]:
    """For each limit L, return the bounding box of the cells with dist > L.

    The list covers L = 0 to rows + cols - 1, and an entry is None when no cell
    is that far. Coordinates are (r, c), or (r + c, r - c) when diagonal.
    """
    rows, cols = len(dist), len(dist[0])
    at_level: List[Optional[_Box]] = [None] * (rows + cols + 1)
    for r, row in enumerate(dist):
        for c, d in enumerate(row):
            a, b = (r + c, r - c) if diagonal else (r, c)
            at_level[d] = _merge(at_level[d], (a, a, b, b))
    beyond: List[Optional[_Box]] = [None] * (rows + cols)
    box: Optional[_Box] = None
    for limit in range(rows + cols - 1, -1, -1):
        box = _merge(box, at_level[limit + 1])
        beyond[limit] = box
    return beyond


def _merge(first: Optional[_Box], second: Optional[_Box]) -> Optional[_Box]:
    """Return the smallest box that holds both boxes. None is an empty box."""
    if first is None:
        return second
    if second is None:
        return first
    return (
        min(first[0], second[0]),
        max(first[1], second[1]),
        min(first[2], second[2]),
        max(first[3], second[3]),
    )

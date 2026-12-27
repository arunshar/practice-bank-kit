"""Smallest worst-case distance after adding at most one delivery center.

A multi-source BFS gives every cell its distance to the nearest center. A binary
search then finds the smallest limit for which one new center can serve every
cell that is still too far away. The total time is O(n * m * log(n + m)).
"""

from typing import List, Optional, Sequence, Tuple

Grid = Sequence[Sequence[int]]
Cell = Tuple[int, int]
Box = Tuple[int, int, int, int]

_SIDE_STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))
_ALL_STEPS = _SIDE_STEPS + ((-1, -1), (-1, 1), (1, -1), (1, 1))


def min_inconvenience(grid: Grid) -> int:
    """Return the smallest inconvenience after turning at most one 0 into a 1.

    Distances are Chebyshev distances. The result is 0 when no cell is empty.
    Raise ValueError when the grid is empty, ragged, or holds a value that is
    not the integer 0 or 1.
    """
    return best_placement(grid)[0]


def best_placement(grid: Grid) -> Tuple[int, Optional[Cell]]:
    """Return (smallest inconvenience, cell to change) for Chebyshev distance.

    The cell is None when the unchanged grid already reaches the best value.
    Raise ValueError for the same inputs as min_inconvenience.
    """
    _validate(grid)
    limit, box = _smallest_limit(_distances(grid, _ALL_STEPS), rotated=False)
    if box is None:
        return limit, None
    r_min, r_max, c_min, c_max = box
    return limit, ((r_min + r_max) // 2, (c_min + c_max) // 2)


def min_inconvenience_manhattan(grid: Grid) -> int:
    """Return the smallest inconvenience when distance is |dr| + |dc|.

    The search runs in the rotated coordinates u = r + c and v = r - c, where
    the Manhattan distance becomes max(|du|, |dv|).
    Raise ValueError for the same inputs as min_inconvenience.
    """
    _validate(grid)
    return _smallest_limit(_distances(grid, _SIDE_STEPS), rotated=True)[0]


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
    """Return the BFS distance from every cell to its nearest center.

    Every cell holds rows + cols when the grid has no center.
    """
    rows, cols = len(grid), len(grid[0])
    unbounded = rows + cols
    dist = [[unbounded] * cols for _ in range(rows)]
    queue: List[Cell] = []
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 1:
                dist[r][c] = 0
                queue.append((r, c))
    while queue:
        r, c = queue.pop(0)
        for dr, dc in steps:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and dist[nr][nc] == unbounded:
                dist[nr][nc] = dist[r][c] + 1
                queue.append((nr, nc))
    return dist


def _smallest_limit(dist: List[List[int]], rotated: bool) -> Tuple[int, Optional[Box]]:
    """Return the smallest workable limit and the box of cells beyond it."""
    low, high = 0, len(dist) + len(dist[0]) - 1
    while low < high:
        middle = (low + high) // 2
        if _fits(_far_box(dist, middle, rotated), middle):
            high = middle
        else:
            low = middle + 1
    return low, _far_box(dist, low, rotated)


def _far_box(dist: List[List[int]], limit: int, rotated: bool) -> Optional[Box]:
    """Return the bounding box of the cells with distance > limit, or None."""
    first: List[int] = []
    second: List[int] = []
    for r, row in enumerate(dist):
        for c, d in enumerate(row):
            if d > limit:
                first.append(r + c if rotated else r)
                second.append(r - c if rotated else c)
    if not first:
        return None
    return min(first), max(first), min(second), max(second)


def _fits(box: Optional[Box], limit: int) -> bool:
    """Return whether one center can be within limit of every cell in the box."""
    if box is None:
        return True
    a_min, a_max, b_min, b_max = box
    return a_max - a_min <= 2 * limit and b_max - b_min <= 2 * limit

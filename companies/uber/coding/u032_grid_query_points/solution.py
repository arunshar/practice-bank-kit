"""Reference solution for u032: Maximum number of points from grid queries.

A cell counts for a query q when some path from the start cell to it uses only
cells with a value strictly below q.
"""

from bisect import bisect_left
from heapq import heappop, heappush
from itertools import accumulate
from typing import Iterator, List, Optional, Sequence, Tuple

Grid = Sequence[Sequence[int]]


def _is_int(value: object) -> bool:
    """True for a plain integer. A bool is rejected although it subclasses int."""
    return isinstance(value, int) and not isinstance(value, bool)


def _flatten(grid: Grid) -> Tuple[List[int], int, int]:
    """Check the grid and return its values row by row, plus its shape."""
    if not isinstance(grid, (list, tuple)) or not grid:
        raise ValueError("grid must have at least one row")
    if not all(isinstance(row, (list, tuple)) for row in grid):
        raise ValueError("every row must be a list or a tuple")
    rows, cols = len(grid), len(grid[0])
    if cols == 0 or any(len(row) != cols for row in grid):
        raise ValueError("rows must be non-empty and equally long")
    flat = [value for row in grid for value in row]
    if not all(map(_is_int, flat)):
        raise ValueError("every grid value must be an integer")
    return flat, rows, cols


def _neighbors(cell: int, rows: int, cols: int) -> Iterator[int]:
    """Yield the flat indices of the up, down, left and right neighbors."""
    col = cell % cols
    if cell >= cols:
        yield cell - cols
    if cell + cols < rows * cols:
        yield cell + cols
    if col > 0:
        yield cell - 1
    if col < cols - 1:
        yield cell + 1


def _flood(
    flat: List[int], rows: int, cols: int, limit: Optional[int] = None
) -> Iterator[Tuple[int, List[int]]]:
    """Yield (level, cells) groups with strictly increasing levels.

    The level of a cell is the smallest possible maximum value on a path from
    cell 0 to it. Cells of level >= limit are not explored when a limit is given.
    """
    size = rows * cols
    seen = bytearray(size)
    seen[0] = 1
    # One integer holds (value, cell), which is smaller and faster than a tuple.
    # divmod floors, so this also decodes negative values correctly.
    heap = [flat[0] * size]
    group: List[int] = []
    level = flat[0]
    while heap:
        value, start = divmod(heappop(heap), size)
        if value > level:
            yield level, group
            level, group = value, []
        if limit is not None and level >= limit:
            return
        # Every cell of value <= level is open now, so it needs no heap entry.
        stack = [start]
        while stack:
            cell = stack.pop()
            group.append(cell)
            for other in _neighbors(cell, rows, cols):
                if not seen[other]:
                    seen[other] = 1  # Mark on discovery, so no cell enters twice.
                    if flat[other] <= level:
                        stack.append(other)
                    else:
                        heappush(heap, flat[other] * size + other)
    yield level, group


def _summarize(groups: Iterator[Tuple[int, List[int]]]) -> Tuple[List[int], List[int]]:
    """Return the levels, and counts where counts[i] covers the first i levels."""
    levels: List[int] = []
    sizes: List[int] = []
    for level, cells in groups:
        levels.append(level)
        sizes.append(len(cells))
    return levels, list(accumulate(sizes, initial=0))


def max_points(grid: Grid, queries: Sequence[int]) -> List[int]:
    """Return, for each query q, the number of cells that count for q.

    A cell counts when a path of up, down, left and right steps joins the
    top-left cell to it, and every cell on the path, both ends included, has a
    value strictly less than q. The answers keep the order of the queries.
    Raise ValueError for a malformed grid or a query that is not an integer.
    """
    flat, rows, cols = _flatten(grid)
    if not all(map(_is_int, queries)):
        raise ValueError("every query must be an integer")
    if not queries:
        return []
    levels, counts = _summarize(_flood(flat, rows, cols, limit=max(queries)))
    return [counts[bisect_left(levels, q)] for q in queries]


class GridPointCounter:
    """Answers queries on one fixed grid that arrive one at a time.

    Changes that the caller makes to the grid after construction have no effect.
    The constructor raises ValueError for a malformed grid.
    """

    def __init__(self, grid: Grid) -> None:
        self._levels, self._counts = _summarize(_flood(*_flatten(grid)))

    def count(self, q: int) -> int:
        """Return the number of cells that count for q, as in max_points.

        Raise ValueError when q is not an integer.
        """
        if not _is_int(q):
            raise ValueError("the query must be an integer")
        return self._counts[bisect_left(self._levels, q)]


def smallest_queries(grid: Grid) -> List[List[int]]:
    """Return a grid of the same shape with the smallest integer q per cell.

    Entry [r][c] is the smallest integer query for which cell (r, c) counts.
    Raise ValueError for a malformed grid.
    """
    flat, rows, cols = _flatten(grid)
    answer = [[0] * cols for _ in range(rows)]
    for level, cells in _flood(flat, rows, cols):
        for cell in cells:
            answer[cell // cols][cell % cols] = level + 1
    return answer


def points_from_starts(
    grid: Grid, requests: Sequence[Tuple[int, int, int]]
) -> List[int]:
    """Return one count per request (row, col, q), in the order of the requests.

    Each count follows the rule of max_points, but the paths start at the cell
    (row, col). Rows and columns are numbered from 0. Raise ValueError for a
    malformed grid, a malformed request or a start outside the grid.
    """
    flat, rows, cols = _flatten(grid)
    for request in requests:
        if (
            not isinstance(request, (list, tuple))
            or len(request) != 3
            or not all(map(_is_int, request))
        ):
            raise ValueError("a request must be three integers")
        if not (0 <= request[0] < rows and 0 <= request[1] < cols):
            raise ValueError("a request must start inside the grid")

    parent = list(range(rows * cols))
    size = [1] * (rows * cols)

    def find(cell: int) -> int:
        while parent[cell] != cell:
            parent[cell] = parent[parent[cell]]  # Path halving, no recursion.
            cell = parent[cell]
        return cell

    # Open cells in value order while the queries grow.
    by_value = sorted(range(rows * cols), key=flat.__getitem__)
    opened = 0
    answers = [0] * len(requests)
    for i in sorted(range(len(requests)), key=lambda i: requests[i][2]):
        row, col, q = requests[i]
        while opened < len(by_value) and flat[by_value[opened]] < q:
            cell = by_value[opened]
            opened += 1
            for other in _neighbors(cell, rows, cols):
                # A neighbor of value < q is open now or opens before the answer.
                if flat[other] < q:
                    a, b = find(cell), find(other)
                    if a != b:
                        if size[a] < size[b]:
                            a, b = b, a
                        parent[b] = a
                        size[a] += size[b]
        start = row * cols + col
        if flat[start] < q:
            answers[i] = size[find(start)]
    return answers

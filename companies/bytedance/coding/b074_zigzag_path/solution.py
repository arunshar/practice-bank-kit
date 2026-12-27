"""b074: longest zigzag path in a grid.

A path moves up, down, left or right and visits each cell at most once. Its value changes
must strictly alternate between rises and falls, and its length is its number of cells.

Key fact: colour the cells like a chessboard. A step always changes colour, and a zigzag
path always reverses direction, so either every black cell on the path is lower than its
path neighbours, or every black cell is higher. The code therefore splits the neighbour
pairs into two graphs and looks for the longest simple path in each one. The last
direction never has to be stored.

All searches use explicit stacks, so Python's recursion limit does not matter.
The exact search takes exponential time in the worst case (see solution.md).
"""
from __future__ import annotations

from collections import deque
from collections.abc import Iterator, Sequence
from typing import Optional

Grid = Sequence[Sequence[int]]
Cell = tuple[int, int]
Graph = list[list[int]]  # Graph[v] lists the neighbours of cell number v.


# ---------------------------------------------------------------- input checks

def _shape(grid: Grid) -> tuple[int, int]:
    """Return (rows, cols), or raise ValueError for a ragged grid or a bad value."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for value in row:
            if type(value) is not int:  # This also rejects True, 1.0 and NaN.
                raise ValueError(f"a cell must be an integer, not {value!r}")
    return rows, cols


def _cell_number(start: Cell, rows: int, cols: int) -> int:
    """Turn (row, col) into one number. Negative indices are an error."""
    row, col = start
    if type(row) is not int or type(col) is not int:
        raise ValueError("start must be a pair of integers")
    if not (0 <= row < rows and 0 <= col < cols):
        raise ValueError(f"start {start!r} is outside the grid")
    return row * cols + col


# ---------------------------------------------------------------- the two graphs

def _split_graphs(grid: Grid, rows: int, cols: int) -> tuple[Graph, Graph]:
    """Return (black_low, black_high).

    A pair of neighbours goes into black_low when its black cell has the smaller value,
    and into black_high when its black cell has the larger one. Equal pairs go nowhere.
    """
    black_low: Graph = [[] for _ in range(rows * cols)]
    black_high: Graph = [[] for _ in range(rows * cols)]
    for r in range(rows):
        for c in range(cols):
            here = r * cols + c
            for nr, nc in ((r, c + 1), (r + 1, c)):  # Each pair is seen once.
                if nr == rows or nc == cols or grid[r][c] == grid[nr][nc]:
                    continue
                here_is_black = (r + c) % 2 == 0
                here_is_low = grid[r][c] < grid[nr][nc]
                graph = black_low if here_is_black == here_is_low else black_high
                there = nr * cols + nc
                graph[here].append(there)
                graph[there].append(here)
    return black_low, black_high


def _is_black(cell: int, cols: int) -> bool:
    return (cell // cols + cell % cols) % 2 == 0


def _components(graph: Graph) -> Iterator[list[int]]:
    """Yield the connected components that have at least two cells."""
    seen = [False] * len(graph)
    for root in range(len(graph)):
        if seen[root] or not graph[root]:
            continue
        seen[root] = True
        component = [root]
        for cell in component:  # The list grows while it is read, like a queue.
            for other in graph[cell]:
                if not seen[other]:
                    seen[other] = True
                    component.append(other)
        yield component


# ---------------------------------------------------------------- longest simple path

def _farthest_path(graph: Graph, start: int) -> list[int]:
    """Return a path from start to a farthest cell (BFS). Used on trees only."""
    parent = {start: start}
    queue = deque([start])
    last = start
    while queue:
        last = queue.popleft()
        for other in graph[last]:
            if other not in parent:
                parent[other] = last
                queue.append(other)
    path = [last]
    while path[-1] != start:
        path.append(parent[path[-1]])
    path.reverse()
    return path


def _room_after(graph: Graph, used: bytearray, cell: int, cols: int) -> int:
    """Return an upper bound on how many cells can still follow `cell`.

    Only unused cells connected to `cell` can follow it, and they must alternate in
    colour, beginning with the colour opposite to `cell`.
    """
    cell_colour = _is_black(cell, cols)
    same = opposite = 0
    seen = {cell}
    stack = [cell]
    while stack:
        for other in graph[stack.pop()]:
            if other not in seen and not used[other]:
                seen.add(other)
                stack.append(other)
                if _is_black(other, cols) == cell_colour:
                    same += 1
                else:
                    opposite += 1
    return min(same + opposite, 2 * opposite, 2 * same + 1)


def _improve_from(
    graph: Graph, used: bytearray, start: int, best: list[int], limit: int, cols: int
) -> list[int]:
    """Backtrack from start. Return a path longer than `best`, or `best` itself.

    `limit` is a proven upper bound, so the search stops as soon as it is reached.
    `used` must be all zeros, and it is all zeros again on return. The callers share one
    array, because a new array for each start would cost O(cells in the grid) every time.
    """

    def next_cells(cell: int) -> Iterator[int]:
        """List the unused neighbours, with the most constrained one first."""
        free = [other for other in graph[cell] if not used[other]]
        free.sort(key=lambda other: sum(not used[x] for x in graph[other]))
        return iter(free)

    used[start] = 1
    path = [start]
    choices = [next_cells(start)]
    if len(path) > len(best):
        best = path[:]
    while path and len(best) < limit:
        cell = next(choices[-1], None)
        if cell is None:  # Every choice is spent, so undo the last step.
            choices.pop()
            used[path.pop()] = 0
            continue
        used[cell] = 1
        path.append(cell)
        if len(path) > len(best):
            best = path[:]
        if len(path) + _room_after(graph, used, cell, cols) > len(best):
            choices.append(next_cells(cell))
        else:
            choices.append(iter(()))  # This branch cannot beat the best path.
    for cell in path:  # The search stopped early, so release what it still holds.
        used[cell] = 0
    return best


def _colour_limit(component: list[int], cols: int) -> int:
    """Bound a path by its colours, because the two colours must alternate."""
    black = sum(_is_black(cell, cols) for cell in component)
    white = len(component) - black
    return min(len(component), 2 * min(black, white) + 1)


# ---------------------------------------------------------------- base problem

def longest_zigzag_path(grid: Grid) -> list[Cell]:
    """Return the cells of one longest zigzag path, or [] for a grid with no cells."""
    rows, cols = _shape(grid)
    if rows * cols == 0:
        return []
    best = [0]  # One cell on its own is a valid path.
    used = bytearray(rows * cols)
    for graph in _split_graphs(grid, rows, cols):
        for component in _components(graph):
            limit = _colour_limit(component, cols)
            if limit <= len(best):
                continue
            edges = sum(len(graph[cell]) for cell in component) // 2
            if edges == len(component) - 1:  # A tree: its diameter is the answer.
                one_end = _farthest_path(graph, component[0])[-1]
                candidate = _farthest_path(graph, one_end)
                if len(candidate) > len(best):
                    best = candidate
                continue
            # Only a start on the larger colour can reach the colour limit, so try those first.
            black = sum(_is_black(cell, cols) for cell in component)
            black_first = 2 * black >= len(component)
            starts = sorted(component, key=lambda v: _is_black(v, cols) != black_first)
            for start in starts:
                best = _improve_from(graph, used, start, best, limit, cols)
                if len(best) >= limit:
                    break
    return [divmod(cell, cols) for cell in best]


def longest_zigzag(grid: Grid) -> int:
    """Return the number of cells on a longest zigzag path (0 for an empty grid)."""
    return len(longest_zigzag_path(grid))


# ---------------------------------------------------------------- variants

def longest_zigzag_from(grid: Grid, start: Cell) -> int:
    """Return the longest zigzag path that begins at `start`."""
    rows, cols = _shape(grid)
    first = _cell_number(start, rows, cols)
    best = [first]
    used = bytearray(rows * cols)
    for graph in _split_graphs(grid, rows, cols):
        limit = 1 + _room_after(graph, used, first, cols)
        best = _improve_from(graph, used, first, best, limit, cols)
    return len(best)


def longest_zigzag_right_down(grid: Grid) -> int:
    """Return the longest zigzag path length when every move goes right or down.

    This is the hinted DP over (cell, last direction). It is valid here because no
    sequence of right and down moves returns to a cell.
    """
    _, cols = _shape(grid)
    best = 0
    # For the last cell seen in each column: the longest path that ends there with a
    # rise, and the longest that ends there with a fall. A lone cell counts as 1 in both.
    rise = [1] * cols
    fall = [1] * cols
    for r, row in enumerate(grid):
        for c, value in enumerate(row):
            before = []  # (value, rise, fall) of the cell above and the cell to the left
            if r > 0:
                before.append((grid[r - 1][c], rise[c], fall[c]))
            if c > 0:
                before.append((row[c - 1], rise[c - 1], fall[c - 1]))
            rise[c] = fall[c] = 1
            for old_value, old_rise, old_fall in before:
                if old_value < value:
                    rise[c] = max(rise[c], old_fall + 1)
                elif old_value > value:
                    fall[c] = max(fall[c], old_rise + 1)
            best = max(best, rise[c], fall[c])
    return best


def longest_zigzag_with_revisits(grid: Grid) -> Optional[int]:
    """Return the longest length when a cell may be visited again, or None for no limit.

    Two unequal neighbours can be visited in turn forever, so the answer is finite only
    when no such pair exists.
    """
    rows, cols = _shape(grid)
    if rows * cols == 0:
        return 0
    for graph in _split_graphs(grid, rows, cols):
        if any(graph):
            return None
    return 1

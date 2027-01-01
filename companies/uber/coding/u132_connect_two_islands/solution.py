"""u132: the fewest water cells that connect two islands in a grid."""

from collections import deque
from typing import Deque, Dict, Iterator, List, Optional, Sequence, Tuple

Cell = Tuple[int, int]
Grid = Sequence[Sequence[int]]


def _check_grid(grid: Grid) -> None:
    """Raise ValueError for a grid that the assumptions in question.md reject."""
    if len(grid) == 0 or len(grid[0]) == 0:
        raise ValueError("the grid must have at least one cell")
    for row in grid:
        if len(row) != len(grid[0]):
            raise ValueError("every row must have the same length")
        for value in row:
            if isinstance(value, bool) or not isinstance(value, int) or value not in (0, 1):
                raise ValueError(f"a cell must be 0 or 1, got {value!r}")


def _neighbors(grid: Grid, cell: Cell) -> Iterator[Cell]:
    """Yield the cells inside the grid that share a side with cell."""
    row, col = cell
    for r, c in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)):
        if 0 <= r < len(grid) and 0 <= c < len(grid[0]):
            yield r, c


def _islands(grid: Grid) -> List[List[Cell]]:
    """Validate the grid and return the cells of every island, in reading order."""
    _check_grid(grid)
    seen = set()
    islands = []
    for row in range(len(grid)):
        for col in range(len(grid[0])):
            if grid[row][col] == 0 or (row, col) in seen:
                continue
            seen.add((row, col))
            island = [(row, col)]
            for cell in island:  # The list grows while it is read.
                for other in _neighbors(grid, cell):
                    if grid[other[0]][other[1]] == 1 and other not in seen:
                        seen.add(other)
                        island.append(other)
            islands.append(island)
    return islands


def connecting_cells(grid: Grid) -> List[Cell]:
    """Variant 1: return a smallest list of water cells that joins the two islands.

    The list follows a path from one island to the other. Raise ValueError when the
    grid is not valid or does not hold exactly two islands.
    """
    islands = _islands(grid)
    if len(islands) != 2:
        raise ValueError(f"expected exactly two islands, found {len(islands)}")
    # Every cell of the first island is a start at distance 0. The dictionary marks a
    # cell when it enters the queue and remembers the cell before it.
    came_from: Dict[Cell, Optional[Cell]] = {cell: None for cell in islands[0]}
    queue: Deque[Cell] = deque(islands[0])
    while queue:
        cell = queue.popleft()
        for other in _neighbors(grid, cell):
            if other in came_from:
                continue
            if grid[other[0]][other[1]] == 1:
                # This is the second island, so walk back over the water cells.
                path = []
                step = cell
                while came_from[step] is not None:
                    path.append(step)
                    step = came_from[step]
                return path[::-1]
            came_from[other] = cell
            queue.append(other)
    raise AssertionError("two islands in one rectangle are always reachable")


def fewest_flips(grid: Grid) -> int:
    """Return the smallest number of water cells to turn into land to join the two islands.

    Raise ValueError when the grid is not valid or does not hold exactly two islands.
    """
    return len(connecting_cells(grid))


def fewest_flips_any_pair(grid: Grid) -> int:
    """Variant 2: return the smallest number of water cells that joins any two islands.

    Raise ValueError when the grid is not valid or holds fewer than two islands.
    """
    islands = _islands(grid)
    if len(islands) < 2:
        raise ValueError(f"expected at least two islands, found {len(islands)}")
    # Grow all islands at once. Each reached cell stores its island and its distance.
    owner: Dict[Cell, int] = {}
    distance: Dict[Cell, int] = {}
    queue: Deque[Cell] = deque()
    for label, island in enumerate(islands):
        for cell in island:
            owner[cell] = label
            distance[cell] = 0
            queue.append(cell)
    best: Optional[int] = None
    while queue:
        cell = queue.popleft()
        for other in _neighbors(grid, cell):
            if other not in owner:
                owner[other] = owner[cell]
                distance[other] = distance[cell] + 1
                queue.append(other)
            elif owner[other] != owner[cell]:
                # Two growing areas touch, and both distances count water cells only.
                total = distance[cell] + distance[other]
                if best is None or total < best:
                    best = total
    assert best is not None  # Areas of two islands must touch somewhere.
    return best

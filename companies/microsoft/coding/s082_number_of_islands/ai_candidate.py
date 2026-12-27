"""Count islands in a grid of '1' (land) and '0' (water) cells.

count_islands uses breadth-first search. count_islands_with_grouping uses only
the union-find class Grouping. counts_as_land_appears keeps one Grouping alive
while cells turn into land. All of them run in near-linear time.
"""

from __future__ import annotations

from collections import deque
from typing import Iterable, Sequence

LAND = "1"
WATER = "0"


def _is_int(value: object) -> bool:
    """Return True for a real integer, and False for a boolean."""
    return isinstance(value, int) and not isinstance(value, bool)


def _shape(grid: Sequence[Sequence[str]]) -> tuple[int, int]:
    """Validate the grid and return (rows, cols)."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for cell in row:
            if cell != LAND and cell != WATER:
                raise ValueError(f"cell must be '0' or '1', got {cell!r}")
    return rows, cols


def count_islands(grid: Sequence[Sequence[str]]) -> int:
    """Return the number of islands in the grid.

    Land is '1' and water is '0'. Land cells join up, down, left and right.
    Return 0 when the grid has no cells. Raise ValueError for rows of unequal
    length or for any other cell value. Do not change the grid.
    """
    rows, cols = _shape(grid)
    seen = [[False] * cols for _ in range(rows)]
    islands = 0
    for start_row in range(rows):
        for start_col in range(cols):
            if grid[start_row][start_col] != LAND or seen[start_row][start_col]:
                continue
            islands += 1
            seen[start_row][start_col] = True
            queue = deque([(start_row, start_col)])
            while queue:
                row, col = queue.popleft()
                for r, c in (
                    (row - 1, col),
                    (row + 1, col),
                    (row, col - 1),
                    (row, col + 1),
                ):
                    if (
                        0 <= r < rows
                        and 0 <= c < cols
                        and grid[r][c] == LAND
                        and not seen[r][c]
                    ):
                        seen[r][c] = True
                        queue.append((r, c))
    return islands


class Grouping:
    """Items 0 to size - 1, split into groups that can be merged.

    Each item starts in its own group. The attribute group_count holds the
    current number of groups. Raise ValueError when size is not an integer
    of at least 0.
    """

    def __init__(self, size: int) -> None:
        """Create size groups with one item each."""
        if not _is_int(size) or size < 0:
            raise ValueError("size must be an integer of at least 0")
        self.group_count = size
        self._parent = list(range(size))
        self._size = [1] * size

    def find(self, item: int) -> int:
        """Return the item that currently represents the group of item.

        Two items get the same answer exactly when they share a group. Raise
        ValueError when item is not an integer from 0 to size - 1.
        """
        if not _is_int(item) or not 0 <= item < len(self._parent):
            raise ValueError(f"unknown item {item!r}")
        parent = self._parent
        while parent[item] != item:
            # Path halving: point at the grandparent, then step there.
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(self, first: int, second: int) -> bool:
        """Return True when the call merged two groups, and False otherwise.

        Raise ValueError for an unknown item.
        """
        root_a, root_b = self.find(first), self.find(second)
        if root_a == root_b:
            return False
        # Hang the smaller tree under the larger one to keep trees shallow.
        if self._size[root_a] < self._size[root_b]:
            root_a, root_b = root_b, root_a
        self._parent[root_b] = root_a
        self._size[root_a] += self._size[root_b]
        self.group_count -= 1
        return True


def count_islands_with_grouping(grid: Sequence[Sequence[str]]) -> int:
    """Return the number of islands, using only Grouping to join cells.

    The input rules and the errors are the same as for count_islands.
    """
    rows, cols = _shape(grid)
    groups = Grouping(rows * cols)
    islands = 0
    for row in range(rows):
        for col in range(cols):
            if grid[row][col] != LAND:
                continue
            # Count the cell as a new island, then join it to the land above and to the left.
            islands += 1
            cell = row * cols + col
            if row > 0 and grid[row - 1][col] == LAND:
                groups.union(cell, cell - cols)
                islands -= 1
            if col > 0 and grid[row][col - 1] == LAND:
                groups.union(cell, cell - 1)
                islands -= 1
    return islands


def counts_as_land_appears(
    rows: int, cols: int, positions: Iterable[tuple[int, int]]
) -> list[int]:
    """Return the island count after each position turns into land.

    The map starts as all water. Each position is (row, col), counted from 0.
    A position that is already land leaves the count unchanged. Raise
    ValueError when rows or cols is not an integer of at least 1, or when a
    position lies outside the map.
    """
    if not _is_int(rows) or not _is_int(cols) or rows < 1 or cols < 1:
        raise ValueError("rows and cols must be integers of at least 1")
    for row, col in positions:
        if not _is_int(row) or not _is_int(col):
            raise ValueError("a position must hold two integers")
        if not (0 <= row < rows and 0 <= col < cols):
            raise ValueError(f"position {(row, col)} is outside the map")

    total = rows * cols
    groups = Grouping(total)
    is_land = [False] * total
    islands = 0
    counts: list[int] = []
    for row, col in positions:
        cell = row * cols + col
        if not is_land[cell]:
            is_land[cell] = True
            islands += 1
            for neighbor in (cell - cols, cell + cols, cell - 1, cell + 1):
                if 0 <= neighbor < total and is_land[neighbor]:
                    islands -= groups.union(cell, neighbor)
        counts.append(islands)
    return counts


def _parse_size(token: str) -> int:
    """Return a positive size written in ASCII digits."""
    # str.isdigit would also accept digits from other scripts.
    if not all("0" <= ch <= "9" for ch in token) or int(token) < 1:
        raise ValueError(f"a size must be a positive integer, got {token!r}")
    return int(token)


def count_islands_from_text(text: str) -> int:
    """Return the number of islands in a map given as text.

    The first line holds m and n. Each of the next m lines holds n characters,
    '0' or '1', with or without spaces between them. Blank lines are ignored.
    Raise ValueError when the text does not follow this format.
    """
    # Only spaces, tabs and carriage returns count as blanks inside a line.
    lines = [line.replace("\t", " ").replace("\r", " ") for line in text.split("\n")]
    lines = [line for line in lines if line.strip(" ")]
    if not lines:
        raise ValueError("the text is empty")
    header = [token for token in lines[0].split(" ") if token]
    if len(header) != 2:
        raise ValueError("the first line must hold two integers")
    rows, cols = _parse_size(header[0]), _parse_size(header[1])
    grid = [line.replace(" ", "") for line in lines[1:]]
    # A string of characters works as a row, so no further conversion is needed.
    if len(grid) != rows or any(len(row) != cols for row in grid):
        raise ValueError("the map does not match the size on the first line")
    return count_islands(grid)

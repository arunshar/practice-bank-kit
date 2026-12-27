"""Island counting for a014: whole maps, maps given as text, and a stream of rows.

The batch functions run one iterative depth-first search per island in O(m * n) time.
The stream keeps only the frontier row, so its memory is O(width), and each row takes
near-linear time in the width.
"""

from __future__ import annotations

from collections.abc import Sequence

LAND = "1"
WATER = "0"

_DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _check_row(row: Sequence[str], width: int) -> None:
    """Raise ValueError unless the row has `width` cells and each is LAND or WATER."""
    if len(row) != width:
        raise ValueError(f"expected a row of length {width}, got {len(row)}")
    for cell in row:
        if cell != LAND and cell != WATER:
            raise ValueError(f"unknown cell {cell!r}")


def _parse_size(token: str) -> int:
    """Return the positive integer in the token, which must use ASCII digits only."""
    if not (token.isascii() and token.isdigit()):
        raise ValueError(f"bad size {token!r}")
    value = int(token)
    if value < 1:
        raise ValueError("sizes must be at least 1")
    return value


def count_islands(grid: Sequence[Sequence[str]]) -> int:
    """Return the number of islands in the grid."""
    count, _ = count_and_largest_area(grid)
    return count


def largest_island_area(grid: Sequence[Sequence[str]]) -> int:
    """Return the number of cells in the largest island, or 0 when there is no land."""
    _, largest = count_and_largest_area(grid)
    return largest


def count_islands_from_text(text: str) -> int:
    """Return the number of islands for a map given as "m n" followed by m rows."""
    lines = [line.strip() for line in text.strip().splitlines()]
    if not lines:
        raise ValueError("the text is empty")
    header = lines[0].split()
    if len(header) != 2:
        raise ValueError("the first line must hold two sizes")
    rows, cols = _parse_size(header[0]), _parse_size(header[1])
    grid = lines[1:]
    if len(grid) != rows:
        raise ValueError(f"expected {rows} rows, got {len(grid)}")
    for row in grid:
        _check_row(row, cols)
    return count_islands(grid)


def count_and_largest_area(grid: Sequence[Sequence[str]]) -> tuple[int, int]:
    """Return (number of islands, area of the largest island) in a single pass.

    The grid is not modified. An empty grid gives (0, 0). Raise ValueError for a bare
    string, an empty row, uneven rows, or an unknown cell.
    """
    if isinstance(grid, str):
        raise ValueError("grid must be a list of rows, not one string")
    if not grid:
        return 0, 0
    rows, cols = len(grid), len(grid[0])
    if cols == 0:
        raise ValueError("rows must not be empty")
    for row in grid:
        _check_row(row, cols)

    visited = [[False] * cols for _ in range(rows)]

    def explore(start_r: int, start_c: int) -> int:
        """Visit one whole island and return its area."""
        area = 0
        stack = [(start_r, start_c)]
        while stack:
            r, c = stack.pop()
            visited[r][c] = True
            area += 1
            for dr, dc in _DIRECTIONS:
                nr, nc = r + dr, c + dc
                if not (0 <= nr < rows and 0 <= nc < cols):
                    continue
                if grid[nr][nc] == LAND and not visited[nr][nc]:
                    stack.append((nr, nc))
        return area

    count = 0
    largest = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == LAND and not visited[r][c]:
                count += 1
                largest = max(largest, explore(r, c))
    return count, largest


class _DisjointSet:
    """Union-find over islands, with the area of each island stored at its root."""

    def __init__(self, areas: Sequence[int]) -> None:
        self._parent = list(range(len(areas)))
        self._size = [1] * len(areas)
        self.areas = list(areas)

    def add(self) -> int:
        """Create a new island with area 0 and return its id."""
        node = len(self._parent)
        self._parent.append(node)
        self._size.append(1)
        self.areas.append(0)
        return node

    def find(self, node: int) -> int:
        """Return the root of the node, and shorten the path on the way."""
        while self._parent[node] != node:
            self._parent[node] = self._parent[self._parent[node]]
            node = self._parent[node]
        return node

    def union(self, a: int, b: int) -> bool:
        """Join two islands. Return False when they were already the same island."""
        a, b = self.find(a), self.find(b)
        if a == b:
            return False
        if self._size[a] < self._size[b]:
            a, b = b, a
        self._parent[b] = a
        self._size[a] += self._size[b]
        self.areas[a] += self.areas[b]
        return True


class IslandStream:
    """Answer island questions about a map whose rows arrive one at a time.

    Only the labels of the last row and the areas of the islands that touch it are kept.
    """

    def __init__(self, width: int) -> None:
        """Start with no rows. Raise ValueError unless width is an integer >= 1."""
        if isinstance(width, bool) or not isinstance(width, int) or width < 1:
            raise ValueError("width must be an integer of at least 1")
        self._width = width
        self._count = 0
        self._largest = 0
        self._labels: list[int | None] = [None] * width
        self._areas: list[int] = []

    def add_row(self, row: Sequence[str]) -> None:
        """Add the next row of the map below the earlier rows.

        Raise ValueError, and change nothing, when the row is not valid.
        """
        _check_row(row, self._width)

        islands = _DisjointSet(self._areas)
        nodes: list[int | None] = [None] * self._width
        for c, cell in enumerate(row):
            if cell != LAND:
                continue
            left = nodes[c - 1] if c > 0 else None
            if left is None:
                node = islands.add()
                self._count += 1
            else:
                node = left
            nodes[c] = node
            islands.areas[islands.find(node)] += 1
            above = self._labels[c]
            if above is not None and islands.union(node, above):
                self._count -= 1

        # Compact the labels so that only islands on the new frontier are kept.
        roots: list[int] = []
        labels: list[int | None] = [None] * self._width
        for c, node in enumerate(nodes):
            if node is None:
                continue
            root = islands.find(node)
            if root not in roots:
                roots.append(root)
            labels[c] = roots.index(root)

        self._labels = labels
        self._areas = [islands.areas[root] for root in roots]
        self._largest = max(self._areas, default=0)

    def count(self) -> int:
        """Return the number of islands in the rows received so far."""
        return self._count

    def largest_area(self) -> int:
        """Return the largest island area in the rows received so far, or 0."""
        return self._largest

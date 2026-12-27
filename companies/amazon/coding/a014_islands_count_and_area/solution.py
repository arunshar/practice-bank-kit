"""a014: count islands on a map, measure the largest one, and handle a stream of rows."""

from __future__ import annotations

from collections.abc import Sequence

LAND = "1"
WATER = "0"


def _check_row(row: Sequence[str], width: int) -> None:
    """Raise ValueError unless the row has `width` cells and each is LAND or WATER."""
    if len(row) != width:
        raise ValueError(f"expected a row of length {width}, got {len(row)}")
    for cell in row:
        if cell != LAND and cell != WATER:
            raise ValueError(f"unknown cell {cell!r}")


def count_islands(grid: Sequence[Sequence[str]]) -> int:
    """Return the number of islands in the grid.

    The input rules are the same as for count_and_largest_area.
    """
    return count_and_largest_area(grid)[0]


def _parse_size(token: str) -> int:
    """Return the positive integer in the token, which must use ASCII digits only."""
    if any(ch not in "0123456789" for ch in token):
        raise ValueError(f"bad size {token!r}")
    value = int(token)
    if value < 1:
        raise ValueError("sizes must be at least 1")
    return value


def count_islands_from_text(text: str) -> int:
    """Return the number of islands for a map given as text.

    The first line holds "m n" and the next m lines hold n characters each. Spaces
    around a line and blank lines at the start or end are ignored. Raise ValueError
    when the text does not follow this format.
    """
    lines = [line.strip() for line in text.strip().splitlines()]
    if not lines:
        raise ValueError("the text is empty")
    sizes = lines[0].split()
    if len(sizes) != 2:
        raise ValueError("the first line must hold two sizes")
    rows, cols = _parse_size(sizes[0]), _parse_size(sizes[1])
    grid = lines[1:]
    if len(grid) != rows:
        raise ValueError(f"expected {rows} rows, got {len(grid)}")
    for row in grid:
        _check_row(row, cols)
    return count_islands(grid)


def largest_island_area(grid: Sequence[Sequence[str]]) -> int:
    """Return the number of cells in the largest island, or 0 when there is no land.

    The input rules are the same as for count_and_largest_area.
    """
    return count_and_largest_area(grid)[1]


def count_and_largest_area(grid: Sequence[Sequence[str]]) -> tuple[int, int]:
    """Return (number of islands, area of the largest island) for the grid.

    Cells connect up, down, left and right. The result is (0, 0) when there is no
    land or no row. The grid is not modified. Raise ValueError for one bare string, an
    empty row, rows of different lengths, or a cell that is not LAND or WATER.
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

    # A separate table keeps the caller's grid unchanged.
    seen = [bytearray(cols) for _ in range(rows)]
    count = 0
    largest = 0
    for start_r in range(rows):
        for start_c in range(cols):
            if grid[start_r][start_c] != LAND or seen[start_r][start_c]:
                continue
            # This land was not reached from any earlier island, so it is a new one.
            count += 1
            area = 0
            seen[start_r][start_c] = 1
            stack = [(start_r, start_c)]
            while stack:
                r, c = stack.pop()
                area += 1
                for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                    if (
                        0 <= nr < rows
                        and 0 <= nc < cols
                        and grid[nr][nc] == LAND
                        and not seen[nr][nc]
                    ):
                        # Mark on push, so no cell can enter the stack twice.
                        seen[nr][nc] = 1
                        stack.append((nr, nc))
            largest = max(largest, area)
    return count, largest


class IslandStream:
    """Answer island questions about a map whose rows arrive one at a time.

    The stored state may grow with the row width, but not with the number of rows.
    """

    def __init__(self, width: int) -> None:
        """Start with no rows. Raise ValueError unless width is an integer >= 1."""
        if not isinstance(width, int) or isinstance(width, bool) or width < 1:
            raise ValueError("width must be an integer of at least 1")
        self._width = width
        self._count = 0
        self._largest = 0
        # _labels[c] is the island number of column c in the last row, or -1 for water.
        # Only islands that touch the last row have a number, and _areas is indexed by it.
        self._labels = [-1] * width
        self._areas: list[int] = []

    def add_row(self, row: Sequence[str]) -> None:
        """Add the next row of the map below the earlier rows.

        Raise ValueError, and change nothing, when the row has the wrong length or
        holds a cell that is not LAND or WATER.
        """
        _check_row(row, self._width)

        # Nodes 0..k-1 are the islands that touch the previous row.
        # Each run of land in the new row then adds one more node.
        areas = self._areas[:]
        parent = list(range(len(areas)))
        size = [1] * len(areas)

        def find(node: int) -> int:
            while parent[node] != node:
                parent[node] = parent[parent[node]]
                node = parent[node]
            return node

        nodes = [-1] * self._width
        for c, cell in enumerate(row):
            if cell != LAND:
                continue
            if c > 0 and nodes[c - 1] != -1:
                nodes[c] = nodes[c - 1]
            else:
                # A new run counts as a new island until it meets something above.
                nodes[c] = len(parent)
                parent.append(nodes[c])
                size.append(1)
                areas.append(0)
                self._count += 1
            root = find(nodes[c])
            areas[root] += 1
            if self._labels[c] != -1:
                other = find(self._labels[c])
                if other != root:
                    # Two islands become one, so the count drops by one.
                    if size[root] < size[other]:
                        root, other = other, root
                    parent[other] = root
                    size[root] += size[other]
                    areas[root] += areas[other]
                    self._count -= 1

        # Renumber the islands that touch the new row, and forget all the others.
        new_number: dict[int, int] = {}
        new_areas: list[int] = []
        for c, node in enumerate(nodes):
            if node == -1:
                continue
            root = find(node)
            if root not in new_number:
                new_number[root] = len(new_areas)
                new_areas.append(areas[root])
            nodes[c] = new_number[root]
        self._labels = nodes
        self._areas = new_areas
        # Only an island that touches the new row can have grown.
        self._largest = max(self._largest, max(new_areas, default=0))

    def count(self) -> int:
        """Return the number of islands in the rows received so far."""
        return self._count

    def largest_area(self) -> int:
        """Return the largest island area in the rows received so far, or 0."""
        return self._largest

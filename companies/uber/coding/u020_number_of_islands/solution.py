"""u020: count islands in a grid, with the reported variants and follow-ups."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence

LAND = "1"
WATER = "0"

# Cell values of the spread variant.
EMPTY = 0
HEALTHY = 1
INFECTED = 2


def _is_int(value: object) -> bool:
    """Return True for a real integer, and False for a boolean."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_row(row: Sequence[str], width: int) -> None:
    """Raise ValueError unless the row has `width` cells and each is LAND or WATER."""
    if len(row) != width:
        raise ValueError(f"expected a row of length {width}, got {len(row)}")
    for cell in row:
        if cell != LAND and cell != WATER:
            raise ValueError(f"unknown cell {cell!r}")


def _grid_size(grid: Sequence[Sequence[str]]) -> tuple[int, int]:
    """Validate the grid and return (rows, cols)."""
    if isinstance(grid, str):
        raise ValueError("grid must be a list of rows, not one string")
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for row in grid:
        _check_row(row, cols)
    return rows, cols


# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------
def num_islands(grid: Sequence[Sequence[str]]) -> int:
    """Return the number of islands in the grid.

    Cells connect up, down, left and right. A grid with no cells has 0 islands. The
    grid is not modified. Raise ValueError for one bare string, for rows of different
    lengths, or for a cell that is not LAND or WATER.
    """
    rows, cols = _grid_size(grid)
    # A separate table keeps the caller's grid unchanged.
    seen = [bytearray(cols) for _ in range(rows)]
    count = 0
    for start_r in range(rows):
        for start_c in range(cols):
            if grid[start_r][start_c] != LAND or seen[start_r][start_c]:
                continue
            # No earlier search reached this land, so it belongs to a new island.
            count += 1
            seen[start_r][start_c] = 1
            stack = [(start_r, start_c)]
            while stack:
                r, c = stack.pop()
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
    return count


def _parse_size(token: str) -> int:
    """Return the positive integer in the token, which must use ASCII digits only."""
    if any(ch not in "0123456789" for ch in token):
        raise ValueError(f"bad size {token!r}")
    value = int(token)
    if value < 1:
        raise ValueError("sizes must be at least 1")
    return value


def num_islands_from_text(text: str) -> int:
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
    return num_islands(grid)


# ---------------------------------------------------------------------------
# Union-find, shared by the second method and by the two "land is added" functions
# ---------------------------------------------------------------------------
class _DisjointSets:
    """Union-find over integer keys that are added one at a time."""

    def __init__(self) -> None:
        self._parent: dict[int, int] = {}
        self._size: dict[int, int] = {}
        self.count = 0  # number of sets
        self.largest = 0  # size of the largest set

    def __contains__(self, key: int) -> bool:
        return key in self._parent

    def add(self, key: int) -> None:
        """Add a new key as a set of its own."""
        self._parent[key] = key
        self._size[key] = 1
        self.count += 1
        self.largest = max(self.largest, 1)

    def _find(self, key: int) -> int:
        parent = self._parent
        while parent[key] != key:
            parent[key] = parent[parent[key]]  # path halving
            key = parent[key]
        return key

    def union(self, a: int, b: int) -> None:
        """Join the sets of a and b. Nothing changes when they are the same set."""
        a, b = self._find(a), self._find(b)
        if a == b:
            return
        if self._size[a] < self._size[b]:
            a, b = b, a
        self._parent[b] = a
        self._size[a] += self._size.pop(b)
        self.count -= 1
        self.largest = max(self.largest, self._size[a])


def num_islands_second_method(grid: Sequence[Sequence[str]]) -> int:
    """Return the same number as num_islands, computed with a different method.

    The input rules are the same as for num_islands.
    """
    rows, cols = _grid_size(grid)
    sets = _DisjointSets()
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != LAND:
                continue
            key = r * cols + c
            sets.add(key)
            # Looking up and left is enough, because every edge is then seen once.
            if r > 0 and grid[r - 1][c] == LAND:
                sets.union(key, key - cols)
            if c > 0 and grid[r][c - 1] == LAND:
                sets.union(key, key - 1)
    return sets.count


# ---------------------------------------------------------------------------
# Land is added one cell at a time
# ---------------------------------------------------------------------------
def _replay(
    m: int, n: int, positions: Iterable[Sequence[int]]
) -> Iterator[tuple[int, int]]:
    """Yield (island count, largest island size) after each position becomes land."""
    for size in (m, n):
        if not _is_int(size) or size < 1:
            raise ValueError(f"m and n must be integers of at least 1, got {size!r}")
    sets = _DisjointSets()
    for position in positions:
        if not isinstance(position, (list, tuple)) or len(position) != 2:
            raise ValueError(f"expected [row, column], got {position!r}")
        r, c = position
        # A negative index would silently name another cell, so check the range first.
        if not (_is_int(r) and _is_int(c) and 0 <= r < m and 0 <= c < n):
            raise ValueError(f"position {position!r} is outside the grid")
        key = r * n + c
        if key not in sets:
            sets.add(key)
            # The column checks stop a row end from joining the next row's start.
            # A key above or below the grid is never in the sets.
            if c > 0 and key - 1 in sets:
                sets.union(key, key - 1)
            if c + 1 < n and key + 1 in sets:
                sets.union(key, key + 1)
            if key - n in sets:
                sets.union(key, key - n)
            if key + n in sets:
                sets.union(key, key + n)
        yield sets.count, sets.largest


def num_islands2(m: int, n: int, positions: Iterable[Sequence[int]]) -> list[int]:
    """Return the number of islands after each operation, in order.

    The m by n grid starts as all water, and each [row, column] turns one cell into
    land. A cell that is already land changes nothing but still gets an entry. Raise
    ValueError when m or n is not an integer of at least 1, or when a position is not
    two integers inside the grid.
    """
    return [count for count, _ in _replay(m, n, positions)]


def largest_island_sizes(
    m: int, n: int, positions: Iterable[Sequence[int]]
) -> list[int]:
    """Return the number of cells in the largest island after each operation, in order.

    The input rules are the same as for num_islands2.
    """
    return [largest for _, largest in _replay(m, n, positions)]


# ---------------------------------------------------------------------------
# Spread variant
# ---------------------------------------------------------------------------
def spread_rounds(grid: Sequence[Sequence[int]]) -> int:
    """Return the number of rounds until no healthy cell is left, or -1 if some stay.

    In each round, every HEALTHY cell that shares a side with an INFECTED cell becomes
    INFECTED. EMPTY cells never change. The answer is 0 when no cell is HEALTHY at the
    start. The grid is not modified. Raise ValueError for rows of different lengths, or
    for a cell that is not one of the integers EMPTY, HEALTHY and INFECTED.
    """
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    healthy: set[tuple[int, int]] = set()
    frontier: list[tuple[int, int]] = []
    for r, row in enumerate(grid):
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for c, cell in enumerate(row):
            if not _is_int(cell) or cell not in (EMPTY, HEALTHY, INFECTED):
                raise ValueError(f"unknown cell {cell!r}")
            if cell == HEALTHY:
                healthy.add((r, c))
            elif cell == INFECTED:
                frontier.append((r, c))

    rounds = 0
    # All infected cells start together, and one pass of the loop is one round.
    while healthy and frontier:
        rounds += 1
        next_frontier = []
        for r, c in frontier:
            for cell in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if cell in healthy:
                    healthy.remove(cell)
                    next_frontier.append(cell)
        if not next_frontier:
            break  # the remaining healthy cells cannot be reached
        frontier = next_frontier
    return -1 if healthy else rounds


# ---------------------------------------------------------------------------
# The grid is too large for memory
# ---------------------------------------------------------------------------
def num_islands_from_cells(land_cells: Iterable[Sequence[int]]) -> int:
    """Return the number of islands when the input lists only the land cells.

    Each item is a (row, column) pair, and every other cell is water. The grid has no
    size limit. A repeated pair counts once. Raise ValueError when an item is not two
    integers of at least 0.
    """
    unreached: set[tuple[int, int]] = set()
    for cell in land_cells:
        if (
            not isinstance(cell, (list, tuple))
            or len(cell) != 2
            or not all(_is_int(v) and v >= 0 for v in cell)
        ):
            raise ValueError(f"expected two integers of at least 0, got {cell!r}")
        unreached.add((cell[0], cell[1]))
    count = 0
    while unreached:
        count += 1
        stack = [unreached.pop()]
        while stack:
            r, c = stack.pop()
            for cell in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if cell in unreached:
                    unreached.remove(cell)
                    stack.append(cell)
    return count


class IslandStream:
    """Count the islands of a map whose rows arrive one at a time.

    The stored state may grow with the row width, but not with the number of rows.
    """

    def __init__(self, width: int) -> None:
        """Start with no rows. Raise ValueError unless width is an integer >= 1."""
        if not _is_int(width) or width < 1:
            raise ValueError("width must be an integer of at least 1")
        self._width = width
        self._count = 0
        # _labels[c] is the island number of column c in the last row, or -1 for water.
        # Only islands that touch the last row have a number, and they use 0, 1, 2, ...
        self._labels = [-1] * width

    def add_row(self, row: Sequence[str]) -> None:
        """Add the next row of the map below the earlier rows.

        Raise ValueError, and change nothing, when the row has the wrong length or
        holds a cell that is not LAND or WATER.
        """
        _check_row(row, self._width)

        # The first nodes are the islands that touch the previous row.
        # Each run of land in the new row then adds one more node.
        parent = list(range(max(self._labels) + 1))
        size = [1] * len(parent)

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
                self._count += 1
            if self._labels[c] != -1:
                root, other = find(nodes[c]), find(self._labels[c])
                if other != root:
                    # Two islands become one, so the count drops by one.
                    if size[root] < size[other]:
                        root, other = other, root
                    parent[other] = root
                    size[root] += size[other]
                    self._count -= 1

        # Renumber the islands that touch the new row, and forget all the others.
        new_number: dict[int, int] = {}
        for c, node in enumerate(nodes):
            if node != -1:
                nodes[c] = new_number.setdefault(find(node), len(new_number))
        self._labels = nodes

    def count(self) -> int:
        """Return the number of islands in the rows received so far."""
        return self._count

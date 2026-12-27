"""Island counting on a binary grid, together with the follow-up variants.

All traversals are iterative, so grid size is not limited by the recursion depth.
Every function runs in time linear in the number of cells, apart from the sort that
builds a shape key. Land is 1 or "1", water is 0 or "0", and any other cell raises
ValueError.
"""
from __future__ import annotations

from collections import Counter, deque
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass

Cell = tuple[int, int]
Shape = tuple[Cell, ...]
Grid = Sequence[Sequence[object]]

DIRECTIONS = ((-1, 0), (0, 1), (1, 0), (0, -1))


# ------------------------------------------------------------------ helpers

def _parse_cell(cell: object) -> bool:
    """Return True for land and False for water, and reject anything else."""
    if type(cell) is int and cell in (0, 1):
        return cell == 1
    if type(cell) is str and cell in ("0", "1"):
        return cell == "1"
    raise ValueError(f"invalid cell {cell!r}: expected 0, 1, '0' or '1'")


def _parse_grid(grid: Grid) -> list[bytearray]:
    """Copy the grid into rows of 0/1 bytes and check that it is rectangular."""
    land = [bytearray(_parse_cell(cell) for cell in row) for row in grid]
    if any(len(row) != len(land[0]) for row in land):
        raise ValueError("all rows must have the same length")
    return land


def _shape_of(rows: Sequence[Sequence[object]]) -> tuple[int, int]:
    """Return (number of rows, number of columns)."""
    return len(rows), len(rows[0]) if rows else 0


def _neighbors(r: int, c: int, rows: int, cols: int) -> Iterator[Cell]:
    """Yield the in-bounds cells that share a side with (r, c)."""
    for dr, dc in DIRECTIONS:
        nr, nc = r + dr, c + dc
        if 0 <= nr < rows and 0 <= nc < cols:
            yield nr, nc


def _islands(grid: Grid) -> Iterator[list[Cell]]:
    """Yield the cells of each island, in row-major order of discovery."""
    todo = _parse_grid(grid)
    rows, cols = _shape_of(todo)
    for r in range(rows):
        for c in range(cols):
            if not todo[r][c]:
                continue
            todo[r][c] = 0
            island = [(r, c)]
            queue = deque(island)
            while queue:
                for nr, nc in _neighbors(*queue.popleft(), rows, cols):
                    if todo[nr][nc]:
                        todo[nr][nc] = 0
                        island.append((nr, nc))
                        queue.append((nr, nc))
            yield island


# ------------------------------------------------------------------ counting

def num_islands(grid: Grid) -> int:
    """Return the number of islands without modifying the grid."""
    return sum(1 for _ in _islands(grid))


def num_islands_in_place(grid: list[list]) -> int:
    """Return the number of islands, sinking every land cell of the input."""
    if any(not isinstance(row, list) for row in grid):
        raise ValueError("rows must be lists so that they can be modified")
    if len({id(row) for row in grid}) != len(grid):
        raise ValueError("each row must be its own list object")
    rows, cols = _shape_of(grid)
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for cell in row:
            _parse_cell(cell)

    def sink(r: int, c: int) -> None:
        grid[r][c] = "0" if isinstance(grid[r][c], str) else 0

    count = 0
    for r in range(rows):
        for c in range(cols):
            if not _parse_cell(grid[r][c]):
                continue
            count += 1
            sink(r, c)
            stack = [(r, c)]
            while stack:
                for nr, nc in _neighbors(*stack.pop(), rows, cols):
                    if _parse_cell(grid[nr][nc]):
                        sink(nr, nc)
                        stack.append((nr, nc))
    return count


def count_and_max_area(grid: Grid) -> tuple[int, int]:
    """Return (number of islands, size of the largest island)."""
    count = largest = 0
    for island in _islands(grid):
        count += 1
        largest = max(largest, len(island))
    return count, largest


def largest_region(grid: Grid) -> int:
    """Return the size of the largest connected region of 1s."""
    return count_and_max_area(grid)[1]


def longest_run(cells: Sequence[object]) -> int:
    """Return the length of the longest run of consecutive 1s."""
    best = current = 0
    for cell in cells:
        current = current + 1 if _parse_cell(cell) else 0
        best = max(best, current)
    return best


# ------------------------------------------------------------------ shapes

def _normalize(cells: Iterable[Cell]) -> Shape:
    """Return the sorted cells as offsets from the first one."""
    ordered = sorted(cells)
    r0, c0 = ordered[0]
    return tuple((r - r0, c - c0) for r, c in ordered)


def _canonical(cells: Iterable[Cell]) -> Shape:
    """Return one key shared by all rotations and mirror images of a shape."""
    keys = []
    rotated = list(cells)
    for _ in range(4):
        rotated = [(c, -r) for r, c in rotated]
        mirrored = [(-r, -c) for r, c in rotated]
        keys.append(_normalize(rotated))
        keys.append(_normalize(mirrored))
    return min(keys)


def shape_counts(grid: Grid, allow_turns: bool = False) -> dict[Shape, int]:
    """Return how many islands have each shape.

    With allow_turns, rotations and mirror images count as the same shape.
    """
    key = _canonical if allow_turns else _normalize
    return dict(Counter(key(island) for island in _islands(grid)))


def count_islands_sharing_shape(grid: Grid, allow_turns: bool = False) -> int:
    """Return the number of islands whose shape appears at least twice."""
    return sum(n for n in shape_counts(grid, allow_turns).values() if n > 1)


def count_distinct_shapes(grid: Grid, allow_turns: bool = False) -> int:
    """Return the number of different shapes."""
    return len(shape_counts(grid, allow_turns))


# ------------------------------------------------------------------ perimeter

def island_perimeters(grid: Grid) -> list[int]:
    """Return the boundary length of each island, in discovery order."""
    perimeters = []
    for island in _islands(grid):
        exposed = 0
        for r, c in island:
            for dr, dc in DIRECTIONS:
                if (r + dr, c + dc) not in island:
                    exposed += 1
        perimeters.append(exposed)
    return perimeters


def total_perimeter(grid: Grid) -> int:
    """Return the boundary length of all islands together."""
    land = _parse_grid(grid)
    rows, cols = _shape_of(land)
    total = 0
    for r in range(rows):
        for c in range(cols):
            if land[r][c]:
                total += 4 - sum(land[nr][nc] for nr, nc in _neighbors(r, c, rows, cols))
    return total


# ------------------------------------------------------------------ water flow

def cells_reaching_edge(heights: Sequence[Sequence[int]]) -> list[Cell]:
    """Return the cells from which water can reach the edge, in row-major order.

    The search runs uphill from the border, so one BFS covers the whole grid.
    """
    rows, cols = _shape_of(heights)
    for row in heights:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        if any(type(height) is not int for height in row):
            raise ValueError("heights must be integers")
    drains = [bytearray(cols) for _ in range(rows)]
    queue: deque[Cell] = deque()
    for r in range(rows):
        for c in range(cols):
            if r in (0, rows - 1) or c in (0, cols - 1):
                drains[r][c] = 1
                queue.append((r, c))
    while queue:
        r, c = queue.popleft()
        for nr, nc in _neighbors(r, c, rows, cols):
            if not drains[nr][nc] and heights[nr][nc] > heights[r][c]:
                drains[nr][nc] = 1
                queue.append((nr, nc))
    return [(r, c) for r in range(rows) for c in range(cols) if drains[r][c]]


# ------------------------------------------------------------------ large grids

class _DisjointSets:
    """Union-find with path halving and union by size."""

    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.size = [1] * n

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> bool:
        """Merge the sets of a and b. Return False when they already match."""
        a, b = self.find(a), self.find(b)
        if a == b:
            return False
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.parent[b] = a
        self.size[a] += self.size[b]
        return True


def num_islands_streaming(rows: Iterable[Sequence[object]]) -> int:
    """Return the number of islands and carry only one row of labels forward."""
    count = 0
    previous: list[int] | None = None  # component label per column, 0 for water
    for row in rows:
        land = [_parse_cell(cell) for cell in row]
        if previous is None:
            previous = [0] * len(land)
        elif len(land) != len(previous):
            raise ValueError("all rows must have the same length")
        used = max(previous, default=0)
        fresh = used
        labels = [0] * len(land)
        for c, is_land in enumerate(land):
            if is_land:
                if c == 0 or not land[c - 1]:
                    fresh += 1
                labels[c] = fresh
        count += fresh - used
        sets = _DisjointSets(fresh + 1)
        for old, new in zip(previous, labels):
            if old and new and sets.union(old, new):
                count -= 1
        renumbered: dict[int, int] = {}
        previous = [renumbered.setdefault(sets.find(label), len(renumbered) + 1) if label else 0
                    for label in labels]
    return count


@dataclass(frozen=True)
class BlockSummary:
    """What one block reports. In the four border tuples, 0 is water and 1..edge_count
    are local labels of the components that touch the block's border."""

    interior_count: int  # components that touch no side of the block
    edge_count: int      # components that touch at least one side
    top: tuple[int, ...]
    bottom: tuple[int, ...]
    left: tuple[int, ...]
    right: tuple[int, ...]


def summarize_block(block: Grid) -> BlockSummary:
    """Label the components of one non-empty block and report its border."""
    rows, cols = _shape_of(block)
    if rows == 0 or cols == 0:
        raise ValueError("a block must hold at least one cell")
    labels = [[0] * cols for _ in range(rows)]
    interior_count = edge_count = 0
    for island in _islands(block):
        if any(r in (0, rows - 1) or c in (0, cols - 1) for r, c in island):
            edge_count += 1
            for r, c in island:
                labels[r][c] = edge_count
        else:
            interior_count += 1
    return BlockSummary(
        interior_count=interior_count,
        edge_count=edge_count,
        top=tuple(labels[0]),
        bottom=tuple(labels[-1]),
        left=tuple(row[0] for row in labels),
        right=tuple(row[-1] for row in labels),
    )


def _check_summary(block: BlockSummary) -> None:
    """Raise ValueError when a summary contradicts itself."""
    if block.interior_count < 0 or block.edge_count < 0:
        raise ValueError("component counts must not be negative")
    for side in (block.top, block.bottom, block.left, block.right):
        if any(not 0 <= label <= block.edge_count for label in side):
            raise ValueError("border labels must lie in 0..edge_count")


def merge_block_summaries(blocks: Sequence[Sequence[BlockSummary]]) -> int:
    """Return the number of islands on the whole map from its block summaries."""
    if any(len(row) != len(blocks[0]) for row in blocks):
        raise ValueError("all rows of blocks must have the same length")
    offsets: list[list[int]] = []
    edge_total = interior_total = 0
    for row in blocks:
        offsets.append([])
        for block in row:
            _check_summary(block)
            offsets[-1].append(edge_total)
            edge_total += block.edge_count
            interior_total += block.interior_count
    sets = _DisjointSets(edge_total + 1)

    def stitch(side_a: tuple[int, ...], offset_a: int,
               side_b: tuple[int, ...], offset_b: int) -> int:
        """Join the components that face each other and return how many joins were made."""
        if len(side_a) != len(side_b):
            raise ValueError("neighboring blocks must have sides of equal length")
        contacts = {(offset_a + a, offset_b + b) for a, b in zip(side_a, side_b) if a and b}
        for a, b in contacts:
            sets.union(a, b)
        return len(contacts)

    joins = 0
    for i, row in enumerate(blocks):
        for j, block in enumerate(row):
            if j + 1 < len(row):
                joins += stitch(block.right, offsets[i][j], row[j + 1].left, offsets[i][j + 1])
            if i + 1 < len(blocks):
                joins += stitch(block.bottom, offsets[i][j],
                                blocks[i + 1][j].top, offsets[i + 1][j])
    return interior_total + edge_total - joins


def num_islands_in_blocks(grid: Grid, block_rows: int, block_cols: int) -> int:
    """Return the number of islands by processing one block at a time."""
    if block_rows < 1 or block_cols < 1:
        raise ValueError("block sizes must be at least 1")
    rows, cols = _shape_of(grid)
    if any(len(row) != cols for row in grid):
        raise ValueError("all rows must have the same length")
    summaries = [
        [summarize_block([row[c:c + block_cols] for row in grid[r:r + block_rows]])
         for c in range(0, cols, block_cols)]
        for r in range(0, rows, block_rows)
    ]
    return merge_block_summaries(summaries)

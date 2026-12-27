"""b001: count islands on a grid, plus the follow-up family.

Every traversal uses an explicit queue or stack, so Python's recursion limit does not
matter. A grid is a sequence of equal-length rows. A cell is 1 or "1" for land and
0 or "0" for water, and any other cell raises ValueError.
"""
from __future__ import annotations

from collections import Counter, deque
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass

Cell = tuple[int, int]
Shape = tuple[Cell, ...]
Grid = Sequence[Sequence[object]]

STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


# ---------------------------------------------------------------- input checks

def _is_land(cell: object) -> bool:
    """Decode one cell. The type test also rejects True and 1.0, which equal 1."""
    if type(cell) is int and cell in (0, 1):
        return cell == 1
    if type(cell) is str and cell in ("0", "1"):
        return cell == "1"
    raise ValueError(f"a cell must be 0, 1, '0' or '1', not {cell!r}")


def _land_mask(grid: Grid) -> list[bytearray]:
    """Copy the grid into one byte per cell (1 = land) and check that it is rectangular."""
    mask = [bytearray(_is_land(cell) for cell in row) for row in grid]
    if any(len(row) != len(mask[0]) for row in mask):
        raise ValueError("every row must have the same length")
    return mask


# ---------------------------------------------------------------- base problem

def num_islands(grid: Grid) -> int:
    """Base problem: Return the number of islands and leave the grid unchanged."""
    # `unvisited` marks land that no search has reached. It is a separate copy, so the
    # caller's grid is never written.
    unvisited = _land_mask(grid)
    rows = len(unvisited)
    cols = len(unvisited[0]) if rows else 0
    count = 0
    for r in range(rows):
        for c in range(cols):
            if not unvisited[r][c]:
                continue
            # The first unvisited land cell starts a new island. Its search clears the rest.
            count += 1
            unvisited[r][c] = 0
            queue = deque([(r, c)])
            while queue:
                cr, cc = queue.popleft()
                for dr, dc in STEPS:
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < rows and 0 <= nc < cols and unvisited[nr][nc]:
                        unvisited[nr][nc] = 0  # mark on push, so each cell is queued once
                        queue.append((nr, nc))
    return count


def num_islands_in_place(grid: list[list]) -> int:
    """Alternative: Return the number of islands and turn every land cell into water."""
    if any(not isinstance(row, list) for row in grid):
        raise ValueError("the in-place version needs rows that are lists")
    if len({id(row) for row in grid}) != len(grid):
        # [[1, 0]] * 3 holds one list three times, so one write would change three rows.
        raise ValueError("the in-place version needs a separate list for each row")
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for row in grid:  # check everything before the first write, without copying the grid
        if len(row) != cols:
            raise ValueError("every row must have the same length")
        for cell in row:
            _is_land(cell)
    count = 0
    for r in range(rows):
        for c in range(cols):
            if not _is_land(grid[r][c]):
                continue
            count += 1
            grid[r][c] = type(grid[r][c])(0)  # 0 stays an int and "0" stays a string
            stack = [(r, c)]
            while stack:
                cr, cc = stack.pop()
                for dr, dc in STEPS:
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < rows and 0 <= nc < cols and _is_land(grid[nr][nc]):
                        grid[nr][nc] = type(grid[nr][nc])(0)
                        stack.append((nr, nc))
    return count


# ---------------------------------------------------------------- one island at a time

def _iter_islands(grid: Grid) -> Iterator[list[Cell]]:
    """Yield the cells of each island. The first cell is its top row's leftmost cell."""
    unvisited = _land_mask(grid)
    rows = len(unvisited)
    cols = len(unvisited[0]) if rows else 0
    for r in range(rows):
        for c in range(cols):
            if not unvisited[r][c]:
                continue
            unvisited[r][c] = 0
            cells = [(r, c)]
            for cr, cc in cells:  # the list grows while we read it, so it is the BFS queue
                for dr, dc in STEPS:
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < rows and 0 <= nc < cols and unvisited[nr][nc]:
                        unvisited[nr][nc] = 0
                        cells.append((nr, nc))
            yield cells


def count_and_max_area(grid: Grid) -> tuple[int, int]:
    """Variant: Return (number of islands, size of the largest one)."""
    count = largest = 0
    for cells in _iter_islands(grid):
        count += 1
        largest = max(largest, len(cells))
    return count, largest


# ---------------------------------------------------------------- matching shapes

def _normalize(cells: Iterable[Cell]) -> Shape:
    """Sort the cells and store them as offsets from the first one."""
    ordered = sorted(cells)
    r0, c0 = ordered[0]
    return tuple((r - r0, c - c0) for r, c in ordered)


def _smallest_turn(cells: Sequence[Cell]) -> Shape:
    """Pick one representative among the 4 rotations and their mirror images."""
    candidates = []
    current = list(cells)
    for _ in range(4):
        current = [(c, -r) for r, c in current]  # quarter turn
        candidates.append(_normalize(current))
        candidates.append(_normalize((r, -c) for r, c in current))  # mirror image
    return min(candidates)


def shape_counts(grid: Grid, allow_turns: bool = False) -> dict[Shape, int]:
    """Variant: Return how many islands have each shape.

    With allow_turns, rotations and mirror images count as the same shape.
    """
    key = _smallest_turn if allow_turns else _normalize
    return dict(Counter(key(cells) for cells in _iter_islands(grid)))


def count_islands_sharing_shape(grid: Grid, allow_turns: bool = False) -> int:
    """Variant: Return the number of islands whose shape appears at least twice."""
    return sum(n for n in shape_counts(grid, allow_turns).values() if n >= 2)


def count_distinct_shapes(grid: Grid, allow_turns: bool = False) -> int:
    """Variant: Return the number of different shapes."""
    return len(shape_counts(grid, allow_turns))


# ---------------------------------------------------------------- perimeter

def island_perimeters(grid: Grid) -> list[int]:
    """Variant: Return the boundary length of each island, in row-major discovery order."""
    result = []
    for cells in _iter_islands(grid):
        members = set(cells)
        # Each cell has 4 sides. A side is boundary unless land lies across it.
        result.append(sum((r + dr, c + dc) not in members
                          for r, c in cells for dr, dc in STEPS))
    return result


def total_perimeter(grid: Grid) -> int:
    """Variant: Return the boundary length of all islands together."""
    mask = _land_mask(grid)
    total = 0
    for r, row in enumerate(mask):
        for c, land in enumerate(row):
            if land:
                total += 4
                # A shared side was counted once from each cell, so remove 2 per pair.
                # The r and c tests stop index -1 from wrapping to the far edge.
                if r > 0 and mask[r - 1][c]:
                    total -= 2
                if c > 0 and row[c - 1]:
                    total -= 2
    return total


# ---------------------------------------------------------------- from 1D to 2D

def longest_run(cells: Sequence[object]) -> int:
    """Warm-up: Return the length of the longest run of consecutive 1s."""
    best = current = 0
    for cell in cells:
        current = current + 1 if _is_land(cell) else 0
        best = max(best, current)
    return best


def largest_region(grid: Grid) -> int:
    """Variant: Return the size of the largest connected region of 1s."""
    return count_and_max_area(grid)[1]


# ---------------------------------------------------------------- water flow

def cells_reaching_edge(heights: Sequence[Sequence[int]]) -> list[Cell]:
    """Variant: Return the cells from which water can reach the edge, in row-major order."""
    rows = len(heights)
    cols = len(heights[0]) if rows else 0
    for row in heights:
        if len(row) != cols:
            raise ValueError("every row must have the same length")
        if any(type(h) is not int for h in row):
            raise ValueError("every height must be an int")
    # Search backwards. Start from every border cell and climb to strictly higher cells.
    reached = [bytearray(cols) for _ in range(rows)]
    queue: deque[Cell] = deque()
    for r in range(rows):
        for c in range(cols):
            if r in (0, rows - 1) or c in (0, cols - 1):
                reached[r][c] = 1
                queue.append((r, c))
    while queue:
        r, c = queue.popleft()
        for dr, dc in STEPS:
            nr, nc = r + dr, c + dc
            if (0 <= nr < rows and 0 <= nc < cols and not reached[nr][nc]
                    and heights[nr][nc] > heights[r][c]):
                reached[nr][nc] = 1
                queue.append((nr, nc))
    return [(r, c) for r in range(rows) for c in range(cols) if reached[r][c]]


# ---------------------------------------------------------------- larger than memory

class _UnionFind:
    """Disjoint sets with path halving and union by size."""

    def __init__(self, size: int) -> None:
        self.parent = list(range(size))
        self.size = [1] * size

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> bool:
        """Join two sets. Return True only when they were separate before."""
        a, b = self.find(a), self.find(b)
        if a == b:
            return False
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.parent[b] = a
        self.size[a] += self.size[b]
        return True


def num_islands_streaming(rows: Iterable[Sequence[object]]) -> int:
    """Variant: Return the number of islands when rows arrive one at a time."""
    count = 0
    above: list[int] = []  # label of each cell in the previous row, 0 for water
    above_labels = 0       # labels in use there are 1..above_labels
    width = None
    for row in rows:
        land = bytearray(_is_land(cell) for cell in row)
        if width is None:
            width = len(land)
            above = [0] * width
        elif len(land) != width:
            raise ValueError("every row must have the same length")
        # Give each run of land in this row a new label after the labels of the row above.
        labels = [0] * width
        next_label = above_labels
        for c in range(width):
            if land[c]:
                if c == 0 or not land[c - 1]:
                    next_label += 1
                labels[c] = next_label
        count += next_label - above_labels
        sets = _UnionFind(next_label + 1)
        for c in range(width):
            if labels[c] and above[c] and sets.union(labels[c], above[c]):
                count -= 1  # two islands turned out to be one
        # Renumber from 1, so the labels never outgrow the width of a row.
        compact: dict[int, int] = {}
        above = [compact.setdefault(sets.find(x), len(compact) + 1) if x else 0
                 for x in labels]
        above_labels = len(compact)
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
    """Variant: Return the summary of one block that holds at least one cell."""
    unvisited = _land_mask(block)
    rows = len(unvisited)
    cols = len(unvisited[0]) if rows else 0
    if rows == 0 or cols == 0:
        raise ValueError("a block must hold at least one cell")
    border_labels: dict[Cell, int] = {}

    def on_border(r: int, c: int) -> bool:
        return r in (0, rows - 1) or c in (0, cols - 1)

    def flood(r: int, c: int, label: int) -> None:
        unvisited[r][c] = 0
        stack = [(r, c)]
        while stack:
            cr, cc = stack.pop()
            if on_border(cr, cc):
                border_labels[cr, cc] = label
            for dr, dc in STEPS:
                nr, nc = cr + dr, cc + dc
                if 0 <= nr < rows and 0 <= nc < cols and unvisited[nr][nc]:
                    unvisited[nr][nc] = 0
                    stack.append((nr, nc))

    # Flood from the border first. Any land left after that touches no side.
    edge_count = interior_count = 0
    for border_pass in (True, False):
        for r in range(rows):
            for c in range(cols):
                if unvisited[r][c] and (on_border(r, c) or not border_pass):
                    if border_pass:
                        edge_count += 1
                    else:
                        interior_count += 1
                    flood(r, c, edge_count)
    return BlockSummary(
        interior_count=interior_count,
        edge_count=edge_count,
        top=tuple(border_labels.get((0, c), 0) for c in range(cols)),
        bottom=tuple(border_labels.get((rows - 1, c), 0) for c in range(cols)),
        left=tuple(border_labels.get((r, 0), 0) for r in range(rows)),
        right=tuple(border_labels.get((r, cols - 1), 0) for r in range(rows)),
    )


def merge_block_summaries(blocks: Sequence[Sequence[BlockSummary]]) -> int:
    """Variant: Return the number of islands on the whole map from its block summaries."""
    if any(len(row) != len(blocks[0]) for row in blocks):
        raise ValueError("every row of blocks must have the same length")
    # Local label k of block (i, j) becomes the global id start[i][j] + k - 1.
    start: list[list[int]] = []
    total_edge = count = 0
    for row in blocks:
        start.append([])
        for block in row:
            if block.interior_count < 0 or block.edge_count < 0:
                raise ValueError("a component count cannot be negative")
            for side in (block.top, block.bottom, block.left, block.right):
                if any(not 0 <= label <= block.edge_count for label in side):
                    raise ValueError("a border label is outside 0..edge_count")
            start[-1].append(total_edge)
            total_edge += block.edge_count
            count += block.interior_count
    count += total_edge
    sets = _UnionFind(total_edge)

    def join(side_a: tuple[int, ...], start_a: int, side_b: tuple[int, ...], start_b: int) -> int:
        if len(side_a) != len(side_b):
            raise ValueError("two neighboring blocks have sides of different lengths")
        return sum(sets.union(start_a + a - 1, start_b + b - 1)
                   for a, b in zip(side_a, side_b) if a and b)

    for i, row in enumerate(blocks):
        for j, block in enumerate(row):
            if j + 1 < len(row):
                count -= join(block.right, start[i][j], row[j + 1].left, start[i][j + 1])
            if i + 1 < len(blocks):
                count -= join(block.bottom, start[i][j], blocks[i + 1][j].top, start[i + 1][j])
    return count


def num_islands_in_blocks(grid: Grid, block_rows: int, block_cols: int) -> int:
    """Variant: Return the number of islands by handling one block at a time."""
    if block_rows < 1 or block_cols < 1:
        raise ValueError("block sizes must be positive")
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    if any(len(row) != cols for row in grid):
        raise ValueError("every row must have the same length")
    return merge_block_summaries([
        [summarize_block([row[c:c + block_cols] for row in grid[r:r + block_rows]])
         for c in range(0, cols, block_cols)]
        for r in range(0, rows, block_rows)
    ])

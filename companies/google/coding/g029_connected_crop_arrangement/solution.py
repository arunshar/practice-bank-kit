"""g029: Connected crop arrangement on a grid.

Core idea: walk the planting area along a Hamiltonian path, which is an order
that visits every cell once so that each step moves to an edge neighbour.
Hand out crops in that order. Each crop then owns a run of consecutive path
cells, and a run of edge-adjacent cells is always 4-connected.

Grids are lists of rows. A cell holds a crop label from 1 to K. In the
two-square variant a cell outside the planting area holds 0.
"""

from __future__ import annotations

from typing import List, Sequence, Tuple

Cell = Tuple[int, int]
Grid = List[List[int]]


def _check_counts(counts: Sequence[int], total: int) -> None:
    """Raise ValueError when the counts cannot fill exactly `total` cells."""
    if any(c < 0 for c in counts):
        raise ValueError("crop counts must be non-negative")
    if sum(counts) != total:
        raise ValueError(f"counts sum to {sum(counts)}, but the area has {total} cells")


def snake_path(n: int, m: int) -> List[Cell]:
    """Boustrophedon order of an n by m grid.

    Row 0 runs left to right, row 1 runs right to left, and so on. The last cell
    of each row sits directly above the first cell of the next row, so every
    consecutive pair of cells shares an edge.
    """
    path: List[Cell] = []
    for r in range(n):
        cols = range(m) if r % 2 == 0 else range(m - 1, -1, -1)
        path.extend((r, c) for c in cols)
    return path


def fill_along_path(path: Sequence[Cell], counts: Sequence[int], rows: int, cols: int) -> Grid:
    """Assign crop 1 to the first counts[0] path cells, crop 2 to the next run, and so on.

    Cells of the bounding box that are not on the path keep the value 0.
    """
    _check_counts(counts, len(path))
    grid: Grid = [[0] * cols for _ in range(rows)]
    i = 0
    for crop, cnt in enumerate(counts, start=1):
        for _ in range(cnt):
            r, c = path[i]
            grid[r][c] = crop
            i += 1
    return grid


def arrange_crops(n: int, m: int, counts: Sequence[int]) -> Grid:
    """Base problem: fill an n by m grid so that every crop forms one 4-connected region.

    Runs in O(n * m) time and O(n * m) space, which is the size of the output.
    """
    if n < 0 or m < 0:
        raise ValueError("grid dimensions must be non-negative")
    return fill_along_path(snake_path(n, m), counts, n, m)


# ---------------------------------------------------------------------------
# Variant: two square gardens, A (n by n) and B (m by m), touching along an edge.
# ---------------------------------------------------------------------------

def two_square_path(n: int, m: int, layout: str = "side") -> Tuple[List[Cell], int, int]:
    """Hamiltonian path over two squares that share an edge.

    layout "side": A on the left, B on the right, both aligned at the top row.
    layout "stack": A on top, B below, both aligned at the left column.
    Returns (path, rows, cols) where rows and cols size the bounding box.

    Construction for "side": walk A as a reversed snake that ends at its top-right
    corner (0, n-1). Step right into B's top-left corner (0, n) and walk B as a
    normal snake. "stack" is the transpose of "side".
    """
    if n < 0 or m < 0:
        raise ValueError("square sizes must be non-negative")
    if layout not in ("side", "stack"):
        raise ValueError("layout must be 'side' or 'stack'")

    # Snake over A that starts at (0, n-1) and moves left on row 0.
    a_from_corner: List[Cell] = []
    for r in range(n):
        cs = range(n - 1, -1, -1) if r % 2 == 0 else range(n)
        a_from_corner.extend((r, c) for c in cs)
    a_part = a_from_corner[::-1]  # now it ends at (0, n-1)

    # Normal snake over B, shifted right by n columns, starting at (0, n).
    b_part = [(r, c + n) for r, c in snake_path(m, m)]

    path = a_part + b_part
    rows, cols = max(n, m), n + m
    if layout == "stack":
        path = [(c, r) for r, c in path]
        rows, cols = cols, rows
    return path, rows, cols


def garden_shape(n: int, m: int, layout: str = "side") -> Grid:
    """Label each cell 1 for garden A, 2 for garden B and 0 for outside. Useful for display."""
    path, rows, cols = two_square_path(n, m, layout)
    return fill_along_path(path, [n * n, m * m], rows, cols)


def arrange_two_squares(n: int, m: int, counts: Sequence[int], layout: str = "side") -> Grid:
    """Variant: fill the two-square area so that every crop is one 4-connected region.

    Cells outside both squares hold 0. Runs in O(n^2 + m^2) time beyond the bounding box.
    """
    path, rows, cols = two_square_path(n, m, layout)
    return fill_along_path(path, counts, rows, cols)


def render(grid: Grid) -> List[str]:
    """Render a grid as strings, with a space for cells outside the area (value 0)."""
    return ["".join(" " if v == 0 else str(v) for v in row).rstrip() for row in grid]


if __name__ == "__main__":
    for line in render(arrange_crops(3, 4, [5, 4, 3])):
        print(line)
    print()
    for line in render(garden_shape(2, 3, "side")):
        print(line)

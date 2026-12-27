"""w015: count islands and measure their coastline on a map of '0' and '1' cells."""

from __future__ import annotations

from typing import Iterable, Sequence

_ASCII_DIGITS = frozenset("0123456789")


def count_islands_and_coastline(grid: Sequence[str]) -> tuple[int, int]:
    """Return (number of islands, total coastline length).

    '1' is land and '0' is water. Land cells that share a side form one island.
    A side of a land cell counts 1 when it faces water or the map border.
    Raise ValueError when the grid is empty, ragged or holds another character.
    """
    lengths = island_coastlines(grid)
    return len(lengths), sum(lengths)


def island_coastlines(grid: Sequence[str]) -> list[int]:
    """Return the coastline length of each island.

    Islands are ordered by their first land cell, reading row by row from the
    top and left to right. Return an empty list when there is no land.
    Raise ValueError for the same bad grids as count_islands_and_coastline.
    """
    width = _check_grid(grid)
    # One flat array with a frame of water around the map. The frame removes
    # every bounds check, because each map cell then has four real neighbors.
    stride = width + 2
    is_land = bytearray(stride)
    for row in grid:
        is_land += b"\0" + bytes(ch == "1" for ch in row) + b"\0"
    is_land += bytes(stride)

    # Copy of is_land in which visited land is cleared. We need both arrays:
    # visited land must still look like land when we count coastline sides.
    unvisited = bytearray(is_land)
    offsets = (1, -1, stride, -stride)
    lengths: list[int] = []

    start = unvisited.find(1)
    while start != -1:
        unvisited[start] = 0  # Mark on push, so no cell is pushed twice.
        stack = [start]
        coastline = 0
        while stack:
            cell = stack.pop()
            for offset in offsets:
                neighbor = cell + offset
                if not is_land[neighbor]:
                    coastline += 1
                elif unvisited[neighbor]:
                    unvisited[neighbor] = 0
                    stack.append(neighbor)
        lengths.append(coastline)
        start = unvisited.find(1, start + 1)
    return lengths


def sea_coastline(grid: Sequence[str]) -> int:
    """Return the total coastline length without lake shores.

    Everything outside the map is sea. A water cell is sea when it can reach
    the outside by up, down, left and right moves over water. Other water is
    lake, and a side that faces a lake counts 0.
    Raise ValueError for the same bad grids as count_islands_and_coastline.
    """
    width = _check_grid(grid)
    water, land, wall = 0, 1, 2
    # Inner frame: sea around the map. Outer frame: wall that stops the search.
    stride = width + 4
    side = bytes((wall, water))
    cells = bytearray([wall]) * stride
    cells += side + bytes(width) + side[::-1]
    for row in grid:
        cells += side + bytes(land if ch == "1" else water for ch in row) + side[::-1]
    cells += side + bytes(width) + side[::-1]
    cells += bytearray([wall]) * stride

    start = stride + 1  # Top left cell of the sea frame.
    cells[start] = wall  # Visited sea is never entered again, like a wall.
    stack = [start]
    coastline = 0
    while stack:
        cell = stack.pop()
        for offset in (1, -1, stride, -stride):
            neighbor = cell + offset
            kind = cells[neighbor]
            if kind == land:
                coastline += 1  # Exactly one sea cell lies across this side.
            elif kind == water:
                cells[neighbor] = wall
                stack.append(neighbor)
    return coastline


def count_islands_and_coastline_from_rows(rows: Iterable[str]) -> tuple[int, int]:
    """Return (number of islands, total coastline length) for rows read once.

    The rules match count_islands_and_coastline. The iterable is read a single
    time, and the memory in use must not grow with the number of rows.
    Raise ValueError when there are no rows, or when a row is not valid.
    """
    if isinstance(rows, str):
        raise ValueError("rows must be an iterable of strings, not one string")
    islands = 0
    coastline = 0
    width = -1
    above: list[int] = []  # Group label of each cell in the last row, -1 = water.
    group_count = 0  # Labels in `above` are 0 .. group_count - 1.

    for index, row in enumerate(rows):
        _check_row(row, index, width)
        if width == -1:
            width = len(row)
            above = [-1] * width

        parent = list(range(group_count))  # Union-find over live groups only.
        current = [-1] * width
        left = -1
        for col, ch in enumerate(row):
            if ch == "0":
                left = -1
                continue
            coastline += 4
            if left == -1:
                # A new run of land is a new island until something joins it.
                left = len(parent)
                parent.append(left)
                islands += 1
            else:
                coastline -= 2  # The shared side was counted from both cells.
            current[col] = left
            if above[col] != -1:
                coastline -= 2
                root_a, root_b = _find(parent, above[col]), _find(parent, left)
                if root_a != root_b:
                    parent[root_b] = root_a
                    islands -= 1

        # Renumber the groups that reach this row, and forget all others.
        new_label: dict[int, int] = {}
        for col, label in enumerate(current):
            if label != -1:
                root = _find(parent, label)
                current[col] = new_label.setdefault(root, len(new_label))
        above = current
        group_count = len(new_label)

    if width == -1:
        raise ValueError("the grid needs at least one row")
    return islands, coastline


def solve_text(text: str) -> str:
    """Read 'm n' and then m rows of length n, and return 'islands coastline'.

    Blank lines and spaces around a line are ignored. Raise ValueError when the
    sizes are not positive ASCII integers or when the rows do not match them.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    header = lines[0].split() if lines else []
    if len(header) != 2 or any(not set(part) <= _ASCII_DIGITS for part in header):
        raise ValueError("the first line must hold two integers, m and n")
    row_count, width = int(header[0]), int(header[1])
    grid = lines[1:]
    if row_count < 1 or width < 1:
        raise ValueError("m and n must be at least 1")
    if len(grid) != row_count:
        raise ValueError(f"expected {row_count} rows, got {len(grid)}")
    if len(grid[0]) != width:
        raise ValueError(f"expected rows of length {width}, got {len(grid[0])}")
    islands, coastline = count_islands_and_coastline(grid)
    return f"{islands} {coastline}"


def _find(parent: list[int], node: int) -> int:
    """Return the root of node, and shorten the path on the way."""
    while parent[node] != node:
        parent[node] = parent[parent[node]]
        node = parent[node]
    return node


def _check_row(row: str, index: int, width: int) -> None:
    """Raise ValueError unless row is valid. A width of -1 accepts any length."""
    if not isinstance(row, str):
        raise ValueError(f"row {index} is not a string")
    if not row:
        raise ValueError(f"row {index} is empty")
    if width != -1 and len(row) != width:
        raise ValueError(f"row {index} has length {len(row)}, expected {width}")
    if row.count("0") + row.count("1") != len(row):
        raise ValueError(f"row {index} holds a character other than 0 and 1")


def _check_grid(grid: Sequence[str]) -> int:
    """Validate the whole grid and return its width."""
    if isinstance(grid, str):
        raise ValueError("grid must be a sequence of strings, not one string")
    if len(grid) == 0:
        raise ValueError("the grid needs at least one row")
    width = -1
    for index, row in enumerate(grid):
        _check_row(row, index, width)
        width = len(row)
    return width


if __name__ == "__main__":
    import sys

    print(solve_text(sys.stdin.read()))

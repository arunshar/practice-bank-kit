"""f093: Total area of the inland lakes in a grid.

A grid is a list of equal-length strings. "1" is land and "0" is water.
Water that can reach the edge of the grid is open sea. The rest forms lakes.
"""
from __future__ import annotations

from typing import Iterable, Iterator, List, Sequence

_ASCII_DIGITS = "0123456789"


def _check_row(row: object, width: int) -> None:
    if not isinstance(row, str) or len(row) != width:
        raise ValueError("every row must be a string of the same length")
    if row.count("0") + row.count("1") != width:
        raise ValueError("a row may hold only '0' and '1'")


def _to_water_map(grid: Sequence[str]) -> tuple[bytearray, int]:
    """Flatten the grid row by row. A 1 in the result marks unvisited water."""
    if isinstance(grid, str):
        raise ValueError("the grid must be a list of rows, not one string")
    if not grid:
        return bytearray(), 0
    if not isinstance(grid[0], str):
        raise ValueError("every row must be a string")
    width = len(grid[0])
    water = bytearray()
    for row in grid:
        _check_row(row, width)
        water.extend(ch == "0" for ch in row)
    return water, width


def _erase_region(water: bytearray, width: int, start: int, diagonal: bool) -> int:
    """Clear the water region that holds `start` and return its number of cells.

    An explicit stack replaces recursion, because a region can hold 10^6 cells.
    A cell is cleared when it is pushed, so it enters the stack only once.
    """
    if not water[start]:
        return 0
    water[start] = 0
    stack = [start]
    area = 0
    total = len(water)
    while stack:
        cell = stack.pop()
        area += 1
        col = cell % width
        # The column checks keep every step inside its own row.
        near = [cell - width, cell + width]
        if col > 0:
            near.append(cell - 1)
            if diagonal:
                near += (cell - width - 1, cell + width - 1)
        if col < width - 1:
            near.append(cell + 1)
            if diagonal:
                near += (cell - width + 1, cell + width + 1)
        for nxt in near:
            if 0 <= nxt < total and water[nxt]:
                water[nxt] = 0
                stack.append(nxt)
    return area


def _without_sea(grid: Sequence[str], diagonal: bool = False) -> tuple[bytearray, int]:
    """Return the water map after all water that reaches the edge is removed."""
    water, width = _to_water_map(grid)
    total = len(water)
    if total:
        edges = (
            range(width),                      # top row
            range(total - width, total),       # bottom row
            range(0, total, width),            # left column
            range(width - 1, total, width),    # right column
        )
        for edge in edges:
            for cell in edge:
                _erase_region(water, width, cell, diagonal)
    return water, width


def enclosed_water_area(grid: Sequence[str]) -> int:
    """Return the number of water cells that cannot reach the edge of the grid.

    Water moves up, down, left and right.
    """
    water, _ = _without_sea(grid)
    return water.count(1)


def enclosed_water_area_diagonal(grid: Sequence[str]) -> int:
    """Return the number of water cells that cannot reach the edge of the grid.

    Water moves to any of the eight cells that share a side or a corner.
    """
    water, _ = _without_sea(grid, diagonal=True)
    return water.count(1)


def inland_lake_areas(grid: Sequence[str]) -> List[int]:
    """Return the area of every inland lake, largest first."""
    water, width = _without_sea(grid)
    areas = []
    cell = water.find(1)
    while cell != -1:
        areas.append(_erase_region(water, width, cell, False))
        cell = water.find(1, cell + 1)
    return sorted(areas, reverse=True)


def count_inland_lakes(grid: Sequence[str]) -> int:
    """Return the number of separate inland lakes."""
    return len(inland_lake_areas(grid))


def _find(parent: List[int], node: int) -> int:
    while parent[node] != node:
        parent[node] = parent[parent[node]]  # path halving
        node = parent[node]
    return node


def _finished_lakes(rows: Iterable[str]) -> Iterator[int]:
    """Yield each lake's area as soon as no later row can touch the lake.

    Only the groups that have a cell in the latest row are kept, so there are
    never more groups than columns.
    """
    if isinstance(rows, str):
        raise ValueError("rows must be an iterable of rows, not one string")
    width = None
    above: List[int] = []      # group of each column in the previous row, -1 for land
    areas: List[int] = []      # cells seen so far, per group
    open_sea: List[bool] = []  # does the group touch the top, left or right edge?
    for row in rows:
        first = width is None
        if first:
            if not isinstance(row, str):
                raise ValueError("every row must be a string")
            width = len(row)
            above = [-1] * width
        _check_row(row, width)

        parent = list(range(len(areas)))
        here = [-1] * width
        for col, ch in enumerate(row):
            if ch != "0":
                continue
            node = len(parent)
            parent.append(node)
            areas.append(1)
            open_sea.append(first or col == 0 or col == width - 1)
            here[col] = node
            left = here[col - 1] if col else -1
            for other in (left, above[col]):
                if other < 0:
                    continue
                a, b = _find(parent, node), _find(parent, other)
                if a != b:
                    parent[b] = a
                    areas[a] += areas[b]
                    open_sea[a] = open_sea[a] or open_sea[b]

        alive = {_find(parent, node) for node in here if node >= 0}
        old_groups = {_find(parent, node) for node in above if node >= 0}
        for root in old_groups - alive:
            if not open_sea[root]:
                yield areas[root]

        new_id = {root: i for i, root in enumerate(alive)}
        areas = [areas[root] for root in new_id]
        open_sea = [open_sea[root] for root in new_id]
        above = [new_id[_find(parent, node)] if node >= 0 else -1 for node in here]
    # Groups that are still alive touch the bottom row, so none of them is a lake.


def enclosed_water_area_by_rows(rows: Iterable[str]) -> int:
    """Return the total lake area for rows that can be read only once.

    Water moves up, down, left and right.
    """
    return sum(_finished_lakes(rows))


def _positive_int(token: str) -> int:
    if not token or any(ch not in _ASCII_DIGITS for ch in token) or int(token) < 1:
        raise ValueError(f"expected a positive integer, got {token!r}")
    return int(token)


def solve(text: str) -> int:
    """Read "R C" and then R rows, and return the total inland lake area."""
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    head = lines[0].split() if lines else []
    if len(head) != 2:
        raise ValueError("the first line must hold R and C")
    height, width = _positive_int(head[0]), _positive_int(head[1])
    rows = lines[1:]
    if len(rows) != height or any(len(row) != width for row in rows):
        raise ValueError("the rows do not match the stated size")
    return enclosed_water_area(rows)


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))

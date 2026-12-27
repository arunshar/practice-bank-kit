"""w018: count upright and inverted fertile pyramids in a binary grid."""

from __future__ import annotations

from typing import Iterable, Sequence

Grid = Sequence[Sequence[int]]


def _check_row(row: Sequence[int], width: int) -> None:
    """Raise ValueError unless the row has the given width and only 0 or 1."""
    if len(row) != width:
        raise ValueError("all rows must have the same length")
    for cell in row:
        # type() is used because bool is a subclass of int.
        if type(cell) is not int or cell not in (0, 1):
            raise ValueError("each cell must be the integer 0 or 1")


def _check_grid(grid: Grid) -> None:
    """Raise ValueError unless the grid is a non-empty 0/1 rectangle."""
    if len(grid) == 0 or len(grid[0]) == 0:
        raise ValueError("the grid needs at least one row and one column")
    width = len(grid[0])
    for row in grid:
        _check_row(row, width)


def _next_heights(previous: list[int], row: Sequence[int]) -> list[int]:
    """Return the tallest pyramid height for an apex at each cell of row.

    `previous` holds the heights for the neighboring row on the wide side.
    Pass all zeros when there is no such row.
    """
    width = len(row)
    # A fertile cell alone has height 1, and a barren cell has height 0.
    heights = list(row)
    # Border columns are skipped because a row of width 3 would stick out.
    for col in range(1, width - 1):
        if row[col]:
            heights[col] = 1 + min(
                previous[col - 1], previous[col], previous[col + 1]
            )
    return heights


def _count_one_direction(rows: Iterable[Sequence[int]], width: int, min_height: int) -> int:
    """Count pyramids when rows are given from the wide side to the apex side."""
    total = 0
    heights = [0] * width
    for row in rows:
        heights = _next_heights(heights, row)
        # An apex with tallest height h has one pyramid for each height
        # from min_height to h.
        total += sum(h - min_height + 1 for h in heights if h >= min_height)
    return total


def count_fertile_pyramids(grid: Grid) -> int:
    """Return the number of upright plus inverted pyramids of height 2 or more.

    Raise ValueError when the grid is empty, is not a rectangle, or holds
    anything other than the integers 0 and 1.
    """
    upright, inverted = count_by_direction(grid)
    return upright + inverted


def count_by_direction(grid: Grid) -> tuple[int, int]:
    """Return (upright, inverted), the pyramid count for each direction.

    Raise ValueError for the same bad grids as count_fertile_pyramids.
    """
    _check_grid(grid)
    width = len(grid[0])
    # Upright pyramids are widest at the bottom, so that pass runs upward.
    upright = _count_one_direction(reversed(grid), width, 2)
    inverted = _count_one_direction(grid, width, 2)
    return upright, inverted


def count_with_min_height(grid: Grid, min_height: int) -> int:
    """Return how many pyramids, in both directions, reach min_height or more.

    Raise ValueError for a bad grid, or when min_height is not an integer
    of at least 2.
    """
    if type(min_height) is not int or min_height < 2:
        raise ValueError("min_height must be an integer of at least 2")
    _check_grid(grid)
    width = len(grid[0])
    return _count_one_direction(
        reversed(grid), width, min_height
    ) + _count_one_direction(grid, width, min_height)


def count_from_rows(rows: Iterable[Sequence[int]]) -> int:
    """Return the total for a field whose rows arrive once, top to bottom.

    The result equals count_fertile_pyramids on the same rows. Raise
    ValueError when there are no rows or when a row is not valid.
    """
    total = 0
    width = 0
    inverted: list[int] = []  # tallest inverted pyramid with its apex here
    upright: list[int] = []  # tallest upright pyramid with its base center here
    for row in rows:
        if width == 0:
            width = len(row)
            if width == 0:
                raise ValueError("a row needs at least one cell")
            inverted = [0] * width
            upright = [0] * width
        _check_row(row, width)

        inverted = _next_heights(inverted, row)
        total += sum(h - 1 for h in inverted if h >= 2)

        # Turn upright into the arm of this row: the number of fertile cells
        # from col outward, on the shorter side, capped by the height above.
        run = 0
        for col in range(width):
            run = run + 1 if row[col] else 0
            upright[col] = min(upright[col] + 1, run)
        run = 0
        for col in range(width - 1, -1, -1):
            run = run + 1 if row[col] else 0
            if run < upright[col]:
                upright[col] = run
        total += sum(h - 1 for h in upright if h >= 2)
    if width == 0:
        raise ValueError("the field needs at least one row")
    return total


def _parse_size(token: str) -> int:
    """Read a positive whole number written in ASCII digits."""
    if not all(ch in "0123456789" for ch in token) or int(token) < 1:
        raise ValueError("m and n must be positive whole numbers")
    return int(token)


def parse_land(text: str) -> list[list[int]]:
    """Return the grid described by text.

    The first line is "m n", and each of the next m lines has n values.
    Blank lines are skipped. Raise ValueError when the text does not match.
    """
    lines = [line.split() for line in text.splitlines() if line.strip()]
    if not lines or len(lines[0]) != 2:
        raise ValueError("the first line must hold m and n")
    row_count, col_count = (_parse_size(token) for token in lines[0])
    if len(lines) - 1 != row_count:
        raise ValueError("the number of rows does not match m")
    grid: list[list[int]] = []
    for tokens in lines[1:]:
        if len(tokens) != col_count:
            raise ValueError("the number of values in a row does not match n")
        if any(token not in ("0", "1") for token in tokens):
            raise ValueError("each value must be 0 or 1")
        grid.append([1 if token == "1" else 0 for token in tokens])
    return grid


def solve(text: str) -> str:
    """Return the base answer for the field in text, written as a string."""
    return str(count_fertile_pyramids(parse_land(text)))

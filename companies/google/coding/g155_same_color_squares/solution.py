"""g155: Count the same-color squares in a grid, with two variants."""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Iterator, Sequence

Row = Sequence[Hashable]


def _checked_rows(grid: Iterable[Row]) -> Iterator[Row]:
    """Yield the rows, and raise ValueError when their lengths differ."""
    width = None
    for row in grid:
        if width is None:
            width = len(row)
        elif len(row) != width:
            raise ValueError("all rows must have the same length")
        yield row


def _side_rows(grid: Iterable[Row]) -> Iterator[list[int]]:
    """For each row, yield the side of the largest one-color square that ends at each cell.

    The cell is the bottom-right corner of the square. Only one earlier row is kept.
    """
    above: Row = ()
    above_sides: list[int] = []
    for row in _checked_rows(grid):
        sides = [1] * len(row)
        if above_sides:
            for c in range(1, len(row)):
                if row[c] == row[c - 1] == above[c] == above[c - 1]:
                    sides[c] = 1 + min(sides[c - 1], above_sides[c], above_sides[c - 1])
        yield sides
        above, above_sides = row, sides


def count_same_color_squares(grid: Iterable[Row]) -> int:
    """Return the number of square sub-grids of one color.

    Raise ValueError when the rows have different lengths.
    """
    return sum(sum(sides) for sides in _side_rows(grid))


def largest_same_color_square(grid: Iterable[Row]) -> int:
    """Return the side of the largest one-color square, or 0 for an empty grid.

    Raise ValueError when the rows have different lengths.
    """
    return max((max(sides, default=0) for sides in _side_rows(grid)), default=0)


def counts_by_side(grid: Iterable[Row]) -> list[int]:
    """Return the number of one-color squares of side 1, side 2, and so on.

    Raise ValueError when the rows have different lengths.
    """
    counts: list[int] = []
    for sides in _side_rows(grid):
        for side in sides:
            if side > len(counts):  # A side grows by at most 1 from cell to cell.
                counts.append(0)
            counts[side - 1] += 1
    # A corner whose largest square has side s also ends a square of every smaller side.
    for k in range(len(counts) - 2, -1, -1):
        counts[k] += counts[k + 1]
    return counts


def count_same_color_rectangles(grid: Iterable[Row]) -> int:
    """Return the number of rectangular sub-grids of one color, squares included.

    Raise ValueError when the rows have different lengths.
    """
    total = 0
    above: Row = ()
    heights: list[int] = []
    for row in _checked_rows(grid):
        if not heights:
            heights = [1] * len(row)
        else:
            heights = [h + 1 if now == old else 1 for h, now, old in zip(heights, row, above)]
        # Each entry is (height, number of left edges). Heights strictly increase.
        stack: list[tuple[int, int]] = []
        ending_here = 0
        for c, height in enumerate(heights):
            if c and row[c] != row[c - 1]:
                stack.clear()
                ending_here = 0
            edges = 1
            while stack and stack[-1][0] >= height:
                old_height, old_edges = stack.pop()
                ending_here -= old_height * old_edges
                edges += old_edges
            stack.append((height, edges))
            ending_here += height * edges
            total += ending_here
        above = row
    return total

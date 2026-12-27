"""Largest square and largest rectangle of ones, with five practice variants."""

from collections.abc import Iterable, Iterator, Sequence
from typing import Optional, Union

Cell = Union[int, str]
Row = Sequence[Cell]
Grid = Sequence[Row]


def maximal_square(grid: Grid) -> int:
    """Return the area of the largest square whose cells are all 1.

    Return 0 when there is no such square. A cell is the integer 0 or 1, or
    the character "0" or "1". Raise ValueError for any other cell and when
    the rows differ in length.
    """
    return maximal_square_stream(grid)


def maximal_rectangle(grid: Grid) -> int:
    """Return the area of the largest rectangle whose cells are all 1.

    Return 0 when there is no 1. Raise ValueError on an invalid grid.
    """
    return max((height * width
                for _, _, height, width in _candidate_rectangles(grid)), default=0)


def locate_maximal_square(grid: Grid) -> Optional[tuple[int, int, int]]:
    """Return (top, left, side) of the largest square of ones.

    Equal squares are resolved by the smallest top, then the smallest left.
    Return None when there is no 1. Raise ValueError on an invalid grid.
    """
    best_side = 0
    best_corner = (0, 0)
    for row, sides in enumerate(_side_rows(grid)):
        for col, side in enumerate(sides):
            # Strictly larger, so the first square of the final size wins.
            if side > best_side:
                best_side = side
                best_corner = (row - side + 1, col - side + 1)
    if best_side == 0:
        return None
    return (*best_corner, best_side)


def count_squares(grid: Grid) -> int:
    """Return how many squares, of every size, hold only ones.

    Raise ValueError on an invalid grid.
    """
    # A cell whose largest square has side s ends squares of sides 1 to s.
    return sum(sum(sides) for sides in _side_rows(grid))


def maximal_square_with_zeros(grid: Grid, max_zeros: int) -> int:
    """Return the area of the largest square with at most max_zeros zeros.

    Raise ValueError when max_zeros is not an integer of at least 0, or when
    the grid is invalid.
    """
    if isinstance(max_zeros, bool) or not isinstance(max_zeros, int):
        raise ValueError("max_zeros must be an integer")
    if max_zeros < 0:
        raise ValueError("max_zeros must be at least 0")

    # zeros[r][c] is the number of zero cells in the first r rows and c columns.
    zeros: list[list[int]] = []
    for row in _checked_rows(grid):
        if not zeros:
            zeros.append([0] * (len(row) + 1))
        above = zeros[-1]
        current = [0]
        in_row = 0
        for col, cell in enumerate(row):
            in_row += 1 - cell
            current.append(above[col + 1] + in_row)
        zeros.append(current)
    if not zeros:
        return 0

    height, width = len(zeros) - 1, len(zeros[0]) - 1
    side = 0
    for top in range(height):
        for left in range(width):
            # Only a larger square matters, so side never shrinks.
            while top + side < height and left + side < width:
                bottom, right = top + side + 1, left + side + 1
                inside = (zeros[bottom][right] - zeros[top][right]
                          - zeros[bottom][left] + zeros[top][left])
                if inside > max_zeros:
                    break
                side += 1
    return side * side


def locate_maximal_rectangle(grid: Grid) -> Optional[tuple[int, int, int, int]]:
    """Return (top, left, height, width) of the largest rectangle of ones.

    Equal areas are resolved by the smallest top, then the smallest left, then
    the smallest height. Return None when there is no 1. Raise ValueError on
    an invalid grid.
    """
    # Every rectangle of the largest area is a candidate, because it cannot be
    # widened or raised. So the minimum below also settles the ties.
    return min(_candidate_rectangles(grid),
               key=lambda box: (-box[2] * box[3], box), default=None)


def maximal_square_stream(rows: Iterable[Row]) -> int:
    """Return the same area as maximal_square for rows that can be read once.

    Raise ValueError when the rows differ in length or a cell is not 0 or 1,
    as an integer or as a character.
    """
    best = 0
    for sides in _side_rows(rows):
        best = max(best, max(sides, default=0))
    return best * best


def _checked_rows(rows: Iterable[Row]) -> Iterator[list[int]]:
    """Yield each row as a list of integers after checking length and cells."""
    width: Optional[int] = None
    for row in rows:
        if width is None:
            width = len(row)
        if len(row) != width:
            raise ValueError("every row must have the same length")
        yield [_cell_value(cell) for cell in row]


def _cell_value(cell: Cell) -> int:
    """Return the cell as the integer 0 or 1."""
    # The type test keeps out True and 1.0, which both equal 1 in Python.
    if type(cell) is int and cell in (0, 1):
        return cell
    # Text needs its own test, because int() accepts non-ASCII digits.
    if isinstance(cell, str) and cell in ("0", "1"):
        return int(cell)
    raise ValueError("every cell must be 0 or 1")


def _side_rows(rows: Iterable[Row]) -> Iterator[list[int]]:
    """Yield, per row, the side of the largest square ending at each cell.

    "Ending at a cell" means that the cell is the bottom-right corner. The
    yielded list is reused, so callers must read it before the next step.
    """
    sides: list[int] = []
    for row in _checked_rows(rows):
        if not sides:
            sides = [0] * len(row)
        up_left = 0  # value of the cell above and to the left
        left = 0     # value of the cell to the left, already updated
        for col, cell in enumerate(row):
            up = sides[col]  # still the value from the row above
            left = min(up, left, up_left) + 1 if cell else 0
            sides[col] = left
            up_left = up
        yield sides


def _candidate_rectangles(grid: Grid) -> Iterator[tuple[int, int, int, int]]:
    """Yield (top, left, height, width) boxes of ones.

    The boxes include every all-ones rectangle that cannot be widened to the
    left or right and cannot be raised by one more row.
    """
    heights: list[int] = []  # run of ones that ends at the current row
    for bottom, row in enumerate(_checked_rows(grid)):
        if not heights:
            heights = [0] * len(row)
        for col, cell in enumerate(row):
            heights[col] = heights[col] + 1 if cell else 0
        open_bars: list[tuple[int, int]] = []  # (start column, height), increasing
        for col, height in enumerate(heights + [0]):  # the final 0 closes all bars
            start = col
            while open_bars and open_bars[-1][1] >= height:
                # The new bar is not taller, so it reaches back to this start.
                start, closed = open_bars.pop()
                if closed > 0:
                    yield bottom - closed + 1, start, closed, col - start
            open_bars.append((start, height))

"""Largest square of ones, with a text reader and six practice variants."""

from collections import deque
from collections.abc import Iterable, Iterator, Sequence
from typing import Optional

Grid = Sequence[Sequence[str]]


def maximal_square(grid: Grid) -> int:
    """Return the area of the largest square that holds only "1" cells.

    Return 0 when there is no such square. Raise ValueError when the rows
    differ in length or a cell is not the character "0" or "1".
    """
    return maximal_square_stream(grid)


def maximal_square_text(text: str) -> int:
    """Return the area of the largest square of "1" cells in a grid given as text.

    The text holds the row count and the column count, then one string per row.
    Raise ValueError when a size is missing or not positive, when the rows do
    not match the sizes, or when a cell is not the character "0" or "1".
    """
    tokens = text.split()
    if len(tokens) < 2:
        raise ValueError("the text must start with two sizes")
    height, width = _parse_size(tokens[0]), _parse_size(tokens[1])
    rows = tokens[2:]
    if len(rows) != height:
        raise ValueError("the number of rows does not match the first size")
    if any(len(row) != width for row in rows):
        raise ValueError("a row length does not match the second size")
    return maximal_square(rows)


def largest_bounded_square(values: Sequence[Sequence[int]], limit: int) -> int:
    """Return the area of the largest square whose max minus min is <= limit.

    Return 0 for an empty grid. Raise ValueError when the rows differ in
    length, a cell is not an integer, or limit is not an integer of at least 0.
    """
    if not _is_int(limit) or limit < 0:
        raise ValueError("limit must be an integer of at least 0")
    width = len(values[0]) if values else 0
    for row in values:
        if len(row) != width:
            raise ValueError("every row must have the same length")
        if not all(_is_int(cell) for cell in row):
            raise ValueError("every cell must be an integer")
    if width == 0:
        return 0

    # The minimum of a block is minus the maximum of the negated block.
    negated = [[-cell for cell in row] for row in values]

    def fits(side: int) -> bool:
        """Tell whether some square of this side is within the limit."""
        highs = _block_maxima(values, side)
        lows = _block_maxima(negated, side)
        return any(high + low <= limit
                   for high_row, low_row in zip(highs, lows)
                   for high, low in zip(high_row, low_row))

    # A valid square contains valid squares of every smaller side, so the
    # sides that fit are exactly 1 up to the answer. Side 1 fits.
    good, bad = 1, min(len(values), width) + 1
    while bad - good > 1:
        middle = (good + bad) // 2
        if fits(middle):
            good = middle
        else:
            bad = middle
    return good * good


def locate_maximal_square(grid: Grid) -> Optional[tuple[int, int, int]]:
    """Return (top, left, side) of the largest square of "1" cells.

    Equal squares are resolved by the smallest top, then the smallest left.
    Return None when there is no "1". Raise ValueError on an invalid grid.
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
    """Return how many squares, of every size, hold only "1" cells.

    Raise ValueError on an invalid grid.
    """
    # A cell whose largest square has side s ends squares of sides 1 to s.
    return sum(sum(sides) for sides in _side_rows(grid))


def maximal_square_with_zeros(grid: Grid, max_zeros: int) -> int:
    """Return the area of the largest square with at most max_zeros "0" cells.

    Raise ValueError when max_zeros is not an integer of at least 0, or when
    the grid is invalid.
    """
    if not _is_int(max_zeros):
        raise ValueError("max_zeros must be an integer")
    if max_zeros < 0:
        raise ValueError("max_zeros must be at least 0")

    # zeros[r][c] is the number of "0" cells in the first r rows and c columns.
    zeros: list[list[int]] = []
    for row in _checked_rows(grid):
        if not zeros:
            zeros.append([0] * (len(row) + 1))
        above = zeros[-1]
        current = [0]
        in_row = 0
        for col, cell in enumerate(row):
            in_row += cell == "0"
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


def maximal_rectangle(grid: Grid) -> int:
    """Return the area of the largest rectangle that holds only "1" cells.

    Return 0 when there is no "1". Raise ValueError on an invalid grid.
    """
    best = 0
    heights: list[int] = []  # run of "1" cells that ends at the current row
    for row in _checked_rows(grid):
        if not heights:
            heights = [0] * len(row)
        for col, cell in enumerate(row):
            heights[col] = heights[col] + 1 if cell == "1" else 0
        best = max(best, _largest_bar_area(heights))
    return best


def maximal_square_stream(rows: Iterable[Sequence[str]]) -> int:
    """Return the same area as maximal_square for rows that can be read once.

    Raise ValueError when the rows differ in length or a cell is not the
    character "0" or "1".
    """
    best = 0
    for sides in _side_rows(rows):
        best = max(best, max(sides, default=0))
    return best * best


def _is_int(value: object) -> bool:
    """Tell whether value is an integer. Booleans do not count."""
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_size(token: str) -> int:
    """Return a positive size written with the ASCII digits only."""
    if any(char not in "0123456789" for char in token) or int(token) < 1:
        raise ValueError("a size must be a positive whole number")
    return int(token)


def _window_maxima(line: Sequence[int], size: int) -> list[int]:
    """Return the maximum of every window of the given size in one line."""
    maxima: list[int] = []
    candidates: deque[int] = deque()  # indices, values strictly decreasing
    for index, value in enumerate(line):
        while candidates and line[candidates[-1]] <= value:
            candidates.pop()
        candidates.append(index)
        if candidates[0] == index - size:  # this index just left the window
            candidates.popleft()
        if index >= size - 1:
            maxima.append(line[candidates[0]])
    return maxima


def _block_maxima(values: Sequence[Sequence[int]], side: int) -> list[list[int]]:
    """Return the maximum of every side by side block, one list per left column.

    The result is indexed by left column first, because the second pass runs
    down the columns. Callers compare two results of the same shape.
    """
    by_row = [_window_maxima(row, side) for row in values]
    return [_window_maxima(column, side) for column in zip(*by_row)]


def _checked_rows(rows: Iterable[Sequence[str]]) -> Iterator[Sequence[str]]:
    """Yield each row after checking its length and its cells."""
    width: Optional[int] = None
    for row in rows:
        if width is None:
            width = len(row)
        if len(row) != width:
            raise ValueError("every row must have the same length")
        for cell in row:
            if cell != "0" and cell != "1":
                raise ValueError('every cell must be the character "0" or "1"')
        yield row


def _side_rows(rows: Iterable[Sequence[str]]) -> Iterator[list[int]]:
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
            left = min(up, left, up_left) + 1 if cell == "1" else 0
            sides[col] = left
            up_left = up
        yield sides


def _largest_bar_area(heights: list[int]) -> int:
    """Return the largest rectangle area under a row of bars."""
    best = 0
    open_bars: list[tuple[int, int]] = []  # (start column, height), increasing
    for col in range(len(heights) + 1):
        height = heights[col] if col < len(heights) else 0  # 0 closes all bars
        start = col
        while open_bars and open_bars[-1][1] >= height:
            start, closed_height = open_bars.pop()
            best = max(best, closed_height * (col - start))
        open_bars.append((start, height))
    return best

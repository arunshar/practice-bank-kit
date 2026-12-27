"""Cells lit by lighthouse beams on a grid (bank entry i058).

A grid is a list of equal-length strings and row 0 is the top row.
A lighthouse is a tuple (row, col, directions), where directions is a
non-empty list or tuple of names taken from DIRECTION_NAMES.
"""

from typing import Iterable, List, Optional, Sequence, Tuple

Cell = Tuple[int, int]
Lighthouse = Tuple[int, int, Sequence[str]]

#: The accepted direction names, listed clockwise starting from north.
DIRECTION_NAMES: Tuple[str, ...] = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")

# (row step, column step), in the same order as DIRECTION_NAMES.
_STEPS = ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1))

# A quarter turn moves two places along DIRECTION_NAMES.
_QUARTER_TURN = 2
_PHASES = 4


def _check(
    grid: Sequence[str], lighthouses: Iterable[Lighthouse], symbols: str
) -> List[Tuple[int, int, List[int]]]:
    """Validate the input and return lighthouses with numeric directions."""
    width = len(grid[0]) if grid else 0
    for row in grid:
        if len(row) != width:
            raise ValueError("all rows must have the same length")
        for symbol in row:
            if symbol not in symbols:
                raise ValueError(f"unknown grid symbol: {symbol!r}")

    checked = []
    for row, col, names in lighthouses:
        # A negative index would silently wrap around in Python.
        if not (0 <= row < len(grid) and 0 <= col < width):
            raise ValueError(f"lighthouse outside the grid: {(row, col)}")
        if grid[row][col] != ".":
            raise ValueError(f"lighthouse must stand on '.': {(row, col)}")
        # A generator would be used up by the check below and light nothing.
        if not isinstance(names, (list, tuple)) or not names:
            raise ValueError("directions must be a non-empty list or tuple")
        for name in names:
            if name not in DIRECTION_NAMES:
                raise ValueError(f"unknown direction: {name!r}")
        checked.append((row, col, [DIRECTION_NAMES.index(n) for n in names]))
    return checked


def _turn(symbol: str, direction: int) -> int:
    """Return the direction of travel after entering a cell with this symbol."""
    if symbol not in "/\\":
        return direction
    dr, dc = _STEPS[direction]
    turned = (-dc, -dr) if symbol == "/" else (dc, dr)
    return _STEPS.index(turned)


def _trace(grid: Sequence[str], sources: List[Tuple[int, int, List[int]]]) -> List[Cell]:
    """Follow every beam, and never follow the same (cell, direction) twice.

    Return the lit cells in row order, which needs no sort.
    """
    height = len(grid)
    width = len(grid[0]) if grid else 0
    lit = bytearray(height * width)  # one flag per cell, in row order
    seen = set()
    for row, col, directions in sources:
        lit[row * width + col] = 1
        for direction in directions:
            r, c, d = row, col, direction
            # A repeated state means the rest of this path is already marked.
            # This ends shared paths early and also ends mirror loops.
            while (r, c, d) not in seen:
                seen.add((r, c, d))
                r += _STEPS[d][0]
                c += _STEPS[d][1]
                if not (0 <= r < height and 0 <= c < width) or grid[r][c] == "#":
                    break
                lit[r * width + c] = 1
                d = _turn(grid[r][c], d)
    return [divmod(i, width) for i, flag in enumerate(lit) if flag]


def lit_cells(grid: Sequence[str], lighthouses: Iterable[Lighthouse]) -> List[Cell]:
    """Return every lit cell as a sorted list of (row, col).

    The grid holds '.' (open) and '#' (wall). A beam moves in a straight line
    and ends before a wall or at the edge of the grid. A lighthouse lights its
    own cell. Raise ValueError on invalid input.
    """
    return _trace(grid, _check(grid, lighthouses, ".#"))


def lit_cells_with_mirrors(
    grid: Sequence[str], lighthouses: Iterable[Lighthouse]
) -> List[Cell]:
    """Return every lit cell, sorted, when the grid may also hold mirrors.

    The mirrors are '/' and '\\'. A beam lights the mirror cell and leaves it
    in the reflected direction. Raise ValueError on invalid input.
    """
    return _trace(grid, _check(grid, lighthouses, ".#/\\"))


def _rotated(
    sources: List[Tuple[int, int, List[int]]], time: int
) -> List[Tuple[int, int, List[int]]]:
    """Return the sources with every beam turned clockwise `time` times."""
    shift = _QUARTER_TURN * (time % _PHASES)
    return [
        (row, col, [(d + shift) % len(_STEPS) for d in directions])
        for row, col, directions in sources
    ]


def lit_cells_at_time(
    grid: Sequence[str], lighthouses: Iterable[Lighthouse], time: int
) -> List[Cell]:
    """Return the sorted lit cells at a whole time step.

    The given directions hold at time 0. At each later step every beam turns
    90 degrees clockwise. Light arrives at once. Raise ValueError on invalid
    input or a negative time.
    """
    if time < 0:
        raise ValueError("time must be zero or positive")
    sources = _check(grid, lighthouses, ".#")
    return _trace(grid, _rotated(sources, time))


def first_time_lit(
    grid: Sequence[str], lighthouses: Iterable[Lighthouse], target: Cell
) -> Optional[int]:
    """Return the earliest time step at which target is lit, or None if never.

    The beams turn as described in lit_cells_at_time. Raise ValueError on
    invalid input or a target outside the grid.
    """
    sources = _check(grid, lighthouses, ".#")
    row, col = target
    if not (0 <= row < len(grid) and 0 <= col < len(grid[0])):
        raise ValueError(f"target outside the grid: {target}")
    for time in range(_PHASES):  # The pattern repeats after four turns.
        if (row, col) in _trace(grid, _rotated(sources, time)):
            return time
    return None

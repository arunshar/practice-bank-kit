"""g107: plant flowers on a square grid with houses.

Cells are 'H' (house), '0' or 'O' (empty). A planted flower is written 'F'.
"""
from typing import Iterator, List, Optional, Sequence, Tuple, Union

#: Largest grid side that the functions accept.
MAX_SIZE = 500

_NONE = -1  # "this row has no flower"

Grid = Sequence[Union[str, Sequence[str]]]


def _parse(grid: Grid) -> List[str]:
    """Validate the grid and return its rows as strings."""
    size = len(grid)
    if size > MAX_SIZE:
        raise ValueError("grid is too large")
    rows = []
    for row in grid:
        cells = list(row)
        if len(cells) != size:
            raise ValueError("grid must be square")
        if any(cell not in ("H", "0", "O") for cell in cells):
            raise ValueError("cells must be 'H', '0' or 'O'")
        rows.append("".join(cells))
    return rows


def _row_ok(houses: int, up: int, same: int, down: int) -> bool:
    """Check that each house in one row touches exactly one flower.

    ``houses`` is a bit mask of the row. ``up``, ``same`` and ``down`` are the
    flower columns of the row above, this row and the row below (or -1).
    """
    if not houses:
        return True
    above = 1 << up if up >= 0 else 0
    below = 1 << down if down >= 0 else 0
    # The flower in this row reaches the cell on its right and on its left.
    right = 1 << (same + 1) if same >= 0 else 0
    left = (1 << same) >> 1 if same >= 0 else 0
    once = twice = 0
    for reached in (above, below, right, left):
        twice |= once & reached
        once |= reached
    return once & houses == houses and not twice & houses


class _Search:
    """Row-by-row search with a cache of the states already decided."""

    def __init__(self, grid: Grid, exactly_one: bool, allow_shared: bool):
        self.rows = _parse(grid)
        self.size = len(self.rows)
        self.exactly_one = exactly_one
        self.houses = [
            sum(1 << c for c, cell in enumerate(row) if cell == "H")
            for row in self.rows
        ]
        self.columns = [
            [c for c in range(self.size) if self._plantable(r, c, allow_shared)]
            for r in range(self.size)
        ]
        self.memo: dict = {}

    def _plantable(self, r: int, c: int, allow_shared: bool) -> bool:
        if self.rows[r][c] == "H":
            return False
        if allow_shared:
            return True
        near = ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
        count = sum(
            0 <= i < self.size and 0 <= j < self.size and self.rows[i][j] == "H"
            for i, j in near
        )
        return count <= 1

    def choices(self, r: int, used: int, a: int, b: int) -> Iterator[int]:
        """Yield the choices for row r that keep row r - 1 correct.

        ``a`` and ``b`` are the flower columns of rows r - 2 and r - 1.
        """
        if not self.exactly_one:
            if r == 0 or _row_ok(self.houses[r - 1], a, b, _NONE):
                yield _NONE
        for c in self.columns[r]:
            if used >> c & 1:
                continue
            if r == 0 or _row_ok(self.houses[r - 1], a, b, c):
                yield c

    def feasible(self, r: int, used: int, a: int, b: int) -> bool:
        """Can rows r and later be filled validly from this state?"""
        if r == self.size:
            return r == 0 or _row_ok(self.houses[r - 1], a, b, _NONE)
        key = (r, used, a, b)
        known = self.memo.get(key)
        if known is None:
            known = False
            # A plain loop keeps one Python frame per row.
            for c in self.choices(r, used, a, b):
                taken = used | (1 << c) if c >= 0 else used
                if self.feasible(r + 1, taken, b, c):
                    known = True
                    break
            self.memo[key] = known
        return known

    def walk(self) -> Iterator[Tuple[int, ...]]:
        """Yield every valid tuple of flower columns, one entry per row."""
        picked: List[int] = []

        def step(r: int, used: int, a: int, b: int) -> Iterator[Tuple[int, ...]]:
            if not self.feasible(r, used, a, b):
                return
            if r == self.size:
                yield tuple(picked)
                return
            for c in self.choices(r, used, a, b):
                taken = used | (1 << c) if c >= 0 else used
                picked.append(c)
                yield from step(r + 1, taken, b, c)
                picked.pop()

        yield from step(0, 0, _NONE, _NONE)

    def first(self) -> Optional[Tuple[int, ...]]:
        """Return one valid tuple of flower columns, or None."""
        if not self.feasible(0, 0, _NONE, _NONE):
            return None
        picked: List[int] = []
        used, a, b = 0, _NONE, _NONE
        for r in range(self.size):  # a loop, so deep grids are safe
            for c in self.choices(r, used, a, b):
                taken = used | (1 << c) if c >= 0 else used
                if self.feasible(r + 1, taken, b, c):
                    picked.append(c)
                    used, a, b = taken, b, c
                    break
        return tuple(picked)

    def render(self, picked: Tuple[int, ...]) -> List[str]:
        return [
            row if c < 0 else row[:c] + "F" + row[c + 1 :]
            for row, c in zip(self.rows, picked)
        ]


def find_placement(
    grid: Grid, *, exactly_one: bool = False, allow_shared: bool = True
) -> Optional[List[str]]:
    """Return one valid filled grid as row strings, or None if there is none.

    Every house must have exactly one flower directly up, down, left or right.
    Each row and column holds at most one flower, or exactly one when
    ``exactly_one`` is true. When ``allow_shared`` is false, no flower may
    touch two or more houses. Raise ValueError for a bad grid.
    """
    search = _Search(grid, exactly_one, allow_shared)
    picked = search.first()
    return None if picked is None else search.render(picked)


def can_place(
    grid: Grid, *, exactly_one: bool = False, allow_shared: bool = True
) -> bool:
    """Return True if a valid filled grid exists, under find_placement's rules."""
    search = _Search(grid, exactly_one, allow_shared)
    return search.feasible(0, 0, _NONE, _NONE)


def all_placements(
    grid: Grid, *, exactly_one: bool = False, allow_shared: bool = True
) -> List[List[str]]:
    """Return every valid filled grid once, under find_placement's rules."""
    search = _Search(grid, exactly_one, allow_shared)
    return [search.render(picked) for picked in search.walk()]

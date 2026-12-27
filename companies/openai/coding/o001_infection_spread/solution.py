"""Reference solution for o001: infection spread on a grid, in five parts."""

from __future__ import annotations

from collections import deque
from typing import Optional, Sequence

HEALTHY = 0
INFECTED = 1
IMMUNE = 2

Grid = Sequence[Sequence[int]]
_Cell = tuple[int, int]

_DEAD = 3
_NEVER = -1
_SIDES = ((-1, 0), (1, 0), (0, -1), (0, 1))
_CORNERS = ((-1, -1), (-1, 1), (1, -1), (1, 1))
_SYMBOLS = {".": HEALTHY, "*": HEALTHY, "X": INFECTED, "I": IMMUNE}


# ---------------------------------------------------------------- shared helpers


def _is_int(value: object) -> bool:
    """Return True for a real integer, and False for a boolean."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_number(name: str, value: int, low: int) -> None:
    if not _is_int(value) or value < low:
        raise ValueError(f"{name} must be an integer of at least {low}, got {value!r}")


def _shape(grid: Grid, allowed: tuple[int, ...] = (HEALTHY, INFECTED, IMMUNE)) -> _Cell:
    """Validate the grid and return (rows, cols)."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for cell in row:
            if not _is_int(cell) or cell not in allowed:
                raise ValueError(f"cell must be one of {allowed}, got {cell!r}")
    return rows, cols


def _neighbors(cell: _Cell, rows: int, cols: int, diagonal: bool) -> list[_Cell]:
    """Return the cells inside the grid that touch this cell."""
    row, col = cell
    steps = _SIDES + _CORNERS if diagonal else _SIDES
    return [
        (row + dr, col + dc)
        for dr, dc in steps
        if 0 <= row + dr < rows and 0 <= col + dc < cols
    ]


def _infection_days(grid: Grid, K: int, diagonal: bool) -> list[list[int]]:
    """Return the infection day of each cell, or _NEVER. Nobody recovers here."""
    rows, cols = len(grid), len(grid[0]) if grid else 0
    day_of = [[0 if x == INFECTED else _NEVER for x in row] for row in grid]
    infected_near = [[0] * cols for _ in range(rows)]
    frontier = [
        (r, c) for r in range(rows) for c in range(cols) if grid[r][c] == INFECTED
    ]
    day = 0
    while frontier:
        day += 1
        next_frontier: list[_Cell] = []
        for cell in frontier:
            for r, c in _neighbors(cell, rows, cols, diagonal):
                if grid[r][c] == IMMUNE or day_of[r][c] != _NEVER:
                    continue
                infected_near[r][c] += 1
                if infected_near[r][c] == K:
                    # The new cell waits in the next frontier, so it cannot
                    # infect anybody before tomorrow.
                    day_of[r][c] = day
                    next_frontier.append((r, c))
        frontier = next_frontier
    return day_of


def _last_day(day_of: list[list[int]]) -> int:
    """Return the largest infection day, or 0 when nobody is infected."""
    return max((day for row in day_of for day in row if day != _NEVER), default=0)


def _full_infection(grid: Grid, K: int, diagonal: bool) -> int:
    day_of = _infection_days(grid, K, diagonal)
    for row, days in zip(grid, day_of):
        for cell, day in zip(row, days):
            if cell == HEALTHY and day == _NEVER:
                return -1
    return _last_day(day_of)


# ---------------------------------------------------------------- parts 1 and 2


def time_to_full_infection(grid: Grid, diagonal: bool = False) -> int:
    """Part 1. Return the number of days until every cell is infected.

    _Cells are 0 (healthy) or 1 (infected). Return -1 when some cell stays
    healthy forever, and 0 when no cell is healthy at the start. A cell touches
    its 4 side neighbors, and also its 4 corner neighbors when diagonal is True.
    Raise ValueError for another cell value or for rows of unequal length.
    Do not change the grid.
    """
    _shape(grid, (HEALTHY, INFECTED))
    return _full_infection(grid, 1, diagonal)


def time_to_full_infection_with_immunity(grid: Grid, diagonal: bool = False) -> int:
    """Part 2. Return the number of days until no healthy cell is left.

    _Cells are 0 (healthy), 1 (infected) or 2 (immune). Return -1 when some
    healthy cell is never infected, and 0 when no cell is healthy at the start.
    Raise ValueError for bad input as in part 1. Do not change the grid.
    """
    _shape(grid)
    return _full_infection(grid, 1, diagonal)


# ---------------------------------------------------------------- part 3


def time_to_stable_state(grid: Grid, D: int, diagonal: bool = False) -> int:
    """Part 3. Return the first day on which no infected cell remains.

    A cell infected on day t becomes immune on day t + D, before that day's
    spread. _Cells infected at the start have t = 0. One infected neighbor is
    enough to infect. Return 0 when no cell is infected at the start. Raise
    ValueError for a bad grid or for a D that is not an integer of at least 1.
    Do not change the grid.
    """
    _shape(grid)
    _check_number("D", D, 1)
    if not any(INFECTED in row for row in grid):
        return 0
    if D == 1:
        return 1  # Every source is immune before it can spread.
    # A cell infects its whole neighborhood on its first active day, so for
    # D >= 2 recovery never changes who is infected or when.
    return _last_day(_infection_days(grid, 1, diagonal)) + D


# ---------------------------------------------------------------- part 4A


def time_to_full_infection_with_threshold(
    grid: Grid, K: int, diagonal: bool = False
) -> int:
    """Part 4A. Return the same answer as part 2 when infection needs K neighbors.

    A healthy cell is infected on the next day if at least K of its neighbors
    are infected. Raise ValueError for a bad grid or for a K that is not an
    integer of at least 1. Do not change the grid.
    """
    _shape(grid)
    _check_number("K", K, 1)
    return _full_infection(grid, K, diagonal)


# ---------------------------------------------------------------- parts 4B and 4C


def outbreak_with_countdown(
    grid: Grid,
    D: int,
    K: int,
    N: int,
    spread_threshold: int = 1,
    diagonal: bool = False,
) -> tuple[int, int]:
    """Parts 4B and 4C. Return (first day with no infected cell, deaths).

    Recovery works as in part 3. If an infected cell has at least K infected
    neighbors at the end of day s, a countdown starts, and the cell dies on day
    s + N. The starting grid is the end of day 0. A countdown never stops or
    restarts. If recovery comes first, the cell becomes immune, and if both fall
    on the same day, the cell dies. A dead cell stays out of the process.
    A healthy cell needs spread_threshold infected neighbors to be infected.
    Raise ValueError for a bad grid, for D, N or spread_threshold below 1, for
    K below 0, or for a number that is not an integer. Do not change the grid.
    """
    _check_number("N", N, 1)
    return _outbreak(grid, D, K, N, spread_threshold, diagonal)


def outbreak_with_marked_deaths(
    grid: Grid,
    D: int,
    K: int,
    spread_threshold: int = 1,
    diagonal: bool = False,
) -> tuple[int, int]:
    """Parts 4B and 4C, strict form. Return (first day with no infected cell, deaths).

    A cell that had at least K infected neighbors when it was infected dies on
    day t + D. Every other infected cell becomes immune on day t + D. The
    neighbors that count are the ones that were spreading at that moment, and
    for a cell infected at the start they are its infected neighbors in the
    starting grid. A healthy cell needs spread_threshold infected neighbors to
    be infected. Raise ValueError for a bad grid, for D or spread_threshold
    below 1, for K below 0, or for a number that is not an integer. Do not
    change the grid.
    """
    return _outbreak(grid, D, K, None, spread_threshold, diagonal)


def _outbreak(
    grid: Grid, D: int, K: int, N: Optional[int], spread_threshold: int, diagonal: bool
) -> tuple[int, int]:
    """Run the outbreak. N is None for the strict form."""
    rows, cols = _shape(grid)
    _check_number("D", D, 1)
    _check_number("K", K, 0)
    _check_number("spread_threshold", spread_threshold, 1)

    state = [list(row) for row in grid]
    infected_near = [[0] * cols for _ in range(rows)]
    # Due days enter each queue in rising order, because D and N are constant.
    recoveries: deque[tuple[int, _Cell]] = deque()
    countdowns: deque[tuple[int, _Cell]] = deque()
    marked: set[_Cell] = set()  # strict form: these cells will die at day t + D
    counting: set[_Cell] = set()  # countdown form: these cells have a countdown

    def around(cell: _Cell) -> list[_Cell]:
        return _neighbors(cell, rows, cols, diagonal)

    def infect(cells: list[_Cell], day: int) -> None:
        for r, c in cells:
            state[r][c] = INFECTED
            recoveries.append((day + D, (r, c)))
            for nr, nc in around((r, c)):
                infected_near[nr][nc] += 1

    def remove(cell: _Cell, outcome: int) -> None:
        state[cell[0]][cell[1]] = outcome
        for r, c in around(cell):
            infected_near[r][c] -= 1

    def start_countdowns(new: list[_Cell], day: int) -> None:
        # A count rises only next to a new infection, so nobody else can cross K.
        for cell in new:
            for r, c in [cell, *around(cell)]:
                if (
                    state[r][c] == INFECTED
                    and (r, c) not in counting
                    and infected_near[r][c] >= K
                ):
                    counting.add((r, c))
                    countdowns.append((day + N, (r, c)))

    new = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == INFECTED]
    infect(new, 0)
    if N is None:
        marked.update(cell for cell in new if infected_near[cell[0]][cell[1]] >= K)
    else:
        start_countdowns(new, 0)

    day = deaths = 0
    active = len(new)
    while active:
        if new:
            day += 1
        else:
            # Nothing can spread, so jump to the next timer.
            day = min(queue[0][0] for queue in (recoveries, countdowns) if queue)
        # 1. Timers. Countdowns go first, so a tie is a death.
        while countdowns and countdowns[0][0] == day:
            _, cell = countdowns.popleft()
            if state[cell[0]][cell[1]] == INFECTED:
                remove(cell, _DEAD)
                active -= 1
                deaths += 1
        while recoveries and recoveries[0][0] == day:
            _, cell = recoveries.popleft()
            if state[cell[0]][cell[1]] == INFECTED:
                remove(cell, _DEAD if cell in marked else IMMUNE)
                active -= 1
                deaths += cell in marked
        # 2. Spread. All choices use the counts from before today's infections.
        chosen = {
            (r, c)
            for cell in new
            for r, c in around(cell)
            if state[r][c] == HEALTHY and infected_near[r][c] >= spread_threshold
        }
        new = list(chosen)
        if N is None:
            marked.update(cell for cell in new if infected_near[cell[0]][cell[1]] >= K)
        infect(new, day)
        active += len(new)
        # 3. Countdowns look at the grid at the end of the day.
        if N is not None:
            start_countdowns(new, day)
    return day, deaths


# ---------------------------------------------------------------- part 5

# A part 5 state is a flat tuple. 0, 2 and 3 mean healthy, immune and dead.
# An infected cell is 4 + 2 * days_left + will_die, so it is at least 6.


class _BurnModel:
    """The strict form of part 4 with one optional burn at the start of a day."""

    def __init__(self, grid: Grid, D: int, K: int) -> None:
        self.rows, self.cols = _shape(grid)
        _check_number("D", D, 1)
        _check_number("K", K, 0)
        self.D, self.K = D, K
        rows, cols = self.rows, self.cols
        self.near = [
            [nr * cols + nc for nr, nc in _neighbors((r, c), rows, cols, False)]
            for r in range(rows)
            for c in range(cols)
        ]
        self.lines: list[tuple[tuple[str, int], range]] = [
            (("row", r), range(r * cols, (r + 1) * cols)) for r in range(rows)
        ] + [(("col", c), range(c, rows * cols, cols)) for c in range(cols)]
        flat = [cell for row in grid for cell in row]
        self.start = tuple(
            self._sick(sum(flat[j] == INFECTED for j in self.near[i]))
            if cell == INFECTED
            else cell
            for i, cell in enumerate(flat)
        )

    def _sick(self, infected_neighbors: int) -> int:
        return 4 + 2 * self.D + (infected_neighbors >= self.K)

    @staticmethod
    def has_infected(state: tuple[int, ...]) -> bool:
        return any(cell > _DEAD for cell in state)

    def next_day(
        self, state: tuple[int, ...], burned: Sequence[int]
    ) -> tuple[tuple[int, ...], int]:
        """Return (state after one day, deaths on that day)."""
        cells = list(state)
        deaths = 0
        for i in burned:
            if cells[i] != _DEAD:
                cells[i] = _DEAD
                deaths += 1
        for i, cell in enumerate(cells):
            if cell > _DEAD:
                cell -= 2
                if cell < 6:  # no days left
                    deaths += cell & 1
                    cell = _DEAD if cell & 1 else IMMUNE
                cells[i] = cell
        after = cells[:]
        for i, cell in enumerate(cells):
            if cell == HEALTHY:
                count = sum(cells[j] > _DEAD for j in self.near[i])
                if count:
                    after[i] = self._sick(count)
        return tuple(after), deaths


def min_deaths_daily_burn(grid: Grid, D: int, K: int, may_skip: bool = True) -> int:
    """Part 5, a new choice each day. Return the fewest total deaths.

    The rules are those of best_single_burn, but one line may burn at the start
    of every day until no infected cell remains. When may_skip is False, one
    line must burn on each of those days. Raise ValueError for bad input. Do
    not change the grid. This is meant for small grids only.
    """
    model = _BurnModel(grid, D, K)
    options: list[Sequence[int]] = [line for _, line in model.lines]
    if may_skip:
        options.insert(0, ())
    best = model.rows * model.cols  # nobody can die twice
    layer = {model.start}
    while layer:
        next_layer: set[tuple[int, ...]] = set()
        for state in layer:
            # The input has no dead cells, so the dead cells are the deaths so far.
            if not model.has_infected(state):
                best = min(best, state.count(_DEAD))
                continue
            for burned in options:
                after, _ = model.next_day(state, burned)
                if after.count(_DEAD) < best:
                    next_layer.add(after)
        layer = next_layer
    return best


# ---------------------------------------------------------------- variants


def days_until_no_change(grid: Grid, K: int = 1, diagonal: bool = False) -> int:
    """Return the day on which the grid settles.

    This is the number of days that infect at least one cell. The rules are
    those of part 4A. Healthy cells may remain at the end, and the first quiet
    day is not counted. Raise ValueError as in part 4A. Do not
    change the grid.
    """
    _shape(grid)
    _check_number("K", K, 1)
    return _last_day(_infection_days(grid, K, diagonal))


def to_standard_grid(grid: Sequence[Sequence[object]]) -> list[list[int]]:
    """Return the grid with every cell written as 0, 1 or 2.

    "." and "*" mean healthy, "X" means infected, and "I" means immune. The
    integer -1 also means immune, and the integers 0, 1 and 2 stay as they are.
    A row may be a string or a list. Raise ValueError for anything else and for
    rows of unequal length.
    """
    result = []
    for row in grid:
        cells = []
        for cell in row:
            if isinstance(cell, str) and cell in _SYMBOLS:
                cells.append(_SYMBOLS[cell])
            elif _is_int(cell) and cell in (-1, HEALTHY, INFECTED, IMMUNE):
                cells.append(IMMUNE if cell == -1 else cell)
            else:
                raise ValueError(f"unknown cell {cell!r}")
        result.append(cells)
    _shape(result)
    return result


def best_single_burn(
    grid: Grid, D: int, K: int
) -> tuple[int, Optional[tuple[str, int]]]:
    """Part 5, one choice. Return (fewest deaths, the choice that gives them).

    The disease follows outbreak_with_marked_deaths with 4 neighbors and a
    spread threshold of 1. Before day 1 you may burn one row or one column.
    Every living cell on it dies, whether healthy, infected or immune. The
    marks of the starting cells are set before the fire. The choice is None,
    ("row", index) or ("col", index). On a tie, prefer None, then the lowest
    row, then the lowest column. Raise ValueError for bad input. Do not change
    the grid.
    """
    model = _BurnModel(grid, D, K)
    options: list[tuple[Optional[tuple[str, int]], Sequence[int]]] = [(None, ())]
    if model.has_infected(model.start):
        options += model.lines
    best: Optional[tuple[int, Optional[tuple[str, int]]]] = None
    for choice, burned in options:
        state, total = model.start, 0
        while model.has_infected(state):
            state, deaths = model.next_day(state, burned)
            total += deaths
            burned = ()
        if best is None or total < best[0]:
            best = (total, choice)
    assert best is not None
    return best

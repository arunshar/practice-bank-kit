"""Infection spread on a grid, in five parts.

Parts 1, 2 and 4A share one layered breadth-first search that starts from every
infected cell. Part 3 builds on the same search. Parts 4B and 4C run an event-driven
simulation with neighbor counters. Part 5 moves compact, hashable grid states
forward one day at a time.
"""

from __future__ import annotations

import heapq
from collections import deque
from typing import Optional, Sequence

HEALTHY = 0
INFECTED = 1
IMMUNE = 2
DEAD = 3

Grid = Sequence[Sequence[int]]
Cell = tuple[int, int]
State = tuple[int, ...]
Choice = Optional[tuple[str, int]]

SYMBOLS = {".": HEALTHY, "*": HEALTHY, "X": INFECTED, "I": IMMUNE}


# Validation and grid helpers


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require_at_least(name: str, value: int, minimum: int) -> None:
    if not _is_int(value) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


def _validate(grid: Grid, allowed: tuple[int, ...] = (HEALTHY, INFECTED, IMMUNE)) -> Cell:
    """Check the grid and return its number of rows and columns."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for row in grid:
        if len(row) != cols:
            raise ValueError("rows must have equal length")
        for value in row:
            if not _is_int(value) or value not in allowed:
                raise ValueError(f"invalid cell value {value!r}")
    return rows, cols


def _adjacent(r: int, c: int, rows: int, cols: int, diagonal: bool = False) -> list[Cell]:
    """Return the in-bounds neighbors of (r, c)."""
    return [
        (nr, nc)
        for nr in range(max(r - 1, 0), min(r + 2, rows))
        for nc in range(max(c - 1, 0), min(c + 2, cols))
        if (nr, nc) != (r, c) and (diagonal or nr == r or nc == c)
    ]


def _sources(grid: Grid) -> list[Cell]:
    return [
        (r, c)
        for r, row in enumerate(grid)
        for c, value in enumerate(row)
        if value == INFECTED
    ]


def _spread(grid: Grid, threshold: int, diagonal: bool) -> tuple[int, int]:
    """Spread without recovery.

    Return the last day with a new infection and the number of cells that are
    still healthy at the end.
    """
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    healthy = sum(value == HEALTHY for row in grid for value in row)
    contacts: dict[Cell, int] = {}
    frontier = _sources(grid)
    day = 0
    while True:
        newly_infected: list[Cell] = []
        for r, c in frontier:
            for nr, nc in _adjacent(r, c, rows, cols, diagonal):
                if grid[nr][nc] != HEALTHY:
                    continue
                contacts[nr, nc] = contacts.get((nr, nc), 0) + 1
                if contacts[nr, nc] == threshold:
                    newly_infected.append((nr, nc))
        if not newly_infected:
            return day, healthy
        day += 1
        healthy -= len(newly_infected)
        frontier = newly_infected


# Parts 1 and 2


def time_to_full_infection(grid: Grid, diagonal: bool = False) -> int:
    """Part 1: return the days until every cell is infected, or -1."""
    _validate(grid, (HEALTHY, INFECTED))
    days, healthy = _spread(grid, 1, diagonal)
    return -1 if healthy else days


def time_to_full_infection_with_immunity(grid: Grid, diagonal: bool = False) -> int:
    """Part 2: return the days until no healthy cell is left, or -1."""
    _validate(grid)
    days, healthy = _spread(grid, 1, diagonal)
    return -1 if healthy else days


# Part 3


def time_to_stable_state(grid: Grid, D: int, diagonal: bool = False) -> int:
    """Part 3: return the first day on which no infected cell remains.

    The search gives the day of the last infection, and that cell recovers
    D days later.
    """
    _validate(grid)
    _require_at_least("D", D, 1)
    if not _sources(grid):
        return 0
    last_infection, _ = _spread(grid, 1, diagonal)
    return last_infection + D


# Part 4


def time_to_full_infection_with_threshold(
    grid: Grid, K: int, diagonal: bool = False
) -> int:
    """Part 4A: like part 2, but infection needs at least K infected neighbors."""
    _validate(grid)
    _require_at_least("K", K, 1)
    days, healthy = _spread(grid, K, diagonal)
    return -1 if healthy else days


def outbreak_with_countdown(
    grid: Grid,
    D: int,
    K: int,
    N: int,
    spread_threshold: int = 1,
    diagonal: bool = False,
) -> tuple[int, int]:
    """Parts 4B and 4C, countdown form: return (days until the end, deaths)."""
    _require_at_least("N", N, 1)
    return _simulate(grid, D, K, N, spread_threshold, diagonal)


def outbreak_with_marked_deaths(
    grid: Grid,
    D: int,
    K: int,
    spread_threshold: int = 1,
    diagonal: bool = False,
) -> tuple[int, int]:
    """Parts 4B and 4C, strict form: return (days until the end, deaths)."""
    return _simulate(grid, D, K, None, spread_threshold, diagonal)


def _simulate(
    grid: Grid,
    D: int,
    K: int,
    N: Optional[int],
    spread_threshold: int,
    diagonal: bool,
) -> tuple[int, int]:
    """Run the outbreak with recovery and death. N is None for the strict form."""
    rows, cols = _validate(grid)
    _require_at_least("D", D, 1)
    _require_at_least("K", K, 0)
    _require_at_least("spread_threshold", spread_threshold, 1)

    state = [list(row) for row in grid]
    sick_neighbors = [[0] * cols for _ in range(rows)]
    recovery_queue: deque[tuple[int, Cell]] = deque()
    death_queue: deque[tuple[int, Cell]] = deque()
    doomed: set[Cell] = set()
    on_countdown: set[Cell] = set()
    infected = deaths = day = 0

    def add_infections(cells: list[Cell]) -> None:
        nonlocal infected
        infected += len(cells)
        for r, c in cells:
            state[r][c] = INFECTED
            recovery_queue.append((day + D, (r, c)))
            for nr, nc in _adjacent(r, c, rows, cols, diagonal):
                sick_neighbors[nr][nc] += 1

    def finish(cell: Cell, outcome: int) -> None:
        nonlocal infected, deaths
        r, c = cell
        state[r][c] = outcome
        infected -= 1
        deaths += outcome == DEAD
        for nr, nc in _adjacent(r, c, rows, cols, diagonal):
            sick_neighbors[nr][nc] -= 1

    def begin_countdowns(cells: list[Cell]) -> None:
        for r, c in cells:
            for cell in [(r, c), *_adjacent(r, c, rows, cols, diagonal)]:
                if state[cell[0]][cell[1]] != INFECTED or cell in on_countdown:
                    continue
                if sick_neighbors[cell[0]][cell[1]] >= K:
                    on_countdown.add(cell)
                    death_queue.append((day + N, cell))

    def mark_doomed(cells: list[Cell]) -> None:
        doomed.update((r, c) for r, c in cells if sick_neighbors[r][c] >= K)

    frontier = _sources(grid)
    add_infections(frontier)
    if N is None:
        mark_doomed(frontier)
    else:
        begin_countdowns(frontier)

    while infected:
        if frontier:
            day += 1
        else:
            day = min(queue[0][0] for queue in (recovery_queue, death_queue) if queue)

        while recovery_queue and recovery_queue[0][0] == day:
            _, cell = recovery_queue.popleft()
            if state[cell[0]][cell[1]] == INFECTED:
                finish(cell, DEAD if cell in doomed else IMMUNE)
        while death_queue and death_queue[0][0] == day:
            _, cell = death_queue.popleft()
            if state[cell[0]][cell[1]] == INFECTED:
                finish(cell, DEAD)

        exposed = {
            cell
            for r, c in frontier
            for cell in _adjacent(r, c, rows, cols, diagonal)
        }
        frontier = [
            (r, c)
            for r, c in exposed
            if state[r][c] == HEALTHY and sick_neighbors[r][c] >= spread_threshold
        ]
        if N is None:
            mark_doomed(frontier)
        add_infections(frontier)
        if N is not None:
            begin_countdowns(frontier)
    return day, deaths


# Part 5


class _BurnSimulator:
    """Strict-form outbreak on flat, hashable states with an optional daily burn.

    An infected cell is stored as -(2 * days_left + doomed). Every other cell
    keeps its plain value.
    """

    def __init__(self, grid: Grid, D: int, K: int) -> None:
        self.rows, self.cols = _validate(grid)
        _require_at_least("D", D, 1)
        _require_at_least("K", K, 0)
        self.D = D
        self.K = K
        rows, cols = self.rows, self.cols
        self.neighbors = [
            [nr * cols + nc for nr, nc in _adjacent(r, c, rows, cols)]
            for r in range(rows)
            for c in range(cols)
        ]
        self.lines: list[tuple[Choice, Sequence[int]]] = []
        for r in range(rows):
            self.lines.append((("row", r), range(r * cols, (r + 1) * cols)))
        for c in range(cols):
            self.lines.append((("col", c), range(c, rows * cols, cols)))
        flat = [value for row in grid for value in row]
        self.start: State = tuple(
            self._infect(sum(flat[j] == INFECTED for j in self.neighbors[i]))
            if value == INFECTED
            else value
            for i, value in enumerate(flat)
        )

    def _infect(self, sick_neighbors: int) -> int:
        return -(2 * self.D + (sick_neighbors >= self.K))

    @staticmethod
    def is_active(state: State) -> bool:
        return any(value < 0 for value in state)

    def advance(self, state: State, burned: Sequence[int] = ()) -> State:
        """Burn the given cells, run the timers, and then spread."""
        cells = list(state)
        for i in burned:
            cells[i] = DEAD
        for i, value in enumerate(cells):
            if value < 0:
                value += 2
                if value > -2:
                    value = DEAD if value == -1 else IMMUNE
                cells[i] = value
        after = cells[:]
        for i, value in enumerate(cells):
            if value == HEALTHY:
                sick = sum(cells[j] < 0 for j in self.neighbors[i])
                if sick:
                    after[i] = self._infect(sick)
        return tuple(after)


def min_deaths_daily_burn(grid: Grid, D: int, K: int, may_skip: bool = True) -> int:
    """Part 5: return the fewest deaths when one line may burn on every day.

    Best-first search on the death count. Deaths never decrease, so the first
    finished state that leaves the heap is optimal.
    """
    simulator = _BurnSimulator(grid, D, K)
    options = [cells for _, cells in simulator.lines]
    if may_skip:
        options.append(())
    heap = [(0, simulator.start)]
    seen = {simulator.start}
    while heap:
        deaths, state = heapq.heappop(heap)
        if not simulator.is_active(state):
            return deaths
        for burned in options:
            after = simulator.advance(state, burned)
            if after not in seen:
                seen.add(after)
                heapq.heappush(heap, (after.count(DEAD), after))
    raise AssertionError("every outbreak ends")


# Variants


def days_until_no_change(grid: Grid, K: int = 1, diagonal: bool = False) -> int:
    """Return the last day on which a cell is infected."""
    _validate(grid)
    _require_at_least("K", K, 1)
    return _spread(grid, K, diagonal)[0]


def to_standard_grid(grid: Sequence[Sequence[object]]) -> list[list[int]]:
    """Translate letters and -1 into the values 0, 1 and 2."""

    def translate(value: object) -> int:
        if isinstance(value, str) and value in SYMBOLS:
            return SYMBOLS[value]
        if _is_int(value) and value in (-1, HEALTHY, INFECTED, IMMUNE):
            return IMMUNE if value == -1 else value
        raise ValueError(f"unknown cell {value!r}")

    result = [[translate(value) for value in row] for row in grid]
    _validate(result)
    return result


def best_single_burn(grid: Grid, D: int, K: int) -> tuple[int, Choice]:
    """Part 5, one choice: return (fewest deaths, choice).

    The choice is None, ("row", index) or ("col", index). Ties go to None, then
    to the lowest row, then to the lowest column.
    """
    simulator = _BurnSimulator(grid, D, K)
    if not simulator.is_active(simulator.start):
        return 0, None
    horizon = simulator.rows + simulator.cols + D
    results: list[tuple[int, Choice]] = []
    for choice, burned in [(None, ()), *simulator.lines]:
        state = simulator.advance(simulator.start, burned)
        for _ in range(horizon - 1):
            if not simulator.is_active(state):
                break
            state = simulator.advance(state)
        results.append((state.count(DEAD), choice))
    return min(results, key=lambda result: result[0])

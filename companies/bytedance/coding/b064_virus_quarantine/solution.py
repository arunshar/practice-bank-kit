"""b064: quarantine a spreading virus on a grid.

contain_virus         the answer to write in the interview, one flood fill per region per day
contain_virus_fast    the same answer in near-linear total time, with frontiers and union-find
quarantine_log        variant 1, what was walled on each day
contain_virus_crews   variant 2, several regions can be walled on the same day
infected_at_end       variant 3, how many cells the greedy rule loses
fewest_infected       variant 3, the best possible loss, by exhaustive search on tiny grids

No function changes the caller's grid, and no function recurses over cells.
"""

from __future__ import annotations

from typing import NamedTuple, Sequence

HEALTHY, ACTIVE, SEALED = 0, 1, 2
MAX_SEARCH_REGIONS = 8  # fewest_infected tries every order, so it refuses larger inputs

Cell = tuple[int, int]


class Quarantine(NamedTuple):
    """One walled region. first_cell is its smallest (row, column) on that day."""

    first_cell: Cell
    threatened: int
    walls: int


class Region(NamedTuple):
    """One active region that threatens at least one healthy cell."""

    cells: list[Cell]
    threatened: set[Cell]
    walls: int
    first_cell: Cell


def _checked_copy(grid: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return a private copy of the grid, or raise ValueError when it is malformed."""
    if not isinstance(grid, (list, tuple)) or not grid:
        raise ValueError("the grid needs at least one row")
    copy: list[list[int]] = []
    for row in grid:
        if not isinstance(row, (list, tuple)) or not row:
            raise ValueError("each row must be a non-empty list or tuple")
        if len(row) != len(grid[0]):
            raise ValueError("all rows must have the same length")
        for value in row:
            # type() rejects booleans and floats that compare equal to 0 or 1.
            if type(value) is not int or value not in (0, 1):
                raise ValueError(f"a cell must be the integer 0 or 1, got {value!r}")
        copy.append(list(row))
    return copy


def _neighbors(row: int, col: int, rows: int, cols: int) -> list[Cell]:
    """Return the cells that share an edge with (row, col)."""
    around = ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1))
    return [(r, c) for r, c in around if 0 <= r < rows and 0 <= c < cols]


def _threatening_regions(state: list[list[int]]) -> list[Region]:
    """Flood-fill every active region and keep those with a healthy neighbor.

    The scan is in row-major order, so the regions come out sorted by first_cell.
    """
    rows, cols = len(state), len(state[0])
    seen = [[False] * cols for _ in range(rows)]
    regions: list[Region] = []
    for r in range(rows):
        for c in range(cols):
            if state[r][c] != ACTIVE or seen[r][c]:
                continue
            seen[r][c] = True
            cells = [(r, c)]
            threatened: set[Cell] = set()
            walls = 0
            for row, col in cells:  # the list grows while we read it, so it is a queue
                for nr, nc in _neighbors(row, col, rows, cols):
                    if state[nr][nc] == HEALTHY:
                        walls += 1  # one wall for each edge
                        threatened.add((nr, nc))  # each cell counts once
                    elif state[nr][nc] == ACTIVE and not seen[nr][nc]:
                        seen[nr][nc] = True
                        cells.append((nr, nc))
            if threatened:
                regions.append(Region(cells, threatened, walls, (r, c)))
    return regions


def _advance(state: list[list[int]], walled: Sequence[Region], loose: Sequence[Region]) -> None:
    """Finish one day in place: seal the walled regions, then let the loose ones spread."""
    for region in walled:
        for r, c in region.cells:
            state[r][c] = SEALED
    for region in loose:
        for r, c in region.threatened:
            state[r][c] = ACTIVE


def _simulate(
    grid: Sequence[Sequence[int]], crews: int
) -> tuple[list[list[Quarantine]], list[list[int]]]:
    """Run the greedy rule. Return the walled regions per day and the final state."""
    state = _checked_copy(grid)
    days: list[list[Quarantine]] = []
    while regions := _threatening_regions(state):
        # The sort is stable, so equal threats stay in order of first_cell.
        regions.sort(key=lambda region: -len(region.threatened))
        walled, loose = regions[:crews], regions[crews:]
        days.append([Quarantine(x.first_cell, len(x.threatened), x.walls) for x in walled])
        _advance(state, walled, loose)
    return days, state


def contain_virus(grid: Sequence[Sequence[int]]) -> int:
    """Return the total number of walls that the daily greedy rule builds."""
    days, _ = _simulate(grid, crews=1)
    return sum(item.walls for day in days for item in day)


def contain_virus_fast(grid: Sequence[Sequence[int]]) -> int:
    """Return the same total as contain_virus, without rescanning the grid each day.

    Each region stores only its frontier, the set of healthy cells next to it. When a
    region spreads, its whole frontier becomes infected, so the next frontier depends
    only on the cells that were infected today.
    """
    state = _checked_copy(grid)
    rows, cols = len(state), len(state[0])
    size = rows * cols
    near = [
        [r * cols + c for r, c in _neighbors(cell // cols, cell % cols, rows, cols)]
        for cell in range(size)
    ]
    infected = [value == ACTIVE for row in state for value in row]

    parent = list(range(size))
    weight = [1] * size
    first = list(range(size))  # smallest cell index in the set, valid at a root
    sealed: set[int] = set()  # roots of walled regions, which never merge again

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        a, b = find(a), find(b)
        if a == b:
            return
        if weight[a] < weight[b]:
            a, b = b, a
        parent[b] = a
        weight[a] += weight[b]
        first[a] = min(first[a], first[b])

    def absorb(new_cells: Sequence[int]) -> dict[int, set[int]]:
        """Join new cells to active neighbors, then build the frontier of each region."""
        for cell in new_cells:
            for other in near[cell]:
                if infected[other] and find(other) not in sealed:
                    union(cell, other)
        frontier: dict[int, set[int]] = {}
        for cell in new_cells:
            for other in near[cell]:
                if not infected[other]:
                    frontier.setdefault(find(cell), set()).add(other)
        return frontier

    total = 0
    frontier = absorb([cell for cell in range(size) if infected[cell]])
    while frontier:
        worst = min(frontier, key=lambda root: (-len(frontier[root]), first[root]))
        for cell in frontier.pop(worst):
            total += sum(infected[other] and find(other) == worst for other in near[cell])
        sealed.add(worst)
        fresh = list(set().union(*frontier.values()))
        for cell in fresh:
            infected[cell] = True
        frontier = absorb(fresh)
    return total


def quarantine_log(grid: Sequence[Sequence[int]]) -> list[Quarantine]:
    """Variant 1: return one record per day, in order."""
    days, _ = _simulate(grid, crews=1)
    return [day[0] for day in days]


def contain_virus_crews(grid: Sequence[Sequence[int]], crews: int) -> int:
    """Variant 2: wall up to `crews` regions each day, and return the total walls."""
    if type(crews) is not int or crews < 1:
        raise ValueError("crews must be an integer of at least 1")
    days, _ = _simulate(grid, crews)
    return sum(item.walls for day in days for item in day)


def infected_at_end(grid: Sequence[Sequence[int]]) -> int:
    """Variant 3: return how many cells are infected when the greedy rule stops."""
    _, state = _simulate(grid, crews=1)
    return sum(value != HEALTHY for row in state for value in row)


def fewest_infected(grid: Sequence[Sequence[int]]) -> int:
    """Variant 3: return the smallest final infection over every daily choice.

    One threatening region must be walled each day. The number of orders can grow like a
    factorial, so more than MAX_SEARCH_REGIONS starting regions raise ValueError. The
    number of regions drops every day, so the recursion is at most that many calls deep.
    """
    start = _checked_copy(grid)
    if len(_threatening_regions(start)) > MAX_SEARCH_REGIONS:
        raise ValueError(f"the search allows at most {MAX_SEARCH_REGIONS} threatening regions")
    memo: dict[tuple[tuple[int, ...], ...], int] = {}

    def best(state: list[list[int]]) -> int:
        key = tuple(tuple(row) for row in state)
        if key not in memo:
            regions = _threatening_regions(state)
            results = []
            for i, region in enumerate(regions):
                after = [row[:] for row in state]
                _advance(after, [region], regions[:i] + regions[i + 1:])
                results.append(best(after))
            memo[key] = min(results) if results else sum(v != HEALTHY for row in key for v in row)
        return memo[key]

    return best(start)

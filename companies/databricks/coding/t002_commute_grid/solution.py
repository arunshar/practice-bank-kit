"""Fastest commute on a grid, with switching, switch-cap and turn-penalty variants."""

from __future__ import annotations

import heapq
from collections import deque
from typing import NamedTuple, Optional, Sequence

Cell = tuple[int, int]
Grid = Sequence[Sequence[str]]

_STEPS: tuple[Cell, ...] = ((0, 1), (1, 0), (0, -1), (-1, 0))
_DIGITS = "123456789"  # str.isdigit would also accept non-ASCII digits


class Trip(NamedTuple):
    """One trip from S to D."""

    time: int
    cost: int
    switches: int
    mode: str  # name of the last mode used
    path: list[Cell]  # every cell from S to D, both included


def _is_int(value: object, minimum: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= minimum


def _check_penalties(**penalties: int) -> None:
    for name, value in penalties.items():
        if not _is_int(value, 0):
            raise ValueError(f"{name} must be an integer of 0 or more")


def _parse(grid: Grid, modes: Sequence[str], times: Sequence[int],
           costs: Sequence[int]) -> tuple[list[list[int]], Cell, Cell]:
    """Validate the input. Return a mode index per cell (-1 for S, D and X), S and D."""
    k = len(modes)
    if not 1 <= k <= 9:
        raise ValueError("there must be 1 to 9 modes")
    if len(times) != k or len(costs) != k:
        raise ValueError("modes, times and costs must have the same length")
    if not all(_is_int(v, 1) for v in (*times, *costs)):
        raise ValueError("times and costs must be integers of 1 or more")
    if not grid or not grid[0]:
        raise ValueError("the grid must not be empty")

    index = {digit: i for i, digit in enumerate(_DIGITS[:k])}
    width = len(grid[0])
    mode_at: list[list[int]] = []
    found: dict[str, list[Cell]] = {"S": [], "D": []}
    for r, row in enumerate(grid):
        if len(row) != width:
            raise ValueError("all rows must have the same length")
        parsed = []
        for c, cell in enumerate(row):
            if cell in index:
                parsed.append(index[cell])
            elif cell in ("S", "D", "X"):
                parsed.append(-1)
                if cell != "X":
                    found[cell].append((r, c))
            else:
                raise ValueError(f"unknown cell {cell!r} at row {r}, column {c}")
        mode_at.append(parsed)
    if len(found["S"]) != 1 or len(found["D"]) != 1:
        raise ValueError("the grid needs exactly one S and exactly one D")
    return mode_at, found["S"][0], found["D"][0]


def _street_neighbors(mode_at: list[list[int]], cell: Cell) -> list[tuple[Cell, int]]:
    """Return (neighbor, direction index) for each numbered cell next to `cell`."""
    r, c = cell
    result = []
    for direction, (dr, dc) in enumerate(_STEPS):
        nr, nc = r + dr, c + dc
        if 0 <= nr < len(mode_at) and 0 <= nc < len(mode_at[0]) and mode_at[nr][nc] >= 0:
            result.append(((nr, nc), direction))
    return result


def find_optimal_commute(grid: Grid, modes: Sequence[str], times: Sequence[int],
                         costs: Sequence[int]) -> str:
    """Return the name of the single mode that reaches D in the least time, or "" if none does."""
    mode_at, start, dest = _parse(grid, modes, times, costs)

    # blocks[cell] = fewest numbered cells stepped on when `cell` is reached.
    # One search serves all modes, because a cell belongs to exactly one mode.
    blocks: dict[Cell, int] = {}
    queue: deque[Cell] = deque()
    for cell, _ in _street_neighbors(mode_at, start):
        blocks[cell] = 1
        queue.append(cell)
    while queue:
        cell = queue.popleft()
        mode = mode_at[cell[0]][cell[1]]
        for nxt, _ in _street_neighbors(mode_at, cell):
            if nxt not in blocks and mode_at[nxt[0]][nxt[1]] == mode:
                blocks[nxt] = blocks[cell] + 1
                queue.append(nxt)

    # D is free, so a trip is complete at any reached neighbor of D.
    arrivals = []
    for cell, _ in _street_neighbors(mode_at, dest):
        if cell in blocks:
            mode = mode_at[cell[0]][cell[1]]
            arrivals.append((blocks[cell] * times[mode], blocks[cell] * costs[mode], mode))
    return modes[min(arrivals)[2]] if arrivals else ""


def find_optimal_commute_with_switching(grid: Grid, modes: Sequence[str], times: Sequence[int],
                                        costs: Sequence[int], switch_time: int, switch_cost: int,
                                        max_switches: Optional[int] = None) -> str:
    """Return the name of the last mode used on the best trip with switching, or "" if D is out of reach."""
    trip = best_switching_trip(grid, modes, times, costs, switch_time, switch_cost, max_switches)
    return trip.mode if trip else ""


def best_switching_trip(grid: Grid, modes: Sequence[str], times: Sequence[int],
                        costs: Sequence[int], switch_time: int, switch_cost: int,
                        max_switches: Optional[int] = None) -> Optional[Trip]:
    """Return the best trip when modes may change along the way, or None if D is out of reach."""
    mode_at, start, dest = _parse(grid, modes, times, costs)
    _check_penalties(switch_time=switch_time, switch_cost=switch_cost)
    if max_switches is not None:
        _check_penalties(max_switches=max_switches)

    # Heap entry: (time, cost, switches, last mode, cell, id of the previous settled label).
    # Every block takes at least 1 minute, so a popped entry can no longer be improved.
    heap: list[tuple[int, int, int, int, Cell, int]] = []
    for cell, _ in _street_neighbors(mode_at, start):
        mode = mode_at[cell[0]][cell[1]]
        heapq.heappush(heap, (times[mode], costs[mode], 0, mode, cell, -1))

    settled: list[tuple[Cell, int]] = []  # label id -> (cell, previous label id)
    fewest: dict[Cell, int] = {}  # fewest switches among the labels settled at a cell
    exits = {cell for cell, _ in _street_neighbors(mode_at, dest)}
    while heap:
        time, cost, switches, mode, cell, previous = heapq.heappop(heap)
        if cell in fewest and (max_switches is None or switches >= fewest[cell]):
            continue  # an earlier label is at least as good in every respect
        fewest[cell] = switches
        settled.append((cell, previous))
        label = len(settled) - 1

        if cell in exits:  # entering D is free, so the first exit popped is the best one
            path = [dest]
            while label != -1:
                here, label = settled[label]
                path.append(here)
            path.append(start)
            return Trip(time, cost, switches, modes[mode], path[::-1])

        for nxt, _ in _street_neighbors(mode_at, cell):
            nxt_mode = mode_at[nxt[0]][nxt[1]]
            changed = int(nxt_mode != mode)
            if changed and max_switches is not None and switches == max_switches:
                continue
            heapq.heappush(heap, (time + times[nxt_mode] + changed * switch_time,
                                  cost + costs[nxt_mode] + changed * switch_cost,
                                  switches + changed, nxt_mode, nxt, label))
    return None


def find_optimal_commute_with_turns(grid: Grid, modes: Sequence[str], times: Sequence[int],
                                    costs: Sequence[int], turn_time: int, turn_cost: int) -> str:
    """Return the name of the best single mode when every change of direction adds a penalty, or ""."""
    mode_at, start, dest = _parse(grid, modes, times, costs)
    _check_penalties(turn_time=turn_time, turn_cost=turn_cost)

    # Heap entry: (time, cost, mode, arrived, cell, direction of the last move).
    heap: list[tuple[int, int, int, bool, Cell, int]] = []
    for cell, direction in _street_neighbors(mode_at, start):
        mode = mode_at[cell[0]][cell[1]]
        heapq.heappush(heap, (times[mode], costs[mode], mode, False, cell, direction))

    # The move into D can be a turn, so arriving at D is a separate entry.
    into_dest = {(dest[0] - dr, dest[1] - dc): d for d, (dr, dc) in enumerate(_STEPS)}
    done: set[tuple[Cell, int]] = set()
    while heap:
        time, cost, mode, arrived, cell, direction = heapq.heappop(heap)
        if arrived:
            return modes[mode]
        if (cell, direction) in done:
            continue
        done.add((cell, direction))
        if cell in into_dest:
            turned = int(into_dest[cell] != direction)
            heapq.heappush(heap, (time + turned * turn_time, cost + turned * turn_cost,
                                  mode, True, dest, into_dest[cell]))
        for nxt, nxt_direction in _street_neighbors(mode_at, cell):
            if mode_at[nxt[0]][nxt[1]] == mode:
                turned = int(nxt_direction != direction)
                heapq.heappush(heap, (time + times[mode] + turned * turn_time,
                                      cost + costs[mode] + turned * turn_cost,
                                      mode, False, nxt, nxt_direction))
    return ""

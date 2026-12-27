"""Grid commute planner: one mode, mode switching with an optional cap, and turn penalties."""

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
    """Return the name of the fastest single mode from S to D, or "" if no mode gets there."""
    mode_at, start, dest = _parse(grid, modes, times, costs)

    # Each cell belongs to one mode, so a single multi-source BFS covers every mode.
    blocks: dict[Cell, int] = {cell: 1 for cell, _ in _street_neighbors(mode_at, start)}
    queue: deque[Cell] = deque(blocks)
    while queue:
        cell = queue.popleft()
        mode = mode_at[cell[0]][cell[1]]
        for nxt, _ in _street_neighbors(mode_at, cell):
            if nxt not in blocks and mode_at[nxt[0]][nxt[1]] == mode:
                blocks[nxt] = blocks[cell] + 1
                queue.append(nxt)

    # Rank the modes that touch D by time, then cost, then digit.
    best: Optional[tuple[int, int, int]] = None
    for cell, _ in _street_neighbors(mode_at, dest):
        if cell not in blocks:
            continue
        mode = mode_at[cell[0]][cell[1]]
        candidate = (blocks[cell] * times[mode], costs[mode], mode)
        if best is None or candidate < best:
            best = candidate
    return modes[best[2]] if best is not None else ""


def find_optimal_commute_with_switching(grid: Grid, modes: Sequence[str], times: Sequence[int],
                                        costs: Sequence[int], switch_time: int, switch_cost: int,
                                        max_switches: Optional[int] = None) -> str:
    """Return the last mode used on the best trip with switching, or "" if D is out of reach."""
    trip = best_switching_trip(grid, modes, times, costs, switch_time, switch_cost, max_switches)
    return trip.mode if trip is not None else ""


def best_switching_trip(grid: Grid, modes: Sequence[str], times: Sequence[int],
                        costs: Sequence[int], switch_time: int, switch_cost: int,
                        max_switches: Optional[int] = None) -> Optional[Trip]:
    """Return the best trip when modes may change on the way, or None if D is out of reach."""
    mode_at, start, dest = _parse(grid, modes, times, costs)
    _check_penalties(switch_time=switch_time, switch_cost=switch_cost)
    if max_switches is not None:
        _check_penalties(max_switches=max_switches)

    # Dijkstra ordered by (time, cost, switches, last mode).
    heap: list[tuple[int, int, int, int, Cell, list[Cell]]] = []
    for cell, _ in _street_neighbors(mode_at, start):
        mode = mode_at[cell[0]][cell[1]]
        heapq.heappush(heap, (times[mode], costs[mode], 0, mode, cell, [start, cell]))

    exits = {cell for cell, _ in _street_neighbors(mode_at, dest)}
    fewest_switches: dict[Cell, int] = {}
    while heap:
        time, cost, switches, mode, cell, path = heapq.heappop(heap)
        if cell in exits:
            return Trip(time, cost, switches, modes[mode], path + [dest])
        if cell in fewest_switches and (max_switches is None or switches >= fewest_switches[cell]):
            continue
        fewest_switches[cell] = switches

        for nxt, _ in _street_neighbors(mode_at, cell):
            nxt_mode = mode_at[nxt[0]][nxt[1]]
            time_step, cost_step, nxt_switches = times[nxt_mode], costs[nxt_mode], switches
            if nxt_mode != mode:
                if max_switches is not None and switches >= max_switches:
                    continue
                time_step += switch_time
                cost_step += switch_cost
                nxt_switches += 1
            heapq.heappush(heap, (time + time_step, cost + cost_step, nxt_switches,
                                  nxt_mode, nxt, path + [nxt]))
    return None


def find_optimal_commute_with_turns(grid: Grid, modes: Sequence[str], times: Sequence[int],
                                    costs: Sequence[int], turn_time: int, turn_cost: int) -> str:
    """Return the best single mode when each change of direction adds a penalty, or ""."""
    mode_at, start, dest = _parse(grid, modes, times, costs)
    _check_penalties(turn_time=turn_time, turn_cost=turn_cost)

    # The state is (cell, direction of the last move), ordered by (time, cost, mode).
    heap: list[tuple[int, int, int, Cell, int]] = []
    for cell, direction in _street_neighbors(mode_at, start):
        mode = mode_at[cell[0]][cell[1]]
        heapq.heappush(heap, (times[mode], costs[mode], mode, cell, direction))

    exits = {cell for cell, _ in _street_neighbors(mode_at, dest)}
    settled: set[tuple[Cell, int]] = set()
    while heap:
        time, cost, mode, cell, direction = heapq.heappop(heap)
        if cell in exits:
            return modes[mode]
        if (cell, direction) in settled:
            continue
        settled.add((cell, direction))
        for nxt, nxt_direction in _street_neighbors(mode_at, cell):
            if mode_at[nxt[0]][nxt[1]] != mode:
                continue
            nxt_time, nxt_cost = time + times[mode], cost + costs[mode]
            if nxt_direction != direction:
                nxt_time += turn_time
                nxt_cost += turn_cost
            heapq.heappush(heap, (nxt_time, nxt_cost, mode, nxt, nxt_direction))
    return ""

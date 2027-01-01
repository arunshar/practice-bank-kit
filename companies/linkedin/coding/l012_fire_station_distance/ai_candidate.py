"""Fire station distances, coverage time and service pricing on a city grid.

The distance grid comes from one breadth-first search that starts at every
station. Pricing and station updates build on that grid.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Iterator, Optional

Grid = list[list[int]]

STATION = 0
HOME = -1
LAKE = -2


@dataclass(frozen=True)
class PriceTable:
    """Prices by distance. Money is in the smallest unit, and rates are whole percents of base."""

    base: int                # price at distance 2
    discount_pct_at_0: int   # percent taken off the base at distance 0
    discount_pct_at_1: int   # percent taken off the base at distance 1
    surcharge_pct_step: int  # percent added for each step beyond distance 2
    cap: int                 # highest price for one cell

    def __post_init__(self) -> None:
        values = (self.base, self.discount_pct_at_0, self.discount_pct_at_1,
                  self.surcharge_pct_step, self.cap)
        if any(type(v) is not int or v < 0 for v in values):
            raise ValueError("every value must be a non-negative integer")
        if max(self.discount_pct_at_0, self.discount_pct_at_1) > 100:
            raise ValueError("a discount cannot exceed 100 percent")
        if self.cap < self.base:
            raise ValueError("the cap cannot be below the base price")


def _check_city(city: Grid) -> None:
    """Raise ValueError unless the city is a rectangle of known codes."""
    width = len(city[0]) if city else 0
    for row in city:
        if len(row) != width:
            raise ValueError("all rows must have the same length")
        for cell in row:
            if type(cell) is not int or cell not in (STATION, HOME, LAKE):
                raise ValueError(f"unknown cell value: {cell!r}")


def _neighbours(row: int, col: int, rows: int, cols: int) -> Iterator[tuple[int, int]]:
    """Yield the in-bounds cells that share an edge with (row, col)."""
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = row + dr, col + dc
        if 0 <= nr < rows and 0 <= nc < cols:
            yield nr, nc


def nearest_station_distances(city: Grid) -> Grid:
    """Return a new grid with the distance from each home to its nearest station.

    Stations stay 0, lakes stay -2 and unreachable homes stay -1.
    """
    _check_city(city)
    result = [list(row) for row in city]
    rows, cols = len(city), len(city[0]) if city else 0

    queue = deque((r, c) for r in range(rows) for c in range(cols)
                  if city[r][c] == STATION)
    while queue:
        r, c = queue.popleft()
        for nr, nc in _neighbours(r, c, rows, cols):
            if result[nr][nc] == HOME:
                result[nr][nc] = result[r][c] + 1
                queue.append((nr, nc))
    return result


def response_times(city: Grid, minutes_per_step: int) -> Grid:
    """Return a new grid with the response time in minutes for each reachable home."""
    if type(minutes_per_step) is not int or minutes_per_step < 1:
        raise ValueError("minutes_per_step must be a positive integer")
    return [[d * minutes_per_step if d > 0 else d for d in row]
            for row in nearest_station_distances(city)]


def full_coverage_time(city: Grid) -> int:
    """Return the first minute when every home is covered, or -1 if one never is."""
    _check_city(city)
    grid = [list(row) for row in city]
    rows, cols = len(grid), len(grid[0]) if grid else 0

    frontier = [(r, c) for r in range(rows) for c in range(cols)
                if grid[r][c] == STATION]
    uncovered = sum(row.count(HOME) for row in grid)
    minutes = 0
    while frontier:
        next_frontier = []
        for r, c in frontier:
            for nr, nc in _neighbours(r, c, rows, cols):
                if grid[nr][nc] == HOME:
                    grid[nr][nc] = STATION
                    uncovered -= 1
                    next_frontier.append((nr, nc))
        frontier = next_frontier
        minutes += 1
    return minutes if uncovered == 0 else -1


def service_cost(distance: int, table: PriceTable) -> int:
    """Return the price of serving a cell at the given distance."""
    if type(distance) is not int or distance < 0:
        raise ValueError("distance must be a non-negative integer")
    if distance == 0:
        percent = 100 - table.discount_pct_at_0
    elif distance == 1:
        percent = 100 - table.discount_pct_at_1
    else:
        percent = 100 + table.surcharge_pct_step * (distance - 2)
    price = (table.base * percent + 50) // 100
    return min(price, table.cap)


def cost_grid(city: Grid, table: PriceTable) -> list[list[Optional[int]]]:
    """Return the price of each cell, with None for lakes and unreachable homes."""
    distances = nearest_station_distances(city)
    return [[None if d < 0 else service_cost(d, table) for d in row]
            for row in distances]


def city_total(city: Grid, table: PriceTable, city_cap: Optional[int] = None) -> int:
    """Return the sum of all prices, limited by city_cap when one is given."""
    if city_cap is not None and (type(city_cap) is not int or city_cap < 0):
        raise ValueError("city_cap must be a non-negative integer or None")
    prices = sum(cost_grid(city, table), [])
    total = sum(price for price in prices if price is not None)
    return total if city_cap is None else min(total, city_cap)


def open_station(distances: Grid, row: int, col: int) -> int:
    """Turn (row, col) into a station, update the grid in place, and count changed cells.

    The search spreads out from the new station and stops where it brings no
    improvement.
    """
    rows, cols = len(distances), len(distances[0]) if distances else 0
    if not (0 <= row < rows and 0 <= col < cols):
        raise ValueError("the new station is outside the grid")
    if distances[row][col] == LAKE:
        raise ValueError("a station cannot stand on a lake")
    if distances[row][col] == STATION:
        return 0

    distances[row][col] = STATION
    changed = 1
    queue = deque([(row, col)])
    while queue:
        r, c = queue.popleft()
        candidate = distances[r][c] + 1
        for nr, nc in _neighbours(r, c, rows, cols):
            if distances[nr][nc] > candidate:
                distances[nr][nc] = candidate
                changed += 1
                queue.append((nr, nc))
    return changed

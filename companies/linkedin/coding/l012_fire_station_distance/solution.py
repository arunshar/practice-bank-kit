"""l012: Nearest fire station distance on a city grid with lakes."""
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
    """Prices by distance, in the smallest money unit."""

    base: int            # price at distance 2
    discount_at_0: int   # amount taken off the base at distance 0
    discount_at_1: int   # amount taken off the base at distance 1
    surcharge_step: int  # amount added for each step beyond distance 2
    cap: int             # highest price for one cell

    def __post_init__(self) -> None:
        amounts = (self.base, self.discount_at_0, self.discount_at_1,
                   self.surcharge_step, self.cap)
        if any(type(a) is not int or a < 0 for a in amounts):
            raise ValueError("every amount must be a non-negative integer")
        if max(self.discount_at_0, self.discount_at_1) > self.base:
            raise ValueError("a discount cannot exceed the base price")
        if self.cap < self.base:
            raise ValueError("the cap cannot be below the base price")


def _check_city(city: Grid) -> None:
    """Raise ValueError unless the city is a rectangle of known codes."""
    width = len(city[0]) if city else 0
    for row in city:
        if len(row) != width:
            raise ValueError("all rows must have the same length")
        for cell in row:
            # type() is used because False == 0 would otherwise pass as a station.
            if type(cell) is not int or cell not in (STATION, HOME, LAKE):
                raise ValueError(f"unknown cell value: {cell!r}")


def _neighbours(row: int, col: int, rows: int, cols: int) -> Iterator[tuple[int, int]]:
    """Yield the cells that share an edge with (row, col) and lie inside the grid."""
    if row > 0:
        yield row - 1, col
    if row + 1 < rows:
        yield row + 1, col
    if col > 0:
        yield row, col - 1
    if col + 1 < cols:
        yield row, col + 1


def nearest_station_distances(city: Grid) -> Grid:
    """Return a new grid where each reachable home holds its number of steps to a station.

    Stations stay 0, lakes stay -2 and unreachable homes stay -1.
    """
    _check_city(city)
    result = [row[:] for row in city]
    rows, cols = len(city), len(city[0]) if city else 0

    # Every station starts in the queue at distance 0, as if one hidden source
    # were connected to all of them.
    queue = deque((r, c) for r in range(rows) for c in range(cols)
                  if city[r][c] == STATION)
    while queue:
        r, c = queue.popleft()
        for nr, nc in _neighbours(r, c, rows, cols):
            # HOME in the result means "not reached yet", so it is the visited mark.
            # The cell is written when it is queued, so it is queued only once.
            if result[nr][nc] == HOME:
                result[nr][nc] = result[r][c] + 1
                queue.append((nr, nc))
    return result


def full_coverage_time(city: Grid) -> int:
    """Variant 1: Return the first minute when every home is covered, or -1 if one never is."""
    latest = 0
    for row in nearest_station_distances(city):
        for value in row:
            if value == HOME:
                return -1
            latest = max(latest, value)  # a lake is negative, so it never wins
    return latest


def service_cost(distance: int, table: PriceTable) -> int:
    """Follow-up 1: Return the price for one distance."""
    if type(distance) is not int or distance < 0:
        raise ValueError("distance must be a non-negative integer")
    if distance == 0:
        return table.base - table.discount_at_0
    if distance == 1:
        return table.base - table.discount_at_1
    # At distance 2 the surcharge is zero, so the base price needs no branch.
    return min(table.cap, table.base + table.surcharge_step * (distance - 2))


def cost_grid(city: Grid, table: PriceTable) -> list[list[Optional[int]]]:
    """Follow-up 1: Return the price of each cell, with None for lakes and unreachable homes."""
    return [[service_cost(value, table) if value >= 0 else None for value in row]
            for row in nearest_station_distances(city)]


def city_total(city: Grid, table: PriceTable, city_cap: Optional[int] = None) -> int:
    """Follow-up 1: Return the sum of all prices, limited by city_cap when it is given."""
    if city_cap is not None and (type(city_cap) is not int or city_cap < 0):
        raise ValueError("city_cap must be a non-negative integer or None")
    total = sum(price for row in cost_grid(city, table) for price in row
                if price is not None)
    return total if city_cap is None else min(total, city_cap)


def open_station(distances: Grid, row: int, col: int) -> int:
    """Follow-up 2: Return the number of cells that change when (row, col) becomes a station.

    The grid, which came from nearest_station_distances, is updated in place.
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
            old = distances[nr][nc]
            # Continue only through cells that improve. A cell that keeps its old
            # distance cannot pass on anything better than its neighbours have.
            if old == HOME or old > candidate:
                distances[nr][nc] = candidate
                changed += 1
                queue.append((nr, nc))
    return changed

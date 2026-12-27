"""Leave a zone that is visible only through a yes-or-no check on one point."""

from __future__ import annotations

import heapq
import math
from collections import deque
from typing import Callable, Hashable, Iterable, Optional

Point = tuple[float, float]  # (longitude, latitude) in degrees
ZoneCheck = Callable[[Point], bool]
MoveCheck = Callable[[Point, Point], bool]

EARTH_RADIUS_M = 6_371_008.8
GEOHASH_ALPHABET = "0123456789bcdefghjkmnpqrstuvwxyz"

_STRAIGHT = ((0, 1), (1, 0), (0, -1), (-1, 0))  # north, east, south, west
_DIAGONAL = ((1, 1), (1, -1), (-1, -1), (-1, 1))


class SearchLimitReached(Exception):
    """Raised when the answer needs more zone checks than the caller allows."""


# ---------------------------------------------------------------- validation
def _check_point(point: Point) -> None:
    lon, lat = point
    if not (math.isfinite(lon) and math.isfinite(lat)):
        raise ValueError("coordinates must be finite")
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise ValueError("longitude or latitude is out of range")


def _check_limit(max_checks: int) -> None:
    if isinstance(max_checks, bool) or not isinstance(max_checks, int) or max_checks < 1:
        raise ValueError("max_checks must be a whole number of at least 1")


def _wrap(lon: float) -> float:
    """Bring a longitude into [-180, 180) without touching one already there."""
    return lon if -180 <= lon < 180 else (lon + 180) % 360 - 180


class _Checker:
    """Remembers every zone answer and enforces the limit on real calls."""

    def __init__(self, in_zone: ZoneCheck, max_checks: int) -> None:
        self._in_zone = in_zone
        self._left = max_checks
        self._known: dict[Point, bool] = {}

    def inside(self, point: Point) -> bool:
        if point not in self._known:
            if self._left == 0:
                raise SearchLimitReached("the limit on zone checks was reached")
            self._left -= 1
            self._known[point] = bool(self._in_zone(point))
        return self._known[point]


class _Grid:
    """Integer cells (column, row) laid around the start, which is cell (0, 0).

    Integer keys keep float error from making one place look like two.
    """

    def __init__(self, start: Point, step: float, diagonals: bool = False) -> None:
        _check_point(start)
        if not (math.isfinite(step) and 1e-6 <= step <= 90):
            raise ValueError("step must be from 0.000001 to 90")
        self.columns = round(360 / step)
        if abs(self.columns * step - 360) > 1e-7:
            raise ValueError("a whole number of steps must fit in 360 degrees")
        self.start = start
        self.step = step
        self.moves = _STRAIGHT + _DIAGONAL if diagonals else _STRAIGHT

    def cell(self, column: int, row: int) -> Optional[tuple[int, int]]:
        """Return the wrapped cell, or None when the row lies past a pole."""
        lat = round(self.start[1] + row * self.step, 9)
        return (column % self.columns, row) if -90 <= lat <= 90 else None

    def point(self, cell: tuple[int, int]) -> Point:
        if cell == (0, 0):
            return self.start
        column, row = cell
        lon = _wrap(round(_wrap(self.start[0] + column * self.step), 9))
        # Adding 0.0 turns -0.0 into 0.0.
        return (lon + 0.0, round(self.start[1] + row * self.step, 9) + 0.0)

    def neighbors(self, cell: tuple[int, int]) -> Iterable[tuple[int, int]]:
        for d_column, d_row in self.moves:
            following = self.cell(cell[0] + d_column, cell[1] + d_row)
            if following is not None:
                yield following


def _walk_back(parent: dict, cell: Hashable) -> list:
    cells = [cell]
    while parent[cell] is not None:
        cell = parent[cell]
        cells.append(cell)
    return cells[::-1]


def _fewest_moves(start: Hashable, neighbors: Callable, inside: Callable) -> Optional[list]:
    """Breadth-first search that stops at the first outside cell it discovers."""
    if not inside(start):
        return [start]
    parent: dict = {start: None}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        for following in neighbors(cell):
            if following in parent:
                continue
            parent[following] = cell
            # Cells are discovered in order of distance, so the first is nearest.
            if not inside(following):
                return _walk_back(parent, following)
            queue.append(following)
    return None


# ---------------------------------------------------------------- public code
def escape_path(
    start: Point,
    in_zone: ZoneCheck,
    step: float = 0.001,
    max_checks: int = 100_000,
    diagonals: bool = False,
) -> Optional[list[Point]]:
    """Return a path with the fewest moves from start to a point outside.

    Every point before the last is inside. Return None when no reachable point
    is outside. Raise SearchLimitReached when max_checks calls are not enough,
    and ValueError for bad input.
    """
    grid = _Grid(start, step, diagonals)
    _check_limit(max_checks)
    checker = _Checker(in_zone, max_checks)
    cells = _fewest_moves((0, 0), grid.neighbors, lambda c: checker.inside(grid.point(c)))
    return None if cells is None else [grid.point(cell) for cell in cells]


def any_outside_point(
    start: Point,
    in_zone: ZoneCheck,
    step: float = 0.001,
    max_checks: int = 100_000,
) -> Optional[Point]:
    """Return one point outside the zone, which need not be the nearest.

    Return start itself when it is outside, and None when no reachable point is
    outside. Raise SearchLimitReached or ValueError as escape_path does.
    """
    grid = _Grid(start, step)
    _check_limit(max_checks)
    checker = _Checker(in_zone, max_checks)
    if not checker.inside(start):
        return start
    # Jump 1, 2, 4, 8, ... steps along each axis.
    last_row = math.ceil(180 / step)
    distance = 1
    while distance <= max(grid.columns // 2, last_row):
        for d_column, d_row in _STRAIGHT:
            if d_column and distance > grid.columns // 2:
                continue
            cell = grid.cell(d_column * distance, d_row * distance)
            if cell is not None and not checker.inside(grid.point(cell)):
                return grid.point(cell)
        distance *= 2
    # The jumps can miss an odd shape, so finish with the full search.
    cells = _fewest_moves((0, 0), grid.neighbors, lambda c: checker.inside(grid.point(c)))
    return None if cells is None else grid.point(cells[-1])


def _distance_m(a: Point, b: Point) -> float:
    """Return the ground distance in meters between two points on a sphere."""
    lon_a, lat_a, lon_b, lat_b = map(math.radians, (*a, *b))
    h = (
        math.sin((lat_b - lat_a) / 2) ** 2
        + math.cos(lat_a) * math.cos(lat_b) * math.sin((lon_b - lon_a) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(min(1.0, h)))


def shortest_escape_path(
    start: Point,
    in_zone: ZoneCheck,
    step: float = 0.001,
    max_checks: int = 100_000,
    diagonals: bool = True,
    can_move: Optional[MoveCheck] = None,
) -> Optional[list[Point]]:
    """Return a path out of the zone with the smallest total length in meters.

    A move from a to b is allowed only when can_move(a, b) is true, and every
    move is allowed when can_move is None. Return None when no outside point
    can be reached. Raise SearchLimitReached or ValueError as escape_path does.
    """
    grid = _Grid(start, step, diagonals)
    _check_limit(max_checks)
    checker = _Checker(in_zone, max_checks)
    best: dict = {(0, 0): 0.0}
    parent: dict = {(0, 0): None}
    heap = [(0.0, (0, 0))]
    settled = set()
    while heap:
        length, cell = heapq.heappop(heap)
        if cell in settled:
            continue
        settled.add(cell)
        here = grid.point(cell)
        # Only a settled cell has its final length, so the check happens here.
        if not checker.inside(here):
            return [grid.point(c) for c in _walk_back(parent, cell)]
        for following in grid.neighbors(cell):
            if following in settled:
                continue
            there = grid.point(following)
            candidate = length + _distance_m(here, there)
            if candidate >= best.get(following, math.inf):
                continue
            if can_move is not None and not can_move(here, there):
                continue
            best[following] = candidate
            parent[following] = cell
            heapq.heappush(heap, (candidate, following))
    return None


def tighten_exit(
    inside: Point, outside: Point, in_zone: ZoneCheck, tolerance: float = 1e-6
) -> Point:
    """Return an outside point within tolerance degrees of an inside point.

    The result lies on the straight line in degrees between the two arguments,
    taken the short way around in longitude. Both of its coordinates are within
    tolerance of some inside point on that line. Raise ValueError when an
    argument is on the wrong side or when tolerance is below 1e-9.
    """
    _check_point(inside)
    _check_point(outside)
    if not (math.isfinite(tolerance) and tolerance >= 1e-9):
        raise ValueError("tolerance must be at least 1e-9")
    if not in_zone(inside) or in_zone(outside):
        raise ValueError("the first point must be inside and the second outside")
    d_lon = (outside[0] - inside[0] + 180) % 360 - 180
    d_lat = outside[1] - inside[1]
    span = max(abs(d_lon), abs(d_lat))

    def at(share: float) -> Point:
        return (_wrap(inside[0] + share * d_lon), inside[1] + share * d_lat)

    low, high = 0.0, 1.0  # at(low) is inside and at(high) is outside
    result = outside
    while (high - low) * span > tolerance:
        middle = (low + high) / 2
        if in_zone(at(middle)):
            low = middle
        else:
            high, result = middle, at(middle)
    return result


# ---------------------------------------------------------------- geohash
def _geohash_shape(precision: int) -> tuple[int, int]:
    """Return the number of columns and rows of cells at this precision."""
    if isinstance(precision, bool) or not isinstance(precision, int) or not 1 <= precision <= 12:
        raise ValueError("precision must be a whole number from 1 to 12")
    bits = 5 * precision
    return 1 << ((bits + 1) // 2), 1 << (bits // 2)


def _geohash_cell(point: Point, precision: int) -> tuple[int, int]:
    columns, rows = _geohash_shape(precision)
    column = min(columns - 1, int((point[0] + 180) / 360 * columns))
    row = min(rows - 1, int((point[1] + 90) / 180 * rows))
    return column, row


def _geohash_code(cell: tuple[int, int], precision: int) -> str:
    column, row = cell
    bits = 5 * precision
    column_bits, row_bits = (bits + 1) // 2, bits // 2
    value = 0
    for position in range(bits):  # bits alternate, and longitude goes first
        if position % 2 == 0:
            column_bits -= 1
            bit = column >> column_bits & 1
        else:
            row_bits -= 1
            bit = row >> row_bits & 1
        value = value << 1 | bit
    return "".join(
        GEOHASH_ALPHABET[value >> shift & 31] for shift in range(bits - 5, -1, -5)
    )


def escape_geohashes(
    start: Point, in_zone: ZoneCheck, precision: int = 7, max_checks: int = 100_000
) -> Optional[list[str]]:
    """Return the geohash codes of a path out with the fewest cells.

    Consecutive cells share an edge. The first cell is judged by start and each
    other cell by its center. Return None when no reachable cell is outside.
    Raise SearchLimitReached or ValueError as escape_path does.
    """
    _check_point(start)
    _check_limit(max_checks)
    columns, rows = _geohash_shape(precision)
    first = _geohash_cell(start, precision)
    checker = _Checker(in_zone, max_checks)

    def center(cell: tuple[int, int]) -> Point:
        if cell == first:
            return start
        return ((cell[0] + 0.5) * 360 / columns - 180, (cell[1] + 0.5) * 180 / rows - 90)

    def neighbors(cell: tuple[int, int]) -> Iterable[tuple[int, int]]:
        for d_column, d_row in _STRAIGHT:
            if 0 <= cell[1] + d_row < rows:
                yield (cell[0] + d_column) % columns, cell[1] + d_row

    cells = _fewest_moves(first, neighbors, lambda c: checker.inside(center(c)))
    return None if cells is None else [_geohash_code(cell, precision) for cell in cells]

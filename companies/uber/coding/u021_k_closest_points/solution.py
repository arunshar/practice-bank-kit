"""u021: K closest points to a target."""

from __future__ import annotations

import heapq
import math
import random
from typing import Callable, Iterable, MutableSequence

Point = tuple[int, int]


def _is_int(value: object) -> bool:
    """True for a real integer. bool is a subclass of int, so exclude it."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_point(point: object) -> None:
    if (
        not isinstance(point, (tuple, list))
        or len(point) != 2
        or not _is_int(point[0])
        or not _is_int(point[1])
    ):
        raise ValueError(f"a point must be a pair of integers, got {point!r}")


def _check_k(k: object) -> None:
    if not _is_int(k) or k < 1:
        raise ValueError(f"k must be a positive integer, got {k!r}")


def _squared_distance(point: Point, target: Point) -> int:
    dx = point[0] - target[0]
    dy = point[1] - target[1]
    return dx * dx + dy * dy


# ---------------------------------------------------------------- base problem


def k_closest(points: Iterable[Point], k: int, target: Point = (0, 0)) -> list[Point]:
    """Return k points with the smallest Euclidean distance to target, in any order.

    Equal points count separately, and points is not changed.
    Raise ValueError for bad coordinates or a k outside 1..number of points.
    """
    _check_k(k)
    _check_point(target)
    # heapq is a min-heap, so negated distances put the farthest kept point at the root.
    kept: list[tuple[int, int, int]] = []
    for point in points:
        _check_point(point)
        x, y = point
        distance = _squared_distance(point, target)
        if len(kept) < k:
            heapq.heappush(kept, (-distance, x, y))
        elif distance < -kept[0][0]:
            heapq.heapreplace(kept, (-distance, x, y))
    if len(kept) < k:
        raise ValueError(f"k = {k} but there are only {len(kept)} points")
    return [(x, y) for _, x, y in kept]


def _parse_int(token: str) -> int:
    # int() alone would also accept "1_0" and non-ASCII digits.
    digits = token[1:] if token.startswith("-") else token
    if not digits or any(ch not in "0123456789" for ch in digits):
        raise ValueError(f"not a decimal integer: {token!r}")
    return int(token)


def solve(text: str) -> str:
    """Return k lines "x y" for an input of "n k x0 y0" followed by n lines "x y".

    Raise ValueError when a value is not an integer or the count does not match n.
    """
    values = [_parse_int(token) for token in text.split()]
    if len(values) < 4:
        raise ValueError("the first line must hold n, k, x0 and y0")
    n, k, x0, y0 = values[:4]
    if n < 1 or len(values) != 4 + 2 * n:
        raise ValueError(f"expected {n} points after the first line")
    points = list(zip(values[4::2], values[5::2]))
    return "\n".join(f"{x} {y}" for x, y in k_closest(points, k, (x0, y0)))


# ------------------------------------------------- variant 1: the second method


def _split(
    points: MutableSequence[Point], left: int, right: int, pivot_distance: int, target: Point
) -> tuple[int, int]:
    # Layout of points[left:right] during the scan:
    # [ closer | equal | not seen yet | farther ]
    #          ^equal_start  ^scan     ^farther_start
    equal_start, scan, farther_start = left, left, right
    while scan < farther_start:
        distance = _squared_distance(points[scan], target)
        if distance < pivot_distance:
            points[scan], points[equal_start] = points[equal_start], points[scan]
            equal_start += 1
            scan += 1
        elif distance > pivot_distance:
            farther_start -= 1
            # The point that arrives here has not been seen, so scan stays put.
            points[scan], points[farther_start] = points[farther_start], points[scan]
        else:
            scan += 1
    return equal_start, farther_start


def split_by_distance(
    points: MutableSequence[Point],
    left: int,
    right: int,
    pivot_distance: int,
    target: Point = (0, 0),
) -> tuple[int, int]:
    """Rearrange points[left:right] into closer, equal and farther blocks.

    The blocks compare the squared distance to target with pivot_distance.
    Return (start, end) of the equal block, with end excluded. The rest of points
    is not changed. Raise ValueError for bad indices or bad coordinates.
    """
    _check_point(target)
    if not _is_int(pivot_distance):
        raise ValueError("pivot_distance must be an integer")
    if not _is_int(left) or not _is_int(right) or not 0 <= left <= right <= len(points):
        raise ValueError(f"bad range: left = {left!r}, right = {right!r}")
    for index in range(left, right):
        _check_point(points[index])
    return _split(points, left, right, pivot_distance, target)


def move_k_closest_to_front(
    points: MutableSequence[Point], k: int, target: Point = (0, 0)
) -> None:
    """Reorder points so that points[:k] holds k points closest to target.

    The order inside both parts is free. Raise ValueError in the same cases as
    k_closest, and leave points unchanged in that case.
    """
    _check_k(k)
    _check_point(target)
    if k > len(points):
        raise ValueError(f"k = {k} but there are only {len(points)} points")
    for point in points:
        _check_point(point)

    # Invariant: everything before left is strictly closer than the window
    # points[left:right], and everything from right on is strictly farther.
    left, right = 0, len(points)
    while left < k < right:
        pivot = points[random.randrange(left, right)]
        equal_start, farther_start = _split(
            points, left, right, _squared_distance(pivot, target), target
        )
        if k <= equal_start:
            right = equal_start
        elif k >= farther_start:
            left = farther_start
        else:
            return  # The cut falls inside the equal block, so any choice is valid.


# ------------------------------------------------------ variant 2: moving points


class MovingPoints:
    """A set of points with ids that move, with nearest-point queries.

    spacing is a positive integer length. It may change the speed, never the answers.
    """

    def __init__(self, spacing: int) -> None:
        if not _is_int(spacing) or spacing < 1:
            raise ValueError(f"spacing must be a positive integer, got {spacing!r}")
        self._spacing = spacing
        self._position: dict[int, Point] = {}
        # Each occupied square cell maps to the ids inside it. Empty cells are deleted.
        self._cells: dict[tuple[int, int], set[int]] = {}

    def __len__(self) -> int:
        """Return the number of points."""
        return len(self._position)

    def _cell_of(self, point: Point) -> tuple[int, int]:
        # Floor division also rounds down for negative coordinates, as needed.
        return point[0] // self._spacing, point[1] // self._spacing

    def _leave_cell(self, point_id: int, cell: tuple[int, int]) -> None:
        members = self._cells[cell]
        members.remove(point_id)
        if not members:
            del self._cells[cell]

    def update(self, point_id: int, x: int, y: int) -> None:
        """Add the point, or move it when the id is already known.

        Raise ValueError for a negative or non-integer id, or bad coordinates.
        """
        if not _is_int(point_id) or point_id < 0:
            raise ValueError(f"an id must be an integer of at least 0, got {point_id!r}")
        point = (x, y)
        _check_point(point)
        new_cell = self._cell_of(point)
        old_point = self._position.get(point_id)
        self._position[point_id] = point
        if old_point is not None:
            old_cell = self._cell_of(old_point)
            if old_cell == new_cell:
                return  # Most small moves end here.
            self._leave_cell(point_id, old_cell)
        self._cells.setdefault(new_cell, set()).add(point_id)

    def remove(self, point_id: int) -> None:
        """Remove the point. Raise ValueError when the id is unknown."""
        if not _is_int(point_id) or point_id not in self._position:
            raise ValueError(f"unknown id {point_id!r}")
        self._leave_cell(point_id, self._cell_of(self._position.pop(point_id)))

    def k_nearest(self, target: Point, k: int) -> list[int]:
        """Return the ids of the k points nearest to target, nearest first.

        The smaller id comes first on a tie. Return all ids when fewer than k exist.
        Raise ValueError for a k below 1 or a bad target.
        """
        _check_k(k)
        _check_point(target)
        kept: list[tuple[int, int]] = []  # (-distance, -id), worst kept point at the root
        seen = 0

        def offer(ids: set[int]) -> None:
            for point_id in ids:
                entry = (-_squared_distance(self._position[point_id], target), -point_id)
                if len(kept) < k:
                    heapq.heappush(kept, entry)
                elif entry > kept[0]:
                    heapq.heapreplace(kept, entry)

        size = self._spacing
        column, row = self._cell_of(target)
        ring = 0
        while seen < len(self._position):
            if (2 * ring + 1) ** 2 > len(self._cells):
                # The square now has more cells than are occupied. Reading each
                # remaining occupied cell once is cheaper than growing further.
                for (cx, cy), ids in self._cells.items():
                    if max(abs(cx - column), abs(cy - row)) >= ring:
                        offer(ids)
                break
            for cell in _ring_cells(column, row, ring):
                ids = self._cells.get(cell)
                if ids:
                    offer(ids)
                    seen += len(ids)
            # Every unseen point lies outside the scanned square, so it is at least
            # this far away along one axis (coordinates are integers).
            gap = min(
                (column + ring + 1) * size - target[0],
                target[0] - (column - ring) * size + 1,
                (row + ring + 1) * size - target[1],
                target[1] - (row - ring) * size + 1,
            )
            # The test is strict because an unseen point at an equal distance
            # could still win on its smaller id.
            if len(kept) == k and -kept[0][0] < gap * gap:
                break
            ring += 1
        return [-negative_id for _, negative_id in sorted(kept, reverse=True)]


def _ring_cells(column: int, row: int, ring: int) -> Iterable[tuple[int, int]]:
    """Yield the cells whose larger axis offset from (column, row) equals ring."""
    if ring == 0:
        yield column, row
        return
    for cx in range(column - ring, column + ring + 1):
        yield cx, row - ring
        yield cx, row + ring
    for cy in range(row - ring + 1, row + ring):
        yield column - ring, cy
        yield column + ring, cy


# ------------------------------------------------------ variant 3: road distance


def k_closest_by_road(
    points: Iterable[Point],
    k: int,
    target: Point,
    road_distance: Callable[[Point, Point], float],
) -> list[Point]:
    """Return the k points with the smallest road distance to target, nearest first.

    road_distance(target, point) is slow, never below the straight-line distance, and
    math.inf when no road exists. Points without a road are left out.
    Raise ValueError for bad coordinates, a bad k, or an invalid road distance.
    """
    _check_k(k)
    _check_point(target)
    waiting: list[tuple[int, int, int]] = []
    for point in points:
        _check_point(point)
        waiting.append((_squared_distance(point, target), point[0], point[1]))
    if k > len(waiting):
        raise ValueError(f"k = {k} but there are only {len(waiting)} points")

    # A heap gives the points in straight-line order without a full sort.
    heapq.heapify(waiting)
    kept: list[tuple[float, int, int]] = []  # (-road, x, y), farthest kept at the root
    while waiting:
        lower_squared, x, y = heapq.heappop(waiting)
        if len(kept) == k and lower_squared >= kept[0][0] * kept[0][0]:
            break  # No later point can have a shorter road than the kept ones.
        road = road_distance(target, (x, y))
        # The small margin accepts float rounding on a perfectly straight road.
        if not road >= 0 or road * road < lower_squared * (1 - 1e-9):
            raise ValueError(f"road distance {road!r} is below the straight line")
        if road == math.inf:
            continue
        if len(kept) < k:
            heapq.heappush(kept, (-road, x, y))
        elif road < -kept[0][0]:
            heapq.heapreplace(kept, (-road, x, y))
    return [(x, y) for _, x, y in sorted(kept, key=lambda entry: -entry[0])]

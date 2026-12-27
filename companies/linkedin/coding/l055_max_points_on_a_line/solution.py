"""l055: most points on one straight line."""

from collections import Counter
from math import gcd
from typing import Dict, List, Sequence, Set, Tuple

Point = Tuple[int, int]


def _check_point(point: Sequence[int]) -> Point:
    """Return the point as a tuple, or raise ValueError when it is malformed."""
    if not isinstance(point, (tuple, list)) or len(point) != 2:
        raise ValueError("a point must be a tuple or list of two integers")
    for value in point:
        # bool is a subclass of int, so it needs its own check.
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("coordinates must be integers")
    return (point[0], point[1])


def _check_distinct(points: Sequence[Sequence[int]]) -> List[Point]:
    """Validate every point and reject repeats."""
    checked = [_check_point(p) for p in points]
    if len(set(checked)) != len(checked):
        raise ValueError("points must be different from each other")
    return checked


def _direction(start: Point, end: Point) -> Point:
    """Return one exact label for the direction of the line through two points.

    The step is divided by its gcd. Its sign is then fixed so that dx > 0, or
    dx == 0 and dy > 0. Opposite steps therefore get the same label. The two
    points must differ, or the gcd would be 0.
    """
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    divisor = gcd(dx, dy)  # math.gcd is never negative
    if dx < 0 or (dx == 0 and dy < 0):
        divisor = -divisor
    return (dx // divisor, dy // divisor)


def _heaviest_line(points: List[Point], weights: List[int]) -> int:
    """Return the largest total weight on one line. Points must be distinct."""
    best = 0
    remaining = sum(weights)  # weight of the anchor and all later points
    for i, anchor in enumerate(points):
        # Lines that use an earlier point were counted at that earlier anchor.
        if best >= remaining:
            break
        weight_by_direction: Dict[Point, int] = {}
        heaviest = 0
        for j in range(i + 1, len(points)):
            key = _direction(anchor, points[j])
            total = weight_by_direction.get(key, 0) + weights[j]
            weight_by_direction[key] = total
            heaviest = max(heaviest, total)
        best = max(best, weights[i] + heaviest)
        remaining -= weights[i]
    return best


def max_points_on_line(points: Sequence[Sequence[int]]) -> int:
    """Return the largest number of the given points on one straight line.

    Raise ValueError for a malformed point or a repeated point.
    """
    distinct = _check_distinct(points)
    return _heaviest_line(distinct, [1] * len(distinct))


def max_points_with_repeats(points: Sequence[Sequence[int]]) -> int:
    """Return the same count when points may repeat and every copy counts.

    Raise ValueError for a malformed point.
    """
    copies = Counter(_check_point(p) for p in points)
    return _heaviest_line(list(copies.keys()), list(copies.values()))


def indices_on_best_line(points: Sequence[Sequence[int]]) -> List[int]:
    """Return the ascending 0-based indices of the points on a best line.

    When several lines tie, return the index list that is first in dictionary
    order. Raise ValueError for a malformed point or a repeated point.
    """
    distinct = _check_distinct(points)
    count = len(distinct)
    best: List[int] = []
    for i, anchor in enumerate(distinct):
        if len(best) >= count - i:
            break
        members: Dict[Point, List[int]] = {}
        for j in range(i + 1, count):
            members.setdefault(_direction(anchor, distinct[j]), []).append(j)
        # A dict keeps insertion order, so groups come ordered by first index.
        # The strict comparison keeps the earliest group among equal sizes.
        largest: List[int] = []
        for group in members.values():
            if len(group) > len(largest):
                largest = group
        if 1 + len(largest) > len(best):
            best = [i] + largest
    return best


class LineTracker:
    """Hold points that arrive one at a time and report the current answer."""

    def __init__(self) -> None:
        self._points: List[Point] = []
        self._seen: Set[Point] = set()
        self._best = 0

    def add(self, point: Sequence[int]) -> None:
        """Add one point.

        Raise ValueError, and change nothing, for a malformed or repeated point.
        """
        new = _check_point(point)
        if new in self._seen:
            raise ValueError("points must be different from each other")
        # Only lines through the new point can gain a point.
        counts = Counter(_direction(new, old) for old in self._points)
        self._best = max(self._best, 1 + max(counts.values(), default=0))
        self._points.append(new)
        self._seen.add(new)

    def best(self) -> int:
        """Return the largest number of added points on one line, or 0."""
        return self._best

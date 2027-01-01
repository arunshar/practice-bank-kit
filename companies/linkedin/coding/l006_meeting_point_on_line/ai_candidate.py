"""Meeting points on a number line.

Covers the single meeting point (absolute and squared distance), the k-point
variants, the two-dimensional versions, and a tracker that keeps the answer up to
date for a stream. All results on the line are exact: integers where possible,
Fractions otherwise.
"""
from __future__ import annotations

import heapq
import math
from fractions import Fraction
from typing import Callable, Sequence

Number = int | Fraction


def _check_int(value: object, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _check_positions(positions: Sequence[int]) -> None:
    if len(positions) == 0:
        raise ValueError("positions must not be empty")
    for value in positions:
        _check_int(value, "position")


def _check_k(k: int) -> None:
    _check_int(k, "k")
    if k < 1:
        raise ValueError("k must be at least 1")


def _select(values: Sequence[int], rank: int) -> int:
    """Return the element of the given 0-based rank with quickselect in O(n) time."""
    pool = list(values)
    while True:
        pivot = pool[len(pool) // 2]
        smaller = [v for v in pool if v < pivot]
        same = sum(1 for v in pool if v == pivot)
        if rank < len(smaller):
            pool = smaller
        elif rank < len(smaller) + same:
            return pivot
        else:
            rank -= len(smaller) + same
            pool = [v for v in pool if v > pivot]


def total_distance(positions: Sequence[int], point: Number) -> Number:
    """Return the sum of |x - point| over all positions."""
    _check_positions(positions)
    if isinstance(point, bool) or not isinstance(point, (int, Fraction)):
        raise ValueError(f"point must be an integer or a Fraction, got {point!r}")
    return sum(abs(x - point) for x in positions)


def best_meeting_point(positions: Sequence[int]) -> tuple[int, int]:
    """Return (point, total), where point is the lower median of the positions."""
    _check_positions(positions)
    point = _select(positions, (len(positions) - 1) // 2)
    return point, sum(abs(x - point) for x in positions)


def optimal_interval(positions: Sequence[int]) -> tuple[int, int]:
    """Return (lowest, highest), the two ends of the range of optimal points."""
    _check_positions(positions)
    n = len(positions)
    return _select(positions, (n - 1) // 2), _select(positions, n // 2)


def best_squared_point(positions: Sequence[int]) -> tuple[Fraction, Fraction]:
    """Return (point, total) for squared distance. The best point is the mean."""
    _check_positions(positions)
    n = len(positions)
    linear = sum(positions)
    square = sum(x * x for x in positions)
    return Fraction(linear, n), square - Fraction(linear * linear, n)


def _best_partition(
    n: int, k: int, cost: Callable[[int, int], Number]
) -> tuple[Number, list[tuple[int, int]]]:
    """Split 0..n-1 into at most k consecutive groups with the smallest total cost.

    cost(a, b) is the cost of the group a..b-1. The best cut is monotone in the
    prefix length, so each layer is filled with divide and conquer.
    """
    best: list[Number] = [0] + [cost(0, i) for i in range(1, n + 1)]
    layers: list[list[int]] = [[0] * (n + 1)]

    for _ in range(1, min(k, n)):
        current: list[Number] = [0] * (n + 1)
        cut = [0] * (n + 1)

        def fill(lo: int, hi: int, cut_lo: int, cut_hi: int) -> None:
            """Fill prefixes lo..hi, whose best cuts lie in cut_lo..cut_hi."""
            if lo > hi:
                return
            mid = (lo + hi) // 2
            where = cut_lo
            value = best[cut_lo] + cost(cut_lo, mid)
            for t in range(cut_lo + 1, min(cut_hi, mid)):
                candidate = best[t] + cost(t, mid)
                if candidate < value:
                    value, where = candidate, t
            current[mid], cut[mid] = value, where
            fill(lo, mid - 1, cut_lo, where)
            fill(mid + 1, hi, where, cut_hi)

        fill(1, n, 0, n - 1)
        best = current
        layers.append(cut)

    groups: list[tuple[int, int]] = []
    end = n
    for cut in reversed(layers):
        if end == 0:
            break
        groups.append((cut[end], end))
        end = cut[end]
    groups.reverse()
    return best[n], groups


def place_k_routers_squared(houses: Sequence[int], k: int) -> tuple[int, list[int]]:
    """Return (total, routers) for at most k integer routers with the smallest sum of squared gaps."""
    _check_positions(houses)
    _check_k(k)
    xs = sorted(houses)
    linear, square = [0], [0]
    for x in xs:
        linear.append(linear[-1] + x)
        square.append(square[-1] + x * x)

    def nearest_to_mean(a: int, b: int) -> int:
        size, total = b - a, linear[b] - linear[a]
        spot = total // size
        # A mean halfway between two integers costs the same at both, so keep the smaller one.
        return spot + 1 if 2 * (total - spot * size) > size else spot

    def cost(a: int, b: int) -> int:
        spot = nearest_to_mean(a, b)
        # This is the sum of (x - spot) ** 2 after the square is expanded.
        return square[b] - square[a] - 2 * spot * (linear[b] - linear[a]) + (b - a) * spot * spot

    total, groups = _best_partition(len(xs), k, cost)
    return total, sorted({nearest_to_mean(a, b) for a, b in groups})


def place_k_points_squared(positions: Sequence[int], k: int) -> tuple[Fraction, list[Fraction]]:
    """Return (total, points) for at most k points under squared distance."""
    _check_positions(positions)
    _check_k(k)
    xs = sorted(positions)
    linear, square = [0], [0]
    for x in xs:
        linear.append(linear[-1] + x)
        square.append(square[-1] + x * x)

    def cost(a: int, b: int) -> Fraction:
        s = linear[b] - linear[a]
        return square[b] - square[a] - Fraction(s * s, b - a)

    total, groups = _best_partition(len(xs), k, cost)
    points = {Fraction(linear[b] - linear[a], b - a) for a, b in groups}
    return Fraction(total), sorted(points)


def place_k_points_absolute(positions: Sequence[int], k: int) -> tuple[int, list[int]]:
    """Return (total, points) for at most k points under absolute distance."""
    _check_positions(positions)
    _check_k(k)
    xs = sorted(positions)
    prefix = [0]
    for x in xs:
        prefix.append(prefix[-1] + x)

    def cost(a: int, b: int) -> int:
        half = (b - a) // 2
        return (prefix[b] - prefix[b - half]) - (prefix[a + half] - prefix[a])

    total, groups = _best_partition(len(xs), k, cost)
    return total, sorted({xs[(a + b - 1) // 2] for a, b in groups})


def _check_plane_points(points: Sequence[tuple[int, int]]) -> None:
    if len(points) == 0:
        raise ValueError("points must not be empty")
    for point in points:
        if not isinstance(point, (tuple, list)) or len(point) != 2:
            raise ValueError(f"a point must be a pair, got {point!r}")
        for value in point:
            _check_int(value, "coordinate")


def best_grid_point(points: Sequence[tuple[int, int]]) -> tuple[tuple[int, int], int]:
    """Return ((x, y), total) for the smallest point with the minimum sum of |dx| + |dy|."""
    _check_plane_points(points)
    x, across = best_meeting_point([px for px, _ in points])
    y, along = best_meeting_point([py for _, py in points])
    return (x, y), across + along


def best_straight_line_point(points: Sequence[tuple[int, int]],
                             rounds: int = 2000) -> tuple[tuple[float, float], float]:
    """Return ((x, y), total), where the sum of straight-line distances is close to the minimum."""
    _check_plane_points(points)
    _check_int(rounds, "rounds")
    if rounds < 1:
        raise ValueError("rounds must be at least 1")

    def total_at(x: float, y: float) -> float:
        return sum(math.hypot(px - x, py - y) for px, py in points)

    # Start at the best given point. Every later point has a smaller total, so it can
    # never land on a given point again, and no later division is by zero.
    x, y = min(points, key=lambda p: total_at(*p))
    for _ in range(rounds):
        here = 0
        weight = pull_x = pull_y = 0.0
        for px, py in points:
            gap = math.hypot(px - x, py - y)
            if gap == 0:
                here += 1
            else:
                weight += 1 / gap
                pull_x += (px - x) / gap
                pull_y += (py - y) / gap
        pull = math.hypot(pull_x, pull_y)
        # The people standing here hold the point in place when they outnumber the pull.
        if pull <= here + 1e-12:
            break
        step = (1 - here / pull) / weight
        next_x, next_y = x + step * pull_x, y + step * pull_y
        if (next_x, next_y) == (x, y):
            break
        x, y = next_x, next_y
    return (float(x), float(y)), total_at(x, y)


class MeetingPointTracker:
    """Tracks the best meeting point of a stream with two balanced heaps."""

    def __init__(self) -> None:
        self._low: list[int] = []   # max-heap of the smaller half, stored negated
        self._high: list[int] = []  # min-heap of the larger half
        self._low_sum = 0
        self._high_sum = 0

    def add(self, position: int) -> None:
        """Add one position in O(log n) time."""
        _check_int(position, "position")
        if self._high and position < self._high[0]:
            heapq.heappush(self._low, -position)
            self._low_sum += position
        else:
            heapq.heappush(self._high, position)
            self._high_sum += position

        # The larger half holds the same number of positions or one more.
        if len(self._low) > len(self._high):
            moved = -heapq.heappop(self._low)
            heapq.heappush(self._high, moved)
            self._low_sum -= moved
            self._high_sum += moved
        elif len(self._high) > len(self._low) + 1:
            moved = heapq.heappop(self._high)
            heapq.heappush(self._low, -moved)
            self._high_sum -= moved
            self._low_sum += moved

    def best(self) -> tuple[int, int]:
        """Return (point, total) for the positions seen so far in O(1) time."""
        if not self._high:
            raise ValueError("no positions yet")
        point = self._high[0]
        left = point * len(self._low) - self._low_sum
        right = self._high_sum - point * len(self._high)
        return point, left + right


if __name__ == "__main__":
    print(best_meeting_point([10, 1, 4, 7]))
    print(place_k_points_squared([1, 2, 9, 11], 2))

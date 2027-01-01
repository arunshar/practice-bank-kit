"""l006: meeting point on a line with the smallest total distance."""
from __future__ import annotations

import heapq
import math
import random
from fractions import Fraction
from typing import Callable, Sequence

Number = int | Fraction


# ---------- input checks ----------

def _check_int(value: object, name: str) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _check_positions(positions: Sequence[int]) -> None:
    if len(positions) == 0:
        raise ValueError("positions must not be empty")
    for value in positions:
        _check_int(value, "position")


# ---------- base problem ----------

def _kth_smallest(values: Sequence[int], k: int) -> int:
    """Quickselect with a three-way split. k is 0-based. Expected O(n) time."""
    pool = list(values)
    while True:
        pivot = random.choice(pool)
        below = [v for v in pool if v < pivot]
        equal = sum(1 for v in pool if v == pivot)
        if k < len(below):
            pool = below
        elif k < len(below) + equal:
            return pivot
        else:
            k -= len(below) + equal
            pool = [v for v in pool if v > pivot]


def total_distance(positions: Sequence[int], point: Number) -> Number:
    """Return the sum of |x - point| over all positions."""
    _check_positions(positions)
    if isinstance(point, bool) or not isinstance(point, (int, Fraction)):
        raise ValueError(f"point must be an integer or a Fraction, got {point!r}")
    return sum(abs(x - point) for x in positions)


def best_meeting_point(positions: Sequence[int]) -> tuple[int, int]:
    """Return (point, total) for the smallest point that minimizes the sum of |x - point|."""
    _check_positions(positions)
    # The lower median is the smallest minimizer.
    point = _kth_smallest(positions, (len(positions) - 1) // 2)
    return point, sum(abs(x - point) for x in positions)


def optimal_interval(positions: Sequence[int]) -> tuple[int, int]:
    """Return (lowest, highest), the smallest and largest real points with the minimum total."""
    _check_positions(positions)
    n = len(positions)
    return _kth_smallest(positions, (n - 1) // 2), _kth_smallest(positions, n // 2)


# ---------- variant 2: one point, squared distance ----------

def best_squared_point(positions: Sequence[int]) -> tuple[Fraction, Fraction]:
    """Return (point, total) for the real point that minimizes the sum of (x - point) ** 2."""
    _check_positions(positions)
    n = len(positions)
    s1 = sum(positions)
    s2 = sum(x * x for x in positions)
    return Fraction(s1, n), s2 - Fraction(s1 * s1, n)


# ---------- variants 1, 3 and 4: k points ----------

def _best_partition(n: int, k: int,
                    cost: Callable[[int, int], Number]) -> tuple[Number, list[tuple[int, int]]]:
    """Split indices 0..n-1 into at most k consecutive groups of minimum total cost.

    cost(a, b) prices the half-open group a..b-1. The leftmost best cut must not move
    left as the prefix grows, which holds for the three costs used below (see solution.md).
    Divide and conquer then fills each layer with O(n log n) cost calls.
    """
    # best[i] is the minimum cost of the first i people with the groups allowed so far.
    best: list[Number] = [0] + [cost(0, i) for i in range(1, n + 1)]
    cuts: list[list[int]] = [[0] * (n + 1)]  # cuts[layer][i] is where the last group starts

    for _ in range(1, min(k, n)):
        new_best: list[Number] = [0] * (n + 1)
        cut = [0] * (n + 1)
        # Each task fills prefixes lo..hi, whose best cuts lie in cut_lo..cut_hi.
        tasks = [(1, n, 0, n - 1)]
        while tasks:
            lo, hi, cut_lo, cut_hi = tasks.pop()
            if lo > hi:
                continue
            mid = (lo + hi) // 2
            value, where = min((best[t] + cost(t, mid), t)
                               for t in range(cut_lo, min(cut_hi, mid - 1) + 1))
            new_best[mid], cut[mid] = value, where
            tasks.append((lo, mid - 1, cut_lo, where))
            tasks.append((mid + 1, hi, where, cut_hi))
        best = new_best
        cuts.append(cut)

    # Follow the stored cuts from the full list back to the start.
    groups = []
    end = n
    for cut in reversed(cuts):
        if end == 0:
            break
        groups.append((cut[end], end))
        end = cut[end]
    return best[n], groups[::-1]


def _check_k(k: int) -> None:
    _check_int(k, "k")
    if k < 1:
        raise ValueError("k must be at least 1")


def place_k_routers_squared(houses: Sequence[int], k: int) -> tuple[int, list[int]]:
    """Return (total, routers) for at most k integer routers with the smallest sum of squared gaps."""
    _check_positions(houses)
    _check_k(k)
    xs = sorted(houses)
    s1, s2 = [0], [0]
    for x in xs:
        s1.append(s1[-1] + x)
        s2.append(s2[-1] + x * x)

    def nearest_to_mean(a: int, b: int) -> int:
        size, linear = b - a, s1[b] - s1[a]
        spot = linear // size
        # A mean halfway between two integers costs the same at both, so keep the smaller one.
        return spot + 1 if 2 * (linear - spot * size) > size else spot

    def cost(a: int, b: int) -> int:
        spot = nearest_to_mean(a, b)
        # This is the sum of (x - spot) ** 2 after the square is expanded.
        return s2[b] - s2[a] - 2 * spot * (s1[b] - s1[a]) + (b - a) * spot * spot

    total, groups = _best_partition(len(xs), k, cost)
    return total, sorted({nearest_to_mean(a, b) for a, b in groups})


def place_k_points_squared(positions: Sequence[int], k: int) -> tuple[Fraction, list[Fraction]]:
    """Return (total, points) for at most k points with the smallest sum of squared gaps."""
    _check_positions(positions)
    _check_k(k)
    xs = sorted(positions)
    s1, s2 = [0], [0]
    for x in xs:
        s1.append(s1[-1] + x)
        s2.append(s2[-1] + x * x)

    def cost(a: int, b: int) -> Fraction:
        linear = s1[b] - s1[a]
        return s2[b] - s2[a] - Fraction(linear * linear, b - a)

    total, groups = _best_partition(len(xs), k, cost)
    # The mean is the best point of a group. The set removes a repeated point.
    points = sorted({Fraction(s1[b] - s1[a], b - a) for a, b in groups})
    return Fraction(total), points


def place_k_points_absolute(positions: Sequence[int], k: int) -> tuple[int, list[int]]:
    """Return (total, points) for at most k points with the smallest sum of |x - nearest point|."""
    _check_positions(positions)
    _check_k(k)
    xs = sorted(positions)
    s1 = [0]
    for x in xs:
        s1.append(s1[-1] + x)

    def cost(a: int, b: int) -> int:
        half = (b - a) // 2
        # The largest half minus the smallest half. An odd middle element cancels out.
        return (s1[b] - s1[b - half]) - (s1[a + half] - s1[a])

    total, groups = _best_partition(len(xs), k, cost)
    return total, sorted({xs[(a + b - 1) // 2] for a, b in groups})


# ---------- follow-up: two dimensions ----------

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


# ---------- follow-up: stream ----------

class MeetingPointTracker:
    """Keeps the best meeting point while positions arrive one by one."""

    def __init__(self) -> None:
        self._low: list[int] = []   # negated values: the smaller half, largest on top
        self._high: list[int] = []  # the larger half, smallest on top
        self._low_sum = 0
        self._high_sum = 0

    def add(self, position: int) -> None:
        """Record one more position."""
        _check_int(position, "position")
        if not self._low or position <= -self._low[0]:
            heapq.heappush(self._low, -position)
            self._low_sum += position
        else:
            heapq.heappush(self._high, position)
            self._high_sum += position
        # Keep len(low) equal to len(high) or one larger, so low's top is the lower median.
        if len(self._low) > len(self._high) + 1:
            moved = -heapq.heappop(self._low)
            heapq.heappush(self._high, moved)
            self._low_sum -= moved
            self._high_sum += moved
        elif len(self._high) > len(self._low):
            moved = heapq.heappop(self._high)
            heapq.heappush(self._low, -moved)
            self._high_sum -= moved
            self._low_sum += moved

    def best(self) -> tuple[int, int]:
        """Return (point, total) for the smallest best point so far."""
        if not self._low:
            raise ValueError("no positions yet")
        point = -self._low[0]
        total = (point * len(self._low) - self._low_sum) + (self._high_sum - point * len(self._high))
        return point, total


if __name__ == "__main__":
    print(best_meeting_point([10, 1, 4, 7]))
    print(place_k_routers_squared([1, 2, 9, 12], 2))

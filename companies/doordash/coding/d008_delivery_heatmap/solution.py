"""d008: Restaurant delivery heatmap. Reference solution, standard library only."""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from math import isqrt

Restaurant = tuple[int, int, int, int]  # (row i, column j, range r, expected deliveries d)
Grid = list[list[int]]


def _check_size(n: int) -> None:
    if type(n) is not int or n < 0:
        raise ValueError(f"grid size must be a non-negative integer, got {n!r}")


def _check_cell(n: int, i: int, j: int) -> None:
    # A negative index would silently read from the end of a Python list.
    if type(i) is not int or type(j) is not int or not (0 <= i < n and 0 <= j < n):
        raise ValueError(f"cell ({i!r}, {j!r}) is outside the {n} by {n} grid")


def _check_restaurant(n: int, restaurant: Sequence[int]) -> Restaurant:
    if not isinstance(restaurant, (tuple, list)) or len(restaurant) != 4:
        raise ValueError(f"expected (i, j, r, d), got {restaurant!r}")
    i, j, r, d = restaurant
    _check_cell(n, i, j)
    if type(r) is not int or r < 0:
        raise ValueError(f"range must be a non-negative integer, got {r!r}")
    if type(d) is not int or d < 0:
        raise ValueError(f"deliveries must be a non-negative integer, got {d!r}")
    return i, j, r, d


def _mark_square(marks: Grid, size: int, i: int, j: int, r: int, d: int) -> None:
    """Mark the four corners of a clipped square. marks has size + 1 rows and columns."""
    top, bottom = max(0, i - r), min(size - 1, i + r)
    left, right = max(0, j - r), min(size - 1, j + r)
    marks[top][left] += d
    marks[top][right + 1] -= d
    marks[bottom + 1][left] -= d
    marks[bottom + 1][right + 1] += d


def _running_sum(marks: Grid, size: int) -> Grid:
    """Turn corner marks into cell totals with one 2D running sum."""
    totals: Grid = []
    above = [0] * size
    for x in range(size):
        row_sum = 0
        current = []
        for y in range(size):
            row_sum += marks[x][y]              # marks in this row, up to column y
            current.append(above[y] + row_sum)  # plus every mark in the rows above
        totals.append(current)
        above = current
    return totals


def delivery_heatmap(n: int, restaurants: Iterable[Restaurant]) -> Grid:
    """Return the n by n grid of delivery totals when each range is a square.

    Cell (x, y) is covered when max(|x - i|, |y - j|) <= r.
    """
    _check_size(n)
    marks = [[0] * (n + 1) for _ in range(n + 1)]
    for restaurant in restaurants:
        i, j, r, d = _check_restaurant(n, restaurant)
        _mark_square(marks, n, i, j, r, d)
    return _running_sum(marks, n)


def delivery_heatmap_diamond(n: int, restaurants: Iterable[Restaurant]) -> Grid:
    """Variant 1: Return the n by n grid of delivery totals when each range is a diamond.

    Cell (x, y) is covered when |x - i| + |y - j| <= r.
    """
    _check_size(n)
    if n == 0:
        for restaurant in restaurants:
            _check_restaurant(n, restaurant)
        return []
    # With u = x + y and v = x - y, |dx| + |dy| = max(|du|, |dv|). The diamond is
    # therefore a square in (u, v). The offset n - 1 keeps v non-negative.
    size = 2 * n - 1
    offset = n - 1
    marks = [[0] * (size + 1) for _ in range(size + 1)]
    for restaurant in restaurants:
        i, j, r, d = _check_restaurant(n, restaurant)
        _mark_square(marks, size, i + j, i - j + offset, r, d)
    turned = _running_sum(marks, size)
    return [[turned[x + y][x - y + offset] for y in range(n)] for x in range(n)]


def delivery_heatmap_circle(n: int, restaurants: Iterable[Restaurant]) -> Grid:
    """Variant 2: Return the n by n grid of delivery totals when each range is a circle.

    Cell (x, y) is covered when (x - i)^2 + (y - j)^2 <= r^2.
    """
    _check_size(n)
    marks = [[0] * (n + 1) for _ in range(n)]
    for restaurant in restaurants:
        i, j, r, d = _check_restaurant(n, restaurant)
        for x in range(max(0, i - r), min(n - 1, i + r) + 1):
            # isqrt stays in integers, so it is exact and accepts any r.
            half = isqrt(r * r - (x - i) * (x - i))
            marks[x][max(0, j - half)] += d
            marks[x][min(n - 1, j + half) + 1] -= d
    heatmap: Grid = []
    for x in range(n):
        total = 0
        row = []
        for y in range(n):
            total += marks[x][y]
            row.append(total)
        heatmap.append(row)
    return heatmap


def busiest_cell(heatmap: Sequence[Sequence[int]]) -> tuple[int, int]:
    """Follow-up 1: Return (row, column) of the largest value, smallest row then column on a tie."""
    best: tuple[int, int] | None = None
    for x, row in enumerate(heatmap):
        for y, value in enumerate(row):
            # The strict comparison keeps the first cell seen among equal ones.
            if best is None or value > heatmap[best[0]][best[1]]:
                best = (x, y)
    if best is None:
        raise ValueError("the heatmap has no cells")
    return best


class LiveHeatmap:
    """Follow-up 2: a square-range heatmap whose restaurants open and close between reads."""

    def __init__(self, n: int) -> None:
        _check_size(n)
        self._n = n
        self._open: Counter[Restaurant] = Counter()
        # A 2D Fenwick tree over the corner marks. Index 0 is unused.
        self._tree = [[0] * (n + 1) for _ in range(n + 1)]

    def add(self, i: int, j: int, r: int, d: int) -> None:
        """Open one restaurant."""
        restaurant = _check_restaurant(self._n, (i, j, r, d))
        self._open[restaurant] += 1
        self._apply(i, j, r, d)

    def remove(self, i: int, j: int, r: int, d: int) -> None:
        """Close one open restaurant with exactly these values, or raise ValueError."""
        restaurant = _check_restaurant(self._n, (i, j, r, d))
        if self._open[restaurant] == 0:
            raise ValueError(f"no open restaurant matches {restaurant}")
        self._open[restaurant] -= 1
        if self._open[restaurant] == 0:
            del self._open[restaurant]
        self._apply(i, j, r, -d)

    def value_at(self, x: int, y: int) -> int:
        """Return the current delivery total of cell (x, y)."""
        _check_cell(self._n, x, y)
        total = 0
        a = x + 1
        while a > 0:
            b = y + 1
            while b > 0:
                total += self._tree[a][b]
                b -= b & -b
            a -= a & -a
        return total

    def _apply(self, i: int, j: int, r: int, d: int) -> None:
        last = self._n - 1
        top, bottom = max(0, i - r), min(last, i + r)
        left, right = max(0, j - r), min(last, j + r)
        self._mark(top, left, d)
        self._mark(top, right + 1, -d)
        self._mark(bottom + 1, left, -d)
        self._mark(bottom + 1, right + 1, d)

    def _mark(self, x: int, y: int, d: int) -> None:
        # A mark at row n or column n lies past every cell, so both loops skip it.
        a = x + 1
        while a <= self._n:
            b = y + 1
            while b <= self._n:
                self._tree[a][b] += d
                b += b & -b
            a += a & -a

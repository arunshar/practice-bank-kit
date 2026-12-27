"""Restaurant delivery heatmaps built from difference arrays.

Squares use a 2D difference array, diamonds reuse it in rotated coordinates, and circles
use one interval per row. LiveHeatmap keeps the same marks in a 2D Fenwick tree.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from itertools import accumulate
from math import isqrt

Restaurant = tuple[int, int, int, int]  # (row i, column j, range r, expected deliveries d)
Grid = list[list[int]]


def _is_int(value: object) -> bool:
    """Return True for real integers and False for booleans."""
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_size(n: int) -> None:
    if not _is_int(n) or n < 0:
        raise ValueError(f"n must be a non-negative integer, got {n!r}")


def _validate_cell(n: int, x: int, y: int) -> None:
    if not (_is_int(x) and _is_int(y)) or not (0 <= x < n and 0 <= y < n):
        raise ValueError(f"cell ({x!r}, {y!r}) is not on the {n} by {n} grid")


def _validate_restaurant(n: int, restaurant: Sequence[int]) -> Restaurant:
    if not isinstance(restaurant, (tuple, list)) or len(restaurant) != 4:
        raise ValueError(f"a restaurant must be (i, j, r, d), got {restaurant!r}")
    i, j, r, d = restaurant
    _validate_cell(n, i, j)
    if not _is_int(r) or r < 0:
        raise ValueError(f"r must be a non-negative integer, got {r!r}")
    if not _is_int(d) or d < 0:
        raise ValueError(f"d must be a non-negative integer, got {d!r}")
    return i, j, r, d


def _square_totals(size: int, squares: Iterable[Restaurant]) -> Grid:
    """Sum clipped squares on a size by size grid with a 2D difference array."""
    diff = [[0] * (size + 1) for _ in range(size + 1)]
    for i, j, r, d in squares:
        top, bottom = max(0, i - r), min(size, i + r + 1)
        left, right = max(0, j - r), min(size, j + r + 1)
        diff[top][left] += d
        diff[top][right] -= d
        diff[bottom][left] -= d
        diff[bottom][right] += d

    totals: Grid = []
    previous = [0] * size
    for row in diff[:size]:
        previous = [above + here for above, here in zip(previous, accumulate(row))]
        totals.append(previous)
    return totals


def delivery_heatmap(n: int, restaurants: Iterable[Restaurant]) -> Grid:
    """Return the heatmap for square ranges in O(n^2 + m) time."""
    _validate_size(n)
    return _square_totals(n, (_validate_restaurant(n, entry) for entry in restaurants))


def delivery_heatmap_diamond(n: int, restaurants: Iterable[Restaurant]) -> Grid:
    """Return the heatmap for diamond ranges in O(n^2 + m) time.

    With u = x + y and v = x - y, a diamond becomes an axis-aligned square.
    """
    _validate_size(n)
    checked = [_validate_restaurant(n, entry) for entry in restaurants]
    if n == 0:
        return []
    shift = n - 1
    rotated = _square_totals(
        2 * n - 1, ((i + j, i - j + shift, r, d) for i, j, r, d in checked)
    )
    return [[rotated[x + y][x - y + shift] for y in range(n)] for x in range(n)]


def delivery_heatmap_circle(n: int, restaurants: Iterable[Restaurant]) -> Grid:
    """Return the heatmap for circular ranges in O(n^2 + m * n) time.

    Each covered row of a circle is one interval of columns centered on j.
    """
    _validate_size(n)
    diff = [[0] * (n + 1) for _ in range(n)]
    for entry in restaurants:
        i, j, r, d = _validate_restaurant(n, entry)
        for x in range(max(0, i - r), min(n, i + r)):
            half = isqrt(r * r - (x - i) ** 2)
            diff[x][max(0, j - half)] += d
            diff[x][min(n, j + half + 1)] -= d
    return [list(accumulate(row[:n])) for row in diff]


def busiest_cell(heatmap: Sequence[Sequence[int]]) -> tuple[int, int]:
    """Return the (row, column) of the cell with the largest value."""
    cells = [(value, x, y) for x, row in enumerate(heatmap) for y, value in enumerate(row)]
    if not cells:
        raise ValueError("the heatmap has no cells")
    _, x, y = max(cells)
    return x, y


class LiveHeatmap:
    """A square-range heatmap with O(log^2 n) updates and single-cell reads."""

    def __init__(self, n: int) -> None:
        _validate_size(n)
        self._n = n
        self._open: Counter[Restaurant] = Counter()
        self._tree = [[0] * (n + 1) for _ in range(n + 1)]

    def add(self, i: int, j: int, r: int, d: int) -> None:
        """Open one restaurant."""
        restaurant = _validate_restaurant(self._n, (i, j, r, d))
        self._open[restaurant] += 1
        self._update_square(i, j, r, d)

    def remove(self, i: int, j: int, r: int, d: int) -> None:
        """Close one open restaurant that has exactly these four values."""
        restaurant = _validate_restaurant(self._n, (i, j, r, d))
        self._open[restaurant] -= 1
        if self._open[restaurant] < 0:
            raise ValueError(f"restaurant {restaurant} is not open")
        self._update_square(i, j, r, -d)

    def value_at(self, x: int, y: int) -> int:
        """Return the current total of cell (x, y)."""
        _validate_cell(self._n, x, y)
        total = 0
        a = x + 1
        while a > 0:
            b = y + 1
            while b > 0:
                total += self._tree[a][b]
                b -= b & -b
            a -= a & -a
        return total

    def _update_square(self, i: int, j: int, r: int, d: int) -> None:
        top, bottom = max(0, i - r), min(self._n, i + r + 1)
        left, right = max(0, j - r), min(self._n, j + r + 1)
        self._add_mark(top, left, d)
        self._add_mark(top, right, -d)
        self._add_mark(bottom, left, -d)
        self._add_mark(bottom, right, d)

    def _add_mark(self, x: int, y: int, d: int) -> None:
        a = x + 1
        while a <= self._n:
            b = y + 1
            while b <= self._n:
                self._tree[a][b] += d
                b += b & -b
            a += a & -a

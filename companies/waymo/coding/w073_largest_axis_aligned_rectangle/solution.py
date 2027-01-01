"""w073: largest axis-aligned rectangle with corners in a point set."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from itertools import combinations
from math import isqrt

Point = tuple[int, int]
Box = tuple[int, int, int, int]  # (x_low, y_low, x_high, y_high)


def _unique(points: Iterable[Point]) -> set[Point]:
    """Return the distinct points. Raise ValueError unless each is a pair of integers."""
    result: set[Point] = set()
    for point in points:
        if not (
            isinstance(point, (tuple, list))
            and len(point) == 2
            and all(isinstance(v, int) and not isinstance(v, bool) for v in point)
        ):
            raise ValueError(f"expected a pair of integers, got {point!r}")
        result.add((point[0], point[1]))
    return result


def _columns(points: set[Point]) -> dict[int, list[int]]:
    """Return x -> sorted y values, with the x values in increasing order."""
    columns: dict[int, list[int]] = defaultdict(list)
    for x, y in sorted(points):
        columns[x].append(y)
    return dict(columns)


def _first_common(a: list[int], b: list[int]) -> int | None:
    """Return the lowest value in both increasing lists, or None."""
    i = j = 0
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            return a[i]
        if a[i] < b[j]:
            i += 1
        else:
            j += 1
    return None


def _last_common(a: list[int], b: list[int]) -> int | None:
    """Return the highest value in both increasing lists, or None."""
    i, j = len(a) - 1, len(b) - 1
    while i >= 0 and j >= 0:
        if a[i] == b[j]:
            return a[i]
        if a[i] > b[j]:
            i -= 1
        else:
            j -= 1
    return None


def largest_rectangle(points: Iterable[Point]) -> Box | None:
    """Return (x_low, y_low, x_high, y_high) of a largest rectangle, or None.

    Among equal areas, return the smallest tuple.
    """
    by_x = _columns(_unique(points))
    if not by_x:
        return None
    full_width = max(by_x) - min(by_x)
    # Tall columns first, so the height limit below only falls.
    tall_first = sorted(by_x.items(), key=lambda item: item[1][0] - item[1][-1])

    best_area = 0
    best: Box | None = None
    for j, (x2, ys2) in enumerate(tall_first):
        span = ys2[-1] - ys2[0]  # no rectangle on this column is taller
        if span == 0 or full_width * span < best_area:
            break  # every later column is at most this tall
        for x1, ys1 in tall_first[:j]:
            if abs(x1 - x2) * span < best_area:
                continue
            low = _first_common(ys1, ys2)
            if low is None:
                continue
            high = _last_common(ys1, ys2)
            area = abs(x1 - x2) * (high - low)
            box = (min(x1, x2), low, max(x1, x2), high)
            if area > best_area or (best is not None and area == best_area and box < best):
                best_area, best = area, box
    return best


def max_rectangle_area(points: Iterable[Point]) -> int:
    """Return the area of a largest axis-aligned rectangle, or 0 if there is none."""
    box = largest_rectangle(points)
    return 0 if box is None else (box[2] - box[0]) * (box[3] - box[1])


def min_rectangle_area(points: Iterable[Point]) -> int:
    """Return the smallest positive area of an axis-aligned rectangle, or 0 if none."""
    by_x = _columns(_unique(points))
    best = 0
    for (x1, ys1), (x2, ys2) in combinations(by_x.items(), 2):
        i = j = 0
        previous: int | None = None
        while i < len(ys1) and j < len(ys2):
            if ys1[i] < ys2[j]:
                i += 1
            elif ys1[i] > ys2[j]:
                j += 1
            else:
                # The smallest height is between two neighboring shared values.
                if previous is not None:
                    area = (x2 - x1) * (ys1[i] - previous)
                    best = area if best == 0 else min(best, area)
                previous = ys1[i]
                i += 1
                j += 1
    return best


def max_rectangle_area_fast(points: Iterable[Point]) -> int:
    """Return the same value as max_rectangle_area, with a smaller worst-case cost."""
    unique = _unique(points)
    by_x = _columns(unique)
    limit = isqrt(len(unique))
    best = 0

    # Long columns are few. Compare each one with every other column.
    for x1, ys1 in by_x.items():
        if len(ys1) <= limit:
            continue
        members = set(ys1)
        for x2, ys2 in by_x.items():
            if x2 == x1:
                continue
            low = next((y for y in ys2 if y in members), None)
            if low is not None:
                high = next(y for y in reversed(ys2) if y in members)
                best = max(best, abs(x2 - x1) * (high - low))

    # Short columns have few pairs of points. Handle the pairs by their top y.
    tops: dict[int, list[int]] = defaultdict(list)
    for x, ys in by_x.items():
        if len(ys) <= limit:
            for y in ys:
                tops[y].append(x)
    for top, xs in tops.items():
        leftmost: dict[int, int] = {}  # lower y -> first x that has both points
        for x in xs:  # increasing x
            for y in by_x[x]:
                if y >= top:
                    break
                best = max(best, (x - leftmost.setdefault(y, x)) * (top - y))
    return best


def max_tilted_rectangle_area(points: Iterable[Point]) -> int:
    """Return the largest area when the rectangle may also be rotated, or 0 if none."""
    unique = sorted(_unique(points))
    # Two segments are the diagonals of a rectangle when they share the
    # midpoint and the length. The sums avoid a division by 2.
    groups: dict[tuple[int, int, int], list[Point]] = defaultdict(list)
    for (x1, y1), (x2, y2) in combinations(unique, 2):
        dx, dy = x2 - x1, y2 - y1
        groups[(x1 + x2, y1 + y2, dx * dx + dy * dy)].append((dx, dy))
    twice = 0
    for diagonals in groups.values():
        for (ax, ay), (bx, by) in combinations(diagonals, 2):
            twice = max(twice, abs(ax * by - ay * bx))
    return twice // 2

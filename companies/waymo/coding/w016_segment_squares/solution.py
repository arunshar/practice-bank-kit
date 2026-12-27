"""Reference solution for w016: count squares formed by line segments."""

from __future__ import annotations

import re
from bisect import bisect_left, bisect_right, insort
from collections import Counter, defaultdict
from typing import Iterable, Sequence

Segment = tuple[int, int, int, int]  # (x1, y1, x2, y2), endpoints in either order
Point = tuple[int, int]
Square = tuple[int, int, int, int]  # (left, bottom, right, top)


# ----------------------------------------------------------------- input rules


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _group_by_line(
    segments: Iterable[Sequence[int]], vertical: bool
) -> dict[int, list[Point]]:
    """Map each line's fixed coordinate to its (low, high) intervals."""
    groups: dict[int, list[Point]] = defaultdict(list)
    for segment in segments:
        if len(segment) != 4 or not all(_is_int(value) for value in segment):
            raise ValueError(f"a segment needs four integers: {segment!r}")
        x1, y1, x2, y2 = segment
        if vertical:
            if x1 != x2:
                raise ValueError(f"not a vertical segment: {segment!r}")
            groups[x1].append((min(y1, y2), max(y1, y2)))
        else:
            if y1 != y2:
                raise ValueError(f"not a horizontal segment: {segment!r}")
            groups[y1].append((min(x1, x2), max(x1, x2)))
    return groups


def _merge(intervals: list[Point]) -> list[Point]:
    """Union of closed intervals. Intervals that share one point are joined."""
    merged: list[Point] = []
    for low, high in sorted(intervals):
        if merged and low <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], high))
        else:
            merged.append((low, high))
    return merged


class _Reach:
    """Answers how far one interval extends from a covered position.

    With merged intervals, the answer is the end of the merged piece. With raw
    intervals, it is the best end that any single interval offers.
    """

    def __init__(self, intervals: list[Point]) -> None:
        by_low = sorted(intervals)
        self._lows = [low for low, _ in by_low]
        self._best_high: list[int] = []  # largest high among the first i + 1
        for _, high in by_low:
            previous = self._best_high[-1] if self._best_high else high
            self._best_high.append(max(previous, high))

        by_high = sorted(intervals, key=lambda interval: interval[1])
        self._highs = [high for _, high in by_high]
        self._best_low = [low for low, _ in by_high]  # becomes a suffix minimum
        for i in range(len(by_high) - 2, -1, -1):
            self._best_low[i] = min(self._best_low[i], self._best_low[i + 1])

    # Both methods assume that some interval covers the position.
    def farthest_high(self, position: int) -> int:
        return self._best_high[bisect_right(self._lows, position) - 1]

    def farthest_low(self, position: int) -> int:
        return self._best_low[bisect_left(self._highs, position)]


# --------------------------------------------------------------- intersections


def _find_points(
    columns: dict[int, list[Point]], rows: dict[int, list[Point]]
) -> list[Point]:
    """Sweep x from left to right over merged intervals."""
    start, query, end = 0, 1, 2  # this order at equal x keeps touching ends
    events: list[tuple[int, int, int, int]] = []
    for y, intervals in rows.items():
        for low, high in intervals:
            events.append((low, start, y, y))
            events.append((high, end, y, y))
    for x, intervals in columns.items():
        for low, high in intervals:
            events.append((x, query, low, high))
    events.sort()

    # Merged pieces on one row never touch, so each y is active at most once.
    active: list[int] = []
    points: list[Point] = []
    for x, kind, low, high in events:
        if kind == start:
            insort(active, low)
        elif kind == end:
            del active[bisect_left(active, low)]
        else:
            first = bisect_left(active, low)
            last = bisect_right(active, high)
            points.extend((x, y) for y in active[first:last])
    return points


# --------------------------------------------------------------------- squares

# One diagonal holds (x, forward, backward) entries in increasing x:
#   forward  = largest x of a top-right corner that this point can serve
#   backward = smallest x of a bottom-left corner that this point can serve
_Entry = tuple[int, int, int]


def _build_diagonals(
    vertical: Iterable[Sequence[int]],
    horizontal: Iterable[Sequence[int]],
    join: bool,
) -> dict[int, list[_Entry]]:
    raw_columns = _group_by_line(vertical, True)
    raw_rows = _group_by_line(horizontal, False)
    columns = {x: _merge(v) for x, v in raw_columns.items()}
    rows = {y: _merge(v) for y, v in raw_rows.items()}

    column_reach = {
        x: _Reach(v) for x, v in (columns if join else raw_columns).items()
    }
    row_reach = {y: _Reach(v) for y, v in (rows if join else raw_rows).items()}

    diagonals: dict[int, list[_Entry]] = defaultdict(list)
    for x, y in _find_points(columns, rows):  # x never decreases
        column, row = column_reach[x], row_reach[y]
        up = column.farthest_high(y) - y
        right = row.farthest_high(x) - x
        down = y - column.farthest_low(y)
        left = x - row.farthest_low(x)
        diagonals[x - y].append((x, x + min(up, right), x - min(down, left)))
    return diagonals


def _count_pairs(entries: list[_Entry]) -> int:
    """Count i < j where x_j <= forward_i and x_i >= backward_j."""
    size = len(entries)
    xs = [x for x, _, _ in entries]
    tree = [0] * (size + 1)  # Fenwick tree over the usable bottom-left corners

    def add(index: int, delta: int) -> None:
        index += 1
        while index <= size:
            tree[index] += delta
            index += index & -index

    def prefix(count: int) -> int:
        total = 0
        while count:
            total += tree[count]
            count &= count - 1
        return total

    expiring: list[list[int]] = [[] for _ in range(size + 1)]
    active = 0
    total = 0
    for j, (_, forward, backward) in enumerate(entries):
        for i in expiring[j]:  # corners whose forward reach stops before x_j
            add(i, -1)
            active -= 1
        total += active - prefix(bisect_left(xs, backward))
        add(j, 1)
        active += 1
        expiring[bisect_right(xs, forward)].append(j)
    return total


def count_squares(
    vertical: Iterable[Sequence[int]], horizontal: Iterable[Sequence[int]]
) -> int:
    """Return the number of distinct axis-aligned squares with covered sides.

    Several segments on one line may cover a side together, and segments that
    touch at an endpoint leave no gap. Raise ValueError when a segment is
    malformed or has the wrong direction.
    """
    diagonals = _build_diagonals(vertical, horizontal, join=True)
    return sum(_count_pairs(entries) for entries in diagonals.values())


def count_squares_without_joining(
    vertical: Iterable[Sequence[int]], horizontal: Iterable[Sequence[int]]
) -> int:
    """Return the number of distinct squares when each side fits in one segment.

    A side that needs two or more segments does not count. Raise ValueError
    when a segment is malformed or has the wrong direction.
    """
    diagonals = _build_diagonals(vertical, horizontal, join=False)
    return sum(_count_pairs(entries) for entries in diagonals.values())


def list_squares(
    vertical: Iterable[Sequence[int]], horizontal: Iterable[Sequence[int]]
) -> list[Square]:
    """Return the squares of count_squares as sorted (left, bottom, right, top)."""
    squares: list[Square] = []
    for offset, entries in _build_diagonals(vertical, horizontal, join=True).items():
        for i, (left, forward, _) in enumerate(entries):
            for j in range(i + 1, len(entries)):
                right, _, backward = entries[j]
                if right > forward:
                    break  # later points are even farther away
                if backward <= left:
                    squares.append((left, left - offset, right, right - offset))
    return sorted(squares)


def intersection_points(
    vertical: Iterable[Sequence[int]], horizontal: Iterable[Sequence[int]]
) -> list[Point]:
    """Return every distinct point shared by a vertical and a horizontal segment.

    Endpoints belong to their segment. The result is sorted by x and then by y.
    Raise ValueError when a segment is malformed or has the wrong direction.
    """
    columns = {x: _merge(v) for x, v in _group_by_line(vertical, True).items()}
    rows = {y: _merge(v) for y, v in _group_by_line(horizontal, False).items()}
    return _find_points(columns, rows)


# ----------------------------------------------------------------- text format


def solve_text(text: str) -> str:
    """Read "n m", n vertical lines and m horizontal lines, and return the count.

    Each segment line is "x1 y1 x2 y2". Raise ValueError when a token is not a
    plain decimal integer, when n or m is negative, or when the number of
    tokens does not match n and m.
    """
    tokens = text.split()
    for token in tokens:
        if not re.fullmatch(r"[+-]?[0-9]+", token):
            raise ValueError(f"not a decimal integer: {token!r}")
    values = [int(token) for token in tokens]
    if len(values) < 2:
        raise ValueError("the input must start with n and m")
    n, m = values[:2]
    if n < 0 or m < 0:
        raise ValueError("n and m must not be negative")
    if len(values) != 2 + 4 * (n + m):
        raise ValueError("the number of segments does not match n and m")
    segments = [tuple(values[i : i + 4]) for i in range(2, len(values), 4)]
    return str(count_squares(segments[:n], segments[n:]))


# -------------------------------------------------- related problems on points


def _check_point(point: Sequence[int]) -> Point:
    if len(point) != 2 or not all(_is_int(value) for value in point):
        raise ValueError(f"a point needs two integers: {point!r}")
    return point[0], point[1]


class SquareDetector:
    """Store points and count the axis-aligned squares that a query completes."""

    def __init__(self) -> None:
        self._columns: dict[int, Counter[int]] = defaultdict(Counter)

    def add(self, point: Sequence[int]) -> None:
        """Store one copy of the point. Repeated points are separate copies."""
        x, y = _check_point(point)
        self._columns[x][y] += 1

    def count(self, point: Sequence[int]) -> int:
        """Return how many ways three stored points form a square with point.

        The square must have positive area. Different copies of a stored point
        count as different ways. The query point is not stored.
        """
        x, y = _check_point(point)
        empty: Counter[int] = Counter()
        own = self._columns.get(x, empty)
        total = 0
        for other_y, copies in own.items():
            side = other_y - y
            if side == 0:
                continue
            for other_x in (x - side, x + side):
                other = self._columns.get(other_x, empty)
                total += copies * other[y] * other[other_y]
        return total


def min_area_rectangle(points: Iterable[Sequence[int]]) -> int:
    """Return the smallest positive area of an axis-aligned rectangle.

    All four corners must be given points. Repeated points change nothing.
    Return 0 when no rectangle exists.
    """
    columns: dict[int, set[int]] = defaultdict(set)
    for point in points:
        x, y = _check_point(point)
        columns[x].add(y)

    best = 0
    last_x: dict[Point, int] = {}  # (low y, high y) -> latest column with both
    for x in sorted(columns):
        ys = sorted(columns[x])
        for i, low in enumerate(ys):
            for high in ys[i + 1 :]:
                if (low, high) in last_x:
                    area = (x - last_x[low, high]) * (high - low)
                    if best == 0 or area < best:
                        best = area
                last_x[low, high] = x
    return best


if __name__ == "__main__":
    import sys

    print(solve_text(sys.stdin.read()))

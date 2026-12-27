"""g021: Maximum-area rectangle from planar points.

The four corners of the rectangle must be input points, and the sides may be
rotated. All functions take a sequence of (x, y) integer pairs.

Key idea: a quadrilateral is a rectangle exactly when its two diagonals share a
midpoint and have the same length. We bucket every point pair by
(x1 + x2, y1 + y2, squared length). Two pairs in one bucket are the diagonals of
one rectangle, and its area is |cross(d1, d2)| / 2 for diagonal vectors d1, d2.

Inside a bucket every diagonal has the same length L, so the area is
(L^2 / 2) * |sin(angle between diagonals)|. The best partner for a diagonal is
the one closest to perpendicular, which a binary search over diagonals sorted by
direction finds in O(log k). The whole algorithm runs in O(N^2 log N) time.
"""

from __future__ import annotations

from collections import defaultdict
from functools import cmp_to_key
from typing import Dict, List, Optional, Sequence, Tuple

Point = Tuple[int, int]
Vec = Tuple[int, int]
BucketKey = Tuple[int, int, int]


def _cross(a: Vec, b: Vec) -> int:
    return a[0] * b[1] - a[1] * b[0]


def _fold(v: Vec) -> Vec:
    """Map a direction to the half-plane of angles in [0, pi).

    A diagonal has no orientation, so v and -v describe the same line.
    """
    dx, dy = v
    if dy < 0 or (dy == 0 and dx < 0):
        return (-dx, -dy)
    return (dx, dy)


def _angle_cmp(a: Vec, b: Vec) -> int:
    """Compare two folded directions by angle. Both lie in [0, pi)."""
    c = _cross(a, b)
    if c > 0:
        return -1
    if c < 0:
        return 1
    return 0


def _buckets(points: Sequence[Point]) -> Dict[BucketKey, List[Tuple[Point, Point]]]:
    """Group every unordered pair of distinct points by midpoint and length."""
    pts = sorted(set((int(x), int(y)) for x, y in points))
    groups: Dict[BucketKey, List[Tuple[Point, Point]]] = defaultdict(list)
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        for j in range(i + 1, n):
            x2, y2 = pts[j]
            dx, dy = x2 - x1, y2 - y1
            groups[(x1 + x2, y1 + y2, dx * dx + dy * dy)].append((pts[i], pts[j]))
    return groups


def _sorted_diagonals(pairs: List[Tuple[Point, Point]]) -> List[Tuple[Vec, Tuple[Point, Point]]]:
    """Return (folded direction, pair) sorted by direction angle."""
    items = [(_fold((b[0] - a[0], b[1] - a[1])), (a, b)) for a, b in pairs]
    items.sort(key=cmp_to_key(lambda u, v: _angle_cmp(u[0], v[0])))
    return items


def _lower_bound(dirs: List[Vec], target: Vec) -> int:
    """First index whose direction angle is not less than target's angle."""
    lo, hi = 0, len(dirs)
    while lo < hi:
        mid = (lo + hi) // 2
        if _angle_cmp(dirs[mid], target) < 0:
            lo = mid + 1
        else:
            hi = mid
    return lo


def _best_in_bucket(pairs: List[Tuple[Point, Point]]) -> Tuple[int, int, int]:
    """Return (max |cross|, i, j) over diagonals of one bucket, in sorted order.

    For each diagonal we binary search the perpendicular direction. |sin| falls
    as the angle moves away from perpendicular, so only the two circular
    neighbours of that search position can be the best partner.
    """
    items = _sorted_diagonals(pairs)
    dirs = [d for d, _ in items]
    k = len(dirs)
    best = (0, -1, -1)
    for i, (dx, dy) in enumerate(dirs):
        perp = _fold((-dy, dx))
        pos = _lower_bound(dirs, perp)
        for j in ((pos - 1) % k, pos % k):
            if j == i:
                continue
            c = abs(_cross(dirs[i], dirs[j]))
            if c > best[0]:
                best = (c, i, j)
    return best


def max_area_rectangle_twice(points: Sequence[Point]) -> int:
    """Exact integer version: returns twice the maximum area.

    The value is computed with integers only, so it stays exact even when the
    area is far above 2**53, where a float would round.
    """
    twice_best = 0
    for pairs in _buckets(points).values():
        if len(pairs) >= 2:
            twice_best = max(twice_best, _best_in_bucket(pairs)[0])
    return twice_best


def max_area_rectangle(points: Sequence[Point]) -> float:
    """Largest area of a rectangle (any rotation) with all four corners in points.

    Returns 0.0 when no rectangle exists. Time O(N^2 log N), space O(N^2).
    For lattice points the area is an integer, so the float is exact up to 2**53.
    """
    return max_area_rectangle_twice(points) / 2


def max_area_rectangle_corners(points: Sequence[Point]) -> Optional[Tuple[float, List[Point]]]:
    """Return (area, four corners in cyclic order) of a largest rectangle, or None."""
    best_twice = 0
    best_corners: Optional[List[Point]] = None
    for pairs in _buckets(points).values():
        if len(pairs) < 2:
            continue
        c, i, j = _best_in_bucket(pairs)
        if c > best_twice:
            items = _sorted_diagonals(pairs)
            (a, b), (p, q) = items[i][1], items[j][1]
            best_twice = c
            best_corners = [a, p, b, q]
    if best_corners is None:
        return None
    return best_twice / 2, best_corners


def min_area_rectangle(points: Sequence[Point]) -> float:
    """Variant (LC 963): smallest positive rectangle area, or 0.0 if none.

    The smallest |sin| comes from directions that are adjacent in angle order,
    including the wrap from the last direction back to the first.
    Time O(N^2 log N).
    """
    best: Optional[int] = None
    for pairs in _buckets(points).values():
        k = len(pairs)
        if k < 2:
            continue
        dirs = [d for d, _ in _sorted_diagonals(pairs)]
        for i in range(k):
            c = abs(_cross(dirs[i], dirs[(i + 1) % k]))
            if c > 0 and (best is None or c < best):
                best = c
    return 0.0 if best is None else best / 2


def count_rectangles(points: Sequence[Point]) -> int:
    """Variant: number of distinct rectangles (any rotation). Time O(N^2)."""
    total = 0
    for pairs in _buckets(points).values():
        k = len(pairs)
        total += k * (k - 1) // 2
    return total


def max_area_axis_aligned(points: Sequence[Point]) -> int:
    """Variant: largest axis-aligned rectangle (LC 939 flipped to maximum).

    For each pair of points on one column, remember the first x at which that
    (y_low, y_high) pair appeared. Because columns are scanned left to right,
    the first column holding a pair gives the widest rectangle for it.
    Time O(N^2) in the worst case, space O(N^2).
    """
    cols: Dict[int, List[int]] = defaultdict(list)
    for x, y in set((int(a), int(b)) for a, b in points):
        cols[x].append(y)
    first_seen: Dict[Tuple[int, int], int] = {}
    best = 0
    for x in sorted(cols):
        ys = sorted(cols[x])
        for i in range(len(ys)):
            for j in range(i + 1, len(ys)):
                key = (ys[i], ys[j])
                if key in first_seen:
                    best = max(best, (x - first_seen[key]) * (ys[j] - ys[i]))
                else:
                    first_seen[key] = x
    return best


def max_area_rectangle_cubic(points: Sequence[Point]) -> float:
    """The O(N^3) warm-up: fix a right-angle corner and two neighbours.

    For corner p and neighbours q, r with (q - p) . (r - p) == 0, the fourth
    corner is q + r - p. A set lookup checks it in O(1).
    """
    pts = sorted(set((int(x), int(y)) for x, y in points))
    s = set(pts)
    best = 0
    n = len(pts)
    for p in pts:
        for i in range(n):
            q = pts[i]
            if q == p:
                continue
            ux, uy = q[0] - p[0], q[1] - p[1]
            for j in range(i + 1, n):
                r = pts[j]
                if r == p:
                    continue
                vx, vy = r[0] - p[0], r[1] - p[1]
                if ux * vx + uy * vy != 0:
                    continue
                if (q[0] + vx, q[1] + vy) in s:
                    best = max(best, abs(ux * vy - uy * vx))
    return float(best)

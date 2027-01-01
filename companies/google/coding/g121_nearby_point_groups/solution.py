"""g121: Count clusters of 2D points that are linked within a radius."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Sequence

Point = tuple[int, int]


def _check(point: Sequence[int]) -> Point:
    # Integers keep every comparison exact. type() is used because bool is an int.
    if (
        not isinstance(point, Sequence)
        or len(point) != 2
        or any(type(value) is not int for value in point)
    ):
        raise ValueError(f"not a pair of integers: {point!r}")
    return point[0], point[1]


def _check_radius(radius: int) -> int:
    if type(radius) is not int or radius < 0:
        raise ValueError(f"not a non-negative integer radius: {radius!r}")
    return radius


def count_point_clusters(points: Sequence[Sequence[int]], radius: int) -> int:
    """Return the number of clusters."""
    limit = _check_radius(radius) ** 2
    unreached = [_check(point) for point in points]
    clusters = 0
    while unreached:
        clusters += 1
        todo = [unreached.pop()]
        while todo:
            x, y = todo.pop()
            far: list[Point] = []
            for point in unreached:
                near = (point[0] - x) ** 2 + (point[1] - y) ** 2 <= limit
                (todo if near else far).append(point)
            unreached = far
    return clusters


def list_point_clusters(
    points: Sequence[Sequence[int]], radius: int
) -> list[list[int]]:
    """Return the point indexes of each cluster.

    Indexes rise inside a cluster, and clusters are ordered by smallest index.
    """
    limit = _check_radius(radius) ** 2
    checked = [_check(point) for point in points]
    unreached = list(range(len(checked)))
    clusters: list[list[int]] = []
    while unreached:
        cluster = [unreached.pop(0)]
        # The loop also visits the indexes that are added on the way.
        for current in cluster:
            x, y = checked[current]
            far: list[int] = []
            for i in unreached:
                near = (checked[i][0] - x) ** 2 + (checked[i][1] - y) ** 2 <= limit
                (cluster if near else far).append(i)
            unreached = far
        clusters.append(sorted(cluster))
    return clusters


class PointClusters:
    """Keep the number of clusters up to date while points are added."""

    def __init__(self, radius: int) -> None:
        self._limit = _check_radius(radius) ** 2
        # Linked points are at most one grid cell apart in each direction.
        self._side = max(radius, 1)
        self._points: list[Point] = []
        self._cells: dict[tuple[int, int], list[int]] = {}
        self._parent: list[int] = []
        self._size: list[int] = []
        self._count = 0

    @property
    def count(self) -> int:
        """The number of clusters now."""
        return self._count

    def _find(self, i: int) -> int:
        parent = self._parent
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def _join(self, a: int, b: int) -> None:
        a, b = self._find(a), self._find(b)
        if a == b:
            return
        if self._size[a] < self._size[b]:
            a, b = b, a
        self._parent[b] = a
        self._size[a] += self._size[b]
        self._count -= 1

    def add(self, x: int, y: int) -> int:
        """Add one point and return the number of clusters now."""
        point = _check((x, y))
        new = len(self._points)
        self._points.append(point)
        self._parent.append(new)
        self._size.append(1)
        self._count += 1
        column, row = x // self._side, y // self._side
        for c in range(column - 1, column + 2):
            for r in range(row - 1, row + 2):
                for old in self._cells.get((c, r), ()):
                    px, py = self._points[old]
                    if (px - x) ** 2 + (py - y) ** 2 <= self._limit:
                        self._join(old, new)
        self._cells.setdefault((column, row), []).append(new)
        return self._count


def cluster_counts_for_radii(
    points: Sequence[Sequence[int]], radii: Sequence[int]
) -> list[int]:
    """Return the number of clusters for each radius."""
    checked = [_check(point) for point in points]
    limits = [_check_radius(radius) ** 2 for radius in radii]
    if not checked:
        return [0] * len(limits)
    # Prim's method. gap[k] is the squared distance from outside[k] to the tree.
    x, y = checked[0]
    outside = checked[1:]
    gap = [(px - x) ** 2 + (py - y) ** 2 for px, py in outside]
    edges: list[int] = []
    while outside:
        k = min(range(len(outside)), key=gap.__getitem__)
        outside[k], outside[-1] = outside[-1], outside[k]
        gap[k], gap[-1] = gap[-1], gap[k]
        x, y = outside.pop()
        edges.append(gap.pop())
        for i, (px, py) in enumerate(outside):
            gap[i] = min(gap[i], (px - x) ** 2 + (py - y) ** 2)
    edges.sort()
    # Each tree edge within the limit joins two clusters.
    return [len(checked) - bisect_right(edges, limit) for limit in limits]

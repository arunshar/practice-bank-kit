"""g127: emit and remove K streamed points that lie close together."""

from __future__ import annotations

import math
from bisect import bisect_right
from collections.abc import Iterable, Iterator


def _finite(name: str, value: object) -> float:
    """Return value as a float, or raise ValueError."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number, got {value!r}")
    try:
        number = float(value)
    except OverflowError:  # an int such as 10**400 has no float form
        number = math.inf
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite, got {value!r}")
    return number


def _check_settings(
    distance: object, group_size: object, tolerance: object
) -> tuple[float, int]:
    """Return (largest allowed spread, group size), or raise ValueError."""
    spread = _finite("distance", distance)
    extra = _finite("tolerance", tolerance)
    if spread < 0 or extra < 0:
        raise ValueError("distance and tolerance must be at least 0")
    if isinstance(group_size, bool) or not isinstance(group_size, int) or group_size < 1:
        raise ValueError("group_size must be an int of at least 1")
    return _finite("distance + tolerance", spread + extra), group_size


class ClosePointStream:
    """Hold the active points, and give out a group as soon as one qualifies."""

    def __init__(
        self, distance: float, group_size: int = 3, tolerance: float = 0.0
    ) -> None:
        self._limit, self._size = _check_settings(distance, group_size, tolerance)
        # Sorted. No group_size of these points fit together between two calls.
        self._points: list[float] = []

    def add(self, x: float) -> list[float] | None:
        """Return the group that x completes, in increasing order, or None.

        The points of a returned group are no longer active.
        """
        x = _finite("x", x)
        points, size = self._points, self._size
        at = bisect_right(points, x)
        points.insert(at, x)
        # Only a window that holds the new point can qualify, so the first
        # start is size - 1 places before it and the last start is the point.
        for start in range(max(0, at - size + 1), at + 1):
            end = start + size
            if end > len(points):
                break
            if points[end - 1] - points[start] <= self._limit:
                group = points[start:end]
                del points[start:end]
                return group
        return None

    def active(self) -> list[float]:
        """Return the points that are still waiting, in increasing order."""
        return list(self._points)


def emitted_groups(
    points: Iterable[float], distance: float, group_size: int = 3
) -> Iterator[list[float]]:
    """Return an iterator over the groups, in the order in which they are complete."""
    stream = ClosePointStream(distance, group_size)
    for x in points:
        group = stream.add(x)
        if group is not None:
            yield group


class LargeClosePointStream:
    """Give the same results as ClosePointStream, for a very large active set."""

    # The line is cut into cells as wide as the limit. Two points in one cell
    # are always close enough, so a cell holds fewer than group_size points.

    def __init__(
        self, distance: float, group_size: int = 3, tolerance: float = 0.0
    ) -> None:
        self._limit, self._size = _check_settings(distance, group_size, tolerance)
        self._cells: dict[int | float, list[float]] = {}

    def _cell(self, x: float) -> int:
        """Return the exact value of floor(x / limit)."""
        # A float division can round up to the next cell, and it overflows for a
        # tiny limit. Every finite float is a fraction of two ints, so int
        # arithmetic gives the exact floor.
        top, bottom = x.as_integer_ratio()
        limit_top, limit_bottom = self._limit.as_integer_ratio()
        return (top * limit_bottom) // (bottom * limit_top)

    def add(self, x: float) -> list[float] | None:
        """Return the group that x completes, in increasing order, or None.

        The points of a returned group are no longer active.
        """
        x = _finite("x", x)
        if self._limit == 0:
            keys = [x]  # only equal points can be together
        else:
            # A subtraction of floats can round down to the limit, so two
            # accepted points can be a tiny bit more than one cell width apart.
            cell = self._cell(x)
            keys = [cell - 2, cell - 1, cell, cell + 1, cell + 2]
        near = sorted([x, *(p for key in keys for p in self._cells.get(key, ()))])
        for start in range(len(near) - self._size + 1):
            end = start + self._size
            if near[end - 1] - near[start] <= self._limit:
                for key in keys:
                    self._cells.pop(key, None)
                for p in near[:start] + near[end:]:
                    self._store(p)
                return near[start:end]
        self._store(x)
        return None

    def _store(self, x: float) -> None:
        key = x if self._limit == 0 else self._cell(x)
        self._cells.setdefault(key, []).append(x)

    def active(self) -> list[float]:
        """Return the points that are still waiting, in increasing order."""
        return sorted(p for cell in self._cells.values() for p in cell)

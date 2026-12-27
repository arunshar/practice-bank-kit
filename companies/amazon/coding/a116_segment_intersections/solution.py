"""a116: every pairwise intersection point of a list of line segments.

All arithmetic is exact. Coordinates become fractions.Fraction, so no result
depends on a rounding tolerance.
"""

from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable, Optional, Union

Number = Union[int, float, Fraction]


@dataclass(frozen=True, order=True)
class Point:
    """An immutable point with exact coordinates, ordered by x and then by y.

    Raises ValueError for a coordinate that is not a finite int, float or
    Fraction. A bool is rejected too.
    """

    x: Fraction
    y: Fraction

    def __post_init__(self) -> None:
        # The class is frozen, so the converted values are set this way.
        object.__setattr__(self, "x", self._exact(self.x))
        object.__setattr__(self, "y", self._exact(self.y))

    @staticmethod
    def _exact(value: Number) -> Fraction:
        """Convert one coordinate to an exact Fraction, or raise ValueError."""
        if isinstance(value, bool) or not isinstance(value, (int, float, Fraction)):
            raise ValueError(f"coordinate must be int, float or Fraction: {value!r}")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError(f"coordinate must be finite: {value!r}")
        return Fraction(value)


def _cross(ax: Fraction, ay: Fraction, bx: Fraction, by: Fraction) -> Fraction:
    """z component of the cross product of two vectors. Zero means parallel."""
    return ax * by - ay * bx


@dataclass(frozen=True)
class Segment:
    """An immutable closed segment between two points, which may be equal.

    Raises ValueError when an endpoint is not a Point.
    """

    start: Point
    end: Point

    def __post_init__(self) -> None:
        if not isinstance(self.start, Point) or not isinstance(self.end, Point):
            raise ValueError("both endpoints must be Point objects")

    def intersection(self, other: Segment) -> Optional[Union[Point, Segment]]:
        """Return what the two closed segments share.

        The result is None when they share nothing, a Point when they share
        exactly one point, and a Segment when they share a stretch of positive
        length. The returned Segment has start < end.
        Raises ValueError when other is not a Segment.
        """
        if not isinstance(other, Segment):
            raise ValueError("other must be a Segment")
        p, q = self.start, other.start
        rx, ry = self.end.x - p.x, self.end.y - p.y
        sx, sy = other.end.x - q.x, other.end.y - q.y
        gap_x, gap_y = q.x - p.x, q.y - p.y

        denominator = _cross(rx, ry, sx, sy)
        if denominator != 0:
            # The lines cross once, at p + t*r = q + u*s. Keep the crossing
            # only when it lies inside both segments, endpoints included.
            t = _cross(gap_x, gap_y, sx, sy) / denominator
            u = _cross(gap_x, gap_y, rx, ry) / denominator
            if 0 <= t <= 1 and 0 <= u <= 1:
                return Point(p.x + t * rx, p.y + t * ry)
            return None

        # Parallel, or at least one segment has zero length. Both cross
        # products are needed, because r or s may be the zero vector.
        if _cross(gap_x, gap_y, rx, ry) != 0 or _cross(gap_x, gap_y, sx, sy) != 0:
            return None
        # On one shared line, (x, y) order is order along the line, so this is
        # the overlap of two intervals. It also covers vertical lines and two
        # zero-length segments.
        low = max(min(self.start, self.end), min(other.start, other.end))
        high = min(max(self.start, self.end), max(other.start, other.end))
        if low > high:
            return None
        return low if low == high else Segment(low, high)


def _checked(segments: Iterable[Segment]) -> list[Segment]:
    items = list(segments)
    for item in items:
        if not isinstance(item, Segment):
            raise ValueError(f"expected a Segment, got {item!r}")
    return items


def intersection_points(segments: Iterable[Segment]) -> list[Point]:
    """Return the distinct points at which some pair meets in exactly one point.

    The points are in ascending (x, y) order. A pair that shares a stretch of
    positive length adds no point. Raises ValueError for a non-Segment item.
    """
    points = {
        shared
        for _, _, shared in intersection_details(segments)
        if isinstance(shared, Point)
    }
    return sorted(points)


def intersection_details(
    segments: Iterable[Segment],
) -> list[tuple[int, int, Union[Point, Segment]]]:
    """Return (i, j, shared) for every pair of input positions i < j that meets.

    shared is the Point or the Segment that the pair has in common. The list
    is ordered by i and then by j. Raises ValueError for a non-Segment item.
    """
    items = _checked(segments)
    found = []
    for i, first in enumerate(items):
        for j in range(i + 1, len(items)):
            shared = first.intersection(items[j])
            if shared is not None:
                found.append((i, j, shared))
    return found


# ---------------------------------------------------------------------------
# Follow-up: many segments, few intersections.
# ---------------------------------------------------------------------------


def _line_key(low: Point, high: Point) -> tuple:
    """Return a key that is equal for two segments on the same line."""
    dx, dy = high.x - low.x, high.y - low.y
    if dx == 0:
        return ("vertical", low.x)
    slope = dy / dx
    return ("sloped", slope, low.y - slope * low.x)


def _remove_overlaps(items: list[Segment]) -> tuple[list[Segment], set[Point]]:
    """Rewrite the input so that no two long segments share a line and touch.

    Return the new segments (each with start <= end) and the points where two
    collinear input segments meet end to end, which the rewrite would hide.
    Zero-length segments are kept as they are.
    """
    by_line: dict[tuple, list[tuple[Point, Point]]] = {}
    result: list[Segment] = []
    touches: set[Point] = set()
    for item in items:
        low, high = min(item.start, item.end), max(item.start, item.end)
        if low == high:
            result.append(item)
        else:
            by_line.setdefault(_line_key(low, high), []).append((low, high))
    for spans in by_line.values():
        touches |= {low for low, _ in spans} & {high for _, high in spans}
        spans.sort()
        low, high = spans[0]
        for next_low, next_high in spans[1:]:
            if next_low <= high:
                high = max(high, next_high)
            else:
                result.append(Segment(low, high))
                low, high = next_low, next_high
        result.append(Segment(low, high))
    return result, touches


def _height(segment: Segment, event: Point) -> Fraction:
    """y of an active segment on the vertical line through the event.

    An active vertical segment always contains the event, because events arrive
    in (x, y) order and it is active only between its two ends.
    """
    low, high = segment.start, segment.end
    if low.x == high.x:
        return event.y
    return low.y + (high.y - low.y) * (event.x - low.x) / (high.x - low.x)


def _steepness(segment: Segment) -> tuple[int, Fraction]:
    """Sort key for the bottom-to-top order just after a shared point."""
    dx = segment.end.x - segment.start.x
    if dx == 0:
        return (1, Fraction(0))  # Vertical segments go last.
    return (0, (segment.end.y - segment.start.y) / dx)


def intersection_points_sparse(segments: Iterable[Segment]) -> list[Point]:
    """Return the same list as intersection_points.

    It is meant for long inputs in which few segments meet.
    Raises ValueError for a non-Segment item.
    """
    cleaned, answers = _remove_overlaps(_checked(segments))

    starting: dict[Point, list[Segment]] = {}
    for segment in cleaned:
        starting.setdefault(segment.start, []).append(segment)
    queue = list({end for s in cleaned for end in (s.start, s.end)})
    queued = set(queue)
    heapq.heapify(queue)
    active: list[Segment] = []  # Bottom to top along the sweep line.

    def first_index(event: Point, strictly_above: bool) -> int:
        """First active index at or above the event, or strictly above it."""
        low, high = 0, len(active)
        while low < high:
            middle = (low + high) // 2
            y = _height(active[middle], event)
            if y < event.y or (strictly_above and y == event.y):
                low = middle + 1
            else:
                high = middle
        return low

    def schedule(index: int, event: Point) -> None:
        """Queue the future meeting of active[index] and active[index + 1]."""
        if index < 0 or index + 1 >= len(active):
            return
        meeting = active[index].intersection(active[index + 1])
        if isinstance(meeting, Point) and meeting > event and meeting not in queued:
            queued.add(meeting)
            heapq.heappush(queue, meeting)

    while queue:
        event = heapq.heappop(queue)
        left = first_index(event, strictly_above=False)
        right = first_index(event, strictly_above=True)
        # Everything that contains the event is active[left:right] or starts here.
        through = active[left:right] + starting.get(event, [])
        if len(through) >= 2:
            answers.add(event)
        going_on = sorted((s for s in through if s.end != event), key=_steepness)
        active[left:right] = going_on
        # Only pairs that have just become neighbours need a check.
        schedule(left - 1, event)
        if going_on:
            schedule(left + len(going_on) - 1, event)
    return sorted(answers)

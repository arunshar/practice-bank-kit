"""Smallest height difference between two peaks that are far enough apart."""

from __future__ import annotations

from bisect import bisect_left, insort
from collections import deque
from collections.abc import Sequence


def _check_int(name: str, value: object) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _check_distance(d: object) -> None:
    _check_int("d", d)
    if d < 1:
        raise ValueError("d must be at least 1")


def _check_all(name: str, values: Sequence[int]) -> None:
    for value in values:
        _check_int(name, value)


def _smallest_gap(points: list[tuple[int, int]], d: int) -> int | None:
    """Two-pointer scan over (height, position) points sorted by height."""
    points = sorted(points)
    lows: deque[int] = deque()   # ranks, positions increase: front is the minimum
    highs: deque[int] = deque()  # ranks, positions decrease: front is the maximum
    best: int | None = None
    left = 0

    for right, (height, position) in enumerate(points):
        while lows and points[lows[-1]][1] >= position:
            lows.pop()
        lows.append(right)
        while highs and points[highs[-1]][1] <= position:
            highs.pop()
        highs.append(right)

        # While the window holds an allowed pair, record it and shrink.
        # A window of one point has spread 0 < d, so the deques never empty.
        while points[highs[0]][1] - points[lows[0]][1] >= d:
            gap = height - points[left][0]
            if best is None or gap < best:
                best = gap
            if lows[0] == left:
                lows.popleft()
            if highs[0] == left:
                highs.popleft()
            left += 1
    return best


def min_distant_peak_gap(heights: Sequence[int], d: int) -> int | None:
    """Return the smallest |heights[i] - heights[j]| with |i - j| >= d.

    Return None when no two positions are at least d apart. Raise ValueError
    when d is not an integer of at least 1 or a height is not an integer.
    """
    _check_distance(d)
    _check_all("height", heights)
    return _smallest_gap([(h, i) for i, h in enumerate(heights)], d)


def closest_distant_pair(heights: Sequence[int], d: int) -> tuple[int, int] | None:
    """Return positions (i, j), i < j, j - i >= d, with the smallest difference.

    Among tied pairs, return the smallest i and then the smallest j. Return
    None when no pair is allowed. Raise ValueError as min_distant_peak_gap does.
    """
    gap = min_distant_peak_gap(heights, d)
    if gap is None:
        return None

    positions: dict[int, list[int]] = {}
    for i, h in enumerate(heights):
        positions.setdefault(h, []).append(i)  # each list is ascending

    for i, h in enumerate(heights):
        partners = []
        for wanted in (h - gap, h + gap):
            where = positions.get(wanted, [])
            k = bisect_left(where, i + d)
            if k < len(where):
                partners.append(where[k])
        if partners:
            return i, min(partners)
    raise AssertionError("a pair with the smallest gap must exist")


def min_distant_local_peak_gap(heights: Sequence[int], d: int) -> int | None:
    """Return the smallest difference between two local peaks at least d apart.

    A position is a local peak when both neighbors exist and are strictly
    lower. Return None when no two local peaks are at least d positions apart.
    Raise ValueError as min_distant_peak_gap does.
    """
    _check_distance(d)
    _check_all("height", heights)
    peaks = [
        (heights[i], i)
        for i in range(1, len(heights) - 1)
        if heights[i - 1] < heights[i] > heights[i + 1]
    ]
    return _smallest_gap(peaks, d)


def min_gap_by_position(
    positions: Sequence[int], heights: Sequence[int], d: int
) -> int | None:
    """Return the smallest height difference with |positions[i] - positions[j]| >= d.

    Positions are integers in any order and may repeat. Return None when no
    pair is allowed. Raise ValueError when the two lists differ in length, when
    d is not an integer of at least 1, or when any entry is not an integer.
    """
    _check_distance(d)
    if len(positions) != len(heights):
        raise ValueError("positions and heights must have the same length")
    _check_all("position", positions)
    _check_all("height", heights)
    return _smallest_gap(list(zip(heights, positions)), d)


class DistantPeakStream:
    """Peaks that arrive one at a time, compared at a distance of at least d.

    Raise ValueError when d is not an integer of at least 1.
    """

    def __init__(self, d: int) -> None:
        _check_distance(d)
        self._d = d
        self._recent: deque[int] = deque()  # the last d heights, too near to use
        self._eligible: list[int] = []      # sorted heights at least d back
        self._best: int | None = None

    def add(self, height: int) -> int | None:
        """Append a peak and return the smallest allowed difference so far.

        Return None while no two peaks are at least d apart. Raise ValueError,
        and change nothing, when height is not an integer.
        """
        _check_int("height", height)
        if len(self._recent) == self._d:
            # The oldest recent peak is now exactly d positions back.
            insort(self._eligible, self._recent.popleft())
        k = bisect_left(self._eligible, height)
        for neighbor in self._eligible[max(0, k - 1):k + 1]:
            gap = abs(height - neighbor)
            if self._best is None or gap < self._best:
                self._best = gap
        self._recent.append(height)
        return self._best

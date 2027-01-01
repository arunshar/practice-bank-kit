"""w072: streaming points that pollute an axis until it is fully covered."""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right

TOLERANCE = 1e-9  # a clean gap this narrow or narrower counts as closed


def _number(value: float) -> float:
    """Return value as a float. Raise ValueError unless it is a finite real number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"expected a number, got {value!r}")
    try:
        number = float(value)
    except OverflowError:
        raise ValueError("the number is too large for a float") from None
    if not math.isfinite(number):
        raise ValueError(f"expected a finite number, got {value!r}")
    return number


def _whole(value: int, name: str) -> int:
    """Return value. Raise ValueError unless it is an integer of at least 1."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1, got {value!r}")
    return value


class PollutedAxis:
    """Track which parts of the axis [0, length] are polluted.

    _starts[i] and _ends[i] describe one polluted piece. The pieces are sorted,
    and the clean gap between two neighbors is wider than TOLERANCE.
    """

    def __init__(self, length: float = 50) -> None:
        """Start with a clean axis. The length must be a number above 0."""
        self._length = _number(length)
        if self._length <= 0:
            raise ValueError("length must be positive")
        self._starts: list[float] = []
        self._ends: list[float] = []

    def ingest(self, point: float) -> bool:
        """Pollute point - 0.5 to point + 0.5. Return True once the whole axis is polluted."""
        point = _number(point)
        return self.ingest_range(point - 0.5, point + 0.5)

    def ingest_range(self, start: float, end: float) -> bool:
        """Pollute start to end. Return True once the whole axis is polluted."""
        start, end = _number(start), _number(end)
        if start > end:
            raise ValueError("start must not be after end")
        start, end = max(start, 0.0), min(end, self._length)  # clip to the axis
        if start < end:  # a piece with no length on the axis changes nothing
            self._merge(start, end)
        return self.is_covered()

    def _merge(self, start: float, end: float) -> None:
        starts, ends = self._starts, self._ends
        # Pieces first..last-1 overlap the new one or touch it.
        first = bisect_left(ends, start - TOLERANCE)
        last = bisect_right(starts, end + TOLERANCE)
        if first < last:
            start = min(start, starts[first])
            end = max(end, ends[last - 1])
        starts[first:last] = [start]
        ends[first:last] = [end]

    def is_covered(self) -> bool:
        """Return True when the whole axis is polluted."""
        # Touching pieces are joined, so the first piece spans a covered axis.
        return (
            bool(self._starts)
            and self._starts[0] <= TOLERANCE
            and self._ends[0] >= self._length - TOLERANCE
        )

    def polluted_ranges(self) -> list[tuple[float, float]]:
        """Return the polluted pieces from left to right as (start, end) pairs."""
        return list(zip(self._starts, self._ends))

    def polluted_length(self) -> float:
        """Return the total length of the polluted pieces."""
        return math.fsum(end - start for start, end in zip(self._starts, self._ends))


class GridPollutedAxis:
    """Variant 1: every point is a multiple of 1 / steps_per_unit."""

    def __init__(self, steps_per_unit: int, length: int = 50) -> None:
        """Start with a clean axis [0, length]. Both arguments are integers of at least 1."""
        self._steps = _whole(steps_per_unit, "steps_per_unit")
        # A cell is half a step wide, so point - 0.5 and point + 0.5 are cell borders.
        self._cells = bytearray(2 * self._steps * _whole(length, "length"))
        self._clean = len(self._cells)

    def ingest(self, step: int) -> bool:
        """Pollute around the point step / steps_per_unit. Return True once all is polluted."""
        if isinstance(step, bool) or not isinstance(step, int):
            raise ValueError(f"step must be an integer, got {step!r}")
        low = max(2 * step - self._steps, 0)
        high = min(2 * step + self._steps, len(self._cells))
        for cell in range(low, high):
            if not self._cells[cell]:
                self._cells[cell] = 1
                self._clean -= 1
        return self._clean == 0


class FastPollutedAxis:
    """Variant 2: the base problem on an axis of whole length, with constant work per call."""

    def __init__(self, length: int = 50) -> None:
        """Start with a clean axis [0, length]. The length is an integer of at least 1."""
        self._cells = _whole(length, "length")
        # Cell i is [i, i + 1]. Its clean part runs from offset _low[i] to offset _high[i].
        self._low = [0.0] * self._cells
        self._high = [1.0] * self._cells
        self._clean = self._cells

    def ingest(self, point: float) -> bool:
        """Pollute point - 0.5 to point + 0.5. Return True once the whole axis is polluted."""
        start = _number(point) - 0.5
        cell = math.floor(start)
        offset = start - cell
        # The range covers offsets offset..1 of this cell and 0..offset of the next one.
        self._shrink(cell, 0.0, offset)
        self._shrink(cell + 1, offset, 1.0)
        return self._clean == 0

    def _shrink(self, cell: int, low: float, high: float) -> None:
        """Limit the clean part of the cell to the offsets low..high."""
        if not 0 <= cell < self._cells:
            return
        was_clean = self._high[cell] - self._low[cell] > TOLERANCE
        self._low[cell] = max(self._low[cell], low)
        self._high[cell] = min(self._high[cell], high)
        if was_clean and self._high[cell] - self._low[cell] <= TOLERANCE:
            self._clean -= 1

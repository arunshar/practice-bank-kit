"""Reference solution for b132: indices whose neighbors fall away on both sides."""
from __future__ import annotations

from typing import Callable, List, Optional, Sequence, Tuple

Step = Callable[[int, int], bool]


def _falls(farther: int, nearer: int) -> bool:
    return farther < nearer


def _falls_or_stays(farther: int, nearer: int) -> bool:
    return farther <= nearer


def _require_window(local_area: int) -> None:
    if local_area < 0:
        raise ValueError("local_area must not be negative")


def _left_runs(values: Sequence[int], step: Step) -> List[int]:
    """For each i, count the good steps in a row that leave i toward the left."""
    runs = [0] * len(values)
    for i in range(1, len(values)):
        if step(values[i - 1], values[i]):
            runs[i] = runs[i - 1] + 1
    return runs


def _both_runs(values: Sequence[int], step: Step) -> Tuple[List[int], List[int]]:
    # The right side is the left side of the reversed list.
    return _left_runs(values, step), _left_runs(values[::-1], step)[::-1]


def _select(raw_data: Sequence[int], local_area: int, step: Step) -> List[int]:
    _require_window(local_area)
    n = len(raw_data)
    left, right = _both_runs(raw_data, step)
    # A side needs as many good steps as it has neighbors inside the window.
    return [
        i
        for i in range(n)
        if left[i] >= min(local_area, i) and right[i] >= min(local_area, n - 1 - i)
    ]


def find_two_sided_peaks(raw_data: Sequence[int], local_area: int) -> List[int]:
    """Return, in increasing order, every index whose values strictly decrease
    away from it on both sides, up to local_area neighbors per side.

    A side with fewer neighbors uses those that exist. Raise ValueError when
    local_area is negative.
    """
    return _select(raw_data, local_area, _falls)


def find_allowing_ties(raw_data: Sequence[int], local_area: int) -> List[int]:
    """Like find_two_sided_peaks, but a value may also stay equal moving away."""
    return _select(raw_data, local_area, _falls_or_stays)


def find_without_center(raw_data: Sequence[int], local_area: int) -> List[int]:
    """Return every index whose neighbors on each side strictly decrease among
    themselves moving away. The nearest neighbor is not compared with the index.

    Raise ValueError when local_area is negative.
    """
    _require_window(local_area)
    n = len(raw_data)
    left, right = _both_runs(raw_data, _falls)
    result = []
    for i in range(n):
        # m neighbors have m - 1 steps between them, starting at the neighbor.
        need_left = min(local_area, i) - 1
        need_right = min(local_area, n - 1 - i) - 1
        # The "<= 0" tests also keep i - 1 and i + 1 inside the list.
        if (need_left <= 0 or left[i - 1] >= need_left) and (
            need_right <= 0 or right[i + 1] >= need_right
        ):
            result.append(i)
    return result


def largest_window_per_index(raw_data: Sequence[int]) -> List[Optional[int]]:
    """For each index, return the largest local_area at which it qualifies in
    find_two_sided_peaks, or None when it qualifies at every local_area.
    """
    n = len(raw_data)
    left, right = _both_runs(raw_data, _falls)
    answer: List[Optional[int]] = []
    for i in range(n):
        # A side that is good all the way to the end of the list sets no limit.
        limits = [
            run for run, size in ((left[i], i), (right[i], n - 1 - i)) if run < size
        ]
        answer.append(min(limits) if limits else None)
    return answer


class StreamingPeaks:
    """The same test as find_two_sided_peaks over values that arrive in order."""

    def __init__(self, local_area: int) -> None:
        """Raise ValueError when local_area is negative."""
        _require_window(local_area)
        self._window = local_area
        self._count = 0
        self._previous = 0
        self._rise = 0  # good steps in a row that end at the latest value
        # With a window of at least 1, at most one index can be waiting.
        self._waiting: Optional[int] = None
        self._closed = False

    def push(self, value: int) -> List[int]:
        """Take the next value and return the indices now known to qualify.

        Raise ValueError after close.
        """
        if self._closed:
            raise ValueError("the stream is closed")
        index = self._count
        ready: List[int] = []
        if index == 0 or value >= self._previous:
            # A rise or a tie ends the fall on the right of a waiting index.
            self._waiting = None
        self._rise = self._rise + 1 if index and value > self._previous else 0
        if self._window == 0:
            ready.append(index)
        elif self._rise >= min(self._window, index):
            self._waiting = index
        if self._waiting is not None and index - self._waiting == self._window:
            ready.append(self._waiting)
            self._waiting = None
        self._previous = value
        self._count += 1
        return ready

    def close(self) -> List[int]:
        """End the stream and return the remaining qualifying indices.

        Raise ValueError when the stream is already closed.
        """
        if self._closed:
            raise ValueError("the stream is already closed")
        self._closed = True
        return [] if self._waiting is None else [self._waiting]

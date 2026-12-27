"""i029: Windows that are monotonic from the center."""

from __future__ import annotations

import operator
from typing import Callable, Iterable, Optional, Sequence

SHAPES = ("peak", "valley", "either")


def _check_size(k: int, need_odd: bool = True) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be an integer of at least 1")
    if need_odd and k % 2 == 0:
        raise ValueError("k must be odd, so that the window has one middle")


def _check_values(values: Iterable[float]) -> None:
    # NaN is the only number that differs from itself.
    if any(value != value for value in values):
        raise ValueError("values must not contain NaN")


def _runs(
    values: Sequence[float], closer_wins: Callable[[float, float], bool]
) -> tuple[list[int], list[int]]:
    """Return (left, right) run lengths for each position.

    left[i] counts the steps we can walk left from i while
    closer_wins(value nearer to i, value farther from i) holds.
    right[i] is the same count for a walk to the right.
    """
    n = len(values)
    left = [0] * n
    right = [0] * n
    for i in range(1, n):
        if closer_wins(values[i], values[i - 1]):
            left[i] = left[i - 1] + 1
    for i in range(n - 2, -1, -1):
        if closer_wins(values[i], values[i + 1]):
            right[i] = right[i + 1] + 1
    return left, right


def center_peak_windows(values: Sequence[float], k: int) -> list[bool]:
    """Return one boolean per full window of odd size k, from left to right.

    A window is True when its values strictly rise up to the middle value
    and strictly fall after it. Raise ValueError for a bad k or a NaN value.
    """
    _check_size(k)
    return offset_peak_windows(values, k, k // 2)


def center_shape_windows(
    values: Sequence[float], k: int, shape: str = "peak", strict: bool = True
) -> list[bool]:
    """Return one boolean per full window of odd size k, from left to right.

    shape is "peak" (values go down away from the middle), "valley" (values
    go up away from the middle) or "either". When strict is False, equal
    neighbors are allowed. Raise ValueError for a bad k, shape or NaN value.
    """
    _check_size(k)
    _check_values(values)
    if shape not in SHAPES:
        raise ValueError(f"shape must be one of {SHAPES}")
    half = k // 2
    comparisons = []
    if shape in ("peak", "either"):
        comparisons.append(operator.gt if strict else operator.ge)
    if shape in ("valley", "either"):
        comparisons.append(operator.lt if strict else operator.le)

    result = [False] * max(0, len(values) - k + 1)
    for closer_wins in comparisons:
        left, right = _runs(values, closer_wins)
        for start in range(len(result)):
            middle = start + half
            # The whole window must follow one shape, so test each shape alone.
            if left[middle] >= half and right[middle] >= half:
                result[start] = True
    return result


def center_max_windows(values: Sequence[float], k: int) -> list[bool]:
    """Return one boolean per full window of odd size k, from left to right.

    A window is True when its middle value is strictly larger than every
    other value in it. Raise ValueError for a bad k or a NaN value.
    """
    _check_size(k)
    _check_values(values)
    n = len(values)
    half = k // 2
    # Nearest position on each side whose value is at least values[i].
    # Equal values block each other, so each side needs its own pass.
    blocker_left = [-1] * n
    blocker_right = [n] * n
    waiting: list[int] = []  # positions that have not met a blocker yet
    for i in range(n):
        while waiting and values[waiting[-1]] <= values[i]:
            blocker_right[waiting.pop()] = i
        waiting.append(i)
    waiting.clear()
    for i in range(n - 1, -1, -1):
        while waiting and values[waiting[-1]] <= values[i]:
            blocker_left[waiting.pop()] = i
        waiting.append(i)
    return [
        blocker_left[middle] < middle - half and blocker_right[middle] > middle + half
        for middle in range(half, n - half)
    ]


def offset_peak_windows(values: Sequence[float], k: int, center: int) -> list[bool]:
    """Return one boolean per full window of size k, from left to right.

    center is the offset of the center inside the window, from 0 to k - 1.
    A window is True when its values strictly rise up to the center and
    strictly fall after it. Raise ValueError for a bad k, center or NaN value.
    """
    _check_size(k, need_odd=False)
    if isinstance(center, bool) or not isinstance(center, int) or not 0 <= center < k:
        raise ValueError("center must be an integer from 0 to k - 1")
    _check_values(values)
    left, right = _runs(values, operator.gt)
    before, after = center, k - 1 - center
    return [
        left[start + center] >= before and right[start + center] >= after
        for start in range(len(values) - k + 1)
    ]


def center_peak_positions(values: Sequence[float], k: int) -> list[bool]:
    """Return one boolean per position, for a window of odd size k around it.

    The window is cut at the ends of the list. The result is True when the
    values that exist strictly fall on both sides as you walk away from the
    position. Raise ValueError for a bad k or a NaN value.
    """
    _check_size(k)
    _check_values(values)
    n = len(values)
    half = k // 2
    left, right = _runs(values, operator.gt)
    return [
        left[i] >= min(half, i) and right[i] >= min(half, n - 1 - i) for i in range(n)
    ]


class CenterPeakStream:
    """Answer the base question for the latest k values of a stream.

    Raise ValueError when k is not an odd integer of at least 1.
    """

    def __init__(self, k: int) -> None:
        _check_size(k)
        self._k = k
        self._half = k // 2
        self._seen = 0
        self._previous: float = 0
        self._rise = 0  # strict rises just before the current fall
        self._fall = 0  # strict falls that end at the latest value

    def add(self, value: float) -> Optional[bool]:
        """Add a value. Return None until k values have arrived.

        After that, return True when the latest k values strictly rise up to
        their middle value and strictly fall after it. Raise ValueError for
        a NaN value, and leave the stream unchanged.
        """
        _check_values((value,))
        if self._seen:
            if value > self._previous:
                # A rise after a fall starts a new climb.
                self._rise = 1 if self._fall else self._rise + 1
                self._fall = 0
            elif value < self._previous:
                self._fall += 1
            else:
                self._rise = self._fall = 0
        self._previous = value
        self._seen += 1
        if self._seen < self._k:
            return None
        if self._half == 0:
            return True
        # The fall must start exactly at the middle of the window.
        return self._fall == self._half and self._rise >= self._half


def count_center_peaks(values: Sequence[float], sizes: Sequence[int]) -> list[int]:
    """Return, for each odd window size, how many full windows are True.

    A window is True under the same rule as in center_peak_windows. Raise
    ValueError for a bad size or a NaN value.
    """
    for k in sizes:
        _check_size(k)
    _check_values(values)
    n = len(values)
    left, right = _runs(values, operator.gt)
    # at_least[h] = positions with h good steps on both sides.
    at_least = [0] * (n + 1)
    for a, b in zip(left, right):
        at_least[min(a, b)] += 1
    for h in range(n - 1, -1, -1):
        at_least[h] += at_least[h + 1]
    return [at_least[k // 2] if k // 2 <= n else 0 for k in sizes]

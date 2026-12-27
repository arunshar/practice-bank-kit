"""m058: Peak and final rating from a list of changes."""
from __future__ import annotations

from collections.abc import Iterable

START_RATING = 1500


def _check_int(value: object, name: str) -> int:
    """Return value when it is a plain integer, and raise ValueError otherwise."""
    # bool is a subclass of int in Python, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    return value


def rating_summary(diffs: Iterable[int], start: int = START_RATING) -> tuple[int, int]:
    """Return (peak, final) after applying every change in order.

    The starting rating counts toward the peak. An empty input returns (start, start).
    Raise ValueError when start or any change is not a plain integer.
    """
    rating = peak = _check_int(start, "start")
    for diff in diffs:
        rating += _check_int(diff, "diff")
        if rating > peak:
            peak = rating
    return peak, rating


def peak_after_first_change(diffs: Iterable[int], start: int = START_RATING) -> int:
    """Return the highest rating held after at least one change.

    The starting rating does not count. Raise ValueError when there are no changes,
    or when start or any change is not a plain integer.
    """
    rating = _check_int(start, "start")
    peak: int | None = None  # None means that no change has been applied yet.
    for diff in diffs:
        rating += _check_int(diff, "diff")
        if peak is None or rating > peak:
            peak = rating
    if peak is None:
        raise ValueError("at least one change is required")
    return peak


def peak_position(diffs: Iterable[int], start: int = START_RATING) -> int:
    """Return how many changes had been applied when the peak was first held.

    Return 0 when the starting rating is the peak. The earliest position wins a tie.
    Raise ValueError when start or any change is not a plain integer.
    """
    rating = peak = _check_int(start, "start")
    position = 0
    for applied, diff in enumerate(diffs, start=1):
        rating += _check_int(diff, "diff")
        if rating > peak:  # The strict test keeps the earliest position on a tie.
            peak = rating
            position = applied
    return position


def largest_drop(diffs: Iterable[int], start: int = START_RATING) -> int:
    """Return the largest fall from any rating to the same or a later rating.

    The starting rating counts, and the result is at least 0.
    Raise ValueError when start or any change is not a plain integer.
    """
    rating = peak = _check_int(start, "start")
    drop = 0
    for diff in diffs:
        rating += _check_int(diff, "diff")
        peak = max(peak, rating)
        drop = max(drop, peak - rating)
    return drop


class RatingTracker:
    """Accept changes one at a time and report the current and highest rating.

    The starting rating counts toward the peak. Raise ValueError when start is not
    a plain integer.
    """

    def __init__(self, start: int = START_RATING) -> None:
        self._current = self._peak = _check_int(start, "start")

    def apply(self, diff: int) -> int:
        """Apply one change and return the new rating.

        Raise ValueError when diff is not a plain integer, and keep the earlier state.
        """
        self._current += _check_int(diff, "diff")
        self._peak = max(self._peak, self._current)
        return self._current

    @property
    def current(self) -> int:
        """Return the rating after every change applied so far."""
        return self._current

    @property
    def peak(self) -> int:
        """Return the highest rating held so far."""
        return self._peak

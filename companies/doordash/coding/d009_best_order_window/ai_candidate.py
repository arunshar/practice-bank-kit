"""Find the start day of the best run of consecutive days.

The module covers the base question, its five variants and the "at least" follow-up.
The list functions take linear time, and the live tracker does constant work per day.
"""
from __future__ import annotations

import sqlite3
from collections import deque
from collections.abc import Iterable, Sequence
from datetime import date, datetime, timedelta


def _is_whole_number(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_length(length: int) -> None:
    if not _is_whole_number(length) or length < 1:
        raise ValueError(f"length must be a positive whole number, got {length!r}")


def _validate_total(value: int) -> None:
    if not _is_whole_number(value):
        raise ValueError(f"daily totals must be whole numbers, got {value!r}")


def _validate(values: Sequence[int], length: int) -> None:
    _validate_length(length)
    for value in values:
        _validate_total(value)


def _run_sums(values: Sequence[int], length: int) -> list[int]:
    """Return the sum of every full run, ordered by start day."""
    if length > len(values):
        return []
    current = sum(values[:length])
    sums = [current]
    for entering in range(length, len(values)):
        current += values[entering] - values[entering - length]
        sums.append(current)
    return sums


def best_run_start_day(values: Sequence[int], length: int) -> int | None:
    """Return the 1-based start day of the best run, or None if no run fits."""
    _validate(values, length)
    sums = _run_sums(values, length)
    if not sums:
        return None
    # list.index returns the first match, so the earliest start wins a tie.
    return sums.index(max(sums)) + 1


def all_best_run_start_days(values: Sequence[int], length: int) -> list[int]:
    """Return every 1-based start day whose run reaches the largest sum."""
    _validate(values, length)
    sums = _run_sums(values, length)
    if not sums:
        return []
    best = max(sums)
    return [day for day, run_sum in enumerate(sums, start=1) if run_sum == best]


def best_run_start_date(rows: Iterable[tuple[date, int]], length: int) -> date | None:
    """Return the start date of the best run of calendar days, or None if no run fits."""
    _validate_length(length)
    totals: dict[date, int] = {}
    for day, total in rows:
        if not isinstance(day, date) or isinstance(day, datetime):
            raise ValueError(f"expected a datetime.date, got {day!r}")
        _validate_total(total)
        totals[day] = total
    if not totals:
        return None

    first = min(totals)
    span = (max(totals) - first).days + 1
    # Missing dates count as zero, so list positions line up with the calendar.
    calendar = [totals.get(first + timedelta(days=offset), 0) for offset in range(span)]
    start_day = best_run_start_day(calendar, length)
    if start_day is None:
        return None
    return first + timedelta(days=start_day - 1)


class BestRunTracker:
    """Report the best start day so far while totals arrive one day at a time."""

    def __init__(self, length: int) -> None:
        _validate_length(length)
        self._length = length
        self._window: deque[int] = deque()
        self._day = 0
        self._best_sum: int | None = None
        self._best_start: int | None = None

    def add(self, value: int) -> None:
        """Record the total for the next day."""
        _validate_total(value)
        self._day += 1
        self._window.append(value)
        if len(self._window) > self._length:
            self._window.popleft()
        if len(self._window) < self._length:
            return
        window_sum = sum(self._window)
        if self._best_sum is None or window_sum > self._best_sum:
            self._best_sum = window_sum
            self._best_start = self._day - self._length + 1

    def best_start_day(self) -> int | None:
        """Return the 1-based start day of the best run so far, or None if no run fits yet."""
        return self._best_start


_MAX_SQLITE_INTEGER = 2 ** 63 - 1

_BEST_RUN_QUERY = """
WITH runs AS (
    SELECT day,
           SUM(total) OVER (
               ORDER BY day
               ROWS BETWEEN CURRENT ROW AND :following FOLLOWING
           ) AS run_total
    FROM daily_totals
)
SELECT day
FROM runs
WHERE day <= (SELECT MAX(day) FROM daily_totals) - :length
ORDER BY run_total DESC, day ASC
LIMIT 1
"""


def best_run_start_day_sql(connection: sqlite3.Connection, length: int) -> int | None:
    """Return the start day of the best run in daily_totals, or None if no run fits."""
    _validate_length(length)
    if length > _MAX_SQLITE_INTEGER:
        return None
    row = connection.execute(
        _BEST_RUN_QUERY, {"following": length - 1, "length": length}
    ).fetchone()
    return row[0] if row else None


def best_run_of_at_least(values: Sequence[int], length: int) -> tuple[int, int] | None:
    """Return the 1-based first and last day of the best run of `length` days or more."""
    _validate(values, length)
    if length > len(values):
        return None

    prefix = [0]
    for value in values:
        prefix.append(prefix[-1] + value)

    lowest = 0  # index of the smallest prefix sum among the allowed starts
    best_sum: int | None = None
    best_run: tuple[int, int] | None = None
    for end in range(length, len(prefix)):
        if prefix[end - length] < prefix[lowest]:
            lowest = end - length
        run_sum = prefix[end] - prefix[lowest]
        if best_sum is None or run_sum > best_sum:
            best_sum = run_sum
            best_run = (lowest + 1, end)
    return best_run


def best_run_start_days_any_length(values: Sequence[int]) -> list[int]:
    """Return every 1-based start day of a run of any length that reaches the largest sum."""
    for value in values:
        _validate_total(value)
    if not values:
        return []

    sums_from: list[int] = []
    following = 0
    for value in reversed(values):
        following = value + max(following, 0)
        sums_from.append(following)
    sums_from.reverse()

    best = max(sums_from)
    return [day for day, run_sum in enumerate(sums_from, start=1) if run_sum == best]

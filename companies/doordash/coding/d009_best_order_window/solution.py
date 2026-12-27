"""Reference solution for d009: start day of the best run of days."""
from __future__ import annotations

import sqlite3
from collections import deque
from collections.abc import Iterable, Sequence
from datetime import date, datetime, timedelta


def _check_length(length: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(length, bool) or not isinstance(length, int) or length < 1:
        raise ValueError(f"length must be a whole number of at least 1, got {length!r}")


def _check_total(value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"each total must be a whole number, got {value!r}")


def _check_input(values: Sequence[int], length: int) -> None:
    _check_length(length)
    for value in values:
        _check_total(value)


def best_run_start_day(values: Sequence[int], length: int) -> int | None:
    """Return the 1-based start day of the run with the largest sum, or None if no run fits."""
    _check_input(values, length)
    if length > len(values):
        return None

    # Start from the first real run. Starting from 0 would fail on all-negative data.
    running = sum(values[day] for day in range(length))
    best_sum = running
    best_start = 0
    for start in range(1, len(values) - length + 1):
        # Day start - 1 leaves the run, and day start + length - 1 enters it.
        running += values[start + length - 1] - values[start - 1]
        if running > best_sum:  # A strict comparison keeps the earliest start on a tie.
            best_sum = running
            best_start = start
    return best_start + 1


def all_best_run_start_days(values: Sequence[int], length: int) -> list[int]:
    """Variant 1: Return every 1-based start day that reaches the largest sum, smallest day first."""
    _check_input(values, length)
    if length > len(values):
        return []
    running = sum(values[day] for day in range(length))
    best_sum = running
    starts = [1]
    for start in range(1, len(values) - length + 1):
        running += values[start + length - 1] - values[start - 1]
        if running > best_sum:
            best_sum = running
            starts = [start + 1]
        elif running == best_sum:
            starts.append(start + 1)
    return starts


def best_run_start_date(rows: Iterable[tuple[date, int]], length: int) -> date | None:
    """Variant 2: Return the first date of the best run of calendar days, or None if no run fits."""
    _check_length(length)
    totals: dict[date, int] = {}
    for day, total in rows:
        # datetime is a subclass of date, and mixing the two breaks comparisons.
        if not isinstance(day, date) or isinstance(day, datetime):
            raise ValueError(f"each row needs a plain date, got {day!r}")
        _check_total(total)
        totals[day] = totals.get(day, 0) + total
    if not totals:
        return None
    first, last = min(totals), max(totals)
    # Fill the calendar so that a position in the list is a real day offset.
    filled = [totals.get(first + timedelta(days=offset), 0)
              for offset in range((last - first).days + 1)]
    start_day = best_run_start_day(filled, length)
    return None if start_day is None else first + timedelta(days=start_day - 1)


class BestRunTracker:
    """Variant 3: totals arrive one day at a time."""

    def __init__(self, length: int) -> None:
        _check_length(length)
        self._length = length
        self._recent: deque[int] = deque()  # the totals of the current run
        self._running = 0
        self._days_seen = 0
        self._best_sum: int | None = None
        self._best_start: int | None = None

    def add(self, value: int) -> None:
        """Record the total of the next day."""
        _check_total(value)
        self._days_seen += 1
        self._recent.append(value)
        self._running += value
        if len(self._recent) > self._length:
            self._running -= self._recent.popleft()
        if len(self._recent) == self._length and (
                self._best_sum is None or self._running > self._best_sum):
            self._best_sum = self._running
            self._best_start = self._days_seen - self._length + 1

    def best_start_day(self) -> int | None:
        """Return the 1-based start day of the best run so far, or None if no run fits yet."""
        return self._best_start


_SQLITE_MAX_INT = 2 ** 63 - 1

_BEST_RUN_SQL = """
WITH runs AS (
    SELECT day,
           SUM(total) OVER w AS run_total,
           COUNT(*)   OVER w AS days_in_run
    FROM daily_totals
    WINDOW w AS (ORDER BY day ROWS BETWEEN CURRENT ROW AND :days_after FOLLOWING)
)
SELECT day
FROM runs
WHERE days_in_run = :length      -- drop the short runs at the end of the data
ORDER BY run_total DESC, day     -- the earliest day wins a tie
LIMIT 1
"""


def best_run_start_day_sql(connection: sqlite3.Connection, length: int) -> int | None:
    """Variant 4: Return the start day of the best run in daily_totals, or None if no run fits."""
    _check_length(length)
    if length > _SQLITE_MAX_INT:  # sqlite3 cannot bind it, and no table has that many rows
        return None
    row = connection.execute(
        _BEST_RUN_SQL, {"days_after": length - 1, "length": length}).fetchone()
    return None if row is None else row[0]


def best_run_of_at_least(values: Sequence[int], length: int) -> tuple[int, int] | None:
    """Follow-up 1: Return the 1-based first and last day of the best run of length days or more, or None."""
    _check_input(values, length)
    if length > len(values):
        return None
    total_to_end = sum(values[day] for day in range(length - 1))
    total_before_start = 0   # sum of the days before the candidate start
    lowest_before = 0        # smallest such sum among the starts allowed so far
    lowest_start = 0
    best_sum: int | None = None
    best = (0, 0)
    for end in range(length - 1, len(values)):
        total_to_end += values[end]
        start = end - length + 1  # the newest start that this end allows
        if start > 0:
            total_before_start += values[start - 1]
            if total_before_start < lowest_before:
                lowest_before = total_before_start
                lowest_start = start
        run_sum = total_to_end - lowest_before
        # lowest_start never moves back, so a strict comparison keeps the earliest run on a tie.
        if best_sum is None or run_sum > best_sum:
            best_sum = run_sum
            best = (lowest_start, end)
    return best[0] + 1, best[1] + 1


def best_run_start_days_any_length(values: Sequence[int]) -> list[int]:
    """Variant 5: Return every 1-based day that starts a run of any length with the largest sum, smallest day first."""
    for value in values:
        _check_total(value)
    best_sum: int | None = None
    starts: list[int] = []
    from_here = 0  # the largest sum of a run that starts at the current position
    for start in range(len(values) - 1, -1, -1):
        # Extend into the later days only when they add something.
        from_here = values[start] + max(from_here, 0)
        if best_sum is None or from_here > best_sum:
            best_sum = from_here
            starts = [start + 1]
        elif from_here == best_sum:
            starts.append(start + 1)
    starts.reverse()  # the days were collected from last to first
    return starts

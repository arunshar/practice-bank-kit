"""j061: print the calendar of a month without using any date library.

Weekdays are found by counting the days elapsed since Monday, 1 January 1900.
"""

from __future__ import annotations

import sys

WEEKDAY_NAMES: tuple[str, ...] = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")
MONTH_NAMES: tuple[str, ...] = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)
MONTH_LENGTHS: tuple[int, ...] = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
MIN_YEAR = 1900
MAX_YEAR = 9999
WIDTH = 27


def _require_int(value: int, name: str) -> None:
    """Reject anything that is not a plain integer."""
    if type(value) is not int:
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _validate_year_month(year: int, month: int) -> None:
    """Raise ValueError if the year or month is outside the supported limits."""
    _require_int(year, "year")
    _require_int(month, "month")
    if not MIN_YEAR <= year <= MAX_YEAR:
        raise ValueError(f"year out of range: {year}")
    if not 1 <= month <= 12:
        raise ValueError(f"month out of range: {month}")


def is_leap_year(year: int) -> bool:
    """Return True if the year is a leap year."""
    _require_int(year, "year")
    if year < MIN_YEAR:
        raise ValueError(f"year out of range: {year}")
    return year % 400 == 0 or (year % 4 == 0 and year % 100 != 0)


def days_in_month(year: int, month: int) -> int:
    """Return the number of days in the month."""
    _validate_year_month(year, month)
    if month == 2 and is_leap_year(year):
        return 29
    return MONTH_LENGTHS[month - 1]


def _leaps_before(year: int) -> int:
    """Count the leap years strictly before the given year."""
    previous = year - 1
    return previous // 4 - previous // 100 + previous // 400


def _weekday_index(year: int, month: int, day: int) -> int:
    """Return the weekday of a valid date, with Sunday as 0."""
    elapsed = 365 * (year - MIN_YEAR) + _leaps_before(year) - _leaps_before(MIN_YEAR)
    elapsed += sum(MONTH_LENGTHS[: month - 1])
    if month >= 2 and is_leap_year(year):
        elapsed += 1
    elapsed += day - 1
    return (elapsed + 1) % 7


def day_of_week(year: int, month: int, day: int) -> str:
    """Return the three-letter day name of the date."""
    last = days_in_month(year, month)
    _require_int(day, "day")
    if not 1 <= day <= last:
        raise ValueError(f"day out of range: {day}")
    return WEEKDAY_NAMES[_weekday_index(year, month, day)]


def _render(year: int, month: int, start: int) -> str:
    """Lay out the month with the weekday index `start` as the left column."""
    total = days_in_month(year, month)
    offset = _weekday_index(year, month, 1) - start
    cells = ["   "] * offset + [str(day).rjust(3) for day in range(1, total + 1)]

    lines = [
        f"{MONTH_NAMES[month - 1]} {year}".center(WIDTH).rstrip(),
        " ".join(WEEKDAY_NAMES[start:] + WEEKDAY_NAMES[:start]),
    ]
    for i in range(0, len(cells), 7):
        lines.append(" ".join(cells[i : i + 7]))
    return "\n".join(lines)


def month_calendar(year: int, month: int) -> str:
    """Return the Sunday-first calendar of the month, without a final newline."""
    return _render(year, month, 0)


def month_calendar_starting(year: int, month: int, first_day: str) -> str:
    """Return the calendar of the month with `first_day` as the left column."""
    if first_day not in WEEKDAY_NAMES:
        raise ValueError(f"unknown weekday: {first_day!r}")
    return _render(year, month, WEEKDAY_NAMES.index(first_day))


def calendar_from_line(line: str) -> str:
    """Parse a 'year month' line and return that month's calendar."""
    tokens = line.split()
    if len(tokens) != 2 or not all(t.isascii() and t.isdigit() for t in tokens):
        raise ValueError(f"expected 'year month', got {line!r}")
    year, month = map(int, tokens)
    return month_calendar(year, month)


if __name__ == "__main__":
    print(calendar_from_line(sys.stdin.readline()))

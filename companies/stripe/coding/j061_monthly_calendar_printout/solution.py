"""j061: print a monthly calendar without date libraries."""

from __future__ import annotations

import sys

# Three-letter day names, Sunday first. Weekday results use these strings.
WEEKDAY_NAMES: tuple[str, ...] = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")
MONTH_NAMES: tuple[str, ...] = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)
TITLE_WIDTH = 27  # Width of one full week line.
FIRST_YEAR = 1900
LAST_YEAR = 9999

_MONTH_LENGTHS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
_DIGITS = frozenset("0123456789")


def _check_int(value: int, low: int, high: int, label: str) -> None:
    """Raise ValueError unless value is a plain int inside [low, high]."""
    if not isinstance(value, int) or isinstance(value, bool) or not low <= value <= high:
        raise ValueError(f"{label} must be an integer from {low} to {high}, got {value!r}")


def is_leap_year(year: int) -> bool:
    """Return True when the year (1900 to 9999) has a 29 February."""
    _check_int(year, FIRST_YEAR, LAST_YEAR, "year")
    return (year % 4 == 0 and year % 100 != 0) or year % 400 == 0


def days_in_month(year: int, month: int) -> int:
    """Return the number of days in the given month of the given year."""
    _check_int(year, FIRST_YEAR, LAST_YEAR, "year")
    _check_int(month, 1, 12, "month")
    if month == 2 and is_leap_year(year):
        return 29
    return _MONTH_LENGTHS[month - 1]


def _leap_years_through(year: int) -> int:
    """Count the leap years from year 1 to the given year, inclusive."""
    return year // 4 - year // 100 + year // 400


def _weekday_index(year: int, month: int, day: int) -> int:
    """Return 0 for Sunday through 6 for Saturday. Inputs are already valid."""
    whole_years = 365 * (year - FIRST_YEAR)
    leap_days = _leap_years_through(year - 1) - _leap_years_through(FIRST_YEAR - 1)
    this_year = sum(days_in_month(year, m) for m in range(1, month))
    elapsed = whole_years + leap_days + this_year + (day - 1)
    return (1 + elapsed) % 7  # 1 January 1900 was a Monday, which is index 1.


def day_of_week(year: int, month: int, day: int) -> str:
    """Return the day name of the date, from "Sun" to "Sat".

    Raise ValueError when the date does not exist or the year is out of range.
    """
    last_day = days_in_month(year, month)  # Also validates year and month.
    _check_int(day, 1, last_day, "day")
    return WEEKDAY_NAMES[_weekday_index(year, month, day)]


def _render(year: int, month: int, first_column: int) -> str:
    """Build the calendar text. first_column is the weekday index on the left."""
    length = days_in_month(year, month)
    lead = (_weekday_index(year, month, 1) - first_column) % 7
    cells = ["   "] * lead + [f"{day:>3}" for day in range(1, length + 1)]

    title = f"{MONTH_NAMES[month - 1]} {year}".center(TITLE_WIDTH).rstrip()
    header = " ".join(WEEKDAY_NAMES[first_column:] + WEEKDAY_NAMES[:first_column])
    # No blank cells follow the last day, so a week line never ends with a space.
    weeks = [" ".join(cells[i:i + 7]) for i in range(0, len(cells), 7)]
    return "\n".join([title, header, *weeks])


def month_calendar(year: int, month: int) -> str:
    """Return the calendar of the month as lines joined by newlines.

    The text has no final newline. Weeks start on Sunday.
    """
    return _render(year, month, 0)


def month_calendar_starting(year: int, month: int, first_day: str) -> str:
    """Return the month's calendar with first_day as the leftmost column.

    first_day is one of WEEKDAY_NAMES. Raise ValueError for any other value.
    """
    if first_day not in WEEKDAY_NAMES:
        raise ValueError(f"first_day must be one of {WEEKDAY_NAMES}, got {first_day!r}")
    return _render(year, month, WEEKDAY_NAMES.index(first_day))


def calendar_from_line(line: str) -> str:
    """Return the calendar for an input line of the form 'year month'.

    Raise ValueError when the line is not two numbers inside the limits.
    """
    parts = line.split()
    if len(parts) != 2 or not all(set(part) <= _DIGITS for part in parts):
        raise ValueError(f"expected 'year month', got {line!r}")
    return month_calendar(int(parts[0]), int(parts[1]))


if __name__ == "__main__":
    print(calendar_from_line(sys.stdin.readline()))

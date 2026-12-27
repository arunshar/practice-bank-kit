"""p029: Classify the gap between two dates against one month."""

from __future__ import annotations

from datetime import date

EXACTLY_ONE_MONTH = "EXACTLY_ONE_MONTH"
WITHIN_ONE_MONTH = "WITHIN_ONE_MONTH"
OVER_ONE_MONTH = "OVER_ONE_MONTH"

_ASCII_DIGITS = frozenset("0123456789")
_MONTH_LENGTHS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def _is_date_shape(text: object) -> bool:
    """Return True when text looks like YYYY-MM-DD with ASCII digits only."""
    return (
        isinstance(text, str)
        and len(text) == 10
        and text[4] == "-"
        and text[7] == "-"
        and all(ch in _ASCII_DIGITS for ch in text[:4] + text[5:7] + text[8:])
    )


def _days_in_month(year: int, month: int) -> int:
    """Return the number of days in the given Gregorian month.

    Raise ValueError when year is below 1 or month is outside 1 to 12.
    """
    # Without this check, month 0 would silently read the December entry.
    if year < 1 or not 1 <= month <= 12:
        raise ValueError(f"no such month: year {year}, month {month}")
    is_leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    return 29 if month == 2 and is_leap else _MONTH_LENGTHS[month - 1]


def _parse_date(text: str) -> tuple[int, int, int]:
    """Return (year, month, day) for a YYYY-MM-DD string.

    Raise ValueError when the text has another shape or names no real
    Gregorian date. The first valid year is 0001.
    """
    if not _is_date_shape(text):
        raise ValueError(f"expected YYYY-MM-DD, got {text!r}")
    year, month, day = int(text[:4]), int(text[5:7]), int(text[8:])
    if not 1 <= day <= _days_in_month(year, month):
        raise ValueError(f"no such date: {text!r}")
    return year, month, day


def _ordered_pair(
    date1: str, date2: str
) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    first, second = _parse_date(date1), _parse_date(date2)
    if first > second:
        raise ValueError("date1 must not be later than date2")
    return first, second


def _label(position: int) -> str:
    """Turn a negative, zero or positive position into its label."""
    if position == 0:
        return EXACTLY_ONE_MONTH
    return WITHIN_ONE_MONTH if position < 0 else OVER_ONE_MONTH


def classify(date1: str, date2: str) -> str:
    """Return the label for the gap from date1 to date2 under the base rule.

    Raise ValueError for a bad date or for date1 later than date2.
    """
    return _label(compare_to_months(date1, date2, 1))


def classify_lines(text: str) -> str:
    """Return the base label for input text that holds one date per line.

    Blank lines and spaces around a date are ignored. Raise ValueError unless
    exactly two dates remain.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) != 2:
        raise ValueError("expected exactly two lines with one date each")
    return classify(lines[0], lines[1])


def classify_fixed_days(date1: str, date2: str, month_days: int = 30) -> str:
    """Return the label when one month means exactly `month_days` days.

    Raise ValueError for a bad date, for date1 later than date2, or for
    `month_days` that is not an integer of at least 1.
    """
    if (
        not isinstance(month_days, int)
        or isinstance(month_days, bool)
        or month_days < 1
    ):
        raise ValueError("month_days must be an integer of at least 1")
    first, second = _ordered_pair(date1, date2)
    elapsed = (date(*second) - date(*first)).days
    return _label(elapsed - month_days)


def classify_month_end(date1: str, date2: str) -> str:
    """Return the label when a missing day falls back to the month's last day.

    One month after January 31 is then the last day of February. Raise
    ValueError for a bad date or for date1 later than date2.
    """
    (y1, m1, d1), (y2, m2, d2) = _ordered_pair(date1, date2)
    next_year, next_month = (y1 + 1, 1) if m1 == 12 else (y1, m1 + 1)
    target = (next_year, next_month, min(d1, _days_in_month(next_year, next_month)))
    actual = (y2, m2, d2)
    return _label((actual > target) - (actual < target))


def classify_any_order(date1: str, date2: str) -> str:
    """Return the base label for two dates that may arrive in any order."""
    if _parse_date(date1) > _parse_date(date2):
        date1, date2 = date2, date1
    return classify(date1, date2)


def compare_to_months(date1: str, date2: str, months: int) -> int:
    """Return -1, 0 or 1 when the gap is under, equal to or over `months`.

    The year and month fields decide first, and the day fields decide only
    when the two months are exactly `months` apart. Raise ValueError for a
    bad date, for date1 later than date2, or for `months` that is not an
    integer of at least 1.
    """
    if not isinstance(months, int) or isinstance(months, bool) or months < 1:
        raise ValueError("months must be an integer of at least 1")
    (y1, m1, d1), (y2, m2, d2) = _ordered_pair(date1, date2)
    # Months are numbered on one line, so a year boundary needs no special case.
    # Tuples compare the month number first and the day only on a tie.
    target = (12 * y1 + m1 + months, d1)
    actual = (12 * y2 + m2, d2)
    return (actual > target) - (actual < target)


def classify_with_library(date1: str, date2: str) -> str:
    """Return the base label, with datetime.date reading and checking the dates.

    Raise ValueError for a bad date or for date1 later than date2.
    """
    # fromisoformat also accepts 20260115 and week dates since Python 3.11,
    # so the fixed shape still needs its own check.
    if not (_is_date_shape(date1) and _is_date_shape(date2)):
        raise ValueError("expected YYYY-MM-DD")
    first, second = date.fromisoformat(date1), date.fromisoformat(date2)
    if first > second:
        raise ValueError("date1 must not be later than date2")
    month_gap = 12 * (second.year - first.year) + second.month - first.month
    if month_gap != 1:
        return WITHIN_ONE_MONTH if month_gap == 0 else OVER_ONE_MONTH
    return _label(second.day - first.day)

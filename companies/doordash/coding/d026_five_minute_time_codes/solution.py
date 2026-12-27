"""d026: integer DHHMM codes for the five-minute marks between two day-times."""

import re
from typing import List

_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MINUTES_PER_DAY = 24 * 60
_MINUTES_PER_WEEK = 7 * _MINUTES_PER_DAY
_MARK = 5
# [0-9] is used on purpose, because \d also matches digits of other scripts.
_DAY_TIME = re.compile(r"([A-Za-z]{3}) ([0-9]{1,2}):([0-9]{2}) (AM|PM)")


def _parse(text: str) -> int:
    """Return the minutes from Monday 12:00 AM to the day-time in text."""
    match = _DAY_TIME.fullmatch(text) if isinstance(text, str) else None
    if match is None:
        raise ValueError(f"expected text like 'Mon 10:00 AM', got {text!r}")
    day_name, hour_text, minute_text, half = match.groups()
    if day_name not in _DAYS:
        raise ValueError(f"unknown day {day_name!r}")
    hour, minute = int(hour_text), int(minute_text)
    if not 1 <= hour <= 12:
        raise ValueError(f"hour must be from 1 to 12, got {hour}")
    if minute > 59:
        raise ValueError(f"minute must be from 00 to 59, got {minute}")
    # 12 AM is hour 0 and 12 PM is hour 12, so 12 counts as 0 in each half.
    hour_24 = hour % 12 + (12 if half == "PM" else 0)
    return _DAYS.index(day_name) * _MINUTES_PER_DAY + hour_24 * 60 + minute


def _to_code(minutes: int) -> int:
    """Return the DHHMM code. Minutes past Sunday wrap around to Monday."""
    day, minute_of_day = divmod(minutes % _MINUTES_PER_WEEK, _MINUTES_PER_DAY)
    hour, minute = divmod(minute_of_day, 60)
    return (day + 1) * 10000 + hour * 100 + minute


def _from_code(code: int) -> int:
    """Return the minutes from Monday 12:00 AM for a DHHMM code."""
    if isinstance(code, bool) or not isinstance(code, int):
        raise ValueError(f"code must be an integer, got {code!r}")
    day, clock = divmod(code, 10000)
    hour, minute = divmod(clock, 100)
    if not (1 <= day <= 7 and hour <= 23 and minute <= 59):
        raise ValueError(f"{code} is not a DHHMM code")
    return (day - 1) * _MINUTES_PER_DAY + hour * 60 + minute


def _length(start_minute: int, end_minute: int) -> int:
    """Return the minutes from start forward to end, from 0 to 10079."""
    return (end_minute - start_minute) % _MINUTES_PER_WEEK


def encode_day_time(text: str) -> int:
    """Return the DHHMM integer for text such as "Mon 10:00 AM".

    D is 1 for Mon to 7 for Sun, and HHMM is the 24-hour time. The minute is
    not rounded. Raise ValueError if text does not have this exact form.
    """
    return _to_code(_parse(text))


def five_minute_codes(start: str, end: str) -> List[int]:
    """Return the DHHMM codes of all five-minute marks from start to end.

    Marks are the clock minutes 00, 05, ..., 55. Both ends are included when
    they are marks. An end earlier in the week than start is in the next week,
    and equal ends are a single moment. Codes come back in time order. Raise
    ValueError for a badly formed day-time.
    """
    first = _parse(start)
    last = first + _length(first, _parse(end))  # may run past Sunday
    first_mark = first + -first % _MARK  # round up to a mark
    return [_to_code(minute) for minute in range(first_mark, last + 1, _MARK)]


def five_minute_codes_without_wrap(start: str, end: str) -> List[int]:
    """Return the DHHMM codes of the marks from start to end, never passing Sunday.

    When end is earlier in the week than start, the last code is the last mark
    on Sunday. Otherwise the result equals five_minute_codes(start, end).
    Raise ValueError for a badly formed day-time.
    """
    first, last = _parse(start), _parse(end)
    if last < first:
        last = _MINUTES_PER_WEEK - 1
    first_mark = first + -first % _MARK
    return [_to_code(minute) for minute in range(first_mark, last + 1, _MARK)]


def count_five_minute_codes(start: str, end: str) -> int:
    """Return how many codes five_minute_codes(start, end) would hold.

    Raise ValueError for a badly formed day-time.
    """
    first = _parse(start)
    last = first + _length(first, _parse(end))
    # Marks up to last, minus the marks strictly before first.
    return last // _MARK - (first - 1) // _MARK


def codes_every(start: str, end: str, step_minutes: int) -> List[int]:
    """Return the DHHMM codes of start, start + step, and so on up to end.

    The end is included only when a step lands on it. The week rules are the
    same as in five_minute_codes. Raise ValueError for a badly formed day-time
    or when step_minutes is not an integer of at least 1.
    """
    if isinstance(step_minutes, bool) or not isinstance(step_minutes, int):
        raise ValueError(f"step_minutes must be an integer, got {step_minutes!r}")
    if step_minutes < 1:
        raise ValueError(f"step_minutes must be at least 1, got {step_minutes}")
    first = _parse(start)
    last = first + _length(first, _parse(end))
    return [_to_code(minute) for minute in range(first, last + 1, step_minutes)]


def is_code_in_range(code: int, start: str, end: str) -> bool:
    """Return True if code would appear in five_minute_codes(start, end).

    Raise ValueError if code is not a real DHHMM day and time, or if a
    day-time is badly formed.
    """
    minute = _from_code(code)
    first = _parse(start)
    length = _length(first, _parse(end))
    return minute % _MARK == 0 and _length(first, minute) <= length

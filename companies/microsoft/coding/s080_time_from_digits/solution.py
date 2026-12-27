"""s080: Valid 24-hour times from four digits."""

from __future__ import annotations

from itertools import permutations
from typing import Sequence

# The text that is returned when the digits form no valid time.
NO_TIME = "-1"

_HOUR_MINUTE = (23, 59)
_HOUR_MINUTE_SECOND = (23, 59, 59)


def _check_digits(digits: Sequence[int], expected: int) -> None:
    if len(digits) != expected:
        raise ValueError(f"expected {expected} digits, got {len(digits)}")
    for digit in digits:
        # bool is a subclass of int, so it needs its own check.
        if isinstance(digit, bool) or not isinstance(digit, int):
            raise ValueError(f"not an integer digit: {digit!r}")
        if not 0 <= digit <= 9:
            raise ValueError(f"digit out of range 0 to 9: {digit!r}")


def _valid_clocks(digits: Sequence[int], limits: Sequence[int]) -> set[tuple[int, ...]]:
    """Return every distinct clock reading that uses all the digits.

    limits[i] is the largest allowed value of the i-th two-digit field.
    """
    readings: set[tuple[int, ...]] = set()
    for order in permutations(digits):
        fields = tuple(
            10 * order[i] + order[i + 1] for i in range(0, len(order), 2)
        )
        if all(value <= limit for value, limit in zip(fields, limits)):
            # The set merges orders that differ only by swapping equal digits.
            readings.add(fields)
    return readings


def _show(fields: Sequence[int]) -> str:
    return ":".join(f"{value:02d}" for value in fields)


def largest_time(digits: Sequence[int]) -> str:
    """Return the latest "HH:MM" that uses each of the four digits exactly once.

    Return NO_TIME when no valid time exists. Raise ValueError unless there
    are exactly four integers from 0 to 9.
    """
    _check_digits(digits, 4)
    readings = _valid_clocks(digits, _HOUR_MINUTE)
    # (hour, minute) tuples compare in clock order.
    return _show(max(readings)) if readings else NO_TIME


def count_valid_times(digits: Sequence[int]) -> int:
    """Return how many different valid "HH:MM" times the four digits can form.

    Raise ValueError unless there are exactly four integers from 0 to 9.
    """
    _check_digits(digits, 4)
    return len(_valid_clocks(digits, _HOUR_MINUTE))


def valid_times(digits: Sequence[int]) -> list[str]:
    """Return every different valid "HH:MM", from earliest to latest.

    Each time uses each of the four digits exactly once and is listed once.
    Raise ValueError unless there are exactly four integers from 0 to 9.
    """
    _check_digits(digits, 4)
    return [_show(fields) for fields in sorted(_valid_clocks(digits, _HOUR_MINUTE))]


def smallest_time(digits: Sequence[int]) -> str:
    """Return the earliest "HH:MM" that uses each of the four digits exactly once.

    Return NO_TIME when no valid time exists. Raise ValueError unless there
    are exactly four integers from 0 to 9.
    """
    _check_digits(digits, 4)
    readings = _valid_clocks(digits, _HOUR_MINUTE)
    return _show(min(readings)) if readings else NO_TIME


def largest_time_with_seconds(digits: Sequence[int]) -> str:
    """Return the latest "HH:MM:SS" that uses each of the six digits exactly once.

    Return NO_TIME when no valid time exists. Raise ValueError unless there
    are exactly six integers from 0 to 9.
    """
    _check_digits(digits, 6)
    readings = _valid_clocks(digits, _HOUR_MINUTE_SECOND)
    return _show(max(readings)) if readings else NO_TIME


def solve_line(line: str) -> str:
    """Return the text to print for one input line such as "1 2 3 4".

    The line holds four one-character digits separated by whitespace. The
    result is the latest "HH:MM", or NO_TIME. Raise ValueError on other input.
    """
    tokens = line.split()
    for token in tokens:
        # str.isdigit also accepts non-ASCII digits, so compare directly.
        if len(token) != 1 or token not in "0123456789":
            raise ValueError(f"not a single digit: {token!r}")
    return largest_time([int(token) for token in tokens])


if __name__ == "__main__":
    print(solve_line(input()))

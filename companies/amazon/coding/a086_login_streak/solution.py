"""a086: longest run of consecutive login days."""

from __future__ import annotations

from datetime import date
from typing import Iterable, NamedTuple, Optional

Record = tuple[str, str]

_ASCII_DIGITS = frozenset("0123456789")


class Streak(NamedTuple):
    """One run of login days. Both dates are inclusive YYYY-MM-DD strings."""

    user_id: str
    first_day: str
    last_day: str
    length: int


def _day_number(text: str) -> int:
    """Turn a strict YYYY-MM-DD string into an integer that grows by 1 per day."""
    # date.fromisoformat alone is too lenient: newer Python versions also accept
    # "20260503" and week dates such as "2026-W18-7".
    if not isinstance(text, str) or len(text) != 10:
        raise ValueError(f"date must look like YYYY-MM-DD: {text!r}")
    for position, char in enumerate(text):
        valid = char == "-" if position in (4, 7) else char in _ASCII_DIGITS
        if not valid:
            raise ValueError(f"date must look like YYYY-MM-DD: {text!r}")
    # date() raises ValueError for unreal dates such as 2026-02-30.
    return date(int(text[:4]), int(text[5:7]), int(text[8:])).toordinal()


def _check_user(user_id: str) -> None:
    if not isinstance(user_id, str) or not user_id:
        raise ValueError(f"user id must be a non-empty string: {user_id!r}")


def _days_by_user(records: Iterable[Record]) -> dict[str, set[int]]:
    """Group the distinct day numbers under each user."""
    days: dict[str, set[int]] = {}
    for user_id, login_date in records:
        _check_user(user_id)
        days.setdefault(user_id, set()).add(_day_number(login_date))
    return days


def _runs(days: set[int]) -> Iterable[tuple[int, int]]:
    """Yield (first day, length) for each maximal run in one user's days."""
    for day in days:
        if day - 1 in days:
            continue  # This day is inside a run, so its first day handles it.
        end = day
        while end + 1 in days:
            end += 1
        yield day, end - day + 1


def longest_login_streak(records: Iterable[Record]) -> int:
    """Return the most consecutive days on which any single user logged in.

    Each record is a (user_id, "YYYY-MM-DD") pair. Return 0 for no records.
    Raise ValueError for a bad user id or date.
    """
    return max(longest_streak_by_user(records).values(), default=0)


def longest_streak_by_user(records: Iterable[Record]) -> dict[str, int]:
    """Return each user's longest run of consecutive login days."""
    return {
        user_id: max(length for _, length in _runs(days))
        for user_id, days in _days_by_user(records).items()
    }


def longest_streak_details(records: Iterable[Record]) -> Optional[Streak]:
    """Return the longest run of any user, or None for no records.

    On a tie, return the run with the earliest first day, then the one with
    the smallest user id.
    """
    best: Optional[tuple[int, int, str]] = None
    for user_id, days in _days_by_user(records).items():
        for first, length in _runs(days):
            # A smaller key is better: longer, then earlier, then smaller id.
            key = (-length, first, user_id)
            if best is None or key < best:
                best = key
    if best is None:
        return None
    negative_length, first, user_id = best
    length = -negative_length
    return Streak(
        user_id,
        date.fromordinal(first).isoformat(),
        date.fromordinal(first + length - 1).isoformat(),
        length,
    )


def longest_streak_with_missed_days(
    records: Iterable[Record], allowed_missed_days: int
) -> int:
    """Return the most login days in one run when short gaps are forgiven.

    Neighboring login days of a user stay in one run when at most
    allowed_missed_days days were missed between them. Missed days are not
    counted. Raise ValueError if allowed_missed_days is not an integer >= 0.
    """
    if (
        not isinstance(allowed_missed_days, int)
        or isinstance(allowed_missed_days, bool)
        or allowed_missed_days < 0
    ):
        raise ValueError("allowed_missed_days must be an integer >= 0")
    best = 0
    for days in _days_by_user(records).values():
        run = 0
        previous: Optional[int] = None
        for day in sorted(days):
            # day - previous - 1 is the number of missed days in between.
            if previous is not None and day - previous - 1 <= allowed_missed_days:
                run += 1
            else:
                run = 1
            best = max(best, run)
            previous = day
    return best


def current_streak(records: Iterable[Record], user_id: str, today: str) -> int:
    """Return the length of the user's run that is still alive on today.

    A run is alive when its last day is today or the day before. Logins after
    today are ignored. Return 0 when the user has no live run.
    """
    _check_user(user_id)
    now = _day_number(today)
    days = _days_by_user(records).get(user_id, set())
    day = now if now in days else now - 1
    length = 0
    while day in days:
        length += 1
        day -= 1
    return length


class StreakTracker:
    """Report the longest run of login days while records arrive in any order."""

    def __init__(self) -> None:
        # For each user: day number -> run length. The value is kept correct
        # only at the two ends of each run. Interior values may be stale.
        self._lengths: dict[str, dict[int, int]] = {}
        self._best = 0

    def record(self, user_id: str, login_date: str) -> int:
        """Add one login and return the longest run of any user so far."""
        _check_user(user_id)
        day = _day_number(login_date)
        lengths = self._lengths.setdefault(user_id, {})
        if day not in lengths:
            left = lengths.get(day - 1, 0)  # Run that ends just before day.
            right = lengths.get(day + 1, 0)  # Run that starts just after day.
            total = left + 1 + right
            lengths[day] = total
            lengths[day - left] = total
            lengths[day + right] = total
            self._best = max(self._best, total)
        return self._best

    def longest(self) -> int:
        """Return the longest run of any user so far, or 0 for no logins."""
        return self._best

"""p013: Is the store open? One schedule model that covers all four steps."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import NamedTuple, Optional

MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY, SATURDAY, SUNDAY = range(7)
WEEKDAYS = (MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY)
ALL_DAYS = (MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY, SATURDAY, SUNDAY)

MINUTES_PER_DAY = 24 * 60
MINUTES_PER_WEEK = 7 * MINUTES_PER_DAY

ClockTime = tuple[int, int]  # (hour, minute)
WindowSpec = tuple[ClockTime, ClockTime]  # (opening time, closing time)


def _checked_int(value: int, low: int, high: int, name: str) -> int:
    """Return value, or raise ValueError unless it is an int in low..high."""
    # bool is a subclass of int, and True is not a sensible hour.
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if not low <= value <= high:
        raise ValueError(f"{name} must be in {low}..{high}, got {value}")
    return value


def _checked_day(day: int) -> int:
    return _checked_int(day, MONDAY, SUNDAY, "day")


def _minute_of_day(hour: int, minute: int) -> int:
    """Return the minutes since 00:00 for a time from 00:00 to 23:59."""
    _checked_int(hour, 0, 23, "hour")
    _checked_int(minute, 0, 59, "minute")
    return hour * 60 + minute


class _Window(NamedTuple):
    """One opening window, in minutes since 00:00 of the day it starts on."""

    opens: int
    closes: int

    @classmethod
    def from_spec(cls, spec: WindowSpec) -> _Window:
        try:
            (open_hour, open_minute), (close_hour, close_minute) = spec
        except (TypeError, ValueError):
            raise ValueError(f"expected ((h, m), (h, m)), got {spec!r}") from None
        opens = _minute_of_day(open_hour, open_minute)
        # Check the types first, because 24.0 == 24 and False == 0 in Python.
        _checked_int(close_hour, 0, 24, "closing hour")
        _checked_int(close_minute, 0, 59, "closing minute")
        if (close_hour, close_minute) == (24, 0):
            closes = MINUTES_PER_DAY
        else:
            closes = _minute_of_day(close_hour, close_minute)
        if opens == closes:
            raise ValueError("a window must not open and close at the same time")
        return cls(opens, closes or MINUTES_PER_DAY)  # 00:00 means 24:00

    @property
    def ends_next_day(self) -> bool:
        return self.closes < self.opens

    @property
    def length(self) -> int:
        return (self.closes - self.opens) % MINUTES_PER_DAY or MINUTES_PER_DAY

    def covers_on_start_day(self, now: int) -> bool:
        """Is minute `now` of the day the window starts on inside the window?"""
        return self.opens <= now and (self.ends_next_day or now < self.closes)

    def covers_on_next_day(self, now: int) -> bool:
        """Is minute `now` of the day after that inside the window?"""
        return self.ends_next_day and now < self.closes


class StoreSchedule:
    """The weekly opening hours of one store, in local wall-clock time.

    Days are 0 for Monday through 6 for Sunday. A window is
    ((open_hour, open_minute), (close_hour, close_minute)). The opening minute
    is open and the closing minute is closed. A closing time before the
    opening time falls on the next day. A closing time may be (24, 0).
    """

    def __init__(
        self,
        windows: Iterable[WindowSpec],
        open_days: Iterable[int] = ALL_DAYS,
    ) -> None:
        """Store the same windows for every day in open_days.

        Raise ValueError for a malformed window, for a window that opens and
        closes at the same time, and for a day outside 0..6.
        """
        shared = list(windows)
        # Parse here too, so a bad window is reported even with no open days.
        for spec in shared:
            _Window.from_spec(spec)
        self._set_windows({_checked_day(day): shared for day in open_days})

    @classmethod
    def from_day_windows(
        cls, windows_by_day: Mapping[int, Iterable[WindowSpec]]
    ) -> StoreSchedule:
        """Return a schedule in which each day has its own windows.

        A day that is missing from the mapping has no windows. Raise
        ValueError for the same bad input as the constructor.
        """
        schedule = cls([])
        schedule._set_windows(windows_by_day)
        return schedule

    def _set_windows(self, by_day: Mapping[int, Iterable[WindowSpec]]) -> None:
        # Sorting and removing repeats lets is_open compare days directly.
        parsed = {
            _checked_day(day): tuple(sorted({_Window.from_spec(s) for s in specs}))
            for day, specs in by_day.items()
        }
        self._windows = [parsed.get(day, ()) for day in ALL_DAYS]

    def is_open(self, hour: int, minute: int = 0, day: Optional[int] = None) -> bool:
        """Return True when the store is open at this time, else False.

        The day may be left out only when every day has the same windows.
        Raise ValueError when it is needed and missing, and for a day, hour
        or minute that is out of range.
        """
        now = _minute_of_day(hour, minute)
        if day is None:
            if any(windows != self._windows[MONDAY] for windows in self._windows):
                raise ValueError("day is required: the days have different windows")
            day = MONDAY  # every day gives the same answer
        today = _checked_day(day)
        yesterday = (today - 1) % 7  # the day before Monday is Sunday

        return any(w.covers_on_start_day(now) for w in self._windows[today]) or any(
            w.covers_on_next_day(now) for w in self._windows[yesterday]
        )

    def next_open_time(
        self, day: int, hour: int, minute: int = 0
    ) -> Optional[tuple[int, int, int]]:
        """Return the earliest open (day, hour, minute) at or after this time.

        The search continues into the following week. Return None when the
        store never opens. Raise ValueError for a value out of range.
        """
        _checked_day(day)  # is_open would accept None here
        if self.is_open(hour, minute, day):
            return day, hour, minute
        now = day * MINUTES_PER_DAY + _minute_of_day(hour, minute)
        # The store is closed now, so the next open minute starts some window.
        waits = [
            (start - now) % MINUTES_PER_WEEK for start, _ in self._weekly_starts()
        ]
        if not waits:
            return None
        found = (now + min(waits)) % MINUTES_PER_WEEK
        found_day, minutes = divmod(found, MINUTES_PER_DAY)
        return (found_day, *divmod(minutes, 60))

    def open_intervals(self) -> list[tuple[int, int]]:
        """Return the open time of one week as sorted (start, end) pairs.

        Both values are minutes since Monday 00:00, and the end is excluded.
        Pairs do not overlap or touch, and every value is in 0..10080. Open
        time that runs past the end of Sunday appears at the start of Monday.
        """
        pieces: list[tuple[int, int]] = []
        for start, length in self._weekly_starts():
            end = start + length
            pieces.append((start, min(end, MINUTES_PER_WEEK)))
            if end > MINUTES_PER_WEEK:
                pieces.append((0, end - MINUTES_PER_WEEK))

        merged: list[tuple[int, int]] = []
        for start, end in sorted(pieces):
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], end))
            else:
                merged.append((start, end))
        return merged

    def _weekly_starts(self) -> list[tuple[int, int]]:
        """Return (minute of the week, length) for every window of the week."""
        return [
            (day * MINUTES_PER_DAY + window.opens, window.length)
            for day, windows in enumerate(self._windows)
            for window in windows
        ]

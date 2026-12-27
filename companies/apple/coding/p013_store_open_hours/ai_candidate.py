"""Weekly opening hours for a store.

The schedule keeps a list of windows for each day of the week and answers three
questions: whether the store is open at a given time, when it opens next, and
which stretches of the week it is open.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import NamedTuple, Optional

MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY, SATURDAY, SUNDAY = range(7)
WEEKDAYS = (MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY)
ALL_DAYS = (MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY, SATURDAY, SUNDAY)

DAYS_PER_WEEK = 7
MINUTES_PER_DAY = 24 * 60
MINUTES_PER_WEEK = DAYS_PER_WEEK * MINUTES_PER_DAY

ClockTime = tuple[int, int]  # (hour, minute)
WindowSpec = tuple[ClockTime, ClockTime]  # (opening time, closing time)


def _require_int(value: int, low: int, high: int, name: str) -> int:
    """Return value, or raise ValueError unless it is an int in low..high."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if not low <= value <= high:
        raise ValueError(f"{name} must be in {low}..{high}, got {value}")
    return value


def _require_day(day: int) -> int:
    return _require_int(day, MONDAY, SUNDAY, "day")


def _to_minutes(hour: int, minute: int) -> int:
    """Convert a clock time from 00:00 to 23:59 to minutes since midnight."""
    _require_int(hour, 0, 23, "hour")
    _require_int(minute, 0, 59, "minute")
    return hour * 60 + minute


class _Window(NamedTuple):
    """One opening window, in minutes since midnight of its starting day."""

    opens: int
    closes: int

    @property
    def crosses_midnight(self) -> bool:
        return self.closes < self.opens

    @property
    def duration(self) -> int:
        if self.crosses_midnight:
            return MINUTES_PER_DAY - self.opens + self.closes
        return self.closes - self.opens


def _parse_window(spec: WindowSpec) -> _Window:
    """Validate one ((hour, minute), (hour, minute)) pair."""
    try:
        (open_hour, open_minute), (close_hour, close_minute) = spec
    except (TypeError, ValueError):
        raise ValueError(f"expected ((h, m), (h, m)), got {spec!r}") from None
    opens = _to_minutes(open_hour, open_minute)
    _require_int(close_hour, 0, 24, "closing hour")
    _require_int(close_minute, 0, 59, "closing minute")
    if close_hour == 24 and close_minute != 0:
        raise ValueError("the latest closing time is 24:00")
    closes = close_hour * 60 + close_minute
    if opens == closes:
        raise ValueError("a window must not open and close at the same time")
    return _Window(opens, closes or MINUTES_PER_DAY)  # 00:00 means 24:00


class StoreSchedule:
    """The weekly opening hours of one store, in local wall-clock time.

    Days are 0 for Monday through 6 for Sunday. A window is
    ((open_hour, open_minute), (close_hour, close_minute)). The store is open
    at the opening minute and closed at the closing minute. A window that
    closes earlier than it opens ends on the following day.
    """

    def __init__(
        self,
        windows: Iterable[WindowSpec],
        open_days: Iterable[int] = ALL_DAYS,
    ) -> None:
        """Use the same windows on every day in open_days."""
        shared = tuple(_parse_window(spec) for spec in windows)
        self._load({_require_day(day): shared for day in open_days})

    @classmethod
    def from_day_windows(
        cls, windows_by_day: Mapping[int, Iterable[WindowSpec]]
    ) -> StoreSchedule:
        """Build a schedule in which each day has its own windows.

        A day that is missing from the mapping has no windows.
        """
        schedule = cls([])
        schedule._load(
            {
                _require_day(day): tuple(_parse_window(spec) for spec in specs)
                for day, specs in windows_by_day.items()
            }
        )
        return schedule

    def _load(self, by_day: Mapping[int, tuple[_Window, ...]]) -> None:
        self._windows = [by_day.get(day, ()) for day in ALL_DAYS]
        self._intervals: Optional[list[tuple[int, int]]] = None

    def is_open(self, hour: int, minute: int = 0, day: Optional[int] = None) -> bool:
        """Return True when the store is open at this time, else False.

        The day may be omitted only when every day has the same windows.
        """
        now = _to_minutes(hour, minute)
        if day is None:
            if any(windows != self._windows[MONDAY] for windows in self._windows):
                raise ValueError("day is required: the days have different windows")
            day = MONDAY
        today = _require_day(day)
        yesterday = (today - 1) % DAYS_PER_WEEK

        for window in self._windows[today]:
            if window.opens <= now and (window.crosses_midnight or now < window.closes):
                return True
        for window in self._windows[yesterday]:
            if window.crosses_midnight and now < window.closes:
                return True
        return False

    def next_open_time(
        self, day: int, hour: int, minute: int = 0
    ) -> Optional[tuple[int, int, int]]:
        """Return the earliest open (day, hour, minute) at or after this time.

        The search wraps around the end of the week. Return None when the
        store never opens.
        """
        _require_day(day)
        if self.is_open(hour, minute, day):
            return day, hour, minute

        now = _to_minutes(hour, minute)
        for offset in range(DAYS_PER_WEEK):
            candidate = (day + offset) % DAYS_PER_WEEK
            starts = [
                window.opens
                for window in self._windows[candidate]
                if offset > 0 or window.opens > now
            ]
            if starts:
                open_hour, open_minute = divmod(min(starts), 60)
                return candidate, open_hour, open_minute
        return None

    def open_intervals(self) -> list[tuple[int, int]]:
        """Return the open time of one week as sorted (start, end) pairs.

        Both values are minutes since Monday 00:00, and the end is excluded.
        Overlapping and touching windows are merged. The result is computed on
        the first call and cached, so repeated calls take constant time.
        """
        if self._intervals is None:
            self._intervals = self._merge_week()
        return self._intervals

    def _merge_week(self) -> list[tuple[int, int]]:
        pieces: list[tuple[int, int]] = []
        for day, windows in enumerate(self._windows):
            for window in windows:
                start = day * MINUTES_PER_DAY + window.opens
                end = start + window.duration
                pieces.append((start, min(end, MINUTES_PER_WEEK)))
                if end > MINUTES_PER_WEEK:
                    pieces.append((0, end - MINUTES_PER_WEEK))
        pieces.sort()

        merged: list[tuple[int, int]] = []
        for start, end in pieces:
            if merged and start <= merged[-1][1]:
                last_start, last_end = merged[-1]
                merged[-1] = (last_start, max(last_end, end))
            else:
                merged.append((start, end))
        return merged

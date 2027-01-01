"""Time slots from weekly working hours (j039)."""

import re
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

SLOT_MINUTES = 30

Slot = tuple[str, str]
Row = Mapping[str, object]  # day_of_week, start_time and end_time

_Window = tuple[int, int]  # (open, close) in minutes after midnight
_Span = tuple[datetime, datetime]

_DAY = 24 * 60
_WEEK = 7 * _DAY
_ONE_DAY = timedelta(days=1)
_HALF_HOUR = timedelta(minutes=SLOT_MINUTES)
# re.ASCII keeps \d to the ten ASCII digits.
_CLOCK = re.compile(r"(\d\d):(\d\d)", re.ASCII)
_DATE = re.compile(r"(\d{4})-(\d\d)-(\d\d)", re.ASCII)
_MONTH_DAY = re.compile(r"(\d\d)-(\d\d)", re.ASCII)


# ---------- reading and checking the input ----------

def _match(pattern: re.Pattern, text: object, shape: str) -> tuple[int, ...]:
    found = pattern.fullmatch(text) if isinstance(text, str) else None
    if found is None:
        raise ValueError(f"expected {shape}, got {text!r}")
    return tuple(map(int, found.groups()))


def _parse_clock(text: object) -> int:
    """Turn "HH:MM" into minutes after midnight. "24:00" gives 1440."""
    hour, minute = _match(_CLOCK, text, "HH:MM")
    if minute > 59 or hour * 60 + minute > _DAY:
        raise ValueError(f"no such time: {text!r}")
    return hour * 60 + minute


def _parse_date(text: object) -> date:
    return date(*_match(_DATE, text, "YYYY-MM-DD"))  # date() raises ValueError for 30 February


def _parse_moment(text: object) -> datetime:
    if not isinstance(text, str) or text[10:11] != " ":
        raise ValueError(f"expected YYYY-MM-DD HH:MM, got {text!r}")
    minutes = _parse_clock(text[11:])
    if minutes == _DAY:
        raise ValueError(f"no such time: {text!r}")
    return _midnight(_parse_date(text[:10])) + timedelta(minutes=minutes)


def _midnight(day: date) -> datetime:
    return datetime(day.year, day.month, day.day)


def _as_text(spans: Iterable[_Span]) -> list[Slot]:
    return [(a.isoformat(" ", "minutes")[:16], b.isoformat(" ", "minutes")[:16]) for a, b in spans]


def _parse_window(row: Row) -> _Window:
    opens, closes = _parse_clock(row["start_time"]), _parse_clock(row["end_time"])
    if opens >= closes:
        raise ValueError("start_time must be before end_time")
    return opens, closes


def _weekday_of(row: Row) -> int:
    day = row["day_of_week"]
    if not isinstance(day, int) or isinstance(day, bool) or not 0 <= day <= 6:
        raise ValueError(f"day_of_week must be 0 to 6, got {day!r}")
    return day


def _merge(windows: Iterable[_Window]) -> list[_Window]:
    """Return sorted windows, with overlapping and touching ones joined."""
    merged: list[_Window] = []
    for opens, closes in sorted(windows):
        if merged and opens <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], closes))
        else:
            merged.append((opens, closes))
    return merged


def _parse_week(rows: Iterable[Row]) -> list[list[_Window]]:
    """Return the merged windows of each weekday, Monday first."""
    week: list[list[_Window]] = [[] for _ in range(7)]
    for row in rows:
        week[_weekday_of(row)].append(_parse_window(row))
    return [_merge(day) for day in week]


def _check_minutes(value: object, name: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"{name} must be a whole number of at least 1")


# ---------- shared arithmetic ----------

def _windows(
    first: date, last: date, hours_on: Callable[[date], Sequence[_Window]]
) -> Iterator[tuple[datetime, datetime, datetime]]:
    """Yield (midnight, open, close) for each window from first to last, inclusive."""
    for offset in range((last - first).days + 1):
        day = first + timedelta(days=offset)
        midnight = _midnight(day)
        for opens, closes in hours_on(day):
            yield midnight, midnight + timedelta(minutes=opens), midnight + timedelta(minutes=closes)


def _first_step(anchor: datetime, lower: datetime, step: timedelta) -> int:
    """Smallest k >= 0 with anchor + k * step >= lower."""
    return max(0, -((anchor - lower) // step))  # minus floor of the negative = ceiling


def _fill(
    anchor: datetime, lower: datetime, upper: datetime, length: timedelta, step: timedelta
) -> Iterator[_Span]:
    """Yield the grid slots that start at or after lower and end by upper."""
    begin = anchor + _first_step(anchor, lower, step) * step
    while begin + length <= upper:
        yield begin, begin + length
        begin += step


def _spans(
    start: datetime, end: datetime, hours_on: Callable[[date], Sequence[_Window]]
) -> Iterator[_Span]:
    """Yield the 30-minute slots of the range. A range with start >= end gives nothing."""
    if start >= end:
        return
    for _, opens, closes in _windows(start.date(), end.date(), hours_on):
        # Clip the window to the range, but keep the grid where it was.
        yield from _fill(opens, max(opens, start), min(closes, end), _HALF_HOUR, _HALF_HOUR)


# ---------- base problem ----------

def generate_time_slots(start_date: str, end_date: str, working_hours: list[dict]) -> list[Slot]:
    """Return every full 30-minute slot inside the hours and the range, sorted by start."""
    start, end = _parse_moment(start_date), _parse_moment(end_date)
    week = _parse_week(working_hours)
    return _as_text(_spans(start, end, lambda day: week[day.weekday()]))


# ---------- variants ----------

def _wall_to_utc(wall: datetime, zone: ZoneInfo) -> datetime:
    """Convert a wall time. A skipped time moves to the clock change."""
    while True:
        instant = wall.replace(tzinfo=zone, fold=0).astimezone(timezone.utc)
        if instant.astimezone(zone).replace(tzinfo=None) == wall:
            return instant
        wall += timedelta(minutes=1)  # this minute never happened, so try the next


def generate_zoned_slots(
    start_utc: str, end_utc: str, working_hours: list[dict], zone_name: str
) -> list[Slot]:
    """Return the 30-minute slots in UTC for hours that are wall times in zone_name."""
    start = _parse_moment(start_utc).replace(tzinfo=timezone.utc)
    end = _parse_moment(end_utc).replace(tzinfo=timezone.utc)
    week = _parse_week(working_hours)
    try:
        zone = ZoneInfo(zone_name)
    except (KeyError, ValueError, OSError, TypeError) as error:
        raise ValueError(f"unknown time zone: {zone_name!r}") from error
    if start >= end:
        return []
    spans: list[_Span] = []
    first, last = start.astimezone(zone).date(), end.astimezone(zone).date()
    for _, wall_open, wall_close in _windows(first, last, lambda day: week[day.weekday()]):
        opens, closes = _wall_to_utc(wall_open, zone), _wall_to_utc(wall_close, zone)
        spans.extend(_fill(opens, max(opens, start), min(closes, end), _HALF_HOUR, _HALF_HOUR))
    return _as_text(spans)


def generate_slots_with_exceptions(
    start_date: str,
    end_date: str,
    working_hours: list[dict],
    exceptions: Mapping[str, Sequence[Row]],
) -> list[Slot]:
    """Return the 30-minute slots, where an exception replaces the hours of its date.

    A key is "YYYY-MM-DD" for one date or "MM-DD" for every year, and the full
    date wins. An empty list closes the day.
    """
    start, end = _parse_moment(start_date), _parse_moment(end_date)
    week = _parse_week(working_hours)
    once: dict[date, list[_Window]] = {}
    yearly: dict[tuple[int, int], list[_Window]] = {}
    for key, rows in exceptions.items():
        windows = _merge(map(_parse_window, rows))
        if isinstance(key, str) and len(key) == 5:
            month, day = _match(_MONTH_DAY, key, "MM-DD")
            date(2000, month, day)  # raises ValueError for 02-30. A leap year allows 02-29.
            yearly[month, day] = windows
        else:
            once[_parse_date(key)] = windows

    def hours_on(day: date) -> list[_Window]:
        if day in once:
            return once[day]
        return yearly.get((day.month, day.day), week[day.weekday()])

    return _as_text(_spans(start, end, hours_on))


def generate_slots_for_dates(first_day: str, last_day: str, working_hours: list[dict]) -> list[Slot]:
    """Return the 30-minute slots from first_day to last_day, with both days in full."""
    first, last = _parse_date(first_day), _parse_date(last_day)
    week = _parse_week(working_hours)
    if first > last:
        return []
    return _as_text(_spans(_midnight(first), _midnight(last) + _ONE_DAY,
                           lambda day: week[day.weekday()]))


def generate_custom_slots(
    start_date: str,
    end_date: str,
    working_hours: list[dict],
    slot_minutes: int,
    step_minutes: int,
    align: str = "window",
) -> list[Slot]:
    """Return slots of slot_minutes whose starts are step_minutes apart, sorted by start.

    align="window" counts the steps from each opening time.
    align="clock" counts the steps from midnight.
    """
    start, end = _parse_moment(start_date), _parse_moment(end_date)
    _check_minutes(slot_minutes, "slot_minutes")
    _check_minutes(step_minutes, "step_minutes")
    if align not in ("window", "clock"):
        raise ValueError(f"align must be 'window' or 'clock', got {align!r}")
    week = _parse_week(working_hours)
    if start >= end:
        return []
    length, step = timedelta(minutes=slot_minutes), timedelta(minutes=step_minutes)
    spans: list[_Span] = []
    for midnight, opens, closes in _windows(
        start.date(), end.date(), lambda day: week[day.weekday()]
    ):
        anchor = opens if align == "window" else midnight
        spans.extend(_fill(anchor, max(opens, start), min(closes, end), length, step))
    return _as_text(spans)


def generate_free_slots(
    start_date: str,
    end_date: str,
    working_hours: list[dict],
    busy: Iterable[tuple[str, str]],
) -> list[Slot]:
    """Return the 30-minute slots that overlap no busy period, sorted by start."""
    start, end = _parse_moment(start_date), _parse_moment(end_date)
    week = _parse_week(working_hours)
    blocks: list[_Span] = []
    for begin_text, finish_text in busy:
        begin, finish = _parse_moment(begin_text), _parse_moment(finish_text)
        if begin > finish:
            raise ValueError("a busy period must not end before it starts")
        if begin < finish:  # a zero-length period blocks nothing
            blocks.append((begin, finish))
    blocks.sort()

    free: list[_Span] = []
    index = 0
    busy_until = datetime.min  # latest end among the blocks that start before the slot ends
    for slot_start, slot_end in _spans(start, end, lambda day: week[day.weekday()]):
        while index < len(blocks) and blocks[index][0] < slot_end:
            busy_until = max(busy_until, blocks[index][1])
            index += 1
        if busy_until <= slot_start:
            free.append((slot_start, slot_end))
    return _as_text(free)


def generate_shift_slots(start_date: str, end_date: str, working_hours: list[dict]) -> list[Slot]:
    """Return the 30-minute slots when every row is a shift with its own slots.

    A shift whose end_time is earlier than its start_time ends on the next day.
    Shifts that overlap raise ValueError.
    """
    start, end = _parse_moment(start_date), _parse_moment(end_date)
    week: list[list[_Window]] = [[] for _ in range(7)]
    for row in working_hours:
        opens, closes = _parse_clock(row["start_time"]), _parse_clock(row["end_time"])
        if opens == closes or opens == _DAY:
            raise ValueError("a shift needs a start_time that differs from its end_time")
        week[_weekday_of(row)].append((opens, closes if opens < closes else closes + _DAY))
    for day in week:
        day.sort()

    # Put every shift on one weekly line. Neighbors may touch but not overlap.
    line = [(index * _DAY + opens, index * _DAY + closes)
            for index, day in enumerate(week) for opens, closes in day]
    if line:
        line.append((line[0][0] + _WEEK, line[0][1] + _WEEK))  # Sunday into Monday
    for (_, closes), (opens, _) in zip(line, line[1:]):
        if opens < closes:
            raise ValueError("shifts must not overlap")

    if start >= end:
        return []
    spans: list[_Span] = []
    # A shift from the evening before can still be open on the first day.
    for _, opens, closes in _windows(start.date() - _ONE_DAY, end.date(),
                                     lambda day: week[day.weekday()]):
        spans.extend(_fill(opens, max(opens, start), min(closes, end), _HALF_HOUR, _HALF_HOUR))
    return _as_text(spans)


# ---------- counting follow-up ----------

def count_slots(start_date: str, end_date: str, working_hours: list[dict]) -> int:
    """Return how many slots generate_time_slots would return for the same input."""
    start, end = _parse_moment(start_date), _parse_moment(end_date)
    week = _parse_week(working_hours)
    if start >= end:
        return 0

    def count_day(day: date) -> int:
        """Count one day with the range limits applied."""
        total = 0
        for _, opens, closes in _windows(day, day, lambda d: week[d.weekday()]):
            skipped = _first_step(opens, start, _HALF_HOUR)
            fitting = (min(closes, end) - opens) // _HALF_HOUR
            total += max(0, fitting - skipped)
        return total

    first, last = start.date(), end.date()
    if first == last:
        return count_day(first)

    # Every day strictly between the first and the last is a full day.
    weeks, extra = divmod((last - first).days - 1, 7)
    total = count_day(first) + count_day(last)
    for index, windows in enumerate(week):
        per_day = sum((closes - opens) // SLOT_MINUTES for opens, closes in windows)
        # How far this weekday is from the first inner day.
        distance = (index - (first.weekday() + 1)) % 7
        total += per_day * (weeks + (1 if distance < extra else 0))
    return total

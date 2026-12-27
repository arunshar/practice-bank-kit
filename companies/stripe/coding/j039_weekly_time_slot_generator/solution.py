"""Time slots from weekly working hours (j039)."""

from collections.abc import Iterable, Iterator, Mapping, Sequence
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

SLOT_MINUTES = 30
DAY_NAMES = (
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
)

Slot = tuple[datetime, datetime]
WorkingHours = Mapping[str, Sequence[tuple[str, str]]]

_DIGITS = frozenset("0123456789")
_DAY = 24 * 60
_WEEK = 7 * _DAY
_ONE_DAY = timedelta(days=1)


# ---------- reading and checking the input ----------

def _parse_time(text: str) -> int:
    """Turn "HH:MM" into minutes after midnight. "24:00" gives 1440."""
    if (
        not isinstance(text, str)
        or len(text) != 5
        or text[2] != ":"
        or not set(text[:2] + text[3:]) <= _DIGITS
    ):
        raise ValueError(f"time must look like HH:MM, got {text!r}")
    hour, minute = int(text[:2]), int(text[3:])
    if minute > 59 or hour > 24 or (hour == 24 and minute != 0):
        raise ValueError(f"no such time: {text!r}")
    return hour * 60 + minute


def _parse_hours(
    working_hours: WorkingHours, overnight: bool = False
) -> list[list[tuple[int, int]]]:
    """Return seven sorted lists of (open, close) minutes, Monday first.

    An overnight window has a close above 1440.
    """
    week: list[list[tuple[int, int]]] = [[] for _ in DAY_NAMES]
    for name, windows in working_hours.items():
        if name not in DAY_NAMES:
            raise ValueError(f"unknown day name: {name!r}")
        day = week[DAY_NAMES.index(name)]
        for open_text, close_text in windows:
            opens, closes = _parse_time(open_text), _parse_time(close_text)
            if opens == _DAY:
                raise ValueError("a window cannot open at 24:00")
            if overnight and closes < opens:
                closes += _DAY
            if closes <= opens:
                raise ValueError(f"window must open before it closes: {open_text}-{close_text}")
            day.append((opens, closes))
        day.sort()

    # Put every window on one weekly line. Neighbors may touch but not overlap.
    line = [
        (index * _DAY + opens, index * _DAY + closes)
        for index, day in enumerate(week)
        for opens, closes in day
    ]
    if line:
        line.append((line[0][0] + _WEEK, line[0][1] + _WEEK))  # Sunday into Monday
    for (_, closes), (opens, _) in zip(line, line[1:]):
        if opens < closes:
            raise ValueError("working windows must not overlap")
    return week


def _check_range(start: datetime, end: datetime, aware: bool = False) -> None:
    moments = []
    for value in (start, end):
        if not isinstance(value, datetime):
            raise ValueError("start_date and end_date must be datetime values")
        if (value.utcoffset() is not None) != aware:
            raise ValueError("wrong kind of datetime: check the time zone")
        if aware:
            value = value.astimezone(timezone.utc)
        moments.append(value)
    # Two aware values in one zone compare by wall clock, so the check uses UTC.
    if moments[0] > moments[1]:
        raise ValueError("start_date must not be after end_date")


def _check_minutes(value: int, name: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"{name} must be a whole number of at least 1")


# ---------- shared arithmetic ----------

def _windows(
    week: list[list[tuple[int, int]]], first: date, last: date
) -> Iterator[tuple[datetime, datetime, datetime]]:
    """Yield (midnight, open, close) for each window from first to last, inclusive."""
    for offset in range((last - first).days + 1):
        midnight = datetime.combine(first + timedelta(days=offset), datetime.min.time())
        for opens, closes in week[midnight.weekday()]:
            yield (
                midnight,
                midnight + timedelta(minutes=opens),
                midnight + timedelta(minutes=closes),
            )


def _first_step(anchor: datetime, lower: datetime, step: timedelta) -> int:
    """Smallest k >= 0 with anchor + k * step >= lower."""
    return max(0, -((anchor - lower) // step))  # minus floor of the negative = ceiling


def _fill(
    anchor: datetime, lower: datetime, upper: datetime, length: timedelta, step: timedelta
) -> Iterator[Slot]:
    """Yield the grid slots that start at or after lower and end by upper."""
    begin = anchor + _first_step(anchor, lower, step) * step
    while begin + length <= upper:
        yield begin, begin + length
        begin += step


# ---------- base problem ----------

def generate_slots(
    start_date: datetime, end_date: datetime, working_hours: WorkingHours
) -> list[Slot]:
    """Return every full 30-minute slot inside the hours and the range, sorted by start."""
    return generate_custom_slots(
        start_date, end_date, working_hours, SLOT_MINUTES, SLOT_MINUTES, "window"
    )


# ---------- variants ----------

def generate_slots_for_dates(
    first_day: date, last_day: date, working_hours: WorkingHours
) -> list[Slot]:
    """Return the 30-minute slots from first_day to last_day, with both days in full."""
    for value in (first_day, last_day):
        if not isinstance(value, date) or isinstance(value, datetime):
            raise ValueError("first_day and last_day must be plain dates")
    if first_day > last_day:
        raise ValueError("first_day must not be after last_day")
    midnight = datetime.min.time()
    return generate_slots(
        datetime.combine(first_day, midnight),
        datetime.combine(last_day + _ONE_DAY, midnight),
        working_hours,
    )


def generate_custom_slots(
    start_date: datetime,
    end_date: datetime,
    working_hours: WorkingHours,
    slot_minutes: int,
    step_minutes: int,
    align: str = "window",
) -> list[Slot]:
    """Return slots of slot_minutes whose starts are step_minutes apart, sorted by start.

    align="window" counts the steps from each opening time.
    align="clock" counts the steps from midnight.
    """
    _check_range(start_date, end_date)
    _check_minutes(slot_minutes, "slot_minutes")
    _check_minutes(step_minutes, "step_minutes")
    if align not in ("window", "clock"):
        raise ValueError(f"align must be 'window' or 'clock', got {align!r}")
    week = _parse_hours(working_hours)
    length, step = timedelta(minutes=slot_minutes), timedelta(minutes=step_minutes)

    slots: list[Slot] = []
    for midnight, opens, closes in _windows(week, start_date.date(), end_date.date()):
        anchor = opens if align == "window" else midnight
        # Clip the window to the range, but keep the grid where it was.
        lower, upper = max(opens, start_date), min(closes, end_date)
        slots.extend(_fill(anchor, lower, upper, length, step))
    return slots


def generate_free_slots(
    start_date: datetime,
    end_date: datetime,
    working_hours: WorkingHours,
    busy: Iterable[tuple[datetime, datetime]],
) -> list[Slot]:
    """Return the 30-minute slots that overlap no busy period, sorted by start."""
    blocks = []
    for begin, finish in busy:
        _check_range(begin, finish)
        if begin < finish:  # a zero-length period blocks nothing
            blocks.append((begin, finish))
    blocks.sort()

    free: list[Slot] = []
    index = 0
    busy_until = datetime.min  # latest end among the blocks that start before the slot ends
    for slot_start, slot_end in generate_slots(start_date, end_date, working_hours):
        while index < len(blocks) and blocks[index][0] < slot_end:
            busy_until = max(busy_until, blocks[index][1])
            index += 1
        if busy_until <= slot_start:
            free.append((slot_start, slot_end))
    return free


def generate_overnight_slots(
    start_date: datetime, end_date: datetime, working_hours: WorkingHours
) -> list[Slot]:
    """Return the 30-minute slots, where a close earlier than its open is on the next day."""
    _check_range(start_date, end_date)
    week = _parse_hours(working_hours, overnight=True)
    step = timedelta(minutes=SLOT_MINUTES)
    slots: list[Slot] = []
    # A window from the evening before can still be open on the first day.
    for _, opens, closes in _windows(week, start_date.date() - _ONE_DAY, end_date.date()):
        slots.extend(
            _fill(opens, max(opens, start_date), min(closes, end_date), step, step)
        )
    return slots


def _wall_to_utc(wall: datetime, zone: ZoneInfo) -> datetime:
    """Convert a wall time. A skipped time moves to the clock change."""
    while True:
        instant = wall.replace(tzinfo=zone, fold=0).astimezone(timezone.utc)
        if instant.astimezone(zone).replace(tzinfo=None) == wall:
            return instant
        wall += timedelta(minutes=1)  # this minute never happened, so try the next


def generate_zoned_slots(
    start_date: datetime, end_date: datetime, working_hours: WorkingHours, zone_name: str
) -> list[Slot]:
    """Return the 30-minute slots in UTC for hours that are wall times in zone_name."""
    _check_range(start_date, end_date, aware=True)
    week = _parse_hours(working_hours)
    try:
        zone = ZoneInfo(zone_name)
    except (KeyError, ValueError, OSError, TypeError) as error:
        raise ValueError(f"unknown time zone: {zone_name!r}") from error
    start, end = start_date.astimezone(timezone.utc), end_date.astimezone(timezone.utc)
    step = timedelta(minutes=SLOT_MINUTES)
    slots: list[Slot] = []
    first, last = start.astimezone(zone).date(), end.astimezone(zone).date()
    for _, wall_open, wall_close in _windows(week, first, last):
        opens, closes = _wall_to_utc(wall_open, zone), _wall_to_utc(wall_close, zone)
        slots.extend(_fill(opens, max(opens, start), min(closes, end), step, step))
    return slots


# ---------- follow-up 1 ----------

def count_slots(
    start_date: datetime, end_date: datetime, working_hours: WorkingHours
) -> int:
    """Return how many slots generate_slots would return for the same input."""
    _check_range(start_date, end_date)
    week = _parse_hours(working_hours)
    step = timedelta(minutes=SLOT_MINUTES)

    def count_day(day: date) -> int:
        """Count one day with the range limits applied."""
        total = 0
        for _, opens, closes in _windows(week, day, day):
            skipped = _first_step(opens, start_date, step)
            fitting = (min(closes, end_date) - opens) // step
            total += max(0, fitting - skipped)
        return total

    first, last = start_date.date(), end_date.date()
    if first == last:
        return count_day(first)

    # Every day strictly between the first and the last is a full day.
    inner = (last - first).days - 1
    weeks, extra = divmod(inner, 7)
    total = count_day(first) + count_day(last)
    for index, windows in enumerate(week):
        per_day = sum((closes - opens) // SLOT_MINUTES for opens, closes in windows)
        # How far this weekday is from the first inner day.
        distance = (index - (first.weekday() + 1)) % 7
        total += per_day * (weeks + (1 if distance < extra else 0))
    return total

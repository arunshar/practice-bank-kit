"""Dasher pay from delivery events."""
from __future__ import annotations

import re
from bisect import bisect_right
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

ACCEPTED = "ACCEPTED"
ARRIVED = "ARRIVED"
PICKED_UP = "PICKED_UP"
FULFILLED = "FULFILLED"
CANCELED = "CANCELED"
DELIVERED = "DELIVERED"
CANCELLED = "CANCELLED"
LAST_MINUTE = 1440
MAX_RATE = 10_000
MAX_EVENTS = 100_000

# Each table maps the current state of an order to the statuses that may come next.
# None means that the order has not been seen yet. A closed order allows nothing.
_BASIC_STEPS: dict[str | None, frozenset[str]] = {
    None: frozenset({ACCEPTED}),
    ACCEPTED: frozenset({FULFILLED, CANCELED}),
}
_WAIT_STEPS: dict[str | None, frozenset[str]] = {
    None: frozenset({ACCEPTED}),
    ACCEPTED: frozenset({ARRIVED, PICKED_UP, FULFILLED, CANCELED}),
    ARRIVED: frozenset({PICKED_UP, CANCELED}),
    PICKED_UP: frozenset({FULFILLED, CANCELED}),
}
# A legal order never lowers this rank, so it settles ties when events are re-sorted.
_RANK = {ACCEPTED: 0, ARRIVED: 1, PICKED_UP: 2, FULFILLED: 3, CANCELED: 3}

# Hour 24 is refused here, because only some Python versions accept it.
_STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[ T]([01][0-9]|2[0-3]):[0-9]{2}(:[0-9]{2})?")
_CLOCK = re.compile(r"(1[0-2]|[1-9]):([0-5][0-9])(am|pm)")
_EPOCH = datetime(1970, 1, 1)
_MICROSECOND = timedelta(microseconds=1)
_MINUTE = timedelta(minutes=1)
_ZERO = timedelta(0)


@dataclass(frozen=True)
class Event:
    """One status change of one order."""

    order_id: str
    dasher_id: str
    timestamp: datetime
    status: str


# ---------------------------------------------------------------- input parsing

def _parse_time(value: object) -> datetime:
    """Turn a datetime, a date-time string or whole seconds into a naive datetime."""
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            raise ValueError("convert timestamps to one local clock first")
        return value
    if isinstance(value, str):
        if not _STAMP.fullmatch(value):
            raise ValueError(f"bad timestamp: {value!r}")
        return datetime.fromisoformat(value)  # raises ValueError for month 13 and so on
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        try:
            return _EPOCH + timedelta(seconds=value)
        except OverflowError as exc:
            raise ValueError(f"timestamp out of range: {value}") from exc
    raise ValueError(f"bad timestamp: {value!r}")


def parse_event(record: object) -> Event:
    """Return the Event that one raw record describes."""
    if isinstance(record, Event):
        fields = (record.order_id, record.dasher_id, record.timestamp, record.status)
    elif isinstance(record, Mapping):
        try:
            fields = tuple(record[k] for k in ("order_id", "dasher_id", "timestamp", "status"))
        except KeyError as exc:
            raise ValueError(f"missing field {exc}") from exc
    elif isinstance(record, (tuple, list)) and len(record) == 4:
        fields = tuple(record)
    else:
        raise ValueError(f"bad event record: {record!r}")
    order_id, dasher_id, stamp, status = fields
    for name, value in (("order_id", order_id), ("dasher_id", dasher_id)):
        if not isinstance(value, str) or not value:
            raise ValueError(f"{name} must be a non-empty string")
    if not isinstance(status, str) or status not in _RANK:
        raise ValueError(f"unknown status: {status!r}")
    return Event(order_id, dasher_id, _parse_time(stamp), status)


def clean_events(records: Iterable[object]) -> list[Event]:
    """Return the events in time order, with exact repeats removed."""
    unique = dict.fromkeys(parse_event(r) for r in records)
    return sorted(unique, key=lambda e: (e.timestamp, _RANK[e.status]))


def _parse_windows(windows: Iterable[Sequence[object]]) -> list[tuple[datetime, datetime]]:
    parsed: list[tuple[datetime, datetime]] = []
    for start_raw, end_raw in windows:
        start, end = _parse_time(start_raw), _parse_time(end_raw)
        if start >= end:
            raise ValueError("a peak window must start before it ends")
        if parsed and start < parsed[-1][1]:
            raise ValueError("peak windows must be sorted and must not overlap")
        parsed.append((start, end))
    return parsed


# ---------------------------------------------------------------- the sweep

def _segments(
    events: Sequence[Event],
    steps: Mapping[str | None, frozenset[str]],
    day_end: datetime | None,
) -> Iterator[tuple[datetime, datetime, int, int]]:
    """Yield (start, end, open orders, waiting orders) for each gap between events.

    The counts are constant inside a gap. Every rule about valid input is checked here.
    """
    state: dict[str, str] = {}
    open_count = waiting = 0
    previous: Event | None = None
    for event in events:
        if previous is not None:
            if event.dasher_id != previous.dasher_id:
                raise ValueError("events belong to more than one dasher")
            if event.timestamp < previous.timestamp:
                raise ValueError("events are out of time order")
            # Pay for the elapsed gap first. Only then apply the status change.
            if event.timestamp > previous.timestamp:
                yield previous.timestamp, event.timestamp, open_count, waiting
        old = state.get(event.order_id)
        if event.status not in steps.get(old, frozenset()):
            raise ValueError(f"order {event.order_id}: {old} cannot become {event.status}")
        open_count += (event.status == ACCEPTED) - (event.status in (FULFILLED, CANCELED))
        waiting += (event.status == ARRIVED) - (old == ARRIVED)
        state[event.order_id] = event.status
        previous = event
    if previous is None:
        return
    if day_end is None:
        if open_count:
            raise ValueError("an order is still open and no day_end was given")
        return
    if day_end < previous.timestamp:
        raise ValueError("an event lies after day_end")
    if day_end > previous.timestamp:
        yield previous.timestamp, day_end, open_count, waiting


def _pay(
    records: Iterable[object],
    steps: Mapping[str | None, frozenset[str]],
    paid_orders,
    base_rate_cents: int,
    peak_windows: Iterable[Sequence[object]],
    peak_multiplier: int,
    pay_canceled: bool,
    day_end: object,
) -> int:
    """Add up paid time over the gaps. paid_orders(open, waiting) gives the rate count."""
    for name, value, low in (("base_rate_cents", base_rate_cents, 0),
                             ("peak_multiplier", peak_multiplier, 1)):
        if not isinstance(value, int) or isinstance(value, bool) or value < low:
            raise ValueError(f"{name} must be an integer of at least {low}")
    events = [parse_event(r) for r in records]
    windows = _parse_windows(peak_windows)
    end = None if day_end is None else _parse_time(day_end)

    if not pay_canceled:
        for _ in _segments(events, steps, end):  # check the full log before filtering it
            pass
        dropped = {e.order_id for e in events if e.status == CANCELED}
        events = [e for e in events if e.order_id not in dropped]

    weighted = _ZERO  # time multiplied by order count and peak factor
    w = 0  # first window that may still touch the current or a later gap
    for start, stop, open_count, waiting in _segments(events, steps, end):
        count = paid_orders(open_count, waiting)
        while w < len(windows) and windows[w][1] <= start:
            w += 1
        peak = _ZERO
        i = w  # a window may span several gaps, so w itself must not pass it yet
        while i < len(windows) and windows[i][0] < stop:
            peak += min(stop, windows[i][1]) - max(start, windows[i][0])
            i += 1
        weighted += count * ((stop - start) + (peak_multiplier - 1) * peak)

    # Exact integer arithmetic, with one rounding step (half a cent goes up).
    numerator = base_rate_cents * (weighted // _MICROSECOND)
    denominator = _MINUTE // _MICROSECOND
    return (2 * numerator + denominator) // (2 * denominator)


# ---------------------------------------------------------------- public pay functions

def dasher_pay(
    records: Iterable[object],
    *,
    base_rate_cents: int = 30,
    per_order: bool = False,
    peak_windows: Iterable[Sequence[object]] = (),
    peak_multiplier: int = 2,
    pay_canceled: bool = True,
    day_end: object = None,
) -> int:
    """Base problem: Return the pay of one dasher in whole cents."""
    def paid(open_count: int, _waiting: int) -> int:
        return open_count if per_order else min(open_count, 1)

    return _pay(records, _BASIC_STEPS, paid, base_rate_cents, peak_windows,
                peak_multiplier, pay_canceled, day_end)


def active_minutes(actions: Iterable[tuple[str, str]]) -> int:
    """Variant 1: Return the minutes during which at least one delivery is on board."""
    total = on_board = previous = 0
    for clock, action in actions:
        match = _CLOCK.fullmatch(clock) if isinstance(clock, str) else None
        if match is None:
            raise ValueError(f"bad clock time: {clock!r}")
        hour = int(match[1]) % 12 + (12 if match[3] == "pm" else 0)
        now = 60 * hour + int(match[2])
        if now < previous:
            raise ValueError("actions are out of time order")
        if on_board:
            total += now - previous
        if action == "pickup":
            on_board += 1
        elif action == "dropoff" and on_board:
            on_board -= 1
        else:
            raise ValueError(f"unexpected action at {clock}: {action!r}")
        previous = now
    if on_board:
        raise ValueError("a delivery was never dropped off")
    return total


def dasher_pay_with_waits(
    records: Iterable[object],
    *,
    base_rate_cents: int = 30,
    peak_windows: Iterable[Sequence[object]] = (),
    peak_multiplier: int = 2,
    pay_canceled: bool = True,
    day_end: object = None,
) -> int:
    """Variant 2: Return the pay in whole cents when store waits block the other orders."""
    def paid(open_count: int, waiting: int) -> int:
        return waiting if waiting else open_count

    return _pay(records, _WAIT_STEPS, paid, base_rate_cents, peak_windows,
                peak_multiplier, pay_canceled, day_end)


def peak_overlaps(
    peak_windows: Iterable[Sequence[object]],
    intervals: Iterable[Sequence[object]],
) -> list[timedelta]:
    """Variant 4: Return the peak duration inside each interval."""
    windows = _parse_windows(peak_windows)
    starts = [start for start, _ in windows]
    before = [_ZERO]  # before[k] is the total length of the first k windows
    for start, end in windows:
        before.append(before[-1] + (end - start))

    def peak_until(moment: datetime) -> timedelta:
        k = bisect_right(starts, moment)  # k windows start at or before this moment
        if k == 0:
            return _ZERO
        start, end = windows[k - 1]
        return before[k - 1] + min(moment, end) - start

    answers = []
    for start_raw, end_raw in intervals:
        start, end = _parse_time(start_raw), _parse_time(end_raw)
        if start > end:
            raise ValueError("an interval must not end before it starts")
        answers.append(peak_until(end) - peak_until(start))
    return answers


def pay_all_dashers(records: Iterable[object], **options) -> dict[str, int]:
    """Follow-up 8: Return the pay in whole cents for each dasher id."""
    groups: dict[str, list[Event]] = {}
    for record in records:
        event = parse_event(record)
        groups.setdefault(event.dasher_id, []).append(event)
    # Every dasher needs the windows, and an iterator would be empty after the first one.
    options["peak_windows"] = list(options.get("peak_windows", ()))
    return {dasher: dasher_pay(events, **options) for dasher, events in groups.items()}


def courier_settlement(events: Iterable[Sequence[object]], rate: int) -> int:
    """Variant 5: Return the total settlement of one courier as an integer."""
    if type(rate) is not int or not 1 <= rate <= MAX_RATE:
        raise ValueError(f"rate must be an integer from 1 to {MAX_RATE}")
    started: dict[str, int] = {}
    ended: dict[str, tuple[int, str]] = {}
    for record in events:
        if not isinstance(record, (tuple, list)) or len(record) != 3:
            raise ValueError(f"bad event record: {record!r}")
        delivery_id, minute, status = record
        if not isinstance(delivery_id, str) or not delivery_id:
            raise ValueError("delivery_id must be a non-empty string")
        if type(minute) is not int or not 0 <= minute <= LAST_MINUTE:
            raise ValueError(f"minute must be an integer from 0 to {LAST_MINUTE}")
        # setdefault keeps the first value, so an exact repeat passes and a conflict does not.
        if status == ACCEPTED:
            if started.setdefault(delivery_id, minute) != minute:
                raise ValueError(f"delivery {delivery_id}: two different start minutes")
        elif status in (DELIVERED, CANCELLED):
            if ended.setdefault(delivery_id, (minute, status)) != (minute, status):
                raise ValueError(f"delivery {delivery_id}: two different end events")
        else:
            raise ValueError(f"unknown status: {status!r}")

    # The rate is per active delivery, so each complete delivery can be paid on its own.
    paid_minutes = 0
    for delivery_id, (end, _status) in ended.items():
        if delivery_id not in started:
            continue  # incomplete: no start event
        if end < started[delivery_id]:
            raise ValueError(f"delivery {delivery_id}: it ends before it starts")
        paid_minutes += end - started[delivery_id] + 1  # both end minutes count
    return paid_minutes * rate


def settle_from_text(text: str) -> int:
    """Variant 5: Return the total settlement for one input text in the "n rate" format."""
    def number(token: str) -> int:
        if not token or any(ch not in "0123456789" for ch in token):
            raise ValueError(f"not a whole number: {token!r}")
        return int(token)

    lines = [line.split() for line in text.strip().split("\n")]
    if len(lines[0]) != 2:
        raise ValueError("the first line must hold n and rate")
    count, rate = number(lines[0][0]), number(lines[0][1])
    if not 1 <= count <= MAX_EVENTS or count != len(lines) - 1:
        raise ValueError("n does not match the number of event lines")
    events = []
    for fields in lines[1:]:
        if len(fields) != 3:
            raise ValueError("an event line must hold delivery_id, minute and status")
        events.append((fields[0], number(fields[1]), fields[2]))
    return courier_settlement(events, rate)


if __name__ == "__main__":
    day = [("A", "d1", "2026-11-04 16:50:00", ACCEPTED),
           ("A", "d1", "2026-11-04 17:10:00", FULFILLED)]
    peak = [("2026-11-04 17:00:00", "2026-11-04 19:00:00")]
    print(dasher_pay(day), dasher_pay(day, peak_windows=peak))  # 600 900

"""Dasher pay computed with a single sweep over time-ordered delivery events.

The sweep turns the event log into gaps with constant order counts, and each gap is
paid in one step. Money stays in integer cents and is rounded once at the end.
"""
from __future__ import annotations

import re
from bisect import bisect_right
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

ACCEPTED = "ACCEPTED"
ARRIVED = "ARRIVED"
PICKED_UP = "PICKED_UP"
FULFILLED = "FULFILLED"
CANCELED = "CANCELED"

_CLOSING = frozenset({FULFILLED, CANCELED})
_BASIC_FLOW: dict[str | None, frozenset[str]] = {
    None: frozenset({ACCEPTED}),
    ACCEPTED: _CLOSING,
}
_STORE_FLOW: dict[str | None, frozenset[str]] = {
    None: frozenset({ACCEPTED}),
    ACCEPTED: frozenset({ARRIVED, PICKED_UP, FULFILLED, CANCELED}),
    ARRIVED: frozenset({PICKED_UP, CANCELED}),
    PICKED_UP: _CLOSING,
}
_RANK = {ACCEPTED: 0, ARRIVED: 1, PICKED_UP: 2, FULFILLED: 3, CANCELED: 3}

_STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[ T]([01][0-9]|2[0-3]):[0-9]{2}(:[0-9]{2})?")
_CLOCK = re.compile(r"(1[0-2]|[1-9]):([0-5][0-9])(am|pm)")
_EPOCH = datetime(1970, 1, 1)
_ZERO = timedelta(0)
_MICROSECOND = timedelta(microseconds=1)
_MICROS_PER_MINUTE = timedelta(minutes=1) // _MICROSECOND


@dataclass(frozen=True)
class Event:
    """One status change of one order."""

    order_id: str
    dasher_id: str
    timestamp: datetime
    status: str


@dataclass(frozen=True)
class Gap:
    """A stretch of time in which the order counts do not change."""

    start: datetime
    stop: datetime
    open_count: int
    waiting_count: int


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

def _gaps(
    events: Sequence[Event],
    flow: Mapping[str | None, frozenset[str]],
    day_end: datetime | None,
) -> Iterator[Gap]:
    """Validate the log and yield one Gap for each stretch of time between events."""
    if not events:
        return
    status_of: dict[str, str] = {}
    open_orders: set[str] = set()
    waiting_orders: set[str] = set()
    dasher_id = events[0].dasher_id
    now = events[0].timestamp

    for event in events:
        if event.dasher_id != dasher_id:
            raise ValueError("events belong to more than one dasher")
        if event.timestamp < now:
            raise ValueError("events are out of time order")
        if event.timestamp > now:
            yield Gap(now, event.timestamp, len(open_orders), len(waiting_orders))
            now = event.timestamp

        current = status_of.get(event.order_id)
        if event.status not in flow.get(current, frozenset()):
            raise ValueError(f"order {event.order_id}: {current} cannot become {event.status}")
        status_of[event.order_id] = event.status

        if event.status == ACCEPTED:
            open_orders.add(event.order_id)
        elif event.status == ARRIVED:
            waiting_orders.add(event.order_id)
        elif event.status == PICKED_UP:
            waiting_orders.discard(event.order_id)
        else:
            open_orders.discard(event.order_id)

    if day_end is None:
        if open_orders:
            raise ValueError("an order is still open and no day_end was given")
        return
    if day_end < now:
        raise ValueError("an event lies after day_end")
    if day_end > now:
        yield Gap(now, day_end, len(open_orders), len(waiting_orders))


def _weighted_time(
    gaps: Iterable[Gap],
    windows: Sequence[tuple[datetime, datetime]],
    paid_orders: Callable[[Gap], int],
    peak_multiplier: int,
) -> timedelta:
    """Add up the gaps, each scaled by its paid order count and its peak share.

    Gaps and windows are both sorted, so one index over the windows is enough.
    """
    total = _ZERO
    w = 0
    for gap in gaps:
        peak = _ZERO
        while w < len(windows) and windows[w][0] < gap.stop:
            window_start, window_end = windows[w]
            overlap = min(gap.stop, window_end) - max(gap.start, window_start)
            peak += max(overlap, _ZERO)
            w += 1
        total += paid_orders(gap) * ((gap.stop - gap.start) + (peak_multiplier - 1) * peak)
    return total


def _to_cents(weighted: timedelta, base_rate_cents: int) -> int:
    """Convert weighted time to whole cents. Half a cent rounds up."""
    micros = weighted // _MICROSECOND
    return (2 * base_rate_cents * micros + _MICROS_PER_MINUTE) // (2 * _MICROS_PER_MINUTE)


def _require_int(name: str, value: object, minimum: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


def _compute_pay(
    records: Iterable[object],
    flow: Mapping[str | None, frozenset[str]],
    paid_orders: Callable[[Gap], int],
    base_rate_cents: int,
    peak_windows: Iterable[Sequence[object]],
    peak_multiplier: int,
    pay_canceled: bool,
    day_end: object,
) -> int:
    """Shared pipeline: parse, validate, sweep, and convert to cents."""
    _require_int("base_rate_cents", base_rate_cents, 0)
    _require_int("peak_multiplier", peak_multiplier, 1)
    events = [parse_event(record) for record in records]
    windows = _parse_windows(peak_windows)
    end = None if day_end is None else _parse_time(day_end)

    gaps = list(_gaps(events, flow, end))
    if not pay_canceled:
        canceled = {e.order_id for e in events if e.status == CANCELED}
        gaps = list(_gaps([e for e in events if e.order_id not in canceled], flow, end))
    return _to_cents(_weighted_time(gaps, windows, paid_orders, peak_multiplier), base_rate_cents)


# ---------------------------------------------------------------- public functions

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
    """Return the pay of one dasher for one day in whole cents."""
    def paid_orders(gap: Gap) -> int:
        return gap.open_count if per_order else min(gap.open_count, 1)

    return _compute_pay(records, _BASIC_FLOW, paid_orders, base_rate_cents, peak_windows,
                        peak_multiplier, pay_canceled, day_end)


def dasher_pay_with_waits(
    records: Iterable[object],
    *,
    base_rate_cents: int = 30,
    peak_windows: Iterable[Sequence[object]] = (),
    peak_multiplier: int = 2,
    pay_canceled: bool = True,
    day_end: object = None,
) -> int:
    """Return the pay in whole cents when a store wait pauses the other open orders."""
    def paid_orders(gap: Gap) -> int:
        return gap.waiting_count or gap.open_count

    return _compute_pay(records, _STORE_FLOW, paid_orders, base_rate_cents, peak_windows,
                        peak_multiplier, pay_canceled, day_end)


def _clock_to_minutes(clock: object) -> int:
    match = _CLOCK.fullmatch(clock) if isinstance(clock, str) else None
    if match is None:
        raise ValueError(f"bad clock time: {clock!r}")
    hour = int(match[1]) % 12
    if match[3] == "pm":
        hour += 12
    return 60 * hour + int(match[2])


def active_minutes(actions: Iterable[tuple[str, str]]) -> int:
    """Return the minutes during which at least one delivery is on board."""
    total = on_board = previous = 0
    for clock, action in actions:
        now = _clock_to_minutes(clock)
        if now < previous:
            raise ValueError("actions are out of time order")
        if on_board > 0:
            total += now - previous
        if action == "pickup":
            on_board += 1
        elif action == "dropoff" and on_board > 0:
            on_board -= 1
        else:
            raise ValueError(f"unexpected action at {clock}: {action!r}")
        previous = now
    if on_board:
        raise ValueError("a delivery was never dropped off")
    return total


def peak_overlaps(
    peak_windows: Iterable[Sequence[object]],
    intervals: Iterable[Sequence[object]],
) -> list[timedelta]:
    """Return the peak duration inside each interval, using prefix sums and binary search."""
    windows = _parse_windows(peak_windows)
    starts = [start for start, _ in windows]
    prefix = [_ZERO]
    for start, end in windows:
        prefix.append(prefix[-1] + (end - start))

    def peak_before(moment: datetime) -> timedelta:
        index = bisect_right(starts, moment) - 1
        if index < 0:
            return _ZERO
        start, end = windows[index]
        return prefix[index] + (min(moment, end) - start)

    overlaps: list[timedelta] = []
    for raw_start, raw_end in intervals:
        start, end = _parse_time(raw_start), _parse_time(raw_end)
        if end < start:
            raise ValueError("an interval must not end before it starts")
        overlaps.append(peak_before(end) - peak_before(start))
    return overlaps


def pay_all_dashers(records: Iterable[object], **options) -> dict[str, int]:
    """Return the pay in whole cents for each dasher id."""
    by_dasher: dict[str, list[Event]] = {}
    for record in records:
        event = parse_event(record)
        by_dasher.setdefault(event.dasher_id, []).append(event)
    return {dasher_id: dasher_pay(events, **options) for dasher_id, events in by_dasher.items()}


DELIVERED = "DELIVERED"
CANCELLED = "CANCELLED"
LAST_MINUTE = 1440
MAX_RATE = 10_000
MAX_EVENTS = 100_000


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

"""In-memory billing for delivery drivers.

The module covers accrued cost, payments up to a cutoff, dated hourly rates, and the peak
number of drivers active at once in the last 24 hours. Times are whole Unix seconds and
deliveries are half-open intervals [start, end). Money is kept as integers, so no
fraction of a cent is lost before a value is returned.
"""

from __future__ import annotations

import heapq
import re
from bisect import bisect_left, bisect_right, insort
from decimal import Decimal, InvalidOperation
from fractions import Fraction

HOUR_SECONDS = 3600
DAY_SECONDS = 24 * HOUR_SECONDS
MAX_DELIVERY_SECONDS = 3 * HOUR_SECONDS
MAX_TIMESTAMP = 2**63 - 1
MAX_HOURLY_RATE = 1_000_000

# Charges are stored as (cents per hour) * seconds.
UNITS_PER_CENT = HOUR_SECONDS
UNITS_PER_DOLLAR = 100 * UNITS_PER_CENT

_PLAIN_NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+)?")

Interval = tuple[int, int]


class ActiveLimitError(ValueError):
    """Raised when a delivery would exceed a driver's limit of active deliveries."""


def _require_int(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int, got {value!r}")


def _require_time(name: str, value: int) -> None:
    _require_int(name, value)
    if value < 0 or value > MAX_TIMESTAMP:
        raise ValueError(f"{name} is out of range: {value}")


def _parse_rate(rate: float | int | str | Decimal) -> int:
    """Convert a rate in dollars per hour to whole cents per hour."""
    if isinstance(rate, bool) or not isinstance(rate, (int, float, str, Decimal)):
        raise ValueError(f"unsupported rate: {rate!r}")
    if isinstance(rate, str) and _PLAIN_NUMBER.fullmatch(rate) is None:
        raise ValueError(f"rate is not a plain number: {rate!r}")
    try:
        dollars = Decimal(str(rate))
    except InvalidOperation:
        raise ValueError(f"rate is not a number: {rate!r}") from None
    if not dollars.is_finite() or dollars < 0 or dollars > MAX_HOURLY_RATE:
        raise ValueError(f"rate must be between 0 and {MAX_HOURLY_RATE}: {rate!r}")
    cents = dollars.quantize(Decimal("0.01"))
    if cents != dollars:
        raise ValueError(f"rate must be a whole number of cents: {rate!r}")
    return int(cents.scaleb(2))


class _RateSchedule:
    """The rates of one driver, sorted by effective time."""

    def __init__(self, cents: int) -> None:
        self._times: list[int] = [-1]
        self._cents: list[int] = [cents]

    def set_rate(self, effective_time: int, cents: int) -> None:
        index = bisect_left(self._times, effective_time)
        if index < len(self._times) and self._times[index] == effective_time:
            self._cents[index] = cents
        else:
            self._times.insert(index, effective_time)
            self._cents.insert(index, cents)

    def flat_charge(self, start: int, end: int) -> int:
        """Price the whole interval at the rate in effect at its start."""
        return self._cents[bisect_right(self._times, start) - 1] * (end - start)

    def split_charge(self, start: int, end: int) -> int:
        """Price each second of the interval at the rate in effect in that second."""
        first = bisect_right(self._times, start) - 1
        last = bisect_left(self._times, end)
        units = 0
        for index in range(first, last):
            piece_start = max(start, self._times[index])
            piece_end = end if index + 1 == last else self._times[index + 1]
            units += self._cents[index] * (piece_end - piece_start)
        return units


def _merge_intervals(intervals: list[Interval]) -> list[Interval]:
    """Merge overlapping or touching intervals into sorted, disjoint blocks."""
    merged: list[Interval] = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], end)
        else:
            merged.append((start, end))
    return merged


def _sweep(intervals: list[Interval]) -> tuple[int, list[Interval]]:
    """Return the maximum overlap and the maximal windows where it is reached."""
    deltas: dict[int, int] = {}
    for start, end in intervals:
        deltas[start] = deltas.get(start, 0) + 1
        deltas[end] = deltas.get(end, 0) - 1

    peak = 0
    active = 0
    window_start: int | None = None
    windows: list[Interval] = []
    for time in sorted(deltas):
        active += deltas[time]
        if active > peak:
            peak = active
            windows = []
            window_start = time
        elif active == peak and peak > 0:
            if window_start is None:
                window_start = time
        elif window_start is not None:
            windows.append((window_start, time))
            window_start = None
    return peak, windows


class _DriverRegistry:
    """Driver registration and rate history shared by both billing systems."""

    def __init__(self) -> None:
        self._schedules: dict[int, _RateSchedule] = {}

    def add_driver(self, driver_id: int, usd_hourly_rate: float) -> None:
        """Register a new driver with an initial hourly rate."""
        _require_int("driver_id", driver_id)
        if driver_id in self._schedules:
            raise ValueError(f"driver {driver_id} already exists")
        self._schedules[driver_id] = _RateSchedule(_parse_rate(usd_hourly_rate))

    def update_driver_rate(self, driver_id: int, new_rate: float, effective_time: int) -> None:
        """Set a driver's rate from effective_time until the next later change."""
        schedule = self._schedule_of(driver_id)
        _require_time("effective_time", effective_time)
        schedule.set_rate(effective_time, _parse_rate(new_rate))

    def _schedule_of(self, driver_id: int) -> _RateSchedule:
        _require_int("driver_id", driver_id)
        if driver_id not in self._schedules:
            raise ValueError(f"unknown driver {driver_id}")
        return self._schedules[driver_id]


class DeliveryBillingSystem(_DriverRegistry):
    """Tracks delivery cost, payments and driver activity.

    Args:
        split_on_rate_change: price each second at its own rate, and not the whole
            delivery at the rate in effect at its start.
        max_active_per_driver: the most deliveries one driver may have active at once.
    """

    def __init__(
        self,
        split_on_rate_change: bool = False,
        max_active_per_driver: int | None = None,
    ) -> None:
        super().__init__()
        if max_active_per_driver is not None:
            _require_int("max_active_per_driver", max_active_per_driver)
            if max_active_per_driver < 1:
                raise ValueError("max_active_per_driver must be at least 1")
        self._split_on_rate_change = split_on_rate_change
        self._max_active = max_active_per_driver
        self._total_units = 0
        self._unpaid_units = 0
        self._unpaid_by_driver: dict[int, int] = {}
        self._pending: list[tuple[int, int, int]] = []  # heap of (end, driver_id, units)
        self._paid_through = -1
        self._deliveries: list[tuple[int, int, int]] = []  # sorted (end, start, driver_id)
        self._driver_deliveries: dict[int, list[Interval]] = {}  # sorted (end, start)

    def record_delivery(self, driver_id: int, start_time: int, end_time: int) -> None:
        """Record one finished delivery and accrue its cost."""
        schedule = self._schedule_of(driver_id)
        _require_time("start_time", start_time)
        _require_time("end_time", end_time)
        if not 0 < end_time - start_time <= MAX_DELIVERY_SECONDS:
            raise ValueError("a delivery must last between 1 second and 3 hours")
        if self._max_active is not None:
            self._enforce_limit(driver_id, start_time, end_time)
            history = self._driver_deliveries.setdefault(driver_id, [])
            insort(history, (end_time, start_time))

        if self._split_on_rate_change:
            units = schedule.split_charge(start_time, end_time)
        else:
            units = schedule.flat_charge(start_time, end_time)
        self._total_units += units
        self._unpaid_units += units
        self._unpaid_by_driver[driver_id] = self._unpaid_by_driver.get(driver_id, 0) + units
        heapq.heappush(self._pending, (end_time, driver_id, units))
        insort(self._deliveries, (end_time, start_time, driver_id))

    def get_total_cost(self) -> float:
        """Return the cost of all recorded deliveries in dollars. O(1)."""
        return self._total_units / UNITS_PER_DOLLAR

    def pay_up_to(self, cutoff_time: int) -> None:
        """Pay every unpaid delivery that ended at or before cutoff_time."""
        _require_time("cutoff_time", cutoff_time)
        if cutoff_time <= self._paid_through:
            return
        self._paid_through = cutoff_time
        while self._pending and self._pending[0][0] <= cutoff_time:
            _, driver_id, units = heapq.heappop(self._pending)
            self._unpaid_units -= units
            self._unpaid_by_driver[driver_id] -= units

    def get_unpaid_amount(self) -> float:
        """Return the recorded cost that is not paid yet, in dollars. O(1)."""
        return self._unpaid_units / UNITS_PER_DOLLAR

    def get_driver_unpaid_amount(self, driver_id: int) -> float:
        """Return the amount owed to one driver, in dollars. O(1)."""
        self._schedule_of(driver_id)
        return self._unpaid_by_driver.get(driver_id, 0) / UNITS_PER_DOLLAR

    def max_simultaneous_drivers_in_past_24_hours(self, now: int) -> int:
        """Return the peak number of distinct active drivers in [now - 86400, now]."""
        peak, _ = _sweep(self._active_blocks(now))
        return peak

    def peak_driver_windows_in_past_24_hours(self, now: int) -> tuple[int, list[Interval]]:
        """Return the peak and the sorted, maximal windows in which it holds."""
        peak, windows = _sweep(self._active_blocks(now))
        return peak, [(start, min(end, now)) for start, end in windows]

    def _enforce_limit(self, driver_id: int, start: int, end: int) -> None:
        history = self._driver_deliveries.get(driver_id, [])
        low = bisect_left(history, (start + 1, 0))
        high = bisect_left(history, (end + MAX_DELIVERY_SECONDS, 0))
        overlapping = [
            (max(other_start, start), min(other_end, end))
            for other_end, other_start in history[low:high]
            if other_start < end
        ]
        peak, _ = _sweep(overlapping)
        if peak >= self._max_active:
            raise ActiveLimitError(
                f"driver {driver_id} already has {peak} active deliveries in that interval"
            )

    def _active_blocks(self, now: int) -> list[Interval]:
        """Return the merged activity of each driver that touches the 24-hour window."""
        _require_time("now", now)
        window_start = now - DAY_SECONDS
        low = bisect_left(self._deliveries, (window_start + 1,))
        high = bisect_left(self._deliveries, (now + MAX_DELIVERY_SECONDS + 1,))
        by_driver: dict[int, list[Interval]] = {}
        for index in range(low, high):
            end, start, driver_id = self._deliveries[index]
            if start <= now:
                by_driver.setdefault(driver_id, []).append((max(start, window_start), end))
        blocks: list[Interval] = []
        for intervals in by_driver.values():
            blocks.extend(_merge_intervals(intervals))
        return blocks


class HistoricalRateBilling(_DriverRegistry):
    """Billing with delivery ids, dated rates and a total that is rounded once.

    Args:
        half_cent_rule: "half_up" or "half_even", applied to the returned total only.
    """

    def __init__(self, half_cent_rule: str = "half_up") -> None:
        super().__init__()
        if half_cent_rule not in ("half_up", "half_even"):
            raise ValueError("half_cent_rule must be 'half_up' or 'half_even'")
        self._half_cent_rule = half_cent_rule
        self._seen_ids: set[int | str] = set()
        self._total_units = 0

    def record_delivery(
        self, delivery_id: int | str, driver_id: int, start_time: int, end_time: int
    ) -> bool:
        """Record a delivery. Return True if it is accepted and False if it is ignored."""
        if isinstance(delivery_id, bool) or not isinstance(delivery_id, (int, str)):
            raise ValueError(f"delivery_id must be an int or a str, got {delivery_id!r}")
        schedule = self._schedule_of(driver_id)
        _require_time("start_time", start_time)
        _require_time("end_time", end_time)
        if end_time <= start_time:
            raise ValueError("end_time must be after start_time")
        if delivery_id in self._seen_ids or end_time - start_time > MAX_DELIVERY_SECONDS:
            return False
        self._seen_ids.add(delivery_id)
        self._total_units += schedule.flat_charge(start_time, end_time)
        return True

    def get_total_cost(self) -> str:
        """Return the total in dollars with exactly two decimals."""
        cents, remainder = divmod(self._total_units, UNITS_PER_CENT)
        doubled = 2 * remainder
        if doubled > UNITS_PER_CENT:
            cents += 1
        elif doubled == UNITS_PER_CENT:
            if self._half_cent_rule == "half_up" or cents % 2 == 1:
                cents += 1
        return f"{cents // 100}.{cents % 100:02d}"

    def get_exact_total(self) -> Fraction:
        """Return the exact total in dollars."""
        return Fraction(self._total_units, UNITS_PER_DOLLAR)

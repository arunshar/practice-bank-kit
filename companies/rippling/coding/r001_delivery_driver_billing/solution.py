"""Delivery driver billing: accrued cost, payments and the peak number of active drivers.

All times are whole Unix seconds. A delivery is active from its start up to, but not
including, its end. See question.md for the full contract.
"""

from __future__ import annotations

import heapq
import re
from bisect import bisect_right, insort
from decimal import Decimal, InvalidOperation
from fractions import Fraction

SECONDS_PER_HOUR = 3600
SECONDS_PER_DAY = 86_400
MAX_DELIVERY_SECONDS = 3 * SECONDS_PER_HOUR
MAX_TIMESTAMP = 2**63 - 1
MAX_RATE_DOLLARS = 1_000_000

# Money is stored in "cent-seconds": (cents per hour) * (seconds worked).
# One dollar is 100 * 3600 of these units, so every charge is a whole number.
_UNITS_PER_CENT = SECONDS_PER_HOUR
_UNITS_PER_DOLLAR = 100 * SECONDS_PER_HOUR
# ASCII digits only. Decimal alone would also read '1_0', ' 10 ' and digits of other scripts.
_RATE_TEXT = re.compile(r"[0-9]+(\.[0-9]+)?")
# This value sorts after every driver id and start time in a tuple comparison.
_AFTER_ALL = float("inf")


def _check_int(name: str, value: int) -> None:
    # bool is a subclass of int, so True would otherwise pass as driver 1.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int, got {value!r}")


def _check_time(name: str, value: int) -> None:
    _check_int(name, value)
    if not 0 <= value <= MAX_TIMESTAMP:
        raise ValueError(f"{name} must be in [0, 2**63 - 1], got {value}")


def _rate_to_cents(rate: float | int | str | Decimal) -> int:
    """Convert dollars per hour to whole cents per hour without float error."""
    if isinstance(rate, bool) or not isinstance(rate, (int, float, str, Decimal)):
        raise ValueError(f"unsupported rate {rate!r}")
    if isinstance(rate, str) and not _RATE_TEXT.fullmatch(rate):
        raise ValueError(f"rate is not a plain number: {rate!r}")
    try:
        # str(15.15) is '15.15', while Decimal(15.15) would keep the binary error.
        dollars = Decimal(str(rate))
    except InvalidOperation:
        raise ValueError(f"rate is not a number: {rate!r}") from None
    if not dollars.is_finite() or not 0 <= dollars <= MAX_RATE_DOLLARS:
        raise ValueError(f"rate must be from 0 to {MAX_RATE_DOLLARS}, got {rate!r}")
    # The cap above keeps quantize inside 28 digits, and the comparison itself is exact.
    rounded = dollars.quantize(Decimal("0.01"))
    if rounded != dollars:
        raise ValueError(f"rate must be a whole number of cents, got {rate!r}")
    return int(rounded.scaleb(2))


class _RateHistory:
    """The hourly rates of one driver, ordered by the time they take effect."""

    def __init__(self, initial_cents: int) -> None:
        # Real timestamps are never negative, so -1 means "since forever".
        self._times = [-1]
        self._cents = [initial_cents]

    def set_from(self, effective_time: int, cents: int) -> None:
        i = bisect_right(self._times, effective_time)
        if self._times[i - 1] == effective_time:
            self._cents[i - 1] = cents  # the latest call wins for one instant
        else:
            self._times.insert(i, effective_time)
            self._cents.insert(i, cents)

    def charge_at_start_rate(self, start: int, end: int) -> int:
        i = bisect_right(self._times, start) - 1
        return self._cents[i] * (end - start)

    def charge_split(self, start: int, end: int) -> int:
        i = bisect_right(self._times, start) - 1
        units, left = 0, start
        while left < end:
            has_next = i + 1 < len(self._times)
            right = min(end, self._times[i + 1]) if has_next else end
            units += self._cents[i] * (right - left)
            left = right
            i += 1
        return units


def _merge(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Return the union of (start, end) intervals as sorted, disjoint blocks."""
    blocks: list[tuple[int, int]] = []
    for start, end in sorted(intervals):
        if blocks and start <= blocks[-1][1]:
            blocks[-1] = (blocks[-1][0], max(blocks[-1][1], end))
        else:
            blocks.append((start, end))
    return blocks


def _peak(blocks: list[tuple[int, int]]) -> tuple[int, list[tuple[int, int]]]:
    """Return the largest overlap of half-open blocks and every maximal window that has it."""
    change: dict[int, int] = {}
    for start, end in blocks:
        change[start] = change.get(start, 0) + 1
        change[end] = change.get(end, 0) - 1
    best, active, opened = 0, 0, None
    windows: list[tuple[int, int]] = []
    for time in sorted(change):
        # All changes at one instant apply together, so a handover never looks like overlap.
        active += change[time]
        if active > best:
            best, windows, opened = active, [], time
        elif active == best and best > 0:
            if opened is None:
                opened = time
        elif opened is not None:
            windows.append((opened, time))
            opened = None
    return best, windows


class ActiveLimitError(ValueError):
    """Raised when a delivery would give one driver too many active deliveries at once."""


class DeliveryBillingSystem:
    """Tracks delivery cost, payments and driver activity in memory.

    By default a delivery is priced at the rate in effect at its start. With
    split_on_rate_change=True, each second is priced at the rate in effect in that second.
    max_active_per_driver, when given, is the most deliveries that one driver may have
    active at the same instant.
    """

    def __init__(
        self,
        split_on_rate_change: bool = False,
        max_active_per_driver: int | None = None,
    ) -> None:
        if max_active_per_driver is not None:
            _check_int("max_active_per_driver", max_active_per_driver)
            if max_active_per_driver < 1:
                raise ValueError("max_active_per_driver must be at least 1")
        self._split = split_on_rate_change
        self._limit = max_active_per_driver
        self._rates: dict[int, _RateHistory] = {}
        self._total_units = 0
        self._paid_units = 0
        self._owed_units: dict[int, int] = {}
        # Unpaid deliveries as (end, driver_id, units), smallest end first.
        self._unpaid: list[tuple[int, int, int]] = []
        # Every delivery as (end, start, driver_id), sorted. Records arrive close to end
        # order, so an insert normally lands at or near the back.
        self._by_end: list[tuple[int, int, int]] = []
        # The same per driver as (end, start). It is used only when a limit is set.
        self._driver_by_end: dict[int, list[tuple[int, int]]] = {}

    def add_driver(self, driver_id: int, usd_hourly_rate: float) -> None:
        """Register a new driver and the rate that applies until an update takes effect.

        Raise ValueError for a repeated driver, or for a rate that is not a whole number of
        cents from 0 to 1,000,000 dollars.
        """
        _check_int("driver_id", driver_id)
        if driver_id in self._rates:
            raise ValueError(f"driver {driver_id} already exists")
        self._rates[driver_id] = _RateHistory(_rate_to_cents(usd_hourly_rate))
        self._owed_units[driver_id] = 0
        self._driver_by_end[driver_id] = []

    def update_driver_rate(self, driver_id: int, new_rate: float, effective_time: int) -> None:
        """Set the driver's rate from effective_time onward, up to any later rate change.

        Deliveries that are already recorded keep their cost.
        """
        self._check_driver(driver_id)
        _check_time("effective_time", effective_time)
        self._rates[driver_id].set_from(effective_time, _rate_to_cents(new_rate))

    def record_delivery(self, driver_id: int, start_time: int, end_time: int) -> None:
        """Record one completed delivery of an existing driver.

        Raise ValueError for an unknown driver, or for a duration that is not in
        (0, 3 hours]. Raise ActiveLimitError when the driver's limit would be broken.
        A rejected delivery changes nothing.
        """
        self._check_driver(driver_id)
        _check_time("start_time", start_time)
        _check_time("end_time", end_time)
        if not 0 < end_time - start_time <= MAX_DELIVERY_SECONDS:
            raise ValueError("a delivery must last more than 0 seconds and at most 3 hours")
        if self._limit is not None:
            self._check_limit(driver_id, start_time, end_time)
            insort(self._driver_by_end[driver_id], (end_time, start_time))

        history = self._rates[driver_id]
        price = history.charge_split if self._split else history.charge_at_start_rate
        units = price(start_time, end_time)
        self._total_units += units
        self._owed_units[driver_id] += units
        heapq.heappush(self._unpaid, (end_time, driver_id, units))
        insort(self._by_end, (end_time, start_time, driver_id))

    def get_total_cost(self) -> float:
        """Return the dollars accrued by all recorded deliveries, paid or not."""
        return self._total_units / _UNITS_PER_DOLLAR

    def pay_up_to(self, cutoff_time: int) -> None:
        """Pay every recorded, unpaid delivery whose end time is at most cutoff_time.

        The cutoff may repeat or move back. No delivery is ever paid twice.
        """
        _check_time("cutoff_time", cutoff_time)
        while self._unpaid and self._unpaid[0][0] <= cutoff_time:
            _, driver_id, units = heapq.heappop(self._unpaid)
            self._paid_units += units
            self._owed_units[driver_id] -= units

    def get_unpaid_amount(self) -> float:
        """Return the dollars recorded but not yet paid."""
        return (self._total_units - self._paid_units) / _UNITS_PER_DOLLAR

    def get_driver_unpaid_amount(self, driver_id: int) -> float:
        """Return the dollars recorded but not yet paid for one existing driver."""
        self._check_driver(driver_id)
        return self._owed_units[driver_id] / _UNITS_PER_DOLLAR

    def max_simultaneous_drivers_in_past_24_hours(self, now: int) -> int:
        """Return the peak number of distinct drivers active at one instant in
        [now - 86400, now].
        """
        return _peak(self._blocks_in_window(now))[0]

    def peak_driver_windows_in_past_24_hours(self, now: int) -> tuple[int, list[tuple[int, int]]]:
        """Return the peak and the sorted, maximal (start, end) windows that have it.

        Windows are cut to [now - 86400, now]. A window (now, now) means that the peak is
        reached only at the instant now. A peak of 0 comes with an empty list.
        """
        peak, windows = _peak(self._blocks_in_window(now))
        return peak, [(start, min(end, now)) for start, end in windows]

    def _check_driver(self, driver_id: int) -> None:
        _check_int("driver_id", driver_id)
        if driver_id not in self._rates:
            raise ValueError(f"unknown driver {driver_id}")

    def _check_limit(self, driver_id: int, start: int, end: int) -> None:
        # Overlap needs other_end > start and other_start < end. The 3-hour cap bounds the
        # end of such a delivery, so only a short slice of the driver's list matters.
        records = self._driver_by_end[driver_id]
        low = bisect_right(records, (start, _AFTER_ALL))
        high = bisect_right(records, (end + MAX_DELIVERY_SECONDS, _AFTER_ALL))
        clipped = [
            (max(s, start), min(e, end)) for e, s in records[low:high] if s < end
        ]
        if _peak(clipped)[0] + 1 > self._limit:
            raise ActiveLimitError(
                f"driver {driver_id} would have more than {self._limit} active deliveries"
            )

    def _blocks_in_window(self, now: int) -> list[tuple[int, int]]:
        """Return each driver's disjoint active blocks that touch the 24-hour window."""
        _check_time("now", now)
        window_start = now - SECONDS_PER_DAY
        # A delivery is active in the window when end > window_start and start <= now.
        low = bisect_right(self._by_end, (window_start, _AFTER_ALL))
        high = bisect_right(self._by_end, (now + MAX_DELIVERY_SECONDS, _AFTER_ALL))
        by_driver: dict[int, list[tuple[int, int]]] = {}
        for i in range(low, high):
            end, start, driver_id = self._by_end[i]
            if start <= now:
                by_driver.setdefault(driver_id, []).append((max(start, window_start), end))
        return [block for intervals in by_driver.values() for block in _merge(intervals)]


class HistoricalRateBilling:
    """The variant with delivery ids, dated rates and a total that is a string.

    half_cent_rule is 'half_up' or 'half_even'. It decides how a total that lies exactly
    halfway between two cents is shown.
    """

    def __init__(self, half_cent_rule: str = "half_up") -> None:
        if half_cent_rule not in ("half_up", "half_even"):
            raise ValueError("half_cent_rule must be 'half_up' or 'half_even'")
        self._half_even = half_cent_rule == "half_even"
        self._rates: dict[int, _RateHistory] = {}
        self._accepted: set[int | str] = set()
        self._total_units = 0

    def add_driver(self, driver_id: int, usd_hourly_rate: float) -> None:
        """Register a new driver and the rate that applies until an update takes effect.

        Raise ValueError for a repeated driver, or for a rate that is not a whole number of
        cents from 0 to 1,000,000 dollars.
        """
        _check_int("driver_id", driver_id)
        if driver_id in self._rates:
            raise ValueError(f"driver {driver_id} already exists")
        self._rates[driver_id] = _RateHistory(_rate_to_cents(usd_hourly_rate))

    def update_driver_rate(self, driver_id: int, new_rate: float, effective_time: int) -> None:
        """Set the driver's rate from effective_time onward, up to any later rate change.

        Deliveries that are already recorded keep their cost.
        """
        self._check_driver(driver_id)
        _check_time("effective_time", effective_time)
        self._rates[driver_id].set_from(effective_time, _rate_to_cents(new_rate))

    def record_delivery(
        self, delivery_id: int | str, driver_id: int, start_time: int, end_time: int
    ) -> bool:
        """Record a completed delivery and return True when it is accepted.

        Return False and change nothing when the id was accepted before, or when the
        delivery lasts more than 3 hours. An ignored delivery does not use up its id.
        Raise ValueError for an unknown driver or for an end that is not after the start.
        """
        if isinstance(delivery_id, bool) or not isinstance(delivery_id, (int, str)):
            raise ValueError(f"delivery_id must be an int or a str, got {delivery_id!r}")
        if delivery_id in self._accepted:
            return False
        self._check_driver(driver_id)
        _check_time("start_time", start_time)
        _check_time("end_time", end_time)
        if end_time <= start_time:
            raise ValueError("end_time must be after start_time")
        if end_time - start_time > MAX_DELIVERY_SECONDS:
            return False
        self._accepted.add(delivery_id)
        self._total_units += self._rates[driver_id].charge_at_start_rate(start_time, end_time)
        return True

    def get_total_cost(self) -> str:
        """Return the total in dollars with exactly two decimals, such as '135.30'."""
        cents, rest = divmod(self._total_units, _UNITS_PER_CENT)
        twice = 2 * rest
        tie_goes_up = not self._half_even or cents % 2 == 1
        if twice > _UNITS_PER_CENT or (twice == _UNITS_PER_CENT and tie_goes_up):
            cents += 1
        # The rounded value lives only in this string. The stored total stays exact.
        return f"{cents // 100}.{cents % 100:02d}"

    def get_exact_total(self) -> Fraction:
        """Return the exact total in dollars, with no rounding."""
        return Fraction(self._total_units, _UNITS_PER_DOLLAR)

    def _check_driver(self, driver_id: int) -> None:
        _check_int("driver_id", driver_id)
        if driver_id not in self._rates:
            raise ValueError(f"unknown driver {driver_id}")

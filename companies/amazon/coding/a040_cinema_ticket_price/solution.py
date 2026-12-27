"""Cinema ticket prices that accept new formats, showtimes, tiers and add-ons."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from bisect import bisect_right
from dataclasses import dataclass
from datetime import time
from decimal import Decimal
from fractions import Fraction
from math import floor
from typing import Iterable, Mapping, Sequence, Union

Number = Union[int, str, Decimal, Fraction]

# re.ASCII is not needed here, because [0-9] matches only the ten ASCII digits.
_NUMBER_TEXT = re.compile(r"[0-9]+(\.[0-9]+)?")


def _exact(value: object, what: str) -> Fraction:
    """Turn an accepted number into an exact, non-negative fraction."""
    if isinstance(value, bool) or not isinstance(value, (int, str, Decimal, Fraction)):
        raise ValueError(f"{what} must be an int, a str, a Decimal or a Fraction, got {value!r}")
    if isinstance(value, str) and not _NUMBER_TEXT.fullmatch(value):
        raise ValueError(f"{what} is not a plain decimal number: {value!r}")
    if isinstance(value, Decimal) and not value.is_finite():
        raise ValueError(f"{what} must be finite, got {value!r}")
    exact = Fraction(value)
    if exact < 0:
        raise ValueError(f"{what} must not be negative, got {value!r}")
    return exact


def _check_label(name: object, what: str) -> str:
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"{what} must be a non-blank string, got {name!r}")
    return name


@dataclass(frozen=True)
class Ticket:
    """One ticket, described by its labels.

    Raise ValueError for a blank or non-string label, and for add_ons given as
    one plain string.
    """

    movie_format: str
    showtime: str
    seat_tier: str
    add_ons: Sequence[str] = ()

    def __post_init__(self) -> None:
        if isinstance(self.add_ons, str):
            raise ValueError("add_ons must be a collection of labels, not one string")
        # Copy the labels, so a later change to the caller's list has no effect.
        object.__setattr__(self, "add_ons", tuple(self.add_ons))
        for name in (self.movie_format, self.showtime, self.seat_tier, *self.add_ons):
            if not isinstance(name, str) or not name.strip():
                raise ValueError(f"every label must be a non-blank string, got {name!r}")


class PriceRule(ABC):
    """A price or a multiplier that may depend on the ticket."""

    @abstractmethod
    def value_for(self, ticket: Ticket) -> Number:
        """Return the price or the multiplier that applies to this ticket."""


class _FixedValue(PriceRule):
    """A rule that gives the same value for every ticket."""

    def __init__(self, value: Number) -> None:
        """Store the value. Raise ValueError if it is negative or not a valid number."""
        self._value = _exact(value, "value")

    def value_for(self, ticket: Ticket) -> Number:
        """Return the stored value."""
        return self._value


class _RuleTable:
    """The rules of one kind, such as all seat tiers, looked up by label."""

    def __init__(self, kind: str, is_multiplier: bool) -> None:
        self._kind = kind
        self._is_multiplier = is_multiplier
        self._rules: dict[str, PriceRule] = {}

    def add(self, name: str, value: Number | PriceRule) -> None:
        _check_label(name, self._kind)
        if name in self._rules:
            raise ValueError(f"{self._kind} {name!r} already exists")
        if not isinstance(value, PriceRule):
            self._checked(value, name)  # A bad constant fails now, not at sale time.
            value = _FixedValue(value)
        self._rules[name] = value

    def value(self, name: str, ticket: Ticket) -> Fraction:
        if name not in self._rules:
            raise ValueError(f"unknown {self._kind}: {name!r}")
        return self._checked(self._rules[name].value_for(ticket), name)

    def _checked(self, value: object, name: str) -> Fraction:
        exact = _exact(value, f"{self._kind} {name!r}")
        if self._is_multiplier and exact == 0:
            raise ValueError(f"{self._kind} {name!r} must have a multiplier above zero")
        return exact


class PriceCatalog:
    """The known formats, showtimes, seat tiers and add-ons with their values.

    Every add method takes a label and either a number or a PriceRule. It raises
    ValueError for a blank label, a label that this kind already has, or a bad number.
    """

    def __init__(self) -> None:
        """Start with no entries of any kind."""
        self._formats = _RuleTable("movie format", is_multiplier=False)
        self._showtimes = _RuleTable("showtime", is_multiplier=True)
        self._seat_tiers = _RuleTable("seat tier", is_multiplier=True)
        self._add_ons = _RuleTable("add-on", is_multiplier=False)

    def add_format(self, name: str, price: Number | PriceRule) -> None:
        """Add a movie format with its base price, which is zero or more."""
        self._formats.add(name, price)

    def add_showtime(self, name: str, multiplier: Number | PriceRule) -> None:
        """Add a showtime slot with its multiplier, which is above zero."""
        self._showtimes.add(name, multiplier)

    def add_seat_tier(self, name: str, multiplier: Number | PriceRule) -> None:
        """Add a seat tier with its multiplier, which is above zero."""
        self._seat_tiers.add(name, multiplier)

    def add_add_on(self, name: str, price: Number | PriceRule) -> None:
        """Add an add-on with its price, which is zero or more."""
        self._add_ons.add(name, price)

    def _base_price(self, ticket: Ticket) -> Fraction:
        """Return the base price for the ticket's format. Raise ValueError if unknown."""
        return self._formats.value(ticket.movie_format, ticket)

    def _add_on_total(self, ticket: Ticket) -> Fraction:
        """Return the sum of the ticket's add-on prices. Raise ValueError if one is unknown."""
        return sum(
            (self._add_ons.value(name, ticket) for name in ticket.add_ons), Fraction(0)
        )

    def _showtime_multiplier(self, ticket: Ticket) -> Fraction:
        """Return the multiplier for the ticket's showtime. Raise ValueError if unknown."""
        return self._showtimes.value(ticket.showtime, ticket)

    def _seat_multiplier(self, ticket: Ticket) -> Fraction:
        """Return the multiplier for the ticket's seat tier. Raise ValueError if unknown."""
        return self._seat_tiers.value(ticket.seat_tier, ticket)


# Variant 1: prices from configuration.
def catalog_from_config(config: Mapping[str, Mapping[str, Number]]) -> PriceCatalog:
    """Return a catalog with every entry of the configuration.

    The keys are exactly formats, showtimes, seat_tiers and add_ons, and each one
    maps labels to numbers. Raise ValueError for a missing or an extra key, and for
    any entry that the catalog rejects.
    """
    catalog = PriceCatalog()
    adders = {
        "formats": catalog.add_format,
        "showtimes": catalog.add_showtime,
        "seat_tiers": catalog.add_seat_tier,
        "add_ons": catalog.add_add_on,
    }
    if set(config) != set(adders):
        raise ValueError(f"config keys must be exactly {sorted(adders)}")
    for section, add in adders.items():
        for name, value in config[section].items():
            add(name, value)
    return catalog


# Variant 3: showtime from the clock.
class ShowtimeSchedule:
    """Named showtime slots, each with the time of day when it starts."""

    def __init__(self, starts: Mapping[str, time]) -> None:
        """Store the slots, given in any order as a slot name and its start time.

        Raise ValueError for an empty schedule, a blank name, two slots with the
        same start, or a start that is not a time without a time zone.
        """
        if not starts:
            raise ValueError("a schedule needs at least one slot")
        for name, start in starts.items():
            _check_label(name, "slot")
            self._check_time(start)
        ordered = sorted((start, name) for name, start in starts.items())
        self._starts = [start for start, _ in ordered]
        self._names = [name for _, name in ordered]
        if len(set(self._starts)) != len(self._starts):
            raise ValueError("two slots have the same start time")

    def slot_at(self, moment: time) -> str:
        """Return the name of the slot that contains the moment.

        A slot includes its start and ends just before the next start. The last
        slot continues past midnight until the first start. Raise ValueError if the
        moment is not a time without a time zone.
        """
        self._check_time(moment)
        # Before the first start this index is -1, which is the last slot on purpose.
        return self._names[bisect_right(self._starts, moment) - 1]

    @staticmethod
    def _check_time(value: object) -> None:
        if not isinstance(value, time) or value.tzinfo is not None:
            raise ValueError(f"expected a time without a time zone, got {value!r}")


# Variant 4: promotions and taxes.
class PriceAdjustment(ABC):
    """A change to the price after the main formula, such as a promotion or a tax."""

    @abstractmethod
    def apply(self, amount: Fraction, ticket: Ticket) -> Number:
        """Return the new amount, which must not be negative."""


class PercentOff(PriceAdjustment):
    """A discount of a percentage between 0 and 100."""

    def __init__(self, percent: Number) -> None:
        """Store the percentage. Raise ValueError if it is outside 0 to 100."""
        self._percent = _exact(percent, "discount percentage")
        if self._percent > 100:
            raise ValueError("a discount cannot be above 100 percent")

    def apply(self, amount: Fraction, ticket: Ticket) -> Number:
        """Return the amount after the discount."""
        return amount * (100 - self._percent) / 100


class AmountOff(PriceAdjustment):
    """A discount of a fixed amount of money."""

    def __init__(self, amount: Number) -> None:
        """Store the discount. Raise ValueError if it is negative."""
        self._discount = _exact(amount, "discount")

    def apply(self, amount: Fraction, ticket: Ticket) -> Number:
        """Return the amount after the discount, or zero if the discount is larger."""
        return max(Fraction(0), amount - self._discount)


class SalesTax(PriceAdjustment):
    """A tax, given as a percentage of the amount."""

    def __init__(self, percent: Number) -> None:
        """Store the percentage. Raise ValueError if it is negative."""
        self._percent = _exact(percent, "tax percentage")

    def apply(self, amount: Fraction, ticket: Ticket) -> Number:
        """Return the amount with the tax included."""
        return amount * (100 + self._percent) / 100


class PriceCalculator:
    """Works out ticket prices from a catalog."""

    def __init__(
        self,
        catalog: PriceCatalog,
        adjustments: Iterable[PriceAdjustment] = (),
        places: int = 2,
    ) -> None:
        """Store the catalog, the adjustments in order, and the decimal places.

        Raise ValueError if places is not an int of zero or more.
        """
        if isinstance(places, bool) or not isinstance(places, int) or places < 0:
            raise ValueError(f"places must be an int of zero or more, got {places!r}")
        self._catalog = catalog
        self._adjustments = tuple(adjustments)
        self._places = places

    def price(self, ticket: Ticket) -> Decimal:
        """Return the final price, rounded once at the end with exact halves going up.

        The price is (base price + add-on prices) x showtime multiplier x seat-tier
        multiplier, followed by the adjustments. Raise ValueError for an unknown label.
        """
        return self._as_money(self._units(ticket))

    def order_total(self, tickets: Iterable[Ticket]) -> Decimal:
        """Return the sum of the rounded prices of the tickets, or zero for no tickets."""
        return self._as_money(sum(self._units(ticket) for ticket in tickets))

    def _units(self, ticket: Ticket) -> int:
        """Return the price in the smallest currency unit, such as cents."""
        catalog = self._catalog
        amount = catalog._base_price(ticket) + catalog._add_on_total(ticket)
        amount *= catalog._showtime_multiplier(ticket)
        amount *= catalog._seat_multiplier(ticket)
        for adjustment in self._adjustments:
            amount = _exact(adjustment.apply(amount, ticket), "adjusted price")
        # The amount is never negative, so adding a half and flooring rounds half up.
        return floor(amount * 10**self._places + Fraction(1, 2))

    def _as_money(self, units: int) -> Decimal:
        # Building from text is exact. Decimal arithmetic would round to 28 digits.
        return Decimal(f"{units}E-{self._places}")

"""Merchant payout reserve with one policy per source (j063).

All arithmetic is exact. Money is returned as a Decimal with two decimals.
Exact halves of a cent round up.
"""
from __future__ import annotations

import re
import sys
from collections.abc import Iterable, Mapping
from decimal import Decimal
from fractions import Fraction
from typing import Union

Number = Union[int, float, str, Decimal, Fraction]
Policy = tuple[Number, Number]  # (rate in percent, maximum reserve)

DEFAULT_SOURCE = "default"
MAX_LINES = 100_000

_PLAIN_NUMBER = re.compile(r"[0-9]+(\.[0-9]*)?|\.[0-9]+")


def _exact(value: Number) -> Fraction:
    """Convert one non-negative input value to an exact fraction."""
    if isinstance(value, bool):
        raise ValueError(f"not a number: {value!r}")
    if isinstance(value, str):
        if not _PLAIN_NUMBER.fullmatch(value):
            raise ValueError(f"not a plain non-negative number: {value!r}")
        return Fraction(value)
    try:
        # str() gives a float its shortest form, so 0.1 means one tenth.
        number = Fraction(str(value) if isinstance(value, float) else value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"not a finite number: {value!r}") from error
    if number < 0:
        raise ValueError(f"negative value: {value!r}")
    return number


def _cents(value: Fraction) -> int:
    """Round a non-negative amount to whole cents, with halves going up."""
    return (200 * value.numerator + value.denominator) // (2 * value.denominator)


def _money(cents: int) -> Decimal:
    # Building from text stays exact for any size.
    return Decimal(f"{cents // 100}.{cents % 100:02d}")


def _held(amount: Fraction, rate: Fraction, cap: Fraction) -> Fraction:
    return min(amount * rate / 100, cap)


def _read_policies(policies: Mapping[str, Policy]) -> dict[str, tuple[Fraction, Fraction]]:
    if DEFAULT_SOURCE not in policies:
        raise ValueError("the default policy is missing")
    return {name: (_exact(rate), _exact(cap)) for name, (rate, cap) in policies.items()}


def _held_by_source(
    volume: Mapping[str, Number], policies: Mapping[str, Policy]
) -> dict[str, Fraction]:
    table = _read_policies(policies)
    fallback = table[DEFAULT_SOURCE]
    return {
        source: _held(_exact(amount), *table.get(source, fallback))
        for source, amount in volume.items()
    }


def calculate_reserve(
    volume: Mapping[str, Number], policies: Mapping[str, Policy]
) -> Decimal:
    """Return the merchant's total reserve, rounded once to the cent.

    volume maps a source to its amount. policies maps a source to
    (rate in percent, maximum reserve) and must hold "default".
    Raise ValueError for a missing default or a bad value.
    """
    return _money(_cents(sum(_held_by_source(volume, policies).values(), Fraction(0))))


def parse_input(text: str) -> tuple[dict[str, Fraction], dict[str, Policy]]:
    """Read the stdin format and return (volume, policies).

    Amounts of a repeated volume source are added together.
    Raise ValueError for a repeated policy, a missing default, a bad value,
    a bad count, or missing or extra lines.
    """
    lines = [line.split() for line in text.splitlines() if line.strip()]
    position = 0

    def take(width: int) -> list[str]:
        nonlocal position
        if position >= len(lines) or len(lines[position]) != width:
            raise ValueError(f"expected a line with {width} field(s)")
        position += 1
        return lines[position - 1]

    def take_count() -> int:
        token = take(1)[0]
        if any(ch not in "0123456789" for ch in token) or int(token) > MAX_LINES:
            raise ValueError(f"bad count: {token!r}")
        return int(token)

    volume: dict[str, Fraction] = {}
    for _ in range(take_count()):
        source, amount = take(2)
        volume[source] = volume.get(source, Fraction(0)) + _exact(amount)

    policies: dict[str, Policy] = {}
    for _ in range(take_count()):
        source, rate, cap = take(3)
        if source in policies:
            raise ValueError(f"repeated policy: {source!r}")
        _exact(rate), _exact(cap)  # reject bad text early
        policies[source] = (rate, cap)

    if position != len(lines):
        raise ValueError("extra lines after the last policy")
    if DEFAULT_SOURCE not in policies:
        raise ValueError("the default policy is missing")
    return volume, policies


def solve(text: str) -> str:
    """Return the line to print for one complete input: the total, two decimals."""
    volume, policies = parse_input(text)
    return f"{calculate_reserve(volume, policies):f}"


# Variant 1: a reconstruction of part 1.
def single_reserve(amount: Number, rate_percent: Number, max_reserve: Number) -> Decimal:
    """Return the reserve for one amount under one rate and maximum, to the cent."""
    return _money(_cents(_held(_exact(amount), _exact(rate_percent), _exact(max_reserve))))


# Variant 2.
def reserve_by_source(
    volume: Mapping[str, Number], policies: Mapping[str, Policy]
) -> dict[str, Decimal]:
    """Return each source's reserve, each rounded to the cent for display.

    The shown values may not add up to calculate_reserve by a few cents.
    """
    return {
        source: _money(_cents(held))
        for source, held in _held_by_source(volume, policies).items()
    }


# Variant 3.
def reserve_rounded_per_source(
    volume: Mapping[str, Number], policies: Mapping[str, Policy]
) -> Decimal:
    """Round each source's reserve to the cent, then return the sum."""
    return _money(sum(_cents(held) for held in _held_by_source(volume, policies).values()))


# Variant 4 and follow-ups 3, 4 and 6.
class ReserveAccount:
    """A merchant's reserve while volume records and policy changes arrive."""

    def __init__(self, policies: Mapping[str, Policy]) -> None:
        """Start with no volume. policies must hold "default"."""
        self._policies = _read_policies(policies)
        self._volume: dict[str, Fraction] = {}
        self._held: dict[str, Fraction] = {}
        self._total = Fraction(0)

    def _refresh(self, sources: Iterable[str]) -> None:
        for source in sources:
            policy = self._policies.get(source, self._policies[DEFAULT_SOURCE])
            held = _held(self._volume[source], *policy)
            self._total += held - self._held.get(source, Fraction(0))
            self._held[source] = held

    def add_volume(self, source: str, amount: Number) -> Decimal:
        """Add an amount to a source and return the new total."""
        value = _exact(amount)
        self._volume[source] = self._volume.get(source, Fraction(0)) + value
        self._refresh([source])
        return self.total()

    def refund(self, source: str, amount: Number) -> Decimal:
        """Lower a source's volume and return the new total.

        Raise ValueError if the refund is larger than the source's volume.
        """
        value = _exact(amount)
        current = self._volume.get(source, Fraction(0))
        if value > current:
            raise ValueError(f"refund exceeds the volume of {source!r}")
        if source in self._volume:
            self._volume[source] = current - value
            self._refresh([source])
        return self.total()

    def set_policy(self, source: str, rate_percent: Number, max_reserve: Number) -> Decimal:
        """Add or replace one policy and return the new total."""
        self._policies[source] = (_exact(rate_percent), _exact(max_reserve))
        if source == DEFAULT_SOURCE:
            affected = [
                name for name in self._volume
                if name == DEFAULT_SOURCE or name not in self._policies
            ]
        else:
            affected = [source] if source in self._volume else []
        self._refresh(affected)
        return self.total()

    def total(self) -> Decimal:
        """Return the current total reserve, rounded once to the cent."""
        return _money(_cents(self._total))


if __name__ == "__main__":
    print(solve(sys.stdin.read()))

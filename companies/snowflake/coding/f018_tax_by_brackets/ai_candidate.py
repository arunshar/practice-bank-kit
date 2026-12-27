"""Progressive tax on an income, from a schedule of [upper_bound, tax_rate] layers.

calculate_tax and calculate_tax_cents answer one query with a single walk over
the schedule. TaxCalculator prepares prefix totals once and answers each query
with a binary search.
"""

from __future__ import annotations

from bisect import bisect_left
from typing import Optional, Sequence


def _is_int(value: object) -> bool:
    """bool is a subclass of int, so it has to be excluded by hand."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_rate(rate: object) -> None:
    if not _is_int(rate) or not 0 <= rate <= 100:
        raise ValueError(f"a tax rate must be an int from 0 to 100, got {rate!r}")


def _check_income(income: object) -> None:
    if not _is_int(income) or income < 0:
        raise ValueError(f"income must be an int of at least 0, got {income!r}")


def _checked_schedule(brackets: Sequence[Sequence[int]]) -> list[tuple[int, int]]:
    """Return a private copy of the schedule, or raise ValueError."""
    schedule: list[tuple[int, int]] = []
    previous_bound = 0
    for pair in brackets:
        try:
            bound, rate = pair
        except (TypeError, ValueError):
            raise ValueError(
                f"expected [upper_bound, tax_rate], got {pair!r}"
            ) from None
        # Starting previous_bound at 0 also rejects a first bound below 1.
        if not _is_int(bound) or bound <= previous_bound:
            raise ValueError("upper bounds must be ints that rise strictly from 1")
        _check_rate(rate)
        schedule.append((bound, rate))
        previous_bound = bound
    if not schedule:
        raise ValueError("the schedule needs at least one bracket")
    return schedule


def _taxed_layers(
    brackets: Sequence[Sequence[int]], income: int
) -> list[tuple[int, int]]:
    """Return (amount, tax_rate) for every layer that holds part of income."""
    schedule = _checked_schedule(brackets)
    _check_income(income)
    if income > schedule[-1][0]:
        raise ValueError("income is above the last upper bound")

    layers: list[tuple[int, int]] = []
    lower = 0
    for upper, rate in schedule:
        if income <= lower:
            break
        layers.append((min(income, upper) - lower, rate))
        lower = upper
    return layers


def calculate_tax(brackets: Sequence[Sequence[int]], income: int) -> float:
    """Return the total tax on income as a float, for example 2.65.

    Each item of brackets is [upper_bound, tax_rate], with the rate in percent.
    Raise ValueError for invalid input or an income above the last upper bound.
    """
    total = 0.0
    for amount, rate in _taxed_layers(brackets, income):
        total += amount * rate / 100
    return total


def calculate_tax_cents(brackets: Sequence[Sequence[int]], income: int) -> int:
    """Return the exact tax on income, in hundredths of the income unit.

    Each item of brackets is [upper_bound, tax_rate], with the rate in percent.
    Raise ValueError for invalid input or an income above the last upper bound.
    """
    return sum(amount * rate for amount, rate in _taxed_layers(brackets, income))


class TaxCalculator:
    """Answers tax questions about one fixed schedule.

    The constructor does the linear work once. Each tax query is then a binary
    search, and itemized bills are cached because the schedule never changes.
    """

    def __init__(
        self, brackets: Sequence[Sequence[int]], top_rate: Optional[int] = None
    ) -> None:
        """Store the schedule, or raise ValueError when it is invalid.

        top_rate is the percentage charged above the last upper bound. When it
        is None, an income above the last upper bound is an error.
        """
        schedule = _checked_schedule(brackets)
        if top_rate is not None:
            _check_rate(top_rate)

        # Layer i covers the money above _lowers[i], up to _uppers[i].
        # _base_cents[i] is the full tax on all layers below layer i.
        self._uppers = [upper for upper, _ in schedule]
        self._lowers = [0] + self._uppers
        self._rates = [rate for _, rate in schedule]
        self._base_cents = [0]
        for lower, upper, rate in zip(self._lowers, self._uppers, self._rates):
            self._base_cents.append(self._base_cents[-1] + (upper - lower) * rate)
        # The open top layer starts at the last upper bound.
        if top_rate:
            self._rates.append(top_rate)

        self._bills: dict[int, list[tuple[int, int, int]]] = {}

    def _layer_of(self, income: int) -> int:
        """Index of the layer that holds the last unit of income."""
        _check_income(income)
        layer = bisect_left(self._uppers, income)
        if layer == len(self._rates):
            raise ValueError("income is above the last upper bound")
        return layer

    def tax(self, income: int) -> float:
        """Return the total tax on income as a float, for example 2.65.

        Raise ValueError when income is invalid or no rate covers all of it.
        """
        return self.tax_cents(income) / 100

    def tax_cents(self, income: int) -> int:
        """Return the exact tax on income, in hundredths of the income unit.

        Raise ValueError when income is invalid or no rate covers all of it.
        """
        layer = self._layer_of(income)
        return self._base_cents[layer] + (income - self._lowers[layer]) * self._rates[layer]

    def breakdown(self, income: int) -> list[tuple[int, int, int]]:
        """Return (amount, tax_rate, tax_cents) for each layer that is used.

        The lowest layer comes first. Layers that hold none of the income are
        left out, so an income of 0 gives an empty list. Raise ValueError when
        income is invalid or no rate covers all of it.
        """
        last = self._layer_of(income)
        if income not in self._bills:
            rows: list[tuple[int, int, int]] = []
            for layer in range(last + 1):
                top = income if layer == last else self._uppers[layer]
                amount = top - self._lowers[layer]
                if amount > 0:
                    rate = self._rates[layer]
                    rows.append((amount, rate, amount * rate))
            self._bills[income] = rows
        return self._bills[income]

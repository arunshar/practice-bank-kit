"""Tax owed under a schedule of layers, each with its own percentage rate."""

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


def calculate_tax(brackets: Sequence[Sequence[int]], income: int) -> float:
    """Return the total tax on income as a float, for example 2.65.

    Each item of brackets is [upper_bound, tax_rate], with the rate in percent.
    Raise ValueError for invalid input or an income above the last upper bound.
    """
    return calculate_tax_cents(brackets, income) / 100


def calculate_tax_cents(brackets: Sequence[Sequence[int]], income: int) -> int:
    """Return the exact tax on income, in hundredths of the income unit.

    Each item of brackets is [upper_bound, tax_rate], with the rate in percent.
    Raise ValueError for invalid input or an income above the last upper bound.
    """
    schedule = _checked_schedule(brackets)
    _check_income(income)
    if income > schedule[-1][0]:
        raise ValueError("income is above the last upper bound")

    cents = 0
    lower = 0
    for upper, rate in schedule:
        if income <= lower:
            break
        # One unit taxed at r percent costs exactly r hundredths.
        cents += (min(income, upper) - lower) * rate
        lower = upper
    return cents


class TaxCalculator:
    """Answers tax questions about one fixed schedule.

    Later changes to the list that was passed in have no effect.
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
        self._lowers = [0]
        self._rates = [rate for _, rate in schedule]
        self._base_cents = [0]
        for upper, rate in schedule:
            layer_cents = (upper - self._lowers[-1]) * rate
            self._base_cents.append(self._base_cents[-1] + layer_cents)
            self._lowers.append(upper)
        # The two lists above now have one extra entry, which describes the
        # open top layer. Its rate exists only when the caller gave one.
        if top_rate is not None:
            self._rates.append(top_rate)

    def _layer_of(self, income: int) -> int:
        """Index of the layer that holds the last unit of income."""
        _check_income(income)
        # bisect_left finds the first upper bound >= income, so an income
        # equal to a bound stays in the layer that ends there.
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
        rows: list[tuple[int, int, int]] = []
        for layer in range(last + 1):
            top = income if layer == last else self._uppers[layer]
            amount = top - self._lowers[layer]
            if amount > 0:
                rate = self._rates[layer]
                rows.append((amount, rate, amount * rate))
        return rows

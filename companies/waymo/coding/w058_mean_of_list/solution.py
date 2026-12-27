"""Arithmetic mean of a list, with practice variants. Standard library only."""

from __future__ import annotations

import math
import re
from fractions import Fraction
from typing import Iterable, Sequence, Union

Number = Union[int, float]

# [0-9] is spelled out because \d and float() also accept non-ASCII digits.
_INTEGER = re.compile(r"[+-]?[0-9]+")
_DECIMAL = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?")


def _require_finite(value: Number) -> None:
    # An int is always finite. math.isfinite would overflow on a huge int.
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"value is not finite: {value!r}")


def average(table: Sequence[Number]) -> Number:
    """Return the arithmetic mean of table, or 0 when table is empty."""
    if not table:
        return 0
    return sum(table) / len(table)


def average_from_line(line: str) -> str:
    """Return, as text, the mean of the whitespace-separated numbers in line.

    A blank line gives "0". A token that is not a finite ASCII number raises
    ValueError, and so does a mean too large for a float.
    """
    values: list[Number] = []
    for token in line.split():
        if _INTEGER.fullmatch(token):
            values.append(int(token))  # keep integers exact
        elif _DECIMAL.fullmatch(token):
            number = float(token)
            _require_finite(number)  # "1e999" parses to infinity
            values.append(number)
        else:
            raise ValueError(f"not a number: {token!r}")
    try:
        return str(average(values))
    except OverflowError as error:  # huge integer tokens
        raise ValueError("the mean is too large for a float") from error


def precise_average(values: Sequence[Number]) -> Number:
    """Return the true mean of finite numbers, rounded once to a float.

    Return 0 when values is empty. Raise ValueError for NaN or infinity.
    """
    if not values:
        return 0
    total = Fraction(0)
    for value in values:
        _require_finite(value)
        total += Fraction(value)  # every finite float is an exact fraction
    return float(total / len(values))


class RunningAverage:
    """The mean of the values added so far."""

    def __init__(self) -> None:
        self.count = 0
        self._mean = 0.0

    def add(self, value: Number) -> None:
        """Include one finite value. Raise ValueError for NaN or infinity."""
        _require_finite(value)
        count = self.count + 1
        # Dividing each term first keeps the step finite for opposite huge values.
        # Compute before storing, so a huge int that overflows leaves no trace.
        mean = self._mean + (value / count - self._mean / count)
        self.count, self._mean = count, mean

    def value(self) -> Number:
        """Return the current mean, or 0 when nothing has been added."""
        return self._mean if self.count else 0


def combine_averages(parts: Iterable[tuple[Number, int]]) -> Number:
    """Return the overall mean from (mean, count) pairs, or 0 with no values.

    Raise ValueError for a negative or non-integer count, or for a mean that is
    not finite in a pair with a positive count.
    """
    total_count = 0
    result = 0.0
    for mean, count in parts:
        if not isinstance(count, int) or count < 0:
            raise ValueError(f"bad count: {count!r}")
        if count == 0:
            continue
        _require_finite(mean)
        total_count += count
        weight = count / total_count
        # A weighted step, so that mean * count is never formed.
        result = result * (1 - weight) + mean * weight
    return result if total_count else 0

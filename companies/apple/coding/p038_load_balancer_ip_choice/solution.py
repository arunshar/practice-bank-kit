"""p038: choose one backend IP per request, evenly or in proportion to weights.

Every class and function that draws takes an optional `rng`, a `random.Random`
object. When it is None, the shared generator of the `random` module is used.
"""

from __future__ import annotations

import random
from bisect import bisect_left
from fractions import Fraction
from itertools import accumulate
from math import isfinite, lcm
from typing import Any, Optional, Sequence


def _source(rng: Optional[random.Random]) -> Any:
    """Return the caller's generator, or the shared one of the random module."""
    return random if rng is None else rng


def _check_whole(value: object, smallest: int, what: str) -> None:
    """Reject non-integers (bool included) and integers below `smallest`."""
    if isinstance(value, bool) or not isinstance(value, int) or value < smallest:
        raise ValueError(f"{what} must be an integer of at least {smallest}")


def _check_lengths(names: Sequence[str], numbers: Sequence[object]) -> None:
    if not names or len(names) != len(numbers):
        raise ValueError("the two lists must have the same nonzero length")


# ---------------------------------------------------------------- Part 1

def pick_random(ips: Sequence[str], rng: Optional[random.Random] = None) -> str:
    """Return one entry of ips, each position with probability 1 / len(ips).

    Raise ValueError when ips is empty.
    """
    if not ips:
        raise ValueError("ips must not be empty")
    return ips[_source(rng).randrange(len(ips))]  # the upper end is excluded


def pick_from_fraction(ips: Sequence[str], fraction: float) -> str:
    """Return ips[i] for the i with i / n <= fraction < (i + 1) / n, n = len(ips).

    fraction is a number in [0, 1), such as a result of random.random(). The
    product fraction * n is rounded as a float, so a fraction within rounding
    error of a boundary may land on either side of it.
    Raise ValueError when ips is empty or fraction is outside [0, 1).
    """
    if not ips:
        raise ValueError("ips must not be empty")
    if not 0 <= fraction < 1:  # NaN fails this comparison too
        raise ValueError("fraction must be in [0, 1)")
    return ips[int(fraction * len(ips))]


# ---------------------------------------------------------------- Part 2

def pick_weighted(
    ips: Sequence[str], weights: Sequence[int], rng: Optional[random.Random] = None
) -> str:
    """Return one entry of ips, entry i with probability weights[i] / sum(weights).

    Raise ValueError when the lists are empty or differ in length, or when a
    weight is not an integer of at least 1.
    """
    _check_lengths(ips, weights)
    for weight in weights:
        _check_whole(weight, 1, "a weight")
    draw = _source(rng).randint(1, sum(weights))  # both ends are included
    running = 0
    for ip, weight in zip(ips, weights):
        running += weight
        if draw <= running:
            return ip
    raise AssertionError("not reached: draw is at most the sum of the weights")


class WeightedPicker:
    """Many weighted picks from fixed lists of IPs and weights."""

    def __init__(
        self,
        ips: Sequence[str],
        weights: Sequence[int],
        rng: Optional[random.Random] = None,
    ) -> None:
        """Store the lists. Later changes to the caller's lists have no effect.

        Raise ValueError when the lists are empty or differ in length, or when
        a weight is not an integer of at least 1.
        """
        _check_lengths(ips, weights)
        for weight in weights:
            _check_whole(weight, 1, "a weight")
        self._ips = list(ips)
        self._prefix = list(accumulate(weights))
        self._rng = _source(rng)

    def pick(self) -> str:
        """Return one IP, entry i with probability weights[i] / sum(weights)."""
        draw = self._rng.randint(1, self._prefix[-1])
        # The first position whose running total reaches the draw.
        return self._ips[bisect_left(self._prefix, draw)]


# ---------------------------------------------------------------- Variants

class CountryPicker:
    """Many picks of a country in proportion to its population."""

    def __init__(
        self,
        countries: Sequence[str],
        populations: Sequence[int],
        rng: Optional[random.Random] = None,
    ) -> None:
        """Store the lists. A population of 0 is allowed.

        Raise ValueError when the lists are empty or differ in length, when a
        population is not an integer of at least 0, or when all of them are 0.
        """
        _check_lengths(countries, populations)
        for population in populations:
            _check_whole(population, 0, "a population")
        self._countries = list(countries)
        self._prefix = list(accumulate(populations))
        if self._prefix[-1] == 0:
            raise ValueError("at least one population must be positive")
        self._rng = _source(rng)

    def pick(self) -> str:
        """Return country i with probability populations[i] / sum(populations).

        A country with population 0 is never returned.
        """
        # The draw starts at 1. A zero entry repeats the running total before
        # it, so the leftmost match skips it.
        draw = self._rng.randint(1, self._prefix[-1])
        return self._countries[bisect_left(self._prefix, draw)]


class UpdatablePicker:
    """Weighted picks while the weights change between picks."""

    def __init__(
        self,
        ips: Sequence[str],
        weights: Sequence[int],
        rng: Optional[random.Random] = None,
    ) -> None:
        """Store the lists. A weight of 0 is allowed and switches an entry off.

        Raise ValueError when the lists are empty or differ in length, or when
        a weight is not an integer of at least 0.
        """
        _check_lengths(ips, weights)
        for weight in weights:
            _check_whole(weight, 0, "a weight")
        self._ips = list(ips)
        self._weights = list(weights)
        self._total = sum(weights)
        self._rng = _source(rng)
        # Fenwick tree with 1-based positions. Node p holds the sum of the
        # (p & -p) weights that end at position p.
        size = len(self._ips)
        self._tree = [0] + self._weights
        for position in range(1, size + 1):
            parent = position + (position & -position)
            if parent <= size:
                self._tree[parent] += self._tree[position]
        self._top_step = 1 << (size.bit_length() - 1)

    def set_weight(self, index: int, weight: int) -> None:
        """Replace the weight of the entry at index, counted from 0.

        Raise ValueError and change nothing when index is not an integer in
        [0, n - 1] or weight is not an integer of at least 0.
        """
        _check_whole(index, 0, "index")
        if index >= len(self._ips):
            raise ValueError("index is past the end of the list")
        _check_whole(weight, 0, "a weight")
        change = weight - self._weights[index]
        self._weights[index] = weight
        self._total += change
        position = index + 1
        while position < len(self._tree):
            self._tree[position] += change
            position += position & -position

    def pick(self) -> str:
        """Return entry i with probability weight_i / (sum of current weights).

        Raise RuntimeError when every current weight is 0.
        """
        if self._total == 0:
            raise RuntimeError("no entry has a positive weight")
        remaining = self._rng.randint(1, self._total)
        # Walk down to the largest position whose prefix sum is below the draw.
        position = 0
        step = self._top_step
        while step:
            following = position + step
            if following < len(self._tree) and self._tree[following] < remaining:
                position = following
                remaining -= self._tree[following]
            step >>= 1
        # The answer is 1-based position + 1, which is 0-based `position`.
        return self._ips[position]


class RatioPicker:
    """Many picks in proportion to floating point traffic ratios."""

    def __init__(
        self,
        ips: Sequence[str],
        ratios: Sequence[float],
        rng: Optional[random.Random] = None,
    ) -> None:
        """Store the lists. The ratios do not have to add up to 1.

        Raise ValueError when the lists are empty or differ in length, or when
        a ratio is not a finite int or float above 0.
        """
        _check_lengths(ips, ratios)
        for ratio in ratios:
            if isinstance(ratio, bool) or not isinstance(ratio, (int, float)):
                raise ValueError("a ratio must be an int or a float")
            if isinstance(ratio, float) and not isfinite(ratio):
                raise ValueError("a ratio must be finite")
            if ratio <= 0:
                raise ValueError("a ratio must be above 0")
        # A finite float is an exact fraction, so one common multiplier turns
        # all of them into integers with no rounding.
        exact = [Fraction(ratio) for ratio in ratios]
        scale = lcm(*(value.denominator for value in exact))
        self._picker = WeightedPicker(ips, [int(value * scale) for value in exact], rng)

    def pick(self) -> str:
        """Return one IP, entry i with probability ratios[i] / sum(ratios)."""
        return self._picker.pick()


class QuickPicker:
    """Weighted picks from fixed lists, for a very large number of picks."""

    def __init__(
        self,
        ips: Sequence[str],
        weights: Sequence[int],
        rng: Optional[random.Random] = None,
    ) -> None:
        """Store the lists. The input rules are those of WeightedPicker."""
        _check_lengths(ips, weights)
        for weight in weights:
            _check_whole(weight, 1, "a weight")
        size = len(ips)
        total = sum(weights)
        self._ips = list(ips)
        self._height = total
        self._rng = _source(rng)
        # Vose's alias method in whole numbers. There are `size` columns of
        # height `total`. Entry i needs an area of weights[i] * size.
        area = [weight * size for weight in weights]
        self._cut = [total] * size          # below the cut: the column's owner
        self._other = list(range(size))     # from the cut up: this entry
        small = [i for i in range(size) if area[i] < total]
        large = [i for i in range(size) if area[i] >= total]
        while small:
            # Unfinished areas average exactly `total`, so when one is below
            # it, another is above it and `large` is not empty.
            low, high = small.pop(), large.pop()
            self._cut[low] = area[low]
            self._other[low] = high
            area[high] -= total - area[low]
            (small if area[high] < total else large).append(high)

    def pick(self) -> str:
        """Return one IP, entry i with probability weights[i] / sum(weights)."""
        column = self._rng.randrange(len(self._ips))
        level = self._rng.randrange(self._height)
        if level < self._cut[column]:
            return self._ips[column]
        return self._ips[self._other[column]]

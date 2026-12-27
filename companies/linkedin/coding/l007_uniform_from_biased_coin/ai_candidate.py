"""Exact sampling from a coin with unknown bias, plus the reverse direction.

The module turns biased flips into fair bits, builds uniform integers from the
fair bits by rejection sampling, and simulates a coin of known bias from a
fair one. It also samples a point uniformly from a disk.
"""

from __future__ import annotations

import math
import random
from fractions import Fraction
from typing import Callable, Union

Coin = Callable[[], int]
Probability = Union[int, float, Fraction]

MAX_DIGITS = 64


def _flip(coin: Coin) -> int:
    """Flip the coin once and validate the result."""
    bit = coin()
    if bit not in (0, 1):
        raise ValueError(f"the coin must return 0 or 1, got {bit!r}")
    return int(bit)


def _fair_bit(coin: Coin) -> int:
    """Extract one fair bit from a biased coin with von Neumann's trick."""
    first = _flip(coin)
    while True:
        second = _flip(coin)
        if first != second:
            return first
        first = second


def _uniform_below(n: int, draw_bit: Callable[[], int]) -> int:
    """Return a uniform integer in [0, n) by rejection sampling on fair bits."""
    width = n.bit_length()
    while True:
        value = 0
        for _ in range(width):
            value = (value << 1) | draw_bit()
        if value < n:
            return value


def _to_fraction(p: Probability) -> Fraction:
    """Validate p and convert it to an exact fraction."""
    if isinstance(p, bool) or not isinstance(p, (int, float, Fraction)):
        raise ValueError(f"p must be an int, a float or a Fraction, got {p!r}")
    if isinstance(p, float) and not math.isfinite(p):
        raise ValueError(f"p must be finite, got {p!r}")
    exact = Fraction(p)
    if exact < 0 or exact > 1:
        raise ValueError(f"p must be in [0, 1], got {p!r}")
    return exact


def get_random_06_uniform(coin: Coin) -> int:
    """Return an integer from 0 to 6, each with probability 1/7."""
    return get_random_below(7, coin)


def get_random_below(n: int, coin: Coin) -> int:
    """Return an integer in [0, n), each with probability 1/n.

    Raise ValueError if n is not an int of at least 1, or if the coin returns
    anything other than 0 or 1.
    """
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"n must be an int of at least 1, got {n!r}")
    return _uniform_below(n, lambda: _fair_bit(coin))


def get_random_01_biased(p: Probability, fair_coin: Coin) -> int:
    """Return 0 with probability p and 1 with probability 1 - p.

    Write p as a / b in lowest terms, draw a uniform integer in [0, b), and
    return 0 when it is one of the first a values.
    """
    exact = _to_fraction(p)
    if exact == 0:
        return 1
    if exact == 1:
        return 0
    drawn = _uniform_below(exact.denominator, lambda: _flip(fair_coin))
    return 0 if drawn < exact.numerator else 1


def get_random_01_biased_few_calls(p: Probability, fair_coin: Coin) -> int:
    """Return 0 with probability p, using at most 2 fair flips on average.

    The flips are the binary digits of a uniform U in [0, 1). Compare them
    with the binary digits of p and stop at the first difference.
    """
    exact = _to_fraction(p)
    if exact == 1:
        return 0
    remainder, denominator = exact.numerator, exact.denominator
    for _ in range(MAX_DIGITS):
        if remainder == 0:
            break
        digit, remainder = divmod(remainder * 2, denominator)
        bit = _flip(fair_coin)
        if bit != digit:
            return 0 if bit < digit else 1
    return 1


def random_point_in_disk(
    radius: float, unit_random: Callable[[], float] = random.random
) -> tuple[float, float]:
    """Return a point (x, y) uniform over the area of a disk at the origin."""
    if not math.isfinite(radius) or radius < 0:
        raise ValueError(f"radius must be finite and not negative, got {radius!r}")
    distance = radius * math.sqrt(unit_random())
    angle = 2 * math.pi * unit_random()
    return distance * math.cos(angle), distance * math.sin(angle)

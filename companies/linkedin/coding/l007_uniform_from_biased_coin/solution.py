"""l007: exact sampling from an unfair coin, and the related variants."""

from __future__ import annotations

import math
import random
from fractions import Fraction
from typing import Callable, Union

Coin = Callable[[], int]
Probability = Union[int, float, Fraction]


def _flip(coin: Coin) -> int:
    """Call the coin once and check its answer."""
    bit = coin()
    if bit not in (0, 1):
        raise ValueError(f"the coin must return 0 or 1, got {bit!r}")
    return int(bit)


def _fair_bit(coin: Coin) -> int:
    """Turn an unfair coin into one fair bit (von Neumann's trick)."""
    while True:
        # Both flips are fresh on every round. Reusing one would add bias.
        first, second = _flip(coin), _flip(coin)
        if first != second:
            # (0, 1) and (1, 0) both have probability p(1 - p).
            return first


def _below(n: int, draw_bit: Callable[[], int]) -> int:
    """Return a uniform integer in [0, n) from a source of fair bits."""
    width = (n - 1).bit_length()  # smallest k with 2**k >= n
    while True:
        value = 0
        for _ in range(width):
            value = value * 2 + draw_bit()
        if value < n:
            return value
        # Drop the whole batch. Folding it back with % n would add bias.


def _exact_probability(p: Probability) -> Fraction:
    """Convert p to a fraction without rounding, or raise ValueError."""
    if isinstance(p, bool) or not isinstance(p, (int, float, Fraction)):
        raise ValueError(f"p must be an int, a float or a Fraction, got {p!r}")
    if isinstance(p, float) and not math.isfinite(p):
        raise ValueError(f"p must be finite, got {p!r}")
    exact = Fraction(p)
    if not 0 <= exact <= 1:
        raise ValueError(f"p must be in [0, 1], got {p!r}")
    return exact


def get_random_06_uniform(coin: Coin) -> int:
    """Return an integer from 0 to 6, each with probability exactly 1/7.

    coin() returns 0 with a fixed unknown probability p, where 0 < p < 1,
    and 1 otherwise. It is the only random source allowed. Raise ValueError
    if the coin returns anything other than 0 or 1.
    """
    return get_random_below(7, coin)


def get_random_below(n: int, coin: Coin) -> int:
    """Return an integer in [0, n), each with probability exactly 1/n.

    The coin is the same as in get_random_06_uniform. When n is 1, return 0
    without calling the coin. Raise ValueError if n is not an int of at
    least 1 (a bool is not accepted), or if the coin returns anything other
    than 0 or 1.
    """
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"n must be an int of at least 1, got {n!r}")
    return _below(n, lambda: _fair_bit(coin))


def get_random_01_biased(p: Probability, fair_coin: Coin) -> int:
    """Return 0 with probability exactly p, and 1 with probability 1 - p.

    fair_coin() returns 0 or 1 with probability 1/2 each. A float p stands
    for the exact binary fraction that it stores. When p is 0 or 1, answer
    without calling the coin. Raise ValueError if p is not an int, a float
    or a Fraction in [0, 1] (a bool is not accepted), or if the coin returns
    anything other than 0 or 1.
    """
    exact = _exact_probability(p)
    # Exactly `numerator` of the `denominator` equally likely values give 0.
    # The end points have denominator 1, so they need no flips.
    drawn = _below(exact.denominator, lambda: _flip(fair_coin))
    return 0 if drawn < exact.numerator else 1


def get_random_01_biased_few_calls(p: Probability, fair_coin: Coin) -> int:
    """Meet the contract of get_random_01_biased with few coin calls.

    The mean number of fair_coin calls must be at most 2 for every p.
    """
    exact = _exact_probability(p)
    if exact == 1:
        return 0
    # Compare a uniform real U = 0.u1u2u3... with p = 0.d1d2d3... in binary.
    # The first position where the digits differ decides whether U < p.
    remainder, denominator = exact.numerator, exact.denominator
    while remainder:
        remainder *= 2
        digit = 1 if remainder >= denominator else 0
        remainder -= digit * denominator
        bit = _flip(fair_coin)
        if bit != digit:
            return 0 if bit < digit else 1
    # Every remaining digit of p is 0, so U >= p whatever comes next.
    return 1


def random_point_in_disk(
    radius: float, unit_random: Callable[[], float] = random.random
) -> tuple[float, float]:
    """Return a point (x, y) uniform over the area of a disk at the origin.

    unit_random() returns an independent uniform float in [0, 1) on each
    call. A radius of 0 gives (0.0, 0.0). Raise ValueError if the radius is
    negative, NaN or infinite.
    """
    if not math.isfinite(radius) or radius < 0:
        raise ValueError(f"radius must be finite and not negative, got {radius!r}")
    # The area inside r is a share (r / radius)**2 of the disk, so r needs a
    # square root to spread the points evenly.
    distance = radius * math.sqrt(unit_random())
    angle = 2 * math.pi * unit_random()
    return distance * math.cos(angle), distance * math.sin(angle)

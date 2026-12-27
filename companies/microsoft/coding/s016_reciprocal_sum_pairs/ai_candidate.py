"""Count and list the ordered pairs of positive integers with 1/x + 1/y = 1/N.

Clearing the fractions gives (x - N)(y - N) = N^2, so every solution matches one
divisor of N^2. If N is a product of p^e, that number of divisors is the product
of the factors 2e + 1.
"""

from __future__ import annotations

from functools import lru_cache
from math import isqrt
from typing import Sequence

MAX_BATCH_VALUE = 1_000_000


def _check_positive_int(value: int, name: str) -> None:
    """Raise ValueError unless value is a positive int. Booleans are rejected."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


def _prime_factors(n: int) -> dict[int, int]:
    """Map each prime factor of n to its exponent, using trial division."""
    factors: dict[int, int] = {}
    p = 2
    while p * p <= n:
        while n % p == 0:
            factors[p] = factors.get(p, 0) + 1
            n //= p
        p += 1 if p == 2 else 2
    if n > 1:
        factors[n] = 1
    return factors


def _smallest_prime_factors(limit: int) -> list[int]:
    """Return a table whose entry k is the smallest prime factor of k, for k >= 2."""
    table = list(range(limit + 1))
    for p in range(2, isqrt(limit)):
        if table[p] != p:
            continue
        for multiple in range(p * p, limit + 1, p):
            if table[multiple] == multiple:
                table[multiple] = p
    return table


@lru_cache(maxsize=256)
def _solutions(n: int) -> list[tuple[int, int]]:
    """Build the sorted solutions for a validated n from the divisors of n^2."""
    divisors = [1]
    for p, exponent in _prime_factors(n).items():
        powers = [p**k for k in range(2 * exponent + 1)]
        divisors = [d * power for d in divisors for power in powers]
    square = n * n
    return [(n + d, n + square // d) for d in sorted(divisors)]


def count_ordered_pairs(n: int) -> int:
    """Return the number of ordered pairs (x, y) with 1/x + 1/y = 1/n.

    Raise ValueError when n is not a positive integer.
    """
    _check_positive_int(n, "n")
    count = 1
    for exponent in _prime_factors(n).values():
        count *= 2 * exponent + 1
    return count


def count_unordered_pairs(n: int) -> int:
    """Return the number of solutions when (x, y) and (y, x) count once.

    Raise ValueError when n is not a positive integer.
    """
    return count_ordered_pairs(n) // 2 + 1


def list_ordered_pairs(n: int) -> list[tuple[int, int]]:
    """Return every ordered pair (x, y) with 1/x + 1/y = 1/n, by increasing x.

    Results are cached, so repeated calls with the same n are cheap.
    Raise ValueError when n is not a positive integer.
    """
    _check_positive_int(n, "n")
    return _solutions(n)


def count_ordered_pairs_many(values: Sequence[int]) -> list[int]:
    """Return the ordered pair count for each value, in input order.

    One sieve up to max(values) serves every query. Raise ValueError unless
    every value is an integer from 1 to 1,000,000.
    """
    for value in values:
        _check_positive_int(value, "each value")
        if value > MAX_BATCH_VALUE:
            raise ValueError(f"each value must be at most {MAX_BATCH_VALUE}")
    if not values:
        return []

    table = _smallest_prime_factors(max(values))
    counts = []
    for value in values:
        count = 1
        while value > 1:
            p = table[value]
            exponent = 0
            while value % p == 0:
                value //= p
                exponent += 1
            count *= 2 * exponent + 1
        counts.append(count)
    return counts


def count_ordered_pairs_factorial(n: int, modulus: int = 1_000_007) -> int:
    """Return the number of ordered pairs with 1/x + 1/y = 1/(n!), modulo modulus.

    Legendre's formula gives the exponent of each prime in n!, so n! is never
    built. Raise ValueError when n or modulus is not a positive integer.
    """
    _check_positive_int(n, "n")
    _check_positive_int(modulus, "modulus")
    composite = bytearray(n + 1)
    count = 1
    for p in range(2, n + 1):
        if composite[p]:
            continue
        for multiple in range(p * p, n + 1, p):
            composite[multiple] = 1
        exponent = 0
        quotient = n // p
        while quotient:
            exponent += quotient
            quotient //= p
        count = count * (2 * exponent + 1) % modulus
    return count

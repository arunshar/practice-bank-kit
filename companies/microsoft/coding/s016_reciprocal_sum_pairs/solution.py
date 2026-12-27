"""s016: count ordered pairs of positive integers with 1/x + 1/y = 1/N."""

from __future__ import annotations

from math import isqrt
from typing import Sequence

_BATCH_LIMIT = 1_000_000


def _require_positive_int(value: int, name: str) -> None:
    """Raise ValueError unless value is an int (not a bool) of at least 1."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


def _factorize(n: int) -> list[tuple[int, int]]:
    """Return (prime, exponent) pairs of n, smallest prime first."""
    factors: list[tuple[int, int]] = []
    candidate = 2
    while candidate * candidate <= n:
        exponent = 0
        while n % candidate == 0:
            n //= candidate
            exponent += 1
        if exponent:
            factors.append((candidate, exponent))
        # Test 2 first, and then only the odd numbers.
        candidate += 1 if candidate == 2 else 2
    if n > 1:
        # No factor up to sqrt(n) is left, so the remainder is one prime.
        factors.append((n, 1))
    return factors


def count_ordered_pairs(n: int) -> int:
    """Return how many ordered pairs (x, y) of positive integers satisfy
    1/x + 1/y = 1/n.

    Raise ValueError when n is not a positive integer.
    """
    _require_positive_int(n, "n")
    count = 1
    # (x - n)(y - n) = n^2, so count the divisors of n^2.
    for _, exponent in _factorize(n):
        count *= 2 * exponent + 1
    return count


def count_unordered_pairs(n: int) -> int:
    """Return how many solutions exist when (x, y) and (y, x) count once.

    Raise ValueError when n is not a positive integer.
    """
    # Only (2n, 2n) is its own mirror image, so the ordered count is odd.
    return (count_ordered_pairs(n) + 1) // 2


def list_ordered_pairs(n: int) -> list[tuple[int, int]]:
    """Return every ordered pair (x, y) with 1/x + 1/y = 1/n, by increasing x.

    Raise ValueError when n is not a positive integer.
    """
    _require_positive_int(n, "n")
    divisors = [1]
    for prime, exponent in _factorize(n):
        powers = [prime**k for k in range(2 * exponent + 1)]
        divisors = [d * power for d in divisors for power in powers]
    square = n * n
    return [(n + d, n + square // d) for d in sorted(divisors)]


def count_ordered_pairs_many(values: Sequence[int]) -> list[int]:
    """Return the ordered pair count for each value, in input order.

    Every value must be an integer from 1 to 1,000,000. Raise ValueError
    otherwise. An empty input gives an empty list.
    """
    for value in values:
        _require_positive_int(value, "each value")
        if value > _BATCH_LIMIT:
            raise ValueError(f"each value must be at most {_BATCH_LIMIT}")
    if not values:
        return []

    limit = max(values)
    smallest_prime = list(range(limit + 1))
    for p in range(2, isqrt(limit) + 1):
        if smallest_prime[p] == p:
            for multiple in range(p * p, limit + 1, p):
                if smallest_prime[multiple] == multiple:
                    smallest_prime[multiple] = p

    answers = []
    for value in values:
        count = 1
        while value > 1:
            p = smallest_prime[value]
            exponent = 0
            while value % p == 0:
                value //= p
                exponent += 1
            count *= 2 * exponent + 1
        answers.append(count)
    return answers


def count_ordered_pairs_factorial(n: int, modulus: int = 1_000_007) -> int:
    """Return the number of ordered pairs (x, y) of positive integers with
    1/x + 1/y = 1/(n!), reduced modulo the given modulus.

    Raise ValueError when n or modulus is not a positive integer.
    """
    _require_positive_int(n, "n")
    _require_positive_int(modulus, "modulus")
    is_prime = bytearray([1]) * (n + 1)
    result = 1 % modulus
    for p in range(2, n + 1):
        if not is_prime[p]:
            continue
        for multiple in range(p * p, n + 1, p):
            is_prime[multiple] = 0
        # Legendre: the exponent of p in n! is n//p + n//p^2 + ...
        exponent = 0
        remaining = n // p
        while remaining:
            exponent += remaining
            remaining //= p
        result = result * (2 * exponent + 1) % modulus
    return result

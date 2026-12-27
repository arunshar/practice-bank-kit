"""Compute x to the power n, with a recursive form and a modular form."""

from __future__ import annotations


def _check_int(name: str, value: object) -> None:
    """Raise ValueError unless value is a plain int. bool does not count."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def _prepare(x: float, n: int) -> tuple[float, int]:
    """Validate the input and return (base, exponent) with exponent >= 0."""
    _check_int("n", n)
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError("x must be a real number")
    try:
        base = float(x)
    except OverflowError as error:
        raise ValueError("x is too large for a float") from error
    if n >= 0:
        return base, n
    if base == 0.0:
        raise ValueError("zero cannot be raised to a negative power")
    # Invert the base before the loop. Inverting the final answer instead would
    # turn 2 ** -1074 into 1 / inf = 0, although the true value fits in a float.
    # Python integers do not overflow, so -n is safe here.
    return 1.0 / base, -n


def power(x: float, n: int) -> float:
    """Return x raised to the integer power n as a float.

    Raise ValueError when x is zero and n is negative, when n is not a plain
    integer, or when x is not a real number that fits in a float.
    """
    base, exponent = _prepare(x, n)
    result = 1.0
    # Invariant: result * base ** exponent equals the answer.
    while exponent > 0:
        if exponent & 1:
            result *= base
        base *= base
        exponent >>= 1
    return result


def power_recursive(x: float, n: int) -> float:
    """Return x raised to the integer power n as a float, using recursion.

    The result can differ from power(x, n) by rounding in the last digits.
    Raise ValueError for the same inputs as power. The function supports every
    64-bit exponent.
    """
    base, exponent = _prepare(x, n)
    return _power_nonnegative(base, exponent)


def _power_nonnegative(base: float, exponent: int) -> float:
    """Return base ** exponent for exponent >= 0. Depth is about log2(exponent)."""
    if exponent == 0:
        return 1.0
    # Store the half power. Two recursive calls here would cost linear time.
    half = _power_nonnegative(base, exponent // 2)
    squared = half * half
    return squared * base if exponent % 2 else squared


def _mod_inverse(x: int, p: int) -> int:
    """Return y in [0, p) with x * y = 1 (mod p), by the extended Euclid method."""
    # Invariant: old_r = old_s * x (mod p) and r = s * x (mod p).
    old_r, r = x % p, p
    old_s, s = 1, 0
    while r:
        quotient = old_r // r
        old_r, r = r, old_r - quotient * r
        old_s, s = s, old_s - quotient * s
    if old_r != 1:  # old_r is now gcd(x, p)
        raise ValueError("x has no inverse modulo p")
    return old_s % p


def power_mod(x: int, n: int, p: int) -> int:
    """Return x raised to the power n, modulo p, as an integer in [0, p).

    A negative n uses the integer y in [0, p) with x * y = 1 (mod p) in place
    of 1 / x. Raise ValueError when that y does not exist, when p is not
    positive, or when an argument is not a plain integer.
    """
    _check_int("x", x)
    _check_int("n", n)
    _check_int("p", p)
    if p <= 0:
        raise ValueError("p must be positive")
    base, exponent = x % p, n
    if n < 0:
        base, exponent = _mod_inverse(x, p), -n
    result = 1 % p  # This is 0 when p == 1.
    while exponent > 0:
        if exponent & 1:
            result = result * base % p
        base = base * base % p
        exponent >>= 1
    return result

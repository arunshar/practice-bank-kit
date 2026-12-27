"""Fast exponentiation by repeated squaring.

The module provides an iterative float power, a recursive float power and a
modular integer power. Each one runs in O(log |n|) multiplications.
"""

from __future__ import annotations


def _require_int(name: str, value: object) -> None:
    """Raise ValueError unless value is a plain integer."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def _validated_base(x: float, n: int) -> float:
    """Check both arguments and return x as a float."""
    _require_int("n", n)
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError("x must be a real number")
    try:
        base = float(x)
    except OverflowError as error:
        raise ValueError("x is too large for a float") from error
    if base == 0.0 and n < 0:
        raise ValueError("zero cannot be raised to a negative power")
    return base


def power(x: float, n: int) -> float:
    """Return x raised to the integer power n as a float.

    Raise ValueError for invalid argument types and for zero raised to a
    negative power.
    """
    base = _validated_base(x, n)
    exponent = abs(n)
    result = 1.0
    while exponent > 0:
        if exponent & 1:
            result *= base
        base *= base
        exponent >>= 1
    return 1.0 / result if n < 0 else result


def power_recursive(x: float, n: int) -> float:
    """Return x raised to the integer power n as a float, using recursion.

    The function follows the same rules as power. The recursion depth is
    logarithmic in |n|.
    """
    if n == 0:
        return 1.0
    base = _validated_base(x, n)
    if n < 0:
        return _power_nonnegative(1.0 / base, -n)
    return _power_nonnegative(base, n)


def _power_nonnegative(base: float, exponent: int) -> float:
    """Return base raised to a non-negative exponent."""
    if exponent == 0:
        return 1.0
    half = _power_nonnegative(base, exponent // 2)
    squared = half * half
    return squared * base if exponent % 2 else squared


def _mod_inverse(x: int, p: int) -> int:
    """Return y in [0, p) with x * y congruent to 1 modulo p."""
    old_r, r = x % p, p
    old_s, s = 1, 0
    while r:
        quotient = old_r // r
        old_r, r = r, old_r - quotient * r
        old_s, s = s, old_s - quotient * s
    if old_r != 1:
        raise ValueError("x has no inverse modulo p")
    return old_s % p


def power_mod(x: int, n: int, p: int) -> int:
    """Return x raised to the power n, modulo p.

    A negative n uses the modular inverse of x. Raise ValueError when that
    inverse does not exist, when p is not positive, or when an argument is not
    a plain integer.
    """
    _require_int("x", x)
    _require_int("n", n)
    _require_int("p", p)
    if p <= 0:
        raise ValueError("p must be positive")
    base = x % p
    if n < 0:
        base = _mod_inverse(x, p)
    exponent = abs(n)
    result = 1
    while exponent > 0:
        if exponent & 1:
            result = result * base % p
        base = base * base % p
        exponent >>= 1
    return result

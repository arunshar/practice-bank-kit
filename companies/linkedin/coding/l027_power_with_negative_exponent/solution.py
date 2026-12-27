"""Integer powers of a floating-point base, including negative exponents."""

import math

INT32_MIN = -(2**31)
INT32_MAX = 2**31 - 1


def _is_int(value: object) -> bool:
    # bool is a subclass of int, so it needs its own check.
    return isinstance(value, int) and not isinstance(value, bool)


def _checked_base(x: float, n: int) -> float:
    """Validate both arguments and return x as a float."""
    if not _is_int(n):
        raise ValueError("the exponent must be an integer")
    if not (_is_int(x) or isinstance(x, float)):
        raise ValueError("the base must be an int or a float")
    try:
        base = float(x)
    except OverflowError:
        raise ValueError("the base does not fit in a float") from None
    if not math.isfinite(base):
        raise ValueError("the base must be finite")
    if base == 0.0 and n < 0:
        raise ValueError("zero has no negative power")
    return base


def _normalize(x: float, n: int) -> tuple[float, int]:
    """Return (base, exponent) with the same power and exponent >= 0."""
    base = _checked_base(x, n)
    if n < 0:
        # Python integers grow as needed, so -n is safe here.
        # In C++ or Java, copy n into a 64-bit variable before negating it.
        return 1.0 / base, -n
    return base, n


def power_baseline(x: float, n: int) -> float:
    """Return x to the power n as a float. Meant for small exponents only.

    Return 1.0 when n is 0. Raise ValueError for a zero base with a negative
    exponent, a non-integer exponent, or a base that is not a finite number.
    """
    base, exponent = _normalize(x, n)
    result = 1.0
    for _ in range(exponent):
        result *= base
    return result


def power_recursive(x: float, n: int) -> float:
    """Return x to the power n as a float, written with recursion.

    Return 1.0 when n is 0. Raise ValueError for a zero base with a negative
    exponent, a non-integer exponent, or a base that is not a finite number.
    """
    base, exponent = _normalize(x, n)

    def raise_to(e: int) -> float:
        if e == 0:
            return 1.0
        half = raise_to(e // 2)  # One call only, and its result is reused.
        square = half * half
        return square * base if e % 2 else square

    return raise_to(exponent)


def power_iterative(x: float, n: int) -> float:
    """Return x to the power n as a float, written with a loop.

    Return 1.0 when n is 0. Raise ValueError for a zero base with a negative
    exponent, a non-integer exponent, or a base that is not a finite number.
    """
    base, exponent = _normalize(x, n)
    result = 1.0
    # Invariant: result * base**exponent equals the answer (before rounding).
    while exponent > 0:
        if exponent % 2:
            result *= base
        base *= base
        exponent //= 2
    return result


def negate_int32(value: int) -> int:
    """Return what a signed 32-bit two's complement machine stores for -value.

    Raise ValueError when value is not an integer in the signed 32-bit range.
    """
    if not _is_int(value) or not INT32_MIN <= value <= INT32_MAX:
        raise ValueError("value must be a signed 32-bit integer")
    wrapped = -value % 2**32  # The stored bits, read as an unsigned number.
    return wrapped - 2**32 if wrapped > INT32_MAX else wrapped


def power_int32(x: float, n: int) -> float:
    """Return x to the power n as a float for a signed 32-bit exponent n.

    Every integer computed on the way stays in the signed 32-bit range.
    Raise ValueError when n is outside that range, and in every case where
    power_iterative raises it.
    """
    base = _checked_base(x, n)
    if not INT32_MIN <= n <= INT32_MAX:
        raise ValueError("the exponent must be a signed 32-bit integer")
    if n < 0:
        base = 1.0 / base
    result = 1.0
    # n keeps its sign and moves toward zero, so it is never negated.
    while n != 0:
        if n % 2:
            result *= base
            n += 1 if n < 0 else -1  # Step toward zero, so n becomes even.
        base *= base
        n //= 2  # Exact, because n is even here.
    return result

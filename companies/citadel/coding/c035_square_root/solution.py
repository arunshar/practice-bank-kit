"""Square roots of real numbers and of whole numbers, without a library root."""

from __future__ import annotations

import math

# square_root may differ from the true root by at most this fraction of the root.
RELATIVE_TOLERANCE = 1e-12
# square_root_digits accepts at most this many decimal places.
MAX_PLACES = 1000
# Python refuses to print an integer above a digit limit, which is never below 640.
_CHUNK_DIGITS = 600


def _to_float(value: float) -> float:
    """Convert to float, or raise ValueError when no finite real root exists."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"expected an int or a float, got {value!r}")
    try:
        number = float(value)
    except OverflowError:
        raise ValueError("the integer does not fit in a float") from None
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"expected a finite number that is at least 0, got {value!r}")
    return number


def _check_whole(value: int, name: str) -> None:
    # type() is used so that True and False are rejected too.
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be an integer that is at least 0, got {value!r}")


def square_root(value: float) -> float:
    """Return the non-negative square root of value as a float.

    The result is within RELATIVE_TOLERANCE of the true root, as a fraction of
    that root. The root of 0 is exactly 0.0. Raise ValueError when value is
    negative, not finite, not an int or float, or too large for a float.
    """
    number = _to_float(value)
    if number == 0:
        return 0.0

    # Write number = scaled * 2**exponent with an even exponent and scaled in
    # [0.5, 2). Then root(number) = root(scaled) * 2**(exponent / 2).
    scaled, exponent = math.frexp(number)
    if exponent % 2:
        scaled *= 2.0
        exponent -= 1

    # The first guess is at most 6.1% too high. Each Newton step roughly squares
    # the relative error, so four steps go below the precision of a double.
    guess = (1.0 + scaled) / 2.0
    for _ in range(4):
        guess = (guess + scaled / guess) / 2.0
    return math.ldexp(guess, exponent // 2)


def square_root_within(value: float, tolerance: float) -> float:
    """Return a float at most tolerance away from the square root of value.

    The tolerance is an absolute distance. Neighboring floats near the root can
    be farther apart than tolerance. In that case return the root itself if it
    is a float, and otherwise either of the two floats next to it. Raise
    ValueError for the values that square_root rejects, and for a tolerance
    that is not a finite number above 0.
    """
    number = _to_float(value)
    limit = _to_float(tolerance)
    if limit == 0:
        raise ValueError("tolerance must be above 0")
    if number == 0:
        return 0.0

    # The root stays between low and high. Rounding in the division below can put
    # low just above the root, but then the root lies between low and the previous
    # float, so low is still a valid answer. A value of at most 1 needs a fixed
    # upper end, because the root of 0.25 is 0.5 and lies above 0.25.
    low = 0.0
    high = number if number > 1 else 2.0
    while True:
        middle = low + (high - low) / 2.0
        if not low < middle < high:
            return low  # No float is left between the two ends.
        if high - low <= limit:
            return middle
        # Division avoids middle * middle, which can overflow or underflow.
        if middle <= number / middle:
            low = middle
        else:
            high = middle


def integer_square_root(number: int) -> int:
    """Return the largest integer whose square is at most number.

    The result is exact for an integer of any size. Raise ValueError when number
    is negative or is not an int. A bool is not accepted.
    """
    _check_whole(number, "number")
    if number == 0:
        return 0

    # A power of two that is above the true root, and at most twice the root.
    guess = 1 << ((number.bit_length() + 1) // 2)
    while True:
        following = (guess + number // guess) // 2
        if following >= guess:
            return guess  # The guesses fall until they reach the answer.
        guess = following


def is_perfect_square(number: int) -> bool:
    """Return True when number is the square of an integer.

    Raise ValueError when number is negative or is not an int.
    """
    root = integer_square_root(number)
    return root * root == number


def _decimal_text(number: int) -> str:
    """Return the decimal digits of a number of any size, in short pieces."""
    base = 10**_CHUNK_DIGITS
    pieces = []
    while number >= base:
        number, low = divmod(number, base)
        pieces.append(str(low).zfill(_CHUNK_DIGITS))
    pieces.append(str(number))
    return "".join(reversed(pieces))


def square_root_digits(number: int, places: int) -> str:
    """Return the square root of an integer as a decimal string.

    The string has exactly the given number of decimal places, and later digits
    are cut off without rounding. With 0 places there is no decimal point. Raise
    ValueError when number is negative or not an int, or when places is not an
    int from 0 to MAX_PLACES.
    """
    _check_whole(number, "number")
    _check_whole(places, "places")
    if places > MAX_PLACES:
        raise ValueError(f"places must be at most {MAX_PLACES}, got {places}")

    # floor(root(number) * 10**places) = floor(root(number * 10**(2 * places)))
    digits = _decimal_text(integer_square_root(number * 10 ** (2 * places)))
    if places == 0:
        return digits
    digits = digits.zfill(places + 1)  # Keep one digit before the point.
    return f"{digits[:-places]}.{digits[-places:]}"

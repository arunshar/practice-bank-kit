"""s021: palindrome numbers and their neighbors.

The first half of a palindrome fixes all of its digits. Every search below therefore mirrors
the leading half of the input and, when needed, moves that half by one.
"""
import math
from typing import Optional


def _check_int(x: int) -> None:
    """Raise TypeError unless x is an int. A bool is rejected too."""
    if isinstance(x, bool) or not isinstance(x, int):
        raise TypeError("x must be an int")


def is_palindrome_number(x: int) -> bool:
    """Return True when the decimal digits of x read the same in both directions.

    A negative number gives False. Raise TypeError when x is not an int.
    """
    _check_int(x)
    if x < 0 or (x != 0 and x % 10 == 0):
        return False
    remaining, reversed_half = x, 0
    while remaining > reversed_half:
        remaining, digit = divmod(remaining, 10)
        reversed_half = reversed_half * 10 + digit
    # An odd length leaves the middle digit at the end of reversed_half.
    return remaining == reversed_half or remaining == reversed_half // 10


def _digit_count(x: int) -> int:
    """Return the number of decimal digits in x, for x >= 0."""
    if x == 0:
        return 1
    return int(math.log10(x)) + 1


def _leading_half(x: int, length: int) -> int:
    """Return the first ceil(length / 2) digits of x as an integer."""
    return x // 10 ** (length // 2)


def _mirror(half: int, length: int) -> int:
    """Return the palindrome with this many digits that starts with half."""
    result = half
    rest = half // 10 if length % 2 else half  # an odd length uses the middle digit once
    while rest:
        rest, digit = divmod(rest, 10)
        result = result * 10 + digit
    return result


def next_greater_palindrome(x: int) -> int:
    """Return the smallest palindrome that is strictly greater than x.

    Every negative x gives 0. Raise TypeError when x is not an int.
    """
    _check_int(x)
    if x < 0:
        return 0
    length = _digit_count(x)
    half = _leading_half(x, length)
    candidate = _mirror(half, length)
    if candidate > x:
        return candidate
    if half + 1 == 10 ** ((length + 1) // 2):
        # x is all nines, so the answer is 10...01 with one more digit.
        return x + 2
    return _mirror(half + 1, length)


def next_greater_palindrome_digits(digits: str) -> str:
    """Return the smallest palindrome strictly greater than the number in digits, as a string.

    Raise TypeError when digits is not a string. Raise ValueError when it is empty, has a
    leading zero (except "0" itself) or holds anything but the ten ASCII digits.
    """
    if not isinstance(digits, str):
        raise TypeError("digits must be a string")
    if not digits.isdigit():
        raise ValueError("digits must hold one or more of the characters 0 to 9")
    if len(digits) > 1 and digits[0] == "0":
        raise ValueError("digits must not have a leading zero")
    length = len(digits)
    half = digits[: (length + 1) // 2]
    candidate = half + half[: length // 2][::-1]
    if candidate > digits:  # equal lengths, so string order is numeric order
        return candidate
    kept = half.rstrip("9")
    if not kept:  # the whole number is nines, so the answer gains a digit
        return "1" + "0" * (length - 1) + "1"
    # Add 1 to the half: raise the last digit below 9, and turn the nines after it into zeros.
    half = kept[:-1] + str(int(kept[-1]) + 1) + "0" * (len(half) - len(kept))
    return half + half[: length // 2][::-1]


def previous_smaller_palindrome(x: int) -> Optional[int]:
    """Return the largest palindrome strictly below x, or None when there is none.

    Raise TypeError when x is not an int.
    """
    _check_int(x)
    if x <= 0:
        return None
    length = _digit_count(x)
    if x == 10 ** (length - 1):
        # A power of ten sits just above a number made only of nines (or above 0).
        return x - 1
    half = _leading_half(x, length)
    candidate = _mirror(half, length)
    if candidate < x:
        return candidate
    return _mirror(half - 1, length)

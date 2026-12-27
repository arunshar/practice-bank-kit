"""s021: palindrome check on an integer, the next greater palindrome, and two variants."""
from typing import Optional

_DIGITS = "0123456789"


def _check_int(x: int) -> None:
    """Raise TypeError unless x is an int. A bool is rejected too."""
    if isinstance(x, bool) or not isinstance(x, int):
        raise TypeError("x must be an int")


def is_palindrome_number(x: int) -> bool:
    """Return True when the decimal digits of x read the same in both directions.

    A negative number gives False. Raise TypeError when x is not an int.
    """
    _check_int(x)
    # A positive number that ends in 0 would need a leading 0, so it cannot match.
    if x < 0 or (x % 10 == 0 and x != 0):
        return False
    front, back = x, 0
    # Move digits from the end of front to back until back has at least half of them.
    while front > back:
        front, digit = divmod(front, 10)
        back = back * 10 + digit
    # With an odd number of digits, the middle digit is the last digit of back.
    return front == back or front == back // 10


def _split(x: int) -> tuple[int, int, int]:
    """Return (half, half_size, length) for x >= 0.

    half is the number made of the first ceil(length / 2) digits. half_size is the
    power of ten just above every number with that many digits.
    """
    length, power = 1, 10
    while power <= x:
        length += 1
        power *= 10
    half = x // 10 ** (length // 2)
    return half, 10 ** ((length + 1) // 2), length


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
    half, half_size, length = _split(x)
    candidate = _mirror(half, length)
    if candidate > x:
        return candidate
    if half + 1 == half_size:
        # half is all nines and its mirror is not above x, so x is all nines too.
        # The next number is 10...0, and the one after it is the palindrome 10...01.
        return x + 2
    return _mirror(half + 1, length)


def next_greater_palindrome_digits(digits: str) -> str:
    """Return the smallest palindrome strictly greater than the number in digits, as a string.

    Raise TypeError when digits is not a string. Raise ValueError when it is empty, has a
    leading zero (except "0" itself) or holds anything but the ten ASCII digits.
    """
    if not isinstance(digits, str):
        raise TypeError("digits must be a string")
    # str.isdigit would also accept digits from other scripts.
    if not digits or any(char not in _DIGITS for char in digits):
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
    half = kept[:-1] + _DIGITS[int(kept[-1]) + 1] + "0" * (len(half) - len(kept))
    return half + half[: length // 2][::-1]


def previous_smaller_palindrome(x: int) -> Optional[int]:
    """Return the largest palindrome strictly below x, or None when there is none.

    Raise TypeError when x is not an int.
    """
    _check_int(x)
    if x <= 0:
        return None
    half, half_size, length = _split(x)
    candidate = _mirror(half, length)
    if candidate < x:
        return candidate
    if half == half_size // 10:
        # half is 10...0, so only shorter palindromes are below x. For x = 1 this gives 0.
        return 10 ** (length - 1) - 1
    return _mirror(half - 1, length)

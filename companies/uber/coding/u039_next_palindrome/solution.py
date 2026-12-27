"""u039: smallest palindrome at or above a number, and its variants."""
from typing import Optional

_DIGITS = "0123456789"


def _check_number(text: str) -> None:
    """Raise ValueError unless text is a plain decimal number without leading zeros."""
    if not isinstance(text, str) or not text:
        raise ValueError("the number must be a non-empty string")
    # str.isdigit would also accept digits from other scripts.
    if any(char not in _DIGITS for char in text):
        raise ValueError("the number may hold only the digits 0 to 9")
    if len(text) > 1 and text[0] == "0":
        raise ValueError("the number must not have leading zeros")


def _less(a: str, b: str) -> bool:
    """Compare two valid numbers by value: a shorter one is smaller, then digit order decides."""
    return (len(a), a) < (len(b), b)


def _mirror(half: str, length: int) -> str:
    """Build the palindrome of the given length whose first ceil(length / 2) digits are half."""
    return half + half[: length // 2][::-1]


def _add_one(half: str) -> str:
    """Return half + 1. The result is one digit longer when half is all nines."""
    kept = half.rstrip("9")
    zeros = "0" * (len(half) - len(kept))
    if not kept:
        return "1" + zeros
    return kept[:-1] + _DIGITS[int(kept[-1]) + 1] + zeros


def _subtract_one(half: str) -> str:
    """Return half - 1 at the same width, so a leading zero can appear. half must not be zero."""
    kept = half.rstrip("0")
    nines = "9" * (len(half) - len(kept))
    return kept[:-1] + _DIGITS[int(kept[-1]) - 1] + nines


def _subtract(big: str, small: str) -> str:
    """Return big - small without leading zeros. big must not be below small."""
    small = small.zfill(len(big))
    borrow = 0
    out = []
    for high, low in zip(reversed(big), reversed(small)):
        value = int(high) - int(low) - borrow
        borrow = 1 if value < 0 else 0
        out.append(_DIGITS[value + 10 * borrow])
    return "".join(reversed(out)).lstrip("0") or "0"


def smallest_palindrome_at_least(n: str) -> str:
    """Return the smallest palindrome that is not below n, as a string.

    A palindromic n is returned unchanged. ValueError is raised when n is not a plain
    decimal number without leading zeros.
    """
    _check_number(n)
    length = len(n)
    half = n[: (length + 1) // 2]
    candidate = _mirror(half, length)
    if candidate >= n:  # equal lengths, so string order is numeric order
        return candidate
    # half is not all nines here: its mirror would be all nines, which is never below n.
    # The incremented half therefore keeps its width.
    return _mirror(_add_one(half), length)


def closest_palindrome(n: str) -> str:
    """Return the palindrome nearest to n, not counting n itself.

    When two palindromes are equally near, return the smaller one. ValueError is raised
    when n is not a plain decimal number without leading zeros.
    """
    above = next_palindrome(n)
    below = previous_palindrome(n)
    if below is None:
        return above
    return above if _less(_subtract(above, n), _subtract(n, below)) else below


def next_palindrome_within(n: str, limit: str) -> str:
    """Return the smallest palindrome above n and at most limit, or n when there is none.

    ValueError is raised when n or limit is not a plain decimal number without leading zeros.
    """
    _check_number(limit)
    above = next_palindrome(n)
    return n if _less(limit, above) else above


def next_palindrome(n: str) -> str:
    """Return the smallest palindrome that is strictly above n, as a string.

    ValueError is raised when n is not a plain decimal number without leading zeros.
    """
    _check_number(n)
    length = len(n)
    half = n[: (length + 1) // 2]
    candidate = _mirror(half, length)
    if candidate > n:
        return candidate
    bigger = _add_one(half)
    if len(bigger) > len(half):  # n was all nines, so the answer gains a digit
        return "1" + "0" * (length - 1) + "1"
    return _mirror(bigger, length)


def previous_palindrome(n: str) -> Optional[str]:
    """Return the largest palindrome that is strictly below n, or None when n is "0".

    ValueError is raised when n is not a plain decimal number without leading zeros.
    """
    _check_number(n)
    if n == "0":
        return None
    length = len(n)
    half = n[: (length + 1) // 2]
    candidate = _mirror(half, length)
    if candidate < n:
        return candidate
    smaller = _subtract_one(half)
    if smaller[0] == "0" and length > 1:  # no palindrome of this length is left below n
        return "9" * (length - 1)
    return _mirror(smaller, length)

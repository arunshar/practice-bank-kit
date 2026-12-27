"""Happy number check: single integers, fixed memory and long digit strings."""

from __future__ import annotations


def _require_positive_int(n: object) -> None:
    """Raise ValueError unless n is an integer of at least 1 (bool is refused)."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError("n must be a positive integer")


def _step(n: int) -> int:
    """Return the sum of the squared decimal digits of n, without checking n."""
    total = 0
    while n:
        n, digit = divmod(n, 10)
        total += digit * digit
    return total


def digit_square_sum(n: int) -> int:
    """Return the sum of the squares of the decimal digits of n.

    Raise ValueError if n is not a positive integer.
    """
    _require_positive_int(n)
    return _step(n)


def is_happy(n: int) -> bool:
    """Return True if n is happy, and False if it is not.

    Raise ValueError if n is not a positive integer.
    """
    _require_positive_int(n)
    seen: set[int] = set()
    # Stop at 1 (happy) or at the first repeated value (a cycle without 1).
    while n != 1 and n not in seen:
        seen.add(n)
        n = _step(n)
    return n == 1


def is_happy_fixed_memory(n: int) -> bool:
    """Return the same answer as is_happy, and keep only a few integers.

    Raise ValueError if n is not a positive integer.
    """
    _require_positive_int(n)
    slow = n
    fast = _step(n)
    # fast moves two steps for each step of slow, so they meet inside the cycle.
    # The value 1 maps to itself, so a happy number ends with fast == 1.
    while fast != 1 and fast != slow:
        slow = _step(slow)
        fast = _step(_step(fast))
    return fast == 1


def is_happy_decimal(text: str) -> bool:
    """Return True if the positive integer written in text is happy.

    The text holds only the characters '0' to '9', and leading zeros are fine.
    Raise ValueError for a non-string, an empty string, any other character, or
    a text whose value is zero.
    """
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    counts = [text.count(character) for character in "0123456789"]
    # Every character must be one of the ten ASCII digits.
    if not text or sum(counts) != len(text):
        raise ValueError("text must hold only the digits 0 to 9")
    total = sum(count * digit * digit for digit, count in enumerate(counts))
    if total == 0:
        raise ValueError("the value must be positive")
    # total is the value after one step, and one step never changes the answer.
    return is_happy(total)

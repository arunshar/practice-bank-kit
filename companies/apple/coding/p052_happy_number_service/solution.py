"""Happy number service: single checks, long inputs and a long-running service."""

from __future__ import annotations

from collections.abc import Iterable

# The service stores one answer for every value from 0 to _TABLE_SIZE - 1.
_TABLE_SIZE = 1000


def _require_positive_int(n: object, name: str = "n") -> None:
    """Raise ValueError unless n is an integer of at least 1 (bool is refused)."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"{name} must be a positive integer")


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
    # total is the value after one step, and one step never changes the verdict.
    return is_happy(total)


def steps_to_fall_below(n: int, bound: int) -> int:
    """Return how many replacements n needs before its value is less than bound.

    The answer is 0 when n is already less than bound. Raise ValueError if n is
    not a positive integer, or if bound is not an integer of at least 5.
    """
    _require_positive_int(n)
    _require_positive_int(bound, "bound")
    if bound < 5:
        raise ValueError("bound must be at least 5")
    steps = 0
    # This ends because every start reaches 1 or 4, and both are below 5.
    while n >= bound:
        n = _step(n)
        steps += 1
    return steps


class HappyNumberService:
    """Answer many happy number requests from many threads."""

    def __init__(self) -> None:
        """Prepare the service so that it can take requests."""
        # Index 0 is a filler. bytes is immutable, so readers need no lock.
        self._table = bytes([0]) + bytes(
            is_happy(value) for value in range(1, _TABLE_SIZE)
        )

    def answer(self, n: int) -> bool:
        """Return True if n is happy, and False if it is not.

        Raise ValueError if n is not a positive integer.
        """
        _require_positive_int(n)
        # A loop is safe for any size. A 64-bit input needs at most two steps.
        while n >= _TABLE_SIZE:
            n = _step(n)
        return self._table[n] == 1

    def answer_many(self, numbers: Iterable[int]) -> list[bool]:
        """Return one answer per number, in the same order.

        Raise ValueError if any number is not a positive integer.
        """
        return [self.answer(n) for n in numbers]

"""b068: Largest number below N that uses only the allowed digits.

Numbers are written in base 10 without leading zeros. The number zero is
written "0", so it needs the digit 0. Every function uses loops only, so a long
number cannot reach Python's recursion limit.
"""

from __future__ import annotations

from collections import Counter
from typing import Iterable, List, Optional

ASCII_DIGITS = "0123456789"
NO_ANSWER = -1


def _check_digits(digits: Iterable[int]) -> List[int]:
    """Return the digits as a list, or raise ValueError for a bad one."""
    checked = list(digits)
    for digit in checked:
        if not isinstance(digit, int) or isinstance(digit, bool) or not 0 <= digit <= 9:
            raise ValueError(f"not a decimal digit: {digit!r}")
    return checked


def _check_non_negative(n: int) -> None:
    """Raise ValueError unless n is a non-negative integer."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("n must be a non-negative integer")


def largest_below_text(bound: str, digits: Iterable[int]) -> Optional[str]:
    """Variant 1: the base problem on a digit string. Return None if no answer.

    This takes O(L) time for a bound with L digits.
    """
    if not bound or any(char not in ASCII_DIGITS for char in bound):
        raise ValueError("bound must be a non-empty string of ASCII digits")
    if len(bound) > 1 and bound[0] == "0":
        raise ValueError("bound must not have a leading zero")
    allowed = sorted(set(_check_digits(digits)))
    if not allowed:
        return None

    length = len(bound)
    drop_index = -1  # The last position where the answer can drop below bound.
    drop_digit = -1
    for index, char in enumerate(bound):
        current = int(char)
        # A number with two or more digits cannot start with 0.
        lowest = 1 if index == 0 and length > 1 else 0
        smaller = [d for d in allowed if lowest <= d < current]
        if smaller:
            drop_index, drop_digit = index, smaller[-1]
        if current not in allowed:
            break  # The answer cannot match bound beyond this position.

    largest = str(allowed[-1])
    if drop_index >= 0:
        tail_length = length - drop_index - 1
        return bound[:drop_index] + str(drop_digit) + largest * tail_length
    if length == 1:
        return None
    # No answer has the same length, so use the largest number one digit shorter.
    return "0" if largest == "0" else largest * (length - 1)


def largest_below(n: int, digits: Iterable[int]) -> int:
    """Base problem: the largest valid number strictly below n, or -1."""
    _check_non_negative(n)
    answer = largest_below_text(str(n), digits)
    return NO_ANSWER if answer is None else int(answer)


def largest_at_most(n: int, digits: Iterable[int]) -> int:
    """Variant 2: the largest valid number that is at most n, or -1."""
    _check_non_negative(n)
    allowed = set(_check_digits(digits))
    if all(int(char) in allowed for char in str(n)):
        return n
    return largest_below(n, allowed)


def smallest_above(n: int, digits: Iterable[int]) -> int:
    """Variant 3: the smallest valid number strictly above n, or -1."""
    _check_non_negative(n)
    allowed = sorted(set(_check_digits(digits)))
    nonzero = [d for d in allowed if d > 0]
    if not nonzero:
        return NO_ANSWER  # Only 0 can be written, and 0 is never above n.

    text = str(n)
    rise_index = -1  # The last position where the answer can rise above n.
    rise_digit = -1
    for index, char in enumerate(text):
        current = int(char)
        larger = [d for d in allowed if d > current]
        if larger:
            rise_index, rise_digit = index, larger[0]
        if current not in allowed:
            break

    smallest = str(allowed[0])
    if rise_index >= 0:
        tail_length = len(text) - rise_index - 1
        return int(text[:rise_index] + str(rise_digit) + smallest * tail_length)
    # Every number with one more digit is above n, so take the smallest one.
    return int(str(nonzero[0]) + smallest * len(text))


def largest_below_limited(n: int, pool: Iterable[int]) -> int:
    """Variant 4: each entry of pool can be used at most once. Return -1 if none."""
    _check_non_negative(n)
    entries = _check_digits(pool)
    text = str(n)
    length = len(text)

    if len(entries) >= length:
        left = Counter(entries)
        drop_index = -1
        drop_digit = -1
        for index, char in enumerate(text):
            current = int(char)
            lowest = 1 if index == 0 and length > 1 else 0
            smaller = [d for d in range(lowest, current) if left[d] > 0]
            if smaller:
                drop_index, drop_digit = index, smaller[-1]
            if left[current] == 0:
                break
            left[current] -= 1
        if drop_index >= 0:
            # Rebuild the supply that remains after the chosen prefix.
            left = Counter(entries)
            left.subtract(int(char) for char in text[:drop_index])
            left[drop_digit] -= 1
            rest = "".join(str(d) * left[d] for d in range(9, -1, -1))
            tail_length = length - drop_index - 1
            return int(text[:drop_index] + str(drop_digit) + rest[:tail_length])

    # Use a shorter number: the largest entries in descending order.
    size = min(length - 1, len(entries))
    if size == 0:
        return NO_ANSWER
    # If the largest entry is 0, the text is all zeros and int() gives 0.
    return int("".join(str(d) for d in sorted(entries, reverse=True)[:size]))


def largest_below_signed(n: int, digits: Iterable[int]) -> Optional[int]:
    """Variant 5: n and the answer can be negative. Return None if no answer.

    None is needed here because -1 can be a real answer.
    """
    if not isinstance(n, int) or isinstance(n, bool):
        raise ValueError("n must be an integer")
    allowed = _check_digits(digits)
    if n > 0:
        answer = largest_below(n, allowed)
        if answer != NO_ANSWER:
            return answer
    # The answer is negative, so its magnitude must be as small as possible.
    magnitude = smallest_above(max(0, -n), allowed)
    return None if magnitude == NO_ANSWER else -magnitude


def count_below(n: int, digits: Iterable[int]) -> int:
    """Variant 6: how many valid numbers lie in the range from 0 to n - 1."""
    _check_non_negative(n)
    allowed = sorted(set(_check_digits(digits)))
    base = len(allowed)
    nonzero = sum(1 for d in allowed if d > 0)
    text = str(n)
    length = len(text)

    shorter = 0
    block = nonzero  # Valid numbers of the current size, not counting 0 itself.
    for size in range(1, length):  # Every shorter number is below n.
        shorter += base if size == 1 else block
        block *= base

    # same_length counts the prefixes of this length that are already below n.
    # Each step extends them by any allowed digit, so no power is computed.
    same_length = 0
    matches = True  # The prefix of n read so far uses only allowed digits.
    for index, char in enumerate(text):
        same_length *= base
        if matches:
            current = int(char)
            lowest = 1 if index == 0 and length > 1 else 0
            same_length += sum(1 for d in allowed if lowest <= d < current)
            matches = current in allowed
    return shorter + same_length

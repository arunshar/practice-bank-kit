"""Smallest number from given digits, with an optional lower bound.

Digits are tallied into ten counts, so each query runs in time linear in the
number of digits. All functions return the number as a string, and NO_ANSWER
when no valid number exists.
"""

from typing import List, Optional, Sequence, Tuple

NO_ANSWER = ""


def _require_int(value: int, name: str) -> None:
    """Raise ValueError unless value is a plain integer."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _validate_digits(digits: Sequence[int]) -> None:
    """Raise ValueError unless every entry is an integer from 0 to 9."""
    for digit in digits:
        _require_int(digit, "digit")
        if digit < 0 or digit > 9:
            raise ValueError(f"digit must be between 0 and 9, got {digit}")


def _tally(digits: Sequence[int]) -> List[int]:
    """Count how many times each digit value occurs."""
    counts = [0] * 10
    for digit in digits:
        counts[digit] += 1
    return counts


def _split_int(n: int) -> List[int]:
    """Return the decimal digits of a non-negative integer."""
    _require_int(n, "n")
    if n < 0:
        raise ValueError("n must be non-negative")
    return [int(char) for char in str(n)]


def _sorted_text(counts: Sequence[int]) -> str:
    """Write the counted digits in ascending order."""
    return "".join(str(value) * count for value, count in enumerate(counts))


def _smallest_valid(counts: Sequence[int]) -> str:
    """Smallest arrangement of all digits without a leading zero."""
    if sum(counts) == 1:
        return _sorted_text(counts)
    lead = next((value for value in range(1, 10) if counts[value]), None)
    if lead is None:
        return NO_ANSWER
    rest = list(counts)
    rest[lead] -= 1
    return str(lead) + _sorted_text(rest)


def _match_bound(counts: Sequence[int], bound: str) -> str:
    """Smallest arrangement >= bound, where both have the same length."""
    remaining = list(counts)
    fallback: Optional[Tuple[int, int, List[int]]] = None

    for index, char in enumerate(bound):
        target = int(char)
        larger = next((v for v in range(target + 1, 10) if remaining[v]), None)
        if larger is not None:
            rest = list(remaining)
            rest[larger] -= 1
            fallback = (index, larger, rest)
        if remaining[target] == 0:
            break
        remaining[target] -= 1
    else:
        return bound

    if fallback is None:
        return NO_ANSWER
    index, larger, rest = fallback
    return bound[:index] + str(larger) + _sorted_text(rest)


def _smallest_at_least(counts: Sequence[int], lower_bound: int) -> str:
    """Smallest arrangement of all digits that is >= lower_bound."""
    _require_int(lower_bound, "bound")
    bound = str(max(lower_bound, 0))
    width = sum(counts)
    if width < len(bound):
        return NO_ANSWER
    if width > len(bound):
        return _smallest_valid(counts)
    return _match_bound(counts, bound)


def smallest_number(digits: Sequence[int], lower_bound: Optional[int] = None) -> str:
    """Return the smallest number that a list of digits can form.

    Without a bound, zeros are dropped. With a bound, every digit is used
    exactly once and the result is at least lower_bound.
    """
    _validate_digits(digits)
    if lower_bound is None:
        digits.sort()
        return "".join(str(digit) for digit in digits if digit != 0)
    return _smallest_at_least(_tally(digits), lower_bound)


def smallest_number_from_int(n: int, lower_bound: Optional[int] = None) -> str:
    """Return the smallest number that uses every digit of n exactly once.

    Zeros are kept. With a bound, the result is at least lower_bound.
    """
    counts = _tally(_split_int(n))
    if lower_bound is None:
        return _smallest_valid(counts)
    return _smallest_at_least(counts, lower_bound)


def smallest_number_above(digits: Sequence[int], bound: int) -> str:
    """Return the smallest number strictly greater than bound."""
    _validate_digits(digits)
    _require_int(bound, "bound")
    return _smallest_at_least(_tally(digits), bound + 1)


def smallest_arrangement_with_zeros(digits: Sequence[int], lower_bound: int) -> str:
    """Return the smallest arrangement >= lower_bound, allowing leading zeros."""
    _validate_digits(digits)
    _require_int(lower_bound, "lower_bound")
    counts = _tally(digits)
    bound = str(max(lower_bound, 0))
    width = len(digits)
    if width < len(bound):
        return NO_ANSWER
    if width > len(bound):
        return _sorted_text(counts)
    return _match_bound(counts, bound)


def next_number_same_digits(n: int) -> str:
    """Return the next larger integer that has exactly the digits of n."""
    digits = _split_int(n)

    pivot = len(digits) - 2
    while pivot >= 0 and digits[pivot] >= digits[pivot + 1]:
        pivot -= 1
    if pivot < 0:
        return NO_ANSWER

    swap = len(digits) - 1
    while digits[swap] < digits[pivot]:
        swap -= 1
    digits[pivot], digits[swap] = digits[swap], digits[pivot]

    digits[pivot + 1:] = reversed(digits[pivot + 1:])
    return "".join(str(digit) for digit in digits)

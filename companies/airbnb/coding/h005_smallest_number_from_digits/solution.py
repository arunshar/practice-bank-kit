"""h005: smallest number from given digits, at or above a lower bound.

Every function is iterative. Python 3.11 and later refuse to convert integers
above 4300 digits to text by default, so a longer n or bound raises ValueError.
"""

from typing import List, Optional, Sequence

# The value that every function returns when no valid number exists.
NO_ANSWER = ""


def _check_int(value: int, name: str) -> None:
    """Reject values that are not plain integers. A bool is not a digit."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def _count_digits(digits: Sequence[int]) -> List[int]:
    """Return ten counts, one per digit value, after checking each value."""
    counts = [0] * 10
    for digit in digits:
        _check_int(digit, "each digit")
        if not 0 <= digit <= 9:  # -1 would silently count as a 9.
            raise ValueError("each digit must be from 0 to 9")
        counts[digit] += 1
    return counts


def _digits_of(number: int) -> List[int]:
    _check_int(number, "n")
    if number < 0:
        raise ValueError("n must be non-negative")
    return [int(char) for char in str(number)]


def _ascending(counts: Sequence[int]) -> str:
    """Return the counted digits in ascending order."""
    return "".join(str(digit) * counts[digit] for digit in range(10))


def _smallest_without_leading_zero(counts: Sequence[int]) -> str:
    """Smallest arrangement of all digits that is a normally written integer."""
    if sum(counts) == 1:
        return _ascending(counts)  # A lone "0" is a valid number.
    for first in range(1, 10):
        if counts[first]:
            rest = list(counts)
            rest[first] -= 1
            return str(first) + _ascending(rest)
    return NO_ANSWER  # No digits at all, or only several zeros.


def _smallest_same_width(counts: Sequence[int], bound: str) -> str:
    """Smallest arrangement >= bound when both have the same number of digits."""
    left = list(counts)
    # The best place to leave the bound, and the state at that place.
    best_index = -1
    best_digit = -1
    best_left: List[int] = []

    for index, char in enumerate(bound):
        wanted = int(char)
        for digit in range(wanted + 1, 10):
            if left[digit]:
                # A later exit always beats an earlier one, so overwrite.
                best_index, best_digit, best_left = index, digit, left[:]
                break
        if not left[wanted]:
            break  # The bound cannot be followed past this position.
        left[wanted] -= 1
    else:
        return bound  # The digits can spell the bound itself.

    if best_index < 0:
        return NO_ANSWER
    best_left[best_digit] -= 1
    return bound[:best_index] + str(best_digit) + _ascending(best_left)


def _smallest_at_least(counts: Sequence[int], lower_bound: int) -> str:
    """Part 2 on digit counts: use every digit, with no leading zero."""
    _check_int(lower_bound, "lower_bound")
    bound = str(max(lower_bound, 0))
    width = sum(counts)
    if width < len(bound):
        return NO_ANSWER
    if width > len(bound):
        # Any valid arrangement has more digits than the bound, so it is larger.
        return _smallest_without_leading_zero(counts)
    # Equal widths: the first digit is at least bound[0]. That is non-zero
    # unless the bound is "0", where a lone "0" is a valid answer.
    return _smallest_same_width(counts, bound)


def smallest_number(digits: Sequence[int], lower_bound: Optional[int] = None) -> str:
    """Return the smallest number that a list of digits can form, as a string.

    With no bound, use each non-zero digit once and leave the zeros out.
    With a bound, use every digit once, zeros included, and return the smallest
    number that is at least the bound. A result of two or more digits never
    starts with 0. Return NO_ANSWER when no such number exists. Raise
    ValueError for a value outside 0 to 9 or an argument that is not an integer.
    """
    counts = _count_digits(digits)
    if lower_bound is None:
        counts[0] = 0
        return _ascending(counts)
    return _smallest_at_least(counts, lower_bound)


def smallest_number_from_int(n: int, lower_bound: Optional[int] = None) -> str:
    """Return the smallest number that uses every digit of n once, as a string.

    Zeros are kept. With a bound, the number must be at least the bound. A
    result of two or more digits never starts with 0. Return NO_ANSWER when no
    such number exists. Raise ValueError when n is negative or an argument is
    not an integer.
    """
    counts = _count_digits(_digits_of(n))
    if lower_bound is None:
        return _smallest_without_leading_zero(counts)
    return _smallest_at_least(counts, lower_bound)


def smallest_number_above(digits: Sequence[int], bound: int) -> str:
    """Return the smallest number strictly greater than bound, as a string.

    Use every digit once, zeros included. A result of two or more digits never
    starts with 0. Return NO_ANSWER when no such number exists. Raise
    ValueError for the same bad input as smallest_number.
    """
    _check_int(bound, "bound")
    return _smallest_at_least(_count_digits(digits), bound + 1)


def smallest_arrangement_with_zeros(digits: Sequence[int], lower_bound: int) -> str:
    """Return the smallest arrangement with value at least lower_bound.

    Use every digit once, and allow the string to start with zeros. Return
    NO_ANSWER when no arrangement qualifies or the list is empty. Raise
    ValueError for the same bad input as smallest_number.
    """
    counts = _count_digits(digits)
    _check_int(lower_bound, "lower_bound")
    width = sum(counts)
    bound = str(max(lower_bound, 0)).zfill(width)
    if len(bound) > width:  # This also covers an empty list.
        return NO_ANSWER
    return _smallest_same_width(counts, bound)


def next_number_same_digits(n: int) -> str:
    """Return the smallest integer above n with exactly the digits of n.

    The result is a string. Return NO_ANSWER when n is already the largest
    arrangement. Raise ValueError when n is negative or not an integer.
    """
    digits = _digits_of(n)
    # The pivot is the last digit that is below its right neighbor.
    pivot = len(digits) - 2
    while pivot >= 0 and digits[pivot] >= digits[pivot + 1]:
        pivot -= 1
    if pivot < 0:
        return NO_ANSWER

    # The tail never increases, so the first larger digit from the right is
    # the smallest larger digit.
    partner = len(digits) - 1
    while digits[partner] <= digits[pivot]:
        partner -= 1
    digits[pivot], digits[partner] = digits[partner], digits[pivot]
    # The tail still never increases, so reversing it sorts it.
    digits[pivot + 1:] = reversed(digits[pivot + 1:])
    return "".join(map(str, digits))

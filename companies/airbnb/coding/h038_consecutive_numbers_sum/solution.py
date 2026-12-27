"""h038: count the runs of consecutive positive integers that add up to n."""

from __future__ import annotations


def _check(value: int, smallest: int, name: str) -> None:
    """Raise ValueError unless value is a real int that is at least smallest."""
    if isinstance(value, bool) or not isinstance(value, int) or value < smallest:
        raise ValueError(f"{name} must be an integer that is at least {smallest}")


def count_consecutive_sums(n: int) -> int:
    """Return how many runs of one or more consecutive positive integers sum to n.

    Raise ValueError when n is not an integer or is below 1.
    """
    _check(n, 1, "n")
    count = 0
    length = 1
    remaining = n  # n minus 0 + 1 + ... + (length - 1)
    # The start is remaining / length, so it is at least 1 when remaining >= length.
    while remaining >= length:
        if remaining % length == 0:
            count += 1
        remaining -= length
        length += 1
    return count


def list_consecutive_sums(n: int) -> list[tuple[int, int]]:
    """Return every (start, length) run of positive integers that sums to n.

    The shortest run comes first. Raise ValueError when n is not an integer
    or is below 1.
    """
    _check(n, 1, "n")
    runs = []
    length = 1
    remaining = n
    while remaining >= length:
        start, leftover = divmod(remaining, length)
        if leftover == 0:
            runs.append((start, length))
        remaining -= length
        length += 1
    return runs


def count_consecutive_sums_large(n: int) -> int:
    """Return the same number as count_consecutive_sums(n).

    An input such as 2**200 * 3**5 must return at once. Raise ValueError when
    n is not an integer or is below 1.
    """
    _check(n, 1, "n")
    # The answer is the number of odd divisors, so factors of 2 do not matter.
    odd = n
    while odd % 2 == 0:
        odd //= 2
    count = 1
    factor = 3
    while factor * factor <= odd:
        exponent = 0
        while odd % factor == 0:
            odd //= factor
            exponent += 1
        count *= exponent + 1
        factor += 2
    if odd > 1:  # one prime is left, with exponent 1
        count *= 2
    return count


def count_any_integer_sums(n: int) -> int:
    """Return how many runs of consecutive integers of any sign sum to n.

    n itself is still at least 1. Raise ValueError when n is not an integer or
    is below 1.
    """
    # Each positive run pairs with one longer run that starts at 0 or below.
    return 2 * count_consecutive_sums_large(n)


def consecutive_sum_table(limit: int) -> list[int]:
    """Return a list whose entry n is count_consecutive_sums(n), for n up to limit.

    The list has limit + 1 entries and entry 0 is 0. Raise ValueError when
    limit is not an integer or is negative.
    """
    _check(limit, 0, "limit")
    table = [0] * (limit + 1)
    length = 1
    smallest = 1  # 1 + 2 + ... + length
    while smallest <= limit:
        # Moving a run up by one place adds exactly `length` to its sum.
        for total in range(smallest, limit + 1, length):
            table[total] += 1
        length += 1
        smallest += length
    return table

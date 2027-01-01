"""u126: fewest power-of-two steps to bring a number to zero."""

from typing import List

_ASCII_DIGITS = frozenset("0123456789")


def _check_int(value: object, name: str, minimum: int) -> None:
    """Raise ValueError unless value is a plain int that is at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")


def min_operations(n: str) -> int:
    """Return the fewest additions or subtractions of a power of two that turn n into 0.

    n is a positive integer written in base 10. Raise ValueError when n is not a
    string of ASCII digits or when its value is 0.
    """
    if not isinstance(n, str) or not n or not _ASCII_DIGITS.issuperset(n):
        raise ValueError("n must be a string of the digits 0 to 9")
    value = int(n)
    if value == 0:
        raise ValueError("n must be at least 1")
    operations = 0
    while value:
        if value & 1 == 0:
            value >>= 1  # A trailing 0 costs nothing.
        elif value & 3 == 3:
            value += 1  # A run of 1s carries into a single higher 1.
            operations += 1
        else:
            value -= 1  # The low bits are 01, so clear the lone 1.
            operations += 1
    return operations


def operation_list(n: int) -> List[int]:
    """Return one shortest list of signed powers of two that brings n to 0.

    A positive entry is added to n and a negative entry is subtracted, so
    n + sum(result) == 0. Raise ValueError when n is not an integer or is below 1.
    """
    _check_int(n, "n", 1)
    moves: List[int] = []
    place = 1  # The real value of the current lowest bit.
    while n:
        if n & 1:
            step = 1 if n & 3 == 3 else -1
            moves.append(step * place)
            n += step
        n >>= 1
        place <<= 1
    return moves


def min_operations_any(n: int) -> int:
    """Return the fewest operations that turn n into 0, for any integer n.

    The answer for 0 is 0. Raise ValueError when n is not an integer.
    """
    if isinstance(n, bool) or not isinstance(n, int):
        raise ValueError("n must be an integer")
    size = abs(n)  # Flipping the sign of every move maps n to -n.
    # n = (3n - n) / 2, so each bit where 3n and n differ is one signed digit.
    return bin(size ^ (3 * size)).count("1")


def min_operations_table(limit: int) -> List[int]:
    """Return a list whose entry i is the answer for i, for i from 0 to limit.

    Raise ValueError when limit is not an integer or is negative.
    """
    _check_int(limit, "limit", 0)
    table = [0] * (limit + 1)
    for i in range(1, limit + 1):
        if i & 1 == 0:
            table[i] = table[i >> 1]
        elif i & 3 == 1:
            table[i] = 1 + table[i >> 2]  # (i - 1) / 4
        else:
            table[i] = 1 + table[(i >> 2) + 1]  # (i + 1) / 4
    return table


def steps_to_one(n: int) -> int:
    """Return the fewest steps from n to 1 when halving costs a step too.

    One step replaces an even number by its half, and it adds 1 to an odd number
    or subtracts 1 from it. Raise ValueError when n is not an integer or is below 1.
    """
    _check_int(n, "n", 1)
    steps = 0
    while n > 1:
        if n & 1 == 0:
            n >>= 1
        elif n & 3 == 3 and n != 3:
            n += 1
        else:
            n -= 1  # The low bits are 01, or n is 3.
        steps += 1
    return steps

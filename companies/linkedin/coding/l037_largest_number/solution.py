"""l037: Largest number from non-negative integers."""

from __future__ import annotations

from functools import cmp_to_key
from typing import Sequence


def _checked(values: Sequence[int]) -> list[int]:
    """Return a copy of the values, or raise ValueError for a bad input."""
    copied = list(values)
    if not copied:
        raise ValueError("values must not be empty")
    for value in copied:
        # bool is a subclass of int, so it needs its own check.
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"every value must be an integer, got {value!r}")
        if value < 0:
            raise ValueError(f"every value must be non-negative, got {value}")
    return copied


def _compare(a: str, b: str) -> int:
    """Negative when a should come before b in the smallest joined number."""
    ab, ba = a + b, b + a
    # Both strings have the same length, so text order equals numeric order.
    return (ab > ba) - (ab < ba)


def _ascending(values: list[int]) -> list[str]:
    """Decimal strings in the order that joins to the smallest number."""
    return sorted(map(str, values), key=cmp_to_key(_compare))


def largest_number(values: Sequence[int]) -> str:
    """Return the largest number formed by joining all the integers.

    The result is a decimal string with no extra leading zeros.
    Raises ValueError for an empty list or a value that is not a
    non-negative integer.
    """
    pieces = _ascending(_checked(values))
    pieces.reverse()
    # A zero comes first only when every value is zero.
    if pieces[0] == "0":
        return "0"
    return "".join(pieces)


def smallest_number(values: Sequence[int]) -> str:
    """Return the smallest number formed by joining all the integers.

    Zeros may come first in the order, and the returned decimal string drops
    them. Raises ValueError for the same inputs as largest_number.
    """
    return "".join(_ascending(_checked(values))).lstrip("0") or "0"


def smallest_number_nonzero_start(values: Sequence[int]) -> str:
    """Return the smallest joined number whose first integer is not 0.

    All the integers are used. The result is "0" when every value is 0.
    Raises ValueError for the same inputs as largest_number.
    """
    pieces = _ascending(_checked(values))
    if pieces[-1] == "0":
        return "0"
    if pieces[0] != "0":
        return "".join(pieces)

    # Of two first pieces with the same length, the smaller one always wins.
    # So only the smallest nonzero piece of each length can come first.
    smallest: dict[int, str] = {}
    for piece in pieces:
        size = len(piece)
        if piece != "0" and (size not in smallest or piece < smallest[size]):
            smallest[size] = piece

    # The rest stays in ascending order, which is best for a fixed first piece.
    best = ""
    for piece in smallest.values():
        index = pieces.index(piece)
        joined = piece + "".join(pieces[:index]) + "".join(pieces[index + 1:])
        # All candidates have the same length, so text order is numeric order.
        if not best or joined < best:
            best = joined
    return best


def largest_number_choosing(values: Sequence[int], count: int) -> str:
    """Return the largest number formed by joining exactly count list entries.

    Raises ValueError when count is not an integer from 1 to len(values), and
    for the same inputs as largest_number.
    """
    copied = _checked(values)
    if isinstance(count, bool) or not isinstance(count, int):
        raise ValueError(f"count must be an integer, got {count!r}")
    if not 1 <= count <= len(copied):
        raise ValueError(f"count must be from 1 to {len(copied)}, got {count}")
    # Swapping a chosen value for a larger one never lowers the result.
    return largest_number(sorted(copied, reverse=True)[:count])

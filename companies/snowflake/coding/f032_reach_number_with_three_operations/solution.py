"""Turn one positive integer into another with add (+2), dub (*2) and split (floor of half)."""

from __future__ import annotations

from collections import deque
from typing import Iterable, Optional

ADD = "add"      # n -> n + 2
DUB = "dub"      # n -> n * 2
SPLIT = "split"  # n -> n // 2


def _check_positive(name: str, value: int) -> None:
    """Reject anything that is not a positive int. A bool is not a number here."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


def replay(start: int, operations: Iterable[str]) -> list[int]:
    """Return every value visited, beginning with start, when the operations run in order.

    Raise ValueError when start is not a positive integer, when an operation name is
    unknown, or when a step would produce 0.
    """
    _check_positive("start", start)
    values = [start]
    for operation in operations:
        current = values[-1]
        if operation == ADD:
            following = current + 2
        elif operation == DUB:
            following = current * 2
        elif operation == SPLIT:
            following = current // 2
        else:
            raise ValueError(f"unknown operation {operation!r}")
        if following < 1:
            raise ValueError("split(1) gives 0, which is not a positive integer")
        values.append(following)
    return values


def func(a: int, b: int) -> list[str]:
    """Return one list of operation names that turns a into b. Any valid list is accepted.

    Return an empty list when a equals b. Raise ValueError when an argument is not a
    positive integer.
    """
    _check_positive("a", a)
    _check_positive("b", b)
    if a == b:
        return []
    operations: list[str] = []
    value = a
    while value > 1:          # Halving a positive integer ends at exactly 1.
        value //= 2
        operations.append(SPLIT)
    if b % 2 == 0:            # add keeps parity, so match the parity of b first.
        value *= 2
        operations.append(DUB)
    while value < b:          # The parity matches, so steps of 2 land on b.
        value += 2
        operations.append(ADD)
    return operations


def short_sequence(a: int, b: int) -> list[str]:
    """Return a valid list with at most a.bit_length() + 2 * b.bit_length() operations.

    Return an empty list when a equals b. Raise ValueError when an argument is not a
    positive integer.
    """
    _check_positive("a", a)
    _check_positive("b", b)
    operations: list[str] = []

    # Drop low bits of a until the remaining bits are the leading bits of b.
    # The value 1 is a prefix of every positive integer, so this loop ends.
    prefix = a
    while True:
        missing = b.bit_length() - prefix.bit_length()
        if missing >= 0 and b >> missing == prefix:
            break
        prefix //= 2
        operations.append(SPLIT)
    if missing == 0:
        return operations

    # Invariant: the current value is 2 * (the prefix of b that is built so far).
    operations.append(DUB)
    for position in range(missing - 1, -1, -1):
        bit = (b >> position) & 1
        if position == 0 and bit == 0:
            return operations  # The value is 2 * (b // 2), which already equals b.
        operations.append(DUB)
        if bit:
            operations.append(ADD)
    operations.append(SPLIT)   # The value is 2 * b, so one halving gives b.
    return operations


def shortest_sequence(a: int, b: int, limit: Optional[int] = None) -> list[str]:
    """Return a valid list with the fewest possible operations. Any such list is accepted.

    When limit is given, no visited value may be greater than limit, and the list is the
    shortest one under that rule. Raise ValueError when an argument is not a positive
    integer, or when limit is smaller than a or b.
    """
    _check_positive("a", a)
    _check_positive("b", b)
    if limit is not None:
        _check_positive("limit", limit)
        if limit < max(a, b):
            raise ValueError("limit must be at least max(a, b)")
    # Without a limit, a known valid list gives a budget of operations. A value that
    # stays above b even when every remaining operation is a split cannot help.
    budget = len(short_sequence(a, b)) if limit is None else 0

    came_from: dict[int, tuple[int, str]] = {a: (0, "")}  # value -> (previous, operation)
    queue = deque([(a, 0)])
    while queue:
        value, depth = queue.popleft()
        if value == b:
            break
        for operation, following in (
            (ADD, value + 2), (DUB, value * 2), (SPLIT, value // 2)
        ):
            if following < 1 or following in came_from:
                continue
            if limit is not None:
                if following > limit:
                    continue
            elif depth + 1 > budget or following >> (budget - depth - 1) > b:
                continue
            came_from[following] = (value, operation)
            queue.append((following, depth + 1))

    operations = []
    value = b
    while value != a:
        value, operation = came_from[value]
        operations.append(operation)
    operations.reverse()
    return operations

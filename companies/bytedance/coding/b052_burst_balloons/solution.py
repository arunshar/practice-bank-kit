"""b052: the most coins you can earn by bursting every balloon in a row.

max_coins         base question, interval table filled from short gaps to long gaps
best_burst_order  follow-up: the same total plus one order of positions that earns it
coins_for_order   plays a given order by the rules and returns the coins it earns
solve_text        reads the two-line text input and returns the answer as text

Every function is iterative, so Python's recursion limit does not matter.
"""
from __future__ import annotations

import sys
from collections.abc import Sequence

_ASCII_DIGITS = frozenset("0123456789")


def _checked_copy(nums: Sequence[int]) -> list[int]:
    """Return the numbers as a new list, or raise ValueError for a bad number."""
    values = list(nums)
    for value in values:
        # bool is a subclass of int, so it needs its own check.
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"each balloon needs an integer, got {value!r}")
        if value < 0:
            raise ValueError(f"balloon numbers must not be negative, got {value}")
    return values


def _fill_tables(padded: list[int]) -> tuple[list[list[int]], list[list[int]]]:
    """Return (best, last) for a row that already has a 1 at each end.

    best[left][right] is the most coins from bursting every balloon strictly between
    the borders left and right, while both borders stay in place.
    last[left][right] is the balloon that bursts last in that range. It is 0 when the
    range is empty, and 0 is a border, so it never names a real balloon.
    """
    size = len(padded)
    best = [[0] * size for _ in range(size)]
    last = [[0] * size for _ in range(size)]
    # Two borders at distance 1 have nothing between them, so their entry stays 0.
    for gap in range(2, size):
        for left in range(size - gap):
            right = left + gap
            border_product = padded[left] * padded[right]
            best_total, best_k = -1, 0  # each real total is at least 0
            for k in range(left + 1, right):
                total = best[left][k] + best[k][right] + border_product * padded[k]
                if total > best_total:  # strict, so a tie keeps the smallest k
                    best_total, best_k = total, k
            best[left][right] = best_total
            last[left][right] = best_k
    return best, last


def max_coins(nums: Sequence[int]) -> int:
    """Return the most coins from bursting every balloon. An empty row earns 0."""
    padded = [1, *_checked_copy(nums), 1]
    best, _ = _fill_tables(padded)
    return best[0][-1]


def best_burst_order(nums: Sequence[int]) -> tuple[int, list[int]]:
    """Return (most coins, one best order as 0-based positions in the input)."""
    padded = [1, *_checked_copy(nums), 1]
    best, last = _fill_tables(padded)

    # Visit each range before the two ranges inside it. This lists the balloons from
    # last burst to first burst, so the reversed list is a valid order.
    reversed_order: list[int] = []
    ranges = [(0, len(padded) - 1)]
    while ranges:
        left, right = ranges.pop()
        if right - left < 2:
            continue
        k = last[left][right]
        reversed_order.append(k - 1)  # padded position k is input position k - 1
        ranges.append((left, k))
        ranges.append((k, right))
    return best[0][-1], reversed_order[::-1]


def coins_for_order(nums: Sequence[int], order: Sequence[int]) -> int:
    """Play the order by the rules and return the coins it earns.

    The order must name each 0-based position exactly once. Otherwise ValueError is
    raised, because a negative position would silently count from the end of the list.
    """
    values = _checked_copy(nums)
    count = len(values)
    seen = [False] * count
    for position in order:
        if isinstance(position, bool) or not isinstance(position, int):
            raise ValueError(f"a position must be an integer, got {position!r}")
        if not 0 <= position < count:
            raise ValueError(f"position {position} is outside 0 to {count - 1}")
        if seen[position]:
            raise ValueError(f"position {position} appears twice")
        seen[position] = True
    if not all(seen):
        raise ValueError("the order must burst every balloon")

    # A linked list over the padded row finds the current neighbors in O(1).
    padded = [1, *values, 1]
    previous = [i - 1 for i in range(count + 2)]
    following = [i + 1 for i in range(count + 2)]
    coins = 0
    for position in order:
        middle = position + 1
        left, right = previous[middle], following[middle]
        coins += padded[left] * padded[middle] * padded[right]
        following[left] = right
        previous[right] = left
    return coins


def _parse_count(token: str) -> int:
    """Read a non-negative integer that uses only the ten ASCII digits."""
    if not all(char in _ASCII_DIGITS for char in token):
        raise ValueError(f"expected a non-negative integer, got {token!r}")
    return int(token)


def solve_text(text: str) -> str:
    """Read n and then n numbers, and return the largest coin total as text."""
    tokens = text.split()
    if not tokens:
        raise ValueError("the input is empty")
    count, *nums = [_parse_count(token) for token in tokens]
    if len(nums) != count:
        raise ValueError(f"expected {count} numbers, got {len(nums)}")
    return str(max_coins(nums))


if __name__ == "__main__":
    print(solve_text(sys.stdin.read()))

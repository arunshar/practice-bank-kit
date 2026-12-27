"""c023: Python models of the clear rewrites of root_node and leaf_node."""
from __future__ import annotations

from typing import Sequence

MAX_VALUE = 1_000_000_000  # the largest list value that question.md allows


def _check_values(output: Sequence[int]) -> None:
    for index, value in enumerate(output):
        # bool is a subclass of int, so it needs its own test.
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"value at index {index} must be an integer, got {value!r}")
        if not 0 <= value <= MAX_VALUE:
            raise ValueError(f"value at index {index} must be in 0..{MAX_VALUE}, got {value}")


def root_node(output: Sequence[int]) -> int:
    """Return the number that the C++ listing root_node returns for this list.

    Leave the input unchanged. Raise ValueError when a value is not an integer
    or lies outside 0..MAX_VALUE.
    """
    _check_values(output)
    # The listing computes the best profit from one purchase and one later sale.
    prices = output
    if not prices:
        return 0
    lowest = prices[0]  # the cheapest price seen so far
    best = 0            # doing nothing earns 0
    for price in prices:
        best = max(best, price - lowest)  # the best sale that happens today
        lowest = min(lowest, price)
    return best


def leaf_node(output: Sequence[int]) -> int:
    """Return the number that the C++ listing leaf_node returns for this list.

    Leave the input unchanged. Raise ValueError when a value is not an integer
    or lies outside 0..MAX_VALUE.
    """
    _check_values(output)
    # The listing computes the best total profit from any number of trades.
    prices = output
    total = 0
    for day in range(1, len(prices)):
        total += max(0, prices[day] - prices[day - 1])  # keep every daily rise
    return total

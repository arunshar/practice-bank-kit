"""a110: Minimum cost to resolve unknowns in a 0/1 string."""

from typing import Tuple

UNKNOWN = "!"


def _check_costs(cost_01: int, cost_10: int) -> None:
    """Raise ValueError unless both costs are integers that are at least 0."""
    for cost in (cost_01, cost_10):
        if isinstance(cost, bool) or not isinstance(cost, int) or cost < 0:
            raise ValueError("each cost must be an integer that is at least 0")


def _check_text(text: str, allowed: str) -> None:
    """Raise ValueError unless text is a string over the allowed characters."""
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    for char in text:
        if char not in allowed:
            raise ValueError(f"unexpected character {char!r}")


def total_cost(bits: str, cost_01: int, cost_10: int) -> int:
    """Return the total cost of a string that holds only '0' and '1'.

    Every pair of positions i < j with bits[i] = '0' and bits[j] = '1' adds
    cost_01. Every pair with bits[i] = '1' and bits[j] = '0' adds cost_10.
    Raise ValueError for any other character or for an invalid cost.
    """
    _check_text(bits, "01")
    _check_costs(cost_01, cost_10)
    zeros = ones = total = 0
    for bit in bits:
        if bit == "0":
            total += ones * cost_10  # each earlier 1 pairs with this 0
            zeros += 1
        else:
            total += zeros * cost_01  # each earlier 0 pairs with this 1
            ones += 1
    return total


def _best_split(text: str, cost_01: int, cost_10: int) -> Tuple[int, int, str, str]:
    """Return (cost, split, left, right) for the best split of the unknowns.

    The first `split` unknowns become `left` and the others become `right`.
    Ties go to the filling with the fewest ones.
    """
    _check_text(text, "01" + UNKNOWN)
    _check_costs(cost_01, cost_10)

    # The cheaper pair type fixes the order of the values in the unknowns.
    left, right = ("0", "1") if cost_01 <= cost_10 else ("1", "0")

    # Start with every unknown set to `right`, so nothing is flipped yet.
    start = text.replace(UNKNOWN, right)
    current = total_cost(start, cost_01, cost_10)
    best_cost, best_split = current, 0

    # Counts strictly before and strictly after the scan position.
    zeros_before = ones_before = 0
    zeros_after, ones_after = start.count("0"), start.count("1")
    flipped = 0

    for original, value in zip(text, start):
        if value == "0":
            zeros_after -= 1
        else:
            ones_after -= 1

        if original == UNKNOWN:
            as_zero = ones_before * cost_10 + ones_after * cost_01
            as_one = zeros_before * cost_01 + zeros_after * cost_10
            current += as_zero - as_one if left == "0" else as_one - as_zero
            flipped += 1
            value = left
            # A flip to 0 lowers the number of ones, so it also wins a tie.
            if current < best_cost or (current == best_cost and left == "0"):
                best_cost, best_split = current, flipped

        if value == "0":
            zeros_before += 1
        else:
            ones_before += 1

    return best_cost, best_split, left, right


def min_total_cost(text: str, cost_01: int, cost_10: int) -> int:
    """Return the smallest total cost over all ways to resolve text.

    text holds '0', '1' and '!', and each '!' becomes '0' or '1'. The cost of
    a resolved string is the one that total_cost defines. An empty string
    costs 0. Raise ValueError for any other character or an invalid cost.
    """
    return _best_split(text, cost_01, cost_10)[0]


def resolve_unknowns(text: str, cost_01: int, cost_10: int) -> str:
    """Return a resolved copy of text that has the smallest total cost.

    If several resolved strings share that cost, return the one that comes
    first in dictionary order. Raise ValueError as min_total_cost does.
    """
    _, split, left, right = _best_split(text, cost_01, cost_10)
    return text.replace(UNKNOWN, left, split).replace(UNKNOWN, right)


def min_total_cost_mod(text: str, cost_01: int, cost_10: int, modulus: int) -> int:
    """Return the smallest true total cost, reduced modulo modulus.

    The minimum is taken over the true costs. Raise ValueError if modulus is
    not an integer that is at least 1, or as min_total_cost does.
    """
    if isinstance(modulus, bool) or not isinstance(modulus, int) or modulus < 1:
        raise ValueError("modulus must be an integer that is at least 1")
    return min_total_cost(text, cost_01, cost_10) % modulus

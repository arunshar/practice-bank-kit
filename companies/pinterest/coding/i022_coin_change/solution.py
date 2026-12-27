"""Minimum coins to make an amount (i022)."""

from __future__ import annotations

from typing import Dict, Iterable, List, Mapping, Optional


def _require_int(number: object, minimum: int, name: str) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(number, bool) or not isinstance(number, int) or number < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}: {number!r}")


def _clean(coins: Iterable[int], amount: int) -> List[int]:
    """Validate the input and return the different values in increasing order."""
    _require_int(amount, 0, "amount")
    values = list(coins)
    # Check before set(), because True == 1 would merge with a real 1.
    for value in values:
        _require_int(value, 1, "coin")
    return sorted(set(values))


def _fewest_table(values: List[int], amount: int) -> List[int]:
    """best[t] is the fewest coins that total t, or amount + 1 if unreachable."""
    # Every coin is worth at least 1, so no real answer exceeds amount.
    unreachable = amount + 1
    best = [0] + [unreachable] * amount
    for total in range(1, amount + 1):
        for value in values:
            if value > total:
                break  # values are sorted, so the rest are too large as well
            # The last coin is `value`, and the rest must total total - value.
            candidate = best[total - value] + 1
            if candidate < best[total]:
                best[total] = candidate
    return best


def coin_change(coins: Iterable[int], amount: int) -> int:
    """Return the smallest number of coins that total amount, or -1.

    Each value may be used any number of times. Raise ValueError when amount
    is not an integer >= 0 or a coin is not an integer >= 1.
    """
    values = _clean(coins, amount)
    fewest = _fewest_table(values, amount)[amount]
    return fewest if fewest <= amount else -1


def coins_used(coins: Iterable[int], amount: int) -> Optional[List[int]]:
    """Return a smallest set of coins that totals amount, or None.

    The list goes from the largest value to the smallest. Among several
    smallest sets, return the list that is largest in list order. Raise
    ValueError for the same invalid input as coin_change.
    """
    values = _clean(coins, amount)
    best = _fewest_table(values, amount)
    if best[amount] > amount:
        return None
    used: List[int] = []
    remaining = amount
    while remaining:
        # Take the largest coin that still leaves a smallest set to finish.
        for value in reversed(values):
            if value <= remaining and best[remaining - value] + 1 == best[remaining]:
                used.append(value)
                remaining -= value
                break
    return used


def coin_change_limited(stock: Mapping[int, int], amount: int) -> int:
    """Return the smallest number of coins that total amount, or -1.

    stock maps a coin value to the number of coins available. Raise
    ValueError when amount or a count is not an integer >= 0, or when a value
    is not an integer >= 1.
    """
    _require_int(amount, 0, "amount")
    for value, count in stock.items():
        _require_int(value, 1, "coin")
        _require_int(count, 0, "count")

    unreachable = amount + 1
    best = [0] + [unreachable] * amount
    for value, count in stock.items():
        left = min(count, amount // value)  # More coins would overshoot.
        size = 1
        while left > 0:
            # Bundles of 1, 2, 4, ... and a last remainder can form every
            # count from 0 to the limit, and each bundle is used at most once.
            bundle = min(size, left)
            weight = bundle * value
            # Going down keeps best[total - weight] free of this bundle.
            for total in range(amount, weight - 1, -1):
                best[total] = min(best[total], best[total - weight] + bundle)
            left -= bundle
            size *= 2
    return best[amount] if best[amount] <= amount else -1


def count_ways(coins: Iterable[int], amount: int) -> int:
    """Return how many different sets of coins total amount.

    Each value may be used any number of times, and the order of the coins
    does not matter. Raise ValueError for the same invalid input as
    coin_change.
    """
    values = _clean(coins, amount)
    ways = [1] + [0] * amount
    # The coin loop is outside, so each set is built in one fixed order.
    for value in values:
        for total in range(value, amount + 1):
            ways[total] += ways[total - value]
    return ways[amount]


def coin_change_huge(coins: Iterable[int], amount: int) -> int:
    """Return the same result as coin_change, for a very large amount.

    Raise ValueError for the same invalid input as coin_change.
    """
    values = _clean(coins, amount)
    if not values:
        return 0 if amount == 0 else -1
    largest = values[-1]
    # Some smallest set has at most largest - 1 coins below the largest value,
    # and each is worth at most largest - 1. The rest is paid in largest coins.
    most_from_smaller = (largest - 1) ** 2
    forced = max(0, (amount - most_from_smaller) // largest)
    rest = amount - forced * largest
    fewest = _fewest_table(values, rest)[rest]
    return forced + fewest if fewest <= rest else -1

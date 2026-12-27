"""Fewest bills and coins for an amount (a102)."""

from __future__ import annotations

import re
from typing import Dict, Iterable, List, Mapping, Optional, Union

# The eight allowed values in cents, from the largest to the smallest.
DENOMINATIONS_CENTS = (2000, 1000, 500, 100, 25, 10, 5, 1)

# What make_change returns when the drawer cannot pay the amount exactly.
CANNOT_MAKE_CHANGE = "cannot make change"

# [0-9] is deliberate: \d would also accept digits from other scripts.
_AMOUNT = re.compile(r"([0-9]+)(?:\.([0-9]{1,2}))?")


def parse_cents(amount: str) -> int:
    """Return the amount, a decimal string of dollars, as whole cents.

    Raise ValueError when the text is not digits with an optional point
    followed by one or two digits.
    """
    match = _AMOUNT.fullmatch(amount) if isinstance(amount, str) else None
    if match is None:
        raise ValueError(f"not a valid amount: {amount!r}")
    dollars, fraction = match.groups()
    # "6.3" means 30 cents, so pad on the right.
    return int(dollars) * 100 + int((fraction or "").ljust(2, "0"))


def min_pieces(amount: str) -> int:
    """Return the smallest number of bills and coins that equals the amount.

    Raise ValueError for an invalid amount.
    """
    return sum(pieces_used(amount).values())


def pieces_used(amount: str) -> Dict[int, int]:
    """Return the smallest set of bills and coins as {value in cents: count}.

    Only values that are used appear, from the largest to the smallest.
    Raise ValueError for an invalid amount.
    """
    remaining = parse_cents(amount)
    used: Dict[int, int] = {}
    for value in DENOMINATIONS_CENTS:
        if remaining == 0:  # Follow-up 1: nothing is left to pay.
            break
        count, remaining = divmod(remaining, value)
        if count:
            used[value] = count
    return used


def denominations_examined(amount: str) -> int:
    """Return how many values are looked at before nothing is left to pay.

    Values are looked at from the largest to the smallest, and a value counts
    even when it is too large to use. Raise ValueError for an invalid amount.
    """
    remaining = parse_cents(amount)
    examined = 0
    for value in DENOMINATIONS_CENTS:
        if remaining == 0:
            break
        examined += 1
        remaining %= value
    return examined


def _require_int(number: object, minimum: int, name: str) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(number, bool) or not isinstance(number, int) or number < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}: {number!r}")


def min_pieces_any(cents: int, values: Iterable[int]) -> Optional[int]:
    """Return the smallest number of pieces that equals cents, or None.

    Each value in values may be used any number of times. Raise ValueError
    when cents is not an integer >= 0 or a value is not an integer >= 1.
    """
    _require_int(cents, 0, "cents")
    choices = list(values)
    for value in choices:
        _require_int(value, 1, "value")
    choices = sorted(set(choices))

    unreachable = cents + 1  # More pieces than any real answer can need.
    best = [0] + [unreachable] * cents  # best[t]: fewest pieces that total t
    for total in range(1, cents + 1):
        for value in choices:
            if value > total:
                break
            best[total] = min(best[total], best[total - value] + 1)
    return best[cents] if best[cents] < unreachable else None


def min_pieces_limited(cents: int, drawer: Mapping[int, int]) -> Optional[int]:
    """Return the smallest number of pieces that equals cents, or None.

    drawer maps a value in cents to the number of pieces available. Raise
    ValueError when cents or a count is not an integer >= 0, or when a value
    is not an integer >= 1.
    """
    _require_int(cents, 0, "cents")
    for value, count in drawer.items():
        _require_int(value, 1, "value")
        _require_int(count, 0, "count")

    unreachable = cents + 1
    best: List[int] = [0] + [unreachable] * cents
    for value, count in drawer.items():
        _add_stock(best, value, count)
    return best[cents] if best[cents] < unreachable else None


def _add_stock(best: List[int], value: int, count: int) -> None:
    """Update best in place so that it may also use count pieces of value."""
    cents = len(best) - 1
    left = min(count, cents // value)  # More pieces would overshoot.
    size = 1
    while left > 0:
        # Bundles of 1, 2, 4, ... and a last remainder can form every
        # count from 0 to the limit, and each bundle is used at most once.
        bundle = min(size, left)
        weight = bundle * value
        # Going down keeps best[total - weight] free of this bundle.
        for total in range(cents, weight - 1, -1):
            best[total] = min(best[total], best[total - weight] + bundle)
        left -= bundle
        size *= 2


def make_change(amount: str, drawer: Mapping[int, int]) -> Union[Dict[int, int], str]:
    """Return the pieces that pay the amount from the drawer, or CANNOT_MAKE_CHANGE.

    drawer maps one of the eight values in cents to the number of pieces
    available, and a missing value has none. The result is {value in cents:
    count} with the fewest pieces, largest value first. When two answers have
    equally few pieces, the one with more of the largest differing value wins.
    Raise ValueError for an invalid amount, an unknown value or a count that
    is not an integer >= 0.
    """
    cents = parse_cents(amount)
    for value, count in drawer.items():
        _require_int(value, 1, "value")
        _require_int(count, 0, "count")
        if value not in DENOMINATIONS_CENTS:
            raise ValueError(f"not a bill or coin: {value!r}")
    if sum(value * count for value, count in drawer.items()) < cents:
        return CANNOT_MAKE_CHANGE  # Also avoids a huge table for a huge amount.

    unreachable = cents + 1
    # tables[i][t]: fewest pieces that total t using DENOMINATIONS_CENTS[i:].
    tables = [[0] + [unreachable] * cents]
    for value in reversed(DENOMINATIONS_CENTS):
        table = tables[-1].copy()
        _add_stock(table, value, drawer.get(value, 0))
        tables.append(table)
    tables.reverse()
    if tables[0][cents] == unreachable:
        return CANNOT_MAKE_CHANGE

    used: Dict[int, int] = {}
    remaining = cents
    for i, value in enumerate(DENOMINATIONS_CENTS):
        # Try the most pieces first, which settles ties as documented.
        for count in range(min(drawer.get(value, 0), remaining // value), -1, -1):
            if tables[i + 1][remaining - count * value] + count == tables[i][remaining]:
                break
        if count:
            used[value] = count
            remaining -= count * value
    return used

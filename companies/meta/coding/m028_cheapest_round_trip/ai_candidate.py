"""Cheapest round trip from daily departure and return prices.

The module holds a quadratic baseline, a linear one-pass scan, a cost-only
variant, and a sliding-window variant that limits the length of the stay.
"""

from __future__ import annotations

from collections import deque
from typing import Deque, Optional, Sequence, Tuple

Trip = Tuple[int, int]


def _is_int(value: object) -> bool:
    """Return True for integers, but not for booleans."""
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_prices(departure_prices: Sequence[int], return_prices: Sequence[int]) -> None:
    if len(departure_prices) != len(return_prices):
        raise ValueError("departure_prices and return_prices must have the same length")
    if not all(_is_int(price) for price in departure_prices):
        raise ValueError("departure_prices must contain only integers")
    if not all(_is_int(price) for price in return_prices):
        raise ValueError("return_prices must contain only integers")


def cheapest_round_trip_baseline(
    departure_prices: Sequence[int], return_prices: Sequence[int]
) -> Optional[Trip]:
    """Return the cheapest day pair (i, j) with i < j by trying every pair.

    Ties go to the earliest departure, then to the latest return. Return None
    when there is no valid pair. Time O(n^2), memory O(1).
    """
    _validate_prices(departure_prices, return_prices)
    n = len(departure_prices)
    best: Optional[Tuple[int, int, int]] = None
    for i in range(n - 1):
        for j in range(i + 1, n):
            key = (departure_prices[i] + return_prices[j], i, -j)
            if best is None or key < best:
                best = key
    return None if best is None else (best[1], -best[2])


def cheapest_round_trip(
    departure_prices: Sequence[int], return_prices: Sequence[int]
) -> Optional[Trip]:
    """Return the cheapest day pair (i, j) with i < j in a single pass.

    Ties go to the earliest departure, then to the latest return. Return None
    when there is no valid pair. Time O(n), memory O(1).
    """
    _validate_prices(departure_prices, return_prices)
    best_total: Optional[int] = None
    best_trip: Optional[Trip] = None
    cheapest_day = 0
    for j in range(1, len(return_prices)):
        if departure_prices[j - 1] < departure_prices[cheapest_day]:
            cheapest_day = j - 1
        total = departure_prices[cheapest_day] + return_prices[j]
        if best_total is None or total <= best_total:
            best_total = total
            best_trip = (cheapest_day, j)
    return best_trip


def cheapest_round_trip_cost(
    departure_prices: Sequence[int],
    return_prices: Sequence[int],
    same_day_allowed: bool = False,
) -> Optional[int]:
    """Return the lowest total price, or None when there is no valid trip.

    The return day must be later than the departure day, or equal to it when
    same_day_allowed is true. Time O(n), memory O(1).
    """
    _validate_prices(departure_prices, return_prices)
    offset = 0 if same_day_allowed else 1
    cheapest_departure: Optional[int] = None
    best_total: Optional[int] = None
    for j in range(offset, len(return_prices)):
        price = departure_prices[j - offset]
        if cheapest_departure is None or price < cheapest_departure:
            cheapest_departure = price
        total = cheapest_departure + return_prices[j]
        if best_total is None or total < best_total:
            best_total = total
    return best_total


def cheapest_round_trip_with_stay(
    departure_prices: Sequence[int],
    return_prices: Sequence[int],
    min_stay: int = 1,
    max_stay: Optional[int] = None,
) -> Optional[Trip]:
    """Return the cheapest day pair (i, j) with min_stay <= j - i <= max_stay.

    A max_stay of None means there is no upper limit. Ties go to the earliest
    departure, then to the latest return. Return None when there is no valid
    pair, and raise ValueError for invalid limits. Time O(n), memory O(n).
    """
    _validate_prices(departure_prices, return_prices)
    if not _is_int(min_stay) or min_stay < 0:
        raise ValueError("min_stay must be a non-negative integer")
    if max_stay and (not _is_int(max_stay) or max_stay < min_stay):
        raise ValueError("max_stay must be None or an integer >= min_stay")

    window: Deque[int] = deque()
    best: Optional[Tuple[int, int, int]] = None
    for j in range(min_stay, len(return_prices)):
        entering = j - min_stay
        while window and departure_prices[window[-1]] > departure_prices[entering]:
            window.pop()
        window.append(entering)
        while max_stay is not None and window and window[0] <= j - max_stay:
            window.popleft()
        if not window:
            continue
        i = window[0]
        key = (departure_prices[i] + return_prices[j], i, -j)
        if best is None or key < best:
            best = key
    return None if best is None else (best[1], -best[2])

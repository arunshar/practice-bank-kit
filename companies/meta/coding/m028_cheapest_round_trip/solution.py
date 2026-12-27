"""Reference solution for m028: cheapest round trip."""

from __future__ import annotations

from collections import deque
from typing import Deque, Optional, Sequence, Tuple

Trip = Tuple[int, int]


def _is_plain_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_prices(departure_prices: Sequence[int], return_prices: Sequence[int]) -> None:
    if len(departure_prices) != len(return_prices):
        raise ValueError("the two price lists must have the same length")
    for prices in (departure_prices, return_prices):
        for price in prices:
            if not _is_plain_int(price):
                raise ValueError("every price must be an integer")


def cheapest_round_trip_baseline(
    departure_prices: Sequence[int], return_prices: Sequence[int]
) -> Optional[Trip]:
    """Return the day pair (i, j), i < j, with the lowest total price.

    Ties go to the earliest i, and then to the latest j for that i.
    Return None when no pair exists. Raise ValueError for lists of different
    lengths or a price that is not an integer.
    """
    _check_prices(departure_prices, return_prices)
    n = len(departure_prices)
    best_total: Optional[int] = None
    best_trip: Optional[Trip] = None
    for i in range(n):
        for j in range(i + 1, n):
            total = departure_prices[i] + return_prices[j]
            # i only grows, so an equal total may replace the best trip only
            # when it has the same departure day and therefore a later return.
            if (
                best_total is None
                or total < best_total
                or (total == best_total and best_trip is not None and i == best_trip[0])
            ):
                best_total = total
                best_trip = (i, j)
    return best_trip


def cheapest_round_trip(
    departure_prices: Sequence[int], return_prices: Sequence[int]
) -> Optional[Trip]:
    """Return the day pair (i, j), i < j, with the lowest total price.

    Ties go to the earliest i, and then to the latest j for that i.
    Return None when no pair exists. Raise ValueError for lists of different
    lengths or a price that is not an integer.
    """
    _check_prices(departure_prices, return_prices)
    n = len(departure_prices)
    if n < 2:
        return None

    cheapest_day = 0  # earliest day with the lowest departure price before day j
    best_trip = (0, 1)
    best_total = departure_prices[0] + return_prices[1]
    for j in range(2, n):
        # Day j - 1 has just become a legal departure day for return day j.
        # The strict comparison keeps the earlier day when prices are equal.
        if departure_prices[j - 1] < departure_prices[cheapest_day]:
            cheapest_day = j - 1
        total = departure_prices[cheapest_day] + return_prices[j]
        # cheapest_day never moves back. On an equal total, the same departure
        # gives a later return, and a different departure is a later one.
        if total < best_total or (total == best_total and cheapest_day == best_trip[0]):
            best_total = total
            best_trip = (cheapest_day, j)
    return best_trip


def cheapest_round_trip_cost(
    departure_prices: Sequence[int],
    return_prices: Sequence[int],
    same_day_allowed: bool = False,
) -> Optional[int]:
    """Return the lowest total price of a round trip.

    The return day must be later than the departure day. It may also equal the
    departure day when same_day_allowed is true. Return None when no trip
    exists. Raise ValueError for lists of different lengths or a price that is
    not an integer.
    """
    _check_prices(departure_prices, return_prices)
    cheapest_departure: Optional[int] = None
    best_total: Optional[int] = None
    for departure, homeward in zip(departure_prices, return_prices):
        if same_day_allowed and (cheapest_departure is None or departure < cheapest_departure):
            cheapest_departure = departure
        if cheapest_departure is not None:
            total = cheapest_departure + homeward
            if best_total is None or total < best_total:
                best_total = total
        # Without same-day trips, today's departure counts from tomorrow on.
        if cheapest_departure is None or departure < cheapest_departure:
            cheapest_departure = departure
    return best_total


def cheapest_round_trip_with_stay(
    departure_prices: Sequence[int],
    return_prices: Sequence[int],
    min_stay: int = 1,
    max_stay: Optional[int] = None,
) -> Optional[Trip]:
    """Return the cheapest day pair (i, j) with min_stay <= j - i <= max_stay.

    A max_stay of None means no upper limit. Ties go to the earliest i, and
    then to the latest j for that i. Return None when no pair is allowed.
    Raise ValueError for lists of different lengths, a price that is not an
    integer, a min_stay that is not an integer of 0 or more, or a max_stay that
    is neither None nor an integer of at least min_stay.
    """
    _check_prices(departure_prices, return_prices)
    if not _is_plain_int(min_stay) or min_stay < 0:
        raise ValueError("min_stay must be an integer of 0 or more")
    if max_stay is not None and (not _is_plain_int(max_stay) or max_stay < min_stay):
        raise ValueError("max_stay must be None or an integer of at least min_stay")

    # Legal departure days that can still win, by rising day and never-falling
    # price. The front is the earliest cheapest departure for the current j.
    candidates: Deque[int] = deque()
    best_key: Optional[Tuple[int, int, int]] = None
    for j in range(min_stay, len(return_prices)):
        entering = j - min_stay
        # An equal price stays in the queue, because the earlier day wins ties.
        while candidates and departure_prices[candidates[-1]] > departure_prices[entering]:
            candidates.pop()
        candidates.append(entering)
        if max_stay is not None and candidates[0] < j - max_stay:
            # One day enters per step, so at most one day expires per step.
            candidates.popleft()
        i = candidates[0]
        key = (departure_prices[i] + return_prices[j], i, -j)
        if best_key is None or key < best_key:
            best_key = key
    if best_key is None:
        return None
    return best_key[1], -best_key[2]

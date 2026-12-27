"""Reference solution for u038: cheapest round trip with a minimum stay."""

from __future__ import annotations

from collections import deque
from typing import Deque, List, Optional, Sequence, Tuple

Trip = Tuple[int, int]

_ASCII_DIGITS = frozenset("0123456789")


def _is_plain_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_prices(outbound: Sequence[int], inbound: Sequence[int]) -> None:
    if len(outbound) != len(inbound):
        raise ValueError("the two price lists must have the same length")
    for prices in (outbound, inbound):
        for price in prices:
            if not _is_plain_int(price) or price < 1:
                raise ValueError("every price must be an integer of 1 or more")


def _check_gap(gap: int) -> None:
    # A gap of 0 or less would allow a same-day return, or a return before the
    # departure, and inbound[i + gap] could then read from the end of the list.
    if not _is_plain_int(gap) or gap < 1:
        raise ValueError("gap must be an integer of 1 or more")


def cheapest_round_trip_baseline(
    outbound: Sequence[int], inbound: Sequence[int], gap: int = 1
) -> int:
    """Return the lowest outbound[i] + inbound[j] over all days with j >= i + gap.

    Return -1 when no pair of days qualifies. Raise ValueError for lists of
    different lengths, a price that is not an integer of 1 or more, or a gap
    that is not an integer of 1 or more.
    """
    _check_prices(outbound, inbound)
    _check_gap(gap)
    n = len(outbound)
    best: Optional[int] = None
    for i in range(n):
        for j in range(i + gap, n):
            total = outbound[i] + inbound[j]
            if best is None or total < best:
                best = total
    return -1 if best is None else best


def cheapest_round_trip(
    outbound: Sequence[int], inbound: Sequence[int], gap: int = 1
) -> int:
    """Return the lowest outbound[i] + inbound[j] over all days with j >= i + gap.

    Return -1 when no pair of days qualifies. Raise ValueError for lists of
    different lengths, a price that is not an integer of 1 or more, or a gap
    that is not an integer of 1 or more.
    """
    _check_prices(outbound, inbound)
    _check_gap(gap)
    n = len(outbound)
    if gap >= n:
        return -1

    # Start with the last departure day that still has a legal return day.
    last_departure = n - gap - 1
    cheapest_return = inbound[n - 1]
    best = outbound[last_departure] + cheapest_return
    for i in range(last_departure - 1, -1, -1):
        # Moving the departure one day earlier makes one more return day legal.
        cheapest_return = min(cheapest_return, inbound[i + gap])
        best = min(best, outbound[i] + cheapest_return)
    return best


def solve_text(text: str) -> str:
    """Read "n gap", then n outbound prices, then n inbound prices, and return
    the lowest total as text.

    Numbers are separated by any whitespace. Return "-1" when no pair of days
    qualifies. Raise ValueError for a token that is not made of the digits 0 to
    9, for a wrong number of prices, and for any price or gap below 1.
    """
    numbers: List[int] = []
    for token in text.split():
        if not _ASCII_DIGITS.issuperset(token):
            raise ValueError(f"not a whole number: {token!r}")
        numbers.append(int(token))
    if len(numbers) < 2:
        raise ValueError("the first line must hold n and gap")
    n, gap = numbers[0], numbers[1]
    prices = numbers[2:]
    if len(prices) != 2 * n:
        raise ValueError("the input must hold n outbound and n inbound prices")
    return str(cheapest_round_trip(prices[:n], prices[n:], gap))


def cheapest_trip_days(
    outbound: Sequence[int],
    inbound: Sequence[int],
    min_stay: int = 1,
    max_stay: Optional[int] = None,
) -> Optional[Trip]:
    """Return the cheapest day pair (i, j) with min_stay <= j - i <= max_stay.

    A max_stay of None means no upper limit. Ties go to the earliest i, and
    then to the latest j for that i. Return None when no pair is allowed.
    Raise ValueError for lists of different lengths, a price that is not an
    integer of 1 or more, a min_stay that is not an integer of 1 or more, or a
    max_stay that is neither None nor an integer of at least min_stay.
    """
    _check_prices(outbound, inbound)
    if not _is_plain_int(min_stay) or min_stay < 1:
        raise ValueError("min_stay must be an integer of 1 or more")
    if max_stay is not None and (not _is_plain_int(max_stay) or max_stay < min_stay):
        raise ValueError("max_stay must be None or an integer of at least min_stay")

    # Legal departure days that can still win, by rising day and never-falling
    # price. The front is the earliest cheapest departure for the current j.
    candidates: Deque[int] = deque()
    best_key: Optional[Tuple[int, int, int]] = None
    for j in range(min_stay, len(inbound)):
        entering = j - min_stay
        # An equal price stays in the queue, because the earlier day wins ties.
        while candidates and outbound[candidates[-1]] > outbound[entering]:
            candidates.pop()
        candidates.append(entering)
        if max_stay is not None and candidates[0] < j - max_stay:
            # One day enters per step, so at most one day expires per step.
            candidates.popleft()
        i = candidates[0]
        key = (outbound[i] + inbound[j], i, -j)
        if best_key is None or key < best_key:
            best_key = key
    if best_key is None:
        return None
    return best_key[1], -best_key[2]

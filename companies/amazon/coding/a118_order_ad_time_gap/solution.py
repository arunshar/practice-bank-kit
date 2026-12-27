"""a118: smallest time gap between a user's orders and ad events."""

from bisect import bisect_left
from collections.abc import Hashable, Mapping, Sequence

ORDER = "order"
AD = "ad"


def _check_time(value: object) -> None:
    """Raise ValueError unless value is a plain integer."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"time must be an integer, got {value!r}")


def _check_stream(times: Sequence[int], name: str) -> None:
    """Raise ValueError unless times holds integers that never decrease."""
    for index, value in enumerate(times):
        _check_time(value)
        if index > 0 and value < times[index - 1]:
            raise ValueError(f"{name} must be sorted by time")


def min_time_gap(orders: Sequence[int], ads: Sequence[int]) -> int | None:
    """Return the smallest absolute difference between an order and an ad.

    Return None when either stream is empty. Raise ValueError when a stream
    is not sorted or holds a value that is not an integer.
    """
    pair = closest_pair(orders, ads)
    return None if pair is None else abs(pair[0] - pair[1])


def min_gap_per_user(
    orders_by_user: Mapping[Hashable, Sequence[int]],
    ads_by_user: Mapping[Hashable, Sequence[int]],
) -> dict[Hashable, int | None]:
    """Return each user's smallest order-to-ad gap.

    The result holds every user found in either mapping. A user with no
    orders or no ads maps to None. Raise ValueError for a bad stream.
    """
    users = list(orders_by_user)
    users += [user for user in ads_by_user if user not in orders_by_user]
    return {
        user: min_time_gap(orders_by_user.get(user, ()), ads_by_user.get(user, ()))
        for user in users
    }


def closest_pair(
    orders: Sequence[int], ads: Sequence[int]
) -> tuple[int, int] | None:
    """Return the (order_time, ad_time) pair with the smallest gap.

    Ties go to the earliest order, then the earliest ad. Return None when
    either stream is empty. Raise ValueError when a stream is not sorted or
    holds a value that is not an integer.
    """
    _check_stream(orders, "orders")
    _check_stream(ads, "ads")

    best_pair: tuple[int, int] | None = None
    best_gap: int | None = None
    i = j = 0
    while i < len(orders) and j < len(ads):
        order_time, ad_time = orders[i], ads[j]
        gap = abs(order_time - ad_time)
        # The strict comparison keeps the first pair among ties.
        if best_gap is None or gap < best_gap:
            best_gap, best_pair = gap, (order_time, ad_time)
            if gap == 0:
                break  # No gap can be smaller than zero.
        # The earlier event cannot do better with any later partner.
        if order_time < ad_time:
            i += 1
        else:
            j += 1
    return best_pair


def min_gap_after_ad(orders: Sequence[int], ads: Sequence[int]) -> int | None:
    """Return the smallest order_time - ad_time with ad_time <= order_time.

    Return None when no ad is at or before any order. Raise ValueError when
    a stream is not sorted or holds a value that is not an integer.
    """
    _check_stream(orders, "orders")
    _check_stream(ads, "ads")

    best: int | None = None
    j = 0  # Number of ads at or before the current order.
    for order_time in orders:
        while j < len(ads) and ads[j] <= order_time:
            j += 1
        if j > 0:
            gap = order_time - ads[j - 1]
            if best is None or gap < best:
                best = gap
    return best


def min_time_gap_uneven(
    first: Sequence[int], second: Sequence[int]
) -> int | None:
    """Return the same result as min_time_gap for two sorted streams.

    This version is for streams of very different lengths, in either
    argument order. It trusts that both streams are sorted integers.
    """
    short, long = (first, second) if len(first) <= len(second) else (second, first)
    best: int | None = None
    position = 0  # Earlier values of long are all before the current time.
    for time in short:
        position = bisect_left(long, time, position)
        # Only the neighbors on each side of the insertion point can win.
        for neighbor in (position - 1, position):
            if 0 <= neighbor < len(long):
                gap = abs(long[neighbor] - time)
                if best is None or gap < best:
                    best = gap
    return best


class GapTracker:
    """Report each user's smallest order-to-ad gap while events arrive."""

    def __init__(self) -> None:
        """Start with no recorded events."""
        self._now: int | None = None
        self._latest: dict[tuple[Hashable, str], int] = {}
        self._best: dict[Hashable, int] = {}

    def record(self, user: Hashable, kind: str, timestamp: int) -> None:
        """Add one event, where kind is ORDER or AD.

        Raise ValueError, and change nothing, when kind is unknown, when
        timestamp is not an integer, or when timestamp is smaller than the
        timestamp of the previous event of any user.
        """
        if kind not in (ORDER, AD):
            raise ValueError(f"unknown event kind: {kind!r}")
        _check_time(timestamp)
        if self._now is not None and timestamp < self._now:
            raise ValueError("events must arrive in time order")

        partner = self._latest.get((user, AD if kind == ORDER else ORDER))
        self._now = timestamp
        self._latest[(user, kind)] = timestamp
        if partner is not None:
            gap = timestamp - partner
            if user not in self._best or gap < self._best[user]:
                self._best[user] = gap

    def gap(self, user: Hashable) -> int | None:
        """Return the user's smallest gap so far, or None without a pair."""
        return self._best.get(user)

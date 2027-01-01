"""u104: best profit from one stock purchase and sale, with common variants."""

from __future__ import annotations

from itertools import islice
from typing import Iterable, Optional, Sequence


def _check_price(price: int) -> None:
    """Raise ValueError unless price is a non-negative integer."""
    if isinstance(price, bool) or not isinstance(price, int):
        raise ValueError("every price must be an integer")
    if price < 0:
        raise ValueError("every price must be non-negative")


def _check_prices(prices: Sequence[int]) -> None:
    for price in prices:
        _check_price(price)


def max_profit(prices: Sequence[int]) -> int:
    """Return the largest profit from one buy and one strictly later sell.

    Return 0 when no trade makes money or there are fewer than two days.
    Raise ValueError for a price that is negative or not an integer.
    """
    _check_prices(prices)
    if not prices:
        return 0
    lowest = prices[0]  # Lowest price on the days before the current one.
    best = 0
    for price in islice(prices, 1, None):
        # First try to sell today, then let today be a buy day for later.
        best = max(best, price - lowest)
        lowest = min(lowest, price)
    return best


def max_profit_from_changes(changes: Sequence[int]) -> int:
    """Return the same profit as max_profit when only the daily changes are known.

    changes[d] is the price on day d + 1 minus the price on day d. Return 0 when
    no trade makes money. Raise ValueError for a change that is not an integer.
    """
    best = ending_here = 0
    for change in changes:
        if isinstance(change, bool) or not isinstance(change, int):
            raise ValueError("every change must be an integer")
        # Best trade that sells after this change, or 0 for a fresh start.
        ending_here = max(0, ending_here + change)
        best = max(best, ending_here)
    return best


def best_trade_days(prices: Sequence[int]) -> Optional[tuple[int, int]]:
    """Return (buy_day, sell_day) of a most profitable trade, or None.

    Days count from 0. Return None when no trade makes money. On a tie,
    return the earliest sell day, and then the earliest buy day.
    Raise ValueError for a price that is negative or not an integer.
    """
    _check_prices(prices)
    best = 0
    answer: Optional[tuple[int, int]] = None
    lowest_day = 0
    for day, price in enumerate(prices):
        gain = price - prices[lowest_day]
        if gain > best:  # Strict, so the earliest sell day wins a tie.
            best = gain
            answer = (lowest_day, day)
        if price < prices[lowest_day]:  # Strict, so the earliest buy day wins.
            lowest_day = day
    return answer


def max_profit_must_trade(prices: Sequence[int]) -> int:
    """Return the largest result of exactly one trade, which may be negative.

    The sell day must be strictly later than the buy day.
    Raise ValueError for fewer than two days, or for a price that is
    negative or not an integer.
    """
    _check_prices(prices)
    if len(prices) < 2:
        raise ValueError("a trade needs at least two days")
    lowest = prices[0]
    best = prices[1] - prices[0]  # A real trade, so a loss can be the answer.
    for price in islice(prices, 1, None):
        # The order matters here: a same-day trade would wrongly give 0.
        best = max(best, price - lowest)
        lowest = min(lowest, price)
    return best


class ProfitTracker:
    """Report the best one-trade profit while prices arrive one at a time."""

    def __init__(self) -> None:
        """Start with no prices."""
        self._lowest: Optional[int] = None
        self._best = 0

    def add(self, price: int) -> int:
        """Record the next day's price and return the best profit so far.

        Return 0 while no trade makes money. Raise ValueError for a price
        that is negative or not an integer, and ignore that price.
        """
        _check_price(price)
        if self._lowest is None:
            self._lowest = price
        self._best = max(self._best, price - self._lowest)
        self._lowest = min(self._lowest, price)
        return self._best


# The summary of a non-empty run of days: (lowest, highest, best profit).
_Summary = tuple[int, int, int]


def _summarize(prices: Sequence[int]) -> Optional[_Summary]:
    """Summarize one piece without looking at any other piece."""
    if not prices:
        return None
    return min(prices), max(prices), max_profit(prices)


def _merge(left: Optional[_Summary], right: Optional[_Summary]) -> Optional[_Summary]:
    """Combine the summaries of two neighboring runs, left one first."""
    if left is None:
        return right
    if right is None:
        return left
    # The best trade is inside one side, or it buys left and sells right.
    crossing = right[1] - left[0]
    return (
        min(left[0], right[0]),
        max(left[1], right[1]),
        max(left[2], right[2], crossing),
    )


def max_profit_chunked(chunks: Iterable[Sequence[int]]) -> int:
    """Return the best one-trade profit over consecutive pieces of a history.

    The pieces are in time order and may be empty. The buy day and the sell
    day may be in different pieces. Return 0 when no trade makes money.
    Raise ValueError for a price that is negative or not an integer.
    """
    total: Optional[_Summary] = None
    for chunk in chunks:
        _check_prices(chunk)
        total = _merge(total, _summarize(chunk))
    return 0 if total is None else total[2]


def max_profit_unlimited(prices: Sequence[int]) -> int:
    """Return the largest total profit from any number of trades.

    At most one share is held at a time. Return 0 when no trade makes money.
    Raise ValueError for a price that is negative or not an integer.
    """
    _check_prices(prices)
    # Any trade is a sum of daily changes, so keep every daily gain.
    return sum(max(0, prices[d] - prices[d - 1]) for d in range(1, len(prices)))


def max_profit_k_trades(prices: Sequence[int], k: int) -> int:
    """Return the largest total profit from at most k trades.

    At most one share is held at a time. Return 0 when no trade makes money
    or k is 0. Raise ValueError when k is negative or not an integer, or for
    a price that is negative or not an integer.
    """
    _check_prices(prices)
    if isinstance(k, bool) or not isinstance(k, int):
        raise ValueError("k must be an integer")
    if k < 0:
        raise ValueError("k must be non-negative")
    if k == 0 or len(prices) < 2:
        return 0
    if k >= len(prices) // 2:
        # n days hold at most n // 2 useful trades, so k is no limit.
        return max_profit_unlimited(prices)

    # done[j]: best cash with at most j trades and no share in hand.
    # holding[j]: best cash while holding the share of trade j.
    done = [0] * (k + 1)
    holding = [-prices[0]] * (k + 1)  # Entry 0 is never used.
    for price in islice(prices, 1, None):
        for j in range(1, k + 1):
            done[j] = max(done[j], holding[j] + price)
            holding[j] = max(holding[j], done[j - 1] - price)
    return done[k]

"""Best profit from buying and selling one stock, with three variants."""

from typing import List, Optional, Sequence, Tuple


def max_profit(prices: Sequence[int]) -> int:
    """Return the largest profit from at most one buy and one later sell.

    Return 0 when no pair of days gives a positive profit.
    """
    best = 0
    lowest = None  # Cheapest price on any earlier day.
    for price in prices:
        if lowest is None or price < lowest:
            # A new low cannot also be a profitable sell day.
            lowest = price
        elif price - lowest > best:
            best = price - lowest
    return best


def best_trade_days(prices: Sequence[int]) -> Optional[Tuple[int, int]]:
    """Return (buy_day, sell_day) for the largest profit from one trade.

    Days are 0-based indices. When several pairs tie, return the pair with the
    earliest sell day, and then the earliest buy day. Return None when no pair
    gives a positive profit.
    """
    best = 0
    days: Optional[Tuple[int, int]] = None
    low_day = 0
    for day, price in enumerate(prices):
        if price < prices[low_day]:  # Strict, so the earliest low day stays.
            low_day = day
        elif price - prices[low_day] > best:  # Strict, so the first best stays.
            best = price - prices[low_day]
            days = (low_day, day)
    return days


def max_profit_unlimited(prices: Sequence[int]) -> int:
    """Return the largest total profit from any number of trades.

    At most one share is held at a time. Return 0 when no trade makes money.
    """
    total = 0
    for day in range(1, len(prices)):
        change = prices[day] - prices[day - 1]
        if change > 0:
            total += change
    return total


def max_profit_at_most_k(prices: Sequence[int], k: int) -> int:
    """Return the largest total profit from at most k trades.

    One trade is one buy and one later sell, and at most one share is held at
    a time. Return 0 when no trade makes money. Raise ValueError when k is
    negative.
    """
    if k < 0:
        raise ValueError("k must be zero or positive")
    if k == 0 or len(prices) < 2:
        return 0
    # The rising runs are disjoint and each needs two days, so there are at
    # most n // 2 of them. A larger k adds nothing.
    if k >= len(prices) // 2:
        return max_profit_unlimited(prices)

    # cash[t]: best balance with no share, using at most t trades so far.
    # hold[t]: best balance with one share, where the open trade is number t.
    # hold[0] is a placeholder that is never read.
    cash: List[int] = [0] * (k + 1)
    hold: List[int] = [-prices[0]] * (k + 1)
    for price in prices[1:]:
        for t in range(1, k + 1):
            hold[t] = max(hold[t], cash[t - 1] - price)
            cash[t] = max(cash[t], hold[t] + price)
    return cash[k]

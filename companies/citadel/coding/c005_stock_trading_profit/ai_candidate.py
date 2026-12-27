"""Maximum profit from trading one stock, from a single trade to fees and cooldowns.

The table-based functions track the best cash position while holding a share
and while not holding one, and update both once per day.
"""
from __future__ import annotations

import heapq
from typing import Optional, Sequence


def _validate_prices(prices: Sequence[int]) -> None:
    for day, price in enumerate(prices):
        if isinstance(price, bool) or not isinstance(price, int):
            raise ValueError(f"prices[{day}] must be an integer, got {price!r}")


def _validate_count(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if value < 0:
        raise ValueError(f"{name} must not be negative, got {value}")


def max_profit_one_trade(prices: Sequence[int]) -> int:
    """Return the best profit from at most one trade in O(n) time and O(1) space."""
    _validate_prices(prices)
    if len(prices) < 2:
        return 0
    lowest = prices[0]
    best = 0
    for price in prices[1:]:
        best = max(best, price - lowest)
        lowest = min(lowest, price)
    return best


def max_profit_any_trades(prices: Sequence[int]) -> int:
    """Return the best total profit from any number of trades in O(n) time.

    Every daily rise can be captured, so the answer is the sum of the rises.
    """
    _validate_prices(prices)
    return sum(
        max(0, prices[day] - prices[day - 1]) for day in range(1, len(prices))
    )


def max_profit_at_most_k(prices: Sequence[int], k: int) -> int:
    """Return the best total profit from at most k trades.

    Runs in O(n * k) time and O(k) space. When k is large enough that the limit
    cannot matter, the O(n) unlimited solution is used.
    """
    _validate_prices(prices)
    _validate_count("k", k)
    n = len(prices)
    if n < 2 or k == 0:
        return 0
    if k >= (n - 1) // 2:
        return max_profit_any_trades(prices)

    cash = [0] * (k + 1)
    hold = [-prices[0]] * (k + 1)
    for price in prices[1:]:
        for t in range(k, 0, -1):
            cash[t] = max(cash[t], hold[t] + price)
            hold[t] = max(hold[t], cash[t - 1] - price)
    return cash[k]


def max_profit_at_most_k_large(prices: Sequence[int], k: int) -> int:
    """Return the same value as max_profit_at_most_k in O(n log n) time.

    Valley and peak pairs are merged on a stack into independent gains, and the
    k largest gains are added up.
    """
    _validate_prices(prices)
    _validate_count("k", k)
    n = len(prices)
    gains: list[int] = []
    stack: list[tuple[int, int]] = []
    i = 0
    while i < n:
        while i + 1 < n and prices[i + 1] <= prices[i]:
            i += 1
        valley = prices[i]
        while i + 1 < n and prices[i + 1] >= prices[i]:
            i += 1
        peak = prices[i]
        i += 1
        if peak == valley:
            break
        while stack and stack[-1][0] >= valley:
            low, high = stack.pop()
            gains.append(high - low)
        while stack and stack[-1][1] <= peak:
            low, high = stack.pop()
            gains.append(high - valley)
            valley = low
        stack.append((valley, peak))
    gains.extend(high - low for low, high in stack)
    return sum(heapq.nlargest(k, gains))


def max_profit_with_rules(
    prices: Sequence[int],
    max_trades: Optional[int] = None,
    fee: int = 0,
    cooldown: bool = False,
) -> int:
    """Return the best total profit with an optional limit, fee and cooldown.

    The fee is paid once per completed trade, at the sale. With the cooldown,
    no purchase is allowed on the day after a sale. max_trades=None means that
    the number of trades is unlimited.
    """
    _validate_prices(prices)
    _validate_count("fee", fee)
    if max_trades is not None:
        _validate_count("max_trades", max_trades)
    n = len(prices)
    if n < 2 or max_trades == 0:
        return 0

    if max_trades is None or max_trades >= n // 2:
        prev_cash = 0
        cash = 0
        hold = -prices[0]
        for price in prices[1:]:
            prev_cash = cash
            cash = max(cash, hold + price - fee)
            hold = max(hold, (prev_cash if cooldown else cash) - price)
        return cash

    prev_row = [0] * (max_trades + 1)
    cash_row = [0] * (max_trades + 1)
    hold_row = [-10**9] * (max_trades + 1)
    for price in prices:
        for t in range(max_trades, 0, -1):
            available = prev_row[t - 1] if cooldown else cash_row[t - 1]
            sold = hold_row[t] + price - fee
            hold_row[t] = max(hold_row[t], available - price)
            prev_row[t] = cash_row[t]
            cash_row[t] = max(cash_row[t], sold)
    return cash_row[max_trades]

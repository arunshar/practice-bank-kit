"""c005: best profit from buying and selling one stock, in rising levels."""
from __future__ import annotations

from typing import Optional, Sequence


def _check_prices(prices: Sequence[int]) -> None:
    for day, price in enumerate(prices):
        # bool is a subclass of int, so it needs its own test.
        if isinstance(price, bool) or not isinstance(price, int):
            raise ValueError(f"price on day {day} must be an integer, got {price!r}")


def _check_nonnegative(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be an integer of at least 0, got {value!r}")


def max_profit_one_trade(prices: Sequence[int]) -> int:
    """Return the best profit from at most one purchase and one later sale.

    Return 0 when no trade makes money. Raise ValueError when a price is not
    an integer.
    """
    _check_prices(prices)
    if not prices:
        return 0
    lowest = prices[0]
    best = 0
    for price in prices:
        best = max(best, price - lowest)  # the best sale that happens today
        lowest = min(lowest, price)
    return best


def max_profit_any_trades(prices: Sequence[int]) -> int:
    """Return the best total profit from any number of trades.

    At most one share is held at a time. Return 0 when no trade makes money.
    Raise ValueError when a price is not an integer.
    """
    _check_prices(prices)
    if not prices:
        return 0
    free = 0             # best cash while holding nothing
    hold = -prices[0]    # best cash while holding one share
    for price in prices[1:]:
        # The right-hand side reads yesterday's values for both states.
        free, hold = max(free, hold + price), max(hold, free - price)
    return free


def max_profit_at_most_k(prices: Sequence[int], k: int) -> int:
    """Return the best total profit from at most k completed trades.

    At most one share is held at a time. k may be larger than the number of
    days. Raise ValueError when k is negative or not an integer, or when a
    price is not an integer.
    """
    _check_prices(prices)
    _check_nonnegative("k", k)
    if k >= len(prices) // 2:
        return max_profit_any_trades(prices)  # the limit cannot bind
    # From here n >= 2. Row j means "at most j trades started so far".
    free = [0] * (k + 1)             # no share in hand
    hold = [-prices[0]] * (k + 1)    # one share in hand; hold[0] is never read
    for price in prices[1:]:
        # j runs downward, so free[j - 1] still belongs to yesterday.
        for j in range(k, 0, -1):
            free[j] = max(free[j], hold[j] + price)
            hold[j] = max(hold[j], free[j - 1] - price)
    return free[k]


def max_profit_at_most_k_large(prices: Sequence[int], k: int) -> int:
    """Return the same value as max_profit_at_most_k.

    This version must stay quick when the list and k are both large. Raise
    ValueError for the same bad inputs.
    """
    _check_prices(prices)
    _check_nonnegative("k", k)
    gains: list[int] = []                # independent gains, one trade each
    open_pairs: list[tuple[int, int]] = []  # (low, high), nested inside each other
    n = len(prices)
    day = 0
    while day < n:
        while day + 1 < n and prices[day + 1] <= prices[day]:
            day += 1
        low = prices[day]
        while day + 1 < n and prices[day + 1] >= prices[day]:
            day += 1
        high = prices[day]
        day += 1
        if high == low:
            break  # the list ended on a fall or a flat stretch
        # An earlier pair with a low at least this high cannot use a later peak
        # better than the current pair can, so its gain is final.
        while open_pairs and open_pairs[-1][0] >= low:
            old_low, old_high = open_pairs.pop()
            gains.append(old_high - old_low)
        # Otherwise join the pairs: one trade spans both, and a second trade
        # is worth exactly the dip between them.
        while open_pairs and open_pairs[-1][1] <= high:
            old_low, old_high = open_pairs.pop()
            gains.append(old_high - low)
            low = old_low
        open_pairs.append((low, high))
    gains.extend(high - low for low, high in open_pairs)
    gains.sort(reverse=True)
    return sum(gains[:k])


def max_profit_with_rules(
    prices: Sequence[int],
    max_trades: Optional[int] = None,
    fee: int = 0,
    cooldown: bool = False,
) -> int:
    """Return the best total profit under a trade limit, a fee and a cooldown.

    max_trades is the largest number of completed trades, and None means no
    limit. fee is charged once per completed trade. When cooldown is true, a
    sale on day i allows the next purchase on day i + 2 at the earliest.
    At most one share is held at a time. Raise ValueError when max_trades or
    fee is negative or not an integer, or when a price is not an integer.
    """
    _check_prices(prices)
    _check_nonnegative("fee", fee)
    if max_trades is not None:
        _check_nonnegative("max_trades", max_trades)
    if not prices:
        return 0

    if max_trades is None or max_trades >= len(prices) // 2:
        free_before = 0       # best cash without a share, two days ago
        free = 0              # best cash without a share, yesterday
        hold = -prices[0]     # best cash with a share, yesterday
        for price in prices[1:]:
            cash_to_buy = free_before if cooldown else free
            free_before, free, hold = (
                free,
                max(free, hold + price - fee),
                max(hold, cash_to_buy - price),
            )
        return free

    # The same machine with one row per number of trades started.
    rows = max_trades + 1
    free_before_by = [0] * rows
    free_by = [0] * rows
    hold_by = [-prices[0]] * rows
    for price in prices[1:]:
        for j in range(max_trades, 0, -1):
            cash_to_buy = free_before_by[j - 1] if cooldown else free_by[j - 1]
            sold = hold_by[j] + price - fee
            hold_by[j] = max(hold_by[j], cash_to_buy - price)
            free_before_by[j] = free_by[j]
            free_by[j] = max(free_by[j], sold)
    return free_by[max_trades]

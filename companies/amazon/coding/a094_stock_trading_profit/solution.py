"""Largest profit from buying and selling one share at a time."""

from itertools import islice
from typing import Optional, Sequence


def _check_amount(value: int, name: str) -> None:
    """Raise ValueError unless value is an integer that is at least 0."""
    # type() is used because isinstance(True, int) is true.
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be an integer that is at least 0")


def _check_prices(prices: Sequence[int]) -> None:
    for price in prices:
        _check_amount(price, "each price")


def max_profit_single(prices: Sequence[int]) -> int:
    """Return the largest profit from at most one transaction.

    A transaction buys one share and sells it on a later day. Return 0 when no
    transaction makes money. Raise ValueError for a price that is negative or
    not an integer.
    """
    _check_prices(prices)
    if not prices:
        return 0
    lowest = prices[0]  # cheapest day seen so far
    best = 0
    for price in prices:
        best = max(best, price - lowest)  # sell today
        lowest = min(lowest, price)
    return best


def max_profit_unlimited(prices: Sequence[int]) -> int:
    """Return the largest total profit from any number of transactions.

    At most one share is held at a time. A sale and the next purchase may share
    a day. Return 0 when no transaction makes money. Raise ValueError for a
    price that is negative or not an integer.
    """
    _check_prices(prices)
    total = 0
    for day in range(1, len(prices)):
        total += max(0, prices[day] - prices[day - 1])
    return total


def max_profit(prices: Sequence[int], unlimited: bool) -> int:
    """Return the largest total profit under one of two rules.

    When unlimited is true, any number of transactions is allowed. When it is
    false, at most one transaction is allowed. Raise ValueError for a price
    that is negative or not an integer.
    """
    _check_prices(prices)
    if not prices:
        return 0
    cash = 0  # best balance with no share in hand
    hold = -prices[0]  # best balance with one share in hand
    for price in islice(prices, 1, None):  # a slice would copy the list
        cash = max(cash, hold + price)
        # This is the only difference between the two problems. A single
        # transaction starts from 0, and a later one starts from past profit.
        money_before_buying = cash if unlimited else 0
        hold = max(hold, money_before_buying - price)
    return cash


def max_profit_with_fee(prices: Sequence[int], fee: int) -> int:
    """Return the largest total profit when each transaction is charged fee.

    Any number of transactions is allowed, and the fee is charged once for each
    complete transaction. Return 0 when no transaction makes money. Raise
    ValueError for a price or a fee that is negative or not an integer.
    """
    _check_prices(prices)
    _check_amount(fee, "fee")
    if not prices:
        return 0
    cash = 0
    hold = -prices[0]
    for price in islice(prices, 1, None):  # a slice would copy the list
        cash = max(cash, hold + price - fee)  # the fee is paid at the sale
        hold = max(hold, cash - price)
    return cash


def max_profit_general(
    prices: Sequence[int], max_transactions: Optional[int] = None, fee: int = 0
) -> int:
    """Return the largest total profit with a transaction limit and a fee.

    max_transactions is the largest number of transactions allowed, and None
    means no limit. Each complete transaction costs fee. Return 0 when no
    transaction makes money. Raise ValueError for a price, a fee or a limit
    that is negative or not an integer.
    """
    _check_prices(prices)
    _check_amount(fee, "fee")
    if max_transactions is not None:
        _check_amount(max_transactions, "max_transactions")

    # Some best plan never sells and buys on the same day, so each of its
    # transactions uses two days of its own. A larger limit changes nothing.
    useful = len(prices) // 2
    if max_transactions is None or max_transactions >= useful:
        return max_profit_with_fee(prices, fee)
    if max_transactions == 0:
        return 0

    # cash[j]: best balance with no share after at most j sales.
    # hold[j]: best balance with a share that would be sale number j.
    cash = [0] * (max_transactions + 1)
    hold = [-prices[0]] * (max_transactions + 1)  # hold[0] is not used
    for price in islice(prices, 1, None):  # a slice would copy the list
        for j in range(1, max_transactions + 1):
            cash[j] = max(cash[j], hold[j] + price - fee)
            hold[j] = max(hold[j], cash[j - 1] - price)
    return cash[max_transactions]

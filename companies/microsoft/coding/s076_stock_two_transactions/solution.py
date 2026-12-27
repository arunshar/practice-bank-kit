"""Largest profit from a small number of buy and sell transactions."""

from typing import List, Sequence, Tuple


def _check_prices(prices: Sequence[int]) -> None:
    for price in prices:
        # type() is used because isinstance(True, int) is true.
        if type(price) is not int or price < 0:
            raise ValueError("each price must be an integer that is at least 0")


def max_profit_one(prices: Sequence[int]) -> int:
    """Return the largest profit from at most one transaction.

    A transaction buys one share and sells it on a later day. Return 0 when no
    transaction makes money. Raise ValueError for a price that is negative or
    not an integer.
    """
    _check_prices(prices)
    if not prices:
        return 0
    lowest = prices[0]  # cheapest price seen so far
    best = 0
    for price in prices:
        best = max(best, price - lowest)  # sell today
        lowest = min(lowest, price)
    return best


def max_profit_two(prices: Sequence[int]) -> int:
    """Return the largest total profit from at most two transactions.

    At most one share is held at a time, so the first share is sold before the
    second one is bought. Return 0 when no transaction makes money. Raise
    ValueError for a price that is negative or not an integer.
    """
    _check_prices(prices)
    if not prices:
        return 0
    # Each value is the best balance reachable in that situation so far.
    first_buy = -prices[0]  # holding the first share
    first_sell = 0  # at most one transaction finished
    second_buy = -prices[0]  # holding the share of the last transaction
    second_sell = 0  # at most two transactions finished
    for price in prices:
        first_buy = max(first_buy, -price)
        first_sell = max(first_sell, first_buy + price)
        second_buy = max(second_buy, first_sell - price)
        second_sell = max(second_sell, second_buy + price)
    return second_sell


def max_profit_at_most(prices: Sequence[int], limit: int) -> int:
    """Return the largest total profit from at most limit transactions.

    At most one share is held at a time. The limit may be larger than the
    number of days. Raise ValueError when the limit or a price is negative or
    not an integer.
    """
    _check_prices(prices)
    if type(limit) is not int or limit < 0:
        raise ValueError("limit must be an integer that is at least 0")
    if limit >= len(prices) // 2:
        # The limit cannot matter, so collect every daily rise.
        return sum(
            max(0, prices[day] - prices[day - 1]) for day in range(1, len(prices))
        )
    # sell[j]: best balance with at most j transactions finished.
    # buy[j]: best balance while holding the share of transaction j.
    sell = [0] * (limit + 1)
    buy = [-prices[0]] * (limit + 1)  # buy[0] is not used
    for price in prices:
        for j in range(1, limit + 1):
            buy[j] = max(buy[j], sell[j - 1] - price)
            sell[j] = max(sell[j], buy[j] + price)
    return sell[limit]


def best_two_transactions(
    prices: Sequence[int],
) -> Tuple[int, List[Tuple[int, int]]]:
    """Return the largest profit from at most two transactions, and one plan.

    The plan is a list of (buy_day, sell_day) pairs in time order, with days
    counted from 0. Every listed transaction makes money, and the second buy
    day comes after the first sell day. Any plan that reaches the largest
    profit is acceptable. The plan is empty when the profit is 0. Raise
    ValueError for a price that is negative or not an integer.
    """
    _check_prices(prices)
    if not prices:
        return 0, []
    # Same four situations as max_profit_two. Each one stores its balance and
    # the days that led to it, as a tuple of at most four day numbers.
    first_buy = (-prices[0], (0,))
    first_sell: Tuple[int, Tuple[int, ...]] = (0, ())
    second_buy: Tuple[int, Tuple[int, ...]] = (-prices[0], (0,))
    second_sell: Tuple[int, Tuple[int, ...]] = (0, ())
    for day, price in enumerate(prices):
        # A strict > keeps the older plan on a tie, which rules out
        # transactions that earn nothing.
        if -price > first_buy[0]:
            first_buy = (-price, (day,))
        if first_buy[0] + price > first_sell[0]:
            first_sell = (first_buy[0] + price, first_buy[1] + (day,))
        if first_sell[0] - price > second_buy[0]:
            second_buy = (first_sell[0] - price, first_sell[1] + (day,))
        if second_buy[0] + price > second_sell[0]:
            second_sell = (second_buy[0] + price, second_buy[1] + (day,))
    profit, days = second_sell
    return profit, [(days[i], days[i + 1]) for i in range(0, len(days), 2)]


def solve_text(text: str) -> str:
    """Return the answer for the two-line text input, as a string.

    The first number is n, and exactly n prices follow it. The answer is the
    largest total profit from at most two transactions. Raise ValueError when
    a token is not made of the digits 0 to 9, when n is 0, or when the number
    of prices is not n.
    """
    tokens = text.split()
    for token in tokens:
        # str.isdigit would also accept digits from other scripts.
        if any(char not in "0123456789" for char in token):
            raise ValueError(f"not a whole number: {token!r}")
    numbers = [int(token) for token in tokens]
    if not numbers or numbers[0] < 1 or len(numbers) != numbers[0] + 1:
        raise ValueError("expected n of at least 1 and then exactly n prices")
    return str(max_profit_two(numbers[1:]))


if __name__ == "__main__":
    import sys

    print(solve_text(sys.stdin.read()))

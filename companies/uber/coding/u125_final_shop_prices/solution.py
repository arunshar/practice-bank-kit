"""u125: final prices with a discount from the next lower or equal price."""

from typing import List, Sequence, Tuple


def _check_prices(prices: Sequence[int]) -> None:
    if len(prices) == 0:
        raise ValueError("prices must not be empty")
    for price in prices:
        if isinstance(price, bool) or not isinstance(price, int) or price < 1:
            raise ValueError("every price must be an integer of at least 1")


def _settle(prices: Sequence[int]) -> Tuple[List[int], List[int]]:
    """Return the final prices and the indices that got no discount."""
    final = list(prices)
    # Indices that still wait for a discount. Their prices strictly increase
    # from the bottom of the stack to the top.
    waiting: List[int] = []
    for j, price in enumerate(prices):
        while waiting and prices[waiting[-1]] >= price:
            final[waiting.pop()] -= price
        waiting.append(j)
    return final, waiting


def sale_report(prices: Sequence[int]) -> Tuple[int, str]:
    """Return (total of all final prices, indices sold at full price).

    The indices are 0-based, in ascending order, joined by single spaces.
    Raise ValueError when prices is empty or holds anything but positive integers.
    """
    _check_prices(prices)
    final, full_price = _settle(prices)
    return sum(final), " ".join(map(str, full_price))


def final_prices(prices: Sequence[int]) -> List[int]:
    """Return the final price of every item, in the order of the input.

    Raise ValueError for the same bad input as sale_report.
    """
    _check_prices(prices)
    return _settle(prices)[0]


def totals_after_each_item(prices: Sequence[int]) -> List[int]:
    """Return a list whose entry k is the total of sale_report(prices[:k + 1]).

    Raise ValueError for the same bad input as sale_report.
    """
    _check_prices(prices)
    totals: List[int] = []
    total = 0
    waiting: List[int] = []  # The prices that still wait for a discount.
    for price in prices:
        total += price
        while waiting and waiting[-1] >= price:
            waiting.pop()
            total -= price
        waiting.append(price)
        totals.append(total)
    return totals


def final_prices_in_a_circle(prices: Sequence[int]) -> List[int]:
    """Return the final prices when the search goes on from the start of the list.

    The search for item i looks at i + 1, ..., the last item, 0, ..., i - 1, and
    never at item i itself. Raise ValueError for the same bad input as sale_report.
    """
    _check_prices(prices)
    final, waiting = _settle(prices)
    # A second round only hands out discounts. The check against j keeps an item
    # from being its own discount. The items below it on the stack are cheaper.
    for j, price in enumerate(prices):
        while waiting and waiting[-1] != j and prices[waiting[-1]] >= price:
            final[waiting.pop()] -= price
    return final

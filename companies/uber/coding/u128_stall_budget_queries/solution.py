"""u128: the largest number of items that each budget buys from a starting stall."""

from bisect import bisect_right
from itertools import accumulate
from typing import List, Sequence


def _check_int(value: object, lowest: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < lowest:
        raise ValueError(f"{name} must be an integer of at least {lowest}, got {value!r}")


def _check_input(prices: Sequence[int], pos: Sequence[int], amount: Sequence[int]) -> None:
    """Raise ValueError for an input that the assumptions in question.md reject."""
    if len(prices) == 0:
        raise ValueError("prices must not be empty")
    if len(pos) != len(amount):
        raise ValueError("pos and amount must have the same length")
    for price in prices:
        _check_int(price, 0, "every price")
    for start in pos:
        _check_int(start, 1, "every position")
        if start > len(prices):
            raise ValueError(f"position {start} is past the last stall {len(prices)}")
    for budget in amount:
        _check_int(budget, 0, "every budget")


def _buy_in_a_row(
    prices: Sequence[int], pos: Sequence[int], amount: Sequence[int]
) -> List[int]:
    """Count the items bought when every stall from the start is taken in turn."""
    # prefix[r] is the cost of stalls 1..r, so stalls start..r cost
    # prefix[r] - prefix[start - 1]. Prices are not negative, so prefix never drops.
    prefix = [0, *accumulate(prices)]
    answer = []
    for start, budget in zip(pos, amount):
        limit = prefix[start - 1] + budget
        # The largest r with prefix[r] <= limit. It is at least start - 1.
        last = bisect_right(prefix, limit, lo=start) - 1
        answer.append(last - (start - 1))
    return answer


def max_items(
    prices: Sequence[int], pos: Sequence[int], amount: Sequence[int]
) -> List[int]:
    """Return, for each query, the largest number of items that the budget buys.

    Query i starts at stall pos[i], counted from 1, with the budget amount[i]. Each
    stall from there to the last one sells one item. prices must be non-decreasing.
    Raise ValueError for an invalid input.
    """
    _check_input(prices, pos, amount)
    for i in range(1, len(prices)):
        if prices[i] < prices[i - 1]:
            raise ValueError(f"the price of stall {i + 1} is lower than the one before it")
    # The items nearest to the start are also the cheapest ones.
    return _buy_in_a_row(prices, pos, amount)


def items_without_skipping(
    prices: Sequence[int], pos: Sequence[int], amount: Sequence[int]
) -> List[int]:
    """Variant 1: return, for each query, how many items are bought without a skip.

    The buyer takes the item of every stall in turn and stops at the first one that
    the rest of the budget cannot pay. prices may come in any order.
    Raise ValueError for an invalid input.
    """
    _check_input(prices, pos, amount)
    return _buy_in_a_row(prices, pos, amount)


def max_items_any_order(
    prices: Sequence[int], pos: Sequence[int], amount: Sequence[int]
) -> List[int]:
    """Variant 2: return the same counts as max_items for prices in any order.

    Raise ValueError for an invalid input.
    """
    _check_input(prices, pos, amount)
    n = len(prices)
    rank = [0] * n  # rank[i] is the place of stall i + 1 when sorted by price, from 1.
    for place, stall in enumerate(sorted(range(n), key=prices.__getitem__), start=1):
        rank[stall] = place

    queries_at: List[List[int]] = [[] for _ in range(n + 1)]
    for query, start in enumerate(pos):
        queries_at[start].append(query)

    # Two Fenwick trees over the ranks hold the stalls that were added so far.
    count = [0] * (n + 1)
    total = [0] * (n + 1)
    highest_step = 1 << (n.bit_length() - 1)  # The largest power of two up to n.
    answer = [0] * len(pos)
    for start in range(n, 0, -1):
        price = prices[start - 1]
        node = rank[start - 1]
        while node <= n:
            count[node] += 1
            total[node] += price
            node += node & -node
        # The trees now hold exactly the stalls start..n.
        for query in queries_at[start]:
            left = amount[query]
            node = 0
            step = highest_step
            while step:
                # Take the next block of ranks whole when the budget can pay for it.
                block = node + step
                if block <= n and total[block] <= left:
                    node = block
                    left -= total[block]
                    answer[query] += count[block]
                step >>= 1
    return answer

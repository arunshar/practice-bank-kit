"""Allocate a fixed stock of identical units by bid priority.

Higher bids are served first. Customers with the same bid take turns in
timestamp order and receive one unit per round. All three functions work on
whole bid groups, so the running time is O(n log n) in the number of requests
and does not depend on the stock or on the quantities.
"""

from __future__ import annotations

from itertools import groupby
from typing import Dict, List, Sequence, Tuple

Request = Sequence[int]  # [customer_id, quantity, bid_amount, timestamp]


def _is_integer(value: object) -> bool:
    """bool is a subclass of int in Python, so exclude it by hand."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_requests(requests: Sequence[Request]) -> None:
    seen = set()
    for row in requests:
        if not isinstance(row, (list, tuple)) or len(row) != 4:
            raise ValueError("each request needs exactly four fields")
        if not all(_is_integer(value) for value in row):
            raise ValueError("every request field must be an integer")
        customer_id, quantity, _, _ = row
        if quantity < 0:
            raise ValueError("quantity must not be negative")
        if customer_id in seen:
            raise ValueError("each customer may send only one request")
        seen.add(customer_id)


def _check_inventory(total_inventory: int) -> None:
    if not _is_integer(total_inventory) or total_inventory < 0:
        raise ValueError("total_inventory must be a non-negative integer")


def _bid_groups(requests: Sequence[Request]) -> List[List[Tuple[int, int]]]:
    """Return (customer_id, quantity) groups, best bid first, in turn order."""
    buyers = sorted(
        (row for row in requests if row[1] > 0),
        key=lambda row: (-row[2], row[3], row[0]),
    )
    return [
        [(customer_id, quantity) for customer_id, quantity, _, _ in group]
        for _, group in groupby(buyers, key=lambda row: row[2])
    ]


def customers_without_items(
    requests: Sequence[Request], total_inventory: int
) -> List[int]:
    """Return the ids of customers who receive zero units, in increasing order.

    The first round of a group gives one unit to each customer in turn order,
    so with `stock` units left the first `stock` customers are served.
    """
    _check_requests(requests)
    _check_inventory(total_inventory)

    served: List[int] = []
    stock = total_inventory
    for group in _bid_groups(requests):
        served.extend(customer_id for customer_id, _ in group[:stock])
        stock -= sum(quantity for _, quantity in group)
    return sorted(row[0] for row in requests if row[0] not in served)


def _split_group(group: List[Tuple[int, int]], stock: int) -> Dict[int, int]:
    """Share `stock` in rounds over a group whose demand exceeds it."""
    rounds = 0
    waiting = len(group)
    for quantity in sorted(quantity for _, quantity in group):
        cost = (quantity - rounds) * waiting
        if cost > stock:
            break
        stock -= cost
        rounds = quantity
        waiting -= 1

    extra_rounds, leftover = divmod(stock, waiting)
    rounds += extra_rounds

    units: Dict[int, int] = {}
    for customer_id, quantity in group:
        units[customer_id] = min(quantity, rounds)
        if quantity > rounds and leftover > 0:
            units[customer_id] += 1
            leftover -= 1
    return units


def allocate_units(
    requests: Sequence[Request], total_inventory: int
) -> Dict[int, int]:
    """Return a dictionary from every customer id to the units received."""
    _check_requests(requests)
    _check_inventory(total_inventory)

    units = {row[0]: 0 for row in requests}
    stock = total_inventory
    for group in _bid_groups(requests):
        demand = sum(quantity for _, quantity in group)
        if demand > stock:
            units.update(_split_group(group, stock))
            break
        units.update(group)
        stock -= demand
    return units


def minimum_inventory_to_reach_everyone(requests: Sequence[Request]) -> int:
    """Return the smallest inventory that gives every buyer at least one unit.

    Every group above the lowest bid must be filled completely, and the lowest
    group then needs one full round. Return 0 when there are no requests.
    """
    _check_requests(requests)
    if not requests:
        return 0
    lowest_bid = min(row[2] for row in requests)
    higher_demand = sum(row[1] for row in requests if row[2] > lowest_bid)
    last_round = sum(1 for row in requests if row[2] == lowest_bid and row[1] > 0)
    return higher_demand + last_round

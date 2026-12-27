"""Hand out a fixed stock by bid, with equal bids served in rounds."""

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


def _tiers(requests: Sequence[Request]) -> List[List[Tuple[int, int]]]:
    """Return (customer_id, quantity) lists, best bid first, in turn order.

    Requests for zero units never take a turn, so they are left out.
    """
    active = [row for row in requests if row[1] > 0]
    active.sort(key=lambda row: (-row[2], row[3], row[0]))
    return [
        [(row[0], row[1]) for row in group]
        for _, group in groupby(active, key=lambda row: row[2])
    ]


def customers_without_items(
    requests: Sequence[Request], total_inventory: int
) -> List[int]:
    """Return the ids of customers who receive zero units, in increasing order.

    Each request is [customer_id, quantity, bid_amount, timestamp].
    Raise ValueError when the input breaks the rules in question.md.
    """
    _check_requests(requests)
    _check_inventory(total_inventory)

    unserved = [row[0] for row in requests if row[1] == 0]
    stock = total_inventory
    for tier in _tiers(requests):
        # Round one gives one unit to each of the first `stock` customers.
        # Anyone it misses gets nothing, because the stock is then empty.
        unserved.extend(customer_id for customer_id, _ in tier[stock:])
        stock = max(0, stock - sum(quantity for _, quantity in tier))
    return sorted(unserved)


def _share_tier(tier: List[Tuple[int, int]], stock: int) -> Dict[int, int]:
    """Split `stock` over one tier when it cannot cover the whole tier."""
    # `level` counts the complete rounds so far. Jump from one distinct
    # quantity to the next, since the set of active customers is constant
    # between two such points.
    level = 0
    active = len(tier)
    for quantity in sorted(quantity for _, quantity in tier):
        cost = (quantity - level) * active
        if cost > stock:
            break
        stock -= cost
        level = quantity
        active -= 1
    if active:
        full_rounds, stock = divmod(stock, active)
        level += full_rounds

    # The last, incomplete round goes to the first customers still waiting.
    units: Dict[int, int] = {}
    for customer_id, quantity in tier:
        units[customer_id] = min(quantity, level)
        if quantity > level and stock > 0:
            units[customer_id] += 1
            stock -= 1
    return units


def allocate_units(
    requests: Sequence[Request], total_inventory: int
) -> Dict[int, int]:
    """Return a dictionary from every customer id to the units received.

    Customers who receive nothing are present with the value 0.
    Raise ValueError when the input breaks the rules in question.md.
    """
    _check_requests(requests)
    _check_inventory(total_inventory)

    units = {row[0]: 0 for row in requests}
    stock = total_inventory
    for tier in _tiers(requests):
        if stock == 0:
            break
        demand = sum(quantity for _, quantity in tier)
        if demand <= stock:
            units.update(tier)
            stock -= demand
        else:
            units.update(_share_tier(tier, stock))
            stock = 0
    return units


def minimum_inventory_to_reach_everyone(requests: Sequence[Request]) -> int:
    """Return the smallest inventory that leaves no real request empty-handed.

    Every customer who asked for at least one unit must receive at least one.
    Return 0 when no customer asked for a unit.
    Raise ValueError when the input breaks the rules in question.md.
    """
    _check_requests(requests)
    tiers = _tiers(requests)
    if not tiers:
        return 0
    # All better tiers must be filled, then one round of the last tier.
    better = sum(quantity for tier in tiers[:-1] for _, quantity in tier)
    return better + len(tiers[-1])

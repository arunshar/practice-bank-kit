"""Equalize product counts on a ring of warehouses at the lowest total cost.

Edge i leaves warehouse i toward warehouse i + 1, and the last edge returns to warehouse 0.
Every function works from the running surplus over the average, so no product is tracked singly.
"""

from __future__ import annotations

from typing import List, Optional, Sequence


def _validate(values: Sequence[int], name: str) -> None:
    """Raise ValueError unless every value is a non-negative integer."""
    for value in values:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{name} must contain integers, got {value!r}")
        if value < 0:
            raise ValueError(f"{name} must contain non-negative values, got {value}")


def _edge_surplus(counts: Sequence[int]) -> Optional[List[int]]:
    """Return the running surplus for each edge, or None when the total does not divide evenly."""
    if not counts:
        raise ValueError("counts must contain at least one warehouse")
    _validate(counts, "counts")
    target, remainder = divmod(sum(counts), len(counts))
    if remainder:
        return None
    surplus: List[int] = []
    running = 0
    for count in counts:
        surplus.append(running)
        running += count - target
    return surplus


def min_cost_one_way(counts: Sequence[int]) -> int:
    """Return the minimum cost when every move goes from warehouse i to i + 1, or -1."""
    surplus = _edge_surplus(counts)
    if surplus is None:
        return -1
    return sum(surplus) - len(surplus) * min(surplus)


def min_cost_best_direction(counts: Sequence[int]) -> int:
    """Return the minimum cost when one direction is chosen for the whole plan, or -1."""
    surplus = _edge_surplus(counts)
    if surplus is None:
        return -1
    n, total = len(surplus), sum(surplus)
    clockwise = total - n * min(surplus)
    counter_clockwise = n * max(surplus) - total
    return min(clockwise, counter_clockwise)


def edge_transfers(counts: Sequence[int]) -> Optional[List[int]]:
    """Return the number of products that leave each warehouse in the cheapest plan, or None."""
    surplus = _edge_surplus(counts)
    if surplus is None:
        return None
    return [value - min(surplus) for value in surplus]


def min_cost_weighted(counts: Sequence[int], edge_costs: Sequence[int]) -> int:
    """Return the minimum one-way cost when edge i costs edge_costs[i] per product, or -1."""
    if len(edge_costs) != len(counts):
        raise ValueError("edge_costs must have one entry per warehouse")
    _validate(edge_costs, "edge_costs")
    transfers = edge_transfers(counts)
    if transfers is None:
        return -1
    return sum(cost * moved for cost, moved in zip(edge_costs, transfers))


def min_cost_two_way(counts: Sequence[int]) -> int:
    """Return the minimum cost when each move may go in either direction, or -1."""
    surplus = _edge_surplus(counts)
    if surplus is None:
        return -1
    center = round(sum(surplus) / len(surplus))
    return sum(abs(value - center) for value in surplus)


def min_moves_line(counts: Sequence[int]) -> int:
    """Return the fewest moves that equalize warehouses on a straight line, or -1."""
    surplus = _edge_surplus(counts)
    if surplus is None:
        return -1
    return sum(abs(value) for value in surplus)

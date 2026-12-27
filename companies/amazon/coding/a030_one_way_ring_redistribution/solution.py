"""a030: Cheapest one-direction redistribution on a ring.

Warehouse i sends to warehouse i + 1, and the last warehouse sends to warehouse 0.
Edge i is the edge that leaves warehouse i in that direction.
"""

from __future__ import annotations

from typing import List, Optional, Sequence


def _check_whole_numbers(values: Sequence[int], name: str) -> None:
    """Reject anything that is not a non-negative int. bool is a subclass of int, so test it too."""
    for value in values:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{name} must hold integers, got {value!r}")
        if value < 0:
            raise ValueError(f"{name} must not hold negative values, got {value}")


def _running_surplus(counts: Sequence[int]) -> Optional[List[int]]:
    """Give the surplus over the average in warehouses 0..i, for each i. None if the split is uneven."""
    if len(counts) == 0:
        raise ValueError("the ring needs at least one warehouse")
    _check_whole_numbers(counts, "counts")
    average, remainder = divmod(sum(counts), len(counts))
    if remainder:
        return None
    surplus: List[int] = []
    running = 0
    for count in counts:
        running += count - average
        surplus.append(running)
    return surplus  # The last entry is always 0, because all deviations cancel.


def min_cost_best_direction(counts: Sequence[int]) -> int:
    """Base problem. Return the smallest total of edge crossings that equalizes the ring, or -1.

    All moves follow one direction that you choose. Return -1 when equal counts are not possible.
    Raise ValueError for an empty ring, a negative count or a count that is not an integer.
    """
    surplus = _running_surplus(counts)
    if surplus is None:
        return -1
    n, total = len(surplus), sum(surplus)
    forward = total - n * min(surplus)
    # A backward unit on edge i is a forward unit with the opposite sign.
    backward = n * max(surplus) - total
    return min(forward, backward)


def min_cost_one_way(counts: Sequence[int]) -> int:
    """Variant 1. Return the smallest total of edge crossings that equalizes the ring, or -1.

    Every move goes from warehouse i to warehouse i + 1, and the last one sends to warehouse 0.
    Raise ValueError as in the base problem.
    """
    surplus = _running_surplus(counts)
    if surplus is None:
        return -1
    # Edge i carries surplus[i] + shift. The smallest legal shift makes the least-used edge carry 0.
    return sum(surplus) - len(surplus) * min(surplus)


def edge_transfers(counts: Sequence[int]) -> Optional[List[int]]:
    """Variant 2. Return how many products cross each edge in the best one-way plan, or None.

    Entry i is the number that leaves warehouse i for the next warehouse. Return None when equal
    counts are not possible. Raise ValueError as in the base problem.
    """
    surplus = _running_surplus(counts)
    if surplus is None:
        return None
    lowest = min(surplus)
    return [value - lowest for value in surplus]


def min_cost_weighted(counts: Sequence[int], edge_costs: Sequence[int]) -> int:
    """Variant 3. Return the smallest weighted total of crossings with one-way moves, or -1.

    Crossing edge i costs edge_costs[i] for each product. Return -1 when equal counts are not possible. Raise ValueError as in the base problem, and also
    when edge_costs has the wrong length, a negative value or a value that is not an integer.
    """
    if len(edge_costs) != len(counts):
        raise ValueError("edge_costs needs exactly one entry per warehouse")
    _check_whole_numbers(edge_costs, "edge_costs")
    transfers = edge_transfers(counts)
    if transfers is None:
        return -1
    return sum(cost * moved for cost, moved in zip(edge_costs, transfers))


def min_cost_two_way(counts: Sequence[int]) -> int:
    """Variant 4. Return the smallest total of crossings when each move may go either way, or -1.

    Return -1 when equal counts are not possible. Raise ValueError as in the base problem.
    """
    surplus = _running_surplus(counts)
    if surplus is None:
        return -1
    # Edge i carries |surplus[i] + shift|. A median minimizes a sum of absolute distances.
    middle = sorted(surplus)[len(surplus) // 2]
    return sum(abs(value - middle) for value in surplus)


def min_moves_line(counts: Sequence[int]) -> int:
    """Variant 5. Return the fewest moves that equalize warehouses on a straight line, or -1.

    Each move takes one product to a neighbor on either side, and the two ends are not joined.
    Raise ValueError as in the base problem.
    """
    surplus = _running_surplus(counts)
    if surplus is None:
        return -1
    # No edge closes the line, so nothing is free. Edge i carries exactly |surplus[i]|.
    return sum(abs(value) for value in surplus)

"""Factory selection at the lowest total cost (j040)."""

from typing import Callable, Dict, List, Optional, Sequence, Tuple

Factory = Tuple[int, int]  # (distance_from_origin, build_cost)
Grid = Sequence[Sequence[Factory]]


def _is_count(value: object) -> bool:
    """True for an integer of at least 0. bool is a subclass of int, so exclude it."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _validate(grid: Grid) -> None:
    for t, row in enumerate(grid):
        if len(row) == 0:
            raise ValueError(f"type {t} has no candidate factory")
        for factory in row:
            if not isinstance(factory, (tuple, list)) or len(factory) != 2:
                raise ValueError(f"type {t} has a candidate that is not a pair")
            if not _is_count(factory[0]) or not _is_count(factory[1]):
                raise ValueError(f"type {t} has a negative or non-integer value")


def _cheapest_arrivals(
    sources: Sequence[Tuple[int, int]], targets: Sequence[int], rate: int
) -> List[int]:
    """For each target x, return min over (d, total) in sources of total + rate * |x - d|.

    Two sweeps over sorted positions replace the comparison of every pair.
    """
    by_distance = sorted(sources)
    order = sorted(range(len(targets)), key=lambda j: targets[j])
    arrivals: List[Optional[int]] = [None] * len(targets)

    # Left to right: sources with d <= x contribute (total - rate*d) + rate*x.
    # None means "no source on this side yet". It keeps the arithmetic in exact integers.
    best: Optional[int] = None
    p = 0
    for j in order:
        x = targets[j]
        while p < len(by_distance) and by_distance[p][0] <= x:
            d, total = by_distance[p]
            offer = total - rate * d
            best = offer if best is None else min(best, offer)
            p += 1
        if best is not None:
            arrivals[j] = best + rate * x

    # Right to left: sources with d >= x contribute (total + rate*d) - rate*x.
    best = None
    p = len(by_distance) - 1
    for j in reversed(order):
        x = targets[j]
        while p >= 0 and by_distance[p][0] >= x:
            d, total = by_distance[p]
            offer = total + rate * d
            best = offer if best is None else min(best, offer)
            p -= 1
        if best is not None:
            offer = best - rate * x
            left_offer = arrivals[j]
            arrivals[j] = offer if left_offer is None else min(left_offer, offer)
    # Every target has a source on at least one side, so no None is left.
    return [arrival for arrival in arrivals if arrival is not None]


def cheapest_build_total(grid: Grid, count_distance: bool = False) -> int:
    """Return the lowest sum of build costs with one factory chosen per row.

    When count_distance is True, each chosen factory also adds its own distance
    from the origin. An empty grid returns 0. Raise ValueError for an empty row
    or a bad value.
    """
    _validate(grid)
    if count_distance:
        return sum(min(d + cost for d, cost in row) for row in grid)
    return sum(min(cost for _, cost in row) for row in grid)


def min_total_cost(grid: Grid, transit_rate: int = 1) -> int:
    """Return the lowest build cost plus transit cost with one factory per row.

    Transit between the choices of neighboring rows costs transit_rate times
    the absolute difference of their distances. An empty grid returns 0. Raise
    ValueError for an empty row, a bad value or a bad transit_rate.
    """
    _validate(grid)
    if not _is_count(transit_rate):
        raise ValueError("transit_rate must be an integer of at least 0")
    if len(grid) == 0:
        return 0
    # totals[j] is the best cost of rows 0..t when row t uses candidate j.
    totals = [cost for _, cost in grid[0]]
    for t in range(1, len(grid)):
        sources = [(d, total) for (d, _), total in zip(grid[t - 1], totals)]
        arrivals = _cheapest_arrivals(sources, [d for d, _ in grid[t]], transit_rate)
        totals = [cost + arrive for (_, cost), arrive in zip(grid[t], arrivals)]
    return min(totals)


def min_cost_plan(grid: Grid) -> Tuple[int, List[int]]:
    """Return (lowest total, chosen column index per row) with a transit rate of 1.

    Among all optimal plans, return the lexicographically smallest index list.
    An empty grid returns (0, []). Raise ValueError for an empty row or a bad value.
    """
    _validate(grid)
    if len(grid) == 0:
        return 0, []
    # to_go[t][j] is the best cost of rows t..end when row t uses candidate j.
    # Working backward lets the forward walk take the smallest valid index first.
    to_go: List[List[int]] = [[] for _ in grid]
    to_go[-1] = [cost for _, cost in grid[-1]]
    for t in range(len(grid) - 2, -1, -1):
        sources = [(d, total) for (d, _), total in zip(grid[t + 1], to_go[t + 1])]
        onward = _cheapest_arrivals(sources, [d for d, _ in grid[t]], 1)
        to_go[t] = [cost + rest for (_, cost), rest in zip(grid[t], onward)]

    best_total = min(to_go[0])
    plan = [to_go[0].index(best_total)]
    for t in range(1, len(grid)):
        here = grid[t - 1][plan[-1]][0]
        options = [abs(d - here) + rest for (d, _), rest in zip(grid[t], to_go[t])]
        plan.append(options.index(min(options)))  # index() finds the first minimum
    return best_total, plan


def min_cost_with_origin(grid: Grid, return_to_origin: bool = False) -> int:
    """Return the lowest total when goods start at distance 0.

    The trip from the origin to the first choice is charged. When
    return_to_origin is True, the trip back from the last choice is charged too.
    An empty grid returns 0. Raise ValueError for an empty row or a bad value.
    """
    origin_row = [(0, 0)]
    rows = [origin_row, *grid]
    if return_to_origin:
        rows.append(origin_row)
    return min_total_cost(rows)


def min_cost_with_transit(grid: Grid, transit: Callable[[int, int, int], int]) -> int:
    """Return the lowest total when transit prices come from a function.

    transit(t, i, j) is the price from candidate i of row t to candidate j of
    row t + 1. The stored distances are not used. An empty grid returns 0. Raise
    ValueError for an empty row or a bad value.
    """
    _validate(grid)
    if len(grid) == 0:
        return 0
    totals = [cost for _, cost in grid[0]]
    for t in range(1, len(grid)):
        totals = [
            cost + min(total + transit(t - 1, i, j) for i, total in enumerate(totals))
            for j, (_, cost) in enumerate(grid[t])
        ]
    return min(totals)


def min_cost_any_order(grid: Grid) -> int:
    """Return the lowest total when the rows may be visited in any order.

    The trip starts at any chosen factory and visits every chosen factory. An
    empty grid returns 0. Raise ValueError for an empty row or a bad value.
    """
    _validate(grid)
    if len(grid) == 0:
        return 0
    factories = sorted((d, t, cost) for t, row in enumerate(grid) for d, cost in row)
    best = float("inf")
    for start, (left, _, _) in enumerate(factories):
        if start > 0 and factories[start - 1][0] == left:
            continue  # the same left end was already handled
        cheapest: Dict[int, int] = {}  # type -> lowest build cost inside the window
        build_sum = 0
        for right, t, cost in factories[start:]:
            if right - left >= best:
                break  # the span alone already costs as much as the best answer
            if t not in cheapest:
                cheapest[t] = cost
                build_sum += cost
            elif cost < cheapest[t]:
                build_sum += cost - cheapest[t]
                cheapest[t] = cost
            if len(cheapest) == len(grid):
                best = min(best, build_sum + right - left)
    return int(best)

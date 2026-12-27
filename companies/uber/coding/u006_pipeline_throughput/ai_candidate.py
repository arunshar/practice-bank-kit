"""Pipeline throughput under a scaling budget.

The cheapest bill for a target throughput never falls as the target grows, so
the best target is found by binary search. Each check is one O(n) pass.
"""

from typing import List, Sequence


def _validate_services(throughputs: Sequence[int], costs: Sequence[int]) -> None:
    """Raise ValueError unless the two lists describe a valid pipeline."""
    if not throughputs:
        raise ValueError("at least one service is required")
    if len(throughputs) != len(costs):
        raise ValueError("throughputs and costs must have the same length")
    if any(start < 1 for start in throughputs):
        raise ValueError("starting throughputs must be at least 1")
    if any(cost < 0 for cost in costs):
        raise ValueError("costs must be non-negative")


def _steps_for(start: int, target: int) -> int:
    """Return the number of scaling steps that lift start to target."""
    return (target - 1) // start


def _fits_budget(
    throughputs: Sequence[int], costs: Sequence[int], budget: int, target: int
) -> bool:
    """Return whether every service can reach target within budget."""
    remaining = budget
    for start, cost in zip(throughputs, costs):
        price = _steps_for(start, target) * cost
        if price and price >= remaining:
            return False
        remaining -= price
    return True


def _search(
    throughputs: Sequence[int], costs: Sequence[int], budget: int, high: int
) -> int:
    """Return the largest target up to high that fits the budget."""
    low = min(throughputs)
    while low < high:
        middle = (low + high + 1) // 2
        if _fits_budget(throughputs, costs, budget, middle):
            low = middle
        else:
            high = middle - 1
    return low


def max_pipeline_throughput(
    throughputs: Sequence[int], costs: Sequence[int], budget: int
) -> int:
    """Return the best achievable throughput of the slowest service.

    Raises ValueError for invalid input, or when every cost is 0 and the
    throughput is unbounded.
    """
    _validate_services(throughputs, costs)
    if budget < 0:
        raise ValueError("budget must be non-negative")
    if not any(costs):
        raise ValueError("throughput is unbounded when every cost is 0")
    high = min(
        start * (1 + budget // cost)
        for start, cost in zip(throughputs, costs)
        if cost > 0
    )
    return _search(throughputs, costs, budget, high)


def scaling_plan(
    throughputs: Sequence[int], costs: Sequence[int], budget: int
) -> List[int]:
    """Return the cheapest step counts that reach the best throughput.

    Raises ValueError in the same cases as max_pipeline_throughput.
    """
    best = max_pipeline_throughput(throughputs, costs, budget)
    if budget == 0:
        return [0] * len(throughputs)
    return [_steps_for(start, best) for start in throughputs]


def minimum_budget_for(
    throughputs: Sequence[int], costs: Sequence[int], target: int
) -> int:
    """Return the smallest budget that lifts every service to target."""
    _validate_services(throughputs, costs)
    if target < 1:
        raise ValueError("target must be at least 1")
    return sum(
        _steps_for(start, target) * cost for start, cost in zip(throughputs, costs)
    )


def max_pipeline_throughput_with_limits(
    throughputs: Sequence[int],
    costs: Sequence[int],
    budget: int,
    limits: Sequence[int],
) -> int:
    """Return the best throughput when service i has at most limits[i] steps.

    Raises ValueError for invalid input. Every cost may be 0 here.
    """
    _validate_services(throughputs, costs)
    if budget < 0:
        raise ValueError("budget must be non-negative")
    if len(limits) != len(throughputs):
        raise ValueError("limits must have one entry per service")
    if any(limit < 0 for limit in limits):
        raise ValueError("limits must be non-negative")
    if not any(costs):
        return min(start * (1 + limit) for start, limit in zip(throughputs, limits))
    high = min(
        start * (1 + min(limit, budget // cost))
        for start, cost, limit in zip(throughputs, costs, limits)
        if cost > 0
    )
    return _search(throughputs, costs, budget, high)

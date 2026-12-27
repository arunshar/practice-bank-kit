"""u006: maximize pipeline throughput under a scaling budget."""

from typing import List, Sequence


def _check_services(throughputs: Sequence[int], costs: Sequence[int]) -> None:
    """Raise ValueError unless the two lists describe a valid pipeline."""
    if not throughputs:
        raise ValueError("the pipeline needs at least one service")
    if len(throughputs) != len(costs):
        raise ValueError("throughputs and costs must have the same length")
    if min(throughputs) < 1:
        raise ValueError("every starting throughput must be at least 1")
    if min(costs) < 0:
        raise ValueError("a cost cannot be negative")


def _steps_needed(start: int, target: int) -> int:
    """Return the fewest steps that lift start to target, for target >= 1.

    This equals ceil(target / start) - 1. Integer division keeps it exact, and
    it gives 0 when target <= start.
    """
    return (target - 1) // start


def _is_affordable(
    throughputs: Sequence[int], costs: Sequence[int], budget: int, target: int
) -> bool:
    """Tell whether every service can reach target within budget."""
    spent = 0
    for start, cost in zip(throughputs, costs):
        spent += _steps_needed(start, target) * cost
        if spent > budget:
            return False  # Later services only add to the bill.
    return True


def _largest_affordable(
    throughputs: Sequence[int], costs: Sequence[int], budget: int, high: int
) -> int:
    """Binary search the largest affordable target in [min(throughputs), high]."""
    low = min(throughputs)  # This target needs no steps, so it is affordable.
    while low < high:
        middle = low + (high - low + 1) // 2  # Round up so that low always moves.
        if _is_affordable(throughputs, costs, budget, middle):
            low = middle
        else:
            high = middle - 1
    return low


def max_pipeline_throughput(
    throughputs: Sequence[int], costs: Sequence[int], budget: int
) -> int:
    """Return the largest possible value of the smallest service throughput.

    Service i can be scaled x times, for x = 0, 1, 2, ..., which gives it
    throughput throughputs[i] * (1 + x) and costs x * costs[i]. The total cost
    is at most budget. Raise ValueError for invalid input, and also when every
    cost is 0, because then no largest value exists.
    """
    _check_services(throughputs, costs)
    if budget < 0:
        raise ValueError("budget cannot be negative")
    if max(costs) == 0:
        raise ValueError("every cost is 0, so the throughput has no largest value")
    # Even with the whole budget to itself, a service cannot pass its own cap,
    # and the pipeline cannot pass the smallest cap.
    high = min(
        start * (1 + budget // cost)
        for start, cost in zip(throughputs, costs)
        if cost > 0
    )
    return _largest_affordable(throughputs, costs, budget, high)


def scaling_plan(
    throughputs: Sequence[int], costs: Sequence[int], budget: int
) -> List[int]:
    """Return how many times to scale each service, in input order.

    The plan reaches the largest possible pipeline throughput within budget,
    and it uses the fewest steps for each service. Raise ValueError in the same
    cases as max_pipeline_throughput.
    """
    best = max_pipeline_throughput(throughputs, costs, budget)
    return [_steps_needed(start, best) for start in throughputs]


def minimum_budget_for(
    throughputs: Sequence[int], costs: Sequence[int], target: int
) -> int:
    """Return the smallest budget that gives every service at least target.

    Raise ValueError for invalid input or for a target below 1.
    """
    _check_services(throughputs, costs)
    if target < 1:
        raise ValueError("target must be at least 1")
    return sum(
        _steps_needed(start, target) * cost for start, cost in zip(throughputs, costs)
    )


def max_pipeline_throughput_with_limits(
    throughputs: Sequence[int],
    costs: Sequence[int],
    budget: int,
    limits: Sequence[int],
) -> int:
    """Return the largest possible value of the smallest service throughput.

    The rules are those of max_pipeline_throughput, and service i can be scaled
    at most limits[i] times. Costs may all be 0 here. Raise ValueError for
    invalid input.
    """
    _check_services(throughputs, costs)
    if budget < 0:
        raise ValueError("budget cannot be negative")
    if len(limits) != len(throughputs):
        raise ValueError("limits must have one entry per service")
    if min(limits) < 0:
        raise ValueError("a limit cannot be negative")
    # No target up to this cap needs more steps than any limit allows, so the
    # affordability check does not have to look at the limits again.
    high = min(
        start * (1 + (min(limit, budget // cost) if cost > 0 else limit))
        for start, cost, limit in zip(throughputs, costs, limits)
    )
    return _largest_affordable(throughputs, costs, budget, high)

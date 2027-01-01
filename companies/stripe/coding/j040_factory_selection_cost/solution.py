"""Factory selection at the lowest total cost (j040)."""

from typing import Callable, Dict, List, Optional, Sequence, Tuple

Factory = Sequence[int]  # [build_cost, position]
Stages = Sequence[Sequence[Factory]]


def _is_int(value: object) -> bool:
    """True for an integer. bool is a subclass of int, so exclude it."""
    return isinstance(value, int) and not isinstance(value, bool)


def _validate(stages: Stages) -> None:
    for t, stage in enumerate(stages):
        if len(stage) == 0:
            raise ValueError(f"stage {t} has no factory")
        for factory in stage:
            if not isinstance(factory, (tuple, list)) or len(factory) != 2:
                raise ValueError(f"stage {t} has a factory that is not a pair")
            build_cost, position = factory
            if not _is_int(build_cost) or build_cost < 0 or not _is_int(position):
                raise ValueError(f"stage {t} has a bad build cost or position")


def _cheapest_arrivals(
    before: Sequence[Factory], totals: Sequence[int], after: Sequence[Factory], rate: int = 1
) -> List[int]:
    """Return the lowest cost of reaching each factory of the stage after.

    totals[i] is the cost so far at factory i of the stage before. The result
    holds min over i of totals[i] + rate * |position of i - position of j|.
    Two sweeps over sorted positions replace the comparison of every pair.
    """
    sources = [(position, total) for (_, position), total in zip(before, totals)]
    targets = [position for _, position in after]
    by_position = sorted(sources)
    order = sorted(range(len(targets)), key=lambda j: targets[j])
    arrivals: List[Optional[int]] = [None] * len(targets)

    # Left to right: sources at or left of x offer (total - rate*position) + rate*x.
    # None means "no source on this side yet". It keeps the arithmetic in exact integers.
    best: Optional[int] = None
    p = 0
    for j in order:
        x = targets[j]
        while p < len(by_position) and by_position[p][0] <= x:
            position, total = by_position[p]
            offer = total - rate * position
            best = offer if best is None else min(best, offer)
            p += 1
        if best is not None:
            arrivals[j] = best + rate * x

    # Right to left: sources at or right of x offer (total + rate*position) - rate*x.
    best = None
    p = len(by_position) - 1
    for j in reversed(order):
        x = targets[j]
        while p >= 0 and by_position[p][0] >= x:
            position, total = by_position[p]
            offer = total + rate * position
            best = offer if best is None else min(best, offer)
            p -= 1
        if best is not None:
            offer = best - rate * x
            left_offer = arrivals[j]
            arrivals[j] = offer if left_offer is None else min(left_offer, offer)
    # Every target has a source on at least one side, so no None is left.
    return [arrival for arrival in arrivals if arrival is not None]


# ---------------------------------------------------------------- parts 1 to 4


def cheapest_build_total(stages: Stages) -> int:
    """Part 1: Return the lowest sum of build costs with one factory per stage.

    Positions do not matter. No stages give 0. Raise ValueError for an empty
    stage or a bad value.
    """
    _validate(stages)
    return sum(min(build_cost for build_cost, _ in stage) for stage in stages)


def find_minimum_cost(stages: Stages, transit_rate: int = 1) -> int:
    """Parts 2 and 3: Return the lowest build cost plus transit cost.

    Transit between the choices of neighboring stages costs transit_rate times
    the absolute difference of their positions. No stages give 0. Raise
    ValueError for an empty stage, a bad value or a bad transit_rate.
    """
    _validate(stages)
    if not _is_int(transit_rate) or transit_rate < 0:
        raise ValueError("transit_rate must be an integer of at least 0")
    if len(stages) == 0:
        return 0
    # totals[j] is the best cost of the stages so far when the last one uses factory j.
    totals = [build_cost for build_cost, _ in stages[0]]
    for before, after in zip(stages, stages[1:]):
        arrivals = _cheapest_arrivals(before, totals, after, transit_rate)
        totals = [build_cost + arrival for (build_cost, _), arrival in zip(after, arrivals)]
    return min(totals)


def find_minimum_cost_skip_one(stages: Stages) -> int:
    """Part 4: Return the lowest total when exactly one stage is left out.

    Transit across the gap joins the stage before it to the stage after it. Any
    stage may be left out. Zero or one stage gives 0. Raise ValueError for an
    empty stage or a bad value.
    """
    _validate(stages)
    if len(stages) <= 1:
        return 0
    # complete[j]: no stage was left out yet, and the current stage uses factory j.
    # skipped[j]: exactly one earlier stage was left out.
    complete_before = [build_cost for build_cost, _ in stages[0]]
    complete = _add_builds(stages[1], _cheapest_arrivals(stages[0], complete_before, stages[1]))
    skipped = [build_cost for build_cost, _ in stages[1]]  # stage 0 was left out
    for t in range(2, len(stages)):
        earlier, before, after = stages[t - 2], stages[t - 1], stages[t]
        skip_before = _cheapest_arrivals(earlier, complete_before, after)
        skip_earlier = _cheapest_arrivals(before, skipped, after)
        skipped = _add_builds(after, list(map(min, skip_before, skip_earlier)))
        complete_before, complete = (
            complete, _add_builds(after, _cheapest_arrivals(before, complete, after))
        )
    # The last stage is the one left out when the plan ends one stage early.
    return min(min(skipped), min(complete_before))


def _add_builds(stage: Sequence[Factory], arrivals: Sequence[int]) -> List[int]:
    return [build_cost + arrival for (build_cost, _), arrival in zip(stage, arrivals)]


# ---------------------------------------------------------------- variants


def _costs_to_go(stages: Stages) -> List[List[int]]:
    """Return, for every factory, the best cost of its stage and all later ones."""
    to_go: List[List[int]] = [[] for _ in stages]
    to_go[-1] = [build_cost for build_cost, _ in stages[-1]]
    for t in range(len(stages) - 2, -1, -1):
        onward = _cheapest_arrivals(stages[t + 1], to_go[t + 1], stages[t])
        to_go[t] = _add_builds(stages[t], onward)
    return to_go


def cost_per_skip(stages: Stages) -> List[int]:
    """Variant 1: Return the lowest total for each stage that could be left out.

    Entry s is the lowest total when stage s is left out. No stages give an empty
    list. Raise ValueError for an empty stage or a bad value.
    """
    _validate(stages)
    if len(stages) <= 1:
        return [0] * len(stages)
    to_go = _costs_to_go(stages)
    result = [min(to_go[1])]
    totals = [build_cost for build_cost, _ in stages[0]]  # best cost up to stage s - 1
    for s in range(1, len(stages)):
        if s + 1 < len(stages):
            across = _cheapest_arrivals(stages[s - 1], totals, stages[s + 1])
            result.append(min(map(sum, zip(across, to_go[s + 1]))))
        else:
            result.append(min(totals))
        totals = _add_builds(stages[s], _cheapest_arrivals(stages[s - 1], totals, stages[s]))
    return result


def min_cost_plan(stages: Stages) -> Tuple[int, List[int]]:
    """Variant 3: Return (lowest total, chosen factory index per stage).

    Among all optimal plans, return the lexicographically smallest index list.
    No stages give (0, []). Raise ValueError for an empty stage or a bad value.
    """
    _validate(stages)
    if len(stages) == 0:
        return 0, []
    # Working backward lets the forward walk take the smallest valid index first.
    to_go = _costs_to_go(stages)
    best_total = min(to_go[0])
    plan = [to_go[0].index(best_total)]
    for t in range(1, len(stages)):
        here = stages[t - 1][plan[-1]][1]
        options = [abs(position - here) + rest for (_, position), rest in zip(stages[t], to_go[t])]
        plan.append(options.index(min(options)))  # index() finds the first minimum
    return best_total, plan


def min_cost_with_origin(stages: Stages, return_to_origin: bool = False) -> int:
    """Variant 4: Return the lowest total when goods start at position 0.

    The trip from position 0 to the first choice is charged. When
    return_to_origin is True, the trip back from the last choice is charged too.
    No stages give 0. Raise ValueError for an empty stage or a bad value.
    """
    origin = [(0, 0)]  # a free factory at position 0
    return find_minimum_cost([origin, *stages, *([origin] if return_to_origin else [])])


def min_cost_with_transit(stages: Stages, transit: Callable[[int, int, int], int]) -> int:
    """Variant 5: Return the lowest total when transit prices come from a function.

    transit(t, i, j) is the price from factory i of stage t to factory j of
    stage t + 1. The stored positions are not used. No stages give 0. Raise
    ValueError for an empty stage or a bad value.
    """
    _validate(stages)
    if len(stages) == 0:
        return 0
    totals = [build_cost for build_cost, _ in stages[0]]
    for t in range(1, len(stages)):
        totals = [
            build_cost + min(total + transit(t - 1, i, j) for i, total in enumerate(totals))
            for j, (build_cost, _) in enumerate(stages[t])
        ]
    return min(totals)


def min_cost_any_order(stages: Stages) -> int:
    """Variant 6: Return the lowest total when the stages may run in any order.

    The trip starts at any chosen factory and visits every chosen factory. No
    stages give 0. Raise ValueError for an empty stage or a bad value.
    """
    _validate(stages)
    if len(stages) == 0:
        return 0
    factories = sorted(
        (position, t, build_cost)
        for t, stage in enumerate(stages) for build_cost, position in stage
    )
    best: Optional[int] = None
    for start, (left, _, _) in enumerate(factories):
        if start > 0 and factories[start - 1][0] == left:
            continue  # the same left end was already handled
        cheapest: Dict[int, int] = {}  # stage -> lowest build cost inside the window
        build_sum = 0
        for right, t, build_cost in factories[start:]:
            if best is not None and right - left >= best:
                break  # the span alone already costs as much as the best answer
            if t not in cheapest:
                cheapest[t] = build_cost
                build_sum += build_cost
            elif build_cost < cheapest[t]:
                build_sum += build_cost - cheapest[t]
                cheapest[t] = build_cost
            if len(cheapest) == len(stages):
                total = build_sum + right - left
                best = total if best is None else min(best, total)
    # The window that starts at the leftmost factory holds every stage.
    assert best is not None
    return best

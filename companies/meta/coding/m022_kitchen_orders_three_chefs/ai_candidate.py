"""Kitchen scheduling: assign the steps of several dishes to a small team of chefs.

The module offers a validity checker, a simple baseline, a fast heuristic for large
orders, an exact search for small orders, and a lower bound on the finish time.
A schedule is a list of (dish, step, chef, start, finish) tuples, sorted by start
time and then by chef number.
"""
from __future__ import annotations

import random
from collections import defaultdict
from collections.abc import Mapping, Sequence

Dish = Sequence[str]
Chef = Mapping[str, int]
ScheduledStep = tuple[int, int, int, int, int]
Plan = list[tuple[int, int]]


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate(dishes: Sequence[Dish], chefs: Sequence[Chef]) -> None:
    """Raise ValueError unless every time is a positive integer and every step is doable."""
    if not chefs:
        raise ValueError("at least one chef is required")
    known: set[str] = set()
    for chef in chefs:
        for station, seconds in chef.items():
            if not _is_int(seconds) or seconds <= 0:
                raise ValueError(f"invalid time {seconds!r} for station {station!r}")
            known.add(station)
    for dish in dishes:
        if isinstance(dish, str):
            raise ValueError("a dish must be a list of station names, not a string")
        for station in dish:
            if station not in known:
                raise ValueError(f"no chef can work at station {station!r}")


def _sorted_schedule(schedule: list[ScheduledStep]) -> list[ScheduledStep]:
    return sorted(schedule, key=lambda entry: (entry[3], entry[2]))


def _remaining_work(dishes: Sequence[Dish], chefs: Sequence[Chef]) -> list[list[int]]:
    """Return work[d][s], the smallest total time for steps s, s+1, ... of dish d."""
    fastest: dict[str, int] = {}
    for chef in chefs:
        for station, seconds in chef.items():
            fastest[station] = min(seconds, fastest.get(station, seconds))
    work = []
    for dish in dishes:
        suffix = [0]
        for station in reversed(dish):
            suffix.append(suffix[-1] + fastest[station])
        work.append(suffix[::-1])
    return work


def finish_time(schedule: Sequence[ScheduledStep]) -> int:
    """Return the finish time of the last step, or 0 for an empty schedule."""
    return max((entry[4] for entry in schedule), default=0)


def finish_time_floor(dishes: Sequence[Dish], chefs: Sequence[Chef]) -> int:
    """Return a finish time that no schedule can beat.

    It is the larger of the longest single dish and the average load per chef,
    rounded up, when every step takes its smallest time.
    """
    _validate(dishes, chefs)
    totals = [work[0] for work in _remaining_work(dishes, chefs)]
    longest_dish = max(totals, default=0)
    average_load = -(-sum(totals) // len(chefs))
    return max(longest_dish, average_load)


def is_valid_schedule(
    dishes: Sequence[Dish],
    chefs: Sequence[Chef],
    schedule: Sequence[ScheduledStep],
) -> bool:
    """Return True if the schedule cooks every step exactly once and breaks no rule."""
    _validate(dishes, chefs)
    slots: dict[tuple[int, int], tuple[int, int]] = {}
    shifts: dict[int, list[tuple[int, int]]] = defaultdict(list)
    for entry in schedule:
        if len(entry) != 5 or not all(_is_int(value) for value in entry):
            return False
        dish, step, chef, start, finish = entry
        if not (0 <= dish < len(dishes) and 0 <= step < len(dishes[dish])):
            return False
        if chef >= len(chefs) or start < 0:
            return False
        if (dish, step) in slots:
            return False
        if chefs[chef].get(dishes[dish][step]) != finish - start:
            return False
        slots[dish, step] = (start, finish)
        shifts[chef].append((start, finish))

    if len(slots) != sum(len(dish) for dish in dishes):
        return False
    for (dish, step), (start, _) in slots.items():
        if step > 0 and slots[dish, step - 1][1] > start:
            return False
    for shift in shifts.values():
        shift.sort()
        for (_, finish), (start, _) in zip(shift, shift[1:]):
            if finish > start:
                return False
    return True


def baseline_schedule(
    dishes: Sequence[Dish], chefs: Sequence[Chef]
) -> list[ScheduledStep]:
    """Plan one dish after another and give each step to its fastest chef.

    The lowest chef number wins a tie.
    """
    _validate(dishes, chefs)
    chef_free = [0] * len(chefs)
    schedule = []
    for d, dish in enumerate(dishes):
        dish_ready = 0
        for s, station in enumerate(dish):
            able = [c for c, chef in enumerate(chefs) if station in chef]
            c = min(able, key=lambda index: chefs[index][station])
            start = max(chef_free[c], dish_ready)
            finish = start + chefs[c][station]
            chef_free[c] = dish_ready = finish
            schedule.append((d, s, c, start, finish))
    return _sorted_schedule(schedule)


def _run_plan(
    dishes: Sequence[Dish], chefs: Sequence[Chef], plan: Plan
) -> list[ScheduledStep]:
    """Start every (dish, chef) entry of the plan as early as possible, in plan order."""
    chef_free = [0] * len(chefs)
    dish_ready = [0] * len(dishes)
    next_step = [0] * len(dishes)
    schedule = []
    for d, c in plan:
        s = next_step[d]
        start = max(chef_free[c], dish_ready[d])
        finish = start + chefs[c][dishes[d][s]]
        chef_free[c] = dish_ready[d] = finish
        next_step[d] = s + 1
        schedule.append((d, s, c, start, finish))
    return schedule


def _greedy_schedule(
    dishes: Sequence[Dish],
    chefs: Sequence[Chef],
    work: list[list[int]],
    critical_first: bool,
) -> list[ScheduledStep]:
    """Place one step at a time on the chef who would finish it first.

    With critical_first, the dish with the most work ahead goes next. Otherwise the
    step with the earliest finish goes next.
    """
    chef_free = [0] * len(chefs)
    dish_ready = [0] * len(dishes)
    next_step = [0] * len(dishes)
    active = {d for d, dish in enumerate(dishes) if dish}
    schedule = []
    while active:
        options = []
        for d in active:
            station = dishes[d][next_step[d]]
            finish, c = min(
                (max(chef_free[c], dish_ready[d]) + chef[station], c)
                for c, chef in enumerate(chefs)
                if station in chef
            )
            urgency = -(dish_ready[d] + work[d][next_step[d]])
            rank = (urgency, finish) if critical_first else (finish, urgency)
            options.append((rank, d, c, finish))
        _, d, c, finish = min(options)
        s = next_step[d]
        schedule.append((d, s, c, finish - chefs[c][dishes[d][s]], finish))
        chef_free[c] = dish_ready[d] = finish
        next_step[d] += 1
        if next_step[d] == len(dishes[d]):
            active.remove(d)
    return schedule


def _mutate(
    dishes: Sequence[Dish], chefs: Sequence[Chef], plan: Plan, rng: random.Random
) -> Plan:
    """Move one entry of the plan and give the step that lands there a random chef."""
    assigned: list[list[int]] = [[] for _ in dishes]
    for d, c in plan:
        assigned[d].append(c)
    order = [d for d, _ in plan]
    moved = order.pop(rng.randrange(len(order)))
    position = rng.randint(0, len(order))
    order.insert(position, moved)
    step = order[:position].count(moved)
    station = dishes[moved][step]
    assigned[moved][step] = rng.choice(
        [c for c, chef in enumerate(chefs) if station in chef]
    )
    queues = [iter(chosen) for chosen in assigned]
    return [(d, next(queues[d])) for d in order]


def improved_schedule(
    dishes: Sequence[Dish],
    chefs: Sequence[Chef],
    rounds: int = 1000,
    seed: int = 0,
) -> list[ScheduledStep]:
    """Return a good schedule for orders of any size.

    Two greedy rules that weigh queueing against speed replace the fixed chef choice
    of the baseline, and a seeded local search then refines the better result.
    """
    _validate(dishes, chefs)
    if not _is_int(rounds) or rounds < 0:
        raise ValueError("rounds must be a non-negative integer")
    work = _remaining_work(dishes, chefs)
    best = min(
        (_greedy_schedule(dishes, chefs, work, rule) for rule in (True, False)),
        key=finish_time,
    )
    best_time = finish_time(best)
    floor = finish_time_floor(dishes, chefs)
    plan = [(entry[0], entry[2]) for entry in _sorted_schedule(best)]
    rng = random.Random(seed)
    for _ in range(rounds):
        if best_time <= floor:
            break
        trial = _mutate(dishes, chefs, plan, rng)
        candidate = _run_plan(dishes, chefs, trial)
        candidate_time = finish_time(candidate)
        if candidate_time <= best_time:
            plan, best, best_time = trial, candidate, candidate_time
    return _sorted_schedule(best)


def _prune_dominated(
    states: dict[tuple[int, ...], int], chef_count: int
) -> dict[tuple[int, ...], int]:
    """Keep only the states that no other state with the same progress dominates."""
    kept: dict[tuple[int, ...], int] = {}
    frontier: list[tuple[int, ...]] = []
    for state in sorted(states):
        free = state[:chef_count]
        if any(all(a <= b for a, b in zip(other, free)) for other in frontier):
            continue
        frontier.append(free)
        kept[state] = states[state]
    return kept


def _lower_bound(
    free: Sequence[int],
    ready: Sequence[int],
    progress: Sequence[int],
    work: list[list[int]],
) -> int:
    """Return a finish time that no completion of a partial schedule can beat."""
    left = [work[d][s] for d, s in enumerate(progress)]
    by_dish = max(r + w for r, w in zip(ready, left))
    by_load = -(-(sum(free) + sum(left)) // len(free))
    return max(max(free), by_dish, by_load)


def optimal_schedule(
    dishes: Sequence[Dish], chefs: Sequence[Chef]
) -> list[ScheduledStep]:
    """Return a schedule with the earliest possible finish time, for small orders.

    The search places steps in order of start time. It works layer by layer on states
    of chef free times and dish ready times, and it uses the heuristic schedule as the
    first upper bound.
    """
    incumbent = improved_schedule(dishes, chefs)
    best_time = finish_time(incumbent)
    if best_time <= finish_time_floor(dishes, chefs):
        return incumbent

    work = _remaining_work(dishes, chefs)
    m, n = len(chefs), len(dishes)
    total_steps = sum(len(dish) for dish in dishes)
    trail: list[tuple[int, int, int]] = []
    best_leaf = -1
    layer: dict[tuple[int, ...], dict[tuple[int, ...], int]] = {
        (0,) * n: {(0,) * (m + n): -1}
    }
    for placed in range(1, total_steps + 1):
        next_layer: dict[tuple[int, ...], dict[tuple[int, ...], int]] = defaultdict(dict)
        for progress, states in layer.items():
            open_dishes = [d for d in range(n) if progress[d] < len(dishes[d])]
            for state, parent in _prune_dominated(states, m).items():
                for d in open_dishes:
                    station = dishes[d][progress[d]]
                    done = progress[:d] + (progress[d] + 1,) + progress[d + 1:]
                    for c, chef in enumerate(chefs):
                        if station not in chef:
                            continue
                        start = max(state[c], state[m + d])
                        finish = start + chef[station]
                        free = [max(value, start) for value in state[:m]]
                        free[c] = finish
                        ready = [
                            max(value, start) if done[k] < len(dishes[k]) else 0
                            for k, value in enumerate(state[m:])
                        ]
                        if done[d] < len(dishes[d]):
                            ready[d] = finish
                        if _lower_bound(free, ready, done, work) >= best_time:
                            continue
                        trail.append((parent, d, c))
                        next_layer[done][tuple(free + ready)] = len(trail) - 1
                        if placed == total_steps:
                            best_time = max(free)
                            best_leaf = len(trail) - 1
        layer = next_layer

    if best_leaf < 0:
        return incumbent
    plan: Plan = []
    node = best_leaf
    while node >= 0:
        node, d, c = trail[node]
        plan.append((d, c))
    plan.reverse()
    return _sorted_schedule(_run_plan(dishes, chefs, plan))


def simulate_plan(
    dishes: Sequence[Dish],
    chefs: Sequence[Chef],
    plan: Sequence[tuple[int, int]],
) -> list[ScheduledStep]:
    """Return the schedule that results from a list of (dish, chef) decisions.

    The j-th entry that names a dish places step j of that dish. Entries are
    placed in the given order, and each step starts as soon as its chef and its
    dish are both free. Raise ValueError for bad input, for a dish or chef
    number out of range, for a chef without the needed station, and for a plan
    that does not place every step exactly once.
    """
    _validate(dishes, chefs)
    placed = [0] * len(dishes)
    for entry in plan:
        if len(entry) != 2 or not all(_is_int(value) for value in entry):
            raise ValueError(f"bad plan entry: {entry!r}")
        d, c = entry
        # Both ends are checked, because -1 would index from the end.
        if not 0 <= d < len(dishes) or not 0 <= c < len(chefs):
            raise ValueError(f"dish or chef number out of range: {entry!r}")
        if placed[d] == len(dishes[d]) or dishes[d][placed[d]] not in chefs[c]:
            raise ValueError(f"this entry cannot be placed: {entry!r}")
        placed[d] += 1
    if placed != [len(dish) for dish in dishes]:
        raise ValueError("the plan leaves steps out")
    return _sorted_schedule(_run_plan(dishes, chefs, plan))


def best_reordering(
    dishes: Sequence[Dish], chefs: Sequence[Chef]
) -> list[ScheduledStep]:
    """Return the earliest finishing schedule that keeps the baseline's chefs.

    Every step stays with the chef that baseline_schedule gives it. Only the
    times may change. This is meant for small orders. Raise ValueError for bad
    input.
    """
    _validate(dishes, chefs)
    fastest: dict[str, tuple[int, int]] = {}
    for c, chef in enumerate(chefs):
        for station, seconds in chef.items():
            fastest[station] = min((seconds, c), fastest.get(station, (seconds, c)))
    # A chef keeps only the stations that the baseline would give to them.
    own = [
        {station: seconds for station, seconds in chef.items() if fastest[station][1] == c}
        for c, chef in enumerate(chefs)
    ]
    return optimal_schedule(dishes, own)

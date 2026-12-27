"""m022: schedule the steps of several dishes across a few chefs.

A dish is a list of station names, for example ["chop", "fry"].
A chef is a mapping from station name to the seconds that chef needs there.
A schedule is a list of tuples (dish, step, chef, start, finish) that is
sorted by start time and then by chef number. All numbers count from 0.
"""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence

Dish = Sequence[str]
Chef = Mapping[str, int]
ScheduledStep = tuple[int, int, int, int, int]


def _is_int(value: object) -> bool:
    """Accept plain integers and reject True and False."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_input(dishes: Sequence[Dish], chefs: Sequence[Chef]) -> None:
    if not chefs:
        raise ValueError("at least one chef is needed")
    for chef in chefs:
        for station, seconds in chef.items():
            if not _is_int(seconds) or seconds <= 0:
                raise ValueError(f"bad time for station {station!r}: {seconds!r}")
    for dish in dishes:
        if isinstance(dish, str):
            raise ValueError("a dish must be a list of station names")
        for station in dish:
            if not any(station in chef for chef in chefs):
                raise ValueError(f"no chef can work at station {station!r}")


def _in_time_order(schedule: list[ScheduledStep]) -> list[ScheduledStep]:
    return sorted(schedule, key=lambda item: (item[3], item[2]))


def _fastest_tails(dishes: Sequence[Dish], chefs: Sequence[Chef]) -> list[list[int]]:
    """tails[d][s] is the fastest possible time for steps s, s+1, ... of dish d."""
    tails = []
    for dish in dishes:
        tail = [0] * (len(dish) + 1)
        for step in range(len(dish) - 1, -1, -1):
            fastest = min(chef[dish[step]] for chef in chefs if dish[step] in chef)
            tail[step] = tail[step + 1] + fastest
        tails.append(tail)
    return tails


def finish_time(schedule: Sequence[ScheduledStep]) -> int:
    """Return the time at which the last step finishes, or 0 for no steps."""
    return max((item[4] for item in schedule), default=0)


def is_valid_schedule(
    dishes: Sequence[Dish],
    chefs: Sequence[Chef],
    schedule: Sequence[ScheduledStep],
) -> bool:
    """Return True when the schedule cooks the whole order and breaks no rule.

    The entries are tuples of five values and may come in any order. A schedule
    that breaks a rule returns False. Raise ValueError when the dishes or the
    chefs are bad input.
    """
    _check_input(dishes, chefs)
    times: dict[tuple[int, int], tuple[int, int]] = {}
    by_chef: list[list[tuple[int, int]]] = [[] for _ in chefs]
    for item in schedule:
        if len(item) != 5 or not all(_is_int(value) for value in item):
            return False
        dish, step, chef, start, finish = item
        # Range checks come first, because -1 would index from the end.
        if not 0 <= dish < len(dishes) or not 0 <= step < len(dishes[dish]):
            return False
        if not 0 <= chef < len(chefs) or start < 0 or (dish, step) in times:
            return False
        seconds = chefs[chef].get(dishes[dish][step])
        if seconds is None or finish - start != seconds:
            return False
        times[dish, step] = (start, finish)
        by_chef[chef].append((start, finish))

    if len(times) != sum(len(dish) for dish in dishes):
        return False
    for (dish, step), (start, _) in times.items():
        if step > 0 and times[dish, step - 1][1] > start:
            return False
    for jobs in by_chef:
        jobs.sort()
        if any(first[1] > second[0] for first, second in zip(jobs, jobs[1:])):
            return False
    return True


def baseline_schedule(
    dishes: Sequence[Dish], chefs: Sequence[Chef]
) -> list[ScheduledStep]:
    """Return the schedule that the simple rule in the question produces.

    Take the dishes in the given order, and finish planning one dish before the
    next. Give each step to the chef with the smallest time for it, and to the
    lowest chef number on a tie. A step starts when its chef has finished all
    work given to them so far and the previous step of its dish is done.
    Raise ValueError for bad input.
    """
    _check_input(dishes, chefs)
    free = [0] * len(chefs)
    schedule = []
    for d, dish in enumerate(dishes):
        ready = 0
        for s, station in enumerate(dish):
            seconds, c = min(
                (chef[station], c) for c, chef in enumerate(chefs) if station in chef
            )
            start = max(free[c], ready)
            ready = free[c] = start + seconds
            schedule.append((d, s, c, start, ready))
    return _in_time_order(schedule)


def _build(
    dishes: Sequence[Dish], chefs: Sequence[Chef], plan: Sequence[tuple[int, int]]
) -> list[ScheduledStep]:
    """Turn a plan into times. Each plan entry is (dish, chef for its next step)."""
    free = [0] * len(chefs)
    ready = [0] * len(dishes)
    progress = [0] * len(dishes)
    schedule = []
    for d, c in plan:
        s = progress[d]
        start = max(free[c], ready[d])
        finish = start + chefs[c][dishes[d][s]]
        free[c] = ready[d] = finish
        progress[d] += 1
        schedule.append((d, s, c, start, finish))
    return schedule


def _greedy(
    dishes: Sequence[Dish],
    chefs: Sequence[Chef],
    tails: list[list[int]],
    longest_dish_first: bool,
) -> list[ScheduledStep]:
    """Repeatedly place the next step of some dish at its earliest finish.

    One rule prefers the dish with the most work left. The other rule prefers
    the step that can finish first.
    """
    free = [0] * len(chefs)
    ready = [0] * len(dishes)
    progress = [0] * len(dishes)
    schedule = []
    for _ in range(sum(len(dish) for dish in dishes)):
        best = None
        for d, dish in enumerate(dishes):
            s = progress[d]
            if s == len(dish):
                continue
            finish, c = min(
                (max(free[c], ready[d]) + chef[dish[s]], c)
                for c, chef in enumerate(chefs)
                if dish[s] in chef
            )
            left = -(ready[d] + tails[d][s])
            key = (left, finish, d) if longest_dish_first else (finish, left, d)
            if best is None or key < best[0]:
                best = (key, d, s, c, finish)
        assert best is not None
        _, d, s, c, finish = best
        schedule.append((d, s, c, finish - chefs[c][dishes[d][s]], finish))
        free[c] = ready[d] = finish
        progress[d] += 1
    return schedule


def improved_schedule(
    dishes: Sequence[Dish],
    chefs: Sequence[Chef],
    rounds: int = 1000,
    seed: int = 0,
) -> list[ScheduledStep]:
    """Return a valid schedule that never finishes later than the baseline.

    A larger value of rounds allows more work on a better answer. The same
    arguments return the same schedule. The answer may miss the best finish
    time. Raise ValueError for bad input or a negative number of rounds.
    """
    _check_input(dishes, chefs)
    if not _is_int(rounds) or rounds < 0:
        raise ValueError("rounds must be an integer that is at least 0")
    tails = _fastest_tails(dishes, chefs)
    best = min(
        baseline_schedule(dishes, chefs),
        _greedy(dishes, chefs, tails, longest_dish_first=True),
        _greedy(dishes, chefs, tails, longest_dish_first=False),
        key=finish_time,
    )
    best_time = finish_time(best)
    floor = finish_time_floor(dishes, chefs)
    # Sorting by start time keeps every dish and every chef in order.
    plan = [(d, c) for d, _, c, _, _ in _in_time_order(best)]
    rng = random.Random(seed)
    for _ in range(rounds):
        if best_time == floor:  # nothing can finish earlier than the floor
            break
        trial = _neighbor(dishes, chefs, plan, rng)
        candidate = _build(dishes, chefs, trial)
        candidate_time = finish_time(candidate)
        if candidate_time <= best_time:  # equal moves help to leave a plateau
            plan, best, best_time = trial, candidate, candidate_time
    return _in_time_order(best)


def _neighbor(
    dishes: Sequence[Dish],
    chefs: Sequence[Chef],
    plan: Sequence[tuple[int, int]],
    rng: random.Random,
) -> list[tuple[int, int]]:
    """Move one plan entry, then give the step that lands there a random chef.

    All other steps keep their chefs. The j-th entry of a dish always means its
    step j, so every neighbor still respects the step order inside each dish.
    """
    chef_of: list[list[int]] = [[] for _ in dishes]
    for d, c in plan:
        chef_of[d].append(c)
    order = [d for d, _ in plan]
    moved = order.pop(rng.randrange(len(order)))
    place = rng.randrange(len(order) + 1)
    order.insert(place, moved)
    step = order[:place].count(moved)
    station = dishes[moved][step]
    able = [c for c, chef in enumerate(chefs) if station in chef]
    chef_of[moved][step] = rng.choice(able)
    next_chef = [iter(chosen) for chosen in chef_of]
    return [(d, next(next_chef[d])) for d in order]


def _keep_undominated(
    states: dict[tuple[int, ...], int],
) -> dict[tuple[int, ...], int]:
    """Drop every state that is at least as late as another one everywhere."""
    kept: dict[tuple[int, ...], int] = {}
    # A state can only be dominated by one that sorts before it.
    for state in sorted(states):
        if not any(all(a <= b for a, b in zip(other, state)) for other in kept):
            kept[state] = states[state]
    return kept


def optimal_schedule(
    dishes: Sequence[Dish], chefs: Sequence[Chef]
) -> list[ScheduledStep]:
    """Return a valid schedule with the earliest possible finish time.

    This is meant for small orders. Any schedule with that finish time is
    accepted. Raise ValueError for bad input.
    """
    incumbent = improved_schedule(dishes, chefs)
    best_time = finish_time(incumbent)
    if best_time == finish_time_floor(dishes, chefs):
        return incumbent
    tails = _fastest_tails(dishes, chefs)
    chef_count = len(chefs)

    # nodes[i] = (index of the previous node, dish, chef) rebuilds the plan.
    nodes: list[tuple[int, int, int]] = []
    # One layer holds all states with the same number of placed steps. A state
    # is (time each chef is free) + (time each dish is ready).
    layer: dict[tuple[int, ...], dict[tuple[int, ...], int]] = {
        (0,) * len(dishes): {(0,) * (chef_count + len(dishes)): -1}
    }
    best_node = -1
    total_steps = sum(len(dish) for dish in dishes)
    for placed in range(1, total_steps + 1):
        following: dict[tuple[int, ...], dict[tuple[int, ...], int]] = {}
        for progress, states in layer.items():
            for state, node in _keep_undominated(states).items():
                for d, dish in enumerate(dishes):
                    s = progress[d]
                    if s == len(dish):
                        continue
                    for c, chef in enumerate(chefs):
                        if dish[s] not in chef:
                            continue
                        start = max(state[c], state[chef_count + d])
                        finish = start + chef[dish[s]]
                        # Steps are placed in order of start time, so no later
                        # step can use the time before this start.
                        times = [max(value, start) for value in state]
                        times[c] = times[chef_count + d] = finish
                        done = progress[:d] + (s + 1,) + progress[d + 1 :]
                        for k in range(len(dishes)):
                            if done[k] == len(dishes[k]):
                                times[chef_count + k] = 0  # no longer matters
                        if _bound(times, chef_count, done, tails) >= best_time:
                            continue
                        nodes.append((node, d, c))
                        if placed == total_steps:
                            best_time = max(times[:chef_count])
                            best_node = len(nodes) - 1
                        following.setdefault(done, {})[tuple(times)] = len(nodes) - 1
        layer = following

    if best_node < 0:
        return incumbent
    plan = []
    while best_node >= 0:
        best_node, d, c = nodes[best_node]
        plan.append((d, c))
    return _in_time_order(_build(dishes, chefs, plan[::-1]))


def _bound(
    times: list[int],
    chef_count: int,
    progress: tuple[int, ...],
    tails: list[list[int]],
) -> int:
    """Return a time that no completion of this partial schedule can beat."""
    free = times[:chef_count]
    left = [tails[d][s] for d, s in enumerate(progress)]
    by_dish = max(times[chef_count + d] + work for d, work in enumerate(left))
    by_load = -(-(sum(free) + sum(left)) // chef_count)
    return max(max(free), by_dish, by_load)


def finish_time_floor(dishes: Sequence[Dish], chefs: Sequence[Chef]) -> int:
    """Return the larger of two numbers, using each step's smallest time.

    The first number is the largest total over the steps of any one dish. The
    second is the total over all steps divided by the number of chefs, rounded
    up. Return 0 for an order with no steps. Raise ValueError for bad input.
    """
    _check_input(dishes, chefs)
    totals = [tail[0] for tail in _fastest_tails(dishes, chefs)]
    return max(max(totals, default=0), -(-sum(totals) // len(chefs)))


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
    _check_input(dishes, chefs)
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
    return _in_time_order(_build(dishes, chefs, plan))


def best_reordering(
    dishes: Sequence[Dish], chefs: Sequence[Chef]
) -> list[ScheduledStep]:
    """Return the earliest finishing schedule that keeps the baseline's chefs.

    Every step stays with the chef that baseline_schedule gives it. Only the
    times may change. This is meant for small orders. Raise ValueError for bad
    input.
    """
    _check_input(dishes, chefs)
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

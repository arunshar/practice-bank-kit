"""m034: Cooking steps on typed workstations.

Steps are numbered 0, 1, 2, ... across all dishes in reading order. A prerequisite is one
of these numbers, so it may point into another dish. A workstation is named by its type and
an index, such as ("oven", 0).
"""
from __future__ import annotations

import heapq
from collections import deque
from typing import Dict, List, Mapping, NamedTuple, Optional, Sequence, Tuple

Workstation = Tuple[str, int]
Pair = Tuple[int, int]


class Step(NamedTuple):
    """One cooking step."""

    station_type: str
    duration: int
    prerequisites: Tuple[int, ...] = ()


class Assignment(NamedTuple):
    """One row of a schedule. The step holds the workstation during [start, end)."""

    step_id: int
    workstation: Workstation
    start: int
    end: int


class SearchLimitError(RuntimeError):
    """Raised when the exact minimum was not proved within the allowed effort."""


EXACT_STEP_LIMIT = 40
DEFAULT_MAX_STATES = 50_000


# ---------------------------------------------------------------- input checks and graph

def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _flatten(dishes: Sequence[Sequence[Step]], counts: Mapping[str, int]) -> List[Step]:
    """Number the steps, check every field, and drop repeated prerequisites."""
    for station_type, count in counts.items():
        if not _is_int(count) or count < 0:
            raise ValueError(f"bad workstation count for {station_type!r}: {count!r}")
    steps = [step for dish in dishes for step in dish]
    total = len(steps)
    clean = []
    for step_id, step in enumerate(steps):
        if not _is_int(step.duration) or step.duration < 1:
            raise ValueError(f"step {step_id}: the duration must be a positive integer")
        for before in step.prerequisites:
            if not _is_int(before) or not 0 <= before < total:
                raise ValueError(f"step {step_id}: unknown prerequisite {before!r}")
        clean.append(Step(step.station_type, step.duration,
                          tuple(dict.fromkeys(step.prerequisites))))
    return clean


def _successors(steps: Sequence[Step]) -> List[List[int]]:
    after: List[List[int]] = [[] for _ in steps]
    for step_id, step in enumerate(steps):
        for before in step.prerequisites:
            after[before].append(step_id)
    return after


def _topological_order(steps: Sequence[Step], after: Sequence[Sequence[int]]) -> Optional[List[int]]:
    """Kahn's algorithm. None means that the prerequisites contain a cycle."""
    waiting_for = [len(step.prerequisites) for step in steps]
    order = [i for i, missing in enumerate(waiting_for) if missing == 0]
    for current in order:  # the list grows while we read it, so it is also the queue
        for nxt in after[current]:
            waiting_for[nxt] -= 1
            if waiting_for[nxt] == 0:
                order.append(nxt)
    return order if len(order) == len(steps) else None


def _feasible_order(steps: Sequence[Step], counts: Mapping[str, int],
                    after: Sequence[Sequence[int]]) -> Optional[List[int]]:
    if any(counts.get(step.station_type, 0) == 0 for step in steps):
        return None
    return _topological_order(steps, after)


def _tails(steps: Sequence[Step], order: Sequence[int], after: Sequence[Sequence[int]]) -> List[int]:
    """tail[i] is the longest chain of work that starts with step i, step i included."""
    tail = [0] * len(steps)
    for i in reversed(order):
        tail[i] = steps[i].duration + max((tail[j] for j in after[i]), default=0)
    return tail


# ---------------------------------------------------------------- part 1

def can_finish(dishes: Sequence[Sequence[Step]], counts: Mapping[str, int]) -> bool:
    """Part 1: Return True when every step can be completed, and False otherwise."""
    steps = _flatten(dishes, counts)
    return _feasible_order(steps, counts, _successors(steps)) is not None


# ---------------------------------------------------------------- bounds and the fast schedule

def _lower_bound(steps: Sequence[Step], counts: Mapping[str, int], tail: Sequence[int]) -> int:
    work: Dict[str, int] = {}
    for step in steps:
        work[step.station_type] = work.get(step.station_type, 0) + step.duration
    per_type = (-(-total // counts[kind]) for kind, total in work.items())
    return max(max(tail, default=0), max(per_type, default=0))


def _list_schedule(steps: Sequence[Step], counts: Mapping[str, int],
                   after: Sequence[Sequence[int]], tail: Sequence[int]) -> List[Assignment]:
    """Event simulation. An idle workstation takes the ready step with the longest tail."""
    per_type: Dict[str, int] = {}
    for step in steps:
        per_type[step.station_type] = per_type.get(step.station_type, 0) + 1
    # A type never needs more workstations than it has steps, so a huge count costs nothing.
    idle = {kind: list(range(min(counts[kind], needed))) for kind, needed in per_type.items()}
    ready: Dict[str, List[Tuple[int, int]]] = {kind: [] for kind in per_type}
    waiting_for = [len(step.prerequisites) for step in steps]
    for i, step in enumerate(steps):
        if waiting_for[i] == 0:
            heapq.heappush(ready[step.station_type], (-tail[i], i))

    rows: List[Optional[Assignment]] = [None] * len(steps)
    running: List[Tuple[int, int]] = []  # (end time, step id)
    now = 0
    touched = set(per_type)  # only these types can start something at this moment
    while True:
        for kind in touched:
            while idle[kind] and ready[kind]:
                _, i = heapq.heappop(ready[kind])
                index = heapq.heappop(idle[kind])
                end = now + steps[i].duration
                rows[i] = Assignment(i, (kind, index), now, end)
                heapq.heappush(running, (end, i))
        if not running:
            break
        now = running[0][0]
        touched = set()
        # Release everything that ends now before any new step starts.
        while running and running[0][0] == now:
            _, i = heapq.heappop(running)
            kind = steps[i].station_type
            heapq.heappush(idle[kind], rows[i].workstation[1])
            touched.add(kind)
            for j in after[i]:
                waiting_for[j] -= 1
                if waiting_for[j] == 0:
                    heapq.heappush(ready[steps[j].station_type], (-tail[j], j))
                    touched.add(steps[j].station_type)
    return [row for row in rows if row is not None]


def _length(rows: Sequence[Assignment]) -> int:
    return max((row.end for row in rows), default=0)


# ---------------------------------------------------------------- part 2, exact search

def _exact_schedule(steps: Sequence[Step], counts: Mapping[str, int], order: Sequence[int],
                    after: Sequence[Sequence[int]], tail: Sequence[int],
                    max_states: int) -> List[Assignment]:
    """Branch and bound over the order in which steps are placed.

    The next step goes to the workstation of its type that is free first. Sorting the steps of
    a best schedule by start time gives one order that this search tries, so it is exact.
    """
    best = _list_schedule(steps, counts, after, tail)
    best_length = _length(best)
    floor = _lower_bound(steps, counts, tail)
    if best_length == floor:
        return best
    total = len(steps)
    if total > EXACT_STEP_LIMIT:
        raise SearchLimitError(f"{total} steps are too many for the exact search")

    kinds = sorted({step.station_type for step in steps})
    kind_of = [kinds.index(step.station_type) for step in steps]
    used = [sum(1 for k in kind_of if k == kind) for kind in range(len(kinds))]
    free = [[0] * min(counts[name], used[kind]) for kind, name in enumerate(kinds)]
    left = [sum(steps[i].duration for i in range(total) if kind_of[i] == kind)
            for kind in range(len(kinds))]
    end: List[Optional[int]] = [None] * total
    rows: List[Assignment] = []
    seen = set()
    states = 0

    def explore() -> None:
        nonlocal best, best_length, states
        if len(rows) == total:
            length = _length(rows)
            if length < best_length:
                best, best_length = sorted(rows), length
            return
        # Two orders that reach the same picture have the same futures.
        live = tuple(end[i] if end[i] is None or any(end[j] is None for j in after[i]) else -1
                     for i in range(total))
        key = (live, tuple(tuple(sorted(times)) for times in free), _length(rows))
        if key in seen:
            return
        seen.add(key)
        states += 1
        if states > max_states:
            raise SearchLimitError(f"no proof within {max_states} states")

        # Bound 1: every open step waits for its prerequisites and a free workstation.
        # Bound 2: each type has to fit its open work after the current free times.
        earliest = [0] * total
        bound = _length(rows)
        for i in order:
            if end[i] is not None:
                earliest[i] = end[i] - steps[i].duration
                continue
            earliest[i] = max(min(free[kind_of[i]]),
                              max((earliest[p] + steps[p].duration
                                   for p in steps[i].prerequisites), default=0))
            bound = max(bound, earliest[i] + tail[i])
        for kind, times in enumerate(free):
            if left[kind]:
                bound = max(bound, -(-(sum(times) + left[kind]) // len(times)))
        if bound >= best_length:
            return

        choices = [i for i in range(total)
                   if end[i] is None and all(end[p] is not None for p in steps[i].prerequisites)]
        choices.sort(key=lambda i: (earliest[i], -tail[i], i))
        for i in choices:
            kind, start = kind_of[i], earliest[i]
            times = free[kind]
            index = times.index(min(times))
            old = times[index]
            times[index] = end[i] = start + steps[i].duration
            left[kind] -= steps[i].duration
            rows.append(Assignment(i, (kinds[kind], index), start, times[index]))
            explore()
            rows.pop()
            left[kind] += steps[i].duration
            times[index], end[i] = old, None
            if best_length == floor:
                return

    explore()
    return best


def minimum_makespan(dishes: Sequence[Sequence[Step]], counts: Mapping[str, int],
                     max_states: int = DEFAULT_MAX_STATES) -> int:
    """Part 2: Return the smallest possible finish moment, or -1 when no schedule exists.

    Raises SearchLimitError when the value could not be proved. It never returns a guess.
    """
    rows = build_schedule(dishes, counts, exact=True, max_states=max_states)
    return -1 if rows is None else _length(rows)


def makespan_lower_bound(dishes: Sequence[Sequence[Step]], counts: Mapping[str, int]) -> int:
    """Return a value that no valid schedule can beat, or -1 when no schedule exists.

    It is the larger of the longest prerequisite chain and, over the types, the work of the
    type divided by its workstation count and rounded up.
    """
    steps = _flatten(dishes, counts)
    after = _successors(steps)
    order = _feasible_order(steps, counts, after)
    return -1 if order is None else _lower_bound(steps, counts, _tails(steps, order, after))


# ---------------------------------------------------------------- part 3

def build_schedule(dishes: Sequence[Sequence[Step]], counts: Mapping[str, int],
                   exact: bool = False,
                   max_states: int = DEFAULT_MAX_STATES) -> Optional[List[Assignment]]:
    """Part 3: Return one valid schedule with row i for step i, or None when none exists.

    With exact=True the schedule has the smallest makespan, or SearchLimitError is raised.
    """
    steps = _flatten(dishes, counts)
    after = _successors(steps)
    order = _feasible_order(steps, counts, after)
    if order is None:
        return None
    tail = _tails(steps, order, after)
    if exact:
        return _exact_schedule(steps, counts, order, after, tail, max_states)
    return _list_schedule(steps, counts, after, tail)


# ---------------------------------------------------------------- part 4

def _check_ids(total: int, same_station: Sequence[Sequence[int]],
               back_to_back: Sequence[Pair]) -> None:
    for pair in back_to_back:
        if len(pair) != 2:
            raise ValueError("a back-to-back entry needs exactly two steps")
    for group in [*same_station, *back_to_back]:
        for i in group:
            if not _is_int(i) or not 0 <= i < total:
                raise ValueError(f"unknown step {i!r} in an extra constraint")


def _station_units(total: int, same_station: Sequence[Sequence[int]]) -> List[int]:
    """Give each step a unit number. Steps in one unit must share a workstation."""
    links: List[List[int]] = [[] for _ in range(total)]
    for group in same_station:
        for a, b in zip(group, group[1:]):
            links[a].append(b)
            links[b].append(a)
    unit = [-1] * total
    count = 0
    for first in range(total):
        if unit[first] != -1:
            continue
        unit[first] = count
        queue = deque([first])
        while queue:
            for nxt in links[queue.popleft()]:
                if unit[nxt] == -1:
                    unit[nxt] = count
                    queue.append(nxt)
        count += 1
    return unit


def _push_starts(starts: Sequence[int], gaps: Sequence[Tuple[int, int, int]]) -> Optional[List[int]]:
    """Raise the starts until start[b] >= start[a] + gap holds for all gaps. None on a conflict."""
    result = list(starts)
    for _ in range(len(result) + 1):
        changed = False
        for a, b, gap in gaps:
            if result[a] + gap > result[b]:
                result[b] = result[a] + gap
                changed = True
        if not changed:
            return result
    return None  # the values still grow, so the gaps contain a cycle of positive length


def constrained_schedule(dishes: Sequence[Sequence[Step]], counts: Mapping[str, int],
                         same_station: Sequence[Sequence[int]] = (),
                         back_to_back: Sequence[Pair] = (),
                         max_states: int = DEFAULT_MAX_STATES) -> Optional[List[Assignment]]:
    """Part 4: Return a schedule with the smallest makespan, or None when none exists.

    Each group in same_station uses one workstation. For each (a, b) in back_to_back, step b
    starts exactly when step a ends. SearchLimitError is raised when there is no proof.
    """
    steps = _flatten(dishes, counts)
    total = len(steps)
    _check_ids(total, same_station, back_to_back)
    after = _successors(steps)
    order = _feasible_order(steps, counts, after)
    if order is None:
        return None
    unit = _station_units(total, same_station)
    members: List[List[int]] = [[] for _ in range(max(unit, default=-1) + 1)]
    for i in range(total):
        members[unit[i]].append(i)
    if any(steps[i].station_type != steps[group[0]].station_type for group in members for i in group):
        return None
    if total > EXACT_STEP_LIMIT:
        raise SearchLimitError(f"{total} steps are too many for the exact search")

    floor = _lower_bound(steps, counts, _tails(steps, order, after))
    gaps = [(p, i, steps[p].duration) for i, step in enumerate(steps) for p in step.prerequisites]
    for a, b in back_to_back:  # two opposite gaps force start[b] == start[a] + duration[a]
        gaps.append((a, b, steps[a].duration))
        gaps.append((b, a, -steps[a].duration))
    # Large units first, because they restrict the rest the most.
    unit_order = sorted(range(len(members)),
                        key=lambda u: (-sum(steps[i].duration for i in members[u]), u))

    best: Optional[List[Assignment]] = None
    best_length: Optional[int] = None
    states = 0
    # A state holds the starts, the gaps and the workstation index of the first placed units.
    stack = [([0] * total, tuple(gaps), ())]
    while stack:
        old_starts, state_gaps, chosen = stack.pop()
        states += 1
        if states > max_states:
            raise SearchLimitError(f"no proof within {max_states} states")
        starts = _push_starts(old_starts, state_gaps)
        if starts is None:
            continue
        length = max((starts[i] + steps[i].duration for i in range(total)), default=0)
        if best_length is not None and length >= best_length:
            continue

        stations: Dict[Workstation, List[int]] = {}
        for u, index in zip(unit_order, chosen):
            for i in members[u]:
                stations.setdefault((steps[i].station_type, index), []).append(i)
        if best_length is not None and any(
                sum(steps[i].duration for i in group) >= best_length for group in stations.values()):
            continue

        clash = next(((a, b) for group in stations.values()
                      for x, a in enumerate(group) for b in group[x + 1:]
                      if starts[a] < starts[b] + steps[b].duration
                      and starts[b] < starts[a] + steps[a].duration), None)
        if clash is not None:
            a, b = clash if starts[clash[0]] <= starts[clash[1]] else clash[::-1]
            # One of the two must come first. The second push is explored first.
            stack.append((starts, state_gaps + ((b, a, steps[b].duration),), chosen))
            stack.append((starts, state_gaps + ((a, b, steps[a].duration),), chosen))
        elif len(chosen) < len(unit_order):
            kind = steps[members[unit_order[len(chosen)]][0]].station_type
            opened = 1 + max((index for (name, index) in stations if name == kind), default=-1)
            # Unused workstations of one type are identical, so trying one new one is enough.
            for index in reversed(range(min(counts[kind], opened + 1))):
                stack.append((starts, state_gaps, chosen + (index,)))
        else:
            index_of = {i: index for u, index in zip(unit_order, chosen) for i in members[u]}
            best = [Assignment(i, (steps[i].station_type, index_of[i]), starts[i],
                               starts[i] + steps[i].duration) for i in range(total)]
            best_length = length
            if length == floor:
                break
    return best


def constrained_makespan(dishes: Sequence[Sequence[Step]], counts: Mapping[str, int],
                         same_station: Sequence[Sequence[int]] = (),
                         back_to_back: Sequence[Pair] = (),
                         max_states: int = DEFAULT_MAX_STATES) -> int:
    """Part 4: Return the smallest makespan under the extra rules, or -1 when none exists."""
    rows = constrained_schedule(dishes, counts, same_station, back_to_back, max_states)
    return -1 if rows is None else _length(rows)


# ---------------------------------------------------------------- checker

def is_valid_schedule(dishes: Sequence[Sequence[Step]], counts: Mapping[str, int],
                      rows: Sequence[Assignment],
                      same_station: Sequence[Sequence[int]] = (),
                      back_to_back: Sequence[Pair] = ()) -> bool:
    """Return True when the rows cover every step exactly once and obey every rule.

    Step numbers, workstation numbers and times must be integers.
    """
    steps = _flatten(dishes, counts)
    _check_ids(len(steps), same_station, back_to_back)
    # A fractional index such as ("A", 0.5) would otherwise pass as an extra workstation.
    if not all(_is_int(value) for row in rows
               for value in (row.step_id, row.workstation[1], row.start, row.end)):
        return False
    if sorted(row.step_id for row in rows) != list(range(len(steps))):
        return False
    by_step = sorted(rows)
    by_station: Dict[Workstation, List[Tuple[int, int]]] = {}
    for step, row in zip(steps, by_step):
        kind, index = row.workstation
        if kind != step.station_type or not 0 <= index < counts.get(kind, 0):
            return False
        if row.start < 0 or row.end != row.start + step.duration:
            return False
        if any(by_step[p].end > row.start for p in step.prerequisites):
            return False
        by_station.setdefault(row.workstation, []).append((row.start, row.end))
    for spans in by_station.values():
        spans.sort()
        if any(first[1] > second[0] for first, second in zip(spans, spans[1:])):
            return False
    if any(len({by_step[i].workstation for i in group}) > 1 for group in same_station):
        return False
    return all(by_step[a].end == by_step[b].start for a, b in back_to_back)

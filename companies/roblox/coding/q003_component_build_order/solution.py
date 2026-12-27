"""q003: build order from dependency declarations with a fixed tie-break.

A row ["hair", "head"] means that "hair" depends on "head", so "head" is built first.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from heapq import heapify, heappop, heappush

TIE_RULES = ("row", "first_seen", "name")
RELEASE_RULES = ("wave", "immediate")


# ---------------------------------------------------------------- shared helpers


def _dependencies_by_component(declarations: Sequence[Sequence[str]]) -> dict[str, dict[str, None]]:
    """Map each declared component to its distinct dependencies, both in input order.

    A dict with None values acts as an ordered set. A second row for the same component adds
    to the first one, and the component keeps the position of its first row.
    """
    needs: dict[str, dict[str, None]] = {}
    for row in declarations:
        # A bare string would otherwise be read as a row of one-letter names.
        if not isinstance(row, (list, tuple)) or not row:
            raise ValueError(f"each declaration must be a non-empty list of names, got {row!r}")
        for name in row:
            if not isinstance(name, str):
                raise ValueError(f"each name must be a string, got {name!r}")
        needs.setdefault(row[0], {}).update(dict.fromkeys(row[1:]))
    return needs


def _graph(needs: dict[str, dict[str, None]]) -> tuple[dict[str, list[str]], dict[str, int]]:
    """Return who waits for each name, and how many dependencies each name still waits for.

    Every dependency must already be a key of needs.
    """
    dependents: dict[str, list[str]] = {name: [] for name in needs}
    waiting = {name: len(dependencies) for name, dependencies in needs.items()}
    for name, dependencies in needs.items():
        for dependency in dependencies:
            dependents[dependency].append(name)  # the edge runs dependency -> component
    return dependents, waiting


def _has_missing(needs: dict[str, dict[str, None]]) -> bool:
    return any(dependency not in needs for dependencies in needs.values() for dependency in dependencies)


def _finish(name: str, dependents: dict[str, list[str]], waiting: dict[str, int]) -> list[str]:
    """Mark name as built and return the components that this made buildable."""
    released = []
    for dependent in dependents[name]:
        waiting[dependent] -= 1
        if waiting[dependent] == 0:
            released.append(dependent)
    return released


def _emit_by_wave(needs: dict[str, dict[str, None]], rank: dict[str, int]) -> list[str]:
    """Output whole waves, each sorted by rank. The result is short when a cycle exists."""
    dependents, waiting = _graph(needs)
    wave = [name for name in needs if waiting[name] == 0]
    order: list[str] = []
    while wave:
        wave.sort(key=rank.__getitem__)
        order.extend(wave)
        wave = [released for name in wave for released in _finish(name, dependents, waiting)]
    return order


def _emit_immediately(needs: dict[str, dict[str, None]], rank: dict[str, int]) -> list[str]:
    """Output the best-ranked buildable name at each step. The result is short on a cycle."""
    dependents, waiting = _graph(needs)
    ready = [(rank[name], name) for name in needs if waiting[name] == 0]
    heapify(ready)
    order: list[str] = []
    while ready:
        _, name = heappop(ready)
        order.append(name)
        for released in _finish(name, dependents, waiting):
            heappush(ready, (rank[released], released))
    return order


# ---------------------------------------------------------------- base problem


def build_order(declarations: Sequence[Sequence[str]]) -> list[str]:
    """Return all components wave by wave, with declaration order inside each wave.

    The first name in a row is a component, and the other names are its dependencies.
    Return ["Error"] when a dependency is never declared or when there is a cycle.
    Raise ValueError for a malformed declaration.
    """
    needs = _dependencies_by_component(declarations)
    if _has_missing(needs):
        return ["Error"]
    dependents, waiting = _graph(needs)

    # Pass 1: find the wave number of every component. The list doubles as a FIFO queue, so
    # the dependency that finishes last is the one that sets the wave of a component.
    wave_of = {name: 0 for name in needs if waiting[name] == 0}
    queue = list(wave_of)
    for name in queue:  # the loop also visits the names appended below
        for released in _finish(name, dependents, waiting):
            wave_of[released] = wave_of[name] + 1
            queue.append(released)
    if len(queue) < len(needs):  # members of a cycle are never released
        return ["Error"]

    # Pass 2: drop the components into their waves in declaration order. No sort is needed.
    waves: list[list[str]] = [[] for _ in needs]
    for name in needs:
        waves[wave_of[name]].append(name)
    return [name for wave in waves for name in wave]


# -------------------------------------------------------------------- variants


def build_order_without_waves(declarations: Sequence[Sequence[str]]) -> list[str]:
    """Return the order that outputs, at each step, the buildable component declared first.

    A component that has just become buildable competes at once.
    Return ["Error"] and raise ValueError in the same cases as build_order.
    """
    return build_order_with_rules(declarations, "row", "immediate")


def build_order_with_rules(
    declarations: Sequence[Sequence[str]],
    tie_rule: str = "row",
    release_rule: str = "wave",
    allow_undeclared: bool = False,
) -> list[str]:
    """Return the build order under the chosen rules, or ["Error"] when none exists.

    tie_rule: "row" prefers the earlier own declaration, "first_seen" prefers the earlier first
    appearance anywhere in the input, and "name" prefers the smaller string.
    release_rule: "wave" outputs a whole wave before the next one, and "immediate" lets a newly
    buildable component compete at once.
    allow_undeclared: when True, a name without a declaration is a component that depends on
    nothing. Under "row" it comes after all declared components that are buildable at the same
    time, and such names follow their first appearance. When False, it makes the answer ["Error"].
    Raise ValueError for a malformed declaration or an unknown rule.
    """
    if tie_rule not in TIE_RULES:
        raise ValueError(f"tie_rule must be one of {TIE_RULES}, got {tie_rule!r}")
    if release_rule not in RELEASE_RULES:
        raise ValueError(f"release_rule must be one of {RELEASE_RULES}, got {release_rule!r}")
    needs = _dependencies_by_component(declarations)
    if not allow_undeclared and _has_missing(needs):
        return ["Error"]
    first_seen = dict.fromkeys(name for row in declarations for name in row)
    for name in first_seen:
        needs.setdefault(name, {})  # undeclared names land after every declared one

    if tie_rule == "row":
        ranked: Iterable[str] = needs
    elif tie_rule == "first_seen":
        ranked = first_seen
    else:
        ranked = sorted(needs)
    rank = {name: position for position, name in enumerate(ranked)}

    emit = _emit_by_wave if release_rule == "wave" else _emit_immediately
    order = emit(needs, rank)
    return order if len(order) == len(needs) else ["Error"]


def course_order(num_courses: int, prerequisites: Iterable[Sequence[int]]) -> list[int]:
    """Return an order of courses 0..num_courses-1 that takes the smallest available ID each time.

    A pair [a, b] means that course b must come before course a. Return [] when no order exists.
    Raise ValueError for a bad count, a bad pair or an ID outside the range.
    """
    if type(num_courses) is not int or num_courses < 0:
        raise ValueError(f"num_courses must be a non-negative integer, got {num_courses!r}")
    unlocks: list[list[int]] = [[] for _ in range(num_courses)]
    waiting = [0] * num_courses
    for pair in prerequisites:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError(f"each prerequisite must be a pair, got {pair!r}")
        for course in pair:
            # The range check matters because -1 would silently index the last course.
            if type(course) is not int or not 0 <= course < num_courses:
                raise ValueError(f"course {course!r} is outside the valid range")
        course, prerequisite = pair
        unlocks[prerequisite].append(course)
        waiting[course] += 1  # a repeated pair is counted twice here and removed twice below
    ready = [course for course in range(num_courses) if waiting[course] == 0]
    order: list[int] = []  # ready is ascending, so it is already a valid heap
    while ready:
        course = heappop(ready)
        order.append(course)
        for unlocked in unlocks[course]:
            waiting[unlocked] -= 1
            if waiting[unlocked] == 0:
                heappush(ready, unlocked)
    return order if len(order) == num_courses else []

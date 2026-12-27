"""Build order from dependency declarations, solved with Kahn's algorithm.

Every row [component, dep1, dep2, ...] adds one edge per dependency, from the dependency to the
component. All functions run in O(T + V log V) time for T strings and V components.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from heapq import heapify, heappop, heappush

TIE_RULES = ("row", "first_seen", "name")
RELEASE_RULES = ("wave", "immediate")
ERROR = "Error"


def _parse(declarations: Sequence[Sequence[str]]) -> dict[str, dict[str, None]]:
    """Validate the rows and map each declared component to its ordered set of dependencies."""
    needs: dict[str, dict[str, None]] = {}
    for row in declarations:
        if not isinstance(row, (list, tuple)) or not row:
            raise ValueError(f"each declaration must be a non-empty list of names, got {row!r}")
        if not all(isinstance(name, str) for name in row):
            raise ValueError(f"every name must be a string, got {row!r}")
        component, *dependencies = row
        needs[component] = dict.fromkeys(dependencies)
    return needs


def _build_graph(needs: dict[str, dict[str, None]]) -> tuple[dict[str, list[str]], dict[str, int]]:
    """Return the dependents of each name and the number of open dependencies of each name."""
    dependents: dict[str, list[str]] = {name: [] for name in needs}
    waiting: dict[str, int] = {}
    for name, dependencies in needs.items():
        waiting[name] = len(dependencies)
        for dependency in dependencies:
            dependents[dependency].append(name)
    return dependents, waiting


def _emit_waves(needs: dict[str, dict[str, None]], rank: dict[str, int]) -> list[str]:
    """Output one whole wave of buildable components at a time."""
    dependents, waiting = _build_graph(needs)
    wave = sorted((name for name in needs if waiting[name] == 0), key=rank.__getitem__)
    order: list[str] = []
    while wave:
        order.extend(wave)
        next_wave: list[str] = []
        for name in wave:
            for dependent in dependents[name]:
                waiting[dependent] -= 1
                if waiting[dependent] == 0:
                    next_wave.append(dependent)
        wave = next_wave
    return order


def _emit_immediate(needs: dict[str, dict[str, None]], rank: dict[str, int]) -> list[str]:
    """Output the best-ranked buildable component at every step."""
    dependents, waiting = _build_graph(needs)
    heap = [(rank[name], name) for name in needs if waiting[name] == 0]
    heapify(heap)
    order: list[str] = []
    while heap:
        _, name = heappop(heap)
        order.append(name)
        for dependent in dependents[name]:
            waiting[dependent] -= 1
            if waiting[dependent] == 0:
                heappush(heap, (rank[dependent], dependent))
    return order


def build_order(declarations: Sequence[Sequence[str]]) -> list[str]:
    """Return all components wave by wave, or ["Error"] for a missing name or a cycle."""
    return build_order_with_rules(declarations, "row", "wave")


def build_order_without_waves(declarations: Sequence[Sequence[str]]) -> list[str]:
    """Return the order that always outputs the buildable component declared first."""
    return build_order_with_rules(declarations, "row", "immediate")


def build_order_with_rules(
    declarations: Sequence[Sequence[str]],
    tie_rule: str = "row",
    release_rule: str = "wave",
    allow_undeclared: bool = False,
) -> list[str]:
    """Return the build order under the given rules, or ["Error"] when none exists.

    tie_rule is "row" (own declaration), "first_seen" (first appearance) or "name" (string order).
    release_rule is "wave" or "immediate".
    allow_undeclared treats a name without a declaration as a component with no dependencies.
    """
    if tie_rule not in TIE_RULES:
        raise ValueError(f"tie_rule must be one of {TIE_RULES}, got {tie_rule!r}")
    if release_rule not in RELEASE_RULES:
        raise ValueError(f"release_rule must be one of {RELEASE_RULES}, got {release_rule!r}")

    needs = _parse(declarations)
    first_seen = list(dict.fromkeys(name for row in declarations for name in row))
    if allow_undeclared:
        needs = {name: needs.get(name, {}) for name in first_seen}
    elif len(first_seen) > len(needs):
        return [ERROR]

    if tie_rule == "row":
        ranked = list(needs)
    elif tie_rule == "first_seen":
        ranked = first_seen
    else:
        ranked = sorted(needs)
    rank = {name: position for position, name in enumerate(ranked)}

    emit = _emit_waves if release_rule == "wave" else _emit_immediate
    order = emit(needs, rank)
    return order if len(order) == len(needs) else [ERROR]


def course_order(num_courses: int, prerequisites: Iterable[Sequence[int]]) -> list[int]:
    """Return the order that takes the smallest available course ID each time, or []."""
    if type(num_courses) is not int or num_courses < 0:
        raise ValueError(f"num_courses must be a non-negative integer, got {num_courses!r}")
    unlocks: list[list[int]] = [[] for _ in range(num_courses)]
    waiting = [0] * num_courses
    for pair in prerequisites:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError(f"each prerequisite must be a pair, got {pair!r}")
        for course in pair:
            if type(course) is not int or not 0 <= course < num_courses:
                raise ValueError(f"course {course!r} is outside the valid range")
        course, prerequisite = pair
        unlocks[prerequisite].append(course)
        waiting[course] += 1

    heap = [course for course in range(num_courses) if waiting[course] == 0]
    order: list[int] = []
    while heap:
        course = heappop(heap)
        order.append(course)
        for unlocked in unlocks[course]:
            waiting[unlocked] -= 1
            if waiting[unlocked] == 0:
                heappush(heap, unlocked)
    return order if len(order) == num_courses else []

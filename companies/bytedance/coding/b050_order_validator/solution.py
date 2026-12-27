"""b050: an order validator whose rules can depend on other rules.

The rules form a directed acyclic graph. An edge p -> r means that p is a
prerequisite of r, so p must run before r. Each rule is stored once, and the
edges are kept in both directions as sets.
"""
from __future__ import annotations

import heapq
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, NamedTuple, Optional

Order = Mapping[str, Any]
# A check returns None when the order passes, or a non-empty failure message.
Check = Callable[[Order], Optional[str]]


@dataclass
class ValidationResult:
    """The outcome of one validation. Each rule is in exactly one list."""

    passed: list[str] = field(default_factory=list)
    failures: list[tuple[str, str]] = field(default_factory=list)  # (rule, message)
    skipped: list[str] = field(default_factory=list)  # rules that did not run

    @property
    def ok(self) -> bool:
        return not self.failures


class _Step(NamedTuple):
    """One entry of the execution plan. It never changes after it is built."""

    name: str
    check: Check
    prerequisites: frozenset[str]


class OrderValidator:
    """Runs named rules on an order, and runs prerequisites first."""

    def __init__(self) -> None:
        self._checks: dict[str, Check] = {}
        self._added_at: dict[str, int] = {}       # breaks ties between ready rules
        self._prerequisites: dict[str, set[str]] = {}  # incoming edges
        self._dependents: dict[str, set[str]] = {}     # outgoing edges
        self._next_number = 0
        self._plan: Optional[tuple[_Step, ...]] = None  # cache, None when stale

    # ----- changing the rules -----

    def add_rule(self, name: str, check: Check, prerequisites: Iterable[str] = ()) -> None:
        """Add a rule. Every prerequisite must already exist.

        All arguments are checked before the first write, so a rejected call
        leaves the validator unchanged. A new rule has no dependents yet, so
        this call cannot create a cycle.
        """
        if not isinstance(name, str) or not name:
            raise ValueError("a rule name must be a non-empty string")
        if name in self._checks:
            raise ValueError(f"rule {name!r} already exists")
        if not callable(check):
            raise ValueError("a rule check must be callable")
        needed = _string_set(prerequisites, "prerequisites")
        for prerequisite in needed:
            self._require(prerequisite)

        self._checks[name] = check
        self._added_at[name] = self._next_number
        self._next_number += 1
        self._prerequisites[name] = needed
        self._dependents[name] = set()
        for prerequisite in needed:
            self._dependents[prerequisite].add(name)
        self._plan = None

    def add_dependency(self, rule: str, prerequisite: str) -> None:
        """Make `prerequisite` run before `rule`. Reject an edge that closes a cycle."""
        self._require(rule)
        self._require(prerequisite)
        # The edge prerequisite -> rule closes a cycle exactly when a path
        # rule -> ... -> prerequisite exists. This also covers rule == prerequisite.
        if self._reaches(rule, prerequisite):
            raise ValueError(f"{prerequisite!r} -> {rule!r} would create a cycle")
        self._prerequisites[rule].add(prerequisite)
        self._dependents[prerequisite].add(rule)
        self._plan = None

    def remove_rule(self, name: str) -> None:
        """Remove a rule and connect its prerequisites to its dependents."""
        self._require(name)
        before = self._prerequisites.pop(name)
        after = self._dependents.pop(name)
        for prerequisite in before:
            self._dependents[prerequisite].discard(name)
            self._dependents[prerequisite] |= after
        for dependent in after:
            self._prerequisites[dependent].discard(name)
            self._prerequisites[dependent] |= before
        del self._checks[name]
        del self._added_at[name]
        self._plan = None

    # ----- reading the rules -----

    def prerequisites_of(self, name: str) -> set[str]:
        """Return a copy of the direct prerequisites of one rule."""
        self._require(name)
        return set(self._prerequisites[name])

    def execution_order(self) -> list[str]:
        """Return the rule names in the order in which they run."""
        return [step.name for step in self._current_plan()]

    # ----- validating -----

    def validate(
        self, order: Order, *, stop_at_first: bool = False, skip_blocked: bool = True
    ) -> ValidationResult:
        """Run the rules on one order.

        skip_blocked=True: a rule runs only when all its prerequisites passed.
        skip_blocked=False: prerequisites fix the order only, so every rule runs.
        stop_at_first=True: nothing runs after the first failure.
        """
        _require_well_formed(order)
        result = ValidationResult()
        passed: set[str] = set()
        for step in self._current_plan():
            stopped = stop_at_first and not result.ok
            blocked = skip_blocked and not step.prerequisites <= passed
            if stopped or blocked:
                result.skipped.append(step.name)
                continue
            message = step.check(order)
            if message is None:
                passed.add(step.name)
                result.passed.append(step.name)
            elif isinstance(message, str) and message:
                result.failures.append((step.name, message))
            else:
                # A check that returns True or False would otherwise be misread.
                raise TypeError(
                    f"rule {step.name!r} must return None or a non-empty message"
                )
        return result

    # ----- helpers -----

    def _require(self, name: str) -> None:
        if not isinstance(name, str) or name not in self._checks:
            raise ValueError(f"unknown rule {name!r}")

    def _reaches(self, start: str, target: str) -> bool:
        """Follow dependents from start. The explicit stack avoids deep recursion."""
        seen = {start}
        stack = [start]
        while stack:
            current = stack.pop()
            if current == target:
                return True
            for dependent in self._dependents[current]:
                if dependent not in seen:
                    seen.add(dependent)
                    stack.append(dependent)
        return False

    def _current_plan(self) -> tuple[_Step, ...]:
        """Kahn's algorithm. Among ready rules, the one added earliest runs first."""
        if self._plan is None:
            waiting_on = {name: len(p) for name, p in self._prerequisites.items()}
            ready = [(self._added_at[n], n) for n, count in waiting_on.items() if count == 0]
            heapq.heapify(ready)
            plan: list[_Step] = []
            while ready:
                _, name = heapq.heappop(ready)
                plan.append(
                    _Step(name, self._checks[name], frozenset(self._prerequisites[name]))
                )
                for dependent in self._dependents[name]:
                    waiting_on[dependent] -= 1
                    if waiting_on[dependent] == 0:
                        heapq.heappush(ready, (self._added_at[dependent], dependent))
            if len(plan) != len(self._checks):
                raise RuntimeError("the rule graph has a cycle")  # broken invariant
            self._plan = tuple(plan)
        return self._plan


# ----- the two built-in rules -----


def prohibited_items_rule(prohibited: Iterable[str]) -> Check:
    """Build a check that fails when an item name is in the prohibited set."""
    banned = _string_set(prohibited, "prohibited items")

    def check(order: Order) -> Optional[str]:
        found = [item["name"] for item in order["items"] if item["name"] in banned]
        # dict.fromkeys drops repeats and keeps the first position of each name.
        return "prohibited: " + ", ".join(dict.fromkeys(found)) if found else None

    return check


def price_range_rule(low: Optional[int] = None, high: Optional[int] = None) -> Check:
    """Build a check that needs low <= price <= high for each item, in cents.

    None leaves that side open.
    """
    for limit in (low, high):
        if limit is not None and not _is_int(limit):
            raise ValueError("a price limit must be an integer number of cents or None")
    if low is not None and high is not None and low > high:
        raise ValueError("the low price limit is above the high one")

    def check(order: Order) -> Optional[str]:
        bad = [
            f"{item['name']} at {item['price']}"
            for item in order["items"]
            if (low is not None and item["price"] < low)
            or (high is not None and item["price"] > high)
        ]
        return "price out of range: " + ", ".join(bad) if bad else None

    return check


def default_validator(
    prohibited: Iterable[str], low: Optional[int] = None, high: Optional[int] = None
) -> OrderValidator:
    """Build a validator with the rules `prohibited_items` and `price_range`."""
    validator = OrderValidator()
    validator.add_rule("prohibited_items", prohibited_items_rule(prohibited))
    validator.add_rule("price_range", price_range_rule(low, high))
    return validator


# ----- input checks -----


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _string_set(values: Iterable[str], what: str) -> set[str]:
    # A bare string is iterable, so "abc" would silently become {"a", "b", "c"}.
    if isinstance(values, str) or not isinstance(values, Iterable):
        raise ValueError(f"{what} must be a collection of strings")
    # Check before building the set, because a list inside it is not hashable.
    result = list(values)
    if not all(isinstance(value, str) and value for value in result):
        raise ValueError(f"{what} must be non-empty strings")
    return set(result)


def _require_well_formed(order: Order) -> None:
    """Raise ValueError when the order does not match the schema."""
    if not isinstance(order, Mapping) or not isinstance(order.get("items"), (list, tuple)):
        raise ValueError("an order must be a mapping with a list under 'items'")
    for position, item in enumerate(order["items"]):
        if not isinstance(item, Mapping):
            raise ValueError(f"item {position} must be a mapping")
        name = item.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError(f"item {position} needs a non-empty string name")
        if not _is_int(item.get("price")):
            raise ValueError(f"item {position} needs an integer price in cents")

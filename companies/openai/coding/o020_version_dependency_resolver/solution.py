"""o020: a package registry with version requirements, and a resolver on top.

Part 1: parse_version, parse_requirement and the Registry constructor.
Part 2: Registry.versions, Registry.matching, Registry.requirements_of, Registry.dependents.
Part 3: resolve.
Part 4: install_order.
Variant 1: resolve with locked versions.
Variant 2: conflicting_requests.
Variant 3: build_clauses, solve_clauses and resolve_with_clauses.
"""

from __future__ import annotations

import heapq
import operator as _op
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field

OPERATORS: dict[str, Callable[[tuple[int, ...], tuple[int, ...]], bool]] = {
    ">=": _op.ge,
    "<=": _op.le,
    "==": _op.eq,
    "!=": _op.ne,
    ">": _op.gt,
    "<": _op.lt,
}

_NAME = r"[A-Za-z][A-Za-z0-9_-]*"
_VERSION = r"v?[0-9]+(?:\.[0-9]+)*"  # [0-9] on purpose: \d also accepts non-ASCII digits
_VERSION_RE = re.compile(_VERSION)
_REQUIREMENT_RE = re.compile(rf"({_NAME})(?:\s*(>=|<=|==|!=|>|<)\s*({_VERSION}))?")
_LINE_RE = re.compile(rf"({_NAME})\s+({_VERSION})(?:\s+requires\s+(\S.*))?")


class ConflictError(Exception):
    """No valid selection exists for the requests."""


class CycleError(Exception):
    """The selected packages need each other in a circle."""


# ---------------------------------------------------------------- Part 1: parsing


def parse_version(text: str) -> tuple[int, ...]:
    """Return the numbers of a version such as "v1.20.0", without trailing zeros.

    "v1.20.0" gives (1, 20), and "0.0" gives (). Raise ValueError on malformed text.
    """
    if not _VERSION_RE.fullmatch(text):
        raise ValueError(f"malformed version {text!r}")
    numbers = [int(part) for part in text.removeprefix("v").split(".")]
    while numbers and numbers[-1] == 0:
        numbers.pop()
    return tuple(numbers)


@dataclass(frozen=True)
class Requirement:
    """One rule about one package. An empty operator means that any version is fine."""

    package: str
    operator: str = ""
    version: tuple[int, ...] = ()

    def accepts(self, version: tuple[int, ...]) -> bool:
        """Return True when a parsed version obeys this rule."""
        return not self.operator or OPERATORS[self.operator](version, self.version)


def parse_requirement(text: str) -> Requirement:
    """Return the Requirement written as "B >= 2.0" or as "B".

    Raise ValueError on malformed text.
    """
    match = _REQUIREMENT_RE.fullmatch(text.strip())
    if not match:
        raise ValueError(f"malformed requirement {text!r}")
    name, symbol, version = match.groups()
    if symbol is None:
        return Requirement(name)
    return Requirement(name, symbol, parse_version(version))


@dataclass(frozen=True)
class _Release:
    """One published version: its parsed number, its text and its requirements."""

    number: tuple[int, ...]
    text: str
    requirements: tuple[Requirement, ...]


class Registry:
    """All published package versions, built from lines of text.

    A line looks like "A v1 requires B >= 2.0, C < 3" or "B 2.0". Blank lines are skipped.
    Raise ValueError on a malformed line or on a version that is published twice.
    """

    def __init__(self, lines: Iterable[str]) -> None:
        by_package: dict[str, dict[tuple[int, ...], _Release]] = {}
        for raw in lines:
            line = raw.strip()
            if not line:
                continue
            match = _LINE_RE.fullmatch(line)
            if not match:
                raise ValueError(f"malformed line {raw!r}")
            package, text, rest = match.groups()
            requirements = tuple(map(parse_requirement, rest.split(","))) if rest else ()
            number = parse_version(text)
            releases = by_package.setdefault(package, {})
            if number in releases:
                raise ValueError(f"{package} {text} is published twice")
            releases[number] = _Release(number, text, requirements)

        self._by_package = by_package
        self._newest_first = {
            package: [releases[number] for number in sorted(releases, reverse=True)]
            for package, releases in by_package.items()
        }
        # Reverse index: package -> the releases that mention it in a requirement.
        self._mentioned_by: dict[str, list[tuple[str, _Release]]] = {}
        for package in sorted(self._newest_first):
            for release in self._newest_first[package]:
                for target in {rule.package for rule in release.requirements}:
                    self._mentioned_by.setdefault(target, []).append((package, release))

    # ------------------------------------------------------------ Part 2: queries

    def versions(self, package: str) -> list[str]:
        """Return the published versions, newest first. Raise ValueError if unknown."""
        if package not in self._newest_first:
            raise ValueError(f"unknown package {package!r}")
        return [release.text for release in self._newest_first[package]]

    def matching(self, package: str, rules: Iterable[str] = ()) -> list[str]:
        """Return the versions that obey every rule, newest first.

        A rule is text such as "B >= 2.0". Raise ValueError when the package is unknown,
        a rule is malformed, or a rule names another package.
        """
        self.versions(package)
        parsed = [parse_requirement(rule) for rule in rules]
        if any(rule.package != package for rule in parsed):
            raise ValueError(f"every rule must name {package!r}")
        return [
            release.text
            for release in self._newest_first[package]
            if all(rule.accepts(release.number) for rule in parsed)
        ]

    def requirements_of(self, package: str, version: str) -> list[Requirement]:
        """Return the direct requirements of one version, in the written order.

        Raise ValueError when that version is not published.
        """
        return list(self._release(package, version).requirements)

    def dependents(self, package: str, version: str) -> list[tuple[str, str]]:
        """Return each (package, version) that directly requires this package and accepts this version.

        Sort by package name, then newest first. Raise ValueError when the given version
        is not published.
        """
        number = self._release(package, version).number
        return [
            (name, release.text)
            for name, release in self._mentioned_by.get(package, [])
            if all(
                rule.accepts(number) for rule in release.requirements if rule.package == package
            )
        ]

    def _release(self, package: str, version: str) -> _Release:
        release = self._by_package.get(package, {}).get(parse_version(version))
        if release is None:
            raise ValueError(f"{package} {version} is not published")
        return release


# ------------------------------------------------ Part 3 and Variant 1: resolving


@dataclass
class _Frame:
    """One decision: a package, its candidates, and the packages to blame if all fail."""

    package: str
    candidates: list[_Release]
    blame: set[str]
    next_index: int = 0
    # Undo information for the current choice.
    release: _Release | None = None
    order_size: int = 0


@dataclass
class _Search:
    """The partial selection, with everything needed to extend it and to undo it."""

    order: list[str] = field(default_factory=list)  # packages in the order they were asked for
    chosen: dict[str, _Release] = field(default_factory=dict)
    # package -> (who asked, rule). Who asked is None for a request from the caller.
    rules_on: dict[str, list[tuple[str | None, Requirement]]] = field(default_factory=dict)

    def add_rule(self, source: str | None, rule: Requirement) -> None:
        rules = self.rules_on.setdefault(rule.package, [])
        if not rules:
            self.order.append(rule.package)
        rules.append((source, rule))

    def choose(self, frame: _Frame, release: _Release) -> None:
        frame.release = release
        frame.order_size = len(self.order)
        self.chosen[frame.package] = release
        for rule in release.requirements:
            self.add_rule(frame.package, rule)

    def undo(self, frame: _Frame) -> None:
        if frame.release is None:
            return
        for rule in reversed(frame.release.requirements):
            self.rules_on[rule.package].pop()
        del self.order[frame.order_size :]
        del self.chosen[frame.package]
        frame.release = None

    def objection(self, package: str, release: _Release) -> tuple[bool, str | None]:
        """Return (rejected, culprit). The culprit is None when no earlier choice is at fault."""
        for source, rule in self.rules_on[package]:
            if not rule.accepts(release.number):
                return True, source
        for rule in release.requirements:
            if rule.package == package:
                if not rule.accepts(release.number):
                    return True, None
            elif rule.package in self.chosen:
                if not rule.accepts(self.chosen[rule.package].number):
                    return True, rule.package
        return False, None


def resolve(
    registry: Registry, requests: Sequence[str], locked: Mapping[str, str] | None = None
) -> dict[str, str]:
    """Return one version for each needed package, as {package: version text}.

    Every request and every requirement of a selected version must hold, and the result
    holds no package that nothing asks for. When several results are valid, follow the
    preference rule in the question. A locked version comes before all other versions of
    its package. Raise ConflictError when no valid result exists, and ValueError on
    malformed text.
    """
    locked_numbers = {name: parse_version(text) for name, text in (locked or {}).items()}
    search = _Search()
    for request in requests:
        search.add_rule(None, parse_requirement(request))

    frames: list[_Frame] = []
    while len(frames) < len(search.order):
        # Open a decision for the next package that somebody asked for.
        package = search.order[len(frames)]
        candidates = list(registry._newest_first.get(package, []))
        if package in locked_numbers:
            # The sort is stable, so the other versions stay newest first.
            candidates.sort(key=lambda release: release.number != locked_numbers[package])
        asked_by = search.rules_on[package][0][0]
        frames.append(_Frame(package, candidates, set() if asked_by is None else {asked_by}))

        while not _advance(search, frames[-1]):
            # Every candidate failed. Go back to the latest choice that played a part.
            blame = frames.pop().blame
            while frames and frames[-1].package not in blame:
                search.undo(frames.pop())
            if not frames:
                raise ConflictError(f"no valid selection for {list(requests)}")
            search.undo(frames[-1])
            frames[-1].blame |= blame - {frames[-1].package}

    return {package: release.text for package, release in search.chosen.items()}


def _advance(search: _Search, frame: _Frame) -> bool:
    """Choose the next acceptable candidate. Return False when none is left."""
    while frame.next_index < len(frame.candidates):
        release = frame.candidates[frame.next_index]
        frame.next_index += 1
        rejected, culprit = search.objection(frame.package, release)
        if not rejected:
            search.choose(frame, release)
            return True
        if culprit is not None:
            frame.blame.add(culprit)
    return False


# ---------------------------------------------------------- Part 4: install order


def install_order(registry: Registry, selection: Mapping[str, str]) -> list[str]:
    """Return the selected packages so that each one comes after everything it requires.

    When several packages could come next, take the alphabetically first one. A package
    that requires itself does not wait for itself. Raise ValueError when the selection
    breaks a requirement, and CycleError when no order exists.
    """
    numbers = {name: registry._release(name, text).number for name, text in selection.items()}
    waiting_for: dict[str, int] = {}
    unlocks: dict[str, list[str]] = {name: [] for name in selection}
    for name, text in selection.items():
        needed = set()
        for rule in registry._release(name, text).requirements:
            if rule.package not in numbers or not rule.accepts(numbers[rule.package]):
                raise ValueError(f"{name} {text} has an unmet requirement on {rule.package}")
            if rule.package != name:
                needed.add(rule.package)
        waiting_for[name] = len(needed)
        for other in needed:
            unlocks[other].append(name)

    ready = [name for name, count in waiting_for.items() if count == 0]
    heapq.heapify(ready)
    result: list[str] = []
    while ready:
        name = heapq.heappop(ready)
        result.append(name)
        for other in unlocks[name]:
            waiting_for[other] -= 1
            if waiting_for[other] == 0:
                heapq.heappush(ready, other)
    if len(result) < len(selection):
        # This list also holds packages that only wait for the circle.
        raise CycleError(f"a circle blocks {sorted(set(selection) - set(result))}")
    return result


# ------------------------------------------------ Variant 2: explaining a conflict


def conflicting_requests(registry: Registry, requests: Sequence[str]) -> list[str]:
    """Return requests that cannot hold together, with none that could be left out.

    Dropping any single request from the result makes the rest satisfiable. Keep the given
    order. Return [] when all the requests can hold together.
    """

    def satisfiable(subset: Sequence[str]) -> bool:
        try:
            resolve(registry, subset)
        except ConflictError:
            return False
        return True

    kept = list(requests)
    if satisfiable(kept):
        return []
    index = 0
    while index < len(kept):
        without = kept[:index] + kept[index + 1 :]
        if satisfiable(without):
            index += 1  # this request is needed for the conflict
        else:
            kept = without
    return kept


# ------------------------------------------------ Variant 3: true/false variables


def build_clauses(
    registry: Registry, requests: Sequence[str]
) -> tuple[list[tuple[str, str]], list[list[int]]]:
    """Return (variables, clauses) that describe all acceptable selections.

    variables[i] is a (package, version) pair, and variable number i + 1 is true when that
    version is selected. A clause is a list of signed variable numbers, and at least one of
    them must hold. A negative number means that the variable is false. Include only
    packages that the requests can reach.
    """
    rules = [parse_requirement(request) for request in requests]
    reached = list(dict.fromkeys(rule.package for rule in rules))
    seen = set(reached)
    for package in reached:  # the list grows while we walk it
        for release in registry._newest_first.get(package, []):
            for rule in release.requirements:
                if rule.package not in seen:
                    seen.add(rule.package)
                    reached.append(rule.package)

    variables: list[tuple[str, str]] = []
    ids: dict[str, list[tuple[int, _Release]]] = {}
    for package in reached:
        ids[package] = []
        for release in registry._newest_first.get(package, []):
            variables.append((package, release.text))
            ids[package].append((len(variables), release))

    def allowed(rule: Requirement) -> list[int]:
        return [number for number, rel in ids[rule.package] if rule.accepts(rel.number)]

    clauses = [allowed(rule) for rule in rules]
    for package in reached:
        numbers = [number for number, _ in ids[package]]
        for i, first in enumerate(numbers):
            clauses.extend([-first, -second] for second in numbers[i + 1 :])
        for number, release in ids[package]:
            clauses.extend([-number, *allowed(rule)] for rule in release.requirements)
    return variables, clauses


def solve_clauses(variable_count: int, clauses: Sequence[Sequence[int]]) -> list[bool] | None:
    """Return one truth value for each variable so that every clause holds, or None.

    Position i of the result belongs to variable number i + 1. Raise ValueError when a
    clause names variable 0 or a variable above variable_count.
    """
    if any(not 1 <= abs(literal) <= variable_count for clause in clauses for literal in clause):
        raise ValueError("a clause names a variable that does not exist")
    pending: list[dict[int, bool]] = [{}]
    while pending:
        values = pending.pop()
        branch_on = _propagate(values, clauses)
        if branch_on is None:
            continue  # contradiction
        if branch_on == 0:
            return [values.get(number, False) for number in range(1, variable_count + 1)]
        variable = abs(branch_on)
        pending.append({**values, variable: branch_on < 0})
        pending.append({**values, variable: branch_on > 0})  # tried first
    return None


def _propagate(values: dict[int, bool], clauses: Sequence[Sequence[int]]) -> int | None:
    """Fill in forced values. Return None on a contradiction, 0 when every clause holds,
    and otherwise a literal of an open clause to branch on."""
    while True:
        changed = False
        open_literal = 0
        for clause in clauses:
            if any(values.get(abs(lit)) == (lit > 0) for lit in clause):
                continue
            unset = {lit for lit in clause if abs(lit) not in values}
            if not unset:
                return None
            if len(unset) == 1:
                literal = unset.pop()
                values[abs(literal)] = literal > 0
                changed = True
            elif not open_literal:
                open_literal = next(lit for lit in clause if abs(lit) not in values)
        if not changed:
            return open_literal


def resolve_with_clauses(registry: Registry, requests: Sequence[str]) -> dict[str, str]:
    """Return any valid selection as {package: version text}, without the preference rule.

    Raise ConflictError when no valid selection exists.
    """
    variables, clauses = build_clauses(registry, requests)
    values = solve_clauses(len(variables), clauses)
    if values is None:
        raise ConflictError(f"no valid selection for {list(requests)}")
    selected = dict(pair for pair, value in zip(variables, values) if value)
    # The clauses allow extra packages, so keep only what the requests lead to.
    needed = list(dict.fromkeys(parse_requirement(request).package for request in requests))
    seen = set(needed)
    for package in needed:
        for rule in registry.requirements_of(package, selected[package]):
            if rule.package not in seen:
                seen.add(rule.package)
                needed.append(rule.package)
    return {package: selected[package] for package in needed}

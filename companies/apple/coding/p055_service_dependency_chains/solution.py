"""Filters, dependency chains and status queries over service records."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping, Optional, Sequence

# Every status, from best to worst. "missing" is reserved for an id that some
# service depends on although it has no record of its own.
STATUSES = ("healthy", "unknown", "degraded", "down", "missing")
DIRECTIONS = ("dependencies", "dependents")
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100
MAX_TOP_PROBLEMS = 5

_SEVERITY = {status: rank for rank, status in enumerate(STATUSES)}


class UnknownServiceError(ValueError):
    """Raised when a query starts at an id that has no record."""


def _check_choice(value: object, allowed: Sequence[str], what: str) -> None:
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(f"{what} must be one of {list(allowed)}, got {value!r}")


def _check_int(value: object, low: int, high: Optional[int], what: str) -> None:
    # bool is a subclass of int, so it is rejected by name.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{what} must be an integer, got {value!r}")
    if value < low or (high is not None and value > high):
        raise ValueError(f"{what} is out of range: {value}")


@dataclass(frozen=True)
class Service:
    """One service record. Raise ValueError if a field is invalid.

    id is a non-empty string, status is any of STATUSES except "missing",
    attributes maps strings to strings, and dependencies lists the ids that
    this service needs.
    """

    id: str
    status: str
    attributes: Mapping[str, str] = field(default_factory=dict)
    dependencies: Sequence[str] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id:
            raise ValueError(f"id must be a non-empty string, got {self.id!r}")
        if not isinstance(self.status, str) or self.status not in STATUSES[:-1]:
            raise ValueError(f"status must be one of {STATUSES[:-1]}, got {self.status!r}")
        if not isinstance(self.attributes, Mapping):
            raise ValueError("attributes must be a mapping")
        for name, value in self.attributes.items():
            if not isinstance(name, str) or not name:
                raise ValueError(f"attribute name must be a non-empty string, got {name!r}")
            if not isinstance(value, str):
                raise ValueError(f"attribute {name!r} must have a string value")
        # A bare string is a sequence of characters, so "api" would silently
        # become three dependencies without this check.
        if not isinstance(self.dependencies, (list, tuple)):
            raise ValueError("dependencies must be a list of ids")
        for dependency in self.dependencies:
            if not isinstance(dependency, str) or not dependency:
                raise ValueError(f"dependency id must be a non-empty string, got {dependency!r}")
        # Copy both containers so later changes by the caller have no effect.
        object.__setattr__(self, "attributes", dict(self.attributes))
        object.__setattr__(self, "dependencies", tuple(self.dependencies))


def parse_services(text: str) -> list[Service]:
    """Return the services in a JSON array of records, in input order.

    A record needs "id" and "status". "attributes" and "dependencies" are
    optional and default to empty. Other keys are ignored. Raise ValueError
    for malformed JSON or an invalid record.
    """
    try:
        data = json.loads(text)  # JSONDecodeError is a subclass of ValueError
    except RecursionError:
        raise ValueError("the JSON is nested too deeply") from None
    if not isinstance(data, list):
        raise ValueError("expected a JSON array of service records")
    services = []
    for record in data:
        if not isinstance(record, dict) or "id" not in record or "status" not in record:
            raise ValueError(f"record needs an id and a status: {record!r}")
        services.append(
            Service(
                record["id"],
                record["status"],
                record.get("attributes", {}),
                record.get("dependencies", []),
            )
        )
    return services


# ---------------------------------------------------------------- filters

Predicate = Callable[[Service], bool]


def attribute_in(name: str, values: Iterable[str]) -> Predicate:
    """Return a test that is true when the attribute exists and its value is listed.

    Raise ValueError if values is a single string.
    """
    if isinstance(values, str):
        raise ValueError("values must be a collection of strings")
    allowed = frozenset(values)
    return lambda s: name in s.attributes and s.attributes[name] in allowed


def status_in(statuses: Iterable[str]) -> Predicate:
    """Return a test that is true when the service has one of these statuses.

    Raise ValueError for a string that is not in STATUSES, or if statuses is a
    single string.
    """
    if isinstance(statuses, str):
        raise ValueError("statuses must be a collection of strings")
    allowed = tuple(statuses)
    for status in allowed:
        _check_choice(status, STATUSES, "status")
    return lambda service: service.status in allowed


def all_of(*predicates: Predicate) -> Predicate:
    """Return a test that is true when every given test is true (true for none)."""
    return lambda service: all(p(service) for p in predicates)


def any_of(*predicates: Predicate) -> Predicate:
    """Return a test that is true when at least one given test is true (false for none)."""
    return lambda service: any(p(service) for p in predicates)


def negate(predicate: Predicate) -> Predicate:
    """Return a test that is true exactly when the given test is false."""
    return lambda service: not predicate(service)


# ------------------------------------------------------------ the catalog


@dataclass(frozen=True)
class ChainNode:
    """One service in a chain: its id, its distance from the start, its status."""

    id: str
    depth: int
    status: str


class ServiceCatalog:
    """A fixed set of service records that answers filter and chain queries."""

    def __init__(self, services: Iterable[Service]) -> None:
        """Store the records. Raise ValueError if two records share an id."""
        self._services: dict[str, Service] = {}
        for service in services:
            if service.id in self._services:
                raise ValueError(f"duplicate service id: {service.id!r}")
            self._services[service.id] = service
        # Sorting the ids once makes every later answer deterministic.
        forward = {s.id: sorted(set(s.dependencies)) for s in self._services.values()}
        backward: dict[str, list[str]] = {}
        for service_id in sorted(forward):
            for dependency in forward[service_id]:
                backward.setdefault(dependency, []).append(service_id)
        self._edges = {"dependencies": forward, "dependents": backward}

    # -- small helpers

    def _status(self, service_id: str) -> str:
        service = self._services.get(service_id)
        return service.status if service else "missing"

    def _neighbors(self, service_id: str, direction: str) -> Sequence[str]:
        # A missing service has no record, so its own dependencies are unknown.
        return self._edges[direction].get(service_id, ())

    def _check_start(self, service_id: str, direction: str) -> None:
        _check_choice(direction, DIRECTIONS, "direction")
        if not isinstance(service_id, str) or service_id not in self._services:
            raise UnknownServiceError(f"no record for service {service_id!r}")

    # -- queries

    def filter_services(self, predicate: Predicate) -> list[str]:
        """Return the ids of the services that pass the test, in input order."""
        return [s.id for s in self._services.values() if predicate(s)]

    def dependency_chain(
        self,
        service_id: str,
        direction: str = "dependencies",
        max_depth: Optional[int] = None,
    ) -> list[ChainNode]:
        """Return every service reachable from service_id, once each.

        The start comes first with depth 0. depth is the smallest number of
        steps from the start. Sort by depth, then by id. "dependencies" walks
        to what a service needs, and "dependents" walks to what needs it. An id
        without a record appears with status "missing". max_depth leaves out
        deeper services. Raise UnknownServiceError if the start has no record
        and ValueError for a bad direction or max_depth.
        """
        self._check_start(service_id, direction)
        if max_depth is not None:
            _check_int(max_depth, 0, None, "max_depth")
        seen = {service_id}
        level = [service_id]
        depth = 0
        chain: list[ChainNode] = []
        while level:
            chain.extend(ChainNode(s, depth, self._status(s)) for s in level)
            if depth == max_depth:
                break
            following = []
            for current in level:
                for neighbor in self._neighbors(current, direction):
                    if neighbor not in seen:  # also what stops a cycle
                        seen.add(neighbor)
                        following.append(neighbor)
            level = sorted(following)
            depth += 1
        return chain

    def find_cycle(self, service_id: str, direction: str = "dependencies") -> list[str]:
        """Return the ids on one cycle reachable from service_id, or [].

        Each service in the list depends on the next one, and the last depends
        on the first. The first id is not repeated. Any reachable cycle and any
        starting point in it are fine. Raise the same errors as
        dependency_chain.
        """
        self._check_start(service_id, direction)
        path = [service_id]
        position = {service_id: 0}  # "visiting": index of each id on the path
        done: set[str] = set()  # "visited": fully explored, no cycle through it
        iterators = [iter(self._neighbors(service_id, direction))]
        while path:
            neighbor = next(iterators[-1], None)
            if neighbor is None:
                iterators.pop()
                finished = path.pop()
                del position[finished]
                done.add(finished)
            elif neighbor in position:
                cycle = path[position[neighbor]:]
                # Walking to dependents follows each edge backward.
                return cycle if direction == "dependencies" else cycle[::-1]
            elif neighbor not in done:
                position[neighbor] = len(path)
                path.append(neighbor)
                iterators.append(iter(self._neighbors(neighbor, direction)))
        return []

    def summarize_status(
        self, service_id: str, direction: str = "dependencies"
    ) -> dict[str, Any]:
        """Return a status report for the full chain, the start included.

        Keys: "total" (number of services), "counts" (status to number, with
        every status present), "worst" (the worst status), "problems" (ids that
        are not healthy, in chain order), "missing" (ids without a record, in
        chain order) and "has_cycle". Raise the same errors as dependency_chain.
        """
        chain = self.dependency_chain(service_id, direction)
        counts = {status: 0 for status in STATUSES}
        for node in chain:
            counts[node.status] += 1
        return {
            "total": len(chain),
            "counts": counts,
            "worst": max((n.status for n in chain), key=_SEVERITY.__getitem__),
            "problems": [n.id for n in chain if n.status != "healthy"],
            "missing": [n.id for n in chain if n.status == "missing"],
            "has_cycle": bool(self.find_cycle(service_id, direction)),
        }

    # -- variants

    def list_paths(
        self, service_id: str, limit: int = 100
    ) -> tuple[list[tuple[tuple[str, ...], str]], bool]:
        """Return (paths, truncated) for the separate dependency paths.

        A path starts at service_id and is a pair (ids, ending). The ending is
        "leaf" when the last service has no dependencies, "missing" when the
        last id has no record, and "cycle" when the last id already appears
        earlier in the same path. Paths come in lexicographic order of ids. At
        most limit paths are returned, and truncated says whether more exist.
        Raise ValueError if limit is not a positive integer.
        """
        self._check_start(service_id, "dependencies")
        _check_int(limit, 1, None, "limit")
        paths: list[tuple[tuple[str, ...], str]] = []
        if not self._neighbors(service_id, "dependencies"):
            return [((service_id,), "leaf")], False
        path = [service_id]
        on_path = {service_id}
        iterators = [iter(self._neighbors(service_id, "dependencies"))]
        while path:
            neighbor = next(iterators[-1], None)
            if neighbor is None:
                iterators.pop()
                on_path.remove(path.pop())
                continue
            if len(paths) == limit:
                return paths, True  # every further step leads to one more path
            if neighbor in on_path:
                paths.append(((*path, neighbor), "cycle"))
            elif neighbor not in self._services:
                paths.append(((*path, neighbor), "missing"))
            elif not self._neighbors(neighbor, "dependencies"):
                paths.append(((*path, neighbor), "leaf"))
            else:
                path.append(neighbor)
                on_path.add(neighbor)
                iterators.append(iter(self._neighbors(neighbor, "dependencies")))
        return paths, False

    def path_to_nearest_problem(
        self, service_id: str, min_status: str = "degraded"
    ) -> list[str]:
        """Return a shortest dependency path to a service in trouble, or [].

        The path runs from service_id to a different service whose status is
        min_status or worse. Among equally near services, end at the smallest
        id. Any shortest path to it is fine. The start itself does not count.
        Raise ValueError if min_status is not in STATUSES.
        """
        self._check_start(service_id, "dependencies")
        _check_choice(min_status, STATUSES, "min_status")
        parent: dict[str, Optional[str]] = {service_id: None}
        level = [service_id]
        while level:
            following = []
            for current in level:
                for neighbor in self._neighbors(current, "dependencies"):
                    if neighbor not in parent:
                        parent[neighbor] = current
                        following.append(neighbor)
            level = sorted(following)
            for candidate in level:
                if _SEVERITY[self._status(candidate)] >= _SEVERITY[min_status]:
                    path = []
                    step: Optional[str] = candidate
                    while step is not None:
                        path.append(step)
                        step = parent[step]
                    return path[::-1]
        return []

    def effective_statuses(self) -> dict[str, str]:
        """Return, for each recorded id, the worst status in its dependency chain.

        The chain includes the service itself. Keys are in input order.
        """
        by_status: dict[str, list[str]] = {status: [] for status in STATUSES}
        for service in self._services.values():
            by_status[service.status].append(service.id)
        by_status["missing"] = list(self.missing_dependencies())
        effective: dict[str, str] = {}
        # Spread the worst status first. The first status to reach a service is
        # then its final answer, so each service is handled once.
        for status in reversed(STATUSES):
            stack = [s for s in by_status[status] if s not in effective]
            effective.update((s, status) for s in stack)
            while stack:
                for dependent in self._neighbors(stack.pop(), "dependents"):
                    if dependent not in effective:
                        effective[dependent] = status
                        stack.append(dependent)
        return {service_id: effective[service_id] for service_id in self._services}

    def missing_dependencies(self) -> dict[str, list[str]]:
        """Return each id without a record, mapped to the services that list it.

        Both the keys and the lists are in sorted order.
        """
        backward = self._edges["dependents"]
        return {s: list(backward[s]) for s in sorted(backward) if s not in self._services}


# ------------------------------------------------- tool layer for an agent

_TOOL_ARGUMENTS = {
    "filter_services": {"attributes", "statuses", "limit", "cursor"},
    "get_dependency_chain": {"service_id", "direction", "min_status", "limit", "cursor"},
    "summarize_status": {"service_id", "direction"},
}


def _page(items: list[dict[str, Any]], arguments: Mapping[str, Any]) -> dict[str, Any]:
    limit = arguments.get("limit", DEFAULT_PAGE_SIZE)
    cursor = arguments.get("cursor", 0)
    _check_int(limit, 1, MAX_PAGE_SIZE, "limit")
    _check_int(cursor, 0, None, "cursor")
    end = cursor + limit
    more = end < len(items)
    return {
        "ok": True,
        "items": items[cursor:end],
        "total": len(items),
        "truncated": more,
        "next_cursor": end if more else None,
    }


def _confidence(missing: int, unknown: int) -> dict[str, Any]:
    # Counted over the whole chain, so a status threshold or a page cannot hide a gap.
    return {
        "level": "partial" if missing or unknown else "high",
        "missing_records": missing,
        "unknown_statuses": unknown,
    }


def _filter_tool(catalog: ServiceCatalog, arguments: Mapping[str, Any]) -> dict[str, Any]:
    attributes = arguments.get("attributes", {})
    if not isinstance(attributes, Mapping):
        raise ValueError("attributes must be an object")
    for name, value in attributes.items():
        if not isinstance(value, str):
            raise ValueError(f"attribute {name!r} must have a string value")
    tests = [attribute_in(name, [value]) for name, value in attributes.items()]
    if "statuses" in arguments:
        if not isinstance(arguments["statuses"], (list, tuple)):
            raise ValueError("statuses must be a list")
        tests.append(status_in(arguments["statuses"]))
    ids = catalog.filter_services(all_of(*tests))
    return _page([{"id": s, "status": catalog._status(s)} for s in ids], arguments)


def _chain_tool(catalog: ServiceCatalog, arguments: Mapping[str, Any]) -> dict[str, Any]:
    min_status = arguments.get("min_status", STATUSES[0])
    _check_choice(min_status, STATUSES, "min_status")
    chain = catalog.dependency_chain(
        arguments.get("service_id"), arguments.get("direction", DIRECTIONS[0])
    )
    shown = [n for n in chain if _SEVERITY[n.status] >= _SEVERITY[min_status]]
    result = _page(
        [{"id": n.id, "depth": n.depth, "status": n.status} for n in shown], arguments
    )
    result["hidden_by_status"] = len(chain) - len(shown)
    statuses = [n.status for n in chain]
    result["confidence"] = _confidence(statuses.count("missing"), statuses.count("unknown"))
    return result


def _summary_tool(catalog: ServiceCatalog, arguments: Mapping[str, Any]) -> dict[str, Any]:
    service_id = arguments.get("service_id")
    direction = arguments.get("direction", DIRECTIONS[0])
    summary = catalog.summarize_status(service_id, direction)
    problems = summary["problems"]
    # sorted is stable, so equal statuses keep the chain order.
    worst_first = sorted(problems, key=lambda s: -_SEVERITY[catalog._status(s)])
    top = worst_first[:MAX_TOP_PROBLEMS]
    return {
        "ok": True,
        "total": summary["total"],
        "counts": summary["counts"],
        "worst": summary["worst"],
        "has_cycle": summary["has_cycle"],
        "complete": not summary["missing"],
        "confidence": _confidence(summary["counts"]["missing"], summary["counts"]["unknown"]),
        "top_problems": [{"id": s, "status": catalog._status(s)} for s in top],
        "more_problems": len(problems) - len(top),
    }


def call_tool(
    catalog: ServiceCatalog, name: str, arguments: Mapping[str, Any]
) -> dict[str, Any]:
    """Return the JSON-ready answer to one agent tool call. Never raise for bad input.

    "filter_services" takes attributes (exact matches), statuses, limit and
    cursor. Its items hold id and status, in input order.
    "get_dependency_chain" takes service_id, direction, min_status, limit and
    cursor. Its items hold id, depth and status, in chain order, and
    "hidden_by_status" counts the services better than min_status.
    The chain and summary answers also hold "confidence": level ("partial" if
    any service in the full chain is missing or unknown, else "high"),
    missing_records and unknown_statuses.
    Both answers hold ok, items, total (before paging), truncated and
    next_cursor (None on the last page). limit runs from 1 to MAX_PAGE_SIZE and
    defaults to DEFAULT_PAGE_SIZE. cursor is a position and defaults to 0.
    "summarize_status" takes service_id and direction. It holds ok, total,
    counts, worst, has_cycle, complete (False if an id has no record),
    top_problems (id and status, worst first, then chain order, at most
    MAX_TOP_PROBLEMS) and more_problems (how many were left out).
    A failure is {"ok": False, "error": {"code", "message"}} with the code
    "unknown_tool", "unknown_service" or "invalid_argument".
    """
    handlers = {
        "filter_services": _filter_tool,
        "get_dependency_chain": _chain_tool,
        "summarize_status": _summary_tool,
    }

    def failure(code: str, message: str) -> dict[str, Any]:
        return {"ok": False, "error": {"code": code, "message": message}}

    if not isinstance(name, str) or name not in handlers:
        return failure("unknown_tool", f"choose one of {sorted(handlers)}")
    if not isinstance(arguments, Mapping):
        return failure("invalid_argument", "arguments must be an object")
    # A misspelled argument must not silently widen the answer.
    unknown = [a for a in arguments if a not in _TOOL_ARGUMENTS[name]]
    if unknown:
        return failure("invalid_argument", f"unexpected arguments: {unknown}")
    try:
        return handlers[name](catalog, arguments)
    except UnknownServiceError as error:
        return failure("unknown_service", str(error))
    except ValueError as error:
        return failure("invalid_argument", str(error))

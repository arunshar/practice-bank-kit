"""a103: Filter JSON events and route them to queues.

A stored expression is parsed once, when it is added, into a small tree of conditions.
Each event is parsed once and then tested against those trees.
The two syntaxes (JSON and text) produce the same tree, so there is one place that checks rules.
"""
from __future__ import annotations

import json
import math
import re
from abc import ABC, abstractmethod
from collections import deque
from collections.abc import Callable, Iterable
from typing import Any

MAX_DEPTH = 100


# ---------------------------------------------------------------- the provided helper

def parse_json(text: str) -> Any:
    """Return the Python value of a JSON text, or raise ValueError for anything that is not JSON."""
    if not isinstance(text, str):
        raise ValueError("JSON input must be a string")

    def reject_constant(name: str) -> Any:
        raise ValueError(f"{name} is not valid JSON")

    def finite_float(digits: str) -> float:
        number = float(digits)
        if not math.isfinite(number):
            raise ValueError(f"number out of range: {digits}")
        return number

    try:
        return json.loads(text, parse_constant=reject_constant, parse_float=finite_float)
    except RecursionError:
        raise ValueError("JSON is nested too deeply") from None


# ---------------------------------------------------------------- values and fields

_MISSING = object()  # differs from None, because a JSON null is a present value


def _kind(value: Any) -> str:
    """Name the JSON type. bool comes first, because bool is a subclass of int in Python."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    return "container"


def _is_scalar(value: Any) -> bool:
    return _kind(value) != "container"


def _typed(value: Any) -> tuple[str, Any]:
    """A hashable key under which 1 equals 1.0 but differs from true and from "1"."""
    return _kind(value), value


def _lookup(event: dict[str, Any], path: tuple[str, ...]) -> Any:
    """Follow object keys. Return _MISSING when a key is absent or a step is not an object."""
    current: Any = event
    for part in path:
        if not isinstance(current, dict) or part not in current:
            return _MISSING
        current = current[part]
    return current


# One indexable demand: the field at this path must hold this typed value.
_Demand = tuple[tuple[str, ...], tuple[str, Any]]
_Load = Callable[[_Demand], int]


# ---------------------------------------------------------------- conditions

class Condition(ABC):
    """One node of a parsed filter expression."""

    @abstractmethod
    def matches(self, event: dict[str, Any]) -> bool:
        """Return whether the event satisfies this condition."""

    def demands(self, load: _Load) -> set[_Demand] | None:
        """A set of demands of which every matching event meets at least one.

        load gives the number of filters already stored under a demand. None means that no
        such set is known, so the filter must be tested on every event."""
        return None


class Compare(Condition):
    """A test of one field against one scalar value."""

    def __init__(self, path: tuple[str, ...], op: str, value: Any) -> None:
        self.path, self.op, self.value = path, op, value

    def matches(self, event: dict[str, Any]) -> bool:
        actual = _lookup(event, self.path)
        if actual is _MISSING:
            return False
        if self.op == "eq":
            return _is_scalar(actual) and _typed(actual) == _typed(self.value)
        if self.op == "ne":
            return not (_is_scalar(actual) and _typed(actual) == _typed(self.value))
        if _kind(actual) != _kind(self.value):
            return False
        if self.op == "lt":
            return actual < self.value
        if self.op == "le":
            return actual <= self.value
        if self.op == "gt":
            return actual > self.value
        return actual >= self.value

    def demands(self, load: _Load) -> set[_Demand] | None:
        return {(self.path, _typed(self.value))} if self.op == "eq" else None


class OneOf(Condition):
    """A test that one field equals any value in a list."""

    def __init__(self, path: tuple[str, ...], values: Iterable[Any]) -> None:
        self.path = path
        self.keys = {_typed(v) for v in values}

    def matches(self, event: dict[str, Any]) -> bool:
        actual = _lookup(event, self.path)
        return actual is not _MISSING and _is_scalar(actual) and _typed(actual) in self.keys

    def demands(self, load: _Load) -> set[_Demand] | None:
        return {(self.path, key) for key in self.keys}


class Exists(Condition):
    """A test that a field is present (or absent)."""

    def __init__(self, path: tuple[str, ...], wanted: bool) -> None:
        self.path, self.wanted = path, wanted

    def matches(self, event: dict[str, Any]) -> bool:
        return (_lookup(event, self.path) is not _MISSING) == self.wanted


class AllOf(Condition):
    def __init__(self, parts: list[Condition]) -> None:
        self.parts = parts

    def matches(self, event: dict[str, Any]) -> bool:
        return all(part.matches(event) for part in self.parts)

    def demands(self, load: _Load) -> set[_Demand] | None:
        # Every part must hold, so the demands of any single part are enough. Take the part with
        # the fewest filters already behind it, so that a common value such as type == "order"
        # does not collect every filter.
        known = [d for d in (part.demands(load) for part in self.parts) if d is not None]
        return min(known, key=lambda d: sum(1 + load(demand) for demand in d), default=None)


class AnyOf(Condition):
    def __init__(self, parts: list[Condition]) -> None:
        self.parts = parts

    def matches(self, event: dict[str, Any]) -> bool:
        return any(part.matches(event) for part in self.parts)

    def demands(self, load: _Load) -> set[_Demand] | None:
        # Any part may be the one that holds, so every part needs known demands.
        result: set[_Demand] = set()
        for part in self.parts:
            demands = part.demands(load)
            if demands is None:
                return None
            result |= demands
        return result


class Negation(Condition):
    def __init__(self, part: Condition) -> None:
        self.part = part

    def matches(self, event: dict[str, Any]) -> bool:
        return not self.part.matches(event)


# ---------------------------------------------------------------- expression tree from JSON

_ORDER_OPS = {"lt", "le", "gt", "ge"}


def _build(node: Any, depth: int = 1) -> Condition:
    """Check one decoded expression node and turn it into a Condition."""
    if depth > MAX_DEPTH:
        raise ValueError(f"expression is nested deeper than {MAX_DEPTH} levels")
    if not isinstance(node, dict):
        raise ValueError("a filter node must be a JSON object")
    keys = set(node)
    if keys == {"and"} or keys == {"or"}:
        name = keys.pop()
        children = node[name]
        if not isinstance(children, list) or not children:
            raise ValueError(f"'{name}' needs a non-empty list")
        parts = [_build(child, depth + 1) for child in children]
        return AllOf(parts) if name == "and" else AnyOf(parts)
    if keys == {"not"}:
        return Negation(_build(node["not"], depth + 1))
    if keys == {"field", "op", "value"}:
        return _build_test(node["field"], node["op"], node["value"])
    raise ValueError(f"unknown filter node with keys {sorted(keys)}")


def _build_test(field: Any, op: Any, value: Any) -> Condition:
    if not isinstance(field, str) or not all(field.split(".")):
        raise ValueError(f"bad field path: {field!r}")
    path = tuple(field.split("."))
    if op == "exists":
        if not isinstance(value, bool):
            raise ValueError("'exists' needs true or false")
        return Exists(path, value)
    if op == "in":
        if not isinstance(value, list) or not value or not all(map(_is_scalar, value)):
            raise ValueError("'in' needs a non-empty list of scalar values")
        return OneOf(path, value)
    if op in ("eq", "ne"):
        if not _is_scalar(value):
            raise ValueError(f"'{op}' needs a scalar value")
        return Compare(path, op, value)
    if isinstance(op, str) and op in _ORDER_OPS:
        if _kind(value) not in ("number", "string"):
            raise ValueError(f"'{op}' needs a number or a string")
        return Compare(path, op, value)
    raise ValueError(f"unknown operator: {op!r}")


# ---------------------------------------------------------------- expression tree from text

_TOKEN = re.compile(r'\s*(?:(?P<string>"(?:[^"\\]|\\.)*")|(?P<symbol>==|!=|<=|>=|<|>|\(|\)|,)'
                    r'|(?P<word>[^\s"(),<>=!]+))')
_SYMBOL_OPS = {"==": "eq", "!=": "ne", "<": "lt", "<=": "le", ">": "gt", ">=": "ge"}
_KEYWORDS = {"AND", "OR", "NOT", "IN", "EXISTS"}


def _tokenize(text: str) -> list[tuple[str, str]]:
    tokens, position, end = [], 0, len(text.rstrip())
    while position < end:
        found = _TOKEN.match(text, position)
        if found is None:
            raise ValueError(f"cannot read the expression at position {position}")
        tokens.append((str(found.lastgroup), found.group(str(found.lastgroup))))
        position = found.end()
    return tokens


class _TextParser:
    """Recursive descent with one method per precedence level: OR, then AND, then NOT."""

    def __init__(self, text: str) -> None:
        self.tokens = _tokenize(text)
        self.next = 0

    def peek(self) -> tuple[str, str]:
        return self.tokens[self.next] if self.next < len(self.tokens) else ("end", "")

    def accept(self, kind: str, text: str) -> bool:
        if self.peek() == (kind, text):
            self.next += 1
            return True
        return False

    def expect(self, kind: str, text: str) -> None:
        if not self.accept(kind, text):
            raise ValueError(f"expected {text!r}, found {self.peek()[1]!r}")

    def parse(self) -> dict[str, Any]:
        node = self.either(1)
        if self.peek()[0] != "end":
            raise ValueError(f"unexpected {self.peek()[1]!r}")
        return node

    def either(self, depth: int) -> dict[str, Any]:
        parts = [self.both(depth)]
        while self.accept("word", "OR"):
            parts.append(self.both(depth))
        return parts[0] if len(parts) == 1 else {"or": parts}

    def both(self, depth: int) -> dict[str, Any]:
        parts = [self.unary(depth)]
        while self.accept("word", "AND"):
            parts.append(self.unary(depth))
        return parts[0] if len(parts) == 1 else {"and": parts}

    def unary(self, depth: int) -> dict[str, Any]:
        if depth > MAX_DEPTH:
            raise ValueError(f"expression is nested deeper than {MAX_DEPTH} levels")
        if self.accept("word", "NOT"):
            return {"not": self.unary(depth + 1)}
        if self.accept("symbol", "("):
            node = self.either(depth + 1)
            self.expect("symbol", ")")
            return node
        if self.accept("word", "EXISTS"):
            return {"field": self.field(), "op": "exists", "value": True}
        return self.test()

    def field(self) -> str:
        kind, text = self.peek()
        if kind != "word" or text in _KEYWORDS:
            raise ValueError(f"expected a field name, found {text!r}")
        self.next += 1
        return text

    def literal(self) -> Any:
        kind, text = self.peek()
        if kind not in ("string", "word"):
            raise ValueError(f"expected a value, found {text!r}")
        self.next += 1
        return parse_json(text)  # the provided helper already knows how to read a JSON value

    def test(self) -> dict[str, Any]:
        field = self.field()
        if self.accept("word", "IN"):
            self.expect("symbol", "(")
            values = [self.literal()]
            while self.accept("symbol", ","):
                values.append(self.literal())
            self.expect("symbol", ")")
            return {"field": field, "op": "in", "value": values}
        kind, text = self.peek()
        if kind != "symbol" or text not in _SYMBOL_OPS:
            raise ValueError(f"expected a comparison, found {text!r}")
        self.next += 1
        return {"field": field, "op": _SYMBOL_OPS[text], "value": self.literal()}


def _parse_filter(expression: str, syntax: str) -> Condition:
    if not isinstance(expression, str):
        raise ValueError("a filter expression must be a string")
    if syntax == "json":
        return _build(parse_json(expression))
    if syntax == "text":
        return _build(_TextParser(expression).parse())
    raise ValueError(f"unknown syntax: {syntax!r}")


def _parse_event(event_text: str) -> dict[str, Any]:
    event = parse_json(event_text)
    if not isinstance(event, dict):
        raise ValueError("an event must be a JSON object")
    return event


def filter_matches(expression: str, event_text: str, syntax: str = "json") -> bool:
    """Return whether one event satisfies one filter expression."""
    condition = _parse_filter(expression, syntax)
    return condition.matches(_parse_event(event_text))


# ---------------------------------------------------------------- the service

def _check_name(value: Any, what: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{what} must be a non-empty string")


class EventRouter:
    """Stores filters and delivers each event to the queues of the filters that it matches."""

    def __init__(self, syntax: str = "json", first_match_only: bool = False,
                 default_queue: str | None = None, dead_letter_queue: str | None = None) -> None:
        if syntax not in ("json", "text"):
            raise ValueError(f"unknown syntax: {syntax!r}")
        self.filters_checked = 0  # how many filter tests have run since creation
        self._syntax = syntax
        self._first_match_only = first_match_only
        self._default_queue = default_queue
        self._filters: dict[str, tuple[int, Condition, str]] = {}  # id -> (sequence, condition, queue)
        self._sequence = 0
        self._queues: dict[str, deque[str]] = {}
        if default_queue is not None:
            _check_name(default_queue, "default queue")
            self._queues[default_queue] = deque()
        self._dead_letter_queue = dead_letter_queue
        if dead_letter_queue is not None:
            _check_name(dead_letter_queue, "dead-letter queue")
            self._queues.setdefault(dead_letter_queue, deque())

    def add_filter(self, filter_id: str, expression: str, queue: str) -> None:
        """Store a filter, and create its output queue if that queue is new."""
        _check_name(filter_id, "filter id")
        _check_name(queue, "queue name")
        if filter_id in self._filters:
            raise ValueError(f"filter {filter_id!r} already exists")
        condition = _parse_filter(expression, self._syntax)  # may raise, so nothing changed yet
        self._filters[filter_id] = (self._sequence, condition, queue)
        self._sequence += 1
        self._queues.setdefault(queue, deque())

    def remove_filter(self, filter_id: str) -> None:
        """Forget a filter. Its queue and the events in it stay."""
        if filter_id not in self._filters:
            raise ValueError(f"unknown filter {filter_id!r}")
        del self._filters[filter_id]

    def route(self, event_text: str) -> list[str]:
        """Return the names of the queues that received the event."""
        try:
            event = _parse_event(event_text)  # may raise, so nothing was delivered yet
        except ValueError:
            # Variant 4. Only a text can be kept for later inspection, so other types still raise.
            if self._dead_letter_queue is None or not isinstance(event_text, str):
                raise
            self._queues[self._dead_letter_queue].append(event_text)
            return [self._dead_letter_queue]
        targets: dict[str, None] = {}  # a dict keeps insertion order and removes repeats
        for _, condition, queue in self._candidates(event):
            if queue in targets:
                continue
            self.filters_checked += 1
            if condition.matches(event):
                targets[queue] = None
                if self._first_match_only:
                    break
        if not targets and self._default_queue is not None:
            targets[self._default_queue] = None
        for queue in targets:
            self._queues[queue].append(event_text)
        return list(targets)

    def receive(self, queue: str) -> str | None:
        """Remove and return the oldest event of a queue, or return None when it is empty."""
        waiting = self._queue(queue)
        return waiting.popleft() if waiting else None

    def pending(self, queue: str) -> list[str]:
        """Return the events that wait in a queue, oldest first."""
        return list(self._queue(queue))

    def _queue(self, name: str) -> deque[str]:
        if name not in self._queues:
            raise ValueError(f"unknown queue {name!r}")
        return self._queues[name]

    def _candidates(self, event: dict[str, Any]) -> Iterable[tuple[int, Condition, str]]:
        """The filters to test, in the order in which they were added."""
        return self._filters.values()


class LargeScaleEventRouter(EventRouter):
    """Variant 3: the same results as EventRouter for a very large number of filters."""

    def __init__(self, syntax: str = "json", first_match_only: bool = False,
                 default_queue: str | None = None, dead_letter_queue: str | None = None) -> None:
        super().__init__(syntax, first_match_only, default_queue, dead_letter_queue)
        # path -> typed value -> ids of the filters that demand this value at this path
        self._index: dict[tuple[str, ...], dict[tuple[str, Any], set[str]]] = {}
        # filter id -> the demands it is stored under. The choice depends on the load at that
        # time, so removal must not compute it again.
        self._stored_under: dict[str, set[_Demand]] = {}
        self._always_test: set[str] = set()

    def add_filter(self, filter_id: str, expression: str, queue: str) -> None:
        """Store a filter, and create its output queue if that queue is new."""
        super().add_filter(filter_id, expression, queue)
        demands = self._filters[filter_id][1].demands(self._load)
        if demands is None:
            self._always_test.add(filter_id)
            return
        self._stored_under[filter_id] = demands
        for path, key in demands:
            self._index.setdefault(path, {}).setdefault(key, set()).add(filter_id)

    def remove_filter(self, filter_id: str) -> None:
        """Forget a filter. Its queue and the events in it stay."""
        if filter_id not in self._filters:
            raise ValueError(f"unknown filter {filter_id!r}")
        for path, key in self._stored_under.pop(filter_id, ()):
            by_value = self._index[path]
            by_value[key].discard(filter_id)
            if not by_value[key]:
                del by_value[key]
            if not by_value:
                del self._index[path]
        self._always_test.discard(filter_id)
        super().remove_filter(filter_id)

    def route(self, event_text: str) -> list[str]:
        """Return the names of the queues that received the event."""
        return super().route(event_text)  # _candidates below narrows the filters it tests

    def _load(self, demand: _Demand) -> int:
        path, key = demand
        return len(self._index.get(path, {}).get(key, ()))

    def _candidates(self, event: dict[str, Any]) -> Iterable[tuple[int, Condition, str]]:
        ids = set(self._always_test)
        for path, by_value in self._index.items():
            actual = _lookup(event, path)
            if actual is not _MISSING and _is_scalar(actual):
                ids |= by_value.get(_typed(actual), set())
        # The sequence number is unique, so the sort never compares two conditions.
        return sorted((self._filters[i] for i in ids), key=lambda entry: entry[0])

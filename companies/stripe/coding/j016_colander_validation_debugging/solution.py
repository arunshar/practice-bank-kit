"""j016: reference solution for the Colander-style bug squash.

This is a small schema library written for practice, in the public style of Colander. It is
not Colander's source code. Each repair carries a "Report N" comment.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from copy import deepcopy
from enum import Enum
from typing import Any


class Marker(Enum):
    """Two special values: null means "no value", and required means "no fallback"."""

    null = "null"
    required = "required"


null = Marker.null
required = Marker.required


def _is_null(value: Any) -> bool:
    """True for the two null-like values. An empty string or list is not null-like."""
    return value is null or value is None


def _flat_messages(msg: Any) -> list[str]:
    """Report 1 and Report 2: list the real messages of any nesting, left to right."""
    found: list[str] = []
    todo = [msg]
    while todo:
        item = todo.pop()
        if isinstance(item, (list, tuple)):
            todo.extend(reversed(item))  # reversed, so that the first item is popped first
        elif item is not None and item != "":
            found.append(item if isinstance(item, str) else str(item))
    return found


class ErrorReport:
    """The methods of Invalid: they build the tree of errors and turn it into messages."""

    node: "Node"
    msg: Any
    children: list["Invalid"]

    def add(self, exc: "Invalid", pos: int | None = None) -> None:
        """Attach a child error. `pos` is the position of the child inside its parent."""
        if pos is not None:
            if isinstance(pos, bool) or not isinstance(pos, int) or pos < 0:
                raise ValueError("pos must be a non-negative integer")
            if self.node.kind._positional:
                exc.index = pos
        self.children.append(exc)

    def __str__(self) -> str:
        return str(self.asdict())

    def messages(self) -> list[str]:
        """Return the real messages of this error alone, without its children."""
        return _flat_messages(self.msg)

    def _paths(self) -> Iterator[tuple["Invalid", ...]]:
        """Yield one tuple of errors, from this error to a leaf, for each leaf."""
        if not self.children:
            yield (self,)
            return
        path = [self]
        pending = [iter(self.children)]
        while pending:
            child = next(pending[-1], None)
            if child is None:
                pending.pop()
                path.pop()
                continue
            path.append(child)
            pending.append(iter(child.children))
            if not child.children:
                yield tuple(path)

    def asdict(
        self,
        translate: Callable[[str], str] | None = None,
        separator: str | None = "; ",
    ) -> dict[str, Any]:
        """Return a dict from dotted field path to the messages for that path."""
        merged: dict[str, list[str]] = {}
        used: dict[str, set[int]] = {}  # the errors that already gave their messages to a key
        for path in self._paths():
            key = ".".join(part for part in map(_key_part, path) if part)
            # Report 2: two inner validators can reject the same field, so add to the entry.
            messages = merged.setdefault(key, [])
            seen = used.setdefault(key, set())
            for exc in path:
                if id(exc) not in seen:
                    seen.add(id(exc))
                    messages.extend(exc.messages())
        if translate is not None:
            merged = {key: [translate(m) for m in msgs] for key, msgs in merged.items()}
        if separator is None:
            return merged
        return {key: separator.join(msgs) for key, msgs in merged.items()}


class Invalid(ErrorReport, Exception):
    """A validation error for one node. It may hold child errors."""

    def __init__(self, node: "Node", msg: Any = None, value: Any = None) -> None:
        super().__init__(node, msg)
        self.node = node
        self.msg = msg  # a string, None, or a list that may hold more lists
        self.value = value
        self.index: int | None = None  # set when the parent is a Sequence or a Tuple
        self.children: list[Invalid] = []


def _key_part(exc: Invalid) -> str:
    return exc.node.name if exc.index is None else str(exc.index)


# ---------------------------------------------------------------- validators

Validator = Callable[["Node", Any], None]


def _failures(validators: tuple[Validator, ...], node: "Node", value: Any) -> list[Invalid]:
    failures = []
    for validator in validators:
        try:
            validator(node, value)
        except Invalid as exc:
            failures.append(exc)
    return failures


def _combined(node: "Node", value: Any, failures: list[Invalid]) -> Invalid:
    """Join several errors about one node into one error, and keep all their children."""
    combined = Invalid(node, [exc.msg for exc in failures], value)
    for exc in failures:
        combined.children.extend(exc.children)
    return combined


class All:
    """Accept a value when every validator accepts it. Otherwise raise one combined Invalid."""

    def __init__(self, *validators: Validator) -> None:
        self.validators = validators

    def __call__(self, node: "Node", value: Any) -> None:
        failures = _failures(self.validators, node, value)
        if failures:
            raise _combined(node, value, failures)


class AnyOf:
    """Accept a value when at least one validator accepts it. Otherwise raise one combined Invalid."""

    def __init__(self, *validators: Validator) -> None:
        if not validators:
            raise ValueError("AnyOf needs at least one validator")
        self.validators = validators

    def __call__(self, node: "Node", value: Any) -> None:
        failures = _failures(self.validators, node, value)
        if len(failures) == len(self.validators):
            raise _combined(node, value, failures)


class Range:
    """Accept a number from `min` to `max`, with both ends included."""

    def __init__(self, min: int | None = None, max: int | None = None) -> None:
        if min is not None and max is not None and min > max:
            raise ValueError("min must not exceed max")
        self.min, self.max = min, max

    def __call__(self, node: "Node", value: Any) -> None:
        if self.min is not None and value < self.min:
            raise Invalid(node, f"{value} is less than {self.min}", value)
        if self.max is not None and value > self.max:
            raise Invalid(node, f"{value} is greater than {self.max}", value)


class Length:
    """Accept a string or a list whose length is from `min` to `max`, with both ends included."""

    def __init__(self, min: int = 0, max: int | None = None) -> None:
        if min < 0 or (max is not None and max < min):
            raise ValueError("need 0 <= min <= max")
        self.min, self.max = min, max

    def __call__(self, node: "Node", value: Any) -> None:
        if len(value) < self.min:
            raise Invalid(node, f"Shorter than {self.min}", value)
        if self.max is not None and len(value) > self.max:
            raise Invalid(node, f"Longer than {self.max}", value)


# ---------------------------------------------------------------- kinds of node

class Kind:
    """The base of every kind of node."""

    _positional = False  # True when the children are known by position

    def _check(self, node: "Node") -> None:
        """Raise ValueError when the node has the wrong children for its kind."""
        if node.children:
            raise ValueError(f"{type(self).__name__} takes no children")

    def _is_blank(self, node: "Node", value: Any) -> bool:
        """Return True when a value that is not null-like still holds no data."""
        return False

    def serialize(self, node: "Node", value: Any) -> Any:
        raise NotImplementedError

    def deserialize(self, node: "Node", value: Any) -> Any:
        raise NotImplementedError


class String(Kind):
    """Text on both sides."""

    def serialize(self, node: "Node", value: Any) -> str:
        if not isinstance(value, str):
            raise Invalid(node, "Not a string", value)
        return value

    def deserialize(self, node: "Node", value: Any) -> str:
        return self.serialize(node, value)


class Integer(Kind):
    """An int in Python, and a decimal string on the wire."""

    def serialize(self, node: "Node", value: Any) -> str:
        if isinstance(value, bool) or not isinstance(value, int):
            raise Invalid(node, "Not a number", value)
        return str(value)

    def deserialize(self, node: "Node", value: Any) -> int:
        if isinstance(value, int) and not isinstance(value, bool):
            return value
        # int() alone would also accept "1_0", " 7 " and digits outside ASCII.
        if not isinstance(value, str) or not re.fullmatch(r"[+-]?[0-9]+", value):
            raise Invalid(node, "Not a number", value)
        try:
            return int(value)
        except ValueError:  # Python limits the number of digits that int() converts
            raise Invalid(node, "Not a number", value) from None


def _run_children(
    node: "Node", value: Any, jobs: list[tuple[int, "Node", Any]], method: str
) -> list[Any]:
    """Call `method` on each child, and raise one Invalid that holds every child error."""
    results, error = [], None
    for pos, child, item in jobs:
        try:
            results.append(getattr(child, method)(item))
        except Invalid as exc:
            if error is None:
                error = Invalid(node, None, value)
            error.add(exc, pos)
    if error is not None:
        raise error
    return results


class Mapping(Kind):
    """A dict with one named child node for each known key."""

    def _check(self, node: "Node") -> None:
        names = [child.name for child in node.children]
        if "" in names or len(set(names)) != len(names):
            raise ValueError("the children of a Mapping need unique, non-empty names")

    def _run(self, node: "Node", value: Any, method: str) -> dict[str, Any]:
        if not isinstance(value, dict):
            raise Invalid(node, "Not a mapping", value)
        jobs = [(i, child, value.get(child.name, null)) for i, child in enumerate(node.children)]
        results = _run_children(node, value, jobs, method)
        return {child.name: result for child, result in zip(node.children, results)}

    def serialize(self, node: "Node", value: Any) -> dict[str, Any]:
        return self._run(node, value, "serialize")

    def deserialize(self, node: "Node", value: Any) -> dict[str, Any]:
        return self._run(node, value, "deserialize")


class Sequence(Kind):
    """A list of any length. Its one child node describes every item."""

    _positional = True

    def _check(self, node: "Node") -> None:
        if len(node.children) != 1:
            raise ValueError("a Sequence needs exactly one child")

    def _is_blank(self, node: "Node", value: Any) -> bool:
        # Report 3: all() is True for an empty list, which is the wanted answer.
        # The faulty version also asked for a non-empty list.
        return isinstance(value, (list, tuple)) and all(_is_null(item) for item in value)

    def _run(self, node: "Node", value: Any, method: str) -> list[Any]:
        if not isinstance(value, (list, tuple)):
            raise Invalid(node, "Not a list", value)
        jobs = [(i, node.children[0], item) for i, item in enumerate(value)]
        return _run_children(node, value, jobs, method)

    def serialize(self, node: "Node", value: Any) -> list[Any]:
        return self._run(node, value, "serialize")

    def deserialize(self, node: "Node", value: Any) -> list[Any]:
        return self._run(node, value, "deserialize")


class Tuple(Kind):
    """A list of fixed length, with one child node for each position."""

    _positional = True

    def _check(self, node: "Node") -> None:
        if not node.children:
            raise ValueError("a Tuple needs at least one child")

    def _is_blank(self, node: "Node", value: Any) -> bool:
        return (
            isinstance(value, (list, tuple))
            and len(value) in (0, len(node.children))
            and all(_is_null(item) for item in value)
        )

    def _run(self, node: "Node", value: Any, method: str) -> list[Any]:
        if not isinstance(value, (list, tuple)):
            raise Invalid(node, "Not a list", value)
        if len(value) != len(node.children):
            raise Invalid(node, f"Expected {len(node.children)} items, got {len(value)}", value)
        jobs = [(i, child, item) for i, (child, item) in enumerate(zip(node.children, value))]
        return _run_children(node, value, jobs, method)

    def serialize(self, node: "Node", value: Any) -> list[Any]:
        if isinstance(value, (list, tuple)) and not value:
            value = [null] * len(node.children)  # Report 3: each child fills in its own default
        return self._run(node, value, "serialize")

    def deserialize(self, node: "Node", value: Any) -> tuple[Any, ...]:
        return tuple(self._run(node, value, "deserialize"))


# ---------------------------------------------------------------- the schema node

class Node:
    """One node of a schema."""

    def __init__(
        self,
        kind: Kind,
        *children: "Node",
        name: str = "",
        default: Any = null,
        missing: Any = required,
        validator: Validator | None = None,
    ) -> None:
        self.kind = kind
        self.children = children
        self.name = name
        self.default = default
        self.missing = missing
        self.validator = validator
        kind._check(self)

    def serialize(self, value: Any = null) -> Any:
        """Return the wire form of a Python value, or raise Invalid."""
        if not _is_null(self.default) and (_is_null(value) or self.kind._is_blank(self, value)):
            value = self.default
        if _is_null(value):
            return null
        return self.kind.serialize(self, value)

    def deserialize(self, value: Any = null) -> Any:
        """Return the validated Python value of a wire value, or raise Invalid."""
        if _is_null(value) or value == "":
            if self.missing is required:
                raise Invalid(self, "Required", value)
            return deepcopy(self.missing)  # callers must not share one mutable fallback
        result = self.kind.deserialize(self, value)
        if self.validator is not None:
            self.validator(self, result)
        return result

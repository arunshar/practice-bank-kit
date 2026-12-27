"""Refund decision tree evaluator.

A tree of field checks is parsed once and then applied to many refund requests.
RefundRules offers three views of the same tree:

* decide: walk from the root to a leaf for one request.
* explain: the same result, plus the checks that led to it.
* decide_all: a balanced evaluation plan for large batches on deep trees.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field as dataclass_field
from typing import NamedTuple, Union

Value = Union[bool, int, str]
Request = dict[str, Value]


class Check(NamedTuple):
    """An internal node. A true test moves to node id left, and a false test to node id right."""
    field: str
    op: str
    value: Value
    left: int
    right: int


class Leaf(NamedTuple):
    """A final node that holds a result."""
    result: str


Node = Union[Check, Leaf]

_ORDERING = {"<", "<=", ">", ">="}
_OPERATORS = _ORDERING | {"==", "!="}
_NEGATED = {"<": ">=", "<=": ">", ">": "<=", ">=": "<", "==": "!=", "!=": "=="}
_ASCII_DIGITS = frozenset("0123456789")


def _is_digits(text: str) -> bool:
    return bool(text) and all(ch in _ASCII_DIGITS for ch in text)


def _parse_count(text: str, name: str) -> int:
    if not _is_digits(text):
        raise ValueError(f"{name} must be a non-negative integer, got {text!r}")
    return int(text)


def _is_integer(value: Value) -> bool:
    # bool is a subclass of int in Python, so it has to be ruled out by name.
    return isinstance(value, int) and not isinstance(value, bool)


def parse_value(text: str) -> Value:
    """Return the boolean, integer or string that the text stands for."""
    if text == "true":
        return True
    if text == "false":
        return False
    digits = text[1:] if text.startswith("-") else text
    return int(text) if _is_digits(digits) else text


def parse_node(line: str) -> Node:
    """Return the Check or Leaf that one input line describes."""
    parts = line.split()
    if len(parts) == 2 and parts[0] == "L":
        return Leaf(parts[1])
    if len(parts) == 6 and parts[0] == "I":
        _, field, op, value, left, right = parts
        return Check(field, op, parse_value(value),
                    _parse_count(left, "left child"), _parse_count(right, "right child"))
    raise ValueError(f"bad node line: {line!r}")


def parse_request(line: str) -> Request:
    """Return the fields of one request line as a dictionary."""
    parts = line.split()
    if not parts:
        raise ValueError("empty request line")
    if _parse_count(parts[0], "field count") != len(parts) - 1:
        raise ValueError(f"field count does not match the line: {line!r}")
    request: Request = {}
    for token in parts[1:]:
        key, equals, value = token.partition("=")  # only the first '=' separates
        if not key or not equals:
            raise ValueError(f"bad field: {token!r}")
        if key in request:
            raise ValueError(f"repeated field: {key!r}")
        request[key] = parse_value(value)
    return request


def compare(actual: Value, op: str, expected: Value) -> bool:
    """Return whether `actual op expected` is true."""
    if op == "==":
        return actual == expected
    if op == "!=":
        return actual != expected
    if op not in _ORDERING:
        raise ValueError(f"unknown operator: {op!r}")
    if not (_is_integer(actual) and _is_integer(expected)):
        raise ValueError(f"{op} needs two integers, got {actual!r} and {expected!r}")
    if op == "<":
        return actual < expected
    if op == "<=":
        return actual <= expected
    if op == ">":
        return actual > expected
    return actual >= expected


def _typed(value: Value) -> tuple[str, Value]:
    return type(value).__name__, value


@dataclass
class _Constraint:
    """The combined demand of several checks on one field.

    Ordering checks narrow the integer range [low, high). Equality checks fix one
    required value or add to the set of excluded values.
    """
    numeric: bool = False
    low: float = float("-inf")
    high: float = float("inf")
    required: set[tuple[str, Value]] = dataclass_field(default_factory=set)
    excluded: set[tuple[str, Value]] = dataclass_field(default_factory=set)

    def add(self, op: str, value: Value) -> None:
        """Narrow the constraint so that `field op value` must hold."""
        if op == "==":
            self.required.add(_typed(value))
        elif op == "!=":
            self.excluded.add(_typed(value))
        else:
            self.numeric = True
            if op == ">=":
                self.low = max(self.low, value)
            elif op == ">":
                self.low = max(self.low, value + 1)
            elif op == "<":
                self.high = min(self.high, value)
            else:
                self.high = min(self.high, value + 1)

    def allows(self, value: Value) -> bool:
        """Return whether the value meets every demand added so far."""
        if self.numeric and not (_is_integer(value) and self.low <= value <= self.high):
            return False
        key = _typed(value)
        if self.required and self.required != {key}:
            return False
        return key not in self.excluded


class _Split(NamedTuple):
    """A plan step: go to inside if every constraint holds, and to outside otherwise."""
    constraints: list[tuple[str, _Constraint]]
    inside: int
    outside: int


class RefundRules:
    """A validated refund decision tree. Node id i is nodes[i - 1], and node 1 is the root."""

    def __init__(self, nodes: list[Node]) -> None:
        self._nodes = list(nodes)
        self._parent: dict[int, int] = {}
        self._link_children()
        self._preorder = self._walk_preorder()
        if len(self._preorder) != len(self._nodes):
            raise ValueError("some nodes are not reachable from node 1")
        self._plan: list[_Split | int] | None = None

    def _node(self, node_id: int) -> Node:
        return self._nodes[node_id - 1]

    def _link_children(self) -> None:
        """Validate every check and record the parent of every child."""
        count = len(self._nodes)
        if count == 0:
            raise ValueError("at least one node is needed")
        for node_id, node in enumerate(self._nodes, start=1):
            if isinstance(node, Leaf):
                continue
            if node.op not in _OPERATORS:
                raise ValueError(f"node {node_id}: unknown operator {node.op!r}")
            if node.op in _ORDERING and not _is_integer(node.value):
                raise ValueError(f"node {node_id}: {node.op} needs an integer")
            for child in (node.left, node.right):
                if not 1 <= child <= count:
                    raise ValueError(f"node {node_id}: bad child id {child}")
                if child == 1 or child in self._parent:
                    raise ValueError(f"node {child} is the root or already has a parent")
                self._parent[child] = node_id

    def _walk_preorder(self) -> list[int]:
        order: list[int] = []
        stack = [1]
        while stack:
            node_id = stack.pop()
            order.append(node_id)
            node = self._node(node_id)
            if isinstance(node, Check):
                stack += [node.right, node.left]
        return order

    @staticmethod
    def _passes(node: Check, request: Request) -> bool:
        if node.field not in request:
            raise ValueError(f"request has no field {node.field!r}")
        return compare(request[node.field], node.op, node.value)

    def decide(self, request: Request) -> str:
        """Return the result for one request."""
        node = self._node(1)
        while isinstance(node, Check):
            node = self._node(node.left if self._passes(node, request) else node.right)
        return node.result

    def explain(self, request: Request) -> tuple[str, list[tuple[int, bool]]]:
        """Return the result and the (node id, outcome) pairs that led to it, root first."""
        trail: list[tuple[int, bool]] = []

        def visit(node_id: int) -> str:
            node = self._node(node_id)
            if isinstance(node, Leaf):
                return node.result
            outcome = self._passes(node, request)
            trail.append((node_id, outcome))
            return visit(node.left if outcome else node.right)

        return visit(1), trail

    def decide_all(self, requests: list[Request]) -> list[str]:
        """Return the result for each request, in order.

        The plan halves the tree at each step, so a request needs O(log N) steps
        of O(K) work even when the tree is a long chain.
        """
        if self._plan is None:
            self._plan = self._build_plan()
        return [self._run_plan(self._plan, request) for request in requests]

    def _build_plan(self) -> list[_Split | int]:
        """Split the tree at balanced edges. An int entry is the id of the final node."""
        plan: list[_Split | int] = [0]
        size = [0] * (len(self._nodes) + 1)
        pending = [(0, self._preorder)]
        while pending:
            slot, piece = pending.pop()
            total = len(piece)
            if total == 1:
                plan[slot] = piece[0]
                continue
            for node_id in piece:
                size[node_id] = 1
            for node_id in reversed(piece[1:]):
                size[self._parent[node_id]] += size[node_id]
            cut = min(range(1, total), key=lambda i: abs(total - 2 * size[piece[i]]))
            end = cut + size[piece[cut]]
            inside = len(plan)
            plan += [0, 0]
            plan[slot] = _Split(self._constraints_between(piece[0], piece[cut]), inside, inside + 1)
            pending.append((inside, piece[cut:end]))
            pending.append((inside + 1, piece[:cut] + piece[end:]))
        return plan

    def _constraints_between(self, top: int, bottom: int) -> list[tuple[str, _Constraint]]:
        """Merge the checks on the path from top to bottom into one constraint per field."""
        merged: dict[str, _Constraint] = {}
        child = bottom
        while child != top:
            parent = self._parent[child]
            node = self._node(parent)
            op = node.op if child == node.left else _NEGATED[node.op]
            merged.setdefault(node.field, _Constraint()).add(op, node.value)
            child = parent
        return list(merged.items())

    def _run_plan(self, plan: list[_Split | int], request: Request) -> str:
        step = plan[0]
        while isinstance(step, _Split):
            reached = all(name in request and constraint.allows(request[name])
                          for name, constraint in step.constraints)
            step = plan[step.inside if reached else step.outside]
        node = self._node(step)
        if isinstance(node, Leaf):
            return node.result
        self._passes(node, request)
        raise ValueError(f"request stopped at node {step}, which is not a leaf")


def solve(text: str) -> str:
    """Return the output text, one result per line, for the whole input text."""
    lines = [line for line in text.split("\n") if line.strip()]
    header = lines[0].split() if lines else []
    if len(header) != 2:
        raise ValueError("the first line must hold N and Q")
    n, q = _parse_count(header[0], "N"), _parse_count(header[1], "Q")
    if len(lines) != 1 + n + q:
        raise ValueError(f"expected {1 + n + q} lines, got {len(lines)}")
    rules = RefundRules([parse_node(line) for line in lines[1:n + 1]])
    return "\n".join(rules.decide(parse_request(line)) for line in lines[n + 1:])


if __name__ == "__main__":
    print(solve(sys.stdin.read()))

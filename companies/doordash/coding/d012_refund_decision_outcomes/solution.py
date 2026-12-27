"""d012: evaluate a refund decision tree for many requests."""
from __future__ import annotations

import sys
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
_ASCII_DIGITS = frozenset("0123456789")


# ---------------------------------------------------------------- parsing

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


# ---------------------------------------------------------------- comparing

def compare(actual: Value, op: str, expected: Value) -> bool:
    """Return whether `actual op expected` is true."""
    if op in ("==", "!="):
        # The type check stops Python from treating True as 1 and False as 0.
        same = type(actual) is type(expected) and actual == expected
        return same if op == "==" else not same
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


class _FieldRule:
    """Everything that a group of tests on one field demands of that field's value."""
    __slots__ = ("integer_only", "low", "high", "required", "excluded", "contradiction")

    def __init__(self) -> None:
        self.integer_only = False
        self.low: int | None = None    # inclusive
        self.high: int | None = None   # inclusive
        self.required: tuple[type, Value] | None = None
        self.excluded: set[tuple[type, Value]] = set()
        self.contradiction = False

    def add(self, op: str, value: Value, outcome: bool) -> None:
        """Add the demand that `field op value` came out as outcome."""
        if op in ("==", "!="):
            key = (type(value), value)
            if (op == "==") != outcome:
                self.excluded.add(key)
            elif self.required is not None and self.required != key:
                self.contradiction = True
            else:
                self.required = key
            return
        self.integer_only = True
        if not outcome:
            op = {"<": ">=", "<=": ">", ">": "<=", ">=": "<"}[op]
        if op in (">", ">="):
            bound = value + 1 if op == ">" else value
            self.low = bound if self.low is None else max(self.low, bound)
        else:
            bound = value - 1 if op == "<" else value
            self.high = bound if self.high is None else min(self.high, bound)

    def accepts(self, value: Value) -> bool:
        if self.contradiction or (self.integer_only and not _is_integer(value)):
            return False
        if self.low is not None and value < self.low:
            return False
        if self.high is not None and value > self.high:
            return False
        if self.required is None and not self.excluded:
            return True
        key = (type(value), value)
        return (self.required is None or key == self.required) and key not in self.excluded


# ---------------------------------------------------------------- evaluating

class RefundRules:
    """Return results for refund requests from a list of nodes. Node id i is nodes[i - 1]."""

    def __init__(self, nodes: list[Node]) -> None:
        self._nodes: list[Node | None] = [None, *nodes]  # slot 0 is unused
        self._parent = [0] * (len(nodes) + 1)
        self._preorder: list[int] = []
        self._plan: list[tuple] | None = None  # built on the first decide_all call
        self._check()

    def _check(self) -> None:
        """Raise ValueError unless the nodes form one tree whose root is node 1."""
        count = len(self._nodes) - 1
        if count == 0:
            raise ValueError("at least one node is needed")
        for node_id in range(1, count + 1):
            node = self._nodes[node_id]
            if isinstance(node, Leaf):
                continue
            if node.op not in _OPERATORS:
                raise ValueError(f"unknown operator: {node.op!r}")
            if node.op in _ORDERING and not _is_integer(node.value):
                raise ValueError(f"node {node_id}: {node.op} needs an integer")
            for child in (node.left, node.right):
                if not 1 <= child <= count:
                    raise ValueError(f"node {node_id}: bad child id {child}")
                if child == 1 or self._parent[child]:
                    raise ValueError(f"node {child} is the root or already has a parent")
                self._parent[child] = node_id
        # Every node has at most one parent, so a loop cannot be reached from the root.
        # A node that this walk misses is therefore detached or part of a loop.
        stack = [1]
        while stack:
            node_id = stack.pop()
            self._preorder.append(node_id)
            node = self._nodes[node_id]
            if isinstance(node, Check):
                stack.append(node.right)
                stack.append(node.left)
        if len(self._preorder) != count:
            raise ValueError("some nodes are not reachable from node 1")

    def _step(self, node: Check, request: Request) -> bool:
        if node.field not in request:
            raise ValueError(f"request has no field {node.field!r}")
        return compare(request[node.field], node.op, node.value)

    def decide(self, request: Request) -> str:
        """Return the result for one request."""
        node = self._nodes[1]
        while isinstance(node, Check):
            node = self._nodes[node.left if self._step(node, request) else node.right]
        return node.result

    def explain(self, request: Request) -> tuple[str, list[tuple[int, bool]]]:
        """Return the result and the (node id, test outcome) pairs that led to it, root first."""
        trail: list[tuple[int, bool]] = []
        node_id = 1
        node = self._nodes[node_id]
        while isinstance(node, Check):
            outcome = self._step(node, request)
            trail.append((node_id, outcome))
            node_id = node.left if outcome else node.right
            node = self._nodes[node_id]
        return node.result, trail

    def decide_all(self, requests: list[Request]) -> list[str]:
        """Return the same results as decide, one per request, and stay fast when the height is large."""
        if self._plan is None:
            self._plan = self._build_plan()
        return [self._decide_with_plan(request) for request in requests]

    # The plan is a binary tree over connected pieces of the decision tree.
    # An inner entry is (rules, inside, outside). It asks whether the request gets from the
    # top of the piece to a chosen node c. "inside" is the piece below c (c included), and
    # "outside" is the rest. A final entry is (None, node_id, 0).
    def _build_plan(self) -> list[tuple]:
        size = [0] * len(self._nodes)
        plan: list[tuple] = [()]
        work: list[tuple[int, list[int]]] = [(0, self._preorder)]
        while work:
            slot, piece = work.pop()
            if len(piece) == 1:
                plan[slot] = (None, piece[0], 0)
                continue
            # Sizes inside this piece: children come after parents, so go backwards.
            for node_id in piece:
                size[node_id] = 1
            for index in range(len(piece) - 1, 0, -1):
                size[self._parent[piece[index]]] += size[piece[index]]
            # Cut where the larger side is smallest.
            total = len(piece)
            cut = min(range(1, total), key=lambda i: abs(2 * size[piece[i]] - total))
            end = cut + size[piece[cut]]  # a subtree is one block of the preorder list
            inside, outside = len(plan), len(plan) + 1
            plan += [(), ()]
            plan[slot] = (self._path_rules(piece[0], piece[cut]), inside, outside)
            work.append((inside, piece[cut:end]))
            work.append((outside, piece[:cut] + piece[end:]))
        return plan

    def _path_rules(self, top: int, bottom: int) -> list[tuple[str, _FieldRule]]:
        """Merge every test between top and bottom into one rule for each field."""
        rules: dict[str, _FieldRule] = {}
        child = bottom
        while child != top:
            parent = self._parent[child]
            node = self._nodes[parent]
            rules.setdefault(node.field, _FieldRule()).add(node.op, node.value, child == node.left)
            child = parent
        return list(rules.items())

    def _decide_with_plan(self, request: Request) -> str:
        rules, first, second = self._plan[0]
        while rules is not None:
            reached = all(field in request and rule.accepts(request[field]) for field, rule in rules)
            rules, first, second = self._plan[first if reached else second]
        node = self._nodes[first]
        if isinstance(node, Check):
            # Only a request that decide() rejects can stop at a test, so this call raises.
            self._step(node, request)
            raise AssertionError("a valid request must end at a leaf")
        return node.result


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

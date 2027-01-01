"""w066: Write an arithmetic expression tree as text with the fewest parentheses."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class Node:
    """A leaf with a name or number, or an operator with its operands.

    A unary minus is a node with the value "-", no left child and a right child.
    """

    value: str
    left: Node | None = None
    right: Node | None = None


# A higher level binds tighter.
_LEVEL = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 4}
_UNARY_LEVEL = 3
_LEAF_LEVEL = 5
_LEAF = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|[0-9]+")
_TOKEN = re.compile(r"[ \t]*([A-Za-z_][A-Za-z0-9_]*|[0-9]+|[-+*/^()])")


def _level_of(node: Node | None, extended: bool) -> int:
    """Return how tightly the top of this subtree binds. Raise ValueError if it is malformed."""
    if not isinstance(node, Node) or not isinstance(node.value, str):
        raise ValueError("every node of the tree must be a Node with a text value")
    if node.left is None and node.right is None:
        if not _LEAF.fullmatch(node.value):
            raise ValueError(f"bad leaf {node.value!r}")
        return _LEAF_LEVEL
    if extended and node.value == "-" and node.left is None:
        return _UNARY_LEVEL
    if node.value not in _LEVEL or (node.value == "^" and not extended):
        raise ValueError(f"unknown operator {node.value!r}")
    if node.left is None or node.right is None:
        raise ValueError(f"operator {node.value!r} needs two operands")
    return _LEVEL[node.value]


def _write(root: Node, exact: bool, extended: bool) -> str:
    _level_of(root, extended)
    out: list[str] = []
    todo: list[Node | str] = [root]  # an explicit stack, so a deep tree is safe

    def operand(child: Node, least: int) -> list[Node | str]:
        """The child needs a pair when it binds more loosely than this place allows."""
        return ["(", child, ")"] if _level_of(child, extended) < least else [child]

    while todo:
        item = todo.pop()
        if isinstance(item, str):
            out.append(item)
            continue
        level = _level_of(item, extended)
        if level == _LEAF_LEVEL:
            out.append(item.value)
            continue
        if level == _UNARY_LEVEL:
            parts: list[Node | str] = ["-", *operand(item.right, _UNARY_LEVEL)]
        else:
            if item.value == "^":  # it groups from the right, and -b may follow it
                least_left, least_right = _LEAF_LEVEL, _UNARY_LEVEL
            else:
                strict = exact or item.value in ("-", "/")
                least_left, least_right = level, level + strict
            parts = [
                *operand(item.left, least_left),
                f" {item.value} ",
                *operand(item.right, least_right),
            ]
        todo.extend(reversed(parts))
    return "".join(out)


def to_infix(root: Node) -> str:
    """Return text that has the value of the tree over exact numbers, with the fewest pairs.

    The operators are + - * /. Raise ValueError for a malformed tree.
    """
    return _write(root, exact=False, extended=False)


def to_infix_exact(root: Node) -> str:
    """Variant 1: Return text that parses back to the same tree, with the fewest pairs.

    The operators are + - * /. Raise ValueError for a malformed tree.
    """
    return _write(root, exact=True, extended=False)


def to_infix_extended(root: Node) -> str:
    """Variant 2: Return text that parses back to the same tree, with ^ and unary minus allowed.

    Raise ValueError for a malformed tree.
    """
    return _write(root, exact=True, extended=True)


def _tokens(text: str) -> list[str]:
    tokens, at, end = [], 0, len(text.rstrip(" \t"))
    while at < end:
        match = _TOKEN.match(text, at)
        if match is None:
            raise ValueError(f"unexpected character at index {at}")
        tokens.append(match.group(1))
        at = match.end()
    return tokens


def parse_infix(text: str) -> Node:
    """Variant 3: Return the tree of an infix text with + - * / ^, unary minus and parentheses.

    Raise ValueError when the text is not a complete expression.
    """
    operands: list[Node] = []
    waiting: list[str] = []  # operators and open parentheses; "neg" is a unary minus

    def level(operator: str) -> int:
        return _UNARY_LEVEL if operator == "neg" else _LEVEL[operator]

    def build_top() -> None:
        operator = waiting.pop()
        right = operands.pop()
        if operator == "neg":
            operands.append(Node("-", None, right))
        else:
            operands.append(Node(operator, operands.pop(), right))

    need_operand = True
    for token in _tokens(text):
        if token == "(":
            if not need_operand:
                raise ValueError("an operator is missing before '('")
            waiting.append(token)
        elif token == ")":
            if need_operand:
                raise ValueError("an operand is missing before ')'")
            while waiting and waiting[-1] != "(":
                build_top()
            if not waiting:
                raise ValueError("')' has no matching '('")
            waiting.pop()
        elif token in _LEVEL:
            if need_operand:
                if token != "-":
                    raise ValueError(f"an operand is missing before {token!r}")
                waiting.append("neg")  # a prefix never completes an earlier operator
                continue
            while waiting and waiting[-1] != "(" and (
                level(waiting[-1]) > level(token)
                or (level(waiting[-1]) == level(token) and token != "^")
            ):
                build_top()
            waiting.append(token)
            need_operand = True
        else:
            if not need_operand:
                raise ValueError(f"an operator is missing before {token!r}")
            operands.append(Node(token))
            need_operand = False
    if need_operand:
        raise ValueError("the text ends where an operand is needed")
    while waiting:
        if waiting[-1] == "(":
            raise ValueError("'(' has no matching ')'")
        build_top()
    return operands[0]

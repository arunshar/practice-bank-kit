"""u013: Serialize and deserialize binary and N-ary trees.

Every function uses an explicit stack or queue, so deep trees do not hit the
recursion limit. Each one runs in time linear in the size of its input.
"""

from __future__ import annotations

import json
import re
import sys
from collections import deque
from typing import Any


class TreeNode:
    """A binary tree node with a value and optional left and right children."""

    def __init__(
        self,
        value: Any,
        left: TreeNode | None = None,
        right: TreeNode | None = None,
    ) -> None:
        self.value = value
        self.left = left
        self.right = right


# An N-ary node is {"val": int, "children": [nodes]}, and None is the empty tree.
NaryTree = dict[str, Any]

_INTEGER = re.compile(r"0|-?[1-9][0-9]*")
_BRACKET_SYMBOLS = re.compile(r"([\[\],])")


def _require_text(data: str) -> None:
    if not isinstance(data, str):
        raise ValueError("data must be a string")


def _to_int(token: str) -> int:
    """Parse an integer in canonical decimal form."""
    if not _INTEGER.fullmatch(token):
        raise ValueError(f"invalid integer: {token!r}")
    return int(token)


def _mark_visited(node: Any, visited: set[int]) -> None:
    """Record a node and reject one that was already reached."""
    if id(node) in visited:
        raise ValueError("a node is reachable more than once")
    visited.add(id(node))


# ---------------------------------------------------------------- binary tree


def serialize(root: TreeNode | None) -> str:
    """Encode a binary tree in preorder, with "#" for each missing child."""
    tokens: list[str] = []
    visited: set[int] = set()
    stack = [root]
    while stack:
        node = stack.pop()
        if node is None:
            tokens.append("#")
            continue
        _mark_visited(node, visited)
        if type(node.value) is not int:
            raise ValueError(f"value must be an integer: {node.value!r}")
        tokens.append(str(node.value))
        stack.append(node.right)
        stack.append(node.left)
    return ",".join(tokens)


def deserialize(data: str) -> TreeNode | None:
    """Rebuild the binary tree encoded by serialize."""
    _require_text(data)
    sentinel = TreeNode(None)
    slots: list[tuple[TreeNode, str]] = [(sentinel, "left")]
    for token in data.split(","):
        if not slots:
            raise ValueError("unexpected data after the tree")
        parent, side = slots.pop()
        if token == "#":
            continue
        node = TreeNode(_to_int(token))
        setattr(parent, side, node)
        slots.append((node, "right"))
        slots.append((node, "left"))
    if slots:
        raise ValueError("the data is incomplete")
    return sentinel.left


# ---------------------------------------------------------------- N-ary tree


def _open_nary_node(node: Any, visited: set[int]) -> tuple[int, list[NaryTree]]:
    """Validate one N-ary node and return its value and children."""
    if type(node) is not dict or set(node) != {"val", "children"}:
        raise ValueError("a node must be a dict with the keys val and children")
    _mark_visited(node, visited)
    value, children = node["val"], node["children"]
    if type(value) is not int:
        raise ValueError(f"value must be an integer: {value!r}")
    if type(children) is not list:
        raise ValueError("children must be a list")
    return value, children


def serialize_nary(root: NaryTree | None) -> str:
    """Encode an N-ary tree as preorder "value:child_count" records."""
    if root is None:
        return ""
    records: list[str] = []
    visited: set[int] = set()
    stack = [root]
    while stack:
        value, children = _open_nary_node(stack.pop(), visited)
        records.append(f"{value}:{len(children)}")
        stack.extend(reversed(children))
    return " ".join(records)


def deserialize_nary(data: str) -> NaryTree | None:
    """Rebuild the N-ary tree encoded by serialize_nary."""
    _require_text(data)
    if not data:
        return None
    root: NaryTree | None = None
    # Each entry is [node, number of children still to read].
    stack: list[list[Any]] = []
    for record in data.split(" "):
        value_text, separator, count_text = record.partition(":")
        if not separator:
            raise ValueError(f"invalid record: {record!r}")
        node: NaryTree = {"val": _to_int(value_text), "children": []}
        count = _to_int(count_text)
        if count < 0:
            raise ValueError(f"invalid child count: {record!r}")
        if stack and stack[-1][1] == 0:
            stack.pop()
        if stack:
            stack[-1][0]["children"].append(node)
            stack[-1][1] -= 1
        elif root is None:
            root = node
        else:
            raise ValueError("unexpected data after the tree")
        stack.append([node, count])
    if any(remaining > 0 for _, remaining in stack):
        raise ValueError("the data is incomplete")
    return root


# ------------------------------------------------- variant 1: nested brackets


def serialize_brackets(root: NaryTree | None) -> str:
    """Encode an N-ary tree as nested brackets, such as "1[2,3[4]]"."""
    if root is None:
        return ""
    visited: set[int] = set()
    value, children = _open_nary_node(root, visited)
    parts = [str(value)]
    # Each entry iterates over the children of a node whose bracket is open.
    open_nodes = []
    if children:
        parts.append("[")
        open_nodes.append(iter(children))
    while open_nodes:
        for child in open_nodes[-1]:
            if parts[-1] != "[":
                parts.append(",")
            value, children = _open_nary_node(child, visited)
            parts.append(str(value))
            if children:
                parts.append("[")
                open_nodes.append(iter(children))
                break
        else:
            parts.append("]")
            open_nodes.pop()
    return "".join(parts)


def deserialize_brackets(data: str) -> NaryTree | None:
    """Rebuild the N-ary tree encoded by serialize_brackets."""
    _require_text(data)
    if not data:
        return None
    # The split alternates between value texts and single symbols.
    pieces = _BRACKET_SYMBOLS.split(data)
    root: NaryTree = {"val": _to_int(pieces[0]), "children": []}
    current: NaryTree | None = root
    parents: list[NaryTree] = []
    for symbol, text in zip(pieces[1::2], pieces[2::2]):
        if symbol == "[":
            if current is None:
                raise ValueError("a bracket must follow a value")
            parents.append(current)
        elif not parents:
            raise ValueError(f"unexpected {symbol!r} outside brackets")
        if symbol == "]":
            current = parents.pop()
            if text:
                raise ValueError(f"unexpected {text!r} after a closing bracket")
        else:
            current = {"val": _to_int(text), "children": []}
            parents[-1]["children"].append(current)
    if parents:
        raise ValueError("the data is incomplete")
    return root


# --------------------------------------------------- variant 2: JSON requests


def handle_request(text: str) -> str:
    """Answer one JSON serialize or deserialize request with compact JSON."""
    _require_text(text)
    request = json.loads(text)
    if not isinstance(request, dict):
        raise ValueError("the request must be a JSON object")
    operation = request.get("op")
    result: Any
    if operation == "serialize" and "tree" in request:
        result = serialize_nary(request["tree"])
    elif operation == "deserialize" and "data" in request:
        result = deserialize_nary(request["data"])
    else:
        raise ValueError("unknown operation or missing argument")
    return json.dumps(result, separators=(",", ":"))


# ------------------------------------------------------ variant 3: row by row


def serialize_rows(root: TreeNode | None) -> str:
    """Encode a binary tree row by row, such as "[1,null,2]"."""
    tokens: list[str] = []
    visited: set[int] = set()
    queue = deque([root])
    while queue:
        node = queue.popleft()
        if node is None:
            tokens.append("null")
            continue
        _mark_visited(node, visited)
        if not isinstance(node.value, int):
            raise ValueError(f"value must be an integer: {node.value!r}")
        tokens.append(str(node.value))
        queue.append(node.left)
        queue.append(node.right)
    while tokens and tokens[-1] == "null":
        tokens.pop()
    return "[" + ",".join(tokens) + "]"


def deserialize_rows(data: str) -> TreeNode | None:
    """Rebuild the binary tree encoded by serialize_rows."""
    _require_text(data)
    if len(data) < 2 or data[0] != "[" or data[-1] != "]":
        raise ValueError("the list must be enclosed in square brackets")
    if data == "[]":
        return None
    sentinel = TreeNode(None)
    slots: deque[tuple[TreeNode, str]] = deque([(sentinel, "left")])
    for token in data[1:-1].split(","):
        if not slots:
            raise ValueError("an entry has no parent")
        parent, side = slots.popleft()
        if token == "null":
            continue
        node = TreeNode(_to_int(token))
        setattr(parent, side, node)
        slots.append((node, "left"))
        slots.append((node, "right"))
    return sentinel.left


# ----------------------------------------------------- variant 4: text values


def serialize_text(root: TreeNode | None) -> str:
    """Encode a binary tree of strings with length-prefixed values."""
    parts: list[str] = []
    visited: set[int] = set()
    stack = [root]
    while stack:
        node = stack.pop()
        if node is None:
            parts.append("-")
            continue
        _mark_visited(node, visited)
        if type(node.value) is not str:
            raise ValueError(f"value must be a string: {node.value!r}")
        parts.append(f"{len(node.value)}:{node.value}")
        stack.append(node.right)
        stack.append(node.left)
    return "".join(parts)


def deserialize_text(data: str) -> TreeNode | None:
    """Rebuild the binary tree encoded by serialize_text."""
    _require_text(data)
    sentinel = TreeNode(None)
    slots: list[tuple[TreeNode, str]] = [(sentinel, "left")]
    position = 0
    while slots:
        parent, side = slots.pop()
        if data.startswith("-", position):
            position += 1
            continue
        colon = data.find(":", position)
        if colon == -1:
            raise ValueError("the data is incomplete")
        start = colon + 1
        end = start + _to_int(data[position:colon])
        if end > len(data):
            raise ValueError("a value is shorter than its length prefix")
        node = TreeNode(data[start:end])
        setattr(parent, side, node)
        position = end
        slots.append((node, "right"))
        slots.append((node, "left"))
    if position != len(data):
        raise ValueError("unexpected data after the tree")
    return sentinel.left


if __name__ == "__main__":
    print(handle_request(sys.stdin.read()))

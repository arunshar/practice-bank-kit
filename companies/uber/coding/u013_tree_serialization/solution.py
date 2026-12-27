"""u013: Serialize and deserialize a binary tree."""

from __future__ import annotations

import json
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


_MISSING = "#"  # Marks a missing child in the base format.
_NULL = "null"  # Marks a missing child in the row format.
_DIGITS = frozenset("0123456789")  # str.isdigit would accept other scripts.


def _check_node(node: TreeNode, seen: set[int], value_type: type) -> None:
    """Reject a node that was already reached, or a value of the wrong type."""
    if id(node) in seen:
        raise ValueError("a node is reachable twice, so this is not a tree")
    # type() is used because isinstance(True, int) is true.
    if type(node.value) is not value_type:
        raise ValueError(f"expected a {value_type.__name__} value: {node.value!r}")
    seen.add(id(node))


def _check_text(data: str) -> None:
    if not isinstance(data, str):
        raise ValueError("the data must be a string")


def _parse_int(token: str) -> int:
    """Read an integer in the one spelling that str(int) produces."""
    digits = token[1:] if token.startswith("-") else token
    if not digits or not set(digits) <= _DIGITS:
        raise ValueError(f"not an integer: {token!r}")
    value = int(token)
    if str(value) != token:  # Catches "007" and "-0".
        raise ValueError(f"not in standard form: {token!r}")
    return value


# --------------------------------------------------------- part 1: binary tree


def serialize(root: TreeNode | None) -> str:
    """Return a string that deserialize can turn back into an equal tree.

    Values are integers, and root may be None. Raise ValueError for a value of
    another type or for a node that is reachable twice.
    """
    tokens: list[str] = []
    seen: set[int] = set()
    stack = [root]
    while stack:
        node = stack.pop()
        if node is None:
            tokens.append(_MISSING)
            continue
        _check_node(node, seen, int)
        tokens.append(str(node.value))
        stack.append(node.right)
        stack.append(node.left)  # Pushed last, so it is written first.
    return ",".join(tokens)


def deserialize(data: str) -> TreeNode | None:
    """Return the tree that serialize wrote as data, built from new nodes.

    Raise ValueError when data is not a string that serialize can produce.
    """
    _check_text(data)
    holder = TreeNode(None)  # The real root becomes its left child.
    # Each entry is a child position that is still waiting for its token.
    open_slots: list[tuple[TreeNode, str]] = [(holder, "left")]
    for token in data.split(","):
        if not open_slots:
            raise ValueError("there is extra data after the tree")
        parent, side = open_slots.pop()
        if token == _MISSING:
            continue  # The child is already None.
        node = TreeNode(_parse_int(token))
        setattr(parent, side, node)
        open_slots.append((node, "right"))
        open_slots.append((node, "left"))
    if open_slots:
        raise ValueError("the data ends before the tree is complete")
    return holder.left


# --------------------------------------------------------- part 2: N-ary tree

# An N-ary node is {"val": int, "children": [nodes]}, and None is the empty tree.
NaryTree = dict[str, Any]


def _read_nary_node(node: Any, seen: set[int]) -> tuple[int, list[NaryTree]]:
    """Check one node and return its value and its list of children."""
    if type(node) is not dict or node.keys() != {"val", "children"}:
        raise ValueError(f"not an N-ary node: {type(node).__name__}")
    if id(node) in seen:
        raise ValueError("a node is reachable twice, so this is not a tree")
    value, children = node["val"], node["children"]
    if type(value) is not int:
        raise ValueError(f"expected an int value: {value!r}")
    if type(children) is not list or any(type(c) is not dict for c in children):
        raise ValueError("children must be a list of nodes")
    seen.add(id(node))
    return value, children


def serialize_nary(root: NaryTree | None) -> str:
    """Return the tree as records such as "1:2 2:0 3:1 4:0".

    Each record is value:number_of_children. A node comes before its children,
    children keep their order, and one space separates records. The empty tree
    is "". Raise ValueError for a malformed node or one reachable twice.
    """
    if root is None:
        return ""
    records: list[str] = []
    seen: set[int] = set()
    stack = [root]
    while stack:
        value, children = _read_nary_node(stack.pop(), seen)
        records.append(f"{value}:{len(children)}")
        stack.extend(reversed(children))  # The first child ends up on top.
    return " ".join(records)


def deserialize_nary(data: str) -> NaryTree | None:
    """Return the tree that serialize_nary wrote as data, built from new nodes.

    Raise ValueError when data is not a string that serialize_nary can produce.
    """
    _check_text(data)
    if not data:
        return None
    root: NaryTree | None = None
    # Each entry is [child list, number of children still to come], never 0.
    waiting: list[list[Any]] = []
    for record in data.split(" "):
        value_text, colon, count_text = record.partition(":")
        if not colon:
            raise ValueError(f"a record has no child count: {record!r}")
        node: NaryTree = {"val": _parse_int(value_text), "children": []}
        count = _parse_int(count_text)
        if count < 0:
            raise ValueError(f"a child count is negative: {record!r}")
        if root is None:
            root = node
        elif waiting:
            parent = waiting[-1]
            parent[0].append(node)
            parent[1] -= 1
            if parent[1] == 0:
                waiting.pop()
        else:
            raise ValueError("there is extra data after the tree")
        if count:
            waiting.append([node["children"], count])
    if waiting:
        raise ValueError("the data ends before the tree is complete")
    return root


# ------------------------------------------------ variant 1: nested brackets


def serialize_brackets(root: NaryTree | None) -> str:
    """Return the tree as nested text such as "1[2,3[4]]".

    A leaf is its value alone. Any other node is its value followed by its
    children in order, separated by commas, inside square brackets. The empty
    tree is "". Raise ValueError for a malformed node or one reachable twice.
    """
    if root is None:
        return ""
    parts: list[str] = []
    seen: set[int] = set()
    if type(root) is not dict:  # A string root would look like punctuation.
        raise ValueError(f"not an N-ary node: {type(root).__name__}")
    stack: list[NaryTree | str] = [root]  # Nodes, and punctuation to copy.
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            parts.append(item)
            continue
        value, children = _read_nary_node(item, seen)
        parts.append(str(value))
        if children:
            parts.append("[")
            stack.append("]")
            for index in range(len(children) - 1, -1, -1):
                stack.append(children[index])
                if index:
                    stack.append(",")  # Popped just before this child.
    return "".join(parts)


def deserialize_brackets(data: str) -> NaryTree | None:
    """Return the tree that serialize_brackets wrote, built from new nodes.

    Raise ValueError when data is not a string that serialize_brackets can
    produce.
    """
    _check_text(data)
    if not data:
        return None
    root: NaryTree | None = None
    parents: list[NaryTree] = []  # Nodes whose bracket is still open.
    last: NaryTree | None = None  # The node that a "[" here would belong to.
    want_value = True
    position = 0
    while position < len(data):
        if want_value:
            end = position
            while end < len(data) and data[end] not in "[],":
                end += 1
            last = {"val": _parse_int(data[position:end]), "children": []}
            if parents:
                parents[-1]["children"].append(last)
            else:
                root = last  # Only the first value can have no parent.
            position = end
            want_value = False
            continue
        symbol = data[position]
        position += 1
        if symbol == "[" and last is not None:
            parents.append(last)
            want_value = True
        elif symbol == "," and parents:
            want_value = True
        elif symbol == "]" and parents:
            parents.pop()
            last = None  # A closed node cannot open a second bracket.
        else:
            raise ValueError(f"unexpected {symbol!r} at index {position - 1}")
    if parents:  # A missing value also leaves a bracket open.
        raise ValueError("the data ends before the tree is complete")
    return root


# --------------------------------------------------- variant 2: JSON requests


def handle_request(text: str) -> str:
    """Return the JSON answer, without spaces, to one JSON request.

    {"op":"serialize","tree":T} gives the serialize_nary string of T, and
    {"op":"deserialize","data":S} gives the tree that S describes. Raise
    ValueError for a malformed request.
    """
    _check_text(text)
    request = json.loads(text)  # JSONDecodeError is a kind of ValueError.
    if type(request) is not dict:
        raise ValueError("the request must be a JSON object")
    operation = request.get("op")
    result: Any
    if operation == "serialize" and "tree" in request:
        result = serialize_nary(request["tree"])
    elif operation == "deserialize" and "data" in request:
        result = deserialize_nary(request["data"])
    else:
        raise ValueError("the request needs a known op and its argument")
    return json.dumps(result, separators=(",", ":"))


# --------------------------------------------------- variant 3: row-by-row list


def serialize_rows(root: TreeNode | None) -> str:
    """Return the tree as a bracketed list, row by row and left to right.

    A missing child of a listed node is written as null, nulls at the end are
    dropped, and there are no spaces. The empty tree is "[]". Raise ValueError
    for a non-integer value or for a node that is reachable twice.
    """
    tokens: list[str] = []
    seen: set[int] = set()
    queue = deque([root])
    while queue:
        node = queue.popleft()
        if node is None:
            tokens.append(_NULL)
            continue
        _check_node(node, seen, int)
        tokens.append(str(node.value))
        queue.append(node.left)
        queue.append(node.right)
    while tokens and tokens[-1] == _NULL:
        tokens.pop()
    return "[" + ",".join(tokens) + "]"


def deserialize_rows(data: str) -> TreeNode | None:
    """Return the tree described by a row-by-row list such as "[1,null,2]".

    Nulls at the end may be present or left out. Raise ValueError for any other
    departure from the format, including an entry that has no parent.
    """
    _check_text(data)
    if len(data) < 2 or data[0] != "[" or data[-1] != "]":
        raise ValueError("the list must be inside square brackets")
    body = data[1:-1]
    if not body:
        return None
    holder = TreeNode(None)
    open_slots: deque[tuple[TreeNode, str]] = deque([(holder, "left")])
    for token in body.split(","):
        if not open_slots:
            raise ValueError("an entry has no parent")
        parent, side = open_slots.popleft()
        if token == _NULL:
            continue
        node = TreeNode(_parse_int(token))
        setattr(parent, side, node)
        open_slots.append((node, "left"))
        open_slots.append((node, "right"))
    return holder.left  # Slots that are still open are missing children.


# ------------------------------------------------ variant 4: arbitrary strings


def serialize_text(root: TreeNode | None) -> str:
    """Return a string that deserialize_text can turn back into an equal tree.

    Values are strings and may hold any characters, or none at all. Raise
    ValueError for a value of another type or a node that is reachable twice.
    """
    parts: list[str] = []
    seen: set[int] = set()
    stack = [root]
    while stack:
        node = stack.pop()
        if node is None:
            parts.append("-")
            continue
        _check_node(node, seen, str)
        # The length says where the value ends, so no character is special.
        parts.append(f"{len(node.value)}:{node.value}")
        stack.append(node.right)
        stack.append(node.left)
    return "".join(parts)


def deserialize_text(data: str) -> TreeNode | None:
    """Return the tree that serialize_text wrote as data, built from new nodes.

    Raise ValueError when data is not a string that serialize_text can produce.
    """
    _check_text(data)
    holder = TreeNode(None)
    open_slots: list[tuple[TreeNode, str]] = [(holder, "left")]
    position = 0
    while open_slots:
        parent, side = open_slots.pop()
        if data[position : position + 1] == "-":
            position += 1
            continue
        colon = data.find(":", position)
        if colon < 0:
            raise ValueError("the data ends before the tree is complete")
        length = _parse_int(data[position:colon])
        end = colon + 1 + length
        # A negative length cannot occur: "-" was handled above.
        if end > len(data):
            raise ValueError("a value is shorter than its stated length")
        node = TreeNode(data[colon + 1 : end])
        position = end
        setattr(parent, side, node)
        open_slots.append((node, "right"))
        open_slots.append((node, "left"))
    if position != len(data):
        raise ValueError("there is extra data after the tree")
    return holder.left


if __name__ == "__main__":
    print(handle_request(sys.stdin.read()))

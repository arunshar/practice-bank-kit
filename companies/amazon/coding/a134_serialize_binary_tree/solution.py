"""a134: Serialize and deserialize a binary tree."""

from __future__ import annotations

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


# ---------------------------------------------------------------- base problem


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


# --------------------------------------------------- variant 1: row-by-row list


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


# -------------------------------------------- variant 2: binary search tree


def serialize_bst(root: TreeNode | None) -> str:
    """Return a string that holds only the n node values, joined by commas.

    Nothing in the string may stand for a missing child. The empty tree is "".
    Raise ValueError when the input is not a binary search tree of distinct
    integers.
    """
    tokens: list[str] = []
    seen: set[int] = set()
    # Each entry holds a node and the open range that its value must lie in.
    stack: list[tuple[TreeNode | None, int | None, int | None]] = [(root, None, None)]
    while stack:
        node, low, high = stack.pop()
        if node is None:
            continue
        _check_node(node, seen, int)
        value = node.value
        if (low is not None and value <= low) or (high is not None and value >= high):
            raise ValueError(f"{value} breaks the search tree order")
        tokens.append(str(value))
        stack.append((node.right, value, high))
        stack.append((node.left, low, value))
    return ",".join(tokens)


def deserialize_bst(data: str) -> TreeNode | None:
    """Return the binary search tree that serialize_bst wrote as data.

    Raise ValueError when data is not a string that serialize_bst can produce.
    """
    _check_text(data)
    if not data:
        return None
    values = [_parse_int(token) for token in data.split(",")]
    root = TreeNode(values[0])
    # Nodes whose right side is still open. Values shrink toward the top.
    path = [root]
    low: int | None = None  # Every later value must be larger than this.
    for value in values[1:]:
        if low is not None and value <= low:
            raise ValueError(f"{value} comes too late to fit the search tree")
        node = TreeNode(value)
        if value < path[-1].value:
            path[-1].left = node
        else:
            parent = None
            while path and path[-1].value < value:
                parent = path.pop()
            if parent is None or (path and path[-1].value == value):
                raise ValueError(f"{value} appears twice")
            parent.right = node
            low = parent.value  # The left side of parent is now closed.
        path.append(node)
    return root


# ------------------------------------------------ variant 3: arbitrary strings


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

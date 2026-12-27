"""Merge two keyed N-ary trees.

The module also holds the record text format, a JSON serializer, a versioned tree for
concurrent writers and the binary tree variant. All traversals are iterative, so very deep
trees are safe.
"""
from __future__ import annotations

import json
import threading
from typing import Any, Callable, Iterator, Optional

Resolver = Callable[[Any, Any], Any]


class Node:
    """A keyed node with an optional value (None means no value) and an ordered child list."""

    def __init__(self, key: str, value: Any = None,
                 children: Optional[list["Node"]] = None) -> None:
        self.key = key
        self.value = value
        self.children = [] if children is None else children


class BinaryNode:
    """A binary tree node for the two-child variant."""

    def __init__(self, value: int, left: Optional["BinaryNode"] = None,
                 right: Optional["BinaryNode"] = None) -> None:
        self.value = value
        self.left = left
        self.right = right


# ---------------------------------------------------------------- conflict rules


def overwrite_value(first: Any, second: Any) -> Any:
    """Return the value from the second input."""
    return second


def sum_values(first: Any, second: Any) -> Any:
    """Return the two values added together."""
    return first + second


# ---------------------------------------------------------------- base problem


def _check_key(key: Any) -> None:
    """Reject anything that is not a non-empty string."""
    if not isinstance(key, str) or not key:
        raise ValueError(f"a key must be a non-empty string, got {key!r}")


def _children_by_key(node: Optional[Node]) -> dict[str, Node]:
    """Map each child key to its child, in child order."""
    if node is None:
        return {}
    by_key: dict[str, Node] = {}
    for child in node.children:
        _check_key(child.key)
        if child.key in by_key:
            raise ValueError(f"duplicate sibling key {child.key!r} under {node.key!r}")
        by_key[child.key] = child
    return by_key


def _merge_values(first: Any, second: Any, resolve: Resolver) -> Any:
    """Apply the conflict rule only when both values exist."""
    if first is None:
        return second
    if second is None:
        return first
    return resolve(first, second)


def merge_trees(first: Optional[Node], second: Optional[Node],
                resolve: Resolver = overwrite_value) -> Optional[Node]:
    """Merge two trees by key and return the root of the result.

    Runs in O(n + m) expected time. Raises ValueError for different root keys, a repeated
    sibling key or an invalid key.
    """
    if first is None and second is None:
        return None
    for root in (first, second):
        if root is not None:
            _check_key(root.key)
    if first is None:
        first, second = second, None
    if second is not None and first.key != second.key:
        raise ValueError(f"root keys differ: {first.key!r} and {second.key!r}")

    def join(a: Node, b: Optional[Node]) -> Node:
        return Node(a.key, _merge_values(a.value, b.value if b is not None else None, resolve))

    merged_root = join(first, second)
    stack: list[tuple[Node, Optional[Node], Node]] = [(first, second, merged_root)]
    while stack:
        a, b, out = stack.pop()
        a_children, b_children = _children_by_key(a), _children_by_key(b)
        for key, a_child in a_children.items():
            b_child = b_children.pop(key, None)
            merged = join(a_child, b_child)
            out.children.append(merged)
            stack.append((a_child, b_child, merged))
        out.children.extend(b_children.values())
    return merged_root


# ---------------------------------------------------------------- record format


def _parse_count(token: str) -> int:
    """Parse a non-negative integer written with ASCII digits only."""
    if not token or any(ch not in "0123456789" for ch in token):
        raise ValueError(f"expected a non-negative integer, got {token!r}")
    return int(token)


def _tree_from_records(records: list[list[str]]) -> Node:
    """Link flat records into a tree. The first record is the root."""
    nodes: dict[str, Node] = {}
    for tokens in records:
        if len(tokens) < 2:
            raise ValueError("a record needs a key and a child count")
        if _parse_count(tokens[1]) != len(tokens) - 2:
            raise ValueError(f"child count does not match the child list of {tokens[0]!r}")
        if tokens[0] in nodes:
            raise ValueError(f"key {tokens[0]!r} has two records")
        nodes[tokens[0]] = Node(tokens[0])

    root = nodes[records[0][0]]
    has_parent: set[str] = set()
    for key, _, *child_keys in records:
        for child_key in child_keys:
            if child_key not in nodes:
                raise ValueError(f"child {child_key!r} has no record")
            if child_key in has_parent or child_key == root.key:
                raise ValueError(f"node {child_key!r} has too many parents")
            has_parent.add(child_key)
            nodes[key].children.append(nodes[child_key])

    if len(has_parent) != len(nodes) - 1:
        raise ValueError("some records are not connected to the root")
    return root


def _preorder(root: Node, by_key: bool = False) -> Iterator[Node]:
    """Yield nodes parent first. Siblings come in stored order, or in key order."""
    pending = [root]
    while pending:
        node, *rest = pending
        yield node
        children = sorted(node.children, key=lambda child: child.key) if by_key else node.children
        pending = [*children, *rest]


def merge_records(text: str) -> str:
    """Return the output text for the record format in question.md, without a final newline.

    Raises ValueError when the text does not describe two valid trees with one root key.
    """
    lines = [line.split() for line in text.splitlines() if line.strip()]
    position = 0
    trees: list[Node] = []
    for _ in range(2):
        if position >= len(lines) or len(lines[position]) != 1:
            raise ValueError("expected a line with a node count")
        count = _parse_count(lines[position][0])
        records = lines[position + 1:position + 1 + count]
        if count == 0 or len(records) != count:
            raise ValueError("the node count does not match the records")
        trees.append(_tree_from_records(records))
        position += 1 + count
    if position != len(lines):
        raise ValueError("unexpected text after the second tree")

    out: list[str] = []
    for node in _preorder(merge_trees(trees[0], trees[1]), by_key=True):
        child_keys = sorted(child.key for child in node.children)
        out.append(" ".join([node.key, str(len(child_keys)), *child_keys]))
    return "\n".join([str(len(out)), *out])


# ---------------------------------------------------------------- follow-up: serialization


def serialize_tree(root: Optional[Node]) -> str:
    """Return a string from which deserialize_tree rebuilds the same keys, values and child order.

    Raises ValueError for an invalid key, a repeated sibling key or a value that is NaN,
    infinite or nested too deeply for JSON.
    """
    if root is None:
        return "[]"
    _check_key(root.key)
    rows = []
    for node in _preorder(root):
        _children_by_key(node)  # validates the child keys
        rows.append([node.key, node.value, len(node.children)])
    try:
        return json.dumps(rows, allow_nan=False, separators=(",", ":"))
    except RecursionError as error:  # the values may nest, although the rows do not
        raise ValueError("a value is nested too deeply") from error


def deserialize_tree(text: str) -> Optional[Node]:
    """Return the tree that serialize_tree wrote. Raises ValueError for any other text."""
    try:
        rows = json.loads(text)  # JSONDecodeError is a ValueError
    except RecursionError as error:
        raise ValueError("the text is nested too deeply") from error
    if not isinstance(rows, list):
        raise ValueError("expected a JSON array")
    root: Optional[Node] = None
    open_nodes: list[tuple[Node, int]] = []  # (node, number of children still to read)
    for row in rows:
        if not isinstance(row, list) or len(row) != 3:
            raise ValueError("each row needs a key, a value and a child count")
        key, value, count = row
        _check_key(key)
        if type(count) is not int or count < 0:  # bool is a subclass of int, so use type()
            raise ValueError(f"bad child count {count!r}")
        node = Node(key, value)
        if root is None:
            root = node
        elif not open_nodes:
            raise ValueError("extra rows after the tree is complete")
        else:
            parent, missing = open_nodes.pop()
            parent.children.append(node)
            if missing > 1:
                open_nodes.append((parent, missing - 1))
        if count:
            open_nodes.append((node, count))
    if open_nodes:
        raise ValueError("the text ends before the tree is complete")
    # Writing the tree again rejects any other form of the same data.
    if serialize_tree(root) != text:
        raise ValueError("serialize_tree does not write this text")
    return root


# ---------------------------------------------------------------- follow-up: concurrent updates


class SharedTree:
    """A shared tree that many threads can read and merge into."""

    # Published nodes are never changed, so a snapshot stays valid without a lock.

    def __init__(self, root: Optional[Node] = None, resolve: Resolver = overwrite_value) -> None:
        self._resolve = resolve
        self._lock = threading.Lock()
        # Version and root live in one tuple, so one reference read gets a consistent pair.
        self._state: tuple[int, Optional[Node]] = (0, merge_trees(root, None))

    def snapshot(self) -> tuple[int, Optional[Node]]:
        """Return (version, root) for the latest committed state. Callers must not edit the nodes."""
        return self._state

    def merge_in(self, update: Optional[Node]) -> int:
        """Return the new version after the shared tree absorbs update as the second input."""
        while True:
            seen = self._state
            candidate = merge_trees(seen[1], update, self._resolve)  # slow part, no lock held
            with self._lock:
                if self._state is seen:  # nobody committed since the read
                    self._state = (seen[0] + 1, candidate)
                    return seen[0] + 1


# ---------------------------------------------------------------- variant: binary trees


def merge_binary_trees(first: Optional[BinaryNode],
                       second: Optional[BinaryNode]) -> Optional[BinaryNode]:
    """Return a new binary tree where nodes at the same position have their values added."""
    if first is None and second is None:
        return None

    def combine(a: Optional[BinaryNode], b: Optional[BinaryNode]) -> BinaryNode:
        return BinaryNode((a.value if a else 0) + (b.value if b else 0))

    root = combine(first, second)
    stack = [(first, second, root)]
    while stack:
        a, b, out = stack.pop()
        for side in ("left", "right"):
            a_child = getattr(a, side) if a else None
            b_child = getattr(b, side) if b else None
            if a_child or b_child:
                merged = combine(a_child, b_child)
                setattr(out, side, merged)
                stack.append((a_child, b_child, merged))
    return root

"""u121: levels of an N-ary tree that is written as a list with separators."""
from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from typing import Optional

SEPARATOR = -1


class Node:
    """A tree node with a value and a list of any number of children."""

    def __init__(self, val: int, children: Optional[Sequence[Node]] = None) -> None:
        self.val = val
        self.children = list(children) if children is not None else []

    def __repr__(self) -> str:
        return f"Node({self.val})"


def _check_value(value: int) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("a node value must be an integer of at least 0")


def _check_list(serialized: Sequence[int]) -> None:
    for value in serialized:
        # -1.0 equals -1, so the type must be checked too.
        if value != SEPARATOR or not isinstance(value, int):
            _check_value(value)
    if len(serialized) > 0 and serialized[0] == SEPARATOR:
        raise ValueError("the list must start with the value of the root")
    if len(serialized) > 1 and serialized[1] != SEPARATOR:
        raise ValueError("a separator must follow the root")


def level_order(serialized: Sequence[int]) -> list[list[int]]:
    """Return the values of the tree, one inner list per level, from the root down.

    Return [] for an empty list. Raise ValueError when the list does not describe
    a tree.
    """
    _check_list(serialized)
    if len(serialized) == 0:
        return []
    levels = [[serialized[0]]]
    parents_left = 1  # nodes of the last finished level whose group has not started
    below: list[int] = []  # the next level, still being filled
    for i in range(1, len(serialized)):
        value = serialized[i]
        if value != SEPARATOR:
            below.append(value)
            continue
        # A separator starts the group of the next parent.
        if parents_left == 0:
            if not below:
                raise ValueError("there are more groups than nodes")
            levels.append(below)
            parents_left = len(below)
            below = []
        parents_left -= 1
    if below:
        levels.append(below)
    return levels


def level_order_nodes(root: Optional[Node]) -> list[list[int]]:
    """Return the same levels for a tree of Node objects, or [] when root is None."""
    levels: list[list[int]] = []
    level = [root] if root is not None else []
    while level:
        levels.append([node.val for node in level])
        level = [child for node in level for child in node.children]
    return levels


def build_tree(serialized: Sequence[int]) -> Optional[Node]:
    """Return the root of the tree that the list describes, or None for an empty list.

    Raise ValueError when the list does not describe a tree.
    """
    _check_list(serialized)
    if len(serialized) == 0:
        return None
    root = parent = Node(serialized[0])
    waiting = deque([root])  # nodes whose group has not started, in list order
    for i in range(1, len(serialized)):
        if serialized[i] == SEPARATOR:
            if not waiting:
                raise ValueError("there are more groups than nodes")
            parent = waiting.popleft()
        else:
            child = Node(serialized[i])
            parent.children.append(child)
            waiting.append(child)
    return root


def serialize_tree(root: Optional[Node]) -> list[int]:
    """Return the list with separators that describes the tree, or [] when root is None.

    Empty groups at the end are left out. Raise ValueError when a node value is not
    an integer of at least 0.
    """
    if root is None:
        return []
    _check_value(root.val)
    serialized = [root.val]
    nodes = [root]
    for node in nodes:  # the list grows while the loop runs
        serialized.append(SEPARATOR)
        for child in node.children:
            _check_value(child.val)
            serialized.append(child.val)
            nodes.append(child)
    while serialized[-1] == SEPARATOR:
        serialized.pop()
    return serialized

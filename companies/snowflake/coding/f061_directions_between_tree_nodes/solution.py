"""Step-by-step directions between two nodes of a binary tree."""

from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple, Optional


# eq and repr are off because the generated versions recurse through the tree.
@dataclass(eq=False, repr=False)
class TreeNode:
    """One node of a binary tree."""

    val: int
    left: Optional["TreeNode"] = None
    right: Optional["TreeNode"] = None


@dataclass(eq=False, repr=False)
class ParentNode:
    """One node of a binary tree that also knows its parent."""

    val: int
    left: Optional["ParentNode"] = None
    right: Optional["ParentNode"] = None
    parent: Optional["ParentNode"] = None


class _Arrival(NamedTuple):
    """How the walk down from the root enters a node."""

    parent: int  # Value of the parent, or 0 at the root.
    move: str  # "L" or "R", or "" at the root.
    depth: int


def _scan(root: Optional[TreeNode]) -> dict[int, _Arrival]:
    """Visit every node once and record how it is entered from above."""
    arrivals: dict[int, _Arrival] = {}
    stack = [(root, _Arrival(0, "", 0))] if root is not None else []
    while stack:
        node, arrival = stack.pop()
        if type(node.val) is not int or node.val < 1:
            raise ValueError(f"node value {node.val!r} is not a positive integer")
        if node.val in arrivals:  # This check also stops a cycle.
            raise ValueError(f"node value {node.val} appears twice")
        arrivals[node.val] = arrival
        if node.right is not None:
            stack.append((node.right, _Arrival(node.val, "R", arrival.depth + 1)))
        if node.left is not None:
            stack.append((node.left, _Arrival(node.val, "L", arrival.depth + 1)))
    # Distinct positive integers are exactly 1..n when the largest one is n.
    if arrivals and max(arrivals) != len(arrivals):
        raise ValueError("node values must be exactly 1 to n")
    return arrivals


def _require_present(arrivals: dict[int, _Arrival], *values: int) -> None:
    for value in values:
        if type(value) is not int or value not in arrivals:
            raise ValueError(f"value {value!r} is not in the tree")


def _moves_from_root(arrivals: dict[int, _Arrival], value: int) -> list[str]:
    """Return the L and R moves that lead from the root to a value."""
    moves: list[str] = []
    while arrivals[value].move:  # Only the root has an empty move.
        moves.append(arrivals[value].move)
        value = arrivals[value].parent
    moves.reverse()
    return moves


def directions(root: Optional[TreeNode], start: int, dest: int) -> str:
    """Return the shortest walk from start to dest as letters L, R and U.

    The result is "" when start equals dest. Raise ValueError when a target is
    not in the tree, or when the node values are not exactly 1 to n.
    """
    arrivals = _scan(root)
    _require_present(arrivals, start, dest)
    to_start = _moves_from_root(arrivals, start)
    to_dest = _moves_from_root(arrivals, dest)

    # The shared first moves lead to the lowest common ancestor.
    shared = 0
    limit = min(len(to_start), len(to_dest))
    while shared < limit and to_start[shared] == to_dest[shared]:
        shared += 1
    return "U" * (len(to_start) - shared) + "".join(to_dest[shared:])


def _chain_to_root(node: ParentNode) -> list[ParentNode]:
    """Return the node, its parent, and so on up to the root."""
    chain = [node]
    while chain[-1].parent is not None:
        chain.append(chain[-1].parent)
    return chain


def _move_into(child: ParentNode) -> str:
    """Return the letter that leads from the parent of this node to it."""
    parent = child.parent
    if parent is not None and parent.left is child:
        return "L"
    if parent is not None and parent.right is child:
        return "R"
    raise ValueError("a parent link does not match the child links")


def directions_with_parents(start: ParentNode, dest: ParentNode) -> str:
    """Return the shortest walk between two node objects as L, R and U.

    The result is "" when both arguments are the same node. Raise ValueError
    when the nodes are in different trees, or when a parent on the walk does
    not list the node below it as a child.
    """
    up = _chain_to_root(start)
    down = _chain_to_root(dest)
    if up[-1] is not down[-1]:
        raise ValueError("the two nodes are in different trees")
    # Both chains end at the root. Drop shared nodes from that end. The last
    # node dropped is the lowest common ancestor.
    while up and down and up[-1] is down[-1]:
        up.pop()
        down.pop()
    for node in up:
        _move_into(node)  # Checks the links that the U moves use.
    return "U" * len(up) + "".join(_move_into(node) for node in reversed(down))


class DirectionIndex:
    """Answers many direction queries about one tree that does not change.

    Raise ValueError when the node values are not exactly 1 to n.
    """

    def __init__(self, root: Optional[TreeNode]) -> None:
        self._arrivals = _scan(root)

    def directions(self, start: int, dest: int) -> str:
        """Return the shortest walk from start to dest as letters L, R and U.

        The result is "" when start equals dest. Raise ValueError when a
        target is not in the tree.
        """
        arrivals = self._arrivals
        _require_present(arrivals, start, dest)
        ups = 0
        down: list[str] = []
        # Always lift the deeper side, so no step goes above the meeting node.
        while start != dest:
            if arrivals[start].depth >= arrivals[dest].depth:
                start = arrivals[start].parent
                ups += 1
            else:
                down.append(arrivals[dest].move)
                dest = arrivals[dest].parent
        down.reverse()
        return "U" * ups + "".join(down)

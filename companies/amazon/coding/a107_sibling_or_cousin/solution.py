"""Classify two nodes of a tree as siblings, cousins or neither."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Literal, Optional

Relation = Literal["sibling", "cousin", "other"]


@dataclass(eq=False)
class TreeNode:
    """A tree node with a value and any number of children. Values may repeat."""

    value: object
    children: list[TreeNode] = field(default_factory=list, repr=False)


def _require_nodes(*nodes: object) -> None:
    """Reject None and anything else that is not a TreeNode."""
    if not all(isinstance(node, TreeNode) for node in nodes):
        raise ValueError("the root and both nodes must be TreeNode objects")


def _relation(same_node: bool, same_depth: bool, same_parent: bool) -> Relation:
    """Turn the three facts about a pair into one label."""
    if same_node or not same_depth:
        return "other"
    return "sibling" if same_parent else "cousin"


def classify_nodes(root: TreeNode, first: TreeNode, second: TreeNode) -> Relation:
    """Return "sibling", "cousin" or "other" for two nodes of the tree under root.

    Siblings are different nodes with the same parent. Cousins have the same depth and
    different parents. Raise ValueError if either node is missing from the tree.
    """
    _require_nodes(root, first, second)
    first_place: Optional[tuple[int, Optional[TreeNode]]] = None
    second_place: Optional[tuple[int, Optional[TreeNode]]] = None

    queue: deque[tuple[TreeNode, Optional[TreeNode], int]] = deque([(root, None, 0)])
    while queue and (first_place is None or second_place is None):
        node, parent, depth = queue.popleft()
        # These are two separate checks because both arguments may be the same node.
        if node is first:
            first_place = (depth, parent)
        if node is second:
            second_place = (depth, parent)
        for child in node.children:
            queue.append((child, node, depth + 1))

    if first_place is None or second_place is None:
        raise ValueError("both nodes must belong to the tree")
    return _relation(
        first is second,
        first_place[0] == second_place[0],
        first_place[1] is second_place[1],
    )


def _all_places(root: TreeNode) -> dict[TreeNode, tuple[int, Optional[TreeNode]]]:
    """Map every node to its depth and its parent. Nodes are compared by identity."""
    places: dict[TreeNode, tuple[int, Optional[TreeNode]]] = {root: (0, None)}
    stack = [root]
    while stack:
        node = stack.pop()
        depth = places[node][0]
        for child in node.children:
            places[child] = (depth + 1, node)
            stack.append(child)
    return places


def classify_first_cousins(root: TreeNode, first: TreeNode, second: TreeNode) -> Relation:
    """Like classify_nodes, but "cousin" requires that the two parents are siblings."""
    degree = cousin_degree(root, first, second)
    if degree == 0:
        return "sibling"
    return "cousin" if degree == 1 else "other"


def classify_from_parents(
    parents: Sequence[Optional[int]], first: int, second: int
) -> Relation:
    """Classify two labels when parents[i] is the parent of node i.

    The root has the parent None. Raise ValueError for a label outside 0 to
    len(parents) - 1, or when the two nodes do not lead up to one common root.
    """
    def check(label: object) -> int:
        # bool is a subclass of int, and a negative index would read from the end.
        if type(label) is not int or not 0 <= label < len(parents):
            raise ValueError(f"invalid node label: {label!r}")
        return label

    def climb(label: int) -> tuple[int, int]:
        """Return the depth of the label and the root above it."""
        depth = 0
        while (parent := parents[label]) is not None:
            label = check(parent)
            depth += 1
            if depth >= len(parents):
                raise ValueError("the parent links contain a cycle")
        return depth, label

    first_depth, first_root = climb(check(first))
    second_depth, second_root = climb(check(second))
    if first_root != second_root:
        raise ValueError("the two nodes belong to different trees")
    return _relation(
        first == second,
        first_depth == second_depth,
        parents[first] == parents[second],
    )


def cousin_degree(root: TreeNode, first: TreeNode, second: TreeNode) -> Optional[int]:
    """Return 0 for siblings, 1 for first cousins, 2 for second cousins, and so on.

    Return None when the nodes have different depths or are the same node.
    Raise ValueError if either node is missing from the tree.
    """
    _require_nodes(root, first, second)
    places = _all_places(root)
    if first not in places or second not in places:
        raise ValueError("both nodes must belong to the tree")
    if first is second or places[first][0] != places[second][0]:
        return None

    # Both nodes have the same depth, so equal steps reach the shared ancestor together.
    steps = 0
    a: Optional[TreeNode] = first
    b: Optional[TreeNode] = second
    while a is not b:
        a, b = places[a][1], places[b][1]
        steps += 1
    return steps - 1


def classify_many(
    root: TreeNode, pairs: Iterable[tuple[TreeNode, TreeNode]]
) -> list[Relation]:
    """Return the classify_nodes answer for each pair, in the order of the pairs."""
    _require_nodes(root)
    places = _all_places(root)
    answers: list[Relation] = []
    for first, second in pairs:
        _require_nodes(first, second)
        if first not in places or second not in places:
            raise ValueError("both nodes must belong to the tree")
        first_depth, first_parent = places[first]
        second_depth, second_parent = places[second]
        answers.append(
            _relation(
                first is second,
                first_depth == second_depth,
                first_parent is second_parent,
            )
        )
    return answers

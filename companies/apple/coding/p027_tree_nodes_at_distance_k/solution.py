"""All nodes at distance K from a target node in a binary tree."""

from __future__ import annotations

from collections import deque
from typing import Iterator, Optional, Sequence


class TreeNode:
    """One tree node. Two nodes are the same only if they are the same object."""

    __slots__ = ("val", "left", "right")

    def __init__(
        self,
        val: int,
        left: Optional[TreeNode] = None,
        right: Optional[TreeNode] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right


def build_tree(values: Sequence[Optional[int]]) -> list[Optional[TreeNode]]:
    """Build a tree from a compact level-order array, where None is a missing node.

    Return a list aligned with values: entry i is the node made from values[i],
    or None. Entry 0 is the root. Raise ValueError if the array is empty, if its
    first entry is None, or if a real value has no parent.
    """
    if not values or values[0] is None:
        raise ValueError("the tree must have a root")
    nodes = [None if value is None else TreeNode(value) for value in values]
    # Only real nodes own two child entries, so next_child moves by two each time.
    next_child = 1
    for index, node in enumerate(nodes):
        if node is None:
            continue
        if index >= next_child:
            # No earlier node claimed this entry as a child.
            raise ValueError("a value has no parent")
        if next_child < len(nodes):
            node.left = nodes[next_child]
        if next_child + 1 < len(nodes):
            node.right = nodes[next_child + 1]
        next_child += 2
    return nodes


def distance_k(root: Optional[TreeNode], target: TreeNode, k: int) -> list[int]:
    """Return the values of all nodes exactly k edges from target, in any order.

    Raise ValueError if k is negative or if target is not a node of the tree.
    """
    for distance, layer in enumerate(_layers(root, target, k)):
        if distance == k:
            return [node.val for node in layer]
    return []


def within_distance_k(
    root: Optional[TreeNode], target: TreeNode, k: int
) -> list[int]:
    """Return the values of all nodes at most k edges from target, in any order.

    The target itself is included. Raise ValueError if k is negative or if
    target is not a node of the tree.
    """
    return [node.val for layer in _layers(root, target, k) for node in layer]


def distance_k_low_memory(
    root: Optional[TreeNode], target: TreeNode, k: int
) -> list[int]:
    """Return what distance_k returns, under the rules of the second variant.

    Do not store a parent for every node, and do not change the tree. Raise
    ValueError if k is negative or if target is not a node of the tree.
    """
    if k < 0:
        raise ValueError("k must be zero or more")
    path = _path_to(root, target)
    result: list[int] = []
    # Case 1: the answer lies in the subtree of the target.
    _collect_at_depth(target, k, result)
    # Case 2: the path climbs `up` edges to an ancestor and may then go down
    # into the child subtree that does not hold the target.
    child = target
    for up, ancestor in enumerate(reversed(path[:-1]), start=1):
        if up > k:
            break
        if up == k:
            result.append(ancestor.val)
        else:
            other = ancestor.right if ancestor.left is child else ancestor.left
            # One more edge is spent on the step from the ancestor to `other`.
            _collect_at_depth(other, k - up - 1, result)
        child = ancestor
    return result


def distance_k_from_array(
    values: Sequence[Optional[int]], target_index: int, k: int
) -> list[int]:
    """Return the values exactly k edges from the target, in ascending order.

    values is a compact level-order array and target_index is a position in it.
    Raise ValueError for a bad array, a negative k, or an index that is
    negative, too large, or points at a missing node.
    """
    nodes = build_tree(values)
    if not 0 <= target_index < len(nodes):
        raise ValueError("target_index is out of range")
    target = nodes[target_index]
    if target is None:
        raise ValueError("target_index points at a missing node")
    return sorted(distance_k(nodes[0], target, k))


# Private helpers.


def _parent_map(root: Optional[TreeNode]) -> dict[TreeNode, Optional[TreeNode]]:
    """Map every node to its parent. The root maps to None."""
    if root is None:
        return {}
    parents: dict[TreeNode, Optional[TreeNode]] = {root: None}
    stack = [root]
    while stack:
        node = stack.pop()
        for child in (node.left, node.right):
            if child is not None:
                parents[child] = node
                stack.append(child)
    return parents


def _layers(
    root: Optional[TreeNode], target: TreeNode, k: int
) -> Iterator[list[TreeNode]]:
    """Yield the BFS layers 0, 1, ..., k around target. Stop early if one is empty."""
    if k < 0:
        raise ValueError("k must be zero or more")
    parents = _parent_map(root)
    if target not in parents:
        raise ValueError("target is not in the tree")
    # TreeNode hashes by identity, so equal values do not clash in this set.
    visited = {target}
    queue = deque([target])
    for distance in range(k + 1):
        if not queue:
            return
        yield list(queue)
        if distance == k:
            return
        for _ in range(len(queue)):
            node = queue.popleft()
            for neighbor in (node.left, node.right, parents[node]):
                if neighbor is not None and neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)


def _path_to(root: Optional[TreeNode], target: TreeNode) -> list[TreeNode]:
    """Return the nodes from root down to target, holding only one path at a time."""
    if root is None:
        raise ValueError("target is not in the tree")
    path = [root]
    # stage[i] counts how many children of path[i] have been tried so far.
    stage = [0]
    while path:
        node = path[-1]
        if node is target:
            return path
        if stage[-1] == 2:
            path.pop()
            stage.pop()
            continue
        child = node.left if stage[-1] == 0 else node.right
        stage[-1] += 1
        if child is not None:
            path.append(child)
            stage.append(0)
    raise ValueError("target is not in the tree")


def _collect_at_depth(
    start: Optional[TreeNode], depth: int, result: list[int]
) -> None:
    """Append the values of all nodes exactly depth edges below start."""
    if start is None:
        return
    # A depth-first stack keeps at most one waiting sibling per level.
    stack = [(start, depth)]
    while stack:
        node, remaining = stack.pop()
        if remaining == 0:
            result.append(node.val)
            continue
        for child in (node.left, node.right):
            if child is not None:
                stack.append((child, remaining - 1))

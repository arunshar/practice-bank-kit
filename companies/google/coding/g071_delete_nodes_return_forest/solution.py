"""g071: Delete nodes from a binary tree and return the forest.

Base problem plus three codeable variants:
  * del_nodes / del_nodes_values      base problem (iterative, O(n))
  * del_nodes_recursive               the classic postorder version for discussion
  * remove_leaf_nodes                 Variant A, delete leaves with a target value
  * prune_tree                        Variant B, remove subtrees with no 1
  * trim_bst                          Variant C, trim a BST to [low, high]
Helpers build and serialize level-order trees and solve the practice I/O format.
Everything is standard library only.
"""

from __future__ import annotations

from collections import deque
from typing import Callable, Dict, Iterable, List, Optional, Sequence


class TreeNode:
    """A binary tree node."""

    __slots__ = ("val", "left", "right")

    def __init__(
        self,
        val: int = 0,
        left: Optional["TreeNode"] = None,
        right: Optional["TreeNode"] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        return f"TreeNode({self.val})"


# ---------------------------------------------------------------------------
# Level-order helpers
# ---------------------------------------------------------------------------

def build_tree(tokens: Sequence[Optional[int]]) -> Optional[TreeNode]:
    """Build a tree from a level-order list, where None marks a missing child."""
    if not tokens or tokens[0] is None:
        return None
    root = TreeNode(tokens[0])
    queue: deque[TreeNode] = deque([root])
    i = 1
    while queue and i < len(tokens):
        node = queue.popleft()
        # Left child slot.
        if i < len(tokens) and tokens[i] is not None:
            node.left = TreeNode(tokens[i])  # type: ignore[arg-type]
            queue.append(node.left)
        i += 1
        # Right child slot.
        if i < len(tokens) and tokens[i] is not None:
            node.right = TreeNode(tokens[i])  # type: ignore[arg-type]
            queue.append(node.right)
        i += 1
    return root


def to_level_order(root: Optional[TreeNode]) -> List[Optional[int]]:
    """Serialize a tree to level order with None gaps and no trailing Nones."""
    out: List[Optional[int]] = []
    queue: deque[Optional[TreeNode]] = deque([root])
    while queue:
        node = queue.popleft()
        if node is None:
            out.append(None)
            continue
        out.append(node.val)
        queue.append(node.left)
        queue.append(node.right)
    while out and out[-1] is None:
        out.pop()
    return out


def parse_tokens(line: str) -> List[Optional[int]]:
    """Turn '1 2 null 3' into [1, 2, None, 3]."""
    return [None if t.lower() == "null" else int(t) for t in line.split()]


def _postorder(root: Optional[TreeNode]) -> List[TreeNode]:
    """Return nodes in postorder without recursion (children before parents)."""
    if root is None:
        return []
    stack = [root]
    order: List[TreeNode] = []
    while stack:
        node = stack.pop()
        order.append(node)  # root, right, left ...
        if node.left:
            stack.append(node.left)
        if node.right:
            stack.append(node.right)
    order.reverse()  # ... reversed gives left, right, root
    return order


# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------

def del_nodes(root: Optional[TreeNode], to_delete: Iterable[int]) -> List[TreeNode]:
    """Delete every node whose value is in to_delete and return forest roots.

    Key idea: a node starts a new tree exactly when it survives and its parent
    does not exist or was deleted. We walk top-down carrying an is_root flag.
    The input tree is modified in place: links to deleted children are cut.
    Roots come back in traversal order (any order is acceptable).
    Time O(n + k). Extra space is O(h + k) for the stack and the set, plus
    the output list.
    """
    doomed = set(to_delete)
    forest: List[TreeNode] = []
    if root is None:
        return forest
    stack: List[tuple[TreeNode, bool]] = [(root, True)]
    while stack:
        node, is_root = stack.pop()
        deleted = node.val in doomed
        if not deleted and is_root:
            forest.append(node)
        # A child is a root exactly when this node is deleted.
        for child in (node.left, node.right):
            if child is not None:
                stack.append((child, deleted))
        # Cut links from a surviving parent to a deleted child.
        if node.left is not None and node.left.val in doomed:
            node.left = None
        if node.right is not None and node.right.val in doomed:
            node.right = None
    return forest


def del_nodes_values(root: Optional[TreeNode], to_delete: Iterable[int]) -> List[int]:
    """Practice-page form: forest root values in ascending order."""
    return sorted(node.val for node in del_nodes(root, to_delete))


def del_nodes_recursive(
    root: Optional[TreeNode], to_delete: Iterable[int]
) -> List[TreeNode]:
    """The classic recursive postorder version, kept for the talk track.

    helper(node) returns the node to hang under the parent (None if deleted).
    Recursion depth equals tree height, so very deep trees can hit Python's
    recursion limit. del_nodes avoids that.
    """
    doomed = set(to_delete)
    forest: List[TreeNode] = []

    def helper(node: Optional[TreeNode]) -> Optional[TreeNode]:
        if node is None:
            return None
        node.left = helper(node.left)
        node.right = helper(node.right)
        if node.val in doomed:
            if node.left:  # this null check is required, see solution.md
                forest.append(node.left)
            if node.right:
                forest.append(node.right)
            return None
        return node

    kept = helper(root)
    if kept is not None:  # the original root survives only if not deleted
        forest.append(kept)
    return forest


# ---------------------------------------------------------------------------
# Variants: all three rebuild bottom-up with one postorder pass
# ---------------------------------------------------------------------------

def _rebuild_bottom_up(
    root: Optional[TreeNode],
    rule: Callable[[TreeNode, Optional[TreeNode], Optional[TreeNode]], Optional[TreeNode]],
) -> Optional[TreeNode]:
    """Apply rule(node, new_left, new_right) to every node in postorder.

    The rule returns the subtree root that replaces node. Children are always
    processed before their parent, so new_left and new_right are final.
    """
    result: Dict[int, Optional[TreeNode]] = {}  # keyed by id(node)
    for node in _postorder(root):
        new_left = result[id(node.left)] if node.left else None
        new_right = result[id(node.right)] if node.right else None
        result[id(node)] = rule(node, new_left, new_right)
    return result[id(root)] if root else None


def remove_leaf_nodes(root: Optional[TreeNode], target: int) -> Optional[TreeNode]:
    """Variant A: repeatedly delete leaves equal to target. O(n) time."""

    def rule(node: TreeNode, l: Optional[TreeNode], r: Optional[TreeNode]) -> Optional[TreeNode]:
        node.left, node.right = l, r
        if l is None and r is None and node.val == target:
            return None
        return node

    return _rebuild_bottom_up(root, rule)


def prune_tree(root: Optional[TreeNode]) -> Optional[TreeNode]:
    """Variant B: drop every subtree that contains no 1. O(n) time."""

    def rule(node: TreeNode, l: Optional[TreeNode], r: Optional[TreeNode]) -> Optional[TreeNode]:
        node.left, node.right = l, r
        if l is None and r is None and node.val == 0:
            return None
        return node

    return _rebuild_bottom_up(root, rule)


def trim_bst(root: Optional[TreeNode], low: int, high: int) -> Optional[TreeNode]:
    """Variant C: keep only values in [low, high] in a BST. O(n) time.

    If node.val < low, the whole left subtree is also too small, so the
    trimmed right subtree replaces node. The case node.val > high mirrors it.
    """

    def rule(node: TreeNode, l: Optional[TreeNode], r: Optional[TreeNode]) -> Optional[TreeNode]:
        if node.val < low:
            return r
        if node.val > high:
            return l
        node.left, node.right = l, r
        return node

    return _rebuild_bottom_up(root, rule)


# ---------------------------------------------------------------------------
# Practice I/O
# ---------------------------------------------------------------------------

def solve_text(text: str) -> str:
    """Line 1 is a level-order tree, line 2 the deletions (may be empty)."""
    lines = text.split("\n")
    tree_line = lines[0] if lines else ""
    delete_line = lines[1] if len(lines) > 1 else ""
    root = build_tree(parse_tokens(tree_line))
    deletions = [int(t) for t in delete_line.split()]
    return " ".join(str(v) for v in del_nodes_values(root, deletions))


if __name__ == "__main__":
    import sys

    print(solve_text(sys.stdin.read()))

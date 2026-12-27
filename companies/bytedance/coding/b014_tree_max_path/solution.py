"""b014: best path sum in a binary tree, then the path itself.

A path is a non-empty run of nodes joined by parent-child edges, and it visits no node twice.
Every path has one top node, so it is an optional left arm, the top, and an optional right arm.

The main functions use explicit stacks, so a very deep tree does not hit Python's recursion
limit (1000 frames by default). The *_recursive versions are the short form for a whiteboard,
and they raise RecursionError on a tree that is about 1000 levels deep or more.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Callable, Sequence
from typing import Optional


class TreeNode:
    """A binary tree node with an integer value."""

    def __init__(self, val: int = 0, left: Optional["TreeNode"] = None,
                 right: Optional["TreeNode"] = None):
        self.val = val
        self.left = left
        self.right = right


# (sum of the path, node values from its left end to its right end)
PathResult = tuple[int, list[int]]


def build_tree(values: Sequence[Optional[int]]) -> Optional[TreeNode]:
    """Warm-up: build a tree from level-order values, where None marks a missing child.

    Missing nodes have no entries for their own children. Raises ValueError when a value
    has no parent to hang from.
    """
    if not values:
        return None
    if values[0] is None:
        if any(value is not None for value in values):
            raise ValueError("a tree without a root cannot hold other values")
        return None
    root = TreeNode(values[0])
    waiting = deque([root])  # nodes whose children have not been read yet
    position = 1
    while position < len(values):
        if not waiting:
            if any(value is not None for value in values[position:]):
                raise ValueError("a value has no parent")
            break
        parent = waiting.popleft()
        if values[position] is not None:
            parent.left = TreeNode(values[position])
            waiting.append(parent.left)
        position += 1
        if position < len(values) and values[position] is not None:
            parent.right = TreeNode(values[position])
            waiting.append(parent.right)
        position += 1
    return root


# ---------------------------------------------------------------------------
# Base problem and follow-up 1
# ---------------------------------------------------------------------------

def max_path_sum(root: Optional[TreeNode]) -> int:
    """Return the largest path sum. Raises ValueError for an empty tree."""
    return max_path(root)[0]


def max_path(root: Optional[TreeNode]) -> PathResult:
    """Follow-up 1: Return the largest path sum and the values on that path."""
    return _best_path(root, lambda node: True)


def max_path_sum_recursive(root: Optional[TreeNode]) -> int:
    """The short whiteboard form of max_path_sum. Its stack depth is the tree height."""
    if root is None:
        raise ValueError("an empty tree has no path")
    best = root.val

    def gain(node: Optional[TreeNode]) -> int:
        """Return the best sum of a path that starts at node and only goes down."""
        nonlocal best
        if node is None:
            return 0
        left = max(0, gain(node.left))    # a negative arm is dropped
        right = max(0, gain(node.right))
        best = max(best, node.val + left + right)  # the path may bend here
        return node.val + max(left, right)         # a parent can extend only one arm

    gain(root)
    return best


def max_path_recursive(root: Optional[TreeNode]) -> PathResult:
    """The short whiteboard form of max_path.

    Each arm is a linked chain (value, rest), so extending an arm costs O(1). Joining
    Python lists at every node would cost O(n * h) in total.
    """
    if root is None:
        raise ValueError("an empty tree has no path")
    best_sum: Optional[int] = None
    best_parts: tuple = (None, root.val, None)

    def gain(node: Optional[TreeNode]) -> tuple[int, Optional[tuple]]:
        nonlocal best_sum, best_parts
        if node is None:
            return 0, None
        left, left_arm = gain(node.left)
        right, right_arm = gain(node.right)
        if left <= 0:
            left, left_arm = 0, None
        if right <= 0:
            right, right_arm = 0, None
        total = node.val + left + right
        if best_sum is None or total > best_sum:
            best_sum, best_parts = total, (left_arm, node.val, right_arm)
        if left >= right:
            return node.val + left, (node.val, left_arm)
        return node.val + right, (node.val, right_arm)

    def unroll(arm: Optional[tuple]) -> list[int]:
        values = []
        while arm is not None:
            value, arm = arm
            values.append(value)
        return values

    gain(root)
    left_arm, top, right_arm = best_parts
    return best_sum, unroll(left_arm)[::-1] + [top] + unroll(right_arm)


# ---------------------------------------------------------------------------
# Variant 1: downward paths
# ---------------------------------------------------------------------------

def max_root_to_leaf(root: Optional[TreeNode]) -> PathResult:
    """Variant 1A: Return the largest root-to-leaf sum and the values on that path.

    When every value is positive, this is also the best downward path of any kind.
    """
    nodes, left, right = _flatten(root)
    down = [0] * len(nodes)  # best sum from node i to a leaf below it
    step: list[Optional[int]] = [None] * len(nodes)
    for i in reversed(range(len(nodes))):
        step[i] = _better_child(left[i], right[i], down)
        down[i] = nodes[i].val + (0 if step[i] is None else down[step[i]])
    return down[0], _walk(0, step, nodes)


def has_downward_sum(root: Optional[TreeNode], target: int, *,
                     from_root: bool = False, to_leaf: bool = False) -> bool:
    """Variant 1B: Return True when some non-empty downward path sums to target.

    By default the path may start and end at any nodes. from_root forces it to start at the
    root, and to_leaf forces it to end at a leaf. Values may be negative or zero.
    """
    if root is None:
        return False
    # How many proper ancestors of the current node (plus the empty prefix) have each
    # root-to-node sum. Counts are needed because zero or negative values repeat a sum.
    open_prefixes = {0: 1}
    stack: list[tuple[TreeNode, int, bool]] = [(root, 0, False)]
    while stack:
        node, before, leaving = stack.pop()
        prefix = before + node.val
        if leaving:
            open_prefixes[prefix] -= 1
            if open_prefixes[prefix] == 0:
                del open_prefixes[prefix]
            continue
        is_leaf = node.left is None and node.right is None
        if is_leaf or not to_leaf:
            # A path that starts at the root removes the empty prefix, whose sum is 0.
            if prefix == target if from_root else prefix - target in open_prefixes:
                return True
        # Add this prefix only after the check, so the path keeps at least one node.
        open_prefixes[prefix] = open_prefixes.get(prefix, 0) + 1
        stack.append((node, before, True))
        for child in (node.right, node.left):
            if child is not None:
                stack.append((child, prefix, False))
    return False


# ---------------------------------------------------------------------------
# Variant 2: an extra rule on the path
# ---------------------------------------------------------------------------

def max_path_avoiding_root(root: Optional[TreeNode]) -> PathResult:
    """Variant 2A: Return the best path that does not visit the root.

    Raises ValueError when the tree has fewer than two nodes.
    """
    return _best_path(root, lambda node: node is not root)


def max_path_without_leaves(root: Optional[TreeNode]) -> PathResult:
    """Variant 2B: Return the best path that visits only non-leaf nodes.

    Raises ValueError when the tree has no non-leaf node.
    """
    return _best_path(root, lambda node: node.left is not None or node.right is not None)


def max_leaf_to_leaf(root: Optional[TreeNode]) -> PathResult:
    """Variant 2C: Return the best path whose two ends are different leaves.

    Raises ValueError when the tree has fewer than two leaves.
    """
    nodes, left, right = _flatten(root)
    down = [0] * len(nodes)
    step: list[Optional[int]] = [None] * len(nodes)
    best_sum: Optional[int] = None
    top = 0
    for i in reversed(range(len(nodes))):
        left_child, right_child = left[i], right[i]
        # An arm must reach a leaf, so a negative arm cannot be dropped here.
        step[i] = _better_child(left_child, right_child, down)
        down[i] = nodes[i].val + (0 if step[i] is None else down[step[i]])
        if left_child is not None and right_child is not None:
            total = nodes[i].val + down[left_child] + down[right_child]
            if best_sum is None or total > best_sum:
                best_sum, top = total, i
    if best_sum is None:
        raise ValueError("the tree has fewer than two leaves")
    return best_sum, (_walk(left[top], step, nodes)[::-1] + [nodes[top].val]
                      + _walk(right[top], step, nodes))


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _flatten(root: Optional[TreeNode]) -> tuple[
        list[TreeNode], list[Optional[int]], list[Optional[int]]]:
    """Return the nodes in root, right, left preorder and the index of each child.

    Read backwards, this order is the usual postorder: left subtree, right subtree, node.
    A missing child is None. An index of -1 would silently read the last node.
    """
    if root is None:
        raise ValueError("an empty tree has no path")
    nodes: list[TreeNode] = []
    left: list[Optional[int]] = []
    right: list[Optional[int]] = []
    # Each entry holds a node, its parent's index, and the list that records the link.
    stack: list[tuple[TreeNode, Optional[int], Optional[list]]] = [(root, None, None)]
    while stack:
        node, parent, links = stack.pop()
        index = len(nodes)
        nodes.append(node)
        left.append(None)
        right.append(None)
        if links is not None:
            links[parent] = index
        if node.left is not None:
            stack.append((node.left, index, left))
        if node.right is not None:
            stack.append((node.right, index, right))
    return nodes, left, right


def _best_path(root: Optional[TreeNode], allowed: Callable[[TreeNode], bool]) -> PathResult:
    """Return the best path that uses only allowed nodes."""
    nodes, left, right = _flatten(root)
    # gain[i] is the best sum of a path that starts at node i and only goes down.
    # It stays 0 for a forbidden node, so a parent never extends into that node.
    gain = [0] * len(nodes)
    step: list[Optional[int]] = [None] * len(nodes)  # the next node on that arm
    best_sum: Optional[int] = None
    top = 0
    for i in reversed(range(len(nodes))):
        if not allowed(nodes[i]):
            continue
        left_gain = _useful_gain(left[i], gain)
        right_gain = _useful_gain(right[i], gain)
        total = nodes[i].val + left_gain + right_gain
        if best_sum is None or total > best_sum:
            best_sum, top = total, i
        gain[i] = nodes[i].val + max(left_gain, right_gain)
        if max(left_gain, right_gain) > 0:
            step[i] = left[i] if left_gain >= right_gain else right[i]
    if best_sum is None:
        raise ValueError("no path follows the rule")
    left_arm = _walk(left[top], step, nodes) if _useful_gain(left[top], gain) > 0 else []
    right_arm = _walk(right[top], step, nodes) if _useful_gain(right[top], gain) > 0 else []
    return best_sum, left_arm[::-1] + [nodes[top].val] + right_arm


def _useful_gain(child: Optional[int], gain: list[int]) -> int:
    """Return the gain of a child arm, or 0 when the arm is missing or does not help."""
    return 0 if child is None else max(0, gain[child])


def _better_child(left: Optional[int], right: Optional[int],
                  down: list[int]) -> Optional[int]:
    """Return the existing child with the larger value in down. A tie goes left."""
    if left is None or right is None:
        return right if left is None else left
    return left if down[left] >= down[right] else right


def _walk(start: Optional[int], step: list[Optional[int]], nodes: list[TreeNode]) -> list[int]:
    """Return the values met by following step from start down to the end of the arm."""
    values = []
    current = start
    while current is not None:
        values.append(nodes[current].val)
        current = step[current]
    return values


if __name__ == "__main__":
    print(max_path(build_tree([-10, 9, 20, None, None, 15, 7])))  # (42, [15, 20, 7])

"""Best path sum in a binary tree, with path recovery and the follow-up variants.

Every path has a single highest node, so each function visits the nodes in postorder and
combines the best left arm and the best right arm at every node. The main functions are
iterative, which keeps them safe on very deep trees. All of them run in O(n) time.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Callable, Sequence
from typing import Optional

NEG_INF = -10**9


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


def max_path_sum(root: Optional[TreeNode]) -> int:
    """Return the largest path sum. Raises ValueError for an empty tree."""
    return max_path(root)[0]


def max_path(root: Optional[TreeNode]) -> PathResult:
    """Return the largest path sum and the values on that path, from left to right."""
    return _best_path(root, lambda node: True)


def max_path_sum_recursive(root: Optional[TreeNode]) -> int:
    """Recursive form of max_path_sum, limited by Python's recursion depth."""
    if root is None:
        raise ValueError("an empty tree has no path")
    best = root.val

    def gain(node: Optional[TreeNode]) -> int:
        nonlocal best
        if node is None:
            return 0
        left = max(gain(node.left), 0)
        right = max(gain(node.right), 0)
        best = max(best, node.val + left + right)
        return node.val + max(left, right)

    gain(root)
    return best


def max_path_recursive(root: Optional[TreeNode]) -> PathResult:
    """Recursive form of max_path. Arms are linked (value, rest) pairs, so growing one is O(1)."""
    if root is None:
        raise ValueError("an empty tree has no path")
    best: Optional[tuple] = None

    def gain(node: Optional[TreeNode]) -> tuple[int, Optional[tuple]]:
        nonlocal best
        if node is None:
            return 0, None
        left_sum, left_arm = gain(node.left)
        right_sum, right_arm = gain(node.right)
        if left_sum <= 0:
            left_sum, left_arm = 0, None
        if right_sum <= 0:
            right_sum, right_arm = 0, None
        total = node.val + left_sum + right_sum
        if best is None or total > best[0]:
            best = (total, left_arm, node.val, right_arm)
        if left_sum >= right_sum:
            return node.val + left_sum, (node.val, left_arm)
        return node.val + right_sum, (node.val, right_arm)

    def to_list(arm: Optional[tuple]) -> list[int]:
        values = []
        while arm is not None:
            values.append(arm[0])
            arm = arm[1]
        return values

    gain(root)
    total, left_arm, top, right_arm = best
    return total, to_list(left_arm)[::-1] + [top] + to_list(right_arm)


def max_root_to_leaf(root: Optional[TreeNode]) -> PathResult:
    """Return the largest root-to-leaf sum and the values on that path, root first."""
    down: dict[TreeNode, int] = {}
    step: dict[TreeNode, Optional[TreeNode]] = {}
    for node in _postorder(root):
        children = [child for child in (node.left, node.right) if child is not None]
        step[node] = max(children, key=down.__getitem__, default=None)
        down[node] = node.val + (down[step[node]] if children else 0)
    return down[root], _walk(root, step)


def has_downward_sum(root: Optional[TreeNode], target: int, *,
                     from_root: bool = False, to_leaf: bool = False) -> bool:
    """Return True when some non-empty downward path sums to target.

    The path may start and end anywhere by default. from_root makes it start at the root,
    and to_leaf makes it end at a leaf. Uses prefix sums along the current branch.
    """
    if root is None:
        return False
    seen = {0}
    stack: list[tuple[TreeNode, int, bool]] = [(root, root.val, False)]
    while stack:
        node, prefix, done = stack.pop()
        if done:
            seen.discard(prefix)
            continue
        if not to_leaf or (node.left is None and node.right is None):
            if from_root:
                found = prefix == target
            else:
                found = prefix - target in seen
            if found:
                return True
        seen.add(prefix)
        stack.append((node, prefix, True))
        for child in (node.right, node.left):
            if child is not None:
                stack.append((child, prefix + child.val, False))
    return False


def max_path_avoiding_root(root: Optional[TreeNode]) -> PathResult:
    """Return the best path that does not visit the root."""
    return _best_path(root, lambda node: node is not root)


def max_path_without_leaves(root: Optional[TreeNode]) -> PathResult:
    """Return the best path that visits only non-leaf nodes."""
    return _best_path(root, lambda node: node.left is not None or node.right is not None)


def max_leaf_to_leaf(root: Optional[TreeNode]) -> PathResult:
    """Return the best path whose two ends are different leaves."""
    down: dict[TreeNode, int] = {}
    step: dict[TreeNode, Optional[TreeNode]] = {}
    best_sum: Optional[int] = None
    top: Optional[TreeNode] = None
    for node in _postorder(root):
        left_sum = down[node.left] if node.left is not None else 0
        right_sum = down[node.right] if node.right is not None else 0
        step[node] = node.left if left_sum >= right_sum else node.right
        down[node] = node.val + max(left_sum, right_sum)
        if node.left is not None and node.right is not None:
            total = node.val + left_sum + right_sum
            if best_sum is None or total > best_sum:
                best_sum, top = total, node
    if top is None:
        raise ValueError("the tree has fewer than two leaves")
    return best_sum, _walk(top.left, step)[::-1] + [top.val] + _walk(top.right, step)


def _postorder(root: Optional[TreeNode]) -> list[TreeNode]:
    """Return the nodes in left, right, node order without recursion."""
    if root is None:
        raise ValueError("an empty tree has no path")
    order = []
    stack = [root]
    while stack:
        node = stack.pop()
        order.append(node)
        if node.left is not None:
            stack.append(node.left)
        if node.right is not None:
            stack.append(node.right)
    order.reverse()
    return order


def _best_path(root: Optional[TreeNode], allowed: Callable[[TreeNode], bool]) -> PathResult:
    """Return the best path that visits only allowed nodes."""
    gain: dict[Optional[TreeNode], int] = {None: 0}
    step: dict[TreeNode, Optional[TreeNode]] = {}
    best_sum = NEG_INF
    top: Optional[TreeNode] = None
    for node in _postorder(root):
        if not allowed(node):
            gain[node] = 0
            continue
        left_gain = max(gain[node.left], 0)
        right_gain = max(gain[node.right], 0)
        total = node.val + left_gain + right_gain
        if total > best_sum:
            best_sum, top = total, node
        arm = max(left_gain, right_gain)
        gain[node] = node.val + arm
        if arm == 0:
            step[node] = None
        else:
            step[node] = node.left if left_gain >= right_gain else node.right
    if top is None:
        raise ValueError("no path satisfies the rule")
    left_arm = _walk(top.left, step) if gain[top.left] > 0 else []
    right_arm = _walk(top.right, step) if gain[top.right] > 0 else []
    return best_sum, left_arm[::-1] + [top.val] + right_arm


def _walk(node: Optional[TreeNode], step: dict[TreeNode, Optional[TreeNode]]) -> list[int]:
    """Return the values met by following step down from node."""
    values = []
    while node is not None:
        values.append(node.val)
        node = step[node]
    return values


if __name__ == "__main__":
    print(max_path(build_tree([-10, 9, 20, None, None, 15, 7])))

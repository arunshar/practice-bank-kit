"""b071: make every root-to-leaf sum of an N-ary tree equal with the fewest +1 operations.

Work from the leaves up. The children of one node must all end with the same downward sum, and
the cheapest common value is the largest one. Each smaller child is raised by what it lacks.
When only the leaves may be raised, each leaf pays for its own path.

The main functions walk the tree with an explicit stack, so a deep tree does not hit Python's
recursion limit (1000 frames by default). min_increments_recursive is the whiteboard form, and
it raises RecursionError on a deep tree. The limit is near 1000 levels on Python 3.12 or later,
and near 500 on older versions, where the list comprehension takes a frame of its own.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from typing import Optional


class Node:
    """An N-ary tree node. A leaf has an empty list of children."""

    def __init__(self, val: int, children: Optional[list["Node"]] = None):
        self.val = val
        self.children = [] if children is None else children


# ---------------------------------------------------------------------------
# Warm-up
# ---------------------------------------------------------------------------

def most_frequent(nums: Sequence[int]) -> int:
    """Return the most frequent element, and the smallest one on a tie.

    Raises ValueError for an empty array.
    """
    if not nums:
        raise ValueError("an empty array has no most frequent element")
    counts = Counter(nums)
    # A higher count wins. On equal counts, the smaller number has the larger negation.
    return max(counts, key=lambda num: (counts[num], -num))


# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------

def _preorder(root: Optional[Node]) -> tuple[list[Node], list[list[int]]]:
    """Return the nodes in preorder, and for each position the positions of its children.

    A child always has a larger position than its parent, so a loop over the positions in
    reverse meets every child before its parent. Raises ValueError when a node is met twice.
    """
    nodes: list[Node] = []
    child_positions: list[list[int]] = []
    seen: set[int] = set()
    stack: list[tuple[Node, int]] = [] if root is None else [(root, -1)]
    while stack:
        node, parent = stack.pop()
        if id(node) in seen:
            raise ValueError("a node is reachable twice, so the input is not a tree")
        seen.add(id(node))
        position = len(nodes)
        nodes.append(node)
        child_positions.append([])
        if parent >= 0:
            child_positions[parent].append(position)
        # Push in reverse, so that the leftmost child is popped first.
        for child in reversed(node.children):
            stack.append((child, position))
    return nodes, child_positions


def increment_plan(root: Optional[Node]) -> list[int]:
    """Return an optimal number of increments for each node, in preorder.

    Each child gets exactly what its subtree lacks against its best sibling.
    Raises ValueError when the input is not a tree.
    """
    nodes, child_positions = _preorder(root)
    plan = [0] * len(nodes)
    # down[i] is the common sum from node i to its leaves once the subtree of i is equalized.
    down = [0] * len(nodes)
    for i in range(len(nodes) - 1, -1, -1):
        target = max((down[c] for c in child_positions[i]), default=0)
        for c in child_positions[i]:
            plan[c] = target - down[c]
        down[i] = nodes[i].val + target
    return plan


def min_increments(root: Optional[Node]) -> int:
    """Return the fewest +1 operations that make all root-to-leaf sums equal.

    An empty tree needs 0. Raises ValueError when the input is not a tree.
    """
    return sum(increment_plan(root))


def min_increments_leaves_only(root: Optional[Node]) -> int:
    """Return the fewest +1 operations on leaves that make all root-to-leaf sums equal.

    An empty tree needs 0. Raises ValueError when the input is not a tree.
    """
    nodes, child_positions = _preorder(root)
    path_sum = [node.val for node in nodes]  # becomes the sum from the root down to each node
    leaf_sums: list[int] = []
    for i, children in enumerate(child_positions):  # a parent always comes before its children
        for c in children:
            path_sum[c] += path_sum[i]
        if not children:
            leaf_sums.append(path_sum[i])
    if not leaf_sums:
        return 0
    return max(leaf_sums) * len(leaf_sums) - sum(leaf_sums)


def min_increments_recursive(root: Optional[Node]) -> int:
    """Whiteboard form of min_increments. It is limited by Python's recursion depth."""
    total = 0

    def down(node: Node) -> int:
        nonlocal total
        if not node.children:
            return node.val
        sums = [down(child) for child in node.children]
        target = max(sums)
        total += target * len(sums) - sum(sums)
        return node.val + target

    if root is not None:
        down(root)
    return total


# ---------------------------------------------------------------------------
# Variant: the tree arrives as a parent array
# ---------------------------------------------------------------------------

def min_increments_from_parents(parents: Sequence[int], values: Sequence[int]) -> int:
    """Solve the base problem when parents[i] is the parent index of node i (-1 for the root).

    Raises ValueError when the lists do not describe exactly one tree.
    """
    n = len(parents)
    if len(values) != n:
        raise ValueError("parents and values must have the same length")
    if n == 0:
        return 0
    nodes = [Node(value) for value in values]
    root: Optional[Node] = None
    for i, parent in enumerate(parents):
        # True would silently mean index 1.
        if isinstance(parent, bool) or not isinstance(parent, int):
            raise ValueError(f"parent index {parent!r} is not an integer")
        # Check the range first, because a negative index would read from the end of the list.
        if not -1 <= parent < n:
            raise ValueError(f"parent index {parent} is out of range")
        if parent == -1:
            if root is not None:
                raise ValueError("there is more than one root")
            root = nodes[i]
        else:
            nodes[parent].children.append(nodes[i])
    if root is None:
        raise ValueError("there is no root")
    plan = increment_plan(root)
    if len(plan) != n:  # each node has one parent, so an unreachable node hangs from a cycle
        raise ValueError("the parent links contain a cycle")
    return sum(plan)


# ---------------------------------------------------------------------------
# Variant: one operation adds 1 or subtracts 1
# ---------------------------------------------------------------------------

def min_steps_up_or_down(root: Optional[Node]) -> int:
    """Return the fewest +1 or -1 operations that make all root-to-leaf sums equal.

    Each subtree keeps the interval [low, high] of downward sums that it can reach at its
    lowest cost. A downward sum outside the interval costs 1 more per unit of distance.
    """
    nodes, child_positions = _preorder(root)
    low = [0] * len(nodes)
    high = [0] * len(nodes)
    total = 0
    for i in range(len(nodes) - 1, -1, -1):
        value, children = nodes[i].val, child_positions[i]
        if not children:
            low[i] = high[i] = value
            continue
        # The summed distance to k intervals is lowest between the two middle endpoints.
        ends = sorted([low[c] for c in children] + [high[c] for c in children])
        left, right = ends[len(children) - 1], ends[len(children)]
        total += sum(max(low[c] - left, 0, left - high[c]) for c in children)
        low[i], high[i] = value + left, value + right
    return total

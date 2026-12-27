"""Count the tree nodes whose value equals the average of their subtree."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, Optional, Sequence


# eq and repr are off because the generated versions recurse through the tree.
@dataclass(eq=False, repr=False)
class TreeNode:
    """One node of a binary tree."""

    val: int
    left: Optional["TreeNode"] = None
    right: Optional["TreeNode"] = None


def _subtree_totals(root: Optional[TreeNode]) -> Iterator[tuple[int, int, int]]:
    """Yield (value, subtree sum, subtree size) per node, children first."""
    # The flag says whether both children of the node are already finished.
    stack: list[tuple[Optional[TreeNode], bool]] = [(root, False)]
    finished: list[tuple[int, int]] = []  # (sum, size) that a parent still needs
    while stack:
        node, children_done = stack.pop()
        if node is None:
            finished.append((0, 0))
        elif not children_done:
            stack.append((node, True))
            stack.append((node.right, False))
            stack.append((node.left, False))
        else:
            right_sum, right_size = finished.pop()
            left_sum, left_size = finished.pop()
            total = left_sum + right_sum + node.val
            size = left_size + right_size + 1
            finished.append((total, size))
            yield node.val, total, size


def count_average_nodes(root: Optional[TreeNode]) -> int:
    """Return how many nodes equal the rounded-down average of their subtree.

    A subtree includes its own top node. Rounding goes toward negative
    infinity. An empty tree gives 0.
    """
    return sum(val == total // size for val, total, size in _subtree_totals(root))


def count_exact_average_nodes(root: Optional[TreeNode]) -> int:
    """Return how many nodes equal the average of their subtree, unrounded.

    A subtree includes its own top node. An empty tree gives 0.
    """
    # Multiplying avoids division, so there is no rounding at all.
    return sum(val * size == total for val, total, size in _subtree_totals(root))


def count_average_nodes_from_parents(
    parents: Sequence[int], values: Sequence[int]
) -> int:
    """Return how many nodes equal the rounded-down average of their subtree.

    Node i has the value values[i] and the parent parents[i], where -1 marks a
    root. There may be several roots, and a node may have any number of
    children. Empty input gives 0. Raise ValueError when the lengths differ,
    when a parent is neither -1 nor a valid index, or when the links form a
    cycle.
    """
    n = len(parents)
    if len(values) != n:
        raise ValueError("parents and values need the same length")
    waiting = [0] * n  # children that are not finished yet
    for parent in parents:
        if not -1 <= parent < n:
            raise ValueError("a parent must be -1 or a valid index")
        if parent != -1:
            waiting[parent] += 1

    totals = list(values)
    sizes = [1] * n
    ready = [i for i in range(n) if waiting[i] == 0]  # the leaves
    finished = 0
    matches = 0
    while ready:
        node = ready.pop()
        finished += 1
        matches += values[node] == totals[node] // sizes[node]
        parent = parents[node]
        if parent != -1:
            totals[parent] += totals[node]
            sizes[parent] += sizes[node]
            waiting[parent] -= 1
            if waiting[parent] == 0:
                ready.append(parent)
    if finished != n:  # Nodes on a cycle wait for each other and never finish.
        raise ValueError("the parent links form a cycle")
    return matches

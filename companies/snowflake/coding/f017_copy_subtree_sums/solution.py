"""f017: write the subtree sums of one binary tree into a second tree."""

from __future__ import annotations

from collections import deque
from concurrent.futures import ThreadPoolExecutor
from typing import Deque, List, Optional, Sequence, Tuple


class TreeNode:
    """A binary tree node with a value and two optional children."""

    def __init__(
        self,
        val: int = 0,
        left: Optional[TreeNode] = None,
        right: Optional[TreeNode] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right


# A node of the first tree with the node at the same position in the second.
_Pair = Tuple[TreeNode, TreeNode]

# More tasks than workers, so one slow subtree does not leave the rest idle.
_TASKS_PER_WORKER = 4


def _matched(a: Optional[TreeNode], b: Optional[TreeNode]) -> List[_Pair]:
    """Return [(a, b)], or [] when both are missing. Raise if only one is."""
    if a is None and b is None:
        return []
    if a is None or b is None:
        raise ValueError("the two trees have different shapes")
    return [(a, b)]


def _child_pairs(pair: _Pair) -> List[_Pair]:
    a, b = pair
    return _matched(a.left, b.left) + _matched(a.right, b.right)


def _parents_first(start: _Pair) -> List[_Pair]:
    """List all pairs below and including start, each parent before its children."""
    order: List[_Pair] = []
    stack = [start]
    while stack:
        pair = stack.pop()
        order.append(pair)
        stack.extend(_child_pairs(pair))
    return order


def _fill(order: Sequence[_Pair]) -> None:
    """Write sums for a parents-first list, going backwards.

    When a node is reached, its children in the second tree already hold their
    final sums, so no extra table of sums is needed.
    """
    for a, b in reversed(order):
        total = a.val
        if b.left is not None:
            total += b.left.val
        if b.right is not None:
            total += b.right.val
        b.val = total


def write_subtree_sums(
    root1: Optional[TreeNode], root2: Optional[TreeNode]
) -> Optional[TreeNode]:
    """Set each node of root2 to the subtree sum of its match in root1.

    Return root2, changed in place. root1 stays unchanged unless it is the
    same tree. Raise ValueError when the shapes differ, and leave root2 as it
    was in that case. Two empty trees return None.
    """
    for start in _matched(root1, root2):
        # The whole shape is checked here, before the first write.
        _fill(_parents_first(start))
    return root2


def subtree_sums_level_order(values: Sequence[int]) -> List[int]:
    """Return the subtree sum at each position of a complete binary tree.

    The tree is given level by level, from left to right, and the result uses
    the same order. The input is not changed. Raise ValueError when an entry
    is None.
    """
    if any(value is None for value in values):
        raise ValueError("a complete tree has no missing entries")
    sums = list(values)
    # The parent of index i is (i - 1) // 2, and children have larger indices.
    for i in range(len(sums) - 1, 0, -1):
        sums[(i - 1) // 2] += sums[i]
    return sums


def write_subtree_sums_parallel(
    root1: Optional[TreeNode], root2: Optional[TreeNode], workers: int
) -> Optional[TreeNode]:
    """Do the same job as write_subtree_sums with a limited number of threads.

    At most `workers` threads run besides the calling thread. The result and
    the errors are the same as for write_subtree_sums. Raise ValueError when
    workers is not an integer of at least 1.
    """
    if isinstance(workers, bool) or not isinstance(workers, int) or workers < 1:
        raise ValueError("workers must be an integer of at least 1")

    # Open nodes from the top until there are enough separate subtrees.
    frontier: Deque[_Pair] = deque(_matched(root1, root2))
    top: List[_Pair] = []
    while frontier and len(frontier) < workers * _TASKS_PER_WORKER:
        pair = frontier.popleft()
        top.append(pair)
        frontier.extend(_child_pairs(pair))

    if frontier:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            # Phase 1 only reads. A shape error surfaces here, before any write.
            orders = list(pool.map(_parents_first, frontier))
            # Phase 2 writes. Tasks touch disjoint subtrees, so no lock is needed.
            list(pool.map(_fill, orders))
    # Every task has finished, so the few nodes above the cut can be combined.
    _fill(top)
    return root2

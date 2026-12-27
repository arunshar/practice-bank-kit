"""f017: write the subtree sums of one binary tree into a second tree.

The serial version walks both trees together with an explicit stack, so very
deep trees are safe. The parallel version splits the tree into independent
subtrees and runs them on a fixed pool of threads.
"""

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


NodePair = Tuple[TreeNode, TreeNode]

SUBTREES_PER_WORKER = 4


def _root_pairs(
    root1: Optional[TreeNode], root2: Optional[TreeNode]
) -> List[NodePair]:
    """Return the pair of roots in a list, or an empty list for two empty trees."""
    if root1 is None and root2 is None:
        return []
    if root1 is None or root2 is None:
        raise ValueError("the trees must have the same shape")
    return [(root1, root2)]


def _child_pairs(source: TreeNode, target: TreeNode) -> List[NodePair]:
    """Return the matching children of two matching nodes, left before right."""
    pairs: List[NodePair] = []
    for source_child, target_child in (
        (source.left, target.left),
        (source.right, target.right),
    ):
        if source_child is None:
            continue
        if target_child is None:
            raise ValueError("the trees must have the same shape")
        pairs.append((source_child, target_child))
    return pairs


def _collect_pairs(root_pair: NodePair) -> List[NodePair]:
    """List every matching pair in a subtree, with each parent before its children."""
    ordered: List[NodePair] = []
    stack = [root_pair]
    while stack:
        source, target = stack.pop()
        ordered.append((source, target))
        stack.extend(_child_pairs(source, target))
    return ordered


def _write_sums(ordered: Sequence[NodePair]) -> None:
    """Write the sums bottom-up, reusing the sums already stored in the children."""
    for source, target in reversed(ordered):
        total = source.val
        for child in (target.left, target.right):
            if child is not None:
                total += child.val
        target.val = total


def _process_subtree(root_pair: NodePair) -> None:
    """Write all sums of one subtree."""
    _write_sums(_collect_pairs(root_pair))


def write_subtree_sums(
    root1: Optional[TreeNode], root2: Optional[TreeNode]
) -> Optional[TreeNode]:
    """Set every node of root2 to the subtree sum of the matching node in root1.

    The change happens in place and root2 is returned. Raises ValueError when
    the trees have different shapes. Runs in O(n) time.
    """
    for root_pair in _root_pairs(root1, root2):
        _process_subtree(root_pair)
    return root2


def subtree_sums_level_order(values: Sequence[int]) -> List[int]:
    """Return the subtree sum at each position of a complete tree.

    The tree is given level by level. Raises ValueError when an entry is None.
    Runs in O(n) time.
    """
    if any(value is None for value in values):
        raise ValueError("a complete tree cannot contain missing entries")
    if len(values) <= 1:
        return values

    sums = list(values)
    for index in range(len(sums) - 1, 0, -1):
        sums[(index - 1) // 2] += sums[index]
    return sums


def write_subtree_sums_parallel(
    root1: Optional[TreeNode], root2: Optional[TreeNode], workers: int
) -> Optional[TreeNode]:
    """Do the work of write_subtree_sums with at most `workers` pool threads.

    The nodes near the root are expanded until there are several subtrees per
    worker. The pool processes those subtrees independently, and the calling
    thread then combines the nodes above them. Raises ValueError when workers
    is not an integer of at least 1.
    """
    if isinstance(workers, bool) or not isinstance(workers, int) or workers < 1:
        raise ValueError("workers must be a positive integer")

    subtrees: Deque[NodePair] = deque(_root_pairs(root1, root2))
    upper: List[NodePair] = []
    while subtrees and len(subtrees) < workers * SUBTREES_PER_WORKER:
        source, target = subtrees.popleft()
        upper.append((source, target))
        subtrees.extend(_child_pairs(source, target))

    if subtrees:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            # Subtrees share no nodes, so the tasks need no lock.
            list(pool.map(_process_subtree, subtrees))

    _write_sums(upper)
    return root2

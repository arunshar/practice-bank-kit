"""Perfect binary tree check, and the fewest node edits that make a tree perfect."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, NamedTuple, Optional


# eq and repr are off because the generated versions recurse through the tree.
@dataclass(eq=False, repr=False)
class TreeNode:
    """One node of a binary tree."""

    val: int
    left: Optional["TreeNode"] = None
    right: Optional["TreeNode"] = None


class EditPlan(NamedTuple):
    """Levels of the final perfect tree, nodes to add, and nodes to remove."""

    levels: int
    additions: int
    removals: int


def _level_widths(root: Optional[TreeNode]) -> Iterator[int]:
    """Yield the number of nodes on each level, top down, without recursion."""
    level = [root] if root is not None else []
    while level:
        yield len(level)
        level = [
            child
            for node in level
            for child in (node.left, node.right)
            if child is not None
        ]


def is_perfect(root: Optional[TreeNode]) -> bool:
    """Return True when the tree is perfect. An empty tree is perfect."""
    # Level d of a perfect tree holds 2^d nodes, so one short level settles it.
    return all(
        width == 1 << depth for depth, width in enumerate(_level_widths(root))
    )


def _plan(root: Optional[TreeNode], add_cost: int, remove_cost: int) -> EditPlan:
    """Return the cheapest plan, with fewer levels on a tie."""
    levels = additions = removals = 0
    keeping = True
    for width in _level_widths(root):
        if keeping:
            missing = (1 << levels) - width
            # Keep this level only if filling it is cheaper than deleting it.
            # The filled share never grows with depth, so the first level that
            # fails this test ends the kept part.
            keeping = add_cost * missing < remove_cost * width
        if keeping:
            levels += 1
            additions += missing
        else:
            removals += width
    return EditPlan(levels, additions, removals)


def min_edits(root: Optional[TreeNode]) -> int:
    """Return the fewest single-node additions and removals that give a perfect tree."""
    plan = best_edit_plan(root)
    return plan.additions + plan.removals


def best_edit_plan(root: Optional[TreeNode]) -> EditPlan:
    """Return the plan with the fewest edits, and with fewer levels on a tie."""
    return _plan(root, 1, 1)


def min_additions(root: Optional[TreeNode]) -> int:
    """Return the fewest added nodes when nothing may be removed."""
    levels = nodes = 0
    for width in _level_widths(root):
        levels += 1
        nodes += width
    return (1 << levels) - 1 - nodes


def min_removals(root: Optional[TreeNode]) -> int:
    """Return the fewest removed nodes when nothing may be added."""
    removals = 0
    all_full = True
    for depth, width in enumerate(_level_widths(root)):
        # No level below a short one can be full, and stopping the comparison
        # there avoids a huge power of two for every level of a deep chain.
        all_full = all_full and width == 1 << depth
        if not all_full:
            removals += width
    return removals


def min_cost(root: Optional[TreeNode], add_cost: int, remove_cost: int) -> int:
    """Return the lowest total price that gives a perfect tree.

    Each added node costs add_cost and each removed node costs remove_cost.
    Raise ValueError unless both prices are integers of at least 1.
    """
    for price in (add_cost, remove_cost):
        if type(price) is not int or price < 1:
            raise ValueError("prices must be integers of at least 1")
    plan = _plan(root, add_cost, remove_cost)
    return plan.additions * add_cost + plan.removals * remove_cost


def min_edits_with_free_moves(root: Optional[TreeNode]) -> int:
    """Return the fewest added or removed nodes when moving a node is free."""
    nodes = sum(_level_widths(root))
    # smaller = 2^k - 1 is the largest perfect size that is at most `nodes`.
    smaller = (1 << ((nodes + 1).bit_length() - 1)) - 1
    larger = 2 * smaller + 1
    return min(nodes - smaller, larger - nodes)


def make_perfect(root: Optional[TreeNode], fill_value: int = 0) -> Optional[TreeNode]:
    """Return a new perfect tree that follows best_edit_plan.

    Kept nodes keep their values and positions. Added nodes hold fill_value.
    The input tree is not changed.
    """
    levels = best_edit_plan(root).levels
    if root is None:
        return None
    new_root = TreeNode(root.val)
    # Each pair holds a new node and the old node at the same position, if any.
    level: list[tuple[TreeNode, Optional[TreeNode]]] = [(new_root, root)]
    for _ in range(levels - 1):
        next_level: list[tuple[TreeNode, Optional[TreeNode]]] = []
        for new, old in level:
            old_left = old.left if old is not None else None
            old_right = old.right if old is not None else None
            new.left = TreeNode(old_left.val if old_left is not None else fill_value)
            new.right = TreeNode(old_right.val if old_right is not None else fill_value)
            next_level += [(new.left, old_left), (new.right, old_right)]
        level = next_level
    return new_root

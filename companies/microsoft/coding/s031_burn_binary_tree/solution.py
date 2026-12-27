"""Time for a fire to spread from one node through a whole binary tree."""

from __future__ import annotations

from collections import deque
from typing import Optional, Sequence


class Node:
    """One tree node. Two nodes are the same only if they are the same object."""

    __slots__ = ("val", "left", "right", "parent")

    def __init__(
        self,
        val: int,
        left: Optional[Node] = None,
        right: Optional[Node] = None,
        parent: Optional[Node] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right
        self.parent = parent


def burn_time(target: Optional[Node]) -> int:
    """Return the seconds until the whole tree burns, starting at target.

    The nodes have correct parent links. Raise ValueError if target is None.
    """
    if target is None:
        raise ValueError("target must be a node")
    seen = {target}
    queue = deque([(target, 0)])
    seconds = 0
    while queue:
        # Distances leave the queue in non-decreasing order, so the last one wins.
        node, seconds = queue.popleft()
        for neighbor in (node.left, node.right, node.parent):
            if neighbor is not None and neighbor not in seen:
                # Mark on entry, so the fire does not step back to this node.
                seen.add(neighbor)
                queue.append((neighbor, seconds + 1))
    return seconds


def burn_time_by_value(root: Optional[Node], start_value: int) -> int:
    """Return the seconds until the whole tree burns, starting at start_value.

    The parent links may be missing or wrong, so do not read them. Raise
    ValueError if root is None or if start_value is not held by exactly one node.
    """
    if root is None:
        raise ValueError("the tree must have a root")
    # Every parent comes before its children here, so the reverse is bottom-up.
    top_down: list[Node] = []
    stack = [root]
    while stack:
        node = stack.pop()
        top_down.append(node)
        for child in (node.left, node.right):
            if child is not None:
                stack.append(child)

    # A missing child has height -1, so a leaf gets height 0.
    height: dict[Optional[Node], int] = {None: -1}
    start_found = False
    on_path: Optional[Node] = None  # Highest node so far on the start-to-root path.
    distance = 0  # Edges from the start node to on_path.
    best = 0
    for node in reversed(top_down):
        left_height, right_height = height[node.left], height[node.right]
        height[node] = 1 + max(left_height, right_height)
        if node.val == start_value:
            if start_found:
                raise ValueError("start_value appears more than once")
            start_found = True
            on_path = node
            best = height[node]
        elif on_path is not None and (node.left is on_path or node.right is on_path):
            distance += 1
            # The fire turns down into the side that does not hold the start.
            other_height = right_height if node.left is on_path else left_height
            best = max(best, distance + 1 + other_height)
            on_path = node
    if not start_found:
        raise ValueError("start_value is not in the tree")
    return best


def burn_time_small_memory(target: Optional[Node]) -> int:
    """Return what burn_time returns, under the rules of the second variant.

    Do not change the tree. Raise ValueError if target is None.
    """
    if target is None:
        raise ValueError("target must be a node")
    best = _height(target)
    distance = 0
    child = target
    while child.parent is not None:
        ancestor = child.parent
        distance += 1
        best = max(best, distance)
        sibling = ancestor.right if ancestor.left is child else ancestor.left
        if sibling is not None:
            best = max(best, distance + 1 + _height(sibling))
        child = ancestor
    return best


def build_tree(values: Sequence[Optional[int]]) -> Node:
    """Build a tree with parent links from a level-order array and return its root.

    None marks a missing child, and only real nodes own two child entries. Raise
    ValueError if the array is empty, if its first entry is None, if a value
    repeats, or if a real value has no parent.
    """
    if not values or values[0] is None:
        raise ValueError("the tree must have a root")
    real_values = [value for value in values if value is not None]
    if len(set(real_values)) != len(real_values):
        raise ValueError("node values must be unique")
    root = Node(values[0])
    nodes = [root]
    index = 1
    for parent in nodes:  # The list grows while the loop reads it.
        for side in ("left", "right"):
            if index < len(values) and values[index] is not None:
                child = Node(values[index], parent=parent)
                setattr(parent, side, child)
                nodes.append(child)
            index += 1
    if any(value is not None for value in values[index:]):
        raise ValueError("a value has no parent")
    return root


def burn_time_from_values(
    values: Sequence[Optional[int]], target_value: int
) -> int:
    """Return the burn time for a level-order array and the value of the target.

    Raise ValueError for a bad array or when target_value is not in the tree.
    """
    stack = [build_tree(values)]
    while stack:
        node = stack.pop()
        if node.val == target_value:
            return burn_time(node)
        stack.extend(child for child in (node.left, node.right) if child is not None)
    raise ValueError("target_value is not in the tree")


# Private helpers.


def _height(top: Node) -> int:
    """Return the edges from top to its deepest descendant, with O(1) extra space.

    The walk uses the parent links to come back up. The node it came from tells
    it which step comes next.
    """
    node, previous = top, top.parent
    depth = best = 0
    while True:
        next_node: Optional[Node] = None
        if previous is node.parent:  # First visit, from above.
            best = max(best, depth)
            next_node = node.left if node.left is not None else node.right
        elif previous is node.left:  # The left side is done.
            next_node = node.right
        if next_node is not None:
            depth += 1
        elif node is top:
            return best
        else:
            next_node = node.parent
            depth -= 1
        previous, node = node, next_node

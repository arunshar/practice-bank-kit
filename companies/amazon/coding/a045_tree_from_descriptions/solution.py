"""a045: build a binary tree from parent-child descriptions, with two variants."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Optional

Description = tuple[int, int, int]


class TreeNode:
    """A tree node with a value, a left child and a right child."""

    def __init__(
        self,
        value: int,
        left: Optional[TreeNode] = None,
        right: Optional[TreeNode] = None,
    ) -> None:
        self.value = value
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        return f"TreeNode({self.value})"


def _check_flag(is_left: int) -> None:
    """Raise ValueError unless the flag is 0, 1, False or True."""
    # A plain truth test would silently read "right" or 2 as left.
    if is_left not in (0, 1):
        raise ValueError(f"is_left must be 0 or 1, got {is_left!r}")


def build_tree(descriptions: Iterable[Description]) -> TreeNode:
    """Return the root of the binary tree that the descriptions form.

    Each description is (parent, child, is_left), where is_left is 1 for left and 0 for right.
    The descriptions may come in any order and are assumed to form one valid tree.
    Raise ValueError when a flag is not 0 or 1, when the input is empty, or when
    the descriptions do not leave exactly one possible root.
    """
    nodes: dict[int, TreeNode] = {}
    child_values: set[int] = set()

    for parent, child, is_left in descriptions:
        _check_flag(is_left)
        # Either end may be new, so create whichever node is missing.
        if parent not in nodes:
            nodes[parent] = TreeNode(parent)
        if child not in nodes:
            nodes[child] = TreeNode(child)
        if is_left:
            nodes[parent].left = nodes[child]
        else:
            nodes[parent].right = nodes[child]
        child_values.add(child)

    # Decide the root only now: an early root can still become a child later.
    roots = [node for value, node in nodes.items() if value not in child_values]
    if len(roots) != 1:
        raise ValueError(f"expected exactly one root, found {len(roots)}")
    return roots[0]


def build_tree_checked(descriptions: Iterable[Description]) -> TreeNode:
    """Return the root when the descriptions form exactly one binary tree.

    Raise ValueError for an empty input, a flag that is not 0 or 1, a child with two
    parents or two positions, two different children in one position, a cycle, or
    more than one tree. The same description given twice is accepted.
    """
    nodes: dict[int, TreeNode] = {}
    position_of: dict[int, tuple[int, bool]] = {}  # child -> (parent, is_left)

    for parent, child, is_left in descriptions:
        _check_flag(is_left)
        position = (parent, bool(is_left))
        if child in position_of:
            if position_of[child] == position:
                continue  # an exact repeat adds nothing
            raise ValueError(f"{child} is given two positions")
        parent_node = nodes.setdefault(parent, TreeNode(parent))
        child_node = nodes.setdefault(child, TreeNode(child))
        side = "left" if is_left else "right"
        # The final walk would also catch this, but the message here is clearer.
        if getattr(parent_node, side) is not None:
            raise ValueError(f"{parent} is given two {side} children")
        setattr(parent_node, side, child_node)
        position_of[child] = position

    roots = [node for value, node in nodes.items() if value not in position_of]
    if len(roots) != 1:
        raise ValueError(f"expected exactly one root, found {len(roots)}")

    # One root is not enough: a separate cycle has no root of its own.
    # Every node has at most one parent here, so the walk meets each node once.
    reached = 0
    stack = [roots[0]]
    while stack:
        node = stack.pop()
        reached += 1
        stack.extend(kid for kid in (node.left, node.right) if kid is not None)
    if reached != len(nodes):
        raise ValueError("some nodes form a cycle that is cut off from the root")
    return roots[0]


class TreeBuilder:
    """Collects descriptions one at a time and reports the trees built so far."""

    def __init__(self) -> None:
        self._nodes: dict[int, TreeNode] = {}
        self._position_of: dict[int, tuple[int, bool]] = {}
        # Disjoint sets over values. The representative of a set is a member of
        # that tree, and _top maps the representative to the root of the tree.
        self._link: dict[int, int] = {}
        self._size: dict[int, int] = {}
        self._top: dict[int, int] = {}

    def _find(self, value: int) -> int:
        """Return the representative of the tree that holds value."""
        while self._link[value] != value:
            self._link[value] = self._link[self._link[value]]  # shorten the path
            value = self._link[value]
        return value

    def _ensure(self, value: int) -> None:
        """Create a one-node tree for value when it is new."""
        if value not in self._nodes:
            self._nodes[value] = TreeNode(value)
            self._link[value] = value
            self._size[value] = 1
            self._top[value] = value

    def add(self, parent: int, child: int, is_left: int) -> None:
        """Record one description, where is_left is 1 for left and 0 for right.

        The same description given again has no effect. Raise ValueError, and change
        nothing, when the flag is not 0 or 1, the child already has another position,
        that side of the parent is taken, or the link would close a cycle.
        """
        # Do every check before the first change, so a rejected call leaves no trace.
        _check_flag(is_left)
        position = (parent, bool(is_left))
        if child in self._position_of:
            if self._position_of[child] == position:
                return
            raise ValueError(f"{child} already has a position")
        side = "left" if is_left else "right"
        if parent in self._nodes and getattr(self._nodes[parent], side) is not None:
            raise ValueError(f"{parent} already has a {side} child")
        if parent == child:
            raise ValueError(f"{child} cannot be its own parent")
        if parent in self._nodes and child in self._nodes:
            # The child is the root of its tree. A parent in that tree is below it.
            if self._find(parent) == self._find(child):
                raise ValueError("this link would close a cycle")

        self._ensure(parent)
        self._ensure(child)
        setattr(self._nodes[parent], side, self._nodes[child])
        self._position_of[child] = position

        # Merge the smaller set into the larger one. The parent's root stays the root.
        big, small = self._find(parent), self._find(child)
        top = self._top[big]
        if self._size[big] < self._size[small]:
            big, small = small, big
        self._link[small] = big
        self._size[big] += self._size[small]
        del self._top[small]
        self._top[big] = top

    def tree_count(self) -> int:
        """Return the number of separate trees that exist now."""
        return len(self._top)

    def root(self) -> TreeNode:
        """Return the root when exactly one tree exists, and raise ValueError otherwise."""
        if len(self._top) != 1:
            raise ValueError(f"expected exactly one tree, found {len(self._top)}")
        (value,) = self._top.values()
        return self._nodes[value]

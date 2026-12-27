"""b031: rebuild a binary tree from its preorder and postorder traversals.

The base solution walks the preorder list once and keeps the open ancestors on a stack. The
postorder list says when a node is finished. It has no recursion, so a very deep tree is fine.
construct_recursive is the divide-and-conquer form that passes index ranges. It uses one Python
frame per tree level, so it raises RecursionError near 1000 levels (the default limit).

Values are distinct, except in construct_with_duplicates. Empty lists give None. An only child
is ambiguous, and every function here that returns one tree makes it the LEFT child.
Input that fits no binary tree raises ValueError.
"""
from __future__ import annotations

from collections.abc import Iterator, Sequence
from itertools import product
from typing import Optional


class TreeNode:
    """A binary tree node."""

    def __init__(self, val: int = 0, left: Optional["TreeNode"] = None,
                 right: Optional["TreeNode"] = None):
        self.val = val
        self.left = left
        self.right = right


class NaryNode:
    """A node with any number of ordered children."""

    def __init__(self, val: int = 0, children: Optional[list["NaryNode"]] = None):
        self.val = val
        self.children = [] if children is None else children


def _check_input(preorder: Sequence[int], postorder: Sequence[int]) -> None:
    """Reject lists of different lengths and repeated preorder values.

    A repeat or an unknown value in postorder leaves some node unfinished, so the
    builders below catch that case themselves.
    """
    if len(preorder) != len(postorder):
        raise ValueError("the traversals have different lengths")
    if len(set(preorder)) != len(preorder):
        raise ValueError("the values are not distinct")


# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------

def construct_from_pre_post(preorder: Sequence[int],
                            postorder: Sequence[int]) -> Optional[TreeNode]:
    """Return a binary tree with these two traversals. O(n) time, no recursion."""
    _check_input(preorder, postorder)
    root: Optional[TreeNode] = None
    open_nodes: list[TreeNode] = []  # the path from the root to the current node
    finished = 0                     # how many postorder entries are used up
    for value in preorder:
        node = TreeNode(value)
        if root is None:
            root = node
        elif not open_nodes:
            raise ValueError("the root is finished before every node is placed")
        else:
            parent = open_nodes[-1]
            if parent.left is None:
                parent.left = node
            elif parent.right is None:
                parent.right = node
            else:
                raise ValueError("a node would need more than two children")
        open_nodes.append(node)
        # Close every node whose subtree is complete. An open node exists, so fewer nodes
        # are finished than were created, and the index stays inside the list.
        while open_nodes and open_nodes[-1].val == postorder[finished]:
            open_nodes.pop()
            finished += 1
    if open_nodes:
        raise ValueError("the traversals do not describe the same tree")
    return root


def construct_recursive(preorder: Sequence[int],
                        postorder: Sequence[int]) -> Optional[TreeNode]:
    """The same result by divide and conquer on index ranges. O(n) time, O(h) frames."""
    _check_input(preorder, postorder)
    position = {value: index for index, value in enumerate(postorder)}

    def build(pre_start: int, post_start: int, size: int) -> Optional[TreeNode]:
        if size == 0:
            return None
        if preorder[pre_start] != postorder[post_start + size - 1]:
            raise ValueError("the traversals disagree about a subtree root")
        node = TreeNode(preorder[pre_start])
        if size == 1:
            return node
        # The next preorder value is the root of the first child subtree, and that root
        # is the last entry of its own block in postorder.
        child_end = position.get(preorder[pre_start + 1])
        if child_end is None:
            raise ValueError("a preorder value is missing from postorder")
        left_size = child_end - post_start + 1
        if not 1 <= left_size <= size - 1:
            raise ValueError("a child lies outside its parent's range")
        node.left = build(pre_start + 1, post_start, left_size)
        node.right = build(pre_start + 1 + left_size, post_start + left_size,
                           size - 1 - left_size)
        return node

    return build(0, 0, len(preorder))


# ---------------------------------------------------------------------------
# Variant 1: count and list every binary tree that fits
# ---------------------------------------------------------------------------

def _only_child_parents(root: Optional[TreeNode]) -> list[TreeNode]:
    """Return the nodes that have exactly one child."""
    parents = []
    waiting = [root] if root is not None else []
    while waiting:
        node = waiting.pop()
        children = [child for child in (node.left, node.right) if child is not None]
        if len(children) == 1:
            parents.append(node)
        waiting.extend(children)
    return parents


def count_trees(preorder: Sequence[int], postorder: Sequence[int]) -> int:
    """Return how many binary trees fit: 2 to the power of the only-child parents."""
    return 2 ** len(_only_child_parents(construct_from_pre_post(preorder, postorder)))


def all_trees(preorder: Sequence[int],
              postorder: Sequence[int]) -> Iterator[Optional[TreeNode]]:
    """Yield every binary tree that fits, as separate trees. O(n) time per tree.

    Bad input raises ValueError at the call, before the first tree is requested.
    """
    choices = len(_only_child_parents(construct_from_pre_post(preorder, postorder)))

    def generate() -> Iterator[Optional[TreeNode]]:
        for goes_right in product((False, True), repeat=choices):
            root = construct_from_pre_post(preorder, postorder)
            for parent, move in zip(_only_child_parents(root), goes_right):
                if move:
                    parent.left, parent.right = None, parent.left
            yield root

    return generate()


# ---------------------------------------------------------------------------
# Variant 2: values may repeat
# ---------------------------------------------------------------------------

def construct_with_duplicates(preorder: Sequence[int],
                              postorder: Sequence[int]) -> Optional[TreeNode]:
    """Return one binary tree that fits when values may repeat.

    A subproblem is (preorder start, postorder start, size). The search tries every left
    size, largest first, and remembers the answer. That is O(n^4) time and O(n^3) space in
    the worst case. The recursion is up to n frames deep, so keep n well below 1000.
    """
    if len(preorder) != len(postorder):
        raise ValueError("the traversals have different lengths")
    # Maps a subproblem to a working left size, or to None when no tree fits.
    memo: dict[tuple[int, int, int], Optional[int]] = {}

    def left_size_for(pre_start: int, post_start: int, size: int) -> Optional[int]:
        """Return a left size that works for a block of size >= 1, or None."""
        key = (pre_start, post_start, size)
        if key in memo:
            return memo[key]
        answer: Optional[int] = None
        if preorder[pre_start] == postorder[post_start + size - 1]:
            if size == 1:
                answer = 0
            for left in range(size - 1, 0, -1):
                right = size - 1 - left
                if left_size_for(pre_start + 1, post_start, left) is None:
                    continue
                if right and left_size_for(pre_start + 1 + left, post_start + left,
                                           right) is None:
                    continue
                answer = left
                break
        memo[key] = answer
        return answer

    def build(pre_start: int, post_start: int, size: int) -> Optional[TreeNode]:
        if size == 0:
            return None
        left = left_size_for(pre_start, post_start, size)
        if left is None:
            raise ValueError("no binary tree has these traversals")
        return TreeNode(preorder[pre_start],
                        build(pre_start + 1, post_start, left),
                        build(pre_start + 1 + left, post_start + left, size - 1 - left))

    return build(0, 0, len(preorder))


# ---------------------------------------------------------------------------
# Variant 3: any number of children
# ---------------------------------------------------------------------------

def construct_nary(preorder: Sequence[int], postorder: Sequence[int]) -> Optional[NaryNode]:
    """Return the ordered tree with these traversals. With distinct values it is unique."""
    _check_input(preorder, postorder)
    root: Optional[NaryNode] = None
    open_nodes: list[NaryNode] = []
    finished = 0
    for value in preorder:
        node = NaryNode(value)
        if root is None:
            root = node
        elif not open_nodes:
            raise ValueError("the root is finished before every node is placed")
        else:
            open_nodes[-1].children.append(node)
        open_nodes.append(node)
        while open_nodes and open_nodes[-1].val == postorder[finished]:
            open_nodes.pop()
            finished += 1
    if open_nodes:
        raise ValueError("the traversals do not describe the same tree")
    return root


# ---------------------------------------------------------------------------
# Variant 4: the checker, which reads both traversals back from a tree
# ---------------------------------------------------------------------------

def traversals(root: Optional[TreeNode]) -> tuple[list[int], list[int]]:
    """Return (preorder, postorder) of a binary tree without recursion."""
    preorder: list[int] = []
    waiting = [root]
    while waiting:
        node = waiting.pop()
        if node is not None:
            preorder.append(node.val)
            waiting += [node.right, node.left]  # the left child is popped first
    # Node, right, left is the exact reverse of postorder (left, right, node).
    backwards: list[int] = []
    waiting = [root]
    while waiting:
        node = waiting.pop()
        if node is not None:
            backwards.append(node.val)
            waiting += [node.left, node.right]
    return preorder, backwards[::-1]

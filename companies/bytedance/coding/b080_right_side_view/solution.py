"""b080: right side view of a binary tree.

The visible node on each level is the last one in left-to-right order. The main solution is a
level-by-level BFS. A DFS that visits right children first gives the same answer.

The named functions use loops, so a very deep tree does not hit Python's recursion limit
(1000 frames by default). right_side_view_recursive is the short whiteboard form, and it raises
RecursionError on a tree that is about 1000 levels deep or more.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from typing import Optional


class TreeNode:
    """A binary tree node."""

    def __init__(self, val: int = 0, left: Optional["TreeNode"] = None,
                 right: Optional["TreeNode"] = None):
        self.val = val
        self.left = left
        self.right = right


class NaryNode:
    """A tree node with any number of children, listed from left to right."""

    def __init__(self, val: int = 0, children: Optional[list["NaryNode"]] = None):
        self.val = val
        self.children = [] if children is None else children


def build_tree(values: Sequence[Optional[int]]) -> Optional[TreeNode]:
    """Build a tree from level-order values, where None marks a missing child.

    A missing node has no entries for its own children. Raises ValueError when a value has
    no parent to hang from.
    """
    if not values or values[0] is None:
        if any(value is not None for value in values):
            raise ValueError("a tree without a root cannot hold other values")
        return None
    root = TreeNode(values[0])
    waiting = deque([root])  # nodes whose child slots are not filled yet
    parent = root
    for position, value in enumerate(values[1:]):
        is_left_slot = position % 2 == 0
        if is_left_slot:  # each parent takes two entries, so a left slot starts a new parent
            if not waiting:
                if any(rest is not None for rest in values[position + 1:]):
                    raise ValueError("a value has no parent")
                break
            parent = waiting.popleft()
        if value is None:  # compare with None, because 0 is a real value
            continue
        child = TreeNode(value)
        if is_left_slot:
            parent.left = child
        else:
            parent.right = child
        waiting.append(child)
    return root


# ---------------------------------------------------------------------------
# Base problem, and variants 1 and 2
# ---------------------------------------------------------------------------

def right_side_view(root: Optional[TreeNode]) -> list[int]:
    """Return the last value on each level, from the root level down."""
    return [node.val for node in right_side_nodes(root)]


def right_side_nodes(root: Optional[TreeNode]) -> list[TreeNode]:
    """Variant 1: Return the visible node objects. This is the BFS behind the base problem."""
    visible: list[TreeNode] = []
    queue = deque([root] if root is not None else [])
    while queue:
        # The queue now holds exactly one level, from left to right.
        visible.append(queue[-1])
        for _ in range(len(queue)):  # the length is read once, before any child is added
            node = queue.popleft()
            if node.left is not None:
                queue.append(node.left)
            if node.right is not None:
                queue.append(node.right)
    return visible


def left_side_view(root: Optional[TreeNode]) -> list[int]:
    """Variant 2: Return the first value on each level, from the root level down."""
    view: list[int] = []
    queue = deque([root] if root is not None else [])
    while queue:
        view.append(queue[0].val)
        for _ in range(len(queue)):
            node = queue.popleft()
            if node.left is not None:
                queue.append(node.left)
            if node.right is not None:
                queue.append(node.right)
    return view


# ---------------------------------------------------------------------------
# Follow-up 1: DFS, right child first
# ---------------------------------------------------------------------------

def right_side_view_dfs(root: Optional[TreeNode]) -> list[int]:
    """Return the view with an explicit stack. The stack never holds more nodes than the tree
    has levels, because each level leaves at most one left child waiting.
    """
    view: list[int] = []
    stack = [(root, 0)] if root is not None else []
    while stack:
        node, depth = stack.pop()
        if depth == len(view):  # this is the first node seen at this depth
            view.append(node.val)
        if node.left is not None:
            stack.append((node.left, depth + 1))
        if node.right is not None:  # pushed last, so it is popped first
            stack.append((node.right, depth + 1))
    return view


def right_side_view_recursive(root: Optional[TreeNode]) -> list[int]:
    """The short whiteboard form of the DFS. Its stack depth is the tree height."""
    view: list[int] = []

    def visit(node: Optional[TreeNode], depth: int) -> None:
        if node is None:
            return
        if depth == len(view):
            view.append(node.val)
        visit(node.right, depth + 1)
        visit(node.left, depth + 1)

    visit(root, 0)
    return view


# ---------------------------------------------------------------------------
# Follow-up 3: O(1) extra space (a mirrored Morris traversal)
# ---------------------------------------------------------------------------

def right_side_view_constant_space(root: Optional[TreeNode]) -> list[int]:
    """Return the view with O(1) extra space, not counting the output.

    The visit order is node, right subtree, left subtree. The last node of the right subtree
    in that order is the leftmost one, and its left link is empty. The code stores a temporary
    link there that leads back to the node, and removes it on the way back. The tree is
    changed during the call, so no other code may read it at the same time.
    """
    view: list[int] = []
    node = root
    depth = 0
    while node is not None:
        if node.right is not None:
            last = node.right  # will be the leftmost node of the right subtree
            steps = 1          # edges from node to last
            while last.left is not None and last.left is not node:
                last = last.left
                steps += 1
            if last.left is node:
                # Second arrival: the right subtree is done, and we came through the link.
                last.left = None
                depth -= steps + 1  # go back from depth(last) + 1 to depth(node)
                node = node.left
                depth += 1
                continue
            last.left = node  # first arrival: leave the link for the way back
            if depth == len(view):
                view.append(node.val)
            node = node.right
        else:
            if depth == len(view):
                view.append(node.val)
            node = node.left  # a real child, or a temporary link, or None at the end
        depth += 1
    return view


# ---------------------------------------------------------------------------
# Variant 3: any number of children
# ---------------------------------------------------------------------------

def right_side_view_nary(root: Optional[NaryNode]) -> list[int]:
    """Return the last value on each level of a tree with ordered child lists."""
    view: list[int] = []
    level = [root] if root is not None else []
    while level:
        view.append(level[-1].val)
        level = [child for node in level for child in node.children]
        if any(child is None for child in level):
            raise ValueError("a children list may hold only nodes")
    return view

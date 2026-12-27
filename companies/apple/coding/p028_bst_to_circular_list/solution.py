"""Turn a binary search tree into a sorted ring by relinking its own nodes."""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from typing import Optional

MAX_ENTRIES = 2000
MISSING = "null"
MAX_SHALLOW_HEIGHT = 500

_ASCII_DIGITS = frozenset("0123456789")


class TreeNode:
    """A node with an integer value and two links, left and right.

    In the tree the links lead to the children. In the finished ring, left leads
    to the previous node and right leads to the next node.
    """

    __slots__ = ("val", "left", "right")

    def __init__(
        self,
        val: int,
        left: Optional[TreeNode] = None,
        right: Optional[TreeNode] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right


# ---------------------------------------------------------------- base problem


def tree_to_circular_list(root: Optional[TreeNode]) -> Optional[TreeNode]:
    """Relink the nodes of the tree into a sorted ring and return its smallest node.

    Afterwards right leads to the next node and left to the previous node. The
    largest node and the smallest node are linked to each other in both
    directions. No node is created. Return None for an empty tree. The function
    must work for a tree of any height.
    """
    first: Optional[TreeNode] = None  # smallest node, the head of the ring
    last: Optional[TreeNode] = None  # largest node linked so far
    pending: list[TreeNode] = []  # nodes whose left side is being handled
    current = root

    while current is not None or pending:
        while current is not None:
            pending.append(current)
            current = current.left
        node = pending.pop()

        if last is None:
            first = node
        else:
            last.right = node
            node.left = last
        last = node

        # node.right is still the tree child here. It is overwritten only when
        # the next node in sorted order is linked, and that happens later.
        current = node.right

    if first is None or last is None:  # empty tree, so there is no ring to close
        return None
    first.left = last
    last.right = first
    return first


# -------------------------------------------------------------------- variants


def _check_height(node: Optional[TreeNode], depth: int) -> None:
    """Raise ValueError when a node lies deeper than MAX_SHALLOW_HEIGHT."""
    if node is None:
        return
    if depth > MAX_SHALLOW_HEIGHT:
        raise ValueError(f"tree is higher than {MAX_SHALLOW_HEIGHT} nodes")
    _check_height(node.left, depth + 1)
    _check_height(node.right, depth + 1)


def tree_to_circular_list_shallow(root: Optional[TreeNode]) -> Optional[TreeNode]:
    """Do the same job as tree_to_circular_list for a tree of limited height.

    Height counts the nodes on the longest path from the root to a leaf. Raise
    ValueError when it is above MAX_SHALLOW_HEIGHT, and leave the tree unchanged
    in that case.
    """
    # Check first. A RecursionError in the middle would leave a half-linked tree.
    _check_height(root, 1)

    first: Optional[TreeNode] = None
    last: Optional[TreeNode] = None

    def visit(node: Optional[TreeNode]) -> None:
        nonlocal first, last
        if node is None:
            return
        visit(node.left)
        if last is None:
            first = node
        else:
            last.right = node
            node.left = last
        last = node
        visit(node.right)

    visit(root)
    if first is None or last is None:
        return None
    first.left = last
    last.right = first
    return first


def tree_to_circular_list_frugal(root: Optional[TreeNode]) -> Optional[TreeNode]:
    """Do the same job as tree_to_circular_list with a fixed set of local variables.

    The extra memory must stay the same however large or high the tree is.
    """
    first: Optional[TreeNode] = None
    last: Optional[TreeNode] = None
    rest = root  # root of the part that is not linked yet

    while rest is not None:
        child = rest.left
        if child is not None:
            # Rotate right: the left child moves up and rest becomes its right
            # child. Sorted order stays the same and rest moves one step down.
            rest.left = child.right
            child.right = rest
            rest = child
            continue
        # Nothing is smaller than rest in the remaining part, so link it.
        following = rest.right
        if last is None:
            first = rest
        else:
            last.right = rest
            rest.left = last
        last = rest
        rest = following

    if first is None or last is None:
        return None
    first.left = last
    last.right = first
    return first


# ------------------------------------------------------------- program version


def build_tree(values: Sequence[Optional[int]]) -> Optional[TreeNode]:
    """Return the tree described by level-order values, or None for an empty tree.

    The first entry is the root. After that, each node that exists has an entry
    for its left child and then one for its right child, in level order. None
    marks a missing child and gets no entries of its own. Entries may be left
    out at the end, and they count as missing. Raise ValueError for an entry that
    has no parent and for a value that is not an integer.
    """
    for value in values:
        if value is not None and (isinstance(value, bool) or not isinstance(value, int)):
            raise ValueError(f"node value must be an integer or None, got {value!r}")
    if not values:
        return None

    root = None if values[0] is None else TreeNode(values[0])
    parents: deque[TreeNode] = deque() if root is None else deque([root])
    index = 1
    while index < len(values):
        if not parents:
            raise ValueError(f"entry {index} has no parent")
        parent = parents.popleft()
        left_value = values[index]
        if left_value is not None:
            parent.left = TreeNode(left_value)
            parents.append(parent.left)
        if index + 1 < len(values):
            right_value = values[index + 1]
            if right_value is not None:
                parent.right = TreeNode(right_value)
                parents.append(parent.right)
        index += 2
    return root


def ring_values(head: Optional[TreeNode], count: int) -> list[int]:
    """Return count values, starting at head and following right after each one.

    Raise ValueError when count is negative, and when head is None but count is
    not zero.
    """
    if count < 0:
        raise ValueError("count must not be negative")
    if head is None and count > 0:
        raise ValueError("an empty ring has no values")
    values: list[int] = []
    node = head
    for _ in range(count):
        assert node is not None  # a ring has no missing link
        values.append(node.val)
        node = node.right
    return values


def _parse_integer(token: str) -> int:
    """Parse an optional minus sign followed by ASCII digits."""
    digits = token[1:] if token.startswith("-") else token
    if not digits or any(ch not in _ASCII_DIGITS for ch in digits):
        raise ValueError(f"not an integer: {token[:20]!r}")
    return int(token)


def run_program(text: str) -> str:
    """Return the output line for one input text.

    The first line holds n, the number of level-order entries, and the second
    line holds the n entries with whitespace between them. Blank lines are
    ignored. MISSING marks a missing child. The result lists all node values in ring order from the smallest node,
    with single spaces between them. It is an empty string for an empty tree.
    Raise ValueError when n is outside 0 to MAX_ENTRIES, when the number of
    entries is not n, when an entry is malformed, when there are more than two
    lines with content, or when the values do not form a binary search tree.
    """
    lines = [line for line in text.splitlines() if line.strip()]
    if not 1 <= len(lines) <= 2:
        raise ValueError("expected one line with n and one line with the entries")
    n = _parse_integer(lines[0].strip())
    if not 0 <= n <= MAX_ENTRIES:
        raise ValueError(f"n must be from 0 to {MAX_ENTRIES}, got {n}")
    tokens = lines[1].split() if len(lines) == 2 else []
    if len(tokens) != n:
        raise ValueError(f"expected {n} entries, got {len(tokens)}")

    entries = [None if token == MISSING else _parse_integer(token) for token in tokens]
    node_count = sum(entry is not None for entry in entries)
    values = ring_values(tree_to_circular_list(build_tree(entries)), node_count)
    # The ring follows the tree order, so a drop shows that it was no valid tree.
    if any(a > b for a, b in zip(values, values[1:])):
        raise ValueError("the values do not form a binary search tree")
    return " ".join(map(str, values))

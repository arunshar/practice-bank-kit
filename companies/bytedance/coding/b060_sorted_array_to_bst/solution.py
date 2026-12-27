"""b060: build a height-balanced binary search tree from a strictly increasing array.

The base solution makes the middle value the root and repeats on both halves. It passes index
ranges, so it copies nothing and runs in O(n) time. Each call halves the range, so the recursion
is only floor(log2 n) + 1 real nodes deep (17 levels for 100,000 values). Python's default limit
of 1000 is not a concern for the builders.

An input TREE can be a long chain, so every function that walks an input tree uses a stack or a
list instead of recursion.

Height-balanced means that the two subtrees of every node differ in height by at most one.
"""
from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import Optional


class TreeNode:
    """A binary tree node."""

    def __init__(self, val: int = 0, left: Optional["TreeNode"] = None,
                 right: Optional["TreeNode"] = None):
        self.val = val
        self.left = left
        self.right = right


class CountNode:
    """A binary tree node that also stores how many times its value occurs."""

    def __init__(self, val: int, count: int, left: Optional["CountNode"] = None,
                 right: Optional["CountNode"] = None):
        self.val = val
        self.count = count
        self.left = left
        self.right = right


class ListNode:
    """A singly linked list node."""

    def __init__(self, val: int = 0, next: Optional["ListNode"] = None):
        self.val = val
        self.next = next


def _require_int(value: object) -> None:
    """Reject anything that is not a plain integer. A bool is rejected too."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"expected an integer, got {value!r}")


# ---------------------------------------------------------------- base problem

def sorted_array_to_bst(nums: Sequence[int]) -> Optional[TreeNode]:
    """Return a height-balanced search tree that holds the values of nums.

    O(n) time and O(log n) extra space besides the tree. Raises ValueError when nums is not
    strictly increasing or holds a value that is not an integer.
    """
    for i, value in enumerate(nums):
        _require_int(value)
        if i > 0 and nums[i - 1] >= value:
            raise ValueError("values must be strictly increasing")

    def build(lo: int, hi: int) -> Optional[TreeNode]:
        """Build the tree for the half-open range nums[lo:hi]."""
        if lo == hi:
            return None
        mid = (lo + hi) // 2  # the upper middle when the range has an even size
        return TreeNode(nums[mid], build(lo, mid), build(mid + 1, hi))

    return build(0, len(nums))


# ---------------------------------------------------------------- variant 1

def sorted_list_to_bst(head: Optional[ListNode]) -> Optional[TreeNode]:
    """Do the same for a sorted linked list, in O(n) time and O(log n) extra space.

    The tree is built in in-order, so its nodes are finished in list order and one pointer that
    only moves forward is enough. The list is not changed.
    """
    size = 0
    previous: Optional[int] = None
    node = head
    while node is not None:
        _require_int(node.val)
        # Values cannot rise all the way around a cycle, so this check also stops on a cycle.
        if previous is not None and node.val <= previous:
            raise ValueError("values must be strictly increasing")
        previous = node.val
        size += 1
        node = node.next

    current = head

    def build(count: int) -> Optional[TreeNode]:
        """Use up the next count list nodes and return their tree."""
        nonlocal current
        if count == 0:
            return None
        left_count = count // 2
        left = build(left_count)
        assert current is not None  # size was counted above
        root = TreeNode(current.val, left)
        current = current.next
        root.right = build(count - 1 - left_count)
        return root

    return build(size)


# ---------------------------------------------------------------- variant 2

def sorted_array_to_count_bst(nums: Sequence[int]) -> Optional[CountNode]:
    """Accept repeated values. Each distinct value gets one node that stores its count.

    O(n) time. The extra space is O(d) for d distinct values. Raises ValueError when nums goes
    down anywhere or holds a value that is not an integer.
    """
    runs: list[tuple[int, int]] = []  # (value, count), in increasing order of value
    for value in nums:
        _require_int(value)
        if runs and value < runs[-1][0]:
            raise ValueError("values must be in non-decreasing order")
        if runs and value == runs[-1][0]:
            runs[-1] = (value, runs[-1][1] + 1)
        else:
            runs.append((value, 1))

    def build(lo: int, hi: int) -> Optional[CountNode]:
        if lo == hi:
            return None
        mid = (lo + hi) // 2
        value, count = runs[mid]
        return CountNode(value, count, build(lo, mid), build(mid + 1, hi))

    return build(0, len(runs))


# ---------------------------------------------------------------- variant 3

def _in_order(root: Optional[TreeNode]) -> Iterator[int]:
    """Yield the values in in-order with an explicit stack, so a deep chain is fine."""
    stack: list[TreeNode] = []
    node = root
    while stack or node is not None:
        while node is not None:
            stack.append(node)
            node = node.left
        node = stack.pop()
        yield node.val
        node = node.right


def rebalance_bst(root: Optional[TreeNode]) -> Optional[TreeNode]:
    """Return a new height-balanced tree with the values of any search tree.

    O(n) time and O(n) extra space. The input tree is not changed. Raises ValueError when the
    input is not a search tree with distinct integer values.
    """
    return sorted_array_to_bst(list(_in_order(root)))


# ---------------------------------------------------------------- variant 4

def is_height_balanced_bst(root: Optional[TreeNode]) -> bool:
    """Check an answer: distinct values in search order, and balance at every node. O(n)."""
    previous: Optional[int] = None
    for value in _in_order(root):
        if previous is not None and value <= previous:
            return False
        previous = value

    # List every parent before its children, then compute the heights in reverse.
    order: list[TreeNode] = [] if root is None else [root]
    for node in order:  # the list grows while we read it
        if node.left is not None:
            order.append(node.left)
        if node.right is not None:
            order.append(node.right)
    # The keys are ids, so a node class that defines __eq__ and is not hashable also works.
    height: dict[int, int] = {id(None): 0}
    for node in reversed(order):
        left, right = height[id(node.left)], height[id(node.right)]
        if abs(left - right) > 1:
            return False
        height[id(node)] = 1 + max(left, right)
    return True


if __name__ == "__main__":
    tree = sorted_array_to_bst([-8, -3, 0, 4, 9])
    print(list(_in_order(tree)), is_height_balanced_bst(tree))

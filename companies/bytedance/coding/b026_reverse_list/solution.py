"""b026: Reverse a linked list in place.

Every reversal function relinks the caller's nodes and creates no node, so the input list is
consumed. They are loops with O(1) extra space, except `reverse_list_recursive`, which is here
only to show the recursive form and its depth limit. The helpers `from_list` and `to_list` use
O(n) space.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any


class ListNode:
    """One node of a singly linked list."""

    def __init__(self, val: Any = 0, next: ListNode | None = None) -> None:
        self.val = val
        self.next = next


class DoublyNode:
    """One node of a doubly linked list."""

    def __init__(self, val: Any = 0) -> None:
        self.val = val
        self.prev: DoublyNode | None = None
        self.next: DoublyNode | None = None


# ---------------------------------------------------------------- scaffolding


def from_list(values: Iterable[Any]) -> ListNode | None:
    """Build a linked list from the values, in the same order."""
    dummy = tail = ListNode()
    for value in values:
        tail.next = ListNode(value)
        tail = tail.next
    return dummy.next


def to_list(head: ListNode | None) -> list[Any]:
    """Read the values into a Python list. A cycle raises ValueError, so it cannot hang a test."""
    values: list[Any] = []
    seen: set[int] = set()
    node = head
    while node is not None:
        if id(node) in seen:
            raise ValueError("the linked list contains a cycle")
        seen.add(id(node))
        values.append(node.val)
        node = node.next
    return values


# ---------------------------------------------------------------- base problem


def reverse_list(head: ListNode | None) -> ListNode | None:
    """Reverse the list by changing its links. Return the new head."""
    # Invariant: `prev` heads the reversed part, and `node` heads the part not yet visited.
    prev, node = None, head
    while node is not None:
        following = node.next  # save the only link to the rest before overwriting it
        node.next = prev
        prev, node = node, following
    return prev


# ---------------------------------------------------------------- variants


def reverse_list_recursive(head: ListNode | None) -> ListNode | None:
    """Reverse the list with recursion. The stack grows by one frame per node.

    Python's default recursion limit is 1000, so a list of about that length raises
    RecursionError. The error comes on the way down, before any link has changed.
    """
    if head is None or head.next is None:
        return head
    new_head = reverse_list_recursive(head.next)
    head.next.next = head  # head.next is now the last node of the reversed rest
    head.next = None
    return new_head


def reverse_between(head: ListNode | None, left: int, right: int) -> ListNode | None:
    """Reverse only positions left..right, counted from 1 and both included. Return the head.

    Raise ValueError unless 1 <= left <= right <= length. The check runs before any link
    changes, so a rejected call leaves the list as it was.
    """
    if left < 1 or right < left:
        raise ValueError("positions must satisfy 1 <= left <= right")

    before: ListNode | None = None  # the node at position left - 1, if there is one
    last = head  # this walks to position `right`
    for position in range(1, right):
        if last is None:
            break
        if position == left - 1:
            before = last
        last = last.next
    if last is None:
        raise ValueError("right is larger than the length of the list")

    first = head if before is None else before.next
    after = last.next
    # Starting `prev` at `after` links the old first node to the rest of the list.
    prev, node = after, first
    while node is not after:
        following = node.next
        node.next = prev
        prev, node = node, following

    if before is None:
        return prev
    before.next = prev
    return head


def reverse_doubly(head: DoublyNode | None) -> DoublyNode | None:
    """Reverse a doubly linked list by swapping both links of each node. Return the new head."""
    new_head = None
    node = head
    while node is not None:
        node.prev, node.next = node.next, node.prev
        new_head = node
        node = node.prev  # after the swap, `prev` holds the old next node
    return new_head

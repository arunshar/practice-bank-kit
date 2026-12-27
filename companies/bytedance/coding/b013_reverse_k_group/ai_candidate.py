"""Reverse a linked list in groups of k, with the tail and group-order variants.

All functions relink the existing nodes in place. Each one is iterative and runs in O(n) time
with O(1) extra space.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any


class ListNode:
    """One node of a singly linked list."""

    def __init__(self, val: Any = 0, next: ListNode | None = None) -> None:
        self.val = val
        self.next = next


def from_list(values: Iterable[Any]) -> ListNode | None:
    """Build a linked list from the values, in the same order."""
    dummy = tail = ListNode()
    for value in values:
        tail.next = ListNode(value)
        tail = tail.next
    return dummy.next


def to_list(head: ListNode | None) -> list[Any]:
    """Read the values into a Python list. A cycle raises ValueError, so a bad link cannot hang a test."""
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


def _validate_k(k: int) -> None:
    """Raise ValueError when k is not a valid group size."""
    if k < 1:
        raise ValueError("k must be at least 1")


def _has_full_group(node: ListNode | None, k: int) -> bool:
    """Return True when at least k nodes start at `node`."""
    count = 0
    while node is not None:
        count += 1
        node = node.next
    return count >= k


def _reverse_first(head: ListNode, size: int) -> tuple[ListNode, ListNode | None]:
    """Reverse up to `size` nodes from `head`.

    Return the new first node and the first node after the group. The old head becomes the
    last node of the group, and it is linked to the node after the group.
    """
    prev: ListNode | None = None
    node: ListNode | None = head
    while node is not None and size > 0:
        following = node.next
        node.next = prev
        prev, node = node, following
        size -= 1
    head.next = node
    return prev, node


def reverse_list(head: ListNode | None) -> ListNode | None:
    """Reverse the whole list and return the new head."""
    prev: ListNode | None = None
    node = head
    while node is not None:
        following = node.next
        node.next = prev
        prev, node = node, following
    return prev


def reverse_k_group(head: ListNode | None, k: int) -> ListNode | None:
    """Reverse every full group of k nodes and leave a short last group unchanged."""
    _validate_k(k)
    if k == 1:
        return head

    dummy = ListNode(0, head)
    group_prev = dummy
    while _has_full_group(group_prev.next, k):
        group_tail = group_prev.next
        group_prev.next, _ = _reverse_first(group_tail, k)
        group_prev = group_tail
    return dummy.next


def reverse_k_group_with_tail(head: ListNode | None, k: int) -> ListNode | None:
    """Reverse every group of k nodes, including a last group with fewer than k nodes."""
    if head is None or head.next is None:
        return head
    _validate_k(k)

    dummy = ListNode(0, head)
    group_prev = dummy
    node: ListNode | None = head
    while node is not None:
        group_tail = node
        group_prev.next, node = _reverse_first(group_tail, k)
        group_prev = group_tail
    return dummy.next


def reverse_group_order(head: ListNode | None, k: int, keep_short_tail_last: bool = False) -> ListNode | None:
    """Reverse the order of the groups and keep the node order inside each group.

    A short last group moves to the front by default. With `keep_short_tail_last`, it stays at
    the end of the list.
    """
    _validate_k(k)
    new_head: ListNode | None = None
    new_tail: ListNode | None = None
    node = head
    while node is not None:
        group_head = group_tail = node
        for _ in range(k - 1):
            if group_tail.next is None:
                break
            group_tail = group_tail.next
        node = group_tail.next

        if keep_short_tail_last and node is None and new_tail is not None:
            new_tail.next = group_head
            break

        group_tail.next = new_head
        new_head = group_head
        if new_tail is None:
            new_tail = group_tail
    return new_head


if __name__ == "__main__":
    print(to_list(reverse_k_group(from_list([1, 2, 3, 4, 5]), 3)))
    print(to_list(reverse_k_group_with_tail(from_list([1, 2, 3, 4, 5]), 3)))
    print(to_list(reverse_group_order(from_list([1, 2, 3, 4, 5, 6]), 3)))

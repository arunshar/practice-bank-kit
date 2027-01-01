"""b013: Reverse a linked list in groups of k, with tail variants.

The reversal functions relink the caller's nodes, so the input list is consumed. Each one is a
loop with O(1) extra space. The helpers from_list and to_list use O(n) extra space. No function
uses recursion, so a long list does not reach Python's recursion limit.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any


class ListNode:
    """One node of a singly linked list."""

    def __init__(self, val: Any = 0, next: ListNode | None = None) -> None:
        self.val = val
        self.next = next


# ---------------------------------------------------------------- scaffolding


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


# ---------------------------------------------------------------- shared pieces


def _check_group_size(k: int) -> None:
    if k < 1:
        raise ValueError("k must be at least 1")


def _reverse_until(first: ListNode | None, stop: ListNode | None) -> ListNode | None:
    """Reverse the nodes from `first` up to, but not including, `stop`. Return the new first node.

    `prev` starts at `stop`, so the old first node ends up linked to `stop`. The rest of the
    list therefore stays attached, and no old link is left behind to form a cycle.
    """
    prev, node = stop, first
    while node is not stop:
        following = node.next
        node.next = prev
        prev, node = node, following
    return prev


# ---------------------------------------------------------------- base problem and variants


def reverse_list(head: ListNode | None) -> ListNode | None:
    """Warm-up: reverse the whole list."""
    return _reverse_until(head, None)


def reverse_k_group(head: ListNode | None, k: int) -> ListNode | None:
    """Base problem: reverse every full group of k nodes and leave a short last group unchanged."""
    _check_group_size(k)
    if k == 1:
        return head  # a group of one node is its own reverse
    dummy = ListNode(0, head)
    anchor = dummy  # the last node that is already in its final place
    while True:
        # Walk k nodes ahead before changing anything, to prove that the group is full.
        group_end: ListNode | None = anchor
        for _ in range(k):
            group_end = group_end.next
            if group_end is None:
                return dummy.next
        group_start = anchor.next
        anchor.next = _reverse_until(group_start, group_end.next)
        anchor = group_start  # the old first node is now the last node of its group


def reverse_k_group_with_tail(head: ListNode | None, k: int) -> ListNode | None:
    """Variant 1: reverse every group, including a last group with fewer than k nodes."""
    _check_group_size(k)
    dummy = ListNode(0, head)
    anchor = dummy
    while anchor.next is not None:
        group_start = next_start = anchor.next
        size = 0
        while next_start is not None and size < k:
            next_start = next_start.next
            size += 1
        anchor.next = _reverse_until(group_start, next_start)
        anchor = group_start
    return dummy.next


def reverse_group_order(head: ListNode | None, k: int, keep_short_tail_last: bool = False) -> ListNode | None:
    """Variant 4: reverse the order of the groups and keep the node order inside each group.

    A short last group moves to the front like any other group. With `keep_short_tail_last`,
    it stays at the end of the list.
    """
    _check_group_size(k)
    result: ListNode | None = None  # the groups read so far, already in reversed order
    result_end: ListNode | None = None  # the last node of `result`
    rest = head
    while rest is not None:
        group_start = group_end = rest
        size = 1
        while size < k and group_end.next is not None:
            group_end = group_end.next
            size += 1
        rest = group_end.next
        if keep_short_tail_last and size < k and result_end is not None:
            result_end.next = group_start  # a short group is the last one, so it already ends in None
        else:
            if result_end is None:
                result_end = group_end  # the first group read is the last group of the result
            group_end.next = result  # this also cuts the group off from the unread nodes
            result = group_start
    return result


if __name__ == "__main__":
    print(to_list(reverse_k_group(from_list([1, 2, 3, 4, 5]), 3)))  # [3, 2, 1, 4, 5]
    print(to_list(reverse_k_group_with_tail(from_list([1, 2, 3, 4, 5]), 3)))  # [3, 2, 1, 5, 4]
    print(to_list(reverse_group_order(from_list([1, 2, 3, 4, 5, 6]), 3)))  # [4, 5, 6, 1, 2, 3]

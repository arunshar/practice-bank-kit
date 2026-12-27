"""s046: decide whether a singly linked list is a palindrome, then restore it."""

from __future__ import annotations

from typing import Any


class ListNode:
    """One node of a singly linked list."""

    def __init__(self, val: Any = 0, next: ListNode | None = None) -> None:
        self.val = val
        self.next = next


# ------------------------------------------------------------ private helpers


def _end_of_first_half(head: ListNode) -> ListNode:
    """Return node number ceil(n / 2), counted from 1. Raise ValueError on a cycle."""
    slow = fast = head
    while fast.next is not None and fast.next.next is not None:
        slow = slow.next
        fast = fast.next.next
        # In a list that ends, fast is strictly ahead of slow after a step.
        if slow is fast:
            raise ValueError("the linked list contains a cycle")
    return slow


def _reverse(head: ListNode | None) -> ListNode | None:
    """Reverse the list in place and return the new head."""
    prev, node = None, head
    while node is not None:
        following = node.next  # save the only link to the rest before overwriting it
        node.next = prev
        prev, node = node, following
    return prev


def _starts_with(first: ListNode | None, second: ListNode | None) -> bool:
    """Compare the two lists until `second` ends. `first` must be at least as long."""
    while second is not None:
        if first.val != second.val:
            return False
        first, second = first.next, second.next
    return True


# ---------------------------------------------------------------- base problem


def is_palindrome(head: ListNode | None) -> bool:
    """Return True if the values read the same in both directions, and False otherwise.

    An empty list gives True. The links may be different after the call.
    Raise ValueError if the list contains a cycle.
    """
    if head is None:
        return True
    first_end = _end_of_first_half(head)
    # The second half has floor(n / 2) nodes, so the middle node of an odd list is skipped.
    return _starts_with(head, _reverse(first_end.next))


# ------------------------------------------------------------------- follow-up


def is_palindrome_restoring(head: ListNode | None) -> bool:
    """Return the same answer as is_palindrome, and leave every link as it was before the call.

    The links are also restored when a comparison of two values raises an exception.
    Raise ValueError if the list contains a cycle.
    """
    if head is None:
        return True
    first_end = _end_of_first_half(head)
    reversed_half = _reverse(first_end.next)
    try:
        return _starts_with(head, reversed_half)
    finally:
        # This runs after a match, a mismatch or an exception.
        first_end.next = _reverse(reversed_half)


# --------------------------------------------------------------------- variant


def is_palindrome_read_only(head: ListNode | None) -> bool:
    """Return the same answer as is_palindrome without changing any link at any moment.

    Raise ValueError if the list contains a cycle.
    """
    if head is None:
        return True
    _end_of_first_half(head)  # rejects a cycle, so the count below stops

    length = 0
    node: ListNode | None = head
    while node is not None:
        length += 1
        node = node.next

    left = head
    # The partner of index i is index n - 1 - i, which is n - 1 - 2i steps after it.
    for steps in range(length - 1, 0, -2):
        right = left
        for _ in range(steps):
            right = right.next
        if left.val != right.val:
            return False
        left = left.next
    return True

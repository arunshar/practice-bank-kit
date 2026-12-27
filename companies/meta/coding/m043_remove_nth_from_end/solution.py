"""Reference solution for m043: remove the nth node from the end of a linked list."""
from __future__ import annotations

from typing import Any, Optional


class ListNode:
    """A singly linked list node with a value and a link to the next node, or None."""

    def __init__(self, val: Any = 0, next: Optional[ListNode] = None) -> None:
        self.val = val
        self.next = next

    def __repr__(self) -> str:
        return f"ListNode({self.val!r})"


def _node_before_nth_from_end(before_head: ListNode, n: int) -> ListNode:
    """Return the node just before number n from the tail.

    before_head is an extra node whose next link is the real head.
    """
    if n < 1:
        raise ValueError("n must be at least 1")
    lead = before_head
    for _ in range(n):
        if lead.next is None:
            raise ValueError("n is larger than the length of the list")
        lead = lead.next
    trail = before_head
    # Invariant: lead is exactly n links ahead of trail.
    while lead.next is not None:
        lead = lead.next
        trail = trail.next
    # lead is the last node (number 1), so trail is number n + 1.
    return trail


def remove_nth_from_end(head: Optional[ListNode], n: int) -> Optional[ListNode]:
    """Return the head after removing node number n, counted from 1 at the tail.

    The remaining nodes keep their identity and order.
    Raise ValueError, and leave the list unchanged, when no such node exists.
    """
    dummy = ListNode(None, head)  # gives the head a predecessor as well
    before = _node_before_nth_from_end(dummy, n)
    before.next = before.next.next
    return dummy.next


def nth_from_end(head: Optional[ListNode], n: int) -> ListNode:
    """Return node number n, counted from 1 at the tail, without changing the list.

    Raise ValueError when no such node exists.
    """
    return _node_before_nth_from_end(ListNode(None, head), n).next


def remove_all_with_value(head: Optional[ListNode], value: Any) -> Optional[ListNode]:
    """Return the head after removing every node whose value equals value.

    The remaining nodes keep their identity and order.
    """
    dummy = ListNode(None, head)
    kept = dummy  # the last node that is known to stay
    while kept.next is not None:
        if kept.next.val == value:
            kept.next = kept.next.next  # do not advance: the new next is unchecked
        else:
            kept = kept.next
    return dummy.next

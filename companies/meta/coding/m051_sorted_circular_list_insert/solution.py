"""Reference solution for m051: insert into a sorted circular linked list."""
from __future__ import annotations

from typing import Optional


class Node:
    """A linked list node with a value and a link to the next node."""

    def __init__(self, val: int, next: Optional[Node] = None) -> None:
        self.val = val
        self.next = next

    def __repr__(self) -> str:
        return f"Node({self.val!r})"


def _check_int(value: int, name: str) -> None:
    """Raise ValueError unless value is a plain int."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def insert(head: Optional[Node], insert_val: int) -> Node:
    """Return any node of the circular list after adding one node that holds insert_val.

    The list stays sorted and circular, and the old nodes keep their order.
    Raise ValueError, and leave the list unchanged, when insert_val is not an integer.
    """
    _check_int(insert_val, "insert_val")
    if head is None:
        node = Node(insert_val)
        node.next = node
        return node

    # Look at each gap (cur, nxt) once and stop at the first one that fits.
    cur = head
    while True:
        nxt = cur.next
        # Ordinary gap: the value lies between the two neighbors.
        if cur.val <= insert_val <= nxt.val:
            break
        # Drop from the largest to the smallest: a new extreme fits here.
        if cur.val > nxt.val and (insert_val >= cur.val or insert_val <= nxt.val):
            break
        # Every gap was checked. This happens only when all values are equal,
        # so the last gap is as good as any other.
        if nxt is head:
            break
        cur = nxt

    # One splice serves all the cases. nxt is still the old successor of cur.
    cur.next = Node(insert_val, nxt)
    return head


def insert_and_return_min(head: Optional[Node], insert_val: int) -> Node:
    """Return the node that starts a non-decreasing trip, after adding insert_val.

    Raise ValueError, and leave the list unchanged, when insert_val is not an integer.
    """
    start = insert(head, insert_val)
    cur = start
    while cur.val <= cur.next.val:
        cur = cur.next
        if cur is start:  # no drop exists, so all the values are equal
            return start
    return cur.next


def delete_value(head: Optional[Node], target: int) -> Optional[Node]:
    """Return any remaining node after removing exactly one node that holds target.

    Return None when no node remains. When target is absent, return head and
    leave the list unchanged. Raise ValueError when target is not an integer.
    """
    _check_int(target, "target")
    if head is None:
        return None
    prev = head
    while prev.next.val != target:
        prev = prev.next
        if prev is head:  # every node was checked
            return head
    victim = prev.next
    if victim is prev:  # it was the only node
        return None
    prev.next = victim.next
    return prev


def is_sorted_circular(head: Optional[Node]) -> bool:
    """Return whether head is a legal input for insert, and None is legal.

    Return False when the links reach None or never come back to head.
    """
    if head is None:
        return True

    # Two speeds: the fast pointer reaches None, or both meet inside a loop.
    slow = fast = head
    while True:
        if fast.next is None or fast.next.next is None:
            return False
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            break

    # Go around that loop once. head must be one of its nodes.
    # A sorted loop has at most one drop from a value to a smaller value.
    drops = 0
    saw_head = False
    cur = slow
    while True:
        saw_head = saw_head or cur is head
        drops += cur.val > cur.next.val
        cur = cur.next
        if cur is slow:
            break
    return saw_head and drops <= 1

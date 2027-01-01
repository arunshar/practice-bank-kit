"""p134: put odd-position list nodes before even-position nodes, with variants."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


@dataclass(eq=False, repr=False)  # nodes compare by identity, and repr never walks the list
class ListNode:
    """One node of a singly linked list."""

    val: int = 0
    next: Optional[ListNode] = None


def odd_then_even(head: Optional[ListNode]) -> Optional[ListNode]:
    """Return the head after moving nodes 1, 3, 5, ... before nodes 2, 4, 6, ...

    Both groups keep their order. The same nodes are linked again.
    """
    if head is None:
        return None
    odd = head  # last node of the odd group so far
    even_head = even = head.next  # first and last node of the even group so far
    while even is not None and even.next is not None:
        odd.next = even.next
        odd = odd.next
        even.next = odd.next  # this is None when odd was the last node
        even = even.next
    odd.next = even_head
    return head


def _join(heads: List[ListNode], tails: List[ListNode]) -> Optional[ListNode]:
    """Link the groups one after another and return the head of the first."""
    for tail, following in zip(tails, heads[1:]):
        tail.next = following
    if not heads:
        return None
    tails[-1].next = None
    return heads[0]


def group_by_step(head: Optional[ListNode], step: int) -> Optional[ListNode]:
    """Return the head after grouping the nodes by position modulo step.

    The group of position 1 comes first, then the group of position 2, and so on.
    Every group keeps its order. Raise ValueError unless step is an int of at
    least 1.
    """
    if isinstance(step, bool) or not isinstance(step, int) or step < 1:
        raise ValueError("step must be an int of at least 1")
    heads: List[ListNode] = []
    tails: List[ListNode] = []
    index = 0
    node = head
    while node is not None:
        group = index % step
        if group == len(heads):  # the first node of a new group
            heads.append(node)
            tails.append(node)
        else:
            tails[group].next = node
            tails[group] = node
        # Only links of earlier nodes have changed, so node.next is still original.
        node = node.next
        index += 1
    return _join(heads, tails)


def odd_values_first(head: Optional[ListNode]) -> Optional[ListNode]:
    """Return the head after moving nodes with odd values before the others.

    Both groups keep their order. Zero counts as even.
    """
    odd_head = odd_tail = even_head = even_tail = None
    node = head
    while node is not None:
        if node.val % 2:  # Python gives 1 for negative odd values too
            if odd_tail is None:
                odd_head = node
            else:
                odd_tail.next = node
            odd_tail = node
        else:
            if even_tail is None:
                even_head = node
            else:
                even_tail.next = node
            even_tail = node
        node = node.next
    if even_tail is not None:
        even_tail.next = None
    if odd_tail is None:
        return even_head
    odd_tail.next = even_head
    return odd_head


def restore_positions(head: Optional[ListNode]) -> Optional[ListNode]:
    """Return the head of the list that odd_then_even received.

    The argument must be a list that odd_then_even returned.
    """
    if head is None:
        return None
    # When fast cannot move two more nodes, slow is the last odd-position node.
    slow = fast = head
    while fast.next is not None and fast.next.next is not None:
        slow = slow.next
        fast = fast.next.next
    odd, even = head, slow.next
    slow.next = None
    while even is not None:
        next_odd, next_even = odd.next, even.next
        odd.next = even
        even.next = next_odd
        odd, even = next_odd, next_even
    return head

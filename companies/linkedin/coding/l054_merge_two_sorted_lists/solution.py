"""l054: Merge two sorted linked lists."""
from __future__ import annotations

import heapq
from typing import Any, Iterable, Optional


class ListNode:
    """A singly linked list node with a value and a reference to the next node."""

    def __init__(self, value: int, next: Optional["ListNode"] = None) -> None:
        self.value = value
        self.next = next


# ---------------------------------------------------------------- private helpers


def _checked_last_node(head: Any) -> Optional[ListNode]:
    """Check that the list is sorted, and return its last node (None if empty)."""
    if head is None:
        return None
    if not isinstance(head, ListNode):
        raise ValueError(f"a head must be a ListNode or None, got {head!r}")
    node = head
    while node.next is not None:
        if node.next.value < node.value:
            raise ValueError("the values of a list must never decrease")
        node = node.next
    return node


def _check_separate(heads: Iterable[Any]) -> None:
    """Check every list, and check that no two lists share a node.

    Lists without cycles share a node exactly when they share their last node.
    """
    seen_last_nodes: set[int] = set()
    for head in heads:
        last = _checked_last_node(head)
        if last is None:
            continue
        if id(last) in seen_last_nodes:
            raise ValueError("the lists must not share nodes")
        seen_last_nodes.add(id(last))


def _splice(head_a: Optional[ListNode], head_b: Optional[ListNode]) -> Optional[ListNode]:
    """The core merge. This is the part to write on the whiteboard."""
    dummy = ListNode(0)  # It stands before the result, so the first node is no special case.
    tail = dummy
    while head_a is not None and head_b is not None:
        if head_a.value <= head_b.value:  # "<=" lets A win ties.
            tail.next = head_a
            head_a = head_a.next
        else:
            tail.next = head_b
            head_b = head_b.next
        tail = tail.next
    # One list is empty now. The rest of the other is already linked and sorted.
    tail.next = head_a if head_a is not None else head_b
    return dummy.next


# ---------------------------------------------------------------- base problem


def merge_two_sorted(
    head_a: Optional[ListNode], head_b: Optional[ListNode]
) -> Optional[ListNode]:
    """Join the nodes of two sorted lists into one sorted list and return its head.

    The original node objects are reused. On equal values, nodes of A come first.
    Raise ValueError, with both lists unchanged, for a bad head, for a list that
    is not sorted, or for lists that share a node.
    """
    _check_separate((head_a, head_b))
    return _splice(head_a, head_b)


# ---------------------------------------------------------------- variants


def merge_as_copy(
    head_a: Optional[ListNode], head_b: Optional[ListNode]
) -> Optional[ListNode]:
    """Return a new sorted list with the values of both lists.

    Every node of the result is new, and both input lists stay unchanged. The two
    lists may share nodes. Raise ValueError for a bad head or an unsorted list.
    """
    _checked_last_node(head_a)
    _checked_last_node(head_b)
    dummy = ListNode(0)
    tail = dummy
    while head_a is not None or head_b is not None:
        if head_b is None or (head_a is not None and head_a.value <= head_b.value):
            tail.next = ListNode(head_a.value)
            head_a = head_a.next
        else:
            tail.next = ListNode(head_b.value)
            head_b = head_b.next
        tail = tail.next
    return dummy.next


def merge_unique(
    head_a: Optional[ListNode], head_b: Optional[ListNode]
) -> Optional[ListNode]:
    """Return a list that holds each distinct value once, in increasing order.

    The kept node for a value is the first one with that value in the result of
    merge_two_sorted. The next link of every dropped node becomes None. Raise
    ValueError in the same cases as merge_two_sorted.
    """
    head = merge_two_sorted(head_a, head_b)
    node = head
    while node is not None and node.next is not None:
        following = node.next
        if following.value == node.value:
            node.next = following.next  # Stay on node, because more copies may follow.
            following.next = None
        else:
            node = following
    return head


def merge_descending(
    head_a: Optional[ListNode], head_b: Optional[ListNode]
) -> Optional[ListNode]:
    """Join the nodes of two sorted lists from the largest value to the smallest.

    The original node objects are reused, and the result is the exact reverse of
    the result of merge_two_sorted. Raise ValueError in the same cases as
    merge_two_sorted.
    """
    _check_separate((head_a, head_b))
    result: Optional[ListNode] = None
    while head_a is not None or head_b is not None:
        if head_b is None or (head_a is not None and head_a.value <= head_b.value):
            node = head_a
            head_a = head_a.next
        else:
            node = head_b
            head_b = head_b.next
        node.next = result  # The smallest remaining node goes in front of smaller ones.
        result = node
    return result


def merge_many(heads: Iterable[Optional[ListNode]]) -> Optional[ListNode]:
    """Join the nodes of any number of sorted lists into one sorted list.

    The original node objects are reused. Equal values follow the order of the
    lists in heads. Return None when there are no nodes. Raise ValueError, with
    every list unchanged, for a bad head, an unsorted list, or a shared node.
    """
    head_list = list(heads)
    _check_separate(head_list)
    # The list index breaks ties, so two ListNode objects are never compared.
    heap = [(head.value, i, head) for i, head in enumerate(head_list) if head is not None]
    heapq.heapify(heap)
    dummy = ListNode(0)
    tail = dummy
    while heap:
        _, i, node = heap[0]
        tail.next = node
        tail = node
        if node.next is not None:
            heapq.heapreplace(heap, (node.next.value, i, node.next))
        else:
            heapq.heappop(heap)
    return dummy.next

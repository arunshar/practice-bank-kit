"""c047: Merge two sorted linked lists, with copy, distinct and array versions."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence


@dataclass(eq=False, repr=False)  # nodes compare by identity, and repr never walks the list
class ListNode:
    """One node of a singly linked list."""

    value: int
    next: Optional[ListNode] = None


def _checked_tail(head: Optional[ListNode]) -> Optional[ListNode]:
    """Return the last node, or raise ValueError if the values ever decrease."""
    if head is None:
        return None
    node = head
    while node.next is not None:
        if node.next.value < node.value:
            raise ValueError("list is not sorted")
        node = node.next
    return node


def _check_sorted(values: Sequence[int], count: int) -> None:
    """Raise ValueError if the first count values ever decrease."""
    for i in range(1, count):
        if values[i] < values[i - 1]:
            raise ValueError("values are not sorted")


def merge_lists(
    first: Optional[ListNode], second: Optional[ListNode]
) -> Optional[ListNode]:
    """Return the head of one sorted list made of all the original nodes.

    On equal values, nodes of first come before nodes of second. Raise ValueError,
    with both inputs unchanged, if a list is unsorted or the lists share a node.
    """
    # Validation is a separate read-only pass, so a bad input is never half merged.
    # Two lists that share any node also share every later node, so their tails match.
    first_tail = _checked_tail(first)
    second_tail = _checked_tail(second)
    if first_tail is not None and first_tail is second_tail:
        raise ValueError("the lists share nodes")

    dummy = ListNode(0)  # a placeholder before the head; it is not part of the result
    tail = dummy
    while first is not None and second is not None:
        if first.value <= second.value:  # <= keeps ties in favor of first
            tail.next = first
            first = first.next
        else:
            tail.next = second
            second = second.next
        tail = tail.next
    # At most one list is left. It is sorted and already linked, so attach it whole.
    tail.next = first if first is not None else second
    return dummy.next


def merge_lists_copy(
    first: Optional[ListNode], second: Optional[ListNode]
) -> Optional[ListNode]:
    """Return the head of a sorted list of new nodes that holds all values of both lists.

    Both inputs stay unchanged. Raise ValueError if a list is unsorted.
    """
    _checked_tail(first)
    _checked_tail(second)
    dummy = ListNode(0)
    tail = dummy
    while first is not None or second is not None:
        if second is None or (first is not None and first.value <= second.value):
            tail.next = ListNode(first.value)
            first = first.next
        else:
            tail.next = ListNode(second.value)
            second = second.next
        tail = tail.next
    return dummy.next


def merge_lists_distinct(
    first: Optional[ListNode], second: Optional[ListNode]
) -> Optional[ListNode]:
    """Return the head of a sorted list of original nodes that holds each value once.

    The kept node for a value is the earliest one, and first comes before second.
    Raise ValueError, with both inputs unchanged, if a list is unsorted or the
    lists share a node.
    """
    head = merge_lists(first, second)
    node = head
    while node is not None and node.next is not None:
        if node.next.value == node.value:
            node.next = node.next.next  # stay here, because a third copy may follow
        else:
            node = node.next
    return head


def merge_arrays(first: Sequence[int], second: Sequence[int]) -> list[int]:
    """Return a new sorted list of all values, and leave both inputs unchanged.

    Raise ValueError if an input is unsorted.
    """
    _check_sorted(first, len(first))
    _check_sorted(second, len(second))
    merged: list[int] = []
    i = j = 0
    while i < len(first) and j < len(second):
        if first[i] <= second[j]:
            merged.append(first[i])
            i += 1
        else:
            merged.append(second[j])
            j += 1
    merged.extend(first[i:])
    merged.extend(second[j:])
    return merged


def merge_into(target: list[int], count: int, extra: Sequence[int]) -> None:
    """Change target so that it holds its first count values and all of extra, sorted.

    The entries of target after the first count are free space. Raise ValueError,
    with target unchanged, if count is negative, if len(target) is not
    count + len(extra), or if either input is unsorted.
    """
    if count < 0:
        raise ValueError("count must not be negative")
    if len(target) != count + len(extra):
        raise ValueError("target must have exactly enough room for extra")
    _check_sorted(target, count)
    _check_sorted(extra, len(extra))

    i = count - 1
    j = len(extra) - 1
    # Fill from the back. The write index is i + j + 1, which is never below i,
    # so no unread value of target is overwritten.
    while j >= 0:
        if i >= 0 and target[i] > extra[j]:
            target[i + j + 1] = target[i]
            i -= 1
        else:
            target[i + j + 1] = extra[j]
            j -= 1
    # When extra is used up, the remaining values of target are already in place.

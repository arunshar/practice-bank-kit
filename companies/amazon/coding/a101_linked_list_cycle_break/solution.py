"""a101: detect and break a linked-list cycle, plus the variants in question.md.

The node functions use two pointers and constant extra memory. They compare nodes with `is`,
because two different nodes may hold equal values.
"""

from __future__ import annotations

from typing import Any, Optional


class ListNode:
    """One node of a singly linked list. `next` is another node, or None at the end."""

    def __init__(self, value: Any = 0, next: Optional[ListNode] = None) -> None:
        self.value = value
        self.next = next


def break_cycle(head: Optional[ListNode]) -> bool:
    """Return True if the list had a cycle, which is now broken in place, else False.

    To break the cycle, set `next` to None on the last node of the cycle, which is the node
    whose `next` leads back to the cycle entry. Change nothing else.
    """
    entry = cycle_entry(head)
    if entry is None:
        return False
    last = entry
    while last.next is not entry:  # one lap, which also handles a node that points to itself
        last = last.next
    last.next = None
    return True


def _meeting_node(head: Optional[ListNode]) -> Optional[ListNode]:
    """Return a node inside the cycle where the two pointers meet, or None without a cycle."""
    slow = fast = head
    while fast is not None and fast.next is not None:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:  # compare after moving, because both pointers start on the head
            return slow
    return None


def has_cycle(head: Optional[ListNode]) -> bool:
    """Return True if following `next` from head never ends, else False. Do not change the list."""
    return _meeting_node(head) is not None


def cycle_entry(head: Optional[ListNode]) -> Optional[ListNode]:
    """Return the first node of the cycle that is reached from head, or None without a cycle.

    Do not change the list.
    """
    meeting = _meeting_node(head)
    if meeting is None:
        return None
    # The head and the meeting node are the same number of steps from the entry,
    # up to whole laps of the cycle, so equal steps bring both pointers to the entry.
    walker = head
    while walker is not meeting:
        walker = walker.next
        meeting = meeting.next
    return walker


def cycle_length(head: Optional[ListNode]) -> int:
    """Return the number of nodes in the cycle, or 0 without a cycle. Do not change the list."""
    start = _meeting_node(head)
    if start is None:
        return 0
    length = 1
    node = start.next
    while node is not start:
        node = node.next
        length += 1
    return length


def _check_slot(slot: Any, size: int, name: str) -> None:
    """Raise ValueError unless slot is None or an integer from 0 to size - 1."""
    if slot is None:
        return
    # bool is a subclass of int, and a negative index would silently read from the end.
    if not isinstance(slot, int) or isinstance(slot, bool) or not 0 <= slot < size:
        raise ValueError(f"{name} must be None or a slot of the {size}-slot list, got {slot!r}")


def break_cycle_in_links(links: list[Optional[int]], head: Optional[int]) -> bool:
    """Return True if a cycle was reached from slot head and is now broken in place, else False.

    links[i] is the slot that follows slot i, or None at the end. The break sets links[last]
    to None, where last is the last slot of the cycle. Without a cycle, nothing changes.
    A head of None means an empty list. Raise ValueError, and change nothing, if head or
    any entry of links is neither None nor a valid slot.
    """
    _check_slot(head, len(links), "head")
    for i, target in enumerate(links):
        _check_slot(target, len(links), f"links[{i}]")

    slow = fast = head
    # Slot 0 is falsy, so every test here is against None.
    while fast is not None and links[fast] is not None:
        slow = links[slow]
        fast = links[links[fast]]
        if slow == fast:
            break
    else:
        return False

    entry = head
    while entry != slow:
        entry = links[entry]
        slow = links[slow]
    last = entry
    while links[last] != entry:
        last = links[last]
    links[last] = None
    return True

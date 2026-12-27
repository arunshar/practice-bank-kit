"""h018: Intersection of two linked lists that may have cycles."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Optional, Union

Item = Union[int, str]


# eq=False keeps comparison by identity. repr=False avoids a recursive repr,
# which would fail on a long list or on a cycle.
@dataclass(eq=False, repr=False)
class ListNode:
    """One node of a singly linked list. Nodes compare by identity."""

    value: int
    next: Optional[ListNode] = None


def _check_head(head: object) -> None:
    """Reject a head that is neither a ListNode nor None."""
    if head is not None and not isinstance(head, ListNode):
        raise ValueError(
            f"a head must be a ListNode or None, got {type(head).__name__}"
        )


def _node_on_cycle(head: Optional[ListNode]) -> Optional[ListNode]:
    """Return some node on the list's cycle, or None without a cycle."""
    slow = fast = head
    while fast is not None and fast.next is not None:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            return slow
    return None


def _cycle_entry(head: Optional[ListNode]) -> Optional[ListNode]:
    """Return the first node of the list's cycle, or None without a cycle."""
    inside = _node_on_cycle(head)
    if inside is None:
        return None
    # The head and the meeting node are the same distance from the entry,
    # up to whole laps of the cycle.
    node = head
    while node is not inside:
        node = node.next
        inside = inside.next
    return node


def _on_cycle(target: ListNode, start: ListNode) -> bool:
    """Return True when target lies on the cycle that contains start."""
    node = start
    while True:
        if node is target:
            return True
        node = node.next
        if node is start:
            return False


def _last_node(head: ListNode) -> ListNode:
    """Return the last node of a list that has no cycle."""
    while head.next is not None:
        head = head.next
    return head


def lists_intersect(
    head_a: Optional[ListNode], head_b: Optional[ListNode]
) -> bool:
    """Return True when at least one node belongs to both lists.

    Either list may contain a cycle. Raise ValueError for a head that is
    neither a ListNode nor None.
    """
    _check_head(head_a)
    _check_head(head_b)
    if head_a is None or head_b is None:
        return False
    inside_a = _node_on_cycle(head_a)
    inside_b = _node_on_cycle(head_b)
    if inside_a is None and inside_b is None:
        # Everything after a shared node is shared, including the last node.
        return _last_node(head_a) is _last_node(head_b)
    if inside_a is None or inside_b is None:
        # A shared node would give both lists the same ending.
        return False
    return _on_cycle(inside_a, inside_b)


def _meet(
    head_a: Optional[ListNode],
    head_b: Optional[ListNode],
    stop: Optional[ListNode],
) -> Optional[ListNode]:
    """Return the first common position of two paths that both reach stop.

    Each pointer walks its own path, visits stop, and then walks the other
    path. Both therefore need the same number of steps to reach the first
    common position. That position is stop itself when nothing earlier is
    shared.
    """
    p, q = head_a, head_b
    while p is not q:
        p = head_b if p is stop else p.next
        q = head_a if q is stop else q.next
    return p


def first_shared_node(
    head_a: Optional[ListNode], head_b: Optional[ListNode]
) -> Optional[ListNode]:
    """Return the first node of list A that head_b can also reach, or None.

    Either list may contain a cycle. Raise ValueError for a head that is
    neither a ListNode nor None.
    """
    _check_head(head_a)
    _check_head(head_b)
    entry_a = _cycle_entry(head_a)
    entry_b = _cycle_entry(head_b)
    if entry_a is entry_b:
        # Both paths end at the same place: None, or one common cycle entry.
        return _meet(head_a, head_b, entry_a)
    if entry_a is None or entry_b is None:
        # A shared node would give both lists the same ending.
        return None
    # The entries differ, so the parts before the cycles share nothing.
    return entry_a if _on_cycle(entry_b, entry_a) else None


def streams_share_item(
    stream_a: Iterator[Item], stream_b: Iterator[Item], limit: int
) -> bool:
    """Return True when the first limit items of both streams share an item.

    A stream may end early or never end. Never take more than limit items
    from a stream. Raise ValueError unless limit is an integer >= 0.
    """
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be an integer that is zero or more")
    streams = (iter(stream_a), iter(stream_b))
    seen: tuple[set[Item], set[Item]] = (set(), set())
    # Taking turns finds an early match without reading one stream to its limit.
    for _ in range(limit):
        took_item = False
        for side in (0, 1):
            for item in streams[side]:
                took_item = True
                if item in seen[1 - side]:
                    return True
                seen[side].add(item)
                break  # Take one item per turn.
        if not took_item:
            break  # Both streams have ended.
    return False

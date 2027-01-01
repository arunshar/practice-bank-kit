"""p125: First shared node of two linked lists."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Optional


# eq=False keeps comparison by identity. repr=False avoids a recursive repr,
# which would fail on a long list.
@dataclass(eq=False, repr=False)
class Node:
    """One node of a singly linked list. Nodes compare by identity."""

    value: int
    next: Optional[Node] = None


def _check_head(head: object) -> None:
    """Reject a head that is neither a Node nor None."""
    if head is not None and not isinstance(head, Node):
        raise ValueError(f"a head must be a Node or None, got {type(head).__name__}")


def _meet(
    head_a: Optional[Node], head_b: Optional[Node], stop: Optional[Node]
) -> Optional[Node]:
    """Return the first common position of two paths that both end at stop.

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
    head_a: Optional[Node], head_b: Optional[Node]
) -> Optional[Node]:
    """Return the first node object that both acyclic lists contain, or None.

    Raise ValueError for a head that is neither a Node nor None.
    """
    _check_head(head_a)
    _check_head(head_b)
    return _meet(head_a, head_b, None)


def _check_skip(values: list[int], skip: object) -> None:
    """Reject a skip count that the list cannot have."""
    if isinstance(skip, bool) or not isinstance(skip, int):
        raise ValueError("a skip count must be an integer")
    if not -1 <= skip <= len(values):
        raise ValueError(f"a skip count must be -1 or from 0 to {len(values)}")


def _prepend(values: list[int], tail: Optional[Node]) -> Optional[Node]:
    """Return the head of a chain of new nodes that leads into tail."""
    for value in reversed(values):
        tail = Node(value, tail)
    return tail


def build_lists(
    list_a: Iterable[int], list_b: Iterable[int], skip_a: int, skip_b: int
) -> tuple[Optional[Node], Optional[Node]]:
    """Return the two heads that one test case describes.

    After skip_a nodes of A and skip_b nodes of B, both lists continue with
    the same node objects. Two skip counts of -1 mean separate lists. Raise
    ValueError for a skip count that is not allowed, for exactly one skip
    count of -1, or when the values after the skips differ.
    """
    a, b = list(list_a), list(list_b)
    _check_skip(a, skip_a)
    _check_skip(b, skip_b)
    if (skip_a == -1) != (skip_b == -1):
        raise ValueError("either both skip counts are -1 or neither is")
    if skip_a == -1:
        return _prepend(a, None), _prepend(b, None)
    if a[skip_a:] != b[skip_b:]:
        raise ValueError("the values after the skips must be the same")
    tail = _prepend(a[skip_a:], None)
    return _prepend(a[:skip_a], tail), _prepend(b[:skip_b], tail)


def intersection_value(
    list_a: Iterable[int], list_b: Iterable[int], skip_a: int, skip_b: int
) -> Optional[int]:
    """Return the value of the first shared node of one test case, or None.

    Raise ValueError for the same input as build_lists.
    """
    node = first_shared_node(*build_lists(list_a, list_b, skip_a, skip_b))
    return None if node is None else node.value


def _cycle_entry(head: Optional[Node]) -> Optional[Node]:
    """Return the first node of the list's cycle, or None without a cycle."""
    slow = fast = head
    while fast is not None and fast.next is not None:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            # The head and the meeting point are now the same distance from
            # the entry, up to whole laps of the cycle.
            slow = head
            while slow is not fast:
                slow = slow.next
                fast = fast.next
            return slow
    return None


def _on_cycle(target: Node, entry: Node) -> bool:
    """Return True when target lies on the cycle that contains entry."""
    node = entry
    while True:
        if node is target:
            return True
        node = node.next
        if node is entry:
            return False


def first_shared_node_maybe_cyclic(
    head_a: Optional[Node], head_b: Optional[Node]
) -> Optional[Node]:
    """Return the first node of list A that head_b can also reach, or None.

    Either list may contain a cycle. Raise ValueError for a head that is
    neither a Node nor None.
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


def first_node_shared_by_all(heads: Iterable[Optional[Node]]) -> Optional[Node]:
    """Return the first node that every acyclic list contains, or None.

    Raise ValueError when there are no heads, or when a head is neither a
    Node nor None.
    """
    all_heads = list(heads)
    if not all_heads:
        raise ValueError("at least one head is required")
    for head in all_heads:
        _check_head(head)
    shared = all_heads[0]
    for head in all_heads[1:]:
        if shared is None:
            break
        shared = _meet(shared, head, None)
    return shared

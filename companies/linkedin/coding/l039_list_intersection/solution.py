"""l039: Intersection node of two linked lists."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Optional

MIN_VALUE = -10_000
MAX_VALUE = 10_000
MAX_NODES = 30_000

_BLANKS = " \t\r"
_DIGITS = frozenset("0123456789")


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


def _parse_line(line: str) -> list[int]:
    """Return the integers on one comma-separated line."""
    line = line.strip(_BLANKS)
    if not line:
        return []
    values = []
    for item in line.split(","):
        item = item.strip(_BLANKS)
        digits = item[1:] if item.startswith("-") else item
        # str.isdigit would also accept non-ASCII digits.
        if not digits or not _DIGITS.issuperset(digits):
            raise ValueError(f"not an integer: {item!r}")
        value = int(item)
        if not MIN_VALUE <= value <= MAX_VALUE:
            raise ValueError(f"value out of range: {value}")
        values.append(value)
    return values


def _prepend(values: list[int], tail: Optional[Node]) -> Optional[Node]:
    """Return the head of a chain of new nodes that leads into tail."""
    for value in reversed(values):
        tail = Node(value, tail)
    return tail


def intersection_value_text(text: str) -> int:
    """Return the value of the first shared node, or -1 when there is none.

    The three lines of text hold the values only in A, the values only in B,
    and the shared values. Raise ValueError for malformed text.
    """
    lines = text.split("\n")
    if any(line.strip(_BLANKS) for line in lines[3:]):
        raise ValueError("expected at most three lines")
    lines = (lines + ["", ""])[:3]
    only_a, only_b, shared = (_parse_line(line) for line in lines)
    if len(only_a) + len(only_b) + len(shared) > MAX_NODES:
        raise ValueError(f"more than {MAX_NODES} nodes")
    tail = _prepend(shared, None)
    node = first_shared_node(_prepend(only_a, tail), _prepend(only_b, tail))
    return -1 if node is None else node.value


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

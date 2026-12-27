"""l044: Move the nth node of a linked list to the front."""
from __future__ import annotations

import json
from typing import Any, Optional


class ListNode:
    """A singly linked list node with a value and a reference to the next node."""

    def __init__(self, value: int, next: Optional["ListNode"] = None) -> None:
        self.value = value
        self.next = next


# ---------------------------------------------------------------- private helpers


def _is_int(value: Any) -> bool:
    """bool is a subclass of int in Python, so it is excluded by name."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_position(n: Any) -> None:
    if not _is_int(n) or n < 1:
        raise ValueError(f"position must be an integer of at least 1, got {n!r}")


def _move_after_to_front(head: ListNode, before: ListNode) -> ListNode:
    """Move the node that follows `before` to the front. That node must exist."""
    target = before.next
    before.next = target.next  # Close the gap first, while target.next is still intact.
    target.next = head
    return target


# ---------------------------------------------------------------- base problem


def move_nth_to_front(head: Optional[ListNode], n: int) -> ListNode:
    """Make the node at 1-based position n the first node and return the new head.

    The other nodes keep their order, and the original node objects are reused.
    Raise ValueError, with the list unchanged, when the list has no position n.
    """
    _check_position(n)
    if head is None:
        raise ValueError("an empty list has no positions")
    if n == 1:
        return head

    # Stop at position n - 1, because that node's link must change.
    before = head
    for _ in range(n - 2):
        if before.next is None:
            break
        before = before.next
    if before.next is None:
        raise ValueError(f"position {n} is beyond the end of the list")
    return _move_after_to_front(head, before)


# ---------------------------------------------------------------- variants


def move_nth_from_end_to_front(head: Optional[ListNode], n: int) -> ListNode:
    """Make the nth node from the end the first node and return the new head.

    Position 1 is the last node. The other nodes keep their order, and the original
    node objects are reused. Raise ValueError, with the list unchanged, when the list
    has no such position.
    """
    _check_position(n)
    lead = head
    for _ in range(n):
        if lead is None:
            raise ValueError(f"position {n} from the end is beyond the start of the list")
        lead = lead.next
    if lead is None:
        return head  # The list has exactly n nodes, so the target is the head.

    # `lead` is n nodes past `before`. When `lead` is the last node, the node after
    # `before` is the nth node from the end.
    before = head
    while lead.next is not None:
        lead = lead.next
        before = before.next
    return _move_after_to_front(head, before)


def move_from_json(text: str) -> str:
    """Return the final list as JSON array text for a JSON object with values and n.

    Raise ValueError when the text does not hold a non-empty integer array `values`
    and a valid 1-based integer position `n`.
    """
    try:
        data = json.loads(text)  # JSONDecodeError is already a ValueError.
    except RecursionError:
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(data, dict) or "values" not in data or "n" not in data:
        raise ValueError("expected a JSON object with the keys values and n")
    values = data["values"]
    if not isinstance(values, list) or not values or not all(map(_is_int, values)):
        raise ValueError("values must be a non-empty array of integers")

    head: Optional[ListNode] = None
    for value in reversed(values):
        head = ListNode(value, head)

    node: Optional[ListNode] = move_nth_to_front(head, data["n"])
    result = []
    while node is not None:
        result.append(node.value)
        node = node.next
    return json.dumps(result)

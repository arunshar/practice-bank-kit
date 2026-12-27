"""Deep copies of linked lists whose nodes also hold a random pointer."""

from __future__ import annotations

from typing import Any, Optional, Sequence

Pair = tuple[Any, Optional[int]]


class Node:
    """A list node with a value, a next pointer and a random pointer."""

    __slots__ = ("val", "next", "random")

    def __init__(
        self,
        val: Any,
        next: Optional[Node] = None,
        random: Optional[Node] = None,
    ) -> None:
        """Store the value and the two pointers."""
        self.val = val
        self.next = next
        self.random = random


def copy_random_list(head: Optional[Node]) -> Optional[Node]:
    """Return the head of a deep copy of the list, or None for an empty list.

    The input is never changed. Raise ValueError if the next pointers form a
    loop, or if a random pointer leads to a node outside the list.
    """
    # Pass 1: make one bare copy per node. Node has no __eq__, so the
    # dictionary compares keys by identity and repeated values are safe.
    copy_of: dict[Node, Node] = {}
    node = head
    while node is not None:
        if node in copy_of:
            raise ValueError("the next pointers form a loop")
        copy_of[node] = Node(node.val)
        node = node.next

    # Pass 2: every copy exists now, so both pointers can be translated.
    for original, clone in copy_of.items():
        if original.next is not None:
            clone.next = copy_of[original.next]
        if original.random is not None:
            if original.random not in copy_of:
                raise ValueError("a random pointer leaves the list")
            clone.random = copy_of[original.random]

    return None if head is None else copy_of[head]


def _next_has_loop(head: Optional[Node]) -> bool:
    """Detect a loop in the next pointers with a slow and a fast walker."""
    slow = fast = head
    while fast is not None and fast.next is not None:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            return True
    return False


def copy_random_list_low_memory(head: Optional[Node]) -> Optional[Node]:
    """Return the head of a deep copy, or None for an empty list.

    Apart from the new nodes, use only a fixed number of extra variables. The
    input may change during the call, but it is restored before the return.
    Raise ValueError, with the input unchanged, if the next pointers form a
    loop. The caller guarantees that every random target is in the list.
    """
    if head is None:
        return None
    if _next_has_loop(head):  # checked before anything is modified
        raise ValueError("the next pointers form a loop")

    # Pass 1: A -> B becomes A -> A' -> B -> B'.
    node: Optional[Node] = head
    while node is not None:
        node.next = Node(node.val, node.next)
        node = node.next.next

    # Pass 2: the copy of any original x is x.next.
    node = head
    while node is not None:
        clone = node.next
        if node.random is not None:
            clone.random = node.random.next
        node = clone.next

    # Pass 3: separate the two lists. This must wait until pass 2 is done,
    # because a random pointer can lead backward.
    new_head = head.next
    node = head
    while node is not None:
        clone = node.next
        node.next = clone.next
        if clone.next is not None:
            clone.next = clone.next.next
        node = node.next
    return new_head


def copy_reachable(start: Optional[Node]) -> Optional[Node]:
    """Return a copy of start and of every node reachable from it.

    Nodes are reached through next and random pointers. Loops are allowed, and
    a random pointer may lead outside the next chain. Return None for None.
    The input is never changed.
    """
    if start is None:
        return None
    copy_of: dict[Node, Node] = {start: Node(start.val)}
    pending = [start]  # an explicit stack, so depth is not limited
    while pending:
        node = pending.pop()
        clone = copy_of[node]
        for target in (node.next, node.random):
            if target is not None and target not in copy_of:
                copy_of[target] = Node(target.val)
                pending.append(target)
        clone.next = None if node.next is None else copy_of[node.next]
        clone.random = None if node.random is None else copy_of[node.random]
    return copy_of[start]


def to_pairs(head: Optional[Node]) -> list[Pair]:
    """Return one (value, position of the random target) pair per node.

    Positions start at 0, and None stands for a missing random pointer. Raise
    ValueError if the next pointers form a loop, or if a random pointer leads
    to a node outside the list.
    """
    position: dict[Node, int] = {}
    node = head
    while node is not None:
        if node in position:
            raise ValueError("the next pointers form a loop")
        position[node] = len(position)
        node = node.next

    pairs: list[Pair] = []
    for node in position:
        if node.random is None:
            pairs.append((node.val, None))
        elif node.random in position:
            pairs.append((node.val, position[node.random]))
        else:
            raise ValueError("a random pointer leaves the list")
    return pairs


def from_pairs(pairs: Sequence[Pair]) -> Optional[Node]:
    """Return the head of the list that the pairs describe, or None if empty.

    Each pair is (value, position of the random target or None). Raise
    ValueError if a position is not None and not an integer from 0 to
    len(pairs) - 1. True and False do not count as integers here.
    """
    nodes = [Node(value) for value, _ in pairs]
    for i, (_, target) in enumerate(pairs):
        if i + 1 < len(nodes):
            nodes[i].next = nodes[i + 1]
        if target is None:
            continue
        # A negative index would silently count from the end of the list.
        if type(target) is not int or not 0 <= target < len(nodes):
            raise ValueError(f"bad random position {target!r} at node {i}")
        nodes[i].random = nodes[target]
    return nodes[0] if nodes else None

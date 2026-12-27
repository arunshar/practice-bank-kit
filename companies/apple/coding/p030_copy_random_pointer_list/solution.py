"""p030: Deep copy a linked list with random pointers."""

from __future__ import annotations

import re
from typing import Callable, Optional

_INTEGER = re.compile(r"-?[0-9]+")  # ASCII digits only


class Node:
    """A list node with a value, a next link and a random link."""

    def __init__(
        self,
        val: int,
        next: Optional["Node"] = None,
        random: Optional["Node"] = None,
    ) -> None:
        self.val = val
        self.next = next
        self.random = random


def copy_list(head: Optional[Node]) -> Optional[Node]:
    """Return the head of a deep copy of the list, or None for an empty list.

    Every returned node is new, and the original list is unchanged.
    Raise ValueError when the next links form a cycle, or when a random link
    leads to a node outside the list.
    """
    # Node defines no __eq__, so the dict compares nodes by identity.
    copy_of: dict[Node, Node] = {}

    # Pass 1: create one copy per node, with no links yet.
    node = head
    while node is not None:
        if node in copy_of:
            raise ValueError("the next links form a cycle")
        copy_of[node] = Node(node.val)
        node = node.next

    # Pass 2: every possible target now has a copy, so wire both links.
    for original, copy in copy_of.items():
        if original.next is not None:
            copy.next = copy_of[original.next]
        if original.random is not None:
            if original.random not in copy_of:
                raise ValueError("a random link leaves the list")
            copy.random = copy_of[original.random]

    return None if head is None else copy_of[head]


def copy_list_small_memory(head: Optional[Node]) -> Optional[Node]:
    """Return the head of a deep copy, or None for an empty list.

    Apart from the returned nodes, the extra memory does not grow with the
    list. The original list may change during the call, and it is exactly as
    before when the call returns. The next links must end at None, and every
    random link must be None or lead to a node of the list.
    """
    if head is None:
        return None

    # Pass 1: put each copy right after its original: A, A', B, B', ...
    node: Optional[Node] = head
    while node is not None:
        copy = Node(node.val, node.next)
        node.next = copy
        node = copy.next

    # Pass 2: the copy of any original x is x.next, so random links are easy.
    # All of them must be set before pass 3 breaks that rule.
    node = head
    while node is not None:
        copy = node.next
        if node.random is not None:
            copy.random = node.random.next
        node = copy.next

    # Pass 3: separate the two lists.
    copy_head = head.next
    node = head
    while node is not None:
        copy = node.next
        following = copy.next  # the next original, or None at the end
        node.next = following  # restores the original, last node included
        copy.next = None if following is None else following.next
        node = following

    return copy_head


def copy_list_read_only(head: Optional[Node]) -> Optional[Node]:
    """Return the head of a deep copy, or None for an empty list.

    The original nodes are never written to, not even for a moment. Apart from
    the returned nodes, the extra memory does not grow with the list.
    Raise ValueError when a random link leads to a node outside the list.
    The next links must end at None.
    """
    # Copy the chain of next links first. The dummy node avoids a head case.
    dummy = Node(0)
    tail = dummy
    node = head
    while node is not None:
        tail.next = Node(node.val)
        tail = tail.next
        node = node.next

    # For each random link, walk both lists in step until the target appears.
    node, copy = head, dummy.next
    while node is not None:
        if node.random is not None:
            target, target_copy = head, dummy.next
            while target is not None and target is not node.random:
                target, target_copy = target.next, target_copy.next
            if target is None:
                raise ValueError("a random link leaves the list")
            copy.random = target_copy
        node, copy = node.next, copy.next

    return dummy.next


def copy_any_shape(head: Optional[Node]) -> Optional[Node]:
    """Return a deep copy of every node reachable from head by either link.

    The next links may form a cycle, and a random link may lead to a node that
    no next link reaches. Return the copy of head, or None when head is None.
    The original nodes are unchanged.
    """
    if head is None:
        return None
    copy_of: dict[Node, Node] = {head: Node(head.val)}
    pending = [head]  # nodes that have a copy whose links are not set yet
    while pending:
        node = pending.pop()
        for target in (node.next, node.random):
            if target is not None and target not in copy_of:
                copy_of[target] = Node(target.val)
                pending.append(target)
        copy = copy_of[node]
        copy.next = None if node.next is None else copy_of[node.next]
        copy.random = None if node.random is None else copy_of[node.random]
    return copy_of[head]


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def build_list(values: list[int], random_indices: list[int]) -> Optional[Node]:
    """Return the head of the list that the two arrays describe.

    random_indices[i] is the 0-based position that node i's random link leads
    to, or -1 for None. Return None for two empty arrays. Raise ValueError when
    the lengths differ, an entry is not an integer, or an index is outside
    -1 to len(values) - 1.
    """
    if len(values) != len(random_indices):
        raise ValueError("values and random_indices must have equal lengths")
    if not all(_is_int(value) for value in values):
        raise ValueError("every value must be an integer")
    size = len(values)
    # Check before indexing, because -2 would read from the end of the list.
    if not all(_is_int(i) and -1 <= i < size for i in random_indices):
        raise ValueError("every random index must be from -1 to n - 1")

    nodes = [Node(value) for value in values]
    for position, index in enumerate(random_indices):
        if position + 1 < size:
            nodes[position].next = nodes[position + 1]
        if index != -1:
            nodes[position].random = nodes[index]
    return nodes[0] if nodes else None


def describe_list(head: Optional[Node]) -> tuple[list[int], list[int]]:
    """Return (values, random_indices) for the list, in next order.

    An index is the 0-based position of the random target, or -1 for None.
    Raise ValueError when the next links form a cycle, or when a random link
    leads to a node outside the list.
    """
    position: dict[Node, int] = {}
    node = head
    while node is not None:
        if node in position:
            raise ValueError("the next links form a cycle")
        position[node] = len(position)
        node = node.next

    indices: list[int] = []
    for node in position:
        if node.random is None:
            indices.append(-1)
        elif node.random in position:
            indices.append(position[node.random])
        else:
            raise ValueError("a random link leaves the list")
    return [node.val for node in position], indices


def run_text(
    text: str,
    copier: Callable[[Optional[Node]], Optional[Node]] = copy_list,
) -> str:
    """Read a list from text, copy it with copier, and return the copy as text.

    The input holds n, then n values, then n random indices, all separated by
    whitespace. The result has two lines: the values, then the random indices,
    each joined by single spaces. Both lines are empty when n is 0.
    Raise ValueError when the input does not have this form.
    """
    tokens = text.split()
    if not tokens or not all(_INTEGER.fullmatch(token) for token in tokens):
        raise ValueError("the input must be a non-empty series of integers")
    numbers = [int(token) for token in tokens]
    size = numbers[0]
    if size < 0 or len(numbers) != 1 + 2 * size:
        raise ValueError("the input must hold n, n values and n indices")
    head = build_list(numbers[1 : 1 + size], numbers[1 + size :])
    values, indices = describe_list(copier(head))
    return " ".join(map(str, values)) + "\n" + " ".join(map(str, indices))

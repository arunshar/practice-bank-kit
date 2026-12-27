"""f026: Deep copy a linked list with random pointers."""

from __future__ import annotations

from typing import Callable, Optional, Sequence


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


def build_list(nodes: Sequence[Sequence[int]]) -> Optional[Node]:
    """Return the head of the list that the array form describes.

    nodes[i] is [val, random_index]. The index is the 0-based position that
    node i's random link leads to, or -1 for None. Return None for an empty
    array. Raise ValueError when an entry does not hold exactly two integers,
    or when an index is outside -1 to len(nodes) - 1.
    """
    size = len(nodes)
    for entry in nodes:
        if len(entry) != 2 or not all(_is_int(number) for number in entry):
            raise ValueError("every entry must be [val, random_index]")
        # Check before indexing, because -2 would read from the end of a list.
        if not -1 <= entry[1] < size:
            raise ValueError("every random index must be from -1 to n - 1")

    made = [Node(val) for val, _ in nodes]
    for position, (_, index) in enumerate(nodes):
        if position + 1 < size:
            made[position].next = made[position + 1]
        if index != -1:
            made[position].random = made[index]
    return made[0] if made else None


def describe_list(head: Optional[Node]) -> list[list[int]]:
    """Return the array form [[val, random_index], ...] in next order.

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

    described: list[list[int]] = []
    for node in position:
        if node.random is None:
            described.append([node.val, -1])
        elif node.random in position:
            described.append([node.val, position[node.random]])
        else:
            raise ValueError("a random link leaves the list")
    return described


def copy_array(
    nodes: Sequence[Sequence[int]],
    copier: Callable[[Optional[Node]], Optional[Node]] = copy_list,
) -> list[list[int]]:
    """Build the list that nodes describes, copy it with copier, and return
    the array form of the copy. Raise ValueError when nodes is malformed."""
    return describe_list(copier(build_list(nodes)))

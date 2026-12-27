"""s032: Deep copy of a doubly linked list with special pointers."""

from __future__ import annotations

from typing import Any, Iterator, Optional


class Node:
    """A node with a value and the links left, right and special."""

    # Fixing the four fields makes Python reject any extra one.
    __slots__ = ("value", "left", "right", "special")

    def __init__(
        self,
        value: Any,
        left: Optional["Node"] = None,
        right: Optional["Node"] = None,
        special: Optional["Node"] = None,
    ) -> None:
        self.value = value
        self.left = left
        self.right = right
        self.special = special


class LinkedList:
    """A doubly linked list with head and tail, both None when it is empty."""

    def __init__(self) -> None:
        self.head: Optional[Node] = None
        self.tail: Optional[Node] = None

    def append(self, value: Any) -> Node:
        """Add a node with this value at the back and return the node.

        The special link of the new node is None.
        """
        node = Node(value, left=self.tail)
        if self.tail is None:
            self.head = node
        else:
            self.tail.right = node
        self.tail = node
        return node

    def __iter__(self) -> Iterator[Node]:
        """Yield the nodes from front to back."""
        node = self.head
        while node is not None:
            yield node
            node = node.right


def _checked_nodes(linked: LinkedList) -> Iterator[Node]:
    """Yield the nodes, and raise ValueError at the first broken link.

    A cycle cannot loop forever. The first node seen twice would need two
    different left neighbours, so the left check fails there.
    """
    previous: Optional[Node] = None
    for node in linked:
        if node.left is not previous:
            raise ValueError("a left link does not match the right links")
        yield node
        previous = node
    if linked.tail is not previous:
        raise ValueError("tail is not the last node")


def clone_list(source: LinkedList) -> LinkedList:
    """Return a deep copy of source as a new LinkedList.

    Every link in the copy leads to a node of the copy or is None. The source
    is never written to. Raise ValueError when the left, right or tail links
    are inconsistent, or when a special link leads outside the list.
    """
    copy = LinkedList()
    # Node defines no __eq__, so the dict compares nodes by identity.
    copy_of: dict[Node, Node] = {}

    # Pass 1: append sets left and right, and it only ever sees new nodes.
    for node in _checked_nodes(source):
        copy_of[node] = copy.append(node.value)

    # Pass 2: every possible special target now has a copy.
    for node, twin in copy_of.items():
        if node.special is not None:
            if node.special not in copy_of:
                raise ValueError("a special link leaves the list")
            twin.special = copy_of[node.special]
    return copy


def clone_list_small_memory(source: LinkedList) -> LinkedList:
    """Return a deep copy of source as a new LinkedList.

    Apart from the returned list, the extra memory does not grow with the
    number of nodes. The source may change during the call, and it is exactly
    as before when the call returns or raises. Raise ValueError when the left,
    right or tail links are inconsistent. Every special link must be None or
    lead to a node of the list, and this is not checked.
    """
    # Check everything before the first write, because the repair below relies
    # on each left link being the previous node.
    for _ in _checked_nodes(source):
        pass

    copy = LinkedList()
    try:
        # Pass 1: borrow each left link to remember the node's copy.
        for node in source:
            node.left = copy.append(node.value)
        # Pass 2: the copy of any original x is x.left until the repair.
        for node in source:
            if node.special is not None:
                node.left.special = node.special.left
    finally:
        # Pass 3: the right links never changed, so they give every left link.
        previous: Optional[Node] = None
        for node in source:
            node.left = previous
            previous = node
    return copy


def is_independent(original: LinkedList, copy: LinkedList) -> bool:
    """Return True when no node of original can be reached from copy.

    Start at the head and the tail of copy, and follow left, right and
    special. Two empty lists are independent.
    """
    originals = set(original)
    pending = [node for node in (copy.head, copy.tail) if node is not None]
    seen = set(pending)
    while pending:
        node = pending.pop()
        if node in originals:
            return False
        for target in (node.left, node.right, node.special):
            if target is not None and target not in seen:
                seen.add(target)
                pending.append(target)
    return True


def build_list(values: list[Any], special_indices: list[int]) -> LinkedList:
    """Return the LinkedList that the two arrays describe.

    special_indices[i] is the 0-based position that node i's special link
    leads to, or -1 for None. Raise ValueError when the lengths differ, an
    index is not an integer, or an index is outside -1 to len(values) - 1.
    """
    if len(values) != len(special_indices):
        raise ValueError("values and special_indices must have equal lengths")
    for index in special_indices:
        # Check before indexing, because -2 would read from the end.
        if not isinstance(index, int) or isinstance(index, bool):
            raise ValueError("every special index must be an integer")
        if not -1 <= index < len(values):
            raise ValueError("every special index must be from -1 to n - 1")

    linked = LinkedList()
    nodes = [linked.append(value) for value in values]
    for node, index in zip(nodes, special_indices):
        if index != -1:
            node.special = nodes[index]
    return linked


def describe_list(linked: LinkedList) -> tuple[list[Any], list[int]]:
    """Return (values, special_indices) for the list, from front to back.

    An index is the 0-based position of the special target, or -1 for None.
    Raise ValueError when the left, right or tail links are inconsistent, or
    when a special link leads outside the list.
    """
    position = {node: i for i, node in enumerate(_checked_nodes(linked))}
    indices: list[int] = []
    for node in position:
        if node.special is None:
            indices.append(-1)
        elif node.special in position:
            indices.append(position[node.special])
        else:
            raise ValueError("a special link leaves the list")
    return [node.value for node in position], indices

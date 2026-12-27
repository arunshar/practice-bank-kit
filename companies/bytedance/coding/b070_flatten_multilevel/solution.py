"""b070: Flatten a multilevel doubly linked list and skip empty nodes.

Every `flatten` function relinks the caller's nodes and creates no node, so it consumes the
input. All of them take O(n) time. `flatten`, the keep-all and drop-subtree variants and
version d use O(1) extra space. Version b keeps a stack and version c uses recursion.
`iter_values`, `check_multilevel` and `checked_values` only read the input.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any


class Node:
    """One node of a multilevel doubly linked list.

    `val` is None when the node is empty. `child` points to the head of a nested list.
    This is a plain class on purpose. A dataclass would generate __eq__ and __repr__ methods
    that follow the links and can hit the recursion limit on a long list.
    """

    __slots__ = ("val", "prev", "next", "child")

    def __init__(self, val: Any = None) -> None:
        self.val = val
        self.prev: Node | None = None
        self.next: Node | None = None
        self.child: Node | None = None

    def __repr__(self) -> str:
        return f"Node({self.val!r})"


def is_none(val: Any) -> bool:
    """The default test for an empty value. Zero, False and "" count as real values."""
    return val is None


# ---------------------------------------------------------------- base problem


def flatten(head: Node | None, is_empty: Callable[[Any], bool] = is_none) -> Node | None:
    """Return the head of the flat list with every empty node left out, reusing the given nodes.

    An empty node is dropped, but its child list stays in the node's place.
    The result is None when no node has a value.
    Raise ValueError when `head` is not the first node of its level.
    """
    return _flatten(head, is_empty, keep_children_of_empty=True)


# ---------------------------------------------------------------- variants


def flatten_keep_all(head: Node | None) -> Node | None:
    """Variant 1: Return the head of the flat list in which every node stays."""
    return _flatten(head, lambda val: False, keep_children_of_empty=True)


def flatten_drop_subtrees(
    head: Node | None, is_empty: Callable[[Any], bool] = is_none
) -> Node | None:
    """Variant 2: Return the head of the flat list when an empty node also removes its child list.

    The dropped node keeps its `child` pointer, so the removed list stays in one piece.
    """
    return _flatten(head, is_empty, keep_children_of_empty=False)


def iter_values(
    head: Node | None, is_empty: Callable[[Any], bool] = is_none
) -> Iterator[Any]:
    """Variant 3: Return an iterator over the kept values and leave the input unchanged.

    The stack holds the places to return to, at most one per open level.
    Because this is a generator, a bad head raises ValueError at the first step.
    """
    _require_first_node(head)
    return_points: list[Node] = []
    current = head
    while current is not None:
        if not is_empty(current.val):
            yield current.val
        if current.child is not None:
            if current.next is not None:
                return_points.append(current.next)
            current = current.child
        elif current.next is not None:
            current = current.next
        else:
            current = return_points.pop() if return_points else None


def flatten_version_b(
    head: Node | None, is_empty: Callable[[Any], bool] = is_none
) -> Node | None:
    """Variant 4: Return the same list as flatten, written a second way.

    The stack holds the places to return to, at most one per open level.
    """
    _require_first_node(head)
    new_head: Node | None = None
    tail: Node | None = None
    return_points: list[Node] = []
    current = head

    while current is not None:
        following, child = current.next, current.child
        current.prev = current.next = current.child = None
        if not is_empty(current.val):
            if tail is None:
                new_head = current
            else:
                tail.next, current.prev = current, tail
            tail = current
        if child is not None:
            if following is not None:
                return_points.append(following)
            current = child
        elif following is not None:
            current = following
        else:
            current = return_points.pop() if return_points else None

    return new_head


def flatten_version_c(
    head: Node | None, is_empty: Callable[[Any], bool] = is_none
) -> Node | None:
    """Variant 5: Return the same list as flatten, written a third way.

    Each call handles one level. The call depth equals the nesting depth, so very deep input
    raises RecursionError.
    """
    _require_first_node(head)
    new_head: Node | None = None
    tail: Node | None = None

    def visit_level(node: Node | None) -> None:
        nonlocal new_head, tail
        while node is not None:
            following, child = node.next, node.child
            node.prev = node.next = node.child = None
            if not is_empty(node.val):
                if tail is None:
                    new_head = node
                else:
                    tail.next, node.prev = node, tail
                tail = node
            if child is not None:
                visit_level(child)
            node = following

    visit_level(head)
    return new_head


def flatten_version_d(
    head: Node | None, is_empty: Callable[[Any], bool] = is_none
) -> Node | None:
    """Variant 6: Return the same list as flatten, written a fourth way.

    The first pass keeps every node. The second pass links the kept nodes to each other.
    """
    current = flatten_keep_all(head)
    new_head: Node | None = None
    tail: Node | None = None

    while current is not None:
        following = current.next
        current.prev = current.next = None
        if not is_empty(current.val):
            if tail is None:
                new_head = current
            else:
                tail.next, current.prev = current, tail
            tail = current
        current = following

    return new_head


def checked_values(head: Node | None) -> list[Any]:
    """Follow-up 7: Return the values of a flat list from front to back, or raise ValueError.

    The list is bad when a node has a child or a `prev` that is not the node before it.
    The `prev` test also stops a cycle: on the second visit to the first repeated node, the
    node before it has changed.
    """
    values: list[Any] = []
    previous: Node | None = None
    node = head
    while node is not None:
        if node.prev is not previous:
            raise ValueError("a prev link does not match its next link")
        if node.child is not None:
            raise ValueError("a flat list has no child links")
        values.append(node.val)
        previous, node = node, node.next
    return values


def check_multilevel(head: Node | None) -> int:
    """Follow-up 4: return the number of nodes, or raise ValueError for a broken input.

    A sound input has a None `prev` at the head of every level, matching `prev` and `next`
    links, and no node that can be reached in two ways. The check uses O(n) extra space.
    """
    seen: set[int] = set()
    level_heads = [head] if head is not None else []
    while level_heads:
        node: Node | None = level_heads.pop()
        previous: Node | None = None
        while node is not None:
            if id(node) in seen:
                raise ValueError("a node can be reached in two ways")
            if node.prev is not previous:
                raise ValueError("a prev link does not match its next link")
            seen.add(id(node))
            if node.child is not None:
                level_heads.append(node.child)
            previous, node = node, node.next
    return len(seen)


# ---------------------------------------------------------------- shared loop


def _require_first_node(head: Node | None) -> None:
    if head is not None and head.prev is not None:
        raise ValueError("head must be the first node of its level")


def _flatten(
    head: Node | None, is_empty: Callable[[Any], bool], keep_children_of_empty: bool
) -> Node | None:
    """Visit the nodes in flattened order and append each kept node to the result.

    Invariant: the nodes from `new_head` to `tail` are the finished result, and the chain that
    starts at `current` holds every node that still has to be visited, in the right order.
    """
    _require_first_node(head)
    new_head: Node | None = None
    tail: Node | None = None
    current = head

    while current is not None:
        empty = is_empty(current.val)
        rest = current.next

        if current.child is not None and (keep_children_of_empty or not empty):
            # Hook the rest of this level behind the child list, then go into the child list.
            child_tail = current.child
            while child_tail.next is not None:
                child_tail = child_tail.next
            child_tail.next = rest
            rest = current.child
            current.child = None

        # Take the node out completely, so a dropped node keeps no link into the result.
        current.prev = None
        current.next = None

        if not empty:
            if tail is None:
                new_head = current
            else:
                tail.next = current
                current.prev = tail
            tail = current

        current = rest

    return new_head

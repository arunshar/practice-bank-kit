"""Heap checks, heap building, and a check of a graph visit order."""

from __future__ import annotations

from collections import deque
from typing import Optional

MIN = "min"
MAX = "max"


def _check_kind(kind: str) -> None:
    if kind not in (MIN, MAX):
        raise ValueError(f"kind must be 'min' or 'max', got {kind!r}")


def _check_int(value: int) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"expected an integer, got {value!r}")


def _check_input(values: list[int], kind: str, arity: int) -> None:
    _check_kind(kind)
    _check_int(arity)
    if arity < 2:
        raise ValueError("arity must be at least 2")
    if not isinstance(values, list):
        raise ValueError("values must be a list")
    for value in values:
        _check_int(value)


def _must_be_above(a: int, b: int, kind: str) -> bool:
    """Return True if a has to be nearer the root than b. Ties give False."""
    return a < b if kind == MIN else a > b


def _sift_down(values: list[int], i: int, end: int, kind: str, arity: int) -> None:
    """Move values[i] down until no child in values[:end] must be above it."""
    item = values[i]
    while True:
        first = arity * i + 1
        if first >= end:
            break
        # Pick the child that is allowed to be the parent of its siblings.
        best = first
        for child in range(first + 1, min(first + arity, end)):
            if _must_be_above(values[child], values[best], kind):
                best = child
        if not _must_be_above(values[best], item, kind):
            break
        values[i] = values[best]
        i = best
    values[i] = item


def _build(values: list[int], kind: str, arity: int) -> None:
    # The parent of the last index is the last index that has a child.
    # For n = 0 and n = 1 the start is negative, so the loop does nothing.
    last_parent = (len(values) - 2) // arity
    for i in range(last_parent, -1, -1):
        _sift_down(values, i, len(values), kind, arity)


def is_heap(values: list[int], kind: str = "min", arity: int = 2) -> bool:
    """Return True if values is a heap of the given kind, else False.

    Equal parent and child values are allowed. Raise ValueError for a bad
    kind, a bad arity, a non-list or a value that is not an integer.
    """
    return first_violation(values, kind, arity) is None


def heapify(values: list[int], kind: str = "min", arity: int = 2) -> None:
    """Rearrange values in place so that it is a heap of the given kind.

    Raise ValueError, and leave values unchanged, for a bad kind, a bad arity,
    a non-list or a value that is not an integer.
    """
    _check_input(values, kind, arity)
    _build(values, kind, arity)


def first_violation(
    values: list[int], kind: str = "min", arity: int = 2
) -> Optional[int]:
    """Return the smallest index whose value breaks the rule with its parent.

    Return None if values is a heap of the given kind. Raise ValueError for a
    bad kind, a bad arity, a non-list or a value that is not an integer.
    """
    _check_input(values, kind, arity)
    # Index 0 has no parent, so the scan starts at 1.
    for child in range(1, len(values)):
        if _must_be_above(values[child], values[(child - 1) // arity], kind):
            return child
    return None


def sort_in_place(values: list[int]) -> None:
    """Rearrange values in place into ascending order.

    Raise ValueError, and leave values unchanged, for a non-list or a value
    that is not an integer.
    """
    _check_input(values, MAX, 2)
    _build(values, MAX, 2)
    # values[:end] is a max-heap, and values[end:] is sorted and final.
    for end in range(len(values) - 1, 0, -1):
        values[0], values[end] = values[end], values[0]
        _sift_down(values, 0, end, MAX, 2)


def replace_at(
    values: list[int], index: int, new_value: int, kind: str = "min"
) -> None:
    """Set values[index] to new_value, then make values a heap again in place.

    values must already be a heap of the given kind. Raise ValueError, and
    leave values unchanged, for a bad kind, a non-list, an index outside 0 to
    len(values) - 1, or a new_value that is not an integer.
    """
    _check_kind(kind)
    _check_int(index)
    _check_int(new_value)
    if not isinstance(values, list):
        raise ValueError("values must be a list")
    if not 0 <= index < len(values):
        raise ValueError("index is out of range")
    # Move smaller (or larger) ancestors down while the new value beats them.
    while index > 0:
        parent = (index - 1) // 2
        if not _must_be_above(new_value, values[parent], kind):
            break
        values[index] = values[parent]
        index = parent
    values[index] = new_value
    # If the value moved up, this call stops at once.
    _sift_down(values, index, len(values), kind, 2)


class TreeNode:
    """One tree node with an integer value and up to two children."""

    def __init__(
        self,
        value: int,
        left: Optional[TreeNode] = None,
        right: Optional[TreeNode] = None,
    ) -> None:
        self.value = value
        self.left = left
        self.right = right


def is_tree_heap(root: Optional[TreeNode], kind: str = "min") -> bool:
    """Return True if the linked tree is a heap of the given kind, else False.

    Every level must be full except possibly the last, whose nodes sit as far
    left as possible. Every parent and child pair must be in order. An empty
    tree is a heap. Raise ValueError for a bad kind, a value that is not an
    integer, or a node that can be reached twice.
    """
    _check_kind(kind)
    if root is None:
        return True
    _check_int(root.value)
    valid = True
    gap_seen = False  # True once some child slot was empty.
    seen = {id(root)}
    queue = deque([root])
    # The scan finishes even after a failure, so that bad input always raises.
    while queue:
        node = queue.popleft()
        for child in (node.left, node.right):
            if child is None:
                gap_seen = True
                continue
            if id(child) in seen:
                raise ValueError("a node can be reached twice")
            seen.add(id(child))
            _check_int(child.value)
            # In level order, a filled slot after an empty slot is a hole.
            if gap_seen or _must_be_above(child.value, node.value, kind):
                valid = False
            queue.append(child)
    return valid


def valid_max_heaps(options: list[list[int]]) -> list[int]:
    """Return the positions of the options that are max-heaps, in rising order.

    Raise ValueError for a non-list or a value that is not an integer.
    """
    if not isinstance(options, list):
        raise ValueError("options must be a list")
    # A list, not a generator of hits only, so that every option is validated.
    results = [is_heap(option, MAX) for option in options]
    return [position for position, good in enumerate(results) if good]


def max_heap_after_build(values: list[int]) -> list[int]:
    """Return a new list with the result of the build in question.md.

    Raise ValueError for a non-list or a value that is not an integer.
    """
    _check_input(values, MAX, 2)
    result = list(values)
    # _sift_down moves only for a strictly larger child, and it keeps the
    # left child on a tie. Both rules match the procedure in the question.
    _build(result, MAX, 2)
    return result


def _check_node(node: int, n: int) -> None:
    _check_int(node)
    # A negative label would silently index from the end of a list.
    if not 0 <= node < n:
        raise ValueError(f"node {node} is outside 0 to {n - 1}")


def is_dfs_order(n: int, edges: list[tuple[int, int]], order: list[int]) -> bool:
    """Return True if order is a possible depth-first visit order from node 0.

    The graph is undirected with nodes 0 to n - 1. The order must list every
    node that node 0 can reach, each exactly once. Raise ValueError for n below
    1, a non-list, a bad edge, or a node outside 0 to n - 1.
    """
    _check_int(n)
    if n < 1:
        raise ValueError("n must be at least 1")
    if not isinstance(edges, list) or not isinstance(order, list):
        raise ValueError("edges and order must be lists")
    neighbors: list[set[int]] = [set() for _ in range(n)]
    for edge in edges:
        if not isinstance(edge, (tuple, list)) or len(edge) != 2:
            raise ValueError(f"an edge must hold two nodes, got {edge!r}")
        a, b = edge
        _check_node(a, n)
        _check_node(b, n)
        if a != b:  # A self-loop never changes a visit order.
            neighbors[a].add(b)
            neighbors[b].add(a)
    for node in order:
        _check_node(node, n)
    if not order or order[0] != 0:
        return False

    visited = [False] * n
    # waiting[v] counts the neighbors of v that are not visited yet.
    waiting = [len(adjacent) for adjacent in neighbors]

    def visit(node: int) -> None:
        visited[node] = True
        for other in neighbors[node]:
            waiting[other] -= 1

    visit(0)
    stack = [0]
    for node in order[1:]:
        if visited[node]:
            return False
        # The search backs up only from a node with nothing left to visit.
        while stack and waiting[stack[-1]] == 0:
            stack.pop()
        if not stack or node not in neighbors[stack[-1]]:
            return False
        visit(node)
        stack.append(node)
    # A node left on the stack with an unvisited neighbor means order is short.
    return all(waiting[node] == 0 for node in stack)

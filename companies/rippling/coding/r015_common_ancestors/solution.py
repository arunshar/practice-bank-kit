"""r015: Common ancestors of two nodes in a directed acyclic graph."""

from __future__ import annotations

import re
import reprlib
from collections.abc import Sequence

Edge = Sequence[int]


def _check_label(n: int, label: object) -> int:
    """Return a valid label. A negative label would index from the list end."""
    if type(label) is not int or not 0 <= label < n:
        raise ValueError(f"label must be an integer from 0 to {n - 1}: {reprlib.repr(label)}")
    return label


def _check_pair(n: int, pair: object) -> tuple[int, int]:
    """Return a valid pair of labels."""
    if not isinstance(pair, (list, tuple)) or len(pair) != 2:
        raise ValueError(f"expected a pair of labels: {reprlib.repr(pair)}")
    return _check_label(n, pair[0]), _check_label(n, pair[1])


def _read_graph(
    n: int, edges: Sequence[Edge]
) -> tuple[list[list[int]], list[list[int]], list[int]]:
    """Return parent lists, child lists, and an order with parents first."""
    if type(n) is not int or n < 1:
        raise ValueError(f"n must be a positive integer: {reprlib.repr(n)}")
    parents: list[list[int]] = [[] for _ in range(n)]
    children: list[list[int]] = [[] for _ in range(n)]
    for edge in edges:
        parent, child = _check_pair(n, edge)
        parents[child].append(parent)
        children[parent].append(child)

    # Kahn's algorithm: a node is placed after all of its parents.
    waiting = [len(own_parents) for own_parents in parents]
    order = [node for node in range(n) if waiting[node] == 0]
    for node in order:  # the list grows while the loop reads it
        for child in children[node]:
            waiting[child] -= 1
            if waiting[child] == 0:
                order.append(child)
    if len(order) != n:
        raise ValueError("the graph has a directed cycle")
    return parents, children, order


def _ancestors(parents: list[list[int]], start: int) -> set[int]:
    """Climb parent links from start. The start is not put in the result."""
    found: set[int] = set()
    stack = [start]
    while stack:
        for parent in parents[stack.pop()]:
            if parent not in found:
                found.add(parent)
                stack.append(parent)
    return found


def common_ancestors(n: int, edges: Sequence[Edge], a: int, b: int) -> list[int]:
    """Return every node with a directed path to both a and b, in ascending order.

    Each edge is [parent, child], and a node is not its own ancestor.
    Invalid labels, invalid edges or a directed cycle raise ValueError.
    """
    parents, _, _ = _read_graph(n, edges)
    above_a = _ancestors(parents, _check_label(n, a))
    above_b = _ancestors(parents, _check_label(n, b))
    # Scanning the labels in order gives sorted output without a sort.
    return [node for node in range(n) if node in above_a and node in above_b]


def common_ancestors_text(text: str) -> str:
    """Return the labels from common_ancestors, separated by single spaces.

    The text holds "n m", then m pairs "parent child", then the pair "a b".
    The result has no line break, and it is "" when there is no common ancestor.
    Text in any other form raises ValueError.
    """
    tokens = text.split()
    for token in tokens:
        if not re.fullmatch(r"[0-9]+", token):  # [0-9] accepts ASCII digits only
            raise ValueError(f"expected a whole number: {reprlib.repr(token)}")
    values = [int(token) for token in tokens]
    if len(values) < 2 or len(values) != 2 + 2 * values[1] + 2:
        raise ValueError("the input must hold n m, then m edges, then a b")
    pairs = list(zip(values[2::2], values[3::2]))
    a, b = pairs.pop()  # the last pair is the query and not an edge
    return " ".join(map(str, common_ancestors(values[0], pairs, a, b)))


def lowest_common_ancestors(n: int, edges: Sequence[Edge], a: int, b: int) -> list[int]:
    """Return the common ancestors that have no path to another common ancestor.

    The labels are in ascending order. The meaning of an ancestor and the
    ValueError rules are the same as in common_ancestors.
    """
    parents, children, _ = _read_graph(n, edges)
    above_a = _ancestors(parents, _check_label(n, a))
    common = above_a & _ancestors(parents, _check_label(n, b))
    # If a common ancestor lies further below, the first step toward it is one too.
    return [
        node
        for node in range(n)
        if node in common and not any(child in common for child in children[node])
    ]


def nearest_common_ancestor_in_forest(
    parents: Sequence[int | None], a: int, b: int
) -> int | None:
    """Return the deepest node that is an ancestor of both a and b, or None.

    parents[v] is the only parent of v, or None when v is a root. A node is
    not its own ancestor. Invalid labels raise ValueError, and so does a
    cycle that a or b leads into.
    """
    n = len(parents)
    for parent in parents:
        if parent is not None:
            _check_label(n, parent)

    def depth(node: int) -> int:
        steps = 0
        while parents[node] is not None:
            node = parents[node]
            steps += 1
            if steps >= n:  # a path without repeats has at most n - 1 steps
                raise ValueError("the parent links have a cycle")
        return steps

    x, y = _check_label(n, a), _check_label(n, b)
    depth_x, depth_y = depth(x), depth(y)
    while depth_x > depth_y:
        x, depth_x = parents[x], depth_x - 1
    while depth_y > depth_x:
        y, depth_y = parents[y], depth_y - 1
    while x != y:  # two different roots both step to None and stop here
        x, y = parents[x], parents[y]
    if x is None:
        return None
    # Meeting at a or b means that one query node is above or equal to the other.
    return parents[x] if x in (a, b) else x


def common_ancestors_of_group(
    n: int, edges: Sequence[Edge], nodes: Sequence[int]
) -> list[int]:
    """Return every node with a directed path to all the given nodes, in ascending order.

    An empty group raises ValueError. The other rules are the same as in
    common_ancestors.
    """
    parents, _, _ = _read_graph(n, edges)
    group = {_check_label(n, node) for node in nodes}
    if not group:
        raise ValueError("the group must hold at least one node")
    common = _ancestors(parents, group.pop())
    for node in group:
        if not common:
            break
        common &= _ancestors(parents, node)
    return [node for node in range(n) if node in common]


def common_ancestors_for_queries(
    n: int, edges: Sequence[Edge], queries: Sequence[Edge]
) -> list[list[int]]:
    """Return the result of common_ancestors for each query [a, b], in query order.

    Invalid labels, edges or queries and a directed cycle raise ValueError.
    """
    parents, _, order = _read_graph(n, edges)
    pairs = [_check_pair(n, query) for query in queries]
    # Bit x of above[v] is 1 when x is an ancestor of v.
    above = [0] * n
    for node in order:
        mask = 0
        for parent in parents[node]:
            mask |= above[parent] | (1 << parent)
        above[node] = mask
    answers = []
    for a, b in pairs:
        bits = bin(above[a] & above[b])[:1:-1]  # binary digits, lowest bit first
        answers.append([node for node, bit in enumerate(bits) if bit == "1"])
    return answers

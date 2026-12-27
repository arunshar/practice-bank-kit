"""l046: Order tasks by prerequisites, then find the distance between two nodes.

Nodes are the integers 0 to n - 1, and an edge [u, v] means that u comes
before v. Every public function raises ValueError when n is below 1, a label
is not an integer in range, or an edge has the wrong shape.
"""

from __future__ import annotations

import math
from collections import deque
from typing import Optional, Sequence, Union

Edge = Sequence[int]
Number = Union[int, float]
WeightedEdge = Sequence[Number]


# --------------------------------------------------------------------------
# Input checks
# --------------------------------------------------------------------------

def _check_count(n: int) -> None:
    if type(n) is not int or n < 1:
        raise ValueError("n must be an integer of at least 1")


def _check_label(n: int, label: object) -> None:
    # A negative label would silently index from the end of a list.
    # The exact type test also rejects True and False.
    if type(label) is not int or not 0 <= label < n:
        raise ValueError(f"label must be an integer from 0 to {n - 1}: {label!r}")


def _check_edges(n: int, edges: Sequence[Sequence[object]], width: int) -> None:
    _check_count(n)
    for edge in edges:
        if not isinstance(edge, (list, tuple)) or len(edge) != width:
            raise ValueError(f"edge must hold {width} values: {edge!r}")
        _check_label(n, edge[0])
        _check_label(n, edge[1])


def _neighbors(n: int, edges: Sequence[Sequence[int]]) -> list[list[int]]:
    result: list[list[int]] = [[] for _ in range(n)]
    for u, v in edges:
        result[u].append(v)
    return result


# --------------------------------------------------------------------------
# Base problem
# --------------------------------------------------------------------------

def valid_order(n: int, edges: Sequence[Edge]) -> list[int]:
    """Return all nodes in an order where u precedes v for every edge [u, v].

    Any valid order may be returned. Return an empty list when the edges form
    a cycle. A repeated edge is allowed, and an edge [u, u] is a cycle.
    """
    _check_edges(n, edges, 2)
    after = _neighbors(n, edges)
    waiting_for = [0] * n  # unmet prerequisites, repeated edges included
    for _, v in edges:
        waiting_for[v] += 1

    ready = deque(node for node in range(n) if waiting_for[node] == 0)
    order: list[int] = []
    while ready:
        u = ready.popleft()
        order.append(u)
        for v in after[u]:
            waiting_for[v] -= 1
            if waiting_for[v] == 0:
                ready.append(v)

    # Nodes on a cycle, and nodes behind one, never become ready.
    return order if len(order) == n else []


# --------------------------------------------------------------------------
# Follow-up: distance between two nodes
# --------------------------------------------------------------------------

def fewest_edges_between(
    n: int,
    edges: Sequence[Edge],
    source: int,
    target: int,
    *,
    ignore_direction: bool = False,
) -> Optional[int]:
    """Return the fewest edges on a route from source to target.

    Return 0 when source equals target, and None when there is no route. The
    graph may have cycles. With ignore_direction=True, an edge can be walked
    both ways.
    """
    _check_edges(n, edges, 2)
    _check_label(n, source)
    _check_label(n, target)
    after = _neighbors(n, edges)
    if ignore_direction:
        for u, v in edges:
            after[v].append(u)

    distance: list[Optional[int]] = [None] * n
    distance[source] = 0
    queue = deque([source])
    while queue:
        u = queue.popleft()
        if u == target:
            break
        for v in after[u]:
            if distance[v] is None:
                distance[v] = distance[u] + 1
                queue.append(v)
    return distance[target]


def fewest_edges_acyclic(
    n: int, edges: Sequence[Edge], source: int, target: int
) -> Optional[int]:
    """Return the fewest edges on a route from source to target.

    Return 0 when source equals target, and None when there is no route.
    Raise ValueError when the graph has a cycle anywhere.
    """
    _check_label_pair(n, source, target)
    if not valid_order(n, edges):
        raise ValueError("the graph has a cycle")
    after = _neighbors(n, edges)

    # best[u] is the fewest edges from u to target. It is final once done[u]
    # is True, and None then means that u cannot reach target.
    best: list[Optional[int]] = [None] * n
    done = [False] * n
    best[target], done[target] = 0, True

    # An explicit stack replaces recursion, so a long chain is safe.
    next_child = [0] * n
    stack = [source]
    while stack:
        u = stack[-1]
        if done[u]:
            stack.pop()
        elif next_child[u] < len(after[u]):
            v = after[u][next_child[u]]
            next_child[u] += 1
            if not done[v]:
                stack.append(v)
        else:
            # Every child is final here, because the graph has no cycle.
            options = [best[v] + 1 for v in after[u] if best[v] is not None]
            best[u] = min(options, default=None)
            done[u] = True
    return best[source]


def _check_label_pair(n: int, source: int, target: int) -> None:
    _check_count(n)
    _check_label(n, source)
    _check_label(n, target)


# --------------------------------------------------------------------------
# Variants: longest route and edge costs
# --------------------------------------------------------------------------

def most_edges_between(
    n: int, edges: Sequence[Edge], source: int, target: int
) -> Optional[int]:
    """Return the most edges on a route from source to target.

    Return 0 when source equals target, and None when there is no route.
    Raise ValueError when the graph has a cycle anywhere.
    """
    _check_edges(n, edges, 2)
    # With a cost of -1 per edge, the cheapest route has the most edges.
    cost = least_cost_between(n, [(u, v, -1) for u, v in edges], source, target)
    return None if cost is None else -cost


def least_cost_between(
    n: int, weighted_edges: Sequence[WeightedEdge], source: int, target: int
) -> Optional[Number]:
    """Return the smallest total cost of a route from source to target.

    Each edge is [u, v, cost], and a cost may be negative. Return 0 when
    source equals target, and None when there is no route. Raise ValueError
    when the graph has a cycle anywhere or a cost is not a finite number.
    """
    _check_edges(n, weighted_edges, 3)
    _check_label_pair(n, source, target)
    after: list[list[tuple[int, Number]]] = [[] for _ in range(n)]
    for u, v, cost in weighted_edges:
        # isfinite converts to float, which fails on a very large integer.
        if type(cost) is not int and not (
            type(cost) is float and math.isfinite(cost)
        ):
            raise ValueError(f"cost must be a finite number: {cost!r}")
        after[u].append((v, cost))

    order = valid_order(n, [(u, v) for u, v, _ in weighted_edges])
    if not order:
        raise ValueError("the graph has a cycle")

    total: list[Optional[Number]] = [None] * n
    total[source] = 0
    for u in order:
        if total[u] is None:
            continue
        # Every edge into u was handled earlier, so total[u] is final.
        for v, cost in after[u]:
            candidate = total[u] + cost
            if total[v] is None or candidate < total[v]:
                total[v] = candidate
    return total[target]

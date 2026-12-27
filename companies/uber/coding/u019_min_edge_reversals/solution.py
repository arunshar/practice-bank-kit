"""Minimum edge reversals to root a directed tree, with its variants."""

from __future__ import annotations

from typing import Sequence


def _is_int(value: object) -> bool:
    """True for a real integer. A bool does not count."""
    return isinstance(value, int) and not isinstance(value, bool)


def _pair_up(
    g_nodes: int, g_from: Sequence[int], g_to: Sequence[int]
) -> list[tuple[int, int]]:
    """Turn the two 1-based label lists into 0-based (tail, head) pairs."""
    if not _is_int(g_nodes):
        raise ValueError("g_nodes must be an integer")
    if len(g_from) != len(g_to):
        raise ValueError("g_from and g_to must have the same length")
    for label in (*g_from, *g_to):
        # Check here, so that an error message shows the caller's own label.
        if not _is_int(label) or not 1 <= label <= g_nodes:
            raise ValueError(f"node label {label!r} is not in 1..{g_nodes}")
    return [(tail - 1, head - 1) for tail, head in zip(g_from, g_to)]


def _away_costs(n: int, edges: Sequence[Sequence[int]]) -> list[int]:
    """Cost of each root 0..n-1 when all edges must point away from it.

    One iterative walk from node 0 does all the work:
      * offset[v] is cost(v) - cost(0), found from v's parent in the walk.
      * cost(0) is the number of edges that the walk crosses backward.
    """
    if not _is_int(n) or n < 1:
        raise ValueError("the graph needs at least one node")
    if len(edges) != n - 1:
        raise ValueError("a tree on n nodes has exactly n - 1 edges")

    # neighbors[u] holds (v, wrong), where wrong is 1 if the step u to v goes
    # against the original edge, and 0 if it follows the edge.
    neighbors: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for edge in edges:
        if len(edge) != 2:
            raise ValueError("each edge must be a (from, to) pair")
        tail, head = edge
        for label in (tail, head):
            if not _is_int(label) or not 0 <= label < n:
                raise ValueError(f"node label {label!r} is not in 0..{n - 1}")
        if tail == head:
            raise ValueError("an edge cannot join a node to itself")
        neighbors[tail].append((head, 0))
        neighbors[head].append((tail, 1))

    offset: list[int | None] = [None] * n
    offset[0] = 0
    root_cost = 0
    reached = 1
    stack = [0]
    while stack:
        node = stack.pop()
        for nxt, wrong in neighbors[node]:
            if offset[nxt] is not None:
                continue
            root_cost += wrong
            # Only the edge between node and nxt changes sides when the root
            # moves. A wrong edge becomes right (-1), a right one wrong (+1).
            offset[nxt] = offset[node] + (-1 if wrong else 1)
            reached += 1
            stack.append(nxt)

    # n - 1 edges that reach all n nodes form a tree, and otherwise they do not.
    if reached != n:
        raise ValueError("the edges do not form a tree")
    return [root_cost + shift for shift in offset]


def min_reversals(g_nodes: int, g_from: list[int], g_to: list[int]) -> int:
    """Return the fewest reversals that make every edge point away from a root.

    The root may be any node. Nodes are numbered 1..g_nodes, and edge i goes
    from g_from[i] to g_to[i]. Raise ValueError if the input is not a tree.
    """
    return min(_away_costs(g_nodes, _pair_up(g_nodes, g_from, g_to)))


def cheapest_roots(g_nodes: int, g_from: list[int], g_to: list[int]) -> list[int]:
    """Return, in increasing order, every root whose cost is the smallest.

    The input and the cost are the same as in min_reversals.
    """
    costs = _away_costs(g_nodes, _pair_up(g_nodes, g_from, g_to))
    best = min(costs)
    return [node + 1 for node, cost in enumerate(costs) if cost == best]


def reversals_from_every_root(n: int, edges: list[list[int]]) -> list[int]:
    """Return a list whose entry r is the cost of root r.

    The cost of r is the fewest reversals after which r can reach every node.
    Nodes are numbered 0..n-1, and each edge is [from, to]. Raise ValueError
    if the input is not a tree.
    """
    return _away_costs(n, edges)


def reversals_toward_every_root(n: int, edges: list[list[int]]) -> list[int]:
    """Return a list whose entry r is the cost of making all nodes reach r.

    Nodes are numbered 0..n-1, and each edge is [from, to]. Raise ValueError
    if the input is not a tree.
    """
    # Each edge points either away from r or toward r, so the counts add to n-1.
    return [n - 1 - cost for cost in _away_costs(n, edges)]


def min_reorder(n: int, connections: list[list[int]]) -> int:
    """Return the fewest reversals after which every city can reach city 0.

    Cities are numbered 0..n-1, and each connection is [from, to]. Raise
    ValueError if the input is not a tree.
    """
    away = _away_costs(n, connections)[0]  # This call also checks n.
    return n - 1 - away

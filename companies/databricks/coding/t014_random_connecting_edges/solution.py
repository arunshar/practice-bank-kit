"""t014: Uniformly random edges to connect node groups.

An answer is a smallest set of undirected edges that joins all the groups into
one connected graph. Every such set must be equally likely.
"""

from __future__ import annotations

import random
from collections import Counter
from typing import Hashable, Iterable, Optional, Sequence

Node = Hashable
Edge = tuple[Node, Node]


# --------------------------------------------------------------------------
# Private helpers
# --------------------------------------------------------------------------

def _is_plain_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _flatten(groups: Sequence[Sequence[Node]]) -> tuple[list[Node], dict[Node, int]]:
    """Return all nodes in one list, plus a map from node to group number."""
    nodes: list[Node] = []
    group_of: dict[Node, int] = {}
    for number, group in enumerate(groups):
        if len(group) == 0:
            raise ValueError(f"group {number} is empty")
        for node in group:
            if node in group_of:
                raise ValueError(f"node {node!r} appears more than once")
            group_of[node] = number
            nodes.append(node)
    return nodes, group_of


def _build_edges(
    group_of: dict[Node, int], hosts: list[Node], own_ends: list[Node]
) -> list[Edge]:
    """Turn the free choices into edges, one distinct edge set per choice.

    hosts holds c - 2 nodes, and each may be any node of the graph.
    own_ends holds one node from each of the c groups, in group order.

    This is Pruefer decoding on the groups. Step j takes the lowest-numbered
    group that is a leaf, and joins its own end to hosts[j]. The last edge
    joins the two groups that remain, and one of them is group c - 1.
    """
    group_count = len(own_ends)
    # pending[g] counts how many later steps still attach something to g.
    # A group that is not yet removed is a leaf exactly when this is zero.
    pending = [0] * group_count
    for host in hosts:
        pending[group_of[host]] += 1

    scan = 0
    while pending[scan]:
        scan += 1
    leaf = scan

    edges: list[Edge] = []
    for host in hosts:
        edges.append((own_ends[leaf], host))
        host_group = group_of[host]
        pending[host_group] -= 1
        if pending[host_group] == 0 and host_group < scan:
            # The scan already passed this group, so it is the lowest leaf.
            leaf = host_group
        else:
            scan += 1
            while pending[scan]:
                scan += 1
            leaf = scan
    edges.append((own_ends[leaf], own_ends[-1]))
    return edges


def _components(n: int, edges: Iterable[tuple[int, int]]) -> list[list[int]]:
    """Return the connected components of a graph on nodes 0 to n - 1."""
    if not _is_plain_int(n) or n < 0:
        raise ValueError(f"n must be an integer >= 0, got {n!r}")
    neighbors: list[list[int]] = [[] for _ in range(n)]
    for edge in edges:
        try:
            u, v = edge
        except (TypeError, ValueError):
            raise ValueError(f"an edge must be a pair of nodes, got {edge!r}") from None
        for end in (u, v):
            if not _is_plain_int(end) or not 0 <= end < n:
                raise ValueError(f"endpoint {end!r} is not a node from 0 to {n - 1}")
        neighbors[u].append(v)
        neighbors[v].append(u)

    seen = [False] * n
    components: list[list[int]] = []
    for start in range(n):
        if seen[start]:
            continue
        seen[start] = True
        component = [start]
        # The list grows while it is read, so it doubles as the queue.
        for node in component:
            for other in neighbors[node]:
                if not seen[other]:
                    seen[other] = True
                    component.append(other)
        components.append(component)
    return components


# --------------------------------------------------------------------------
# Public functions
# --------------------------------------------------------------------------

def random_connecting_edges(
    groups: Sequence[Sequence[Node]], rng: Optional[random.Random] = None
) -> list[Edge]:
    """Return a smallest edge set that connects all groups, chosen uniformly.

    Every valid edge set is equally likely. Zero groups or one group gives [].
    All randomness comes from rng, or from a new random.Random() if it is None.
    Raise ValueError for an empty group or a repeated node.
    """
    nodes, group_of = _flatten(groups)
    if len(groups) < 2:
        return []
    if rng is None:
        rng = random.Random()
    hosts = [rng.choice(nodes) for _ in range(len(groups) - 2)]
    own_ends = [rng.choice(group) for group in groups]
    return _build_edges(group_of, hosts, own_ends)


def count_connecting_edge_sets(groups: Sequence[Sequence[Node]]) -> int:
    """Return the exact number of smallest edge sets that connect all groups.

    Zero groups or one group gives 1, because the empty set is the only answer.
    Raise ValueError for an empty group or a repeated node.
    """
    nodes, _ = _flatten(groups)
    if len(groups) < 2:
        return 1
    total = len(nodes) ** (len(groups) - 2)
    # Equal sizes are multiplied as one power. One product per group would be
    # slow, because each of them touches every digit of a huge number.
    for size, times in Counter(map(len, groups)).items():
        total *= size ** times
    return total


def connecting_edge_set_at(groups: Sequence[Sequence[Node]], index: int) -> list[Edge]:
    """Return the valid edge set that has the given index.

    Indices run from 0 to count - 1, and different indices give different sets.
    Raise ValueError for a bad index, an empty group or a repeated node.
    """
    nodes, group_of = _flatten(groups)
    count = count_connecting_edge_sets(groups)
    if not _is_plain_int(index) or not 0 <= index < count:
        raise ValueError(f"index must be an integer from 0 to {count - 1}, got {index!r}")
    if len(groups) < 2:
        return []
    # Read the index as a mixed-radix number, one digit per free choice.
    hosts = []
    for _ in range(len(groups) - 2):
        index, digit = divmod(index, len(nodes))
        hosts.append(nodes[digit])
    own_ends = []
    for group in groups:
        index, digit = divmod(index, len(group))
        own_ends.append(group[digit])
    return _build_edges(group_of, hosts, own_ends)


def random_connecting_edges_for_graph(
    n: int, edges: Iterable[tuple[int, int]], rng: Optional[random.Random] = None
) -> list[tuple[int, int]]:
    """Return a smallest set of extra edges that connects the graph, chosen uniformly.

    The nodes are 0 to n - 1. A connected or empty graph gives [].
    Raise ValueError for a bad n, a bad endpoint or an edge that is not a pair.
    """
    return random_connecting_edges(_components(n, edges), rng)

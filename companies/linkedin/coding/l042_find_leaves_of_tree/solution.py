"""l042: Collect the leaves of a binary tree layer by layer."""

from __future__ import annotations

from typing import Optional, Sequence

Edge = tuple[int, int]


class TreeNode:
    """One tree node with a value `val` and optional `left` and `right` children."""

    __slots__ = ("val", "left", "right")

    def __init__(
        self,
        val: int,
        left: Optional[TreeNode] = None,
        right: Optional[TreeNode] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right


def find_leaves(root: Optional[TreeNode]) -> list[list[int]]:
    """Return the values removed in each round, with each round listed left to right.

    A round removes every node that has no children at the start of the round.
    Return [] for an empty tree. Do not change the tree. Raise ValueError if a
    node object can be reached in more than one way.
    """
    if root is None:
        return []

    # Visit node, right, left. Read backwards, this is left, right, node, so
    # every child comes before its parent and siblings stay left to right.
    order: list[TreeNode] = []
    seen: set[int] = {id(root)}
    stack = [root]
    while stack:
        node = stack.pop()
        order.append(node)
        for child in (node.left, node.right):
            if child is not None:
                if id(child) in seen:
                    raise ValueError("a node appears more than once in the tree")
                seen.add(id(child))
                stack.append(child)

    # A node leaves one round after the later of its two children. A missing
    # child counts as round -1, so a leaf gets round 0.
    round_of: dict[int, int] = {}
    rounds: list[list[int]] = []
    for node in reversed(order):
        left = -1 if node.left is None else round_of[id(node.left)]
        right = -1 if node.right is None else round_of[id(node.right)]
        current = 1 + max(left, right)
        round_of[id(node)] = current
        if current == len(rounds):  # the first node of a new round
            rounds.append([])
        rounds[current].append(node.val)
    return rounds


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_graph(node_count: int, edges: Sequence[Edge]) -> None:
    """Reject a bad node count, a malformed edge or a label out of range."""
    if not _is_int(node_count) or node_count < 0:
        raise ValueError(f"node_count must be an integer of at least 0, got {node_count!r}")
    for edge in edges:
        if not isinstance(edge, (tuple, list)) or len(edge) != 2:
            raise ValueError(f"an edge must be a pair, got {edge!r}")
        for label in edge:
            # A negative label would silently index from the end of a list.
            if not _is_int(label) or not 0 <= label < node_count:
                raise ValueError(f"bad node label {label!r}")


def _peel(
    blockers: list[int], waiting: list[list[int]], limit: int
) -> tuple[list[list[int]], list[int]]:
    """Remove nodes in rounds while their blocker count is at most `limit`.

    blockers[v] counts the present nodes that hold v back, and waiting[v] lists
    the nodes whose count drops by one when v goes.
    """
    count = len(blockers)
    round_of = [-1] * count  # -1 means that no round is known yet
    current = [v for v in range(count) if blockers[v] <= limit]
    for v in current:
        round_of[v] = 0
    total_rounds = 0
    while current:
        total_rounds += 1
        upcoming: list[int] = []
        for v in current:
            for w in waiting[v]:
                if round_of[w] != -1:
                    continue  # w is gone, or it already has a round
                blockers[w] -= 1
                if blockers[w] <= limit:
                    round_of[w] = total_rounds
                    upcoming.append(w)
        current = upcoming

    # Going through the labels in order gives ascending rounds without a sort.
    rounds: list[list[int]] = [[] for _ in range(total_rounds)]
    stuck: list[int] = []
    for v in range(count):
        (stuck if round_of[v] == -1 else rounds[round_of[v]]).append(v)
    return rounds, stuck


def peel_directed(
    node_count: int, edges: Sequence[Edge]
) -> tuple[list[list[int]], list[int]]:
    """Variant 1: return (rounds, stuck) for a directed graph.

    A round removes every node with no outgoing edge to a node that is present
    at the start of the round. Each round and `stuck` are ascending, and `stuck`
    holds the nodes that are never removed. A repeated edge counts once. Raise
    ValueError for a bad node_count, edge or label.
    """
    _check_graph(node_count, edges)
    out_degree = [0] * node_count
    predecessors: list[list[int]] = [[] for _ in range(node_count)]
    # A repeated edge raises the count twice and later lowers it twice, so it
    # needs no special care here.
    for u, v in edges:
        out_degree[u] += 1
        predecessors[v].append(u)
    return _peel(out_degree, predecessors, limit=0)


def peel_undirected(
    node_count: int, edges: Sequence[Edge]
) -> tuple[list[list[int]], list[int]]:
    """Variant 2: return (rounds, stuck) for an undirected graph.

    A round removes every node with at most one neighbor that is present at the
    start of the round. Each round and `stuck` are ascending, and `stuck` holds
    the nodes that are never removed. A repeated edge counts once, in either
    direction. Raise ValueError for a bad node_count, edge or label, and for an
    edge from a node to itself.
    """
    _check_graph(node_count, edges)
    degree = [0] * node_count
    neighbors: list[list[int]] = [[] for _ in range(node_count)]
    for u, v in {(min(u, v), max(u, v)) for u, v in edges}:
        if u == v:
            raise ValueError(f"node {u} has an edge to itself")
        degree[u] += 1
        degree[v] += 1
        neighbors[u].append(v)
        neighbors[v].append(u)
    return _peel(degree, neighbors, limit=1)

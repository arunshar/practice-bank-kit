"""b051: largest total weight of nodes with no two picked nodes joined by an edge.

The interview used a tree, and a tree has a linear-time answer. A general graph is NP-hard, so
that version uses an exponential DP over bitmasks and only fits small inputs.

The empty choice is legal and has total 0, so no function returns a negative number.
Only max_weight_binary_tree_recursive uses recursion. Every other function is safe on deep input.
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Optional

Edge = tuple[int, int]


class TreeNode:
    """A binary tree node with an integer weight."""

    def __init__(self, val: int = 0, left: Optional["TreeNode"] = None,
                 right: Optional["TreeNode"] = None):
        self.val = val
        self.left = left
        self.right = right


# ---------------------------------------------------------------------------
# Shared input checks for the edge-list versions
# ---------------------------------------------------------------------------

def _neighbor_lists(n: int, edges: Sequence[Edge]) -> list[list[int]]:
    """Check the edges and return the neighbors of each vertex.

    The range check matters because a label of -1 would silently read the last list element.
    """
    neighbors: list[list[int]] = [[] for _ in range(n)]
    seen: set[Edge] = set()
    for u, v in edges:
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"edge ({u}, {v}) uses a label outside 0..{n - 1}")
        if u == v:
            raise ValueError(f"vertex {u} has an edge to itself")
        key = (u, v) if u < v else (v, u)
        if key in seen:
            raise ValueError(f"edge ({u}, {v}) is repeated")
        seen.add(key)
        neighbors[u].append(v)
        neighbors[v].append(u)
    return neighbors


def _root_components(neighbors: list[list[int]]) -> tuple[list[int], list[Optional[int]]]:
    """Root each component at its smallest label. Return a parents-first order and the parents."""
    n = len(neighbors)
    order: list[int] = []
    parent: list[Optional[int]] = [None] * n
    reached = [False] * n
    for start in range(n):
        if reached[start]:
            continue
        reached[start] = True
        stack = [start]
        while stack:
            node = stack.pop()
            order.append(node)
            for other in neighbors[node]:
                if not reached[other]:
                    reached[other] = True
                    parent[other] = node
                    stack.append(other)
    return order, parent


def _has_cycle(parent: list[Optional[int]], edge_count: int) -> bool:
    """A graph with n vertices and c components has no cycle exactly when it has n - c edges."""
    return edge_count != sum(p is not None for p in parent)


# ---------------------------------------------------------------------------
# Base problem: a tree given as an edge list
# ---------------------------------------------------------------------------

def max_weight_tree_vertices(weights: Sequence[int],
                             edges: Sequence[Edge]) -> tuple[int, list[int]]:
    """Return the best total and the sorted labels of one best choice.

    The input may be a tree or several separate trees. Raises ValueError on a cycle.
    On a tie at a node the node is left out, so a weight of 0 or less is never picked.
    """
    n = len(weights)
    order, parent = _root_components(_neighbor_lists(n, edges))
    if _has_cycle(parent, len(edges)):
        raise ValueError("the edges contain a cycle, so the input is not a tree")

    take = list(weights)  # best total of the subtree when its top node is picked
    skip = [0] * n        # best total of the subtree when its top node is left out
    for node in reversed(order):  # children come before their parents
        above = parent[node]
        if above is not None:
            take[above] += skip[node]
            skip[above] += max(take[node], skip[node])

    # Walk back down and repeat the decision that produced each maximum.
    picked = [False] * n
    total = 0
    for node in order:
        above = parent[node]
        if above is None:
            total += max(take[node], skip[node])
        parent_picked = above is not None and picked[above]
        picked[node] = not parent_picked and take[node] > skip[node]
    return total, [node for node in range(n) if picked[node]]


def max_weight_tree(weights: Sequence[int], edges: Sequence[Edge]) -> int:
    """Return the best total for a tree, or for several separate trees."""
    return max_weight_tree_vertices(weights, edges)[0]


# ---------------------------------------------------------------------------
# Variant 1: a binary tree given by its root
# ---------------------------------------------------------------------------

def max_weight_binary_tree_recursive(root: Optional[TreeNode]) -> int:
    """Variant 1: the short whiteboard form.

    It raises RecursionError when the tree is about 1000 levels deep, which is Python's default.
    """
    def best_pair(node: Optional[TreeNode]) -> tuple[int, int]:
        if node is None:
            return 0, 0
        left_take, left_skip = best_pair(node.left)
        right_take, right_skip = best_pair(node.right)
        take = node.val + left_skip + right_skip
        skip = max(left_take, left_skip) + max(right_take, right_skip)
        return take, skip

    return max(best_pair(root))


def max_weight_binary_tree(root: Optional[TreeNode]) -> int:
    """Variant 1: the same result with an explicit stack, so depth is not a problem."""
    if root is None:
        return 0
    nodes = [root]
    parent: list[Optional[int]] = [None]  # position of each node's parent in nodes
    stack = [0]
    while stack:
        index = stack.pop()
        for child in (nodes[index].left, nodes[index].right):
            if child is not None:
                stack.append(len(nodes))
                nodes.append(child)
                parent.append(index)

    take = [node.val for node in nodes]
    skip = [0] * len(nodes)
    # A child is appended after its parent, so a backward pass sees children first.
    for index in range(len(nodes) - 1, 0, -1):
        above = parent[index]
        assert above is not None  # only the root, at index 0, has no parent
        take[above] += skip[index]
        skip[above] += max(take[index], skip[index])
    return max(take[0], skip[0])


# ---------------------------------------------------------------------------
# Variant 2: a general graph with few vertices
# ---------------------------------------------------------------------------

def max_weight_graph(weights: Sequence[int], edges: Sequence[Edge]) -> int:
    """Variant 2: return the best total for any graph with few vertices.

    Decide the vertices in label order. The only fact the future needs is which later vertices
    are still allowed, so equal sets of allowed vertices are merged and the best total is kept.
    After i decisions there are at most min(2^i, 2^(n-i)) such sets.
    """
    n = len(weights)
    neighbors = _neighbor_lists(n, edges)
    blocks = [sum(1 << other for other in neighbors[v]) for v in range(n)]

    # A weight of 0 or less never improves a total, so those vertices start as not allowed.
    allowed = sum(1 << v for v in range(n) if weights[v] > 0)
    best = {allowed: 0}  # allowed later vertices -> best total so far
    for v in range(n):
        bit = 1 << v
        following: dict[int, int] = {}
        for mask, total in best.items():
            rest = mask & ~bit
            if total > following.get(rest, -1):
                following[rest] = total
            if mask & bit:
                after_take = rest & ~blocks[v]
                gained = total + weights[v]
                if gained > following.get(after_take, -1):
                    following[after_take] = gained
        best = following
    return best[0]  # no vertex is left, so the only key is the empty mask


# ---------------------------------------------------------------------------
# Variant 3: the text format of the practice page
# ---------------------------------------------------------------------------

_INTEGER = re.compile(r"-?[0-9]+")  # [0-9] accepts ASCII digits only


def solve_text(text: str) -> int:
    """Variant 3: read "n m", then n weights, then m edges, and return the best total.

    Input without a cycle gets the linear method. Other input gets the bitmask method.
    """
    tokens = text.split()
    for token in tokens:
        if not _INTEGER.fullmatch(token):
            raise ValueError(f"{token!r} is not an integer")
    numbers = [int(token) for token in tokens]
    if len(numbers) < 2:
        raise ValueError("the first line must hold n and m")
    n, m = numbers[0], numbers[1]
    if n < 0 or m < 0:
        raise ValueError("n and m cannot be negative")
    if len(numbers) != 2 + n + 2 * m:
        raise ValueError(f"expected {n} weights and {m} edges")
    weights = numbers[2:2 + n]
    ends = numbers[2 + n:]
    edges = list(zip(ends[0::2], ends[1::2]))

    _, parent = _root_components(_neighbor_lists(n, edges))
    if _has_cycle(parent, m):
        return max_weight_graph(weights, edges)
    return max_weight_tree(weights, edges)


if __name__ == "__main__":
    import sys

    print(solve_text(sys.stdin.read()))

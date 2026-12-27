"""g054: minimum-cost tree disconnection.

Delete edges so that the root of a weighted binary tree cannot reach any leaf
of the original tree, with the smallest total deleted weight.

All functions use an explicit post-order stack, so a chain of 100,000 nodes
does not hit Python's recursion limit.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

INF = math.inf


@dataclass(eq=False)
class TreeNode:
    """Binary tree node. The weight of the edge to each child is stored here."""

    val: object = None
    left: Optional["TreeNode"] = None
    right: Optional["TreeNode"] = None
    left_w: int = 0
    right_w: int = 0


def _children(node: TreeNode) -> List[Tuple[TreeNode, int]]:
    """Return (child, edge weight) pairs for the existing children."""
    out: List[Tuple[TreeNode, int]] = []
    if node.left is not None:
        out.append((node.left, node.left_w))
    if node.right is not None:
        out.append((node.right, node.right_w))
    return out


def _postorder(root: TreeNode) -> List[TreeNode]:
    """Return the nodes so that every child comes before its parent."""
    order: List[TreeNode] = []
    stack = [root]
    while stack:
        node = stack.pop()
        order.append(node)
        for child, _ in _children(node):
            stack.append(child)
    order.reverse()  # reversed pre-order puts children before parents
    return order


def min_cut_cost(root: Optional[TreeNode]) -> float:
    """Base problem, non-negative weights.

    F(leaf) = inf, because a leaf cannot be cut off from itself.
    F(v) = sum over children c of min(w(v, c), F(c)).
    Returns 0 for an empty tree and inf for a single node.
    """
    if root is None:
        return 0
    f: Dict[int, float] = {}
    for node in _postorder(root):
        kids = _children(node)
        if not kids:
            f[id(node)] = INF
            continue
        total: float = 0
        for child, w in kids:
            total += min(w, f[id(child)])
        f[id(node)] = total
    return f[id(root)]


def min_cut_edges(root: Optional[TreeNode]) -> Tuple[float, List[Tuple[TreeNode, TreeNode]]]:
    """Variant: return (cost, list of (parent, child) edges to delete).

    Uses the same recurrence and records, for each child edge, whether cutting
    the edge (cost w) or going deeper (cost F(child)) was cheaper.
    Ties go to cutting the edge, which keeps the cut set small.
    """
    if root is None:
        return 0, []
    f: Dict[int, float] = {}
    for node in _postorder(root):
        kids = _children(node)
        if not kids:
            f[id(node)] = INF
            continue
        f[id(node)] = sum(min(w, f[id(c)]) for c, w in kids)
    if f[id(root)] == INF:
        return INF, []
    cuts: List[Tuple[TreeNode, TreeNode]] = []
    stack = [root]
    while stack:
        node = stack.pop()
        for child, w in _children(node):
            if w <= f[id(child)]:
                cuts.append((node, child))
            else:
                stack.append(child)
    return f[id(root)], cuts


def min_cut_cost_with_negatives(root: Optional[TreeNode]) -> float:
    """Follow-up: weights may be negative.

    Two states per node v:
      F(v): smallest cost so that v cannot reach any original leaf below it.
      A(v): smallest cost of optional cuts inside the subtree of v once v is
            already cut off from above (only negative edges are worth cutting).
    A(leaf) = 0, F(leaf) = inf.
    A(v) = sum over c of (min(0, w) + A(c)).
    F(v) = sum over c of min(w + A(c), F(c)).
    Cutting edge (v, c) costs w and frees the whole subtree of c, where we then
    take every negative edge (A(c)). Keeping it means c must be cut off (F(c)).
    """
    if root is None:
        return 0
    f: Dict[int, float] = {}
    a: Dict[int, float] = {}
    for node in _postorder(root):
        kids = _children(node)
        if not kids:
            f[id(node)] = INF
            a[id(node)] = 0
            continue
        fv: float = 0
        av: float = 0
        for child, w in kids:
            av += min(0, w) + a[id(child)]
            fv += min(w + a[id(child)], f[id(child)])
        f[id(node)] = fv
        a[id(node)] = av
    return f[id(root)]


def min_cut_cost_nary(
    n: int, edges: Sequence[Tuple[int, int, int]], root: int = 0, allow_negative: bool = False
) -> float:
    """Variant: general rooted tree with nodes 0..n-1.

    edges holds (parent, child, weight) triples. With allow_negative=True the
    two-state recurrence is used. Returns 0 when n == 0 and inf when the root
    has no children.
    """
    if n == 0:
        return 0
    kids: List[List[Tuple[int, int]]] = [[] for _ in range(n)]
    for p, c, w in edges:
        kids[p].append((c, w))
    order: List[int] = []
    stack = [root]
    while stack:
        v = stack.pop()
        order.append(v)
        stack.extend(c for c, _ in kids[v])
    f: List[float] = [0] * n
    a: List[float] = [0] * n
    for v in reversed(order):
        if not kids[v]:
            f[v], a[v] = INF, 0
            continue
        fv: float = 0
        av: float = 0
        for c, w in kids[v]:
            if allow_negative:
                av += min(0, w) + a[c]
                fv += min(w + a[c], f[c])
            else:
                fv += min(w, f[c])
        f[v], a[v] = fv, av
    return f[root]


def build_tree(n: int, edges: Sequence[Tuple[int, int, int]], root: int = 0) -> Optional[TreeNode]:
    """Helper: build a binary TreeNode tree from (parent, child, weight) triples.

    The first child listed for a parent goes left and the second goes right.
    """
    if n == 0:
        return None
    nodes = [TreeNode(val=i) for i in range(n)]
    for p, c, w in edges:
        node = nodes[p]
        if node.left is None:
            node.left, node.left_w = nodes[c], w
        elif node.right is None:
            node.right, node.right_w = nodes[c], w
        else:
            raise ValueError(f"node {p} already has two children")
    return nodes[root]

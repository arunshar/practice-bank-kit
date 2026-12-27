"""f057: preorder traversal of a rooted tree that leaves out the marked nodes."""

from __future__ import annotations

from typing import Dict, Hashable, Iterable, Iterator, List, Optional, Sequence, Set, Tuple

Label = Hashable
Edge = Tuple[Label, Label]
Children = Dict[Label, List[Label]]


def _read_edge(edge: Edge) -> Edge:
    """Unpack one pair and reject malformed ones."""
    try:
        first, second = edge
    except (TypeError, ValueError):
        raise ValueError(f"an edge needs exactly two labels: {edge!r}") from None
    if first is None or second is None:
        raise ValueError("None is not a label")
    if first == second:
        raise ValueError(f"self-loop at {first!r}")
    return first, second


def _check_invalid(invalid: Iterable[Label], children: Children) -> Set[Label]:
    marked = set(invalid)
    for label in marked:
        if label not in children:
            raise ValueError(f"invalid label is not in the tree: {label!r}")
    return marked


def _build(
    edges: Iterable[Edge], root: Optional[Label]
) -> Tuple[Optional[Label], Children]:
    """Return (root, ordered children of every node) for parent-to-child edges."""
    children: Children = {}
    has_parent: Set[Label] = set()
    for edge in edges:
        parent, child = _read_edge(edge)
        if child in has_parent:
            raise ValueError(f"{child!r} has two parents or a repeated edge")
        has_parent.add(child)
        children.setdefault(parent, []).append(child)
        children.setdefault(child, [])

    if not children:
        # No edges: the tree is empty, or it is the given root alone.
        return (None, {}) if root is None else (root, {root: []})

    tops = [label for label in children if label not in has_parent]
    if len(tops) != 1:
        raise ValueError(f"expected one root, found {len(tops)}")
    if root is not None and root != tops[0]:
        raise ValueError(f"{root!r} is not the root of these edges")

    # Every node has at most one parent, so the walk cannot repeat a node.
    # A cycle that sits apart from the root shows up as unreached nodes.
    reached = 0
    stack = [tops[0]]
    while stack:
        reached += 1
        stack.extend(children[stack.pop()])
    if reached != len(children):
        raise ValueError("the edges contain a cycle")
    return tops[0], children


def _walk(root: Optional[Label], children: Children, marked: Set[Label]) -> Iterator[Label]:
    """Yield the unmarked nodes in preorder with an explicit stack."""
    stack = [] if root is None else [root]
    while stack:
        node = stack.pop()
        if node not in marked:
            yield node
        # A marked node still pushes its children, so they appear in its place.
        # The push is reversed so that the first child is popped first.
        stack.extend(reversed(children[node]))


def preorder_without(
    edges: Iterable[Edge], invalid: Iterable[Label], root: Optional[Label] = None
) -> List[Label]:
    """Return the valid labels in preorder after the invalid nodes are removed.

    Each edge is (parent, child), and siblings follow the order of the edges.
    The children of an invalid node take its place under the nearest valid
    ancestor. Raise ValueError when the edges are not one rooted tree, when
    root is not its root, or when an invalid label is not in the tree.
    """
    return list(iter_preorder_without(edges, invalid, root))


def iter_preorder_without(
    edges: Iterable[Edge], invalid: Iterable[Label], root: Optional[Label] = None
) -> Iterator[Label]:
    """Return an iterator over the labels that preorder_without returns.

    Bad input raises ValueError at the call, before any label is requested.
    """
    top, children = _build(edges, root)
    marked = _check_invalid(invalid, children)
    return _walk(top, children, marked)


def preorder_without_undirected(
    edges: Iterable[Edge], root: Label, invalid: Iterable[Label]
) -> List[Label]:
    """Return the valid labels in preorder when the pairs have no direction.

    The children of a node are its neighbors other than its parent, in the
    order of their edges. Raise ValueError when the edges are not one
    connected tree that contains root, or when an invalid label is unknown.
    """
    if root is None:
        raise ValueError("a root is required")
    neighbors: Children = {root: []}
    edge_count = 0
    for edge in edges:
        a, b = _read_edge(edge)
        neighbors.setdefault(a, []).append(b)
        neighbors.setdefault(b, []).append(a)
        edge_count += 1
    # A connected graph with n nodes and n - 1 edges is a tree.
    if edge_count != len(neighbors) - 1:
        raise ValueError("the edges do not form one tree")

    children: Children = {root: []}
    stack = [root]
    while stack:
        node = stack.pop()
        for other in neighbors[node]:
            if other not in children:  # skips the parent, which is known already
                children[other] = []
                children[node].append(other)
                stack.append(other)
    if len(children) != len(neighbors):
        raise ValueError("the edges do not form one connected tree")
    return list(_walk(root, children, _check_invalid(invalid, children)))


def promoted_tree(
    edges: Iterable[Edge], invalid: Iterable[Label], root: Optional[Label] = None
) -> Tuple[List[Label], Children]:
    """Return (tops, children) for the tree that is left.

    tops lists the valid nodes without a valid ancestor. children maps every
    valid node to the ordered list of its new children, and a leaf maps to an
    empty list. Errors are the same as in preorder_without.
    """
    top, original = _build(edges, root)
    marked = _check_invalid(invalid, original)
    tops: List[Label] = []
    children: Children = {}
    # Each entry carries the list that the node joins if it is valid.
    stack: List[Tuple[Label, List[Label]]] = [] if top is None else [(top, tops)]
    while stack:
        node, siblings = stack.pop()
        if node not in marked:
            siblings.append(node)
            siblings = children[node] = []
        stack.extend((child, siblings) for child in reversed(original[node]))
    return tops, children


def preorder_smallest_first(
    edges: Iterable[Edge], invalid: Iterable[Label], root: Optional[Label] = None
) -> List[Label]:
    """Return the preorder of the tree that is left, smallest siblings first.

    The labels are compared after the children of invalid nodes have moved up,
    and the tops are sorted in the same way. Errors are the same as in
    preorder_without.
    """
    tops, children = promoted_tree(edges, invalid, root)
    order: List[Label] = []
    stack = sorted(tops, reverse=True)
    while stack:
        node = stack.pop()
        order.append(node)
        stack.extend(sorted(children[node], reverse=True))
    return order


def preorder_from_links(
    first_child: Sequence[int],
    next_sibling: Sequence[int],
    parent: Sequence[int],
    invalid_flags: Sequence[bool],
    root: int,
) -> List[int]:
    """Return the valid nodes in preorder for a tree stored in link arrays.

    Nodes are 0 to n - 1, and -1 means that a link is absent. invalid_flags[v]
    is true when node v is invalid. Only a constant amount of memory is used
    besides the input and the result. Raise ValueError for bad links.
    """
    n = len(parent)
    if not len(first_child) == len(next_sibling) == len(invalid_flags) == n:
        raise ValueError("the arrays have different lengths")
    if n == 0 and root == -1:
        return []
    if not 0 <= root < n:
        raise ValueError("the root is out of range")
    for v in range(n):
        for link in (first_child[v], next_sibling[v], parent[v]):
            if not -1 <= link < n:
                raise ValueError(f"node {v} has a link out of range")
        if first_child[v] != -1 and parent[first_child[v]] != v:
            raise ValueError(f"node {v} and its first child disagree")
        if next_sibling[v] != -1 and parent[next_sibling[v]] != parent[v]:
            raise ValueError(f"node {v} and its next sibling disagree")
    if parent[root] != -1 or next_sibling[root] != -1:
        raise ValueError("the root has a parent or a sibling")

    order: List[int] = []
    visited = 0
    node = root
    while node != -1:
        visited += 1
        if visited > n:
            raise ValueError("the sibling links contain a cycle")
        if not invalid_flags[node]:
            order.append(node)
        if first_child[node] != -1:
            node = first_child[node]
            continue
        # Climb until some node on the path has a sibling to the right.
        while node != -1 and next_sibling[node] == -1:
            node = parent[node]
        if node != -1:
            node = next_sibling[node]
    if visited != n:
        raise ValueError("the root does not reach every node")
    return order

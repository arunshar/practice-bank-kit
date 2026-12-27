"""b075: count the paths in an N-ary tree whose values add up to a target.

A downward path is a non-empty run of nodes in which each next node is a child of the one
before it. No function here uses recursion, so a very deep tree does not hit Python's
recursion limit (1000 frames by default). No function changes the tree.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Sequence
from typing import Any, Optional


class Node:
    """A tree node with an integer value and any number of children."""

    def __init__(self, val: int, children: Optional[Iterable[Optional["Node"]]] = None):
        self.val = val
        self.children = [] if children is None else list(children)


class BinaryNode:
    """A binary tree node with an integer value."""

    def __init__(self, val: int, left: Optional["BinaryNode"] = None,
                 right: Optional["BinaryNode"] = None):
        self.val = val
        self.left = left
        self.right = right


def _nary_children(node: Node) -> Iterator[Node]:
    """Yield the children from left to right. A None entry means that no child is there."""
    return (child for child in node.children if child is not None)


def _binary_children(node: BinaryNode) -> Iterator[BinaryNode]:
    return (child for child in (node.left, node.right) if child is not None)


def _count_downward(root: Any, target: int, children_of: Callable[[Any], Iterator[Any]]) -> int:
    """Depth-first search with a counter of the prefix sums on the current root-to-node branch.

    The prefix sum of a node is the sum from the root down to that node. A path that ends at
    a node has the sum `prefix - earlier`, where `earlier` is the prefix just above its start.
    """
    if root is None:
        return 0
    total = 0
    live = {0: 1}  # the empty prefix lets a path start at the root
    # Each frame holds a prefix sum and an iterator over the children not visited yet.
    # The first frame stands for the empty prefix above the root.
    frames: list[tuple[int, Iterator[Any]]] = [(0, iter((root,)))]
    while frames:
        above, children = frames[-1]
        node = next(children, None)
        if node is None:
            # This subtree is finished, so its prefix must not be seen by another branch.
            frames.pop()
            live[above] -= 1
            if live[above] == 0:
                del live[above]  # keeps the counter at the size of one branch
            continue
        prefix = above + node.val
        # Look up first and insert second. Otherwise target 0 would match an empty path.
        total += live.get(prefix - target, 0)
        live[prefix] = live.get(prefix, 0) + 1
        frames.append((prefix, children_of(node)))
    return total


def path_sum(root: Optional[Node], target: int) -> int:
    """Base problem: Return the number of downward paths that add up to target."""
    return _count_downward(root, target, _nary_children)


count_paths = path_sum  # a second name for the same function


def count_paths_binary(root: Optional[BinaryNode], target: int) -> int:
    """Variant 1: Return the number of downward paths that add up to target."""
    return _count_downward(root, target, _binary_children)


def count_root_to_leaf(root: Optional[Node], target: int) -> int:
    """Variant 2: Return the number of root-to-leaf paths that add up to target."""
    if root is None:
        return 0
    total = 0
    stack = [(root, root.val)]
    while stack:
        node, running = stack.pop()
        is_leaf = True
        for child in _nary_children(node):
            is_leaf = False
            stack.append((child, running + child.val))
        if is_leaf and running == target:
            total += 1
    return total


def list_paths(root: Optional[Node], target: int) -> list[list[int]]:
    """Variant 3: Return the values on every matching downward path.

    The paths are grouped by their last node in preorder. Paths with the same last node are
    listed from the longest to the shortest.
    """
    if root is None:
        return []
    found: list[list[int]] = []
    branch: list[int] = []  # values from the root to the current node
    # starts[p] lists each depth d such that the d values above depth d add up to p.
    starts: dict[int, list[int]] = {0: [0]}
    frames: list[tuple[int, Iterator[Node]]] = [(0, iter((root,)))]
    while frames:
        above, children = frames[-1]
        node = next(children, None)
        if node is None:
            frames.pop()
            starts[above].pop()  # the last entry is the deepest one, so it is this node's own
            if not starts[above]:
                del starts[above]
            if branch:  # the first frame has no node of its own
                branch.pop()
            continue
        prefix = above + node.val
        branch.append(node.val)
        for depth in starts.get(prefix - target, ()):
            found.append(branch[depth:])
        starts.setdefault(prefix, []).append(len(branch))
        frames.append((prefix, _nary_children(node)))
    return found


def count_turning_paths(root: Optional[Node], target: int) -> int:
    """Variant 4: Return the number of paths, with at most one turn, that add up to target.

    Each path has one top node w. With P(x) as the prefix sum of x, the path between u and v
    has the sum P(u) + P(v) - 2 * P(w) + w.val. Every subtree keeps a counter of its prefix
    sums, and the counters of the smaller child subtrees are merged into the largest one.
    """
    if root is None:
        return 0
    # List every parent before its children. Reading the list backwards does the reverse.
    order: list[tuple[int, int, int]] = []  # (value, prefix sum, index of the parent in order)
    stack = [(root, 0, 0)]  # the root's parent index is never used
    while stack:
        node, above, parent = stack.pop()
        index = len(order)
        prefix = above + node.val
        order.append((node.val, prefix, parent))
        for child in _nary_children(node):
            stack.append((child, prefix, index))

    total = 0
    # merged[i] holds (number of nodes, counter of prefix sums) for each finished child of i.
    merged: list[list[tuple[int, dict[int, int]]]] = [[] for _ in order]
    for index in range(len(order) - 1, -1, -1):
        value, prefix, parent = order[index]
        groups = merged[index]
        merged[index] = []  # frees the memory of the child lists
        size = 1 + sum(count for count, _ in groups)
        largest = max(range(len(groups)), key=lambda i: groups[i][0], default=None)
        counter = {} if largest is None else groups[largest][1]
        # P(u) + P(v) must equal this number when the top of the path is the current node.
        need = target + 2 * prefix - value
        if value == target:
            total += 1  # the path that holds only this node
        total += counter.get(need - prefix, 0)  # this node is one end of the path
        counter[prefix] = counter.get(prefix, 0) + 1
        for i, (_, small) in enumerate(groups):
            if i == largest:
                continue
            # Count the whole group before it is merged, so both ends never share a child.
            for other, times in small.items():
                total += times * counter.get(need - other, 0)
            for other, times in small.items():
                counter[other] = counter.get(other, 0) + times
        if index:
            merged[parent].append((size, counter))
    return total


def build_tree(values: Sequence[int], parents: Sequence[Optional[int]]) -> Optional[Node]:
    """Warm-up: build a tree in which parents[i] is the index of node i's parent.

    The root has the parent None. Children keep the order of their indices. Raises ValueError
    when the lists do not describe exactly one tree.
    """
    if len(values) != len(parents):
        raise ValueError("values and parents must have the same length")
    if not values:
        return None
    nodes = [Node(value) for value in values]
    root: Optional[Node] = None
    for index, parent in enumerate(parents):
        if parent is None:
            if root is not None:
                raise ValueError("there is more than one root")
            root = nodes[index]
            continue
        # A negative index would silently count from the end, and True would mean index 1.
        if not isinstance(parent, int) or isinstance(parent, bool) or not 0 <= parent < len(nodes):
            raise ValueError(f"node {index} has a bad parent index: {parent!r}")
        nodes[parent].children.append(nodes[index])
    if root is None:
        raise ValueError("there is no root")
    # Each node has at most one parent, so a node that the root cannot reach is on or below a cycle.
    reached = 0
    stack = [root]
    while stack:
        node = stack.pop()
        reached += 1
        stack.extend(node.children)
    if reached != len(nodes):
        raise ValueError("the parent links contain a cycle")
    return root

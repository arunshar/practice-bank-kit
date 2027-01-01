"""f001: tree height after deleting nodes, then minimum deletions.

A tree is a dict that maps every node label to the label of its parent. The
root maps to None. An empty dict is the empty tree.
"""

from __future__ import annotations

import heapq
from typing import Dict, Hashable, Iterable, List, NamedTuple, Optional, Sequence, Set, Tuple

Label = Hashable
ParentMap = Dict[Label, Optional[Label]]

NODES = "nodes"
EDGES = "edges"


# ---------------------------------------------------------------- input forms


def parents_from_edges(edges: Iterable[Tuple[Label, Label]], root: Label) -> ParentMap:
    """Return the parent map of a tree given as (parent, child) pairs.

    The root is named separately, so a tree with one node has no pairs.
    Raise ValueError when the pairs do not form one tree under the root.
    """
    parent: ParentMap = {root: None}
    for upper, lower in edges:
        if lower == root:
            raise ValueError("the root cannot be a child")
        if lower in parent:
            raise ValueError(f"node {lower!r} has two parents")
        parent[lower] = upper
    _analyze(parent)
    return parent


def parents_from_list(parent_list: Sequence[int]) -> ParentMap:
    """Return the parent map of a tree given as a parent list.

    Entry i holds the parent of node i, and the root holds -1.
    Raise ValueError for any other index outside the list, or for a list that
    is not one tree.
    """
    size = len(parent_list)
    parent: ParentMap = {}
    for node, upper in enumerate(parent_list):
        if upper < -1 or upper >= size:
            raise ValueError(f"parent {upper!r} of node {node} is out of range")
        parent[node] = None if upper == -1 else upper
    _analyze(parent)
    return parent


def parents_from_level_order(values: Sequence[Optional[Label]]) -> ParentMap:
    """Return the parent map of a binary tree given level by level.

    None marks a missing child, and a missing node has no entries for its own
    children. An empty list, or a list of only None, is the empty tree.
    Raise ValueError for a repeated label or for a value with no parent.
    """
    parent: ParentMap = {}
    slots: List[Optional[Label]] = [None]  # the parent that owns each open slot
    next_slot = 0
    for value in values:
        if next_slot == len(slots):
            if value is None:
                continue
            raise ValueError(f"value {value!r} has no parent")
        upper = slots[next_slot]
        next_slot += 1
        if value is None:
            continue
        if value in parent:
            raise ValueError(f"label {value!r} is repeated")
        parent[value] = upper
        slots.extend((value, value))
    return parent


# ------------------------------------------------------------- shared helpers


class _Tree(NamedTuple):
    order: List[Label]  # every parent comes before its children
    children: Dict[Label, List[Label]]
    depth: Dict[Label, int]  # the root has depth 0
    levels: Dict[Label, int]  # nodes on the longest downward path, a leaf has 1


def _analyze(parent: ParentMap) -> _Tree:
    """Validate the tree and compute the facts that every task needs."""
    if not parent:
        return _Tree([], {}, {}, {})
    if None in parent:
        raise ValueError("None marks the missing parent of the root, so it cannot be a label")
    children: Dict[Label, List[Label]] = {node: [] for node in parent}
    roots: List[Label] = []
    for node, upper in parent.items():
        if upper is None:
            roots.append(node)
        elif upper not in children:
            raise ValueError(f"parent {upper!r} of node {node!r} is unknown")
        else:
            children[upper].append(node)
    if len(roots) != 1:
        raise ValueError(f"expected one root, found {len(roots)}")

    order = [roots[0]]
    depth = {roots[0]: 0}
    for node in order:  # the list grows while we walk it
        for child in children[node]:
            depth[child] = depth[node] + 1
            order.append(child)
    if len(order) != len(parent):
        raise ValueError("some nodes form a cycle and never reach the root")

    levels: Dict[Label, int] = {}
    for node in reversed(order):
        levels[node] = 1 + max((levels[child] for child in children[node]), default=0)
    return _Tree(order, children, depth, levels)


def _check_unit(unit: str) -> None:
    if unit not in (NODES, EDGES):
        raise ValueError(f"unit must be {NODES!r} or {EDGES!r}")


def _node_budget(limit: int, unit: str, tree: _Tree, keep_root: bool) -> int:
    """Turn the caller's limit into a number of nodes per path."""
    _check_unit(unit)
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a non-negative integer")
    budget = limit if unit == NODES else limit + 1
    if keep_root and tree.order and budget < 1:
        raise ValueError("a kept root already has height 1, so limit 0 cannot be met")
    return budget


# ------------------------------------------------------------------ base task


def remaining_height(
    parent: ParentMap,
    deleted: Iterable[Label],
    unit: str = NODES,
    keep_root: bool = False,
) -> int:
    """Return the height that is left after the given nodes are deleted.

    With unit NODES, the height is the number of surviving nodes on the best
    path, and it is 0 when nothing survives. With unit EDGES it is one less, so
    it is -1 when nothing survives.
    Raise ValueError for an unknown label or unit, for a map that is not one
    tree, or for a deleted root when keep_root is true.
    """
    _check_unit(unit)
    tree = _analyze(parent)
    gone = set(deleted)
    for label in gone:
        if label not in parent:
            raise ValueError(f"deleted node {label!r} is not in the tree")
    if keep_root and tree.order and tree.order[0] in gone:
        raise ValueError("the root cannot be deleted")

    height: Dict[Label, int] = {}
    for node in reversed(tree.order):
        below = max((height[child] for child in tree.children[node]), default=0)
        # A deleted node passes its best child through and adds nothing.
        height[node] = below + (node not in gone)
    in_nodes = height[tree.order[0]] if tree.order else 0
    return in_nodes if unit == NODES else in_nodes - 1


# --------------------------------------------------------- follow-ups 1 and 2


def min_deletions(
    parent: ParentMap,
    limit: int,
    unit: str = NODES,
    keep_root: bool = False,
) -> int:
    """Return the fewest deletions that leave height <= limit.

    The arguments and the errors are those of min_deletion_set.
    """
    return len(min_deletion_set(parent, limit, unit, keep_root))


def min_deletion_set(
    parent: ParentMap,
    limit: int,
    unit: str = NODES,
    keep_root: bool = False,
) -> Set[Label]:
    """Return a smallest set of nodes whose deletion leaves height <= limit.

    Any smallest set is a correct answer. With keep_root, the root is never in
    the set. Raise ValueError for a negative limit, or when a kept root alone
    is already higher than the limit.
    """
    tree = _analyze(parent)
    budget = _node_budget(limit, unit, tree, keep_root)
    if not keep_root:
        return {node for node in tree.order if tree.levels[node] > budget}
    # The kept root uses one level, so each child subtree gets one level less.
    return {node for node in tree.order[1:] if tree.levels[node] > budget - 1}


# --------------------------------------------------------- follow-ups 3 and 5


def _deletion_costs(tree: _Tree) -> Tuple[Dict[Label, int], int]:
    """Price each deletion so that one sum ranks by count, then by depth.

    The price is big - depth. All depths together are below big, so a set with
    fewer nodes is cheaper, and among equal sizes the deeper set is cheaper.
    """
    big = 1 + sum(tree.depth.values())
    return {node: big - tree.depth[node] for node in tree.order}, big


def deepest_min_deletion_set(
    parent: ParentMap,
    limit: int,
    unit: str = NODES,
    keep_root: bool = False,
) -> Set[Label]:
    """Return a smallest deletion set with the largest sum of node depths.

    Depth is measured in edges from the root of the original tree. Any set that
    ties on both the size and the depth sum is a correct answer. The arguments
    and the errors are those of min_deletion_set.
    """
    tree = _analyze(parent)
    budget = _node_budget(limit, unit, tree, keep_root)
    if not tree.order:
        return set()
    price, _ = _deletion_costs(tree)
    root = tree.order[0]

    # cost[v][b]: cheapest deletions in v's subtree so that every surviving
    # path inside it has at most b nodes. A budget of levels[v] or more costs 0,
    # so the row stops there. drop[v][b] remembers whether v was deleted.
    cost: Dict[Label, List[int]] = {}
    drop: Dict[Label, bytearray] = {}
    for node in reversed(tree.order):
        size = min(budget, tree.levels[node]) + 1
        below = [0] * size  # below[b]: total cost of all children at budget b
        for child in tree.children[node]:
            for b, value in enumerate(cost.pop(child)):
                below[b] += value
        row = [0] * size
        choice = bytearray(size)
        for b in range(size):
            delete = price[node] + below[b]
            if b >= 1 and (below[b - 1] <= delete or (keep_root and node == root)):
                row[b] = below[b - 1]
            else:
                row[b] = delete
                choice[b] = 1
        cost[node] = row
        drop[node] = choice

    result: Set[Label] = set()
    room = {root: budget}
    for node in tree.order:
        b = min(room.pop(node), tree.levels[node])
        if drop[node][b]:
            result.add(node)
        else:
            b -= 1
        for child in tree.children[node]:
            room[child] = b
    return result


def deepest_min_deletion_totals(
    parent: ParentMap,
    limit: int,
    unit: str = NODES,
    keep_root: bool = False,
) -> Tuple[int, int]:
    """Return (size, depth sum) of the answer to deepest_min_deletion_set.

    The arguments and the errors are those of min_deletion_set. The function
    should stay fast on a long chain with a large limit.
    """
    tree = _analyze(parent)
    budget = _node_budget(limit, unit, tree, keep_root)
    if not tree.order:
        return (0, 0)
    price, big = _deletion_costs(tree)
    root = tree.order[0]

    # gains[v] holds, as negated numbers in a heap, how much each extra level of
    # budget saves inside v's subtree. The savings never grow with the budget.
    gains: Dict[Label, List[int]] = {}
    for node in reversed(tree.order):
        merged: List[int] = []
        for child in tree.children[node]:
            other = gains.pop(child)
            if len(other) > len(merged):
                merged, other = other, merged
            # Sibling subtrees share a budget: i-th saving adds to i-th saving.
            pairs = [heapq.heappop(merged) + heapq.heappop(other) for _ in range(len(other))]
            for value in pairs:
                heapq.heappush(merged, value)
        if not (keep_root and node == root):
            heapq.heappush(merged, -price[node])
        gains[node] = merged

    total = sum(price.values())
    if keep_root:
        total -= price[root]
        budget -= 1
    cheapest = total + sum(heapq.nsmallest(min(budget, len(gains[root])), gains[root]))
    count = -(-cheapest // big)  # cheapest = count * big - depth_sum
    return (count, count * big - cheapest)

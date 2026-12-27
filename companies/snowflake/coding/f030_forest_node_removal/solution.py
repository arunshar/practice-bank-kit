"""f030: delete nodes from a forest that is stored as a parent array.

parent[i] is the parent of node i, and a root satisfies parent[i] == i.
"""

from typing import Iterable, List, Sequence


# ---------------------------------------------------------------- helpers

def _is_index(value: object, size: int) -> bool:
    """Return True when value is a real integer in range(size)."""
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and 0 <= value < size
    )


def _check_node(node: object, size: int) -> None:
    # A negative number would silently index from the end of the list.
    if not _is_index(node, size):
        raise ValueError(f"node {node!r} is not in the range 0 to {size - 1}")


def _check_forest(parent: Sequence[int]) -> None:
    if not is_valid_forest(parent):
        raise ValueError("parent does not describe a valid forest")


def _compact(new_parent_old_ids: Sequence[int], removed: Sequence[bool]) -> List[int]:
    """Drop the removed nodes and renumber the survivors in order.

    new_parent_old_ids[i] is the repaired parent of survivor i, still in the
    old numbering. It must itself be a survivor.
    """
    new_id = [-1] * len(removed)
    next_id = 0
    for old, gone in enumerate(removed):
        if not gone:
            new_id[old] = next_id
            next_id += 1
    return [
        new_id[new_parent_old_ids[old]]
        for old, gone in enumerate(removed)
        if not gone
    ]


# ----------------------------------------------------------- public API

def delete_node(parent: Sequence[int], node: int) -> List[int]:
    """Return the parent array after deleting node.

    Each direct child of node becomes a root. Survivors keep their relative
    order and are numbered from 0 without gaps. The input is not changed.
    Raise ValueError for an invalid node number or an invalid forest.
    """
    _check_node(node, len(parent))
    _check_forest(parent)
    result = []
    for child, old_parent in enumerate(parent):
        if child == node:
            continue
        # Repair in the OLD numbering first, then renumber once.
        repaired = child if old_parent == node else old_parent
        result.append(repaired - (repaired > node))
    return result


def delete_node_keep_ancestry(parent: Sequence[int], node: int) -> List[int]:
    """Return the parent array after deleting node.

    Each direct child of node becomes a child of node's parent. If node is a
    root, each direct child becomes a root. Survivors keep their relative
    order and are numbered from 0 without gaps. The input is not changed.
    Raise ValueError for an invalid node number or an invalid forest.
    """
    _check_node(node, len(parent))
    _check_forest(parent)
    grandparent = parent[node]
    node_is_root = grandparent == node
    result = []
    for child, old_parent in enumerate(parent):
        if child == node:
            continue
        repaired = old_parent
        if old_parent == node:
            repaired = child if node_is_root else grandparent
        result.append(repaired - (repaired > node))
    return result


def delete_subtree(parent: Sequence[int], node: int) -> List[int]:
    """Return the parent array after deleting node and all its descendants.

    Survivors keep their relative order and are numbered from 0 without gaps.
    The input is not changed. Raise ValueError for an invalid node number or
    an invalid forest.
    """
    _check_node(node, len(parent))
    _check_forest(parent)
    children: List[List[int]] = [[] for _ in parent]
    for child, old_parent in enumerate(parent):
        if child != old_parent:
            children[old_parent].append(child)
    removed = [False] * len(parent)
    stack = [node]  # an explicit stack, because a chain can be very deep
    while stack:
        current = stack.pop()
        removed[current] = True
        stack.extend(children[current])
    # A survivor's parent also survives, so no parent needs a repair.
    return _compact(parent, removed)


def _mark_removed(size: int, nodes: Iterable[int]) -> List[bool]:
    removed = [False] * size
    for node in nodes:
        _check_node(node, size)
        removed[node] = True
    return removed


def delete_nodes(parent: Sequence[int], nodes: Iterable[int]) -> List[int]:
    """Return the parent array after deleting every node in nodes.

    All numbers in nodes refer to the original numbering, and repeats count
    once. A survivor whose parent was deleted becomes a root. Survivors keep
    their relative order and are numbered from 0 without gaps. The input is
    not changed. Raise ValueError for an invalid node number or an invalid
    forest.
    """
    removed = _mark_removed(len(parent), nodes)
    _check_forest(parent)
    repaired = [i if removed[p] else p for i, p in enumerate(parent)]
    return _compact(repaired, removed)


def delete_nodes_keep_ancestry(
    parent: Sequence[int], nodes: Iterable[int]
) -> List[int]:
    """Return the parent array after deleting every node in nodes.

    All numbers in nodes refer to the original numbering, and repeats count
    once. A survivor whose parent was deleted becomes a child of its nearest
    surviving ancestor, or a root if it has none. Survivors keep their
    relative order and are numbered from 0 without gaps. The input is not
    changed. Raise ValueError for an invalid node number or an invalid forest.
    """
    removed = _mark_removed(len(parent), nodes)
    _check_forest(parent)
    no_ancestor = -1
    # For a removed node: its nearest surviving ancestor, once it is known.
    answer = {}
    for start, gone in enumerate(removed):
        if not gone:
            continue
        path = []
        current = start
        while True:
            if not removed[current]:
                found = current
                break
            if current in answer:
                found = answer[current]
                break
            path.append(current)
            if parent[current] == current:
                found = no_ancestor
                break
            current = parent[current]
        for visited in path:
            answer[visited] = found
    repaired = list(parent)
    for child, old_parent in enumerate(parent):
        if not removed[child] and removed[old_parent]:
            found = answer[old_parent]
            repaired[child] = child if found == no_ancestor else found
    return _compact(repaired, removed)


def is_valid_forest(parent: Sequence[int]) -> bool:
    """Return True when parent describes a forest, and False otherwise.

    Every entry must be an integer from 0 to len(parent) - 1, and following
    parents from any node must end at a node that is its own parent.
    An empty array is a valid forest.
    """
    size = len(parent)
    if not all(_is_index(p, size) for p in parent):
        return False
    # 0 = not seen, 1 = on the walk in progress, 2 = known to reach a root.
    state = [0] * size
    for start in range(size):
        path = []
        current = start
        while state[current] == 0:
            state[current] = 1
            path.append(current)
            if parent[current] == current:
                break
            current = parent[current]
        else:
            # The walk ran into a seen node. State 1 means it met itself.
            if state[current] == 1:
                return False
        for visited in path:
            state[visited] = 2
    return True


def delete_node_in_place(parent: List[int], node: int) -> None:
    """Delete node from the given list and return None.

    The list ends up equal to what delete_node would return. Raise ValueError
    for an invalid node number or an entry out of range, and leave the list
    unchanged in that case. Cycles are not detected.
    """
    size = len(parent)
    _check_node(node, size)
    if not all(_is_index(p, size) for p in parent):
        raise ValueError("parent holds an entry that is out of range")
    write = 0
    for child in range(size):  # write <= child, so no unread entry is lost
        if child == node:
            continue
        old_parent = parent[child]
        repaired = child if old_parent == node else old_parent
        parent[write] = repaired - (repaired > node)
        write += 1
    parent.pop()

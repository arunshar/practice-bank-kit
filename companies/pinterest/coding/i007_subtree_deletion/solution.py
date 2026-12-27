"""Delete a subtree in a parent-index forest and compact the array.

parent[i] is the index of the parent of node i. A root points to itself.
A deleted slot holds DELETED.
"""

from __future__ import annotations

from typing import Any, Iterable, Sequence

DELETED: int = -1


def _check_entries(parent: Sequence[int]) -> None:
    """Raise ValueError on a bad entry. Uses no memory that grows with n."""
    n = len(parent)
    for i, p in enumerate(parent):
        if type(p) is not int:  # this also rejects bool
            raise ValueError(f"entry {i} is not an integer: {p!r}")
        if p == DELETED:
            continue
        if not 0 <= p < n:
            raise ValueError(f"entry {i} is out of range: {p}")
        if parent[p] == DELETED:
            raise ValueError(f"live node {i} has a deleted parent {p}")


def _build_children(parent: Sequence[int]) -> list[list[int]]:
    """Validate the whole forest and return the child list of every node."""
    _check_entries(parent)
    children: list[list[int]] = [[] for _ in parent]
    stack: list[int] = []  # starts with the roots
    live = 0
    for i, p in enumerate(parent):
        if p == DELETED:
            continue
        live += 1
        if p == i:
            stack.append(i)  # a root is not its own child
        else:
            children[p].append(i)

    # Every live node must hang from a root. A node on a cycle never does.
    reached = 0
    while stack:
        node = stack.pop()
        reached += 1
        stack.extend(children[node])
    if reached != live:
        raise ValueError("the parent links contain a cycle")
    return children


def _check_target(parent: Sequence[int], target: int) -> None:
    if type(target) is not int or not 0 <= target < len(parent):
        raise ValueError(f"target is not a valid index: {target!r}")
    if parent[target] == DELETED:
        raise ValueError(f"target {target} is already deleted")


def mark_subtree(parent: Sequence[int], target: int) -> list[int]:
    """Return a new list in which target and all its descendants are DELETED.

    Every other entry keeps its value. The input is not changed.
    Raise ValueError for an invalid forest or an invalid or deleted target.
    """
    return mark_subtrees(parent, [target])


def mark_subtrees(parent: Sequence[int], targets: Iterable[int]) -> list[int]:
    """Return a new list in which every target's subtree is DELETED.

    Targets may repeat, and one target may lie below another. Each target must
    be live in the input. An empty collection returns an equal copy.
    Raise ValueError for an invalid forest or an invalid or deleted target.
    """
    children = _build_children(parent)
    result = list(parent)
    stack: list[int] = []
    for target in targets:
        _check_target(parent, target)  # check against the untouched input
        stack.append(target)
    while stack:
        node = stack.pop()
        if result[node] == DELETED:
            continue  # an overlapping target already handled this subtree
        result[node] = DELETED
        stack.extend(children[node])
    return result


def mark_subtree_ordered(parent: Sequence[int], target: int) -> list[int]:
    """Return the same list as mark_subtree when parent[i] <= i for live nodes.

    The input is not changed. Raise ValueError when a live node has a parent
    with a larger index, and in every case where mark_subtree raises it.
    """
    _check_entries(parent)
    _check_target(parent, target)
    result = list(parent)
    for i, p in enumerate(parent):
        if p > i:
            raise ValueError(f"node {i} comes before its parent {p}")
        # The parent's answer is final because the parent comes first.
        if i == target or (p != DELETED and result[p] == DELETED):
            result[i] = DELETED
    return result


def compact_survivors(marked: Sequence[int]) -> list[int]:
    """Return only the surviving entries, in their original relative order.

    Each entry is the new position of that node's parent, so a root holds its
    own new position. The input is not changed.
    Raise ValueError for an invalid forest.
    """
    _build_children(marked)  # used here only for its validation
    old_to_new = [DELETED] * len(marked)
    next_index = 0
    for old, p in enumerate(marked):
        if p != DELETED:
            old_to_new[old] = next_index
            next_index += 1
    # A parent may sit after its child, so the table must be complete first.
    return [old_to_new[p] for p in marked if p != DELETED]


def compact_forest(marked: Sequence[int]) -> list[int]:
    """Return a list of the same length with the survivors first.

    The survivors keep their relative order and hold their parents' new
    positions. Every remaining slot at the end holds DELETED.
    The input is not changed. Raise ValueError for an invalid forest.
    """
    survivors = compact_survivors(marked)
    return survivors + [DELETED] * (len(marked) - len(survivors))


def delete_subtree(parent: Sequence[int], target: int) -> list[int]:
    """Return the compacted, same-length list after deleting target's subtree.

    Raise ValueError in every case where mark_subtree raises it.
    """
    return compact_forest(mark_subtree(parent, target))


def compact_with_payload(
    marked: Sequence[int], payload: Sequence[Any]
) -> tuple[list[int], list[Any]]:
    """Return (compact_forest(marked), payload moved in the same way).

    payload[i] belongs to node i. Payload slots of the suffix hold None.
    Raise ValueError for an invalid forest or when the lengths differ.
    """
    if len(marked) != len(payload):
        raise ValueError("marked and payload must have the same length")
    compacted = compact_forest(marked)
    kept = [item for p, item in zip(marked, payload) if p != DELETED]
    return compacted, kept + [None] * (len(marked) - len(kept))


def compact_in_place(marked: list[int]) -> int:
    """Turn marked itself into compact_forest(marked) and return the number
    of survivors.

    The caller promises that the links have no cycle. Raise ValueError for a
    bad entry or a live node with a deleted parent, and then change nothing.
    """
    _check_entries(marked)
    n = len(marked)

    # Pass 1: a live slot holds (its own new index) * n + (old parent).
    survivors = 0
    for i in range(n):
        if marked[i] != DELETED:
            marked[i] += survivors * n
            survivors += 1

    # Pass 2: replace the old parent by the parent's new index. The high part
    # stays, because later children still need it.
    for i in range(n):
        if marked[i] != DELETED:
            own_new, old_parent = divmod(marked[i], n)
            marked[i] = own_new * n + marked[old_parent] // n

    # Pass 3: slide the low parts left, then clear the tail.
    write = 0
    for i in range(n):
        if marked[i] != DELETED:
            marked[write] = marked[i] % n
            write += 1
    for i in range(write, n):
        marked[i] = DELETED
    return survivors

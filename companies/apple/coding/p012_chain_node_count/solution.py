"""Count the nodes in a chain when you hold only one of its nodes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

NULL_ID = -1  # The ID that means "no node" in the array form.


# eq=False keeps comparison by identity. repr=False avoids printing the chain.
@dataclass(eq=False, repr=False)
class Node:
    """One node of a chain. A missing neighbor is None."""

    left: Optional[Node] = None
    right: Optional[Node] = None


def count_nodes(start: Optional[Node]) -> int:
    """Return the number of nodes in the chain that contains start.

    The start node may be anywhere in the chain. Return 0 when start is None.
    The chain has no ring, and it must not be changed.
    """
    if start is None:
        return 0

    total = 1  # The start node itself.

    node = start.left
    while node is not None:
        total += 1
        node = node.left

    # Begin again next to the start node, so that it is not counted twice.
    node = start.right
    while node is not None:
        total += 1
        node = node.right

    return total


def count_chain_or_ring(start: Optional[Node]) -> int:
    """Return the number of nodes in the chain or ring that contains start.

    Return 0 when start is None. Raise ValueError when a followed link is not
    returned by the neighbor. The nodes must not be changed.
    """
    if start is None:
        return 0

    total = 1
    node = start
    while node.right is not None:
        following = node.right
        if following.left is not node:
            raise ValueError("a right link is not returned by its neighbor")
        if following is start:
            return total  # A full lap has seen every node of the ring.
        total += 1
        node = following

    # The right side ended, so this is a chain. Count the left side.
    node = start
    while node.left is not None:
        following = node.left
        if following.right is not node:
            raise ValueError("a left link is not returned by its neighbor")
        total += 1
        node = following

    return total


def _check_id(node_id: int, size: int) -> None:
    """Raise ValueError unless node_id is NULL_ID or an index below size."""
    if isinstance(node_id, bool) or not isinstance(node_id, int):
        raise ValueError(f"node ID must be an integer, got {node_id!r}")
    # Without this check, -2 would silently read from the end of the list.
    if not NULL_ID <= node_id < size:
        raise ValueError(f"node ID {node_id} is out of range")


def _count_one_side(
    links: Sequence[int], back_links: Sequence[int], start: int
) -> int:
    """Count the nodes strictly on one side of start, following links."""
    size = len(links)
    count = 0
    node = start
    while True:
        following = links[node]
        _check_id(following, size)
        if following == NULL_ID:
            return count
        # Check the type first, because True == 1 and 1.0 == 1 in Python.
        _check_id(back_links[following], size)
        if back_links[following] != node:
            raise ValueError(f"nodes {node} and {following} disagree on a link")
        if following == start:
            raise ValueError("the nodes form a ring")
        count += 1
        node = following


def count_nodes_from_arrays(
    left: Sequence[int], right: Sequence[int], start: int
) -> int:
    """Return the number of nodes in the chain that contains node ID start.

    left[i] and right[i] are the neighbor IDs of node i, or NULL_ID. Return 0
    when start is NULL_ID. IDs that start cannot reach are not counted. Raise
    ValueError for arrays of different lengths, a bad ID, a followed link that
    the neighbor does not return, or a ring.
    """
    if len(left) != len(right):
        raise ValueError("left and right must have the same length")
    _check_id(start, len(left))  # The length is used only to check IDs.
    if start == NULL_ID:
        return 0
    return (
        1
        + _count_one_side(left, right, start)
        + _count_one_side(right, left, start)
    )

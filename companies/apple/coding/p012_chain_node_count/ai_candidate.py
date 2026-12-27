"""Count the nodes of a doubly linked chain from any one of its nodes.

The module supports linked Node objects, chains that may close into a ring, and
an array form in which each node is an integer ID. Every function runs in O(n)
time with O(1) extra space and leaves its input unchanged.
"""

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

    The start node may be at either end or anywhere between. Return 0 when
    start is None.
    """
    if start is None:
        return 0

    total = 1
    node = start.left
    while node is not None:
        total += 1
        node = node.left

    node = start.right
    while node is not None:
        total += 1
        node = node.right

    return total


def count_chain_or_ring(start: Optional[Node]) -> int:
    """Return the number of nodes in the chain or ring that contains start.

    Return 0 when start is None. Raise ValueError when a followed link is not
    returned by the neighbor.
    """
    if start is None:
        return 0

    total = 1
    node = start
    while node.right is not None:
        neighbor = node.right
        if neighbor is start:
            return total
        if neighbor.left is not node:
            raise ValueError("inconsistent link between a node and its right neighbor")
        total += 1
        node = neighbor

    node = start
    while node.left is not None:
        neighbor = node.left
        if neighbor.right is not node:
            raise ValueError("inconsistent link between a node and its left neighbor")
        total += 1
        node = neighbor

    return total


def _validate_id(node_id: int, size: int) -> None:
    """Raise ValueError unless node_id is NULL_ID or a valid index."""
    if not isinstance(node_id, int):
        raise ValueError(f"node ID must be an integer, got {node_id!r}")
    if node_id < NULL_ID or node_id >= size:
        raise ValueError(f"node ID {node_id} is out of range")


def _walk(links: Sequence[int], back_links: Sequence[int], start: int) -> int:
    """Count the nodes on one side of start by following links to the end."""
    size = len(links)
    visited = {start}
    count = 0
    node = start
    while True:
        neighbor = links[node]
        _validate_id(neighbor, size)
        if neighbor == NULL_ID:
            return count
        if neighbor in visited:
            raise ValueError("the nodes form a ring")
        _validate_id(back_links[neighbor], size)
        if back_links[neighbor] != node:
            raise ValueError(f"nodes {node} and {neighbor} disagree on their link")
        visited.add(neighbor)
        count += 1
        node = neighbor


def count_nodes_from_arrays(
    left: Sequence[int], right: Sequence[int], start: int
) -> int:
    """Return the number of nodes in the chain that contains node ID start.

    left[i] and right[i] are the neighbor IDs of node i, or NULL_ID. Return 0
    when start is NULL_ID. Raise ValueError for arrays of different lengths, an
    invalid ID, a followed link that the neighbor does not return, or a ring.
    """
    if len(left) != len(right):
        raise ValueError("left and right must have the same length")
    _validate_id(start, len(left))
    if start == NULL_ID:
        return 0
    return 1 + _walk(left, right, start) + _walk(right, left, start)

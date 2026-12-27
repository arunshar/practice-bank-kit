"""Consistent hashing ring with weighted nodes, replica lookup and transfer planning.

The ring keeps its points in one sorted list, so a lookup is a binary search.
"""

from __future__ import annotations

import hashlib
from bisect import bisect_left, insort
from typing import Callable, Iterable, Optional

DEFAULT_RING_SIZE = 2**32


def _require_positive_int(value: object, name: str) -> None:
    """Raise ValueError unless value is an integer of at least 1."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


def stable_position(text: str, ring_size: int = DEFAULT_RING_SIZE) -> int:
    """Map text to a position in 0 .. ring_size - 1, identically on every machine."""
    _require_positive_int(ring_size, "ring_size")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return int(digest, 16) % ring_size


class HashRing:
    """A circle of positions on which each key belongs to the next node clockwise."""

    def __init__(
        self,
        nodes: Iterable[str] = (),
        *,
        ring_size: int = DEFAULT_RING_SIZE,
        hash_fn: Optional[Callable[[str], int]] = None,
        points_per_node: int = 1,
    ) -> None:
        """Create a ring that holds the given nodes, each with weight 1."""
        _require_positive_int(ring_size, "ring_size")
        _require_positive_int(points_per_node, "points_per_node")
        self._ring_size = ring_size
        self._points_per_node = points_per_node
        self._hash_fn = hash_fn
        # Both lists stay sorted. Points are (position, node) pairs, so nodes
        # that share a position are ordered by name.
        self._nodes: list[str] = []
        self._points: list[tuple[int, str]] = []
        for node in nodes:
            self.add_node(node)

    def add_node(self, node: str, weight: int = 1) -> None:
        """Place node on the ring with weight * points_per_node positions."""
        for label in self._labels(node, weight):
            self._points.append((self._position(label), node))
        self._points.sort()
        insort(self._nodes, node)

    def remove_node(self, node: str) -> None:
        """Take node and all of its positions off the ring."""
        if node not in self._nodes:
            raise ValueError(f"unknown node: {node!r}")
        self._points = [point for point in self._points if point[1] != node]
        self._nodes.remove(node)

    def get_node(self, key: str) -> Optional[str]:
        """Return the owner of key, or None when the ring is empty."""
        return self.owner_at(self._position(key))

    def owner_at(self, position: int) -> Optional[str]:
        """Return the owner of position, or None when the ring is empty."""
        self._check_position(position)
        if not self._points:
            return None
        return self._points[self._successor(position)][1]

    def nodes(self) -> list[str]:
        """Return the node names in ascending order."""
        return self._nodes

    def get_nodes(self, key: str, count: int) -> list[str]:
        """Return the first count different nodes met clockwise from key."""
        _require_positive_int(count, "count")
        position = self._position(key)
        if not self._points:
            return []
        start = self._successor(position)
        replicas: list[str] = []
        seen: set[str] = set()
        for step in range(min(count, len(self._points))):
            node = self._points[(start + step) % len(self._points)][1]
            if node not in seen:
                seen.add(node)
                replicas.append(node)
        return replicas

    def owned_positions(self) -> dict[str, int]:
        """Return the number of ring positions that each node owns."""
        owned = dict.fromkeys(self._nodes, 0)
        if not self._points:
            return owned
        previous = self._points[-1][0] - self._ring_size
        for position, node in self._points:
            owned[node] += position - previous
            previous = position
        return owned

    def moves_if_added(self, node: str, weight: int = 1) -> list[tuple[int, int, str]]:
        """Return the arcs (first, last, old_owner) that node would take over."""
        new_points = {(self._position(label), node) for label in self._labels(node, weight)}
        if not self._points:
            return []
        merged = sorted(self._points + sorted(new_points))
        moves: list[tuple[int, int, str]] = []
        previous = merged[-1][0] - self._ring_size
        for position, name in merged:
            if name == node and position != previous:
                first = (previous + 1) % self._ring_size
                moves.append((first, position, self._points[self._successor(position)][1]))
            previous = position
        return moves

    def _successor(self, position: int) -> int:
        """Return the index of the first point at or after position, with wrapping."""
        return bisect_left(self._points, (position, "")) % len(self._points)

    def _labels(self, node: str, weight: int) -> list[str]:
        """Validate a new node and return the labels to hash for its positions."""
        if not isinstance(node, str) or not node or "#" in node:
            raise ValueError(f"node must be a non-empty string without '#': {node!r}")
        if node in self._nodes:
            raise ValueError(f"node already present: {node!r}")
        _require_positive_int(weight, "weight")
        extra = range(1, weight * self._points_per_node)
        return [node] + [f"{node}#{i}" for i in extra]

    def _position(self, text: str) -> int:
        """Hash text and check that the result lies on the ring."""
        if not isinstance(text, str):
            raise ValueError(f"expected a string, got {text!r}")
        if self._hash_fn is None:
            return stable_position(text, self._ring_size)
        position = self._hash_fn(text)
        self._check_position(position)
        return position

    def _check_position(self, position: object) -> None:
        """Raise ValueError unless position is an integer on the ring."""
        valid = isinstance(position, int) and not isinstance(position, bool)
        if not valid or not 0 <= position < self._ring_size:
            raise ValueError(
                f"position must be an integer in 0 .. {self._ring_size - 1}, got {position!r}"
            )

"""A consistent hashing ring that assigns string keys to named nodes."""

from __future__ import annotations

import hashlib
from bisect import bisect_left
from typing import Callable, Iterable, Optional

DEFAULT_RING_SIZE = 2**32


def stable_position(text: str, ring_size: int = DEFAULT_RING_SIZE) -> int:
    """Return the default position of text, from 0 to ring_size - 1.

    The same arguments give the same result in every process and on every
    machine. Raise ValueError if ring_size is not a positive integer.
    """
    _require_positive_int(ring_size, "ring_size")
    # hash() is salted per process for strings, so two servers would disagree.
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return int.from_bytes(digest, "big") % ring_size


def _require_positive_int(value: object, name: str) -> None:
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


class HashRing:
    """Assign string keys to named nodes placed on a circle of positions."""

    def __init__(
        self,
        nodes: Iterable[str] = (),
        *,
        ring_size: int = DEFAULT_RING_SIZE,
        hash_fn: Optional[Callable[[str], int]] = None,
        points_per_node: int = 1,
    ) -> None:
        """Create a ring that holds the given nodes, each with weight 1.

        ring_size is the number of positions, which are 0 .. ring_size - 1.
        hash_fn maps a string to a position. When it is None, the ring uses
        stable_position with this ring_size.
        points_per_node is the number of positions for a node of weight 1.
        Raise ValueError for a bad size, a bad point count, or a bad or
        repeated node name.
        """
        _require_positive_int(ring_size, "ring_size")
        _require_positive_int(points_per_node, "points_per_node")
        self._ring_size = ring_size
        self._points_per_node = points_per_node
        if hash_fn is None:
            hash_fn = lambda text: stable_position(text, ring_size)  # noqa: E731
        self._hash_fn = hash_fn
        self._nodes: set[str] = set()
        # Sorted (position, node) pairs. Equal positions are ordered by name,
        # so the tie rule does not depend on the order of the add calls.
        self._points: list[tuple[int, str]] = []
        for node in nodes:
            self.add_node(node)

    # ----- base problem -------------------------------------------------

    def add_node(self, node: str, weight: int = 1) -> None:
        """Add node, giving it weight * points_per_node positions.

        Raise ValueError if the name is not a non-empty string, contains
        '#', or is already present, or if weight is not a positive integer.
        A call that raises leaves the ring unchanged.
        """
        new_points = self._points_for(node, weight)  # validates before any change
        self._points.extend(new_points)
        # Timsort detects the long sorted prefix, so this is close to one merge.
        self._points.sort()
        self._nodes.add(node)

    def remove_node(self, node: str) -> None:
        """Remove node and all of its positions.

        Raise ValueError if node is not present.
        """
        if node not in self._nodes:
            raise ValueError(f"unknown node: {node!r}")
        self._points = [point for point in self._points if point[1] != node]
        self._nodes.remove(node)

    def get_node(self, key: str) -> Optional[str]:
        """Return the node that owns key, or None when the ring is empty."""
        return self.owner_at(self._position(key))

    def owner_at(self, position: int) -> Optional[str]:
        """Return the node that owns position, or None when the ring is empty.

        Raise ValueError if position is not an integer in 0 .. ring_size - 1.
        """
        self._check_position(position)
        if not self._points:
            return None
        return self._points[self._first_index(position)][1]

    def nodes(self) -> list[str]:
        """Return the node names in ascending order."""
        return sorted(self._nodes)

    # ----- variants -----------------------------------------------------

    def get_nodes(self, key: str, count: int) -> list[str]:
        """Return the first count distinct nodes met clockwise from key.

        The first entry equals get_node(key). Return every node when count
        exceeds the number of nodes, and [] when the ring is empty. Raise
        ValueError if count is not a positive integer.
        """
        _require_positive_int(count, "count")
        position = self._position(key)
        wanted = min(count, len(self._nodes))
        found: list[str] = []
        seen: set[str] = set()
        if wanted == 0:
            return found
        index = self._first_index(position)
        # Every node has at least one point, so one lap finds them all.
        while len(found) < wanted:
            node = self._points[index][1]
            if node not in seen:
                seen.add(node)
                found.append(node)
            index = (index + 1) % len(self._points)
        return found

    def owned_positions(self) -> dict[str, int]:
        """Return how many ring positions each node owns.

        Every node appears, even when it owns 0 positions. The counts add up
        to ring_size when the ring has at least one node.
        """
        owned = {node: 0 for node in self._nodes}
        if not self._points:
            return owned
        # The point before the first one is the last one, one lap earlier.
        previous = self._points[-1][0] - self._ring_size
        for position, node in self._points:
            # A tied later name adds 0 here, because previous == position.
            owned[node] += position - previous
            previous = position
        return owned

    def moves_if_added(self, node: str, weight: int = 1) -> list[tuple[int, int, str]]:
        """Return the arcs that would change owner if node were added.

        Each entry is (first, last, old_owner). Both ends are included, and
        first > last means that the arc passes position 0. There is one entry
        per position of the new node that wins an arc, in ascending order of
        last. The ring is not changed. Return [] when the ring is empty.
        Raise ValueError in the same cases as add_node.
        """
        new_points = self._points_for(node, weight)
        if not self._points:
            return []
        merged = sorted(self._points + new_points)
        moves: list[tuple[int, int, str]] = []
        previous = merged[-1][0] - self._ring_size
        for position, name in merged:
            if name == node and position != previous:
                old_owner = self._points[self._first_index(position)][1]
                moves.append(((previous + 1) % self._ring_size, position, old_owner))
            previous = position
        return moves

    # ----- helpers ------------------------------------------------------

    def _first_index(self, position: int) -> int:
        """Index of the first point at or after position, wrapping to 0."""
        # "" sorts before every valid name, so a point exactly at position is
        # included and the smallest tied name is the one found.
        return bisect_left(self._points, (position, "")) % len(self._points)

    def _check_position(self, position: object) -> None:
        if (
            isinstance(position, bool)
            or not isinstance(position, int)
            or not 0 <= position < self._ring_size
        ):
            raise ValueError(
                f"position must be an integer in 0 .. {self._ring_size - 1}, "
                f"got {position!r}"
            )

    def _position(self, text: str) -> int:
        if not isinstance(text, str):
            raise ValueError(f"expected a string, got {text!r}")
        position = self._hash_fn(text)
        self._check_position(position)
        return position

    def _points_for(self, node: str, weight: int) -> list[tuple[int, str]]:
        """Validate a new node and return its sorted, distinct points."""
        if not isinstance(node, str) or not node or "#" in node:
            raise ValueError(f"node must be a non-empty string without '#': {node!r}")
        if node in self._nodes:
            raise ValueError(f"node already present: {node!r}")
        _require_positive_int(weight, "weight")
        count = weight * self._points_per_node
        # The first point uses the bare name. Banning '#' in names keeps
        # "a" + "#1" from meeting a node that is really called "a#1".
        labels = [node] + [f"{node}#{i}" for i in range(1, count)]
        return sorted({(self._position(label), node) for label in labels})

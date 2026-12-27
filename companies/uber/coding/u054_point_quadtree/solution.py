"""u054: Quadtree for location points with range query."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from typing import Any, Hashable, Iterable

Entry = tuple[float, float, Any]  # (x, y, data)

_NUMBER = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?")
_INTEGER = re.compile(r"[0-9]+")


def _check_coordinate(value: object) -> None:
    """Accept a finite int or float. bool is a subclass of int, so exclude it."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"a coordinate must be a number, got {value!r}")
    try:
        finite = math.isfinite(value)
    except OverflowError:  # an integer that is too large for a float
        finite = False
    if not finite:
        raise ValueError("a coordinate must be finite")


def _check_count(name: str, value: object, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


@dataclass(frozen=True)
class Rect:
    """An axis-aligned rectangle. All four edges belong to it.

    Raises ValueError when a value is not a finite number or a minimum is
    greater than its maximum. A rectangle may have zero width or height.
    """

    min_x: float
    min_y: float
    max_x: float
    max_y: float

    def __post_init__(self) -> None:
        for value in (self.min_x, self.min_y, self.max_x, self.max_y):
            _check_coordinate(value)
        if self.min_x > self.max_x or self.min_y > self.max_y:
            raise ValueError("a minimum must not be greater than its maximum")

    def contains(self, x: float, y: float) -> bool:
        """Return True when (x, y) is inside the rectangle or on an edge."""
        return self.min_x <= x <= self.max_x and self.min_y <= y <= self.max_y

    def intersects(self, other: "Rect") -> bool:
        """Return True when the rectangles share at least one point."""
        return (
            self.min_x <= other.max_x
            and other.min_x <= self.max_x
            and self.min_y <= other.max_y
            and other.min_y <= self.max_y
        )


# ---------------------------------------------------------------- base problem


class _Node:
    """One cell. `children` is None while the cell is a leaf."""

    __slots__ = ("cell", "level", "stacks", "size", "children")

    def __init__(self, cell: Rect, level: int) -> None:
        self.cell = cell
        self.level = level
        # Location -> payloads stored there, in insertion order.
        self.stacks: dict[tuple[float, float], list[Any]] = {}
        self.size = 0  # number of payloads in this leaf
        self.children: list[_Node] | None = None


def _middle(low: float, high: float) -> float:
    """Midpoint, kept inside [low, high]. Halving first avoids overflow."""
    return min(max(low / 2 + high / 2, low), high)


def _child_index(cell: Rect, x: float, y: float) -> int:
    """Pick one quadrant. A point on a middle line goes left or down."""
    right = x > _middle(cell.min_x, cell.max_x)
    upper = y > _middle(cell.min_y, cell.max_y)
    return int(right) + 2 * int(upper)


class QuadTree:
    """Store points with payloads and report those inside a rectangle.

    `boundary` is the root cell. A cell splits into four when it holds more
    than `capacity` points, unless it is already `max_depth` levels below the
    root. Raises ValueError for a bad capacity (< 1) or max_depth (< 0).
    """

    def __init__(self, boundary: Rect, capacity: int = 4, max_depth: int = 30) -> None:
        if not isinstance(boundary, Rect):
            raise ValueError("boundary must be a Rect")
        _check_count("capacity", capacity, 1)
        _check_count("max_depth", max_depth, 0)
        self._capacity = capacity
        self._max_depth = max_depth
        self._root = _Node(boundary, 0)
        self._size = 0

    def __len__(self) -> int:
        """Return the number of stored points, repeated points included."""
        return self._size

    def insert(self, x: float, y: float, data: Any) -> bool:
        """Store a point and return True.

        Return False and store nothing when the point is outside the boundary.
        Raise ValueError when x or y is not a finite number.
        """
        _check_coordinate(x)
        _check_coordinate(y)
        if not self._root.cell.contains(x, y):
            return False
        node = self._path_to_leaf(x, y)[-1]
        node.stacks.setdefault((x, y), []).append(data)
        node.size += 1
        self._size += 1
        # One new point can overfill one leaf only. After a split, at most one
        # child can still be too full, so this loop follows a single path.
        while self._load(node) > self._capacity and self._can_split(node):
            self._split(node)
            node = node.children[_child_index(node.cell, x, y)]
        return True

    def query(self, area: Rect) -> list[Entry]:
        """Return every stored (x, y, data) inside `area`, in any order.

        A point on an edge of `area` counts as inside.
        """
        if not isinstance(area, Rect):
            raise ValueError("area must be a Rect")
        found: list[Entry] = []
        pending = [self._root]
        while pending:
            node = pending.pop()
            if not node.cell.intersects(area):
                continue
            if node.children is not None:
                pending.extend(node.children)
                continue
            for (x, y), payloads in node.stacks.items():
                if area.contains(x, y):
                    found.extend((x, y, data) for data in payloads)
        return found

    def remove(self, x: float, y: float, data: Any) -> bool:
        """Delete one stored point equal to (x, y, data) and return True.

        Return False when there is no such point. After the call, the cells
        are the same as if the deleted point had never been inserted.
        """
        _check_coordinate(x)
        _check_coordinate(y)
        if not self._root.cell.contains(x, y):
            return False
        path = self._path_to_leaf(x, y)
        leaf = path.pop()
        payloads = leaf.stacks.get((x, y), [])
        if data not in payloads:
            return False
        payloads.remove(data)
        if not payloads:
            del leaf.stacks[(x, y)]
        leaf.size -= 1
        self._size -= 1
        # Undo splits that are no longer needed, from the bottom up.
        while path and self._merge(path.pop()):
            pass
        return True

    def depth(self) -> int:
        """Return how many levels the deepest cell is below the root cell."""
        deepest = 0
        pending = [self._root]
        while pending:
            node = pending.pop()
            deepest = max(deepest, node.level)
            pending.extend(node.children or ())
        return deepest

    # ---- helpers

    def _load(self, node: _Node) -> int:
        """The number that is compared with the capacity."""
        return node.size

    def _path_to_leaf(self, x: float, y: float) -> list[_Node]:
        node = self._root
        path = [node]
        while node.children is not None:
            node = node.children[_child_index(node.cell, x, y)]
            path.append(node)
        return path

    def _can_split(self, node: _Node) -> bool:
        """Stop at the depth cap, or when floats have no value in between."""
        cell = node.cell
        return node.level < self._max_depth and (
            cell.min_x < _middle(cell.min_x, cell.max_x) < cell.max_x
            or cell.min_y < _middle(cell.min_y, cell.max_y) < cell.max_y
        )

    def _split(self, node: _Node) -> None:
        cell, level = node.cell, node.level + 1
        mid_x = _middle(cell.min_x, cell.max_x)
        mid_y = _middle(cell.min_y, cell.max_y)
        children = [  # the order matches _child_index
            _Node(Rect(cell.min_x, cell.min_y, mid_x, mid_y), level),
            _Node(Rect(mid_x, cell.min_y, cell.max_x, mid_y), level),
            _Node(Rect(cell.min_x, mid_y, mid_x, cell.max_y), level),
            _Node(Rect(mid_x, mid_y, cell.max_x, cell.max_y), level),
        ]
        for (x, y), payloads in node.stacks.items():
            child = children[_child_index(cell, x, y)]
            child.stacks[(x, y)] = payloads
            child.size += len(payloads)
        node.children = children
        node.stacks = {}
        node.size = 0

    def _merge(self, node: _Node) -> bool:
        """Turn `node` back into a leaf if its points fit. Report success."""
        children = node.children or []
        if any(child.children is not None for child in children):
            return False
        if sum(self._load(child) for child in children) > self._capacity:
            return False
        for child in children:
            node.stacks.update(child.stacks)
            node.size += child.size
        node.children = None
        return True


def solve(text: str) -> str:
    """Run the INSERT and QUERY lines and return one JSON array per query.

    Each array holds [x, y, data] items sorted by data, then x, then y. The
    arrays are joined with newlines. Raise ValueError for malformed input.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) < 2:
        raise ValueError("the boundary line and the operation count are required")
    header = lines[0].split()
    if len(header) != 5:
        raise ValueError("the first line needs four numbers and a capacity")
    boundary = Rect(*(_parse_number(token) for token in header[:4]))
    tree = QuadTree(boundary, _parse_integer(header[4]))
    if _parse_integer(lines[1]) != len(lines) - 2:
        raise ValueError("the operation count does not match the input")

    output: list[str] = []
    for line in lines[2:]:
        parts = line.split(maxsplit=3)
        if parts[0] == "INSERT" and len(parts) == 4:
            x, y = _parse_number(parts[1]), _parse_number(parts[2])
            if not tree.insert(x, y, parts[3]):
                raise ValueError(f"the point is outside the boundary: {line!r}")
        elif parts[0] == "QUERY" and len(line.split()) == 5:
            area = Rect(*(_parse_number(token) for token in line.split()[1:]))
            found = sorted(tree.query(area), key=lambda p: (p[2], p[0], p[1]))
            output.append(json.dumps(found))
        else:
            raise ValueError(f"unknown operation: {line!r}")
    return "\n".join(output)


def _parse_number(token: str) -> float:
    if not _NUMBER.fullmatch(token):
        raise ValueError(f"not a decimal number: {token!r}")
    # Adding 0.0 turns -0.0 into 0.0. The two are equal but print differently.
    return float(token) + 0.0


def _parse_integer(token: str) -> int:
    if not _INTEGER.fullmatch(token):
        raise ValueError(f"not a non-negative integer: {token!r}")
    return int(token)


# ------------------------------------------- variant 1: many points on one spot


class LocationQuadTree(QuadTree):
    """A QuadTree whose capacity counts different locations in a cell.

    Any number of points at one location count once towards `capacity`.
    """

    def _load(self, node: _Node) -> int:
        return len(node.stacks)


# --------------------------------------------- variant 2: all points known early


class _Block:
    """A group of points with its bounding box, split in two when large."""

    __slots__ = ("box", "level", "points", "halves")

    def __init__(self, points: list[Entry], level: int) -> None:
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        self.box = Rect(min(xs), min(ys), max(xs), max(ys))
        self.level = level
        self.points = points
        self.halves: list[_Block] = []


class BalancedPoints:
    """A fixed set of (x, y, data) points that answers rectangle queries.

    For n points, depth() is the smallest d with n <= capacity * 2**d,
    wherever the points lie. Raises ValueError for a bad point or capacity.
    """

    def __init__(self, points: Iterable[Entry], capacity: int = 4) -> None:
        _check_count("capacity", capacity, 1)
        entries = [(x, y, data) for x, y, data in points]
        for x, y, _ in entries:
            _check_coordinate(x)
            _check_coordinate(y)
        self._root = _Block(entries, 0) if entries else None
        self._depth = 0
        pending = [self._root] if self._root else []
        while pending:
            block = pending.pop()
            self._depth = max(self._depth, block.level)
            if len(block.points) <= capacity:
                continue
            axis = block.level % 2  # x on even levels, y on odd levels
            ordered = sorted(block.points, key=lambda p: p[axis])
            half = len(ordered) // 2
            block.halves = [
                _Block(ordered[:half], block.level + 1),
                _Block(ordered[half:], block.level + 1),
            ]
            block.points = []
            pending.extend(block.halves)

    def query(self, area: Rect) -> list[Entry]:
        """Return every (x, y, data) inside `area` or on its edge, any order."""
        if not isinstance(area, Rect):
            raise ValueError("area must be a Rect")
        found: list[Entry] = []
        pending = [self._root] if self._root else []
        while pending:
            block = pending.pop()
            if block.box.intersects(area):
                found.extend(p for p in block.points if area.contains(p[0], p[1]))
                pending.extend(block.halves)
        return found

    def depth(self) -> int:
        """Return how many levels the deepest group is below the full set."""
        return self._depth


# ---------------------------------------------------- variant 3: moving drivers


class MovingPoints:
    """The latest position of each id, with rectangle queries."""

    def __init__(self, boundary: Rect, capacity: int = 4, max_depth: int = 30) -> None:
        self._tree = QuadTree(boundary, capacity, max_depth)
        self._places: dict[Hashable, tuple[float, float]] = {}

    def update(self, point_id: Hashable, x: float, y: float) -> bool:
        """Place a new id, or move a known id, and return True.

        Return False and change nothing when (x, y) is outside the boundary.
        """
        old_place = self._places.get(point_id)
        if not self._tree.insert(x, y, point_id):
            return False
        # The insert came first, so a rejected position keeps the old one.
        if old_place is not None:
            self._tree.remove(*old_place, point_id)
        self._places[point_id] = (x, y)
        return True

    def remove(self, point_id: Hashable) -> bool:
        """Forget an id. Return False when the id is unknown."""
        if point_id not in self._places:
            return False
        self._tree.remove(*self._places.pop(point_id), point_id)
        return True

    def query(self, area: Rect) -> list[tuple[float, float, Hashable]]:
        """Return (x, y, id) for every id inside `area` or on its edge."""
        return self._tree.query(area)

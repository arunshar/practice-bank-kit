"""u014: build a quad tree from a square grid, and rebuild the grid from the tree."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, Union

Value = Union[bool, int, None]


@dataclass
class Node:
    """One square region of the grid.

    val is the shared value of a leaf. isLeaf says whether the region is one
    uniform block. The four children are None on a leaf.
    """

    val: Value
    isLeaf: bool
    topLeft: Optional["Node"] = None
    topRight: Optional["Node"] = None
    bottomLeft: Optional["Node"] = None
    bottomRight: Optional["Node"] = None


def construct(grid: Sequence[Sequence[int]]) -> Node:
    """Return the root of the quad tree of an n by n grid of 0 and 1.

    A leaf has val True for 1 and False for 0. Every internal node has
    val False. Raise ValueError when the grid is empty, is not square, has a
    side that is not a power of 2, or holds a value other than 0 and 1.
    """
    _check_square(grid)
    if any(cell not in (0, 1) for row in grid for cell in row):
        raise ValueError("every cell must be 0 or 1")
    return _build(grid, bool, False)


def construct_values(grid: Sequence[Sequence[int]]) -> Node:
    """Return the root of the quad tree of an n by n grid of any integers.

    A leaf has val equal to the integer that fills its region. Every internal
    node has val None. Raise ValueError when the grid is empty, is not square, has a
    side that is not a power of 2, or holds a value that is not an integer.
    """
    _check_square(grid)
    if any(not isinstance(cell, int) for row in grid for cell in row):
        raise ValueError("every cell must be an integer")
    return _build(grid, int, None)


def rebuild_grid(root: Node, side: int) -> List[List[int]]:
    """Return the side by side grid of integers that the tree describes.

    The tree may come from construct or from construct_values. Raise
    ValueError when side is not a power of 2, when the tree has an internal
    node on a single cell, when an internal node lacks a child, or when a leaf
    has no value.
    """
    _check_side(side)
    grid = [[0] * side for _ in range(side)]

    def paint(node: Optional[Node], top: int, left: int, size: int) -> None:
        if node is None:
            raise ValueError("an internal node must have four children")
        if node.isLeaf:
            if node.val is None:
                raise ValueError("a leaf must have a value")
            fill = [int(node.val)] * size
            for row in range(top, top + size):
                grid[row][left:left + size] = fill
            return
        if size == 1:
            raise ValueError("the tree is too deep for this side")
        half = size // 2
        paint(node.topLeft, top, left, half)
        paint(node.topRight, top, left + half, half)
        paint(node.bottomLeft, top + half, left, half)
        paint(node.bottomRight, top + half, left + half, half)

    paint(root, 0, 0, side)
    return grid


def _check_side(side: int) -> None:
    # A power of 2 has exactly one set bit, so side & (side - 1) clears it to 0.
    if side < 1 or side & (side - 1):
        raise ValueError("the side must be a power of 2")


def _check_square(grid: Sequence[Sequence[int]]) -> None:
    _check_side(len(grid))
    if any(len(row) != len(grid) for row in grid):
        raise ValueError("the grid must be square")


def _build(
    grid: Sequence[Sequence[int]],
    leaf_value: Callable[[int], Value],
    internal_value: Value,
) -> Node:
    """Build children first, then merge four equal leaves into one leaf."""

    def build(top: int, left: int, size: int) -> Node:
        if size == 1:
            return Node(leaf_value(grid[top][left]), True)
        half = size // 2
        children = (
            build(top, left, half),
            build(top, left + half, half),
            build(top + half, left, half),
            build(top + half, left + half, half),
        )
        first = children[0]
        # isLeaf must be checked too, because an internal node also has a val.
        if all(child.isLeaf and child.val == first.val for child in children):
            return first  # This leaf now stands for the whole square.
        return Node(internal_value, False, *children)

    return build(0, 0, len(grid))

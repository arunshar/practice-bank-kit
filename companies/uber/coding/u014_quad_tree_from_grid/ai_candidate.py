"""Quad tree construction for square grids, with the inverse operation.

construct handles binary grids, construct_values handles arbitrary integers, and
rebuild_grid turns a tree back into a grid. Construction works bottom-up, so
every cell is read once and an n by n grid takes O(n^2) time.
"""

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
    """Build the quad tree of a binary grid.

    Leaves hold True or False, and internal nodes hold False. Raises ValueError
    for a grid that is empty, not square, not a power of 2 in size, or not binary.
    """
    _validate_shape(grid)
    for row in grid:
        if any(cell not in (0, 1) for cell in row):
            raise ValueError("grid cells must be 0 or 1")
    return _build(grid, 0, 0, len(grid), bool, False)


def construct_values(grid: Sequence[Sequence[int]]) -> Node:
    """Build the quad tree of a grid of arbitrary integers.

    Leaves hold the integer of their region, and internal nodes hold None. Raises
    ValueError for a badly shaped grid or a cell that is not an integer.
    """
    _validate_shape(grid)
    for row in grid:
        if any(not isinstance(cell, int) for cell in row):
            raise ValueError("grid cells must be integers")
    return _build(grid, 0, 0, len(grid), int, None)


def rebuild_grid(root: Node, side: int) -> List[List[int]]:
    """Expand a quad tree into a side by side grid of integers.

    Raises ValueError for an invalid side or a malformed tree.
    """
    _validate_side(side)
    if root is None:
        raise ValueError("the tree has no root")
    if root.isLeaf:
        return [[_leaf_value(root)] * side] * side
    if side == 1:
        raise ValueError("an internal node cannot cover a single cell")

    grid = [[0] * side for _ in range(side)]

    def paint(node: Optional[Node], top: int, left: int, size: int) -> None:
        if node is None:
            raise ValueError("an internal node must have four children")
        if node.isLeaf:
            value = _leaf_value(node)
            for r in range(top, top + size):
                grid[r][left:left + size] = [value] * size
            return
        half = size // 2
        paint(node.topLeft, top, left, half)
        paint(node.topRight, top, left + half, half)
        paint(node.bottomLeft, top + half, left, half)
        paint(node.bottomRight, top + half, left + half, half)

    paint(root, 0, 0, side)
    return grid


def _leaf_value(node: Node) -> int:
    if node.val is None:
        raise ValueError("a leaf must have a value")
    return int(node.val)


def _validate_side(side: int) -> None:
    if side < 1 or side & (side - 1) != 0:
        raise ValueError("side must be a power of 2")


def _validate_shape(grid: Sequence[Sequence[int]]) -> None:
    n = len(grid)
    _validate_side(n)
    if any(len(row) != n for row in grid):
        raise ValueError("grid must be square")


def _build(
    grid: Sequence[Sequence[int]],
    top: int,
    left: int,
    size: int,
    to_value: Callable[[int], Value],
    internal_value: Value,
) -> Node:
    """Build the subtree of one region, merging uniform quarters into a leaf."""
    if size == 1:
        return Node(to_value(grid[top][left]), True)

    half = size // 2
    top_left = _build(grid, top, left, half, to_value, internal_value)
    top_right = _build(grid, top, left + half, half, to_value, internal_value)
    bottom_left = _build(grid, top + half, left, half, to_value, internal_value)
    bottom_right = _build(grid, top + half, left + half, half, to_value, internal_value)

    if top_left.isLeaf and top_left.val == top_right.val == bottom_left.val == bottom_right.val:
        return Node(top_left.val, True)
    return Node(internal_value, False, top_left, top_right, bottom_left, bottom_right)

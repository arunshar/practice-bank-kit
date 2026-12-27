"""Paths between labeled nodes in a Fibonacci tree, without building the tree.

Every function walks from the root to each of the two labels using only subtree
sizes, and then joins the two routes at the lowest common ancestor.
"""

from __future__ import annotations

from typing import Sequence


def _require_int(name: str, value: int, minimum: int) -> None:
    """Raise ValueError unless value is a plain integer >= minimum."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}, got {value}")


def _subtree_sizes(k: int) -> list[int]:
    """Return sizes, where sizes[i] is the node count of the tree of order i."""
    sizes = [0, 1]
    while len(sizes) <= k:
        sizes.append(1 + sizes[-1] + sizes[-2])
    return sizes


def _validated_sizes(k: int, start: int, end: int) -> list[int]:
    """Validate a query on the binary tree and return its size table."""
    _require_int("k", k, 1)
    _require_int("start", start, 1)
    _require_int("end", end, 1)
    sizes = _subtree_sizes(k)
    if max(start, end) > sizes[k]:
        raise ValueError(f"labels must be at most {sizes[k]}, got {start} and {end}")
    return sizes


def _common_prefix_length(first: Sequence, second: Sequence) -> int:
    """Return the length of the prefix that two root routes share."""
    return sum(a == b for a, b in zip(first, second))


def _join_routes(to_start: list[int], to_end: list[int]) -> list[int]:
    """Combine two root-to-node routes into one start-to-end path."""
    shared = _common_prefix_length(to_start, to_end)
    lca_index = shared - 1
    return to_start[lca_index:][::-1] + to_end[shared:]


def _preorder_route(sizes: list[int], k: int, target: int) -> tuple[list[int], list[str]]:
    """Return the labels and the turns on the way from the root to target."""
    label, order = 1, k
    labels, turns = [label], []
    while label != target:
        left_end = label + sizes[order - 1]
        if target <= left_end:
            label, order = label + 1, order - 1
            turns.append("Left")
        else:
            label, order = left_end + 1, order - 2
            turns.append("Right")
        labels.append(label)
    return labels, turns


def _inorder_route(sizes: list[int], k: int, target: int) -> list[int]:
    """Return the root-to-target labels when labels follow an inorder walk."""
    offset, order = 0, k
    label = offset + sizes[order - 1] + 1
    labels = [label]
    while label != target:
        if target < label:
            order -= 1
        else:
            offset, order = label, order - 2
        label = offset + sizes[order - 1] + 1
        labels.append(label)
    return labels


def _postorder_route(sizes: list[int], k: int, target: int) -> list[int]:
    """Return the root-to-target labels when labels follow a postorder walk."""
    offset, order = 0, k
    label = sizes[order]
    labels = [label]
    while label != target:
        left_end = offset + sizes[order - 1]
        if target <= left_end:
            order -= 1
        else:
            offset, order = left_end, order - 2
        label = offset + sizes[order]
        labels.append(label)
    return labels


def _level_widths(k: int) -> list[list[int]]:
    """Return widths, where widths[i][d] is the node count at depth d in order i."""
    widths = [[0] * k for _ in range(k + 1)]
    widths[1][0] = 1
    for order in range(2, k + 1):
        widths[order][0] = 1
        for depth in range(1, order):
            widths[order][depth] = widths[order - 1][depth - 1] + widths[order - 2][depth - 1]
    return widths


def _level_order_route(widths: list[list[int]], k: int, target: int) -> list[int]:
    """Return the root-to-target labels when labels go level by level."""
    # Locate the target: its depth, and its 0-based index within that level.
    index, depth = target - 1, 0
    while index >= widths[k][depth]:
        index -= widths[k][depth]
        depth += 1

    # skipped[d] counts the nodes at depth d to the left of the current subtree.
    skipped = [0] * (depth + 1)
    labels = [1]
    order, level_start = k, 1
    for level in range(1, depth + 1):
        left = widths[order - 1]
        in_left = left[depth - level]
        if index <= in_left:
            order -= 1
        else:
            index -= in_left
            for d in range(level, depth + 1):
                skipped[d] += left[d - level]
            order -= 2
        level_start += widths[k][level - 1]
        labels.append(level_start + skipped[level])
    return labels


def _multiway_sizes(k: int, max_children: int) -> list[int]:
    """Return the size table when a node has up to max_children children."""
    sizes = [0]
    window = 0
    for order in range(1, k + 1):
        sizes.append(1 + window)
        window += sizes[order]
        if order >= max_children:
            window -= sizes[order - max_children]
    return sizes


def _multiway_route(sizes: list[int], k: int, target: int) -> list[int]:
    """Return the root-to-target preorder labels in the multiway tree."""
    label, order = 1, k
    labels = [label]
    while label != target:
        label, order = label + 1, order - 1
        while target >= label + sizes[order]:
            label += sizes[order]
            order -= 1
        labels.append(label)
    return labels


def tree_size(k: int) -> int:
    """Return the number of nodes in the Fibonacci tree of order k (k >= 0)."""
    _require_int("k", k, 0)
    return _subtree_sizes(k)[k]


def fibonacci_tree_path(k: int, start: int, end: int) -> list[int]:
    """Return the preorder labels on the path from start to end, inclusive."""
    sizes = _validated_sizes(k, start, end)
    return _join_routes(
        _preorder_route(sizes, k, start)[0],
        _preorder_route(sizes, k, end)[0],
    )


def fibonacci_tree_directions(k: int, start: int, end: int) -> list[str]:
    """Return the "Up", "Left" and "Right" moves from start to end."""
    sizes = _validated_sizes(k, start, end)
    to_start = _preorder_route(sizes, k, start)[1]
    to_end = _preorder_route(sizes, k, end)[1]
    shared = _common_prefix_length(to_start, to_end)
    return ["Up"] * (len(to_start) - shared) + to_end[shared:]


def fibonacci_tree_path_inorder(k: int, start: int, end: int) -> list[int]:
    """Return the path from start to end when labels are in inorder."""
    sizes = _validated_sizes(k, start, end)
    return _join_routes(_inorder_route(sizes, k, start), _inorder_route(sizes, k, end))


def fibonacci_tree_path_postorder(k: int, start: int, end: int) -> list[int]:
    """Return the path from start to end when labels are in postorder."""
    sizes = _validated_sizes(k, start, end)
    return _join_routes(_postorder_route(sizes, k, start), _postorder_route(sizes, k, end))


def fibonacci_tree_path_level_order(k: int, start: int, end: int) -> list[int]:
    """Return the path from start to end when labels are in level order."""
    _validated_sizes(k, start, end)
    widths = _level_widths(k)
    return _join_routes(
        _level_order_route(widths, k, start),
        _level_order_route(widths, k, end),
    )


def multiway_fibonacci_tree_path(
    k: int, max_children: int, start: int, end: int
) -> list[int]:
    """Return the preorder path from start to end in the multiway tree.

    A root of order k has children of orders k-1, k-2, ..., k-max_children from
    left to right. Orders of 0 or less are empty.
    """
    _require_int("k", k, 1)
    _require_int("max_children", max_children, 1)
    sizes = _multiway_sizes(k, max_children)
    for name, label in (("start", start), ("end", end)):
        if not 1 <= label <= sizes[k]:
            raise ValueError(f"{name} must be between 1 and {sizes[k]}, got {label}")
    return _join_routes(_multiway_route(sizes, k, start), _multiway_route(sizes, k, end))

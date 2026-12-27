"""t006: Path between two labeled nodes in a Fibonacci tree.

The tree of order 0 is empty and the tree of order 1 is one node. The tree of
order k >= 2 has a left subtree of order k-1 and a right subtree of order k-2.
"""

from __future__ import annotations


# --------------------------------------------------------------------------
# Private helpers
# --------------------------------------------------------------------------

def _require_int(name: str, value: int, minimum: int) -> None:
    """Raise ValueError unless value is a plain int that is >= minimum."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}, got {value}")


def _sizes(k: int) -> list[int]:
    """Return a list whose entry i is the node count of the tree of order i."""
    sizes = [0, 1]
    for _ in range(2, k + 1):
        sizes.append(1 + sizes[-1] + sizes[-2])
    return sizes


def _checked_sizes(k: int, start: int, end: int) -> list[int]:
    """Validate a query and return the size table for it."""
    _require_int("k", k, 1)
    sizes = _sizes(k)
    _check_labels(sizes[k], start, end)
    return sizes


def _check_labels(node_count: int, start: int, end: int) -> None:
    for name, label in (("start", start), ("end", end)):
        _require_int(name, label, 1)
        if label > node_count:
            raise ValueError(f"{name}={label} is above the last label {node_count}")


def _shared_prefix_length(first: list, second: list) -> int:
    """Return how many leading items the two lists have in common."""
    length = 0
    for a, b in zip(first, second):
        if a != b:
            break
        length += 1
    return length


def _join(to_start: list[int], to_end: list[int]) -> list[int]:
    """Join two root-to-node label lists into the start-to-end path."""
    shared = _shared_prefix_length(to_start, to_end)
    # Both lists begin at the root, so shared >= 1. The last shared node is the
    # lowest common ancestor (LCA). The upward leg keeps it, and the downward
    # leg skips it, so it appears once.
    return to_start[shared - 1:][::-1] + to_end[shared:]


def _preorder_route(sizes: list[int], k: int, target: int) -> tuple[list[int], list[str]]:
    """Return the labels and the turns from the root to target (preorder)."""
    root, order = 1, k
    labels, turns = [root], []
    while root != target:
        last_left = root + sizes[order - 1]  # the left subtree ends here
        if target <= last_left:
            root, order = root + 1, order - 1
            turns.append("Left")
        else:
            root, order = last_left + 1, order - 2
            turns.append("Right")
        labels.append(root)
    return labels, turns


def _inorder_route(sizes: list[int], k: int, target: int) -> list[int]:
    """Return the labels from the root to target (inorder)."""
    before, order = 0, k  # "before" counts the labels ahead of this subtree
    labels = []
    while True:
        root = before + sizes[order - 1] + 1
        labels.append(root)
        if target == root:
            return labels
        if target < root:
            order -= 1
        else:
            before, order = root, order - 2


def _postorder_route(sizes: list[int], k: int, target: int) -> list[int]:
    """Return the labels from the root to target (postorder)."""
    before, order = 0, k
    labels = []
    while True:
        root = before + sizes[order]
        labels.append(root)
        if target == root:
            return labels
        last_left = before + sizes[order - 1]
        if target <= last_left:
            order -= 1
        else:
            before, order = last_left, order - 2


def _level_widths(k: int) -> list[list[int]]:
    """Return widths, where widths[i][d] counts depth-d nodes in order i."""
    widths = [[0] * k for _ in range(k + 1)]
    for order in range(1, k + 1):
        widths[order][0] = 1
        for depth in range(1, order):
            right = widths[order - 2][depth - 1] if order >= 2 else 0
            widths[order][depth] = widths[order - 1][depth - 1] + right
    return widths


def _level_order_route(widths: list[list[int]], k: int, target: int) -> list[int]:
    """Return the labels from the root to target (level order)."""
    # Step 1: find the depth of the target and its 0-based place on that level.
    place, depth = target - 1, 0
    while place >= widths[k][depth]:
        place -= widths[k][depth]
        depth += 1

    # Step 2: walk down. left_of[d] counts the depth-d nodes that lie to the
    # left of the current subtree. A right turn adds the skipped left subtree.
    left_of = [0] * (depth + 1)
    labels = []
    order, labels_above = k, 0
    for here in range(depth + 1):
        labels.append(labels_above + left_of[here] + 1)
        labels_above += widths[k][here]
        if here == depth:
            break
        in_left = widths[order - 1][depth - here - 1]
        if place < in_left:
            order -= 1
        else:
            place -= in_left
            for d in range(here + 1, depth + 1):
                left_of[d] += widths[order - 1][d - here - 1]
            order -= 2
    return labels


def _multiway_route(sizes: list[int], k: int, target: int) -> list[int]:
    """Return the labels from the root to target (preorder, many children)."""
    root, order = 1, k
    labels = [root]
    while root != target:
        # Skip whole child subtrees until one of them holds the target.
        child_root, child_order = root + 1, order - 1
        while target >= child_root + sizes[child_order]:
            child_root += sizes[child_order]
            child_order -= 1
        root, order = child_root, child_order
        labels.append(root)
    return labels


# --------------------------------------------------------------------------
# Public functions
# --------------------------------------------------------------------------

def tree_size(k: int) -> int:
    """Return the number of nodes in the Fibonacci tree of order k (k >= 0).

    Raise ValueError when k is negative or is not a plain integer.
    """
    _require_int("k", k, 0)
    return _sizes(k)[k]


def fibonacci_tree_path(k: int, start: int, end: int) -> list[int]:
    """Return the labels from start to end, both included (preorder labels).

    Raise ValueError when k < 1 or when a label is not in the tree.
    """
    sizes = _checked_sizes(k, start, end)
    to_start, _ = _preorder_route(sizes, k, start)
    to_end, _ = _preorder_route(sizes, k, end)
    return _join(to_start, to_end)


def fibonacci_tree_directions(k: int, start: int, end: int) -> list[str]:
    """Return the moves "Up", "Left" and "Right" from start to end.

    Labels are in preorder. The list is empty when start equals end. Raise
    ValueError when k < 1 or when a label is not in the tree.
    """
    sizes = _checked_sizes(k, start, end)
    _, to_start = _preorder_route(sizes, k, start)
    _, to_end = _preorder_route(sizes, k, end)
    shared = _shared_prefix_length(to_start, to_end)
    return ["Up"] * (len(to_start) - shared) + to_end[shared:]


def fibonacci_tree_path_inorder(k: int, start: int, end: int) -> list[int]:
    """Return the labels from start to end when labels are in inorder.

    Raise ValueError when k < 1 or when a label is not in the tree.
    """
    sizes = _checked_sizes(k, start, end)
    return _join(_inorder_route(sizes, k, start), _inorder_route(sizes, k, end))


def fibonacci_tree_path_postorder(k: int, start: int, end: int) -> list[int]:
    """Return the labels from start to end when labels are in postorder.

    Raise ValueError when k < 1 or when a label is not in the tree.
    """
    sizes = _checked_sizes(k, start, end)
    return _join(_postorder_route(sizes, k, start), _postorder_route(sizes, k, end))


def fibonacci_tree_path_level_order(k: int, start: int, end: int) -> list[int]:
    """Return the labels from start to end when labels go level by level.

    Inside a level, labels go from left to right. Raise ValueError when k < 1
    or when a label is not in the tree.
    """
    _checked_sizes(k, start, end)
    widths = _level_widths(k)
    return _join(
        _level_order_route(widths, k, start),
        _level_order_route(widths, k, end),
    )


def multiway_fibonacci_tree_path(
    k: int, max_children: int, start: int, end: int
) -> list[int]:
    """Return the labels from start to end when nodes can have more children.

    A root of order k has children of orders k-1, k-2, ..., k-max_children from
    left to right, and an order of 0 or less is empty. Labels are in preorder.
    Raise ValueError when k < 1, when max_children < 1, or when a label is not
    in the tree.
    """
    _require_int("k", k, 1)
    _require_int("max_children", max_children, 1)
    sizes = [0]
    window = 0  # the sum of the last max_children sizes
    for order in range(1, k + 1):
        sizes.append(1 + window)
        window += sizes[order]
        if order >= max_children:
            window -= sizes[order - max_children]
    _check_labels(sizes[k], start, end)
    return _join(_multiway_route(sizes, k, start), _multiway_route(sizes, k, end))

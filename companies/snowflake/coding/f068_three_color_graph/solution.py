"""f068: Exact three-coloring of an undirected graph.

Nodes are 0 to n - 1 and colors are 0, 1 and 2. The base task is three_color.
The other public functions are variants and a checker.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from math import perm

Edge = tuple[int, int]


def three_color(
    n: int, edges: Iterable[Edge], use_all: bool = False
) -> list[int] | None:
    """Return one valid coloring of the graph, or None when there is none.

    The result is a list of n colors from {0, 1, 2}, and position v holds the
    color of node v. No edge may join two nodes of the same color. Any valid
    coloring is accepted. With use_all=True, each of the three colors must
    also appear on at least one node.

    Raise ValueError when n is not an integer of at least 0, or when an edge
    is not a pair of node labels from 0 to n - 1.
    """
    colors = k_color(n, edges, 3)
    if colors is None or not use_all:
        return colors
    if n < 3:
        return None
    # A node may switch to a color that nobody uses, because no neighbor can
    # have that color. With n >= 3 and a color missing, some color has two
    # nodes, so one of them can switch without losing its old color.
    counts = [colors.count(c) for c in range(3)]
    for missing in range(3):
        if counts[missing] == 0:
            donor = next(v for v in range(n) if counts[colors[v]] >= 2)
            counts[colors[donor]] -= 1
            counts[missing] = 1
            colors[donor] = missing
    return colors


def k_color(n: int, edges: Iterable[Edge], k: int) -> list[int] | None:
    """Return one valid coloring with colors 0 to k - 1, or None.

    The rules match three_color, but the caller picks the number of colors.
    Not every color has to appear. The empty graph has the coloring [] for
    every k, including k = 0.

    Raise ValueError for a bad graph or when k is not an integer of at least 0.
    """
    adjacency, has_loop = _build(n, edges)
    _check_k(k)
    if n == 0:
        return []
    if has_loop or k == 0:
        return None

    # Set aside nodes with fewer than k neighbors left. Such a node can be
    # colored after its neighbors, because they block at most k - 1 colors.
    removed, core = _peel(adjacency, k - 1)
    if core and k == 1:
        return None  # every core node has an edge, and one color is not enough

    colors = [-1] * n
    for component in _components(adjacency, core):
        solution = next(_colorings(adjacency, component, k), None)
        if solution is None:
            return None
        for node, color in solution.items():
            colors[node] = color

    for node in reversed(removed):
        blocked = {colors[other] for other in adjacency[node]}
        colors[node] = next(c for c in range(k) if c not in blocked)
    return colors


def count_three_colorings(
    n: int, edges: Iterable[Edge], use_all: bool = False
) -> int:
    """Return how many different valid colorings the graph has.

    Colors are named, so swapping two colors usually gives a different
    coloring. The empty graph has 1 coloring. With use_all=True, count only
    the colorings in which each of the three colors appears.

    Raise ValueError for a bad graph, as three_color does.
    """
    adjacency, has_loop = _build(n, edges)
    if has_loop:
        return 0

    # A node with one neighbor left has 2 choices whatever that neighbor has,
    # and a node with none left has 3.
    removed, core = _peel(adjacency, 1)
    total = 1
    gone = set(core)
    for node in reversed(removed):
        total *= 2 if any(other in gone for other in adjacency[node]) else 3
        gone.add(node)
    for component in _components(adjacency, core):
        # The search gives one coloring from each group that differs only by
        # renaming colors. A group that uses j colors has 3!/(3-j)! members.
        total *= sum(
            perm(3, len(set(solution.values())))
            for solution in _colorings(adjacency, component, 3)
        )
    if not use_all:
        return total

    # Inclusion and exclusion over the set of colors that never appear.
    pieces = _components(adjacency, list(range(n)))
    has_edge = any(adjacency)
    two_colors = 0
    if k_color(n, _edge_list(adjacency), 2) is not None:
        two_colors = 2 ** len(pieces)
    one_color = 0 if has_edge else 1
    no_color = 1 if n == 0 else 0
    return total - 3 * two_colors + 3 * one_color - no_color


def is_valid_coloring(
    n: int,
    edges: Iterable[Edge],
    colors: Sequence[int],
    k: int = 3,
    use_all: bool = False,
) -> bool:
    """Return True when colors is a valid coloring of the graph.

    It must hold exactly n integers from 0 to k - 1, and the two ends of each
    edge must differ. With use_all=True, all k colors must appear. A list of
    the wrong length or a color out of range gives False.

    Raise ValueError for a bad graph, as three_color does, or for a bad k, as
    k_color does.
    """
    adjacency, has_loop = _build(n, edges)
    _check_k(k)
    if has_loop or len(colors) != n:
        return False
    if any(not _is_int(c) or not 0 <= c < k for c in colors):
        return False
    if use_all and len(set(colors)) != k:
        return False
    return all(
        colors[node] != colors[other]
        for node in range(n)
        for other in adjacency[node]
    )


# --------------------------------------------------------------------------
# Private helpers
# --------------------------------------------------------------------------


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_k(k: int) -> None:
    if not _is_int(k) or k < 0:
        raise ValueError(f"k must be an integer of at least 0, got {k!r}")


def _build(n: int, edges: Iterable[Edge]) -> tuple[list[set[int]], bool]:
    """Check the input. Return neighbor sets and whether a self-loop exists."""
    if not _is_int(n) or n < 0:
        raise ValueError(f"n must be an integer of at least 0, got {n!r}")
    adjacency: list[set[int]] = [set() for _ in range(n)]
    has_loop = False
    for edge in edges:
        if not isinstance(edge, (tuple, list)) or len(edge) != 2:
            raise ValueError(f"an edge must be a pair, got {edge!r}")
        for node in edge:
            # A negative label would silently index from the end of the list.
            if not _is_int(node) or not 0 <= node < n:
                raise ValueError(f"unknown node {node!r} in edge {edge!r}")
        a, b = edge
        if a == b:
            has_loop = True
        else:
            adjacency[a].add(b)
            adjacency[b].add(a)
    return adjacency, has_loop


def _edge_list(adjacency: list[set[int]]) -> list[Edge]:
    return [(a, b) for a, near in enumerate(adjacency) for b in near if a < b]


def _peel(
    adjacency: list[set[int]], max_degree: int
) -> tuple[list[int], list[int]]:
    """Repeatedly remove nodes that have at most max_degree neighbors left.

    Return the removed nodes in removal order, and the nodes that remain.
    """
    degree = [len(near) for near in adjacency]
    removed = [v for v, d in enumerate(degree) if d <= max_degree]
    is_removed = [d <= max_degree for d in degree]
    for node in removed:  # the list grows while we read it
        for other in adjacency[node]:
            if not is_removed[other]:
                degree[other] -= 1
                if degree[other] <= max_degree:
                    is_removed[other] = True
                    removed.append(other)
    return removed, [v for v in range(len(adjacency)) if not is_removed[v]]


def _components(
    adjacency: list[set[int]], nodes: list[int]
) -> list[list[int]]:
    """Split the graph induced by nodes into connected components."""
    unseen = set(nodes)
    result = []
    for start in nodes:
        if start not in unseen:
            continue
        unseen.remove(start)
        component = [start]
        for node in component:  # the list grows while we read it
            for other in adjacency[node]:
                if other in unseen:
                    unseen.remove(other)
                    component.append(other)
        result.append(component)
    return result


def _colorings(
    adjacency: list[set[int]], component: list[int], k: int
) -> Iterator[dict[int, int]]:
    """Yield the colorings of one component, one for each renaming of colors.

    Needs k >= 2. options[v] is a bit mask of the colors that v may still
    take. A node is colored when its mask has a single bit.
    """
    options = {node: (1 << k) - 1 for node in component}
    trail: list[tuple[int, int]] = []  # (node, old mask), used for undo

    def assign(node: int, bit: int) -> bool:
        """Color node, then follow every forced move. False on a conflict."""
        trail.append((node, options[node]))
        options[node] = bit
        queue = [node]
        for current in queue:  # the list grows while we read it
            taken = options[current]
            for other in adjacency[current]:
                old = options.get(other, 0)  # 0 for a node outside
                if old & taken:
                    left = old & ~taken
                    if left == 0:
                        return False
                    trail.append((other, old))
                    options[other] = left
                    if left & (left - 1) == 0:
                        queue.append(other)
        return True

    def next_choice() -> tuple[int, int] | None:
        """Pick the open node with the fewest options, and what to try."""
        used = 0
        best = None
        best_key = (k + 1, 0)
        for node in component:
            mask = options[node]
            if mask & (mask - 1) == 0:
                used |= mask
            else:
                key = (mask.bit_count(), -len(adjacency[node]))
                if key < best_key:
                    best, best_key = node, key
        if best is None:
            return None
        # Colors that nobody has yet are interchangeable, so try only one.
        fresh = options[best] & ~used
        return best, (options[best] & used) | (fresh & -fresh)

    # Each frame is [node, colors still to try, trail length on entry].
    first = next_choice()
    assert first is not None
    stack = [[first[0], first[1], 0]]
    while stack:
        frame = stack[-1]
        node, to_try, mark = frame
        while len(trail) > mark:
            changed, old = trail.pop()
            options[changed] = old
        if to_try == 0:
            stack.pop()
            continue
        bit = to_try & -to_try
        frame[1] = to_try & ~bit
        if not assign(node, bit):
            continue
        choice = next_choice()
        if choice is None:
            yield {v: mask.bit_length() - 1 for v, mask in options.items()}
        else:
            stack.append([choice[0], choice[1], len(trail)])

"""l051: Distance to the nearest supply point on a location graph."""
from __future__ import annotations

from collections import deque
from heapq import heappop, heappush
from typing import Optional, Sequence

Route = tuple[int, int]
WeightedRoute = tuple[int, int, int]

UNREACHABLE = -1
_ASCII_DIGITS = frozenset("0123456789")


# ---------------------------------------------------------------- validation

def _check_size(n: int) -> None:
    if type(n) is not int or n < 1:
        raise ValueError("n must be an integer of at least 1")


def _check_label(label: int, n: int) -> None:
    # A negative label would silently index from the end of a list, and
    # True would pass as 1, so both are rejected here.
    if type(label) is not int or not 0 <= label < n:
        raise ValueError(f"label outside 0 to {n - 1}: {label!r}")


def _build_neighbours(n: int, routes: Sequence[Route]) -> list[list[int]]:
    """Validate the routes and list the neighbours of every location."""
    _check_size(n)
    neighbours: list[list[int]] = [[] for _ in range(n)]
    for u, v in routes:
        _check_label(u, n)
        _check_label(v, n)
        neighbours[u].append(v)
        neighbours[v].append(u)
    return neighbours


# ----------------------------------------------------------------- base task

def _spread(neighbours: list[list[int]],
            supplies: Sequence[int]) -> tuple[list[int], list[int]]:
    """Run one BFS from all supplies. Return the distances and the visit order."""
    n = len(neighbours)
    distances = [UNREACHABLE] * n
    order: list[int] = []            # this list doubles as the FIFO queue
    for supply in supplies:
        _check_label(supply, n)
        if distances[supply] == UNREACHABLE:   # skip repeated labels
            distances[supply] = 0
            order.append(supply)
    for here in order:               # the loop also sees items appended below
        next_distance = distances[here] + 1
        for other in neighbours[here]:
            if distances[other] == UNREACHABLE:
                distances[other] = next_distance
                order.append(other)
    return distances, order


def nearest_supply_distances(n: int, routes: Sequence[Route],
                             supplies: Sequence[int]) -> list[int]:
    """Return, for each location, the distance to its closest supply.

    The entry is -1 when no supply can be reached. Raise ValueError on a bad
    size or label.
    """
    return _spread(_build_neighbours(n, routes), supplies)[0]


def landing_distance(n: int, routes: Sequence[Route], supplies: Sequence[int],
                     landing: int) -> int:
    """Return the distance from the landing location to the closest supply.

    Return -1 when no supply can be reached. Raise ValueError on a bad size
    or label.
    """
    neighbours = _build_neighbours(n, routes)
    for supply in supplies:
        _check_label(supply, n)
    _check_label(landing, n)
    targets = set(supplies)
    distances = {landing: 0}
    queue = deque([landing])
    while queue:
        here = queue.popleft()
        if here in targets:          # the first supply out of the queue is closest
            return distances[here]
        for other in neighbours[here]:
            if other not in distances:
                distances[other] = distances[here] + 1
                queue.append(other)
    return UNREACHABLE


def solve_text(text: str) -> str:
    """Return the output line for the text form of the general task.

    The input holds n, m, k, then k supply labels, then m pairs of labels.
    The result is the n answers separated by single spaces. Raise ValueError
    when a value is malformed or the number of values is wrong.
    """
    tokens = text.split()
    if any(not _ASCII_DIGITS.issuperset(token) for token in tokens):
        raise ValueError("every value must be a non-negative integer")
    values = [int(token) for token in tokens]
    if len(values) < 3:
        raise ValueError("the input must start with n, m and k")
    n, m, k = values[:3]
    if len(values) != 3 + k + 2 * m:
        raise ValueError("the number of values does not match n, m and k")
    supplies = values[3:3 + k]
    ends = values[3 + k:]
    routes = list(zip(ends[0::2], ends[1::2]))
    return " ".join(map(str, nearest_supply_distances(n, routes, supplies)))


# ---------------------------------------------------------------- follow-ups

def supply_directions(n: int, routes: Sequence[Route], supplies: Sequence[int]
                      ) -> list[Optional[tuple[int, int]]]:
    """Return, for each location, the pair (supply, next_stop).

    The supply is the closest one, with ties going to the smallest label. The
    next stop is the smallest neighbour that lies on a shortest way to that
    supply. A location with supplies gives (itself, itself), and a location
    that cannot reach a supply gives None. Raise ValueError on a bad size or
    label.
    """
    neighbours = _build_neighbours(n, routes)
    distances, order = _spread(neighbours, supplies)
    result: list[Optional[tuple[int, int]]] = [None] * n
    for here in order:               # closer locations are finished first
        if distances[here] == 0:
            result[here] = (here, here)
            continue
        best: Optional[tuple[int, int]] = None
        for other in neighbours[here]:
            if distances[other] == distances[here] - 1:
                closer = result[other]
                assert closer is not None
                candidate = (closer[0], other)
                if best is None or candidate < best:
                    best = candidate
        result[here] = best
    return result


def weighted_supply_distances(n: int, routes: Sequence[WeightedRoute],
                              supplies: Sequence[int]) -> list[int]:
    """Return, for each location, the smallest total length to any supply.

    Each route is (u, v, length) with a non-negative integer length. The entry
    is -1 when no supply can be reached. Raise ValueError on a bad size, label
    or length.
    """
    _check_size(n)
    neighbours: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for u, v, length in routes:
        _check_label(u, n)
        _check_label(v, n)
        if type(length) is not int or length < 0:
            raise ValueError(f"length must be a non-negative integer: {length!r}")
        neighbours[u].append((v, length))
        neighbours[v].append((u, length))

    distances = [UNREACHABLE] * n
    heap: list[tuple[int, int]] = []
    for supply in supplies:
        _check_label(supply, n)
        if distances[supply] == UNREACHABLE:
            distances[supply] = 0
            heappush(heap, (0, supply))
    while heap:
        distance, here = heappop(heap)
        if distance > distances[here]:
            continue                 # a shorter way was found after this push
        for other, length in neighbours[here]:
            candidate = distance + length
            if distances[other] == UNREACHABLE or candidate < distances[other]:
                distances[other] = candidate
                heappush(heap, (candidate, other))
    return distances


# ----------------------------------------- variant 1: the graph becomes a tree

def _depth_first(links: list[list[tuple[int, int]]]
                 ) -> tuple[list[int], list[int], list[int]]:
    """Walk every connected part depth first without recursion.

    Return the visit order, the parent of each location (-1 for a root), and
    a reach value. Reach is the lowest visit number that the subtree touches
    without its parent route, minus the visit number of the location itself.
    """
    n = len(links)
    number = [-1] * n                # visit number of each location
    low = [0] * n
    parent = [-1] * n
    parent_route = [-1] * n
    next_link = [0] * n              # how many links of a location are used up
    order: list[int] = []
    for root in range(n):
        if number[root] != -1:
            continue
        number[root] = low[root] = len(order)
        order.append(root)
        stack = [root]
        while stack:
            here = stack[-1]
            if next_link[here] < len(links[here]):
                other, route = links[here][next_link[here]]
                next_link[here] += 1
                if route == parent_route[here]:
                    continue         # compare route ids, so a second copy counts
                if number[other] == -1:
                    parent[other] = here
                    parent_route[other] = route
                    number[other] = low[other] = len(order)
                    order.append(other)
                    stack.append(other)
                else:
                    low[here] = min(low[here], number[other])
            else:
                stack.pop()
                if stack:
                    low[stack[-1]] = min(low[stack[-1]], low[here])
    # Reach 0 means that the subtree hangs on a critical route.
    return order, parent, [low[v] - number[v] for v in range(n)]


def critical_route_counts(n: int, routes: Sequence[Route],
                          queries: Sequence[tuple[int, int]]) -> list[int]:
    """Return, for each query (a, b), how many routes every way from a to b uses.

    The entry is -1 when b cannot be reached from a, and 0 when a equals b.
    Raise ValueError on a bad size or label.
    """
    _check_size(n)
    links: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for route, (u, v) in enumerate(routes):
        _check_label(u, n)
        _check_label(v, n)
        links[u].append((v, route))
        links[v].append((u, route))
    order, parent, reach = _depth_first(links)

    # Merge locations that no critical route separates. Each merged group is
    # one tree node, and each critical route is one tree edge.
    group = [-1] * n
    up: list[int] = []               # parent group, a root points to itself
    depth: list[int] = []
    tree: list[int] = []             # root group, equal when connected
    for here in order:               # a parent always comes before its child
        above = parent[here]
        if above != -1 and reach[here] < 0:
            group[here] = group[above]
            continue
        new = len(up)
        group[here] = new
        if above == -1:
            up.append(new)
            depth.append(0)
            tree.append(new)
        else:
            up.append(group[above])
            depth.append(depth[group[above]] + 1)
            tree.append(tree[group[above]])

    # jumps[j][g] is the group 2**j steps above g.
    jumps = [up]
    for _ in range(max(depth).bit_length()):
        last = jumps[-1]
        jumps.append([last[g] for g in last])

    answers: list[int] = []
    for a, b in queries:
        _check_label(a, n)
        _check_label(b, n)
        x, y = group[a], group[b]
        if tree[x] != tree[y]:
            answers.append(UNREACHABLE)
            continue
        total = depth[x] + depth[y]
        if depth[x] < depth[y]:
            x, y = y, x
        gap = depth[x] - depth[y]
        for j, jump in enumerate(jumps):
            if gap >> j & 1:
                x = jump[x]
        if x != y:
            for jump in reversed(jumps):
                if jump[x] != jump[y]:
                    x, y = jump[x], jump[y]
            x = up[x]
        answers.append(total - 2 * depth[x])
    return answers


if __name__ == "__main__":
    import sys
    print(solve_text(sys.stdin.read()))

"""w071: Shortest distance from one source to a set of target nodes."""

from __future__ import annotations

import heapq
import math
from collections.abc import Hashable, Iterable, Iterator
from itertools import count

Node = Hashable
Edge = tuple[Node, Node, float]  # (from, to, weight)


def _outgoing(edges: Iterable[Edge], allow_negative: bool = False) -> dict[Node, list[tuple[Node, float]]]:
    """Group the edges by their first node and check every weight."""
    outgoing: dict[Node, list[tuple[Node, float]]] = {}
    for u, v, weight in edges:
        is_number = isinstance(weight, (int, float)) and not isinstance(weight, bool)
        if not is_number or (isinstance(weight, float) and not math.isfinite(weight)):
            raise ValueError(f"the weight of edge {u!r} to {v!r} must be a finite number")
        if weight < 0 and not allow_negative:
            raise ValueError(f"edge {u!r} to {v!r} has the negative weight {weight}")
        outgoing.setdefault(u, []).append((v, weight))
    return outgoing


def _settle(source: Node, edges: Iterable[Edge]) -> Iterator[tuple[Node, float, Node | None]]:
    """Dijkstra's algorithm. Yield (node, distance, previous node) in order of distance."""
    outgoing = _outgoing(edges)
    best: dict[Node, float] = {source: 0}
    previous: dict[Node, Node | None] = {source: None}
    number = count()  # breaks ties, so the heap never compares two nodes
    heap: list[tuple[float, int, Node]] = [(0, next(number), source)]
    while heap:
        distance, _, node = heapq.heappop(heap)
        if distance > best[node]:
            continue  # an older entry, and a shorter way was found later
        yield node, distance, previous[node]
        for neighbor, weight in outgoing.get(node, ()):
            longer = distance + weight
            if neighbor not in best or longer < best[neighbor]:
                best[neighbor] = longer
                previous[neighbor] = node
                heapq.heappush(heap, (longer, next(number), neighbor))


def distances_to_targets(
    source: Node, targets: Iterable[Node], edges: Iterable[Edge]
) -> list[float | None]:
    """Return the shortest distance to each target, in the given order of the targets.

    A target that cannot be reached gives None. Raise ValueError for a negative weight or
    for a weight that is not a finite number.
    """
    wanted = list(targets)
    missing = set(wanted)
    found: dict[Node, float] = {}
    for node, distance, _ in _settle(source, edges):
        if node in missing:
            missing.remove(node)
            found[node] = distance
        if not missing:
            break
    return [found.get(target) for target in wanted]


def nearest_target_distance(
    source: Node, targets: Iterable[Node], edges: Iterable[Edge]
) -> float | None:
    """Variant 1: Return the smallest distance to any target, or None when none is reachable."""
    wanted = set(targets)
    return next((distance for node, distance, _ in _settle(source, edges) if node in wanted), None)


def route_to_nearest_target(
    source: Node, targets: Iterable[Node], edges: Iterable[Edge]
) -> list[Node] | None:
    """Variant 2: Return the nodes of a shortest route to a nearest target, or None."""
    wanted = set(targets)
    before: dict[Node, Node | None] = {}
    for node, _, previous in _settle(source, edges):
        before[node] = previous
        if node in wanted:
            route = [node]
            while route[-1] != source:
                route.append(before[route[-1]])
            route.reverse()
            return route
    return None


def network_delay_time(times: Iterable[tuple[int, int, float]], n: int, k: int) -> float:
    """Variant 3: Return the time until a signal from k has reached all nodes 1 to n, or -1.

    Raise ValueError when k or an edge names a node outside 1 to n.
    """
    edges = [(u, v, w) for u, v, w in times]
    for node in (k, *(node for u, v, _ in edges for node in (u, v))):
        if isinstance(node, bool) or not isinstance(node, int) or not 1 <= node <= n:
            raise ValueError(f"node {node!r} is not in 1 to {n}")
    reached, last = 0, 0
    for _, last, _ in _settle(k, edges):
        reached += 1
    return last if reached == n else -1


def distances_with_negative_weights(
    source: Node, targets: Iterable[Node], edges: Iterable[Edge]
) -> list[float | None]:
    """Variant 4: Return the shortest distance to each target when weights may be negative.

    A target that cannot be reached gives None. A target whose cost can fall without limit
    gives -math.inf. Raise ValueError for a weight that is not a finite number.
    """
    outgoing = _outgoing(edges, allow_negative=True)  # Bellman-Ford in rounds
    best: dict[Node, float] = {source: 0}
    changed = {source}
    nodes = {source, *outgoing, *(v for out in outgoing.values() for v, _ in out)}
    for _ in range(len(nodes)):  # without a negative cycle, the last round changes nothing
        now: set[Node] = set()
        for u in changed:
            for v, weight in outgoing.get(u, ()):
                if v not in best or best[u] + weight < best[v]:
                    best[v] = best[u] + weight
                    now.add(v)
        changed = now
    # Every negative cycle that the source reaches still has a node that changed just now.
    unlimited, waiting = set(changed), list(changed)
    while waiting:
        for v, _ in outgoing.get(waiting.pop(), ()):
            if v not in unlimited:
                unlimited.add(v)
                waiting.append(v)
    return [-math.inf if t in unlimited else best.get(t) for t in targets]

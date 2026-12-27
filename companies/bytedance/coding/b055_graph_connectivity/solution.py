"""b055: is there a path between two nodes in an undirected graph.

Base problem: has_path (BFS), has_path_union_find, and solve for the text format.
Practice variants: find_path, ConnectivityStream, edges_until_connected,
has_path_directed.

Every method is iterative, so a long chain of nodes cannot hit Python's
recursion limit.
"""

from collections import deque
from typing import Iterable, List, Optional, Sequence, Tuple

Edge = Tuple[int, int]

ASCII_DIGITS = frozenset("0123456789")


# ---------------------------------------------------------------- validation

def _check_node_count(n: int) -> None:
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"n must be an integer of at least 1, got {n!r}")


def _check_node(label: int, n: int) -> None:
    """Reject bad labels. A negative one would silently index from the end."""
    if isinstance(label, bool) or not isinstance(label, int):
        raise ValueError(f"node label must be an integer, got {label!r}")
    if not 0 <= label < n:
        raise ValueError(f"node label {label} is outside 0 to {n - 1}")


def _build_adjacency(
    n: int, edges: Iterable[Sequence[int]], directed: bool = False
) -> List[List[int]]:
    """Return neighbor lists after checking n and every edge."""
    _check_node_count(n)
    neighbors: List[List[int]] = [[] for _ in range(n)]
    for u, v in edges:
        _check_node(u, n)
        _check_node(v, n)
        neighbors[u].append(v)
        if not directed:
            neighbors[v].append(u)
    return neighbors


# -------------------------------------------------------------- base problem

def _reaches(neighbors: List[List[int]], source: int, destination: int) -> bool:
    """Breadth-first search from source that stops at destination."""
    if source == destination:
        return True
    visited = [False] * len(neighbors)
    visited[source] = True
    queue = deque([source])
    while queue:
        node = queue.popleft()
        for neighbor in neighbors[node]:
            if neighbor == destination:
                return True
            if not visited[neighbor]:
                # Mark on push, so each node enters the queue at most once.
                visited[neighbor] = True
                queue.append(neighbor)
    return False


def has_path(
    n: int, edges: Iterable[Sequence[int]], source: int, destination: int
) -> bool:
    """Base problem with BFS. O(n + m) time and space."""
    neighbors = _build_adjacency(n, edges)
    _check_node(source, n)
    _check_node(destination, n)
    return _reaches(neighbors, source, destination)


class ConnectivityStream:
    """Union-find over nodes 0 to n - 1. Edges can be added, never removed."""

    def __init__(self, n: int) -> None:
        _check_node_count(n)
        self._n = n
        self._parent = list(range(n))
        self._size = [1] * n
        self.component_count = n

    def _find(self, node: int) -> int:
        parent = self._parent
        while parent[node] != node:
            parent[node] = parent[parent[node]]  # path halving
            node = parent[node]
        return node

    def add_edge(self, u: int, v: int) -> bool:
        """Join u and v. Return True when two separate components merged."""
        _check_node(u, self._n)
        _check_node(v, self._n)
        root_u, root_v = self._find(u), self._find(v)
        if root_u == root_v:
            return False
        if self._size[root_u] < self._size[root_v]:
            root_u, root_v = root_v, root_u
        self._parent[root_v] = root_u  # the smaller tree goes below
        self._size[root_u] += self._size[root_v]
        self.component_count -= 1
        return True

    def connected(self, u: int, v: int) -> bool:
        _check_node(u, self._n)
        _check_node(v, self._n)
        return self._find(u) == self._find(v)


def has_path_union_find(
    n: int, edges: Iterable[Sequence[int]], source: int, destination: int
) -> bool:
    """Base problem with union-find. It stores no edges, so space is O(n)."""
    components = ConnectivityStream(n)
    for u, v in edges:
        components.add_edge(u, v)
    return components.connected(source, destination)


def solve(text: str) -> str:
    """Read the text format and return "true" or "false"."""
    tokens = text.split()
    for token in tokens:
        # str.isdigit would also accept digits from other scripts.
        if not ASCII_DIGITS.issuperset(token):
            raise ValueError(f"not a non-negative ASCII integer: {token!r}")
    numbers = [int(token) for token in tokens]
    if len(numbers) < 2:
        raise ValueError("the input must start with n and m")
    n, m = numbers[0], numbers[1]
    if len(numbers) != 2 + 2 * m + 2:
        raise ValueError(f"expected {2 * m + 4} numbers, got {len(numbers)}")
    edges = [(numbers[i], numbers[i + 1]) for i in range(2, 2 + 2 * m, 2)]
    source, destination = numbers[-2], numbers[-1]
    return "true" if has_path(n, edges, source, destination) else "false"


# --------------------------------------------------------- practice variants

def find_path(
    n: int, edges: Iterable[Sequence[int]], source: int, destination: int
) -> Optional[List[int]]:
    """Return one path with the fewest edges, or None when there is no path."""
    neighbors = _build_adjacency(n, edges)
    _check_node(source, n)
    _check_node(destination, n)

    # parent[x] is the node that discovered x. The source is its own parent,
    # and None means that x has not been discovered.
    parent: List[Optional[int]] = [None] * n
    parent[source] = source
    queue = deque([source])
    while queue and parent[destination] is None:
        node = queue.popleft()
        for neighbor in neighbors[node]:
            if parent[neighbor] is None:
                parent[neighbor] = node
                queue.append(neighbor)

    if parent[destination] is None:
        return None
    path = [destination]
    while path[-1] != source:
        path.append(parent[path[-1]])
    path.reverse()
    return path


def edges_until_connected(
    n: int, edges: Iterable[Sequence[int]], source: int, destination: int
) -> Optional[int]:
    """Return how many edges must arrive before the two nodes are connected.

    The answer is 0 for equal nodes and None when they never connect. Reading
    stops at the connecting edge, so edges can be an endless stream.
    """
    components = ConnectivityStream(n)
    if components.connected(source, destination):
        return 0
    for count, (u, v) in enumerate(edges, start=1):
        # Only a successful merge can change the answer.
        if components.add_edge(u, v) and components.connected(source, destination):
            return count
    return None


def has_path_directed(
    n: int, edges: Iterable[Sequence[int]], source: int, destination: int
) -> bool:
    """Same question when (u, v) can be walked only from u to v."""
    neighbors = _build_adjacency(n, edges, directed=True)
    _check_node(source, n)
    _check_node(destination, n)
    return _reaches(neighbors, source, destination)


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))

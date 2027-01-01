"""Orderings of a directed graph in which every edge points forward."""

from __future__ import annotations

import heapq
import json
from collections import deque
from typing import Sequence

Edge = Sequence[int]


def _is_label(value: object, n: int) -> bool:
    """bool is a subclass of int, so it is rejected by name."""
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value < n


def _build(n: int, edges: Sequence[Edge]) -> tuple[list[list[int]], list[int]]:
    """Validate the input and return (successor lists, incoming edge counts).

    Repeated edges stay in both structures. Each copy adds one to a count and
    later removes one, so the copies cancel out and need no hash set.
    """
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("n must be a non-negative integer")
    successors: list[list[int]] = [[] for _ in range(n)]
    indegree = [0] * n
    for edge in edges:
        if not isinstance(edge, (list, tuple)) or len(edge) != 2:
            raise ValueError(f"edge must be a pair of labels: {edge!r}")
        u, v = edge
        # Without this check, label -1 would silently mean the last vertex.
        if not _is_label(u, n) or not _is_label(v, n):
            raise ValueError(f"edge has a label outside 0..{n - 1}: {edge!r}")
        successors[u].append(v)
        indegree[v] += 1
    return successors, indegree


def topological_order(n: int, edges: Sequence[Edge]) -> list[int]:
    """Return the lexicographically smallest valid ordering of 0..n-1.

    An edge (u, v) means u comes before v. Return [] if the graph has a
    directed cycle. Raise ValueError if n or an edge is invalid.
    """
    successors, indegree = _build(n, edges)
    # Invariant: ready holds exactly the unplaced vertices whose
    # predecessors have all been placed.
    ready = [v for v in range(n) if indegree[v] == 0]  # sorted, so a valid heap
    order: list[int] = []
    while ready:
        u = heapq.heappop(ready)
        order.append(u)
        for v in successors[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                heapq.heappush(ready, v)
    # Vertices on a cycle, or behind one, never become ready.
    return order if len(order) == n else []


def topological_order_json(text: str) -> str:
    """Read {"n": n, "edges": [[u, v], ...]} and return the answer as JSON.

    The answer is the lexicographically smallest valid ordering, or [] if the
    graph has a directed cycle. The returned text has no spaces. Raise
    ValueError if the text is malformed or the graph is invalid.
    """
    try:
        data = json.loads(text)  # JSONDecodeError is a ValueError
    except RecursionError:  # thousands of nested brackets
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(data, dict) or "n" not in data or "edges" not in data:
        raise ValueError("expected an object with the keys n and edges")
    if not isinstance(data["edges"], list):
        raise ValueError("edges must be an array")
    return json.dumps(topological_order(data["n"], data["edges"]), separators=(",", ":"))


def can_finish(num_courses: int, prerequisites: Sequence[Edge]) -> bool:
    """Return True if all the courses 0..num_courses-1 can be finished.

    A pair (a, b) means that course b must be finished before course a, which
    is the opposite of an edge in topological_order. Return False if some
    course can never be taken, and True if there are no courses. Raise
    ValueError if num_courses or a pair is invalid.
    """
    _build(num_courses, prerequisites)  # validate before the pairs are reversed
    unlocks, waiting_for = _build(num_courses, [(b, a) for a, b in prerequisites])
    ready = [course for course in range(num_courses) if waiting_for[course] == 0]
    finished = 0
    while ready:
        course = ready.pop()  # any ready course will do, so no heap is needed
        finished += 1
        for later in unlocks[course]:
            waiting_for[later] -= 1
            if waiting_for[later] == 0:
                ready.append(later)
    return finished == num_courses


def any_topological_order(n: int, edges: Sequence[Edge]) -> list[int]:
    """Return any valid ordering of 0..n-1, or [] if there is a directed cycle.

    Raise ValueError if n or an edge is invalid.
    """
    successors, indegree = _build(n, edges)
    ready = deque(v for v in range(n) if indegree[v] == 0)
    order: list[int] = []
    while ready:
        u = ready.popleft()
        order.append(u)
        for v in successors[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                ready.append(v)
    return order if len(order) == n else []


def is_valid_order(n: int, edges: Sequence[Edge], order: Sequence[int]) -> bool:
    """Return True if order lists each of 0..n-1 once and obeys every edge.

    Return False for any other order. Raise ValueError if n or an edge is
    invalid.
    """
    successors, _ = _build(n, edges)
    if len(order) != n:
        return False
    position = [-1] * n
    for index, v in enumerate(order):
        if not _is_label(v, n) or position[v] != -1:
            return False
        position[v] = index
    return all(position[u] < position[v] for u in range(n) for v in successors[u])


def find_cycle(n: int, edges: Sequence[Edge]) -> list[int]:
    """Return the vertices of one directed cycle, or [] if there is none.

    Each vertex has an edge to the next one, and the last has an edge to the
    first. The first vertex is not repeated at the end. Raise ValueError if n
    or an edge is invalid.
    """
    successors, indegree = _build(n, edges)
    stack = [v for v in range(n) if indegree[v] == 0]
    while stack:
        u = stack.pop()
        for v in successors[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                stack.append(v)

    # A vertex with a positive count was never removed, and it still has a
    # predecessor that was never removed either. Remember one for each.
    predecessor = [-1] * n
    for u in range(n):
        if indegree[u] > 0:
            for v in successors[u]:
                predecessor[v] = u

    start = next((v for v in range(n) if indegree[v] > 0), -1)
    if start == -1:
        return []
    # Walking backwards can go on forever, so some vertex must repeat.
    step_of: dict[int, int] = {}
    path: list[int] = []
    v = start
    while v not in step_of:
        step_of[v] = len(path)
        path.append(v)
        v = predecessor[v]
    return path[step_of[v]:][::-1]  # reverse it to follow the edge direction


def parallel_rounds(n: int, edges: Sequence[Edge]) -> list[list[int]]:
    """Return the vertices finished in each round, with unlimited workers.

    A vertex may run once all its predecessors finished in earlier rounds, and
    it runs in the earliest such round. Labels increase inside a round. Return
    [] if there is a directed cycle. Raise ValueError if n or an edge is
    invalid.
    """
    successors, indegree = _build(n, edges)
    current = [v for v in range(n) if indegree[v] == 0]
    rounds: list[list[int]] = []
    placed = 0
    while current:
        rounds.append(current)
        placed += len(current)
        following: list[int] = []
        for u in current:
            for v in successors[u]:
                indegree[v] -= 1
                if indegree[v] == 0:
                    following.append(v)
        following.sort()
        current = following
    return rounds if placed == n else []


def has_unique_order(n: int, edges: Sequence[Edge]) -> bool:
    """Return True if the graph has exactly one valid ordering.

    An empty graph has exactly one, and a graph with a directed cycle has
    none. Raise ValueError if n or an edge is invalid.
    """
    rounds = parallel_rounds(n, edges)
    # One vertex per round means a path runs through all n vertices.
    return len(rounds) == n


def smallest_labels_earliest(n: int, edges: Sequence[Edge]) -> list[int]:
    """Return the valid ordering that puts small labels as early as possible.

    Label 0 gets its earliest possible position. Among those orderings label 1
    gets its earliest possible position, and so on. Return [] if there is a
    directed cycle. Raise ValueError if n or an edge is invalid.
    """
    # Fill the positions from last to first with the largest label that has
    # no unplaced successor. Negated labels turn heapq into a max-heap.
    _build(n, edges)  # validate before the edges are reversed
    predecessors, outdegree = _build(n, [(v, u) for u, v in edges])
    ready = [-v for v in range(n) if outdegree[v] == 0]
    heapq.heapify(ready)
    backwards: list[int] = []
    while ready:
        v = -heapq.heappop(ready)
        backwards.append(v)
        for u in predecessors[v]:
            outdegree[u] -= 1
            if outdegree[u] == 0:
                heapq.heappush(ready, -u)
    return backwards[::-1] if len(backwards) == n else []

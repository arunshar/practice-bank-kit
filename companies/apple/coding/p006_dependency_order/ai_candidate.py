"""Topological ordering of a directed graph with vertices 0..n-1.

The base function uses Kahn's algorithm with a min-heap and returns the
lexicographically smallest ordering. The other functions reuse the same graph
builder. All of them scale to 10^5 vertices and 2 * 10^5 edges.
"""

from __future__ import annotations

import heapq
import json
from collections import deque
from typing import Sequence

Edge = Sequence[int]


def _is_label(value: object, n: int) -> bool:
    """Return True if value is an integer vertex label in 0..n-1."""
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value < n


def _build(n: int, edges: Sequence[Edge]) -> tuple[list[set[int]], list[int]]:
    """Validate the input and return (successor sets, incoming edge counts).

    Successors are stored in sets, so a repeated edge counts as one rule.
    """
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("n must be a non-negative integer")
    successors: list[set[int]] = [set() for _ in range(n)]
    indegree = [0] * n
    for edge in edges:
        if not isinstance(edge, (list, tuple)) or len(edge) != 2:
            raise ValueError(f"edge must be a pair of labels: {edge!r}")
        u, v = edge
        if not _is_label(u, n) or not _is_label(v, n):
            raise ValueError(f"edge has a label outside 0..{n - 1}: {edge!r}")
        successors[u].add(v)
        indegree[v] += 1
    return successors, indegree


def topological_order(n: int, edges: Sequence[Edge]) -> list[int]:
    """Return the lexicographically smallest valid ordering of 0..n-1.

    An edge (u, v) means u comes before v. Return [] if the graph has a
    directed cycle. Raise ValueError if n or an edge is invalid.
    """
    successors, indegree = _build(n, edges)
    ready = [v for v in range(n) if indegree[v] == 0]
    order: list[int] = []
    while ready:
        u = heapq.heappop(ready)
        order.append(u)
        for v in successors[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                heapq.heappush(ready, v)
    return order if len(order) == n else []


def topological_order_json(text: str) -> str:
    """Read {"n": n, "edges": [[u, v], ...]} and return the answer as JSON.

    The returned array has no spaces. Raise ValueError if the text is
    malformed or the graph is invalid.
    """
    try:
        data = json.loads(text)
    except RecursionError:
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(data, dict) or "n" not in data or "edges" not in data:
        raise ValueError("expected an object with the keys n and edges")
    if not isinstance(data["edges"], list):
        raise ValueError("edges must be an array")
    return json.dumps(topological_order(data["n"], data["edges"]), separators=(",", ":"))


def any_topological_order(n: int, edges: Sequence[Edge]) -> list[int]:
    """Return any valid ordering of 0..n-1, or [] if there is a directed cycle."""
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
    """Return True if order lists each of 0..n-1 once and obeys every edge."""
    successors, _ = _build(n, edges)
    if len(order) != n or not all(_is_label(v, n) for v in order):
        return False
    if len(set(order)) != n:
        return False
    return all(
        order.index(u) < order.index(v) for u in range(n) for v in successors[u]
    )


def find_cycle(n: int, edges: Sequence[Edge]) -> list[int]:
    """Return the vertices of one directed cycle, or [] if there is none.

    Each vertex has an edge to the next one, and the last has an edge to the
    first. The first vertex is not repeated at the end.
    """
    successors, indegree = _build(n, edges)
    stack = [v for v in range(n) if indegree[v] == 0]
    while stack:
        u = stack.pop()
        for v in successors[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                stack.append(v)

    remaining = [v for v in range(n) if indegree[v] > 0]
    if not remaining:
        return []
    predecessor = [-1] * n
    for u in remaining:
        for v in successors[u]:
            predecessor[v] = u

    step_of: dict[int, int] = {}
    path: list[int] = []
    v = remaining[0]
    while v not in step_of:
        step_of[v] = len(path)
        path.append(v)
        v = predecessor[v]
    return path[step_of[v]:][::-1]


def parallel_rounds(n: int, edges: Sequence[Edge]) -> list[list[int]]:
    """Return the vertices finished in each round, with unlimited workers.

    Every vertex runs in its earliest possible round, and labels increase
    inside a round. Return [] if there is a directed cycle.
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
        current = sorted(following)
    return rounds if placed == n else []


def has_unique_order(n: int, edges: Sequence[Edge]) -> bool:
    """Return True if the graph has exactly one valid ordering.

    An empty graph has exactly one, and a graph with a cycle has none.
    """
    return len(parallel_rounds(n, edges)) == n


def smallest_labels_earliest(n: int, edges: Sequence[Edge]) -> list[int]:
    """Return the valid ordering that puts small labels as early as possible.

    Label 0 gets its earliest possible position, then label 1, and so on. The
    positions are filled from last to first with the largest available label.
    Return [] if there is a directed cycle.
    """
    _build(n, edges)
    predecessors, outdegree = _build(n, [(v, u) for u, v in edges])
    ready = [-v for v in range(n) if outdegree[v] == 0]
    backwards: list[int] = []
    while ready:
        v = -heapq.heappop(ready)
        backwards.append(v)
        for u in predecessors[v]:
            outdegree[u] -= 1
            if outdegree[u] == 0:
                heapq.heappush(ready, -u)
    return backwards[::-1] if len(backwards) == n else []


def can_finish(num_courses: int, prerequisites: Sequence[Edge]) -> bool:
    """Return True if all the courses 0..num_courses-1 can be finished.

    A pair (a, b) means that course b must be finished before course a. Raise
    ValueError if num_courses or a pair is invalid.
    """
    _build(num_courses, prerequisites)
    unlocks, waiting_for = _build(num_courses, [(b, a) for a, b in prerequisites])
    ready = [course for course in range(num_courses) if waiting_for[course] == 0]
    finished = 0
    while ready:
        course = ready.pop()
        finished += 1
        for later in unlocks[course]:
            waiting_for[later] -= 1
            if waiting_for[later] == 0:
                ready.append(later)
    return finished == num_courses

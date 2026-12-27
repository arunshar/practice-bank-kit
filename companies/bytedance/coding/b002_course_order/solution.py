"""b002: course prerequisites, feasibility and a valid order.

Two edge directions appear in this file, so read each signature with care:
- a course pair [a, b] means that course b comes before course a
- a graph edge [u, v] means that vertex u comes before vertex v
Every function is iterative, so a long prerequisite chain cannot hit Python's recursion limit.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Sequence
from heapq import heappop, heappush

Pairs = Iterable[Sequence[int]]


def _check_count(count: int) -> None:
    """Reject a vertex count that is not a non-negative integer."""
    if type(count) is not int or count < 0:
        raise ValueError(f"the count must be a non-negative integer, got {count!r}")


def _checked_pairs(count: int, pairs: Pairs) -> list[tuple[int, int]]:
    """Copy the pairs and raise ValueError on a bad shape or a label outside 0..count-1.

    The range check matters because a label of -1 would silently index the last vertex.
    """
    _check_count(count)
    checked = []
    for pair in pairs:
        if len(pair) != 2:
            raise ValueError(f"each pair needs exactly two labels, got {pair!r}")
        first, second = pair
        for label in (first, second):
            if type(label) is not int or not 0 <= label < count:
                raise ValueError(f"label {label!r} is outside 0..{count - 1}")
        checked.append((first, second))
    return checked


def _build(count: int, edges: list[tuple[int, int]]) -> tuple[list[list[int]], list[int]]:
    """Return the adjacency lists and indegrees for edges (u, v) that mean u before v."""
    after: list[list[int]] = [[] for _ in range(count)]
    indegree = [0] * count
    for u, v in edges:
        after[u].append(v)
        indegree[v] += 1  # a repeated edge counts twice here and is removed twice later
    return after, indegree


def _kahn(count: int, edges: list[tuple[int, int]]) -> list[int]:
    """Peel vertices with no remaining predecessor. The result is short when a cycle exists."""
    after, indegree = _build(count, edges)
    ready = deque(v for v in range(count) if indegree[v] == 0)
    order: list[int] = []
    while ready:
        u = ready.popleft()
        order.append(u)
        for v in after[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                ready.append(v)
    return order


# ---------------------------------------------------------------- base problem


def can_finish(num_courses: int, prerequisites: Pairs) -> bool:
    """Return True when every course can be completed."""
    edges = [(b, a) for a, b in _checked_pairs(num_courses, prerequisites)]
    return len(_kahn(num_courses, edges)) == num_courses


def find_order(num_courses: int, prerequisites: Pairs) -> list[int]:
    """Return any valid order of all the courses, or an empty list when none exists."""
    edges = [(b, a) for a, b in _checked_pairs(num_courses, prerequisites)]
    order = _kahn(num_courses, edges)
    return order if len(order) == num_courses else []


# ------------------------------------------------- variant: depth-first search


def _dfs(num_courses: int, prerequisites: Pairs) -> tuple[list[int], list[int]]:
    """Three-color DFS on arrows course -> prerequisite. Return (order, cycle).

    Exactly one of the two carries the answer: `cycle` is empty when `order` is complete.
    """
    pairs = _checked_pairs(num_courses, prerequisites)
    needs: list[list[int]] = [[] for _ in range(num_courses)]
    for a, b in pairs:
        needs[a].append(b)

    white, gray, black = 0, 1, 2  # unseen, on the current path, finished
    color = [white] * num_courses
    order: list[int] = []
    for root in range(num_courses):
        if color[root] != white:
            continue
        color[root] = gray
        path = [root]
        pending = [iter(needs[root])]  # one iterator per vertex on the path
        while path:
            for nxt in pending[-1]:
                if color[nxt] == gray:
                    # The path reads "needs", so its reverse reads "comes before".
                    return [], path[path.index(nxt):][::-1]
                if color[nxt] == white:
                    color[nxt] = gray
                    path.append(nxt)
                    pending.append(iter(needs[nxt]))
                    break
            else:  # every prerequisite is finished, so this course can be taken now
                pending.pop()
                done = path.pop()
                color[done] = black
                order.append(done)
    return order, []


def find_order_dfs(num_courses: int, prerequisites: Pairs) -> list[int]:
    """Variant: Return any valid order from a depth-first search, or an empty list."""
    return _dfs(num_courses, prerequisites)[0]


def find_cycle(num_courses: int, prerequisites: Pairs) -> list[int]:
    """Variant: Return the courses of one cycle, or an empty list when there is none.

    Each course comes before the next one, and the last comes before the first.
    """
    return _dfs(num_courses, prerequisites)[1]


# ------------------------------------------------------ variant: reversed graph


def find_order_reversed(num_courses: int, prerequisites: Pairs) -> list[int]:
    """Variant: build arrows course -> prerequisite, peel from the end, then reverse."""
    needs_edges = _checked_pairs(num_courses, prerequisites)
    last_to_first = _kahn(num_courses, needs_edges)
    return last_to_first[::-1] if len(last_to_first) == num_courses else []


# ------------------------------------------------------ variant: smallest order


def smallest_topological_order(n: int, edges: Pairs) -> list[int]:
    """Variant: Return the lexicographically smallest order, or [] for a cyclic graph.

    Here an edge [u, v] means that u comes before v.
    """
    after, indegree = _build(n, _checked_pairs(n, edges))
    ready = [v for v in range(n) if indegree[v] == 0]  # ascending, so already a valid heap
    order: list[int] = []
    while ready:
        u = heappop(ready)
        order.append(u)
        for v in after[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                heappush(ready, v)
    return order if len(order) == n else []


# -------------------------------------------------- variant: custom edge format


def text_has_cycle(text: str) -> bool:
    """Variant: Return True when a text graph has a directed cycle.

    Each non-blank line is `u -> v`. Names can be any text without an arrow or a newline.
    """
    ids: dict[str, int] = {}
    edges: list[tuple[int, int]] = []
    for number, line in enumerate(text.split("\n"), start=1):
        if not line.strip():
            continue
        names = [part.strip() for part in line.split("->")]
        if len(names) != 2 or not all(names):
            raise ValueError(f"line {number} is not of the form 'u -> v': {line!r}")
        u, v = (ids.setdefault(name, len(ids)) for name in names)
        edges.append((u, v))
    return len(_kahn(len(ids), edges)) < len(ids)


# ------------------------------------------------------- follow-up: word ladder


def shortest_ladder(begin: str, end: str, words: Iterable[str]) -> list[str]:
    """Follow-up: Return one shortest chain from begin to end, or an empty list.

    Neighboring words differ in exactly one position, and every word after `begin`
    must come from `words`.
    """
    if begin == end:
        return [begin]
    allowed = set(words)
    if end not in allowed:
        return []
    allowed.add(begin)

    # Words that share a pattern (one position blanked out) are one change apart.
    buckets: dict[tuple[int, str, str], list[str]] = {}
    for word in allowed:
        for i in range(len(word)):
            buckets.setdefault((i, word[:i], word[i + 1:]), []).append(word)

    parent: dict[str, str | None] = {begin: None}
    queue = deque([begin])
    while queue:
        word = queue.popleft()
        for i in range(len(word)):
            # Popping the bucket means that it is scanned once in the whole search.
            for nxt in buckets.pop((i, word[:i], word[i + 1:]), ()):
                if nxt in parent:
                    continue
                parent[nxt] = word
                if nxt == end:
                    chain = [end]
                    while (previous := parent[chain[-1]]) is not None:
                        chain.append(previous)
                    return chain[::-1]
                queue.append(nxt)
    return []

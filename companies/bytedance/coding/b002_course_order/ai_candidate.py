"""Course scheduling on a directed graph, with the variants and the word ladder follow-up.

A course pair [a, b] means that course b must be finished before course a.
A graph edge [u, v] in `smallest_topological_order` means that u comes before v.
Every traversal uses an explicit queue or stack, so long prerequisite chains are safe.
"""
from __future__ import annotations

from collections import defaultdict, deque
from collections.abc import Iterable, Sequence

Pairs = Iterable[Sequence[int]]

UNSEEN, ACTIVE, DONE = range(3)


def _validate(count: int, pairs: Pairs) -> list[tuple[int, int]]:
    """Return the pairs as tuples, or raise ValueError when the input is malformed."""
    if type(count) is not int or count < 0:
        raise ValueError(f"expected a non-negative integer count, got {count!r}")
    result: list[tuple[int, int]] = []
    for pair in pairs:
        if len(pair) != 2:
            raise ValueError(f"expected a pair of labels, got {pair!r}")
        a, b = pair
        if any(type(label) is not int or not 0 <= label < count for label in (a, b)):
            raise ValueError(f"pair {pair!r} has a label outside the range 0 to {count - 1}")
        result.append((a, b))
    return result


def _build_graph(count: int, edges: Iterable[tuple[int, int]]) -> tuple[list[set[int]], list[int]]:
    """Return the successor sets and the indegrees for edges (u, v), where u precedes v."""
    successors: list[set[int]] = [set() for _ in range(count)]
    indegree = [0] * count
    for u, v in edges:
        successors[u].add(v)
        indegree[v] += 1
    return successors, indegree


def _topological_sort(count: int, edges: Iterable[tuple[int, int]]) -> list[int]:
    """Kahn's algorithm in O(V + E). Vertices on or behind a cycle are left out."""
    successors, indegree = _build_graph(count, edges)
    queue = deque(v for v in range(count) if indegree[v] == 0)
    order: list[int] = []
    while queue:
        u = queue.popleft()
        order.append(u)
        for v in successors[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                queue.append(v)
    return order


def can_finish(num_courses: int, prerequisites: Pairs) -> bool:
    """Return True when every course can be completed."""
    return len(find_order(num_courses, prerequisites)) == num_courses


def find_order(num_courses: int, prerequisites: Pairs) -> list[int]:
    """Return a valid order of all the courses, or an empty list when none exists."""
    pairs = _validate(num_courses, prerequisites)
    order = _topological_sort(num_courses, ((b, a) for a, b in pairs))
    return order if len(order) == num_courses else []


def _depth_first(num_courses: int, prerequisites: Pairs) -> tuple[list[int], list[int]]:
    """Three-state depth-first search in O(V + E). Return (order, cycle), one of them empty."""
    pairs = _validate(num_courses, prerequisites)
    needs: list[list[int]] = [[] for _ in range(num_courses)]
    for course, required in pairs:
        needs[course].append(required)

    state = [UNSEEN] * num_courses
    order: list[int] = []
    for start in range(num_courses):
        if state[start] != UNSEEN:
            continue
        state[start] = ACTIVE
        path = [start]
        while path:
            course = path[-1]
            required = next((r for r in needs[course] if state[r] != DONE), None)
            if required is None:
                state[course] = DONE
                order.append(path.pop())
            elif state[required] == ACTIVE:
                return [], path[path.index(required):][::-1]
            else:
                state[required] = ACTIVE
                path.append(required)
    return order, []


def find_order_dfs(num_courses: int, prerequisites: Pairs) -> list[int]:
    """Return a valid order from a depth-first search, or an empty list when none exists."""
    order, _ = _depth_first(num_courses, prerequisites)
    return order


def find_cycle(num_courses: int, prerequisites: Pairs) -> list[int]:
    """Return the courses of one cycle in "comes before" order, or an empty list."""
    _, cycle = _depth_first(num_courses, prerequisites)
    return cycle


def find_order_reversed(num_courses: int, prerequisites: Pairs) -> list[int]:
    """Return a valid order from the graph whose arrows run from course to prerequisite."""
    pairs = _validate(num_courses, prerequisites)
    order = _topological_sort(num_courses, pairs)
    return order[::-1] if len(order) == num_courses else []


def smallest_topological_order(n: int, edges: Pairs) -> list[int]:
    """Return the lexicographically smallest order, or an empty list for a cyclic graph."""
    successors, indegree = _build_graph(n, _validate(n, edges))
    ready = [v for v in range(n) if indegree[v] == 0]
    order: list[int] = []
    while ready:
        unlocked: list[int] = []
        for u in sorted(ready):
            order.append(u)
            for v in successors[u]:
                indegree[v] -= 1
                if indegree[v] == 0:
                    unlocked.append(v)
        ready = unlocked
    return order if len(order) == n else []


def text_has_cycle(text: str) -> bool:
    """Return True when a graph with one `u -> v` edge per line has a directed cycle."""
    ids: dict[str, int] = {}
    edges: list[tuple[int, int]] = []
    for line_number, line in enumerate(text.split("\n"), start=1):
        if not line.strip():
            continue
        names = [name.strip() for name in line.split("->")]
        if len(names) != 2 or "" in names:
            raise ValueError(f"line {line_number} is not a valid edge: {line!r}")
        source, target = names
        u = ids.setdefault(source, len(ids))
        v = ids.setdefault(target, len(ids))
        edges.append((u, v))
    return len(_topological_sort(len(ids), edges)) != len(ids)


def _patterns(word: str) -> list[tuple[str, str]]:
    """Return the word with each position blanked out in turn, as (before, after) parts."""
    return [(word[:i], word[i + 1:]) for i in range(len(word))]


def shortest_ladder(begin: str, end: str, words: Iterable[str]) -> list[str]:
    """Return one shortest chain of one-letter changes, or an empty list when none exists."""
    if begin == end:
        return [begin]
    vocabulary = set(words)
    if end not in vocabulary:
        return []

    by_pattern: dict[tuple[str, str], list[str]] = defaultdict(list)
    for word in vocabulary:
        for pattern in _patterns(word):
            by_pattern[pattern].append(word)

    previous: dict[str, str | None] = {begin: None}
    queue = deque([begin])
    while queue:
        word = queue.popleft()
        if word == end:
            chain: list[str] = []
            step: str | None = word
            while step is not None:
                chain.append(step)
                step = previous[step]
            return chain[::-1]
        for pattern in _patterns(word):
            for neighbor in by_pattern.pop(pattern, ()):
                if neighbor not in previous:
                    previous[neighbor] = word
                    queue.append(neighbor)
    return []

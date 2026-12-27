"""h022: Ski path with the best score."""

from __future__ import annotations

from collections import deque
from collections.abc import Collection, Mapping, Sequence
from typing import Optional

# One run: (source, target, cost).
Edge = tuple[str, str, int]

_Graph = dict[str, list[tuple[str, int]]]


def _is_int(value: object) -> bool:
    """bool is a subclass of int, so it has to be excluded by hand."""
    return isinstance(value, int) and not isinstance(value, bool)


def _build_graph(
    rewards: Mapping[str, int],
    edges: Sequence[Edge],
    start: str,
    ends: Collection[str],
) -> tuple[_Graph, set[str]]:
    """Validate the input. Return the outgoing runs of each node and the ends."""
    for name, reward in rewards.items():
        if not _is_int(reward):
            raise ValueError(f"the reward of {name!r} must be an int")
    if start not in rewards:
        raise ValueError(f"unknown start node {start!r}")
    if isinstance(ends, str):
        raise ValueError("ends must be a collection of names, not one string")
    end_set = set(ends)
    for name in end_set:
        if name not in rewards:
            raise ValueError(f"unknown end node {name!r}")

    graph: _Graph = {name: [] for name in rewards}
    for source, target, cost in edges:
        if source not in rewards or target not in rewards:
            raise ValueError(f"unknown node in edge {source!r} -> {target!r}")
        if not _is_int(cost):
            raise ValueError(f"the cost of {source!r} -> {target!r} must be an int")
        graph[source].append((target, cost))
    return graph, end_set


def _topological_order(graph: _Graph) -> list[str]:
    """Kahn's algorithm. Every edge points forward in the returned order."""
    waiting = {name: 0 for name in graph}  # number of unprocessed incoming runs
    for runs in graph.values():
        for target, _ in runs:
            waiting[target] += 1

    ready = deque(name for name, count in waiting.items() if count == 0)
    order: list[str] = []
    while ready:
        node = ready.popleft()
        order.append(node)
        for target, _ in graph[node]:
            waiting[target] -= 1
            if waiting[target] == 0:
                ready.append(target)

    if len(order) != len(graph):  # nodes on or behind a cycle never get ready
        raise ValueError("the graph contains a cycle")
    return order


def max_ski_score(
    rewards: Mapping[str, int],
    edges: Sequence[Edge],
    start: str,
    ends: Collection[str],
) -> Optional[int]:
    """Return the largest score of a path from start to a node in ends.

    The score is the sum of the node rewards minus the sum of the edge costs.
    Return None when no such path exists. Raise ValueError for invalid input
    or a graph with a cycle.
    """
    graph, end_set = _build_graph(rewards, edges, start, ends)

    # best[v] is the best score of a path from start to v. Nodes that start
    # cannot reach stay out of the dictionary.
    best: dict[str, int] = {start: rewards[start]}
    for node in _topological_order(graph):
        if node not in best:
            continue
        # All runs into node are done, so best[node] is final here.
        for target, cost in graph[node]:
            score = best[node] - cost + rewards[target]
            if target not in best or score > best[target]:
                best[target] = score

    return max((best[name] for name in end_set if name in best), default=None)


def best_ski_path(
    rewards: Mapping[str, int],
    edges: Sequence[Edge],
    start: str,
    ends: Collection[str],
) -> Optional[tuple[int, list[str]]]:
    """Return (score, node names) for the best path from start to a node in ends.

    Among paths with the same score, return the one whose list of names is
    smallest in Python's list order. Return None when no path exists. Raise
    ValueError for invalid input or a graph with a cycle.
    """
    graph, end_set = _build_graph(rewards, edges, start, ends)

    # tail[v] = (best score of a path from v to an end, next node or None).
    # Working backward makes the tie rule local: all candidate paths at v share
    # the name v, so stopping beats going on, and then the smaller next name wins.
    tail: dict[str, tuple[int, Optional[str]]] = {}
    for node in reversed(_topological_order(graph)):
        choice: Optional[tuple[int, Optional[str]]] = None
        if node in end_set:
            choice = (rewards[node], None)
        for target, cost in graph[node]:
            if target not in tail:
                continue  # no end can be reached through target
            score = rewards[node] - cost + tail[target][0]
            if choice is None or score > choice[0]:
                choice = (score, target)
            elif score == choice[0] and choice[1] is not None and target < choice[1]:
                choice = (score, target)
        if choice is not None:
            tail[node] = choice

    if start not in tail:
        return None
    path: list[str] = []
    current: Optional[str] = start
    while current is not None:
        path.append(current)
        current = tail[current][1]
    return tail[start][0], path


def max_ski_score_with_limit(
    rewards: Mapping[str, int],
    edges: Sequence[Edge],
    start: str,
    ends: Collection[str],
    max_runs: int,
) -> Optional[int]:
    """Return the largest score of a path that uses at most max_runs edges.

    The path goes from start to a node in ends. Return None when no such path
    exists. Raise ValueError for invalid input, a graph with a cycle or a
    negative limit.
    """
    if not _is_int(max_runs) or max_runs < 0:
        raise ValueError("max_runs must be an int that is at least 0")
    graph, end_set = _build_graph(rewards, edges, start, ends)
    _topological_order(graph)  # called only to reject a cycle

    # layer[v] is the best score of a path from start to v with exactly
    # `used` runs, where `used` grows by one in each round.
    layer: dict[str, int] = {start: rewards[start]}
    answer: Optional[int] = rewards[start] if start in end_set else None
    for _ in range(max_runs):
        following: dict[str, int] = {}
        for node, score_here in layer.items():
            for target, cost in graph[node]:
                score = score_here - cost + rewards[target]
                if target not in following or score > following[target]:
                    following[target] = score
        if not following:  # no path has this many runs
            break
        for name, score in following.items():
            if name in end_set and (answer is None or score > answer):
                answer = score
        layer = following
    return answer

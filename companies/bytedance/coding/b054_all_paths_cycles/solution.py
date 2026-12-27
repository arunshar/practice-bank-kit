"""b054: list every simple path from s to t and every simple cycle of a directed graph.

An edge (u, v) points from u to v. Repeated edges count once. A self-loop is ignored unless
include_self_loops=True. Paths and cycles come out in lexicographic order of their node numbers.

The *_plain functions are the short recursive versions to write first in an interview. Their
recursion depth can reach n, so they suit the stated n <= 12 and fail near Python's default limit
of 1000 nested calls. All the other functions are iterative.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence

Edges = Iterable[Sequence[int]]
ASCII_DIGITS = frozenset("0123456789")


# ---------- input checks and graph building ----------

def _check_node(node: int, n: int) -> None:
    """Raise ValueError for a bad label. A label of -1 would silently read the last node."""
    if type(node) is not int or not 0 <= node < n:
        raise ValueError(f"node {node!r} is outside 0..{n - 1}")


def _build(n: int, edges: Edges, keep_loops: bool = False) -> tuple[list[list[int]], list[list[int]]]:
    """Return sorted outgoing lists and incoming lists, with repeated edges merged."""
    if type(n) is not int or n < 1:
        raise ValueError(f"n must be a positive integer, got {n!r}")
    outgoing: list[set[int]] = [set() for _ in range(n)]
    incoming: list[list[int]] = [[] for _ in range(n)]
    for edge in edges:
        if len(edge) != 2:
            raise ValueError(f"each edge needs exactly two nodes, got {edge!r}")
        u, v = edge
        _check_node(u, n)
        _check_node(v, n)
        if v in outgoing[u] or (u == v and not keep_loops):
            continue
        outgoing[u].add(v)
        incoming[v].append(u)
    return [sorted(nodes) for nodes in outgoing], incoming


# ---------- first version: plain backtracking ----------

def simple_paths_plain(n: int, edges: Edges, s: int, t: int) -> list[list[int]]:
    """Return every simple path from s to t. It can waste time in regions that never reach t."""
    outgoing, _ = _build(n, edges)
    _check_node(s, n)
    _check_node(t, n)
    result: list[list[int]] = []
    path, on_path = [s], {s}

    def visit(node: int) -> None:
        if node == t:
            result.append(path[:])  # copy, because path keeps changing
            return
        for nxt in outgoing[node]:
            if nxt not in on_path:
                path.append(nxt)
                on_path.add(nxt)
                visit(nxt)
                on_path.remove(nxt)  # undo, so another path can use this node
                path.pop()

    visit(s)
    return result


def simple_cycles_plain(n: int, edges: Edges, include_self_loops: bool = False) -> list[list[int]]:
    """Return every simple cycle once, starting and ending at its smallest node."""
    outgoing, _ = _build(n, edges, include_self_loops)
    result: list[list[int]] = []

    def visit(node: int, root: int, path: list[int], on_path: set[int]) -> None:
        for nxt in outgoing[node]:
            if nxt == root:
                result.append(path + [root])
            elif nxt > root and nxt not in on_path:  # nodes below root have had their turn
                path.append(nxt)
                on_path.add(nxt)
                visit(nxt, root, path, on_path)
                on_path.remove(nxt)
                path.pop()

    for root in range(n):
        visit(root, root, [root], {root})
    return result


# ---------- improved version: enter a node only if the goal can still be reached ----------

def _routes(outgoing: list[list[int]], incoming: list[list[int]],
            start: int, goal: int, lowest: int) -> Iterator[list[int]]:
    """Yield routes of one or more edges from start to goal, in lexicographic order.

    Nodes on a route are distinct, except that goal may equal start, which gives a cycle.
    Only nodes numbered lowest or higher are used.
    """
    path, on_path = [start], {start}

    def useful_steps(node: int) -> Iterator[int]:
        """Return the next nodes that can still reach goal without touching the current path."""
        reaches_goal = {goal}
        pending = [goal]
        while pending:  # search backward from goal
            for before in incoming[pending.pop()]:
                if before >= lowest and before not in on_path and before not in reaches_goal:
                    reaches_goal.add(before)
                    pending.append(before)
        return iter([nxt for nxt in outgoing[node] if nxt in reaches_goal])

    choices = [useful_steps(start)]  # one iterator of untried steps per node on the path
    while choices:
        nxt = next(choices[-1], None)
        if nxt is None:
            choices.pop()
            on_path.remove(path.pop())
        elif nxt == goal:
            yield path + [goal]
        else:
            path.append(nxt)
            on_path.add(nxt)
            choices.append(useful_steps(nxt))


def iter_simple_paths(n: int, edges: Edges, s: int, t: int) -> Iterator[list[int]]:
    """Return an iterator over the simple paths, so a caller can stop early."""
    outgoing, incoming = _build(n, edges)  # the checks run now, before the first next() call
    _check_node(s, n)
    _check_node(t, n)
    if s == t:
        return iter([[s]])  # longer routes would repeat s
    return _routes(outgoing, incoming, s, t, 0)


def iter_simple_cycles(n: int, edges: Edges, include_self_loops: bool = False) -> Iterator[list[int]]:
    """Return an iterator over the simple cycles, so a caller can stop early."""
    outgoing, incoming = _build(n, edges, include_self_loops)
    return (cycle for root in range(n) for cycle in _routes(outgoing, incoming, root, root, root))


def simple_paths(n: int, edges: Edges, s: int, t: int) -> list[list[int]]:
    """Return every simple path from s to t."""
    return list(iter_simple_paths(n, edges, s, t))


def simple_cycles(n: int, edges: Edges, include_self_loops: bool = False) -> list[list[int]]:
    """Return every simple cycle once, starting and ending at its smallest node."""
    return list(iter_simple_cycles(n, edges, include_self_loops))


# ---------- text form ----------

def _read_numbers(line: str, count: int) -> list[int]:
    """Read exactly count non-negative integers written with the ten ASCII digits."""
    fields = line.split()
    if len(fields) != count or any(not set(field) <= ASCII_DIGITS for field in fields):
        raise ValueError(f"expected {count} non-negative integers, got {line!r}")
    return [int(field) for field in fields]


def solve(text: str) -> str:
    """Read the text input and return the text output, without a final newline."""
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("the input is empty")
    n, m, s, t = _read_numbers(lines[0], 4)
    if len(lines) - 1 != m:
        raise ValueError(f"the header promises {m} edges, but {len(lines) - 1} lines follow")
    edges = [_read_numbers(line, 2) for line in lines[1:]]
    paths = simple_paths(n, edges, s, t)
    cycles = simple_cycles(n, edges)
    output = [f"PATHS {len(paths)}"]
    output += [" ".join(map(str, path)) for path in paths]
    output.append(f"CYCLES {len(cycles)}")
    output += [" ".join(map(str, cycle)) for cycle in cycles]
    return "\n".join(output)


# ---------- variant and follow-ups ----------

def all_simple_paths(n: int, edges: Edges) -> list[list[int]]:
    """Variant 1: Return every simple path with at least one edge, between any two nodes."""
    outgoing, _ = _build(n, edges)
    result: list[list[int]] = []
    for start in range(n):
        path, on_path = [start], {start}
        choices = [iter(outgoing[start])]
        while choices:
            nxt = next(choices[-1], None)
            if nxt is None:
                choices.pop()
                on_path.remove(path.pop())
            elif nxt not in on_path:
                path.append(nxt)
                on_path.add(nxt)
                result.append(path[:])  # every extension is an answer, so no pruning is needed
                choices.append(iter(outgoing[nxt]))
    return result


def has_cycle(n: int, edges: Edges, include_self_loops: bool = False) -> bool:
    """Follow-up 1: Return True when the graph has at least one directed cycle."""
    outgoing, _ = _build(n, edges, include_self_loops)
    new, active, done = 0, 1, 2
    state = [new] * n
    for root in range(n):
        if state[root] != new:
            continue
        state[root] = active
        stack = [(root, iter(outgoing[root]))]
        while stack:
            node, steps = stack[-1]
            nxt = next(steps, None)
            if nxt is None:
                state[node] = done
                stack.pop()
            elif state[nxt] == active:  # an edge back into the current path closes a cycle
                return True
            elif state[nxt] == new:
                state[nxt] = active
                stack.append((nxt, iter(outgoing[nxt])))
    return False


def canonical_cycle(nodes: Sequence[int]) -> list[int]:
    """Follow-up 2: Return the cycle rotated to its smallest node, with that node repeated at the end.

    The input lists each node once, so [1, 2, 0] stands for 1 -> 2 -> 0 -> 1.
    """
    if not nodes or len(set(nodes)) != len(nodes):
        raise ValueError(f"a simple cycle needs one or more distinct nodes, got {nodes!r}")
    first = min(range(len(nodes)), key=nodes.__getitem__)
    return [*nodes[first:], *nodes[:first], nodes[first]]

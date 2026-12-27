"""Lists every simple route by trying each order of distinct nodes, then scores those routes for every API."""
from __future__ import annotations

import itertools
import random
import unittest

SEED = 20261211
RANDOM_GRAPHS = 300
BIG_N = 200_000  # the largest n and m that question.md allows

EXAMPLE_EDGES = [(0, 1), (1, 2), (0, 3), (3, 4), (4, 2)]
TIE_EDGES = [(0, 1), (1, 4), (0, 2), (2, 4), (0, 3), (3, 4)]


def oracle_neighbors(n, edges):
    """Neighbor sets of the undirected graph, read straight from the edge list."""
    nbrs = [set() for _ in range(n)]
    for u, v in edges:
        nbrs[u].add(v)
        nbrs[v].add(u)
    return nbrs


def all_routes(n, edges, start, dest):
    """Every simple route from start to dest, found by trying each order of distinct middle nodes."""
    if start == dest:
        return [(start,)]
    linked = set()
    for u, v in edges:
        linked.add((u, v))
        linked.add((v, u))
    others = [x for x in range(n) if x not in (start, dest)]
    routes = []
    for size in range(len(others) + 1):
        for middle in itertools.permutations(others, size):
            route = (start,) + middle + (dest,)
            if all((a, b) in linked for a, b in zip(route, route[1:])):
                routes.append(route)
    return routes


def cycle_routes(n, start, dest):
    """On the cycle 0-1-...-(n-1)-0 the only simple routes are the two arcs between the ends."""
    if start == dest:
        return [(start,)]
    forward = tuple((start + i) % n for i in range((dest - start) % n + 1))
    backward = tuple((start - i) % n for i in range((start - dest) % n + 1))
    return [forward, backward]


def line_routes(start, dest):
    """On the path graph 0-1-...-(n-1) the only simple route is the stretch between the ends."""
    step = 1 if dest >= start else -1
    return [tuple(range(start, dest + step, step))]


def broken_on(route, broken):
    return sum(1 for x in route if x in broken)


def oracle_avoid(routes, broken):
    """Fewest nodes over routes that touch no broken node, or -1."""
    return min((len(r) for r in routes if broken_on(r, broken) == 0), default=-1)


def oracle_best_routes(routes, broken):
    """Every route that touches no broken node and has the fewest nodes."""
    best = oracle_avoid(routes, broken)
    return {r for r in routes if len(r) == best and broken_on(r, broken) == 0}


def oracle_ignore(routes):
    """Fewest nodes over all routes, or -1."""
    return min((len(r) for r in routes), default=-1)


def oracle_lex(routes, broken):
    """Smallest (broken count, node count) pair over all routes, or (-1, -1)."""
    return min(((broken_on(r, broken), len(r)) for r in routes), default=(-1, -1))


def oracle_budget(routes, broken, k):
    """Fewest nodes over routes that touch at most k broken nodes, or -1."""
    return min((len(r) for r in routes if broken_on(r, broken) <= k), default=-1)


def practice_text(n, edges, broken_ids, start, dest, trailing_newline=True):
    """The input in the practice-page format that question.md describes."""
    lines = [f"{n} {len(edges)}"]
    lines += [f"{u} {v}" for u, v in edges]
    lines.append(str(len(broken_ids)))
    lines.append(" ".join(str(x) for x in broken_ids))
    lines.append(f"{start} {dest}")
    text = "\n".join(lines)
    return text + "\n" if trailing_newline else text


def adjacency_input(n, edges, rng, shape=None):
    """An adjacency list that keeps every parallel edge and self-loop, in one of several valid shapes."""
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        if u != v:
            adj[v].append(u)
    if shape is None:
        shape = rng.randrange(4)
    if shape == 1:
        for row in adj:
            rng.shuffle(row)
    elif shape == 2:
        adj = [sorted(set(row), reverse=True) for row in adj]
    elif shape == 3:
        adj = tuple(tuple(row) for row in adj)
    return adj


def fresh(adj):
    """A copy the solution may change without touching the next call's input."""
    if isinstance(adj, tuple):
        return adj
    return [list(row) for row in adj]


def broken_input(ids, rng):
    """The broken ids as a list (repeats kept), tuple, set or frozenset.

    question.md hands the broken ids over as a set or as a list that may repeat an id. The test
    does not pass a one-shot iterator, because a correct answer may test membership with `in`
    more than once, and an iterator would be used up by the first test.
    """
    shape = rng.randrange(4)
    if shape == 0:
        return list(ids)
    if shape == 1:
        return tuple(ids)
    if shape == 2:
        return set(ids)
    return frozenset(ids)


def _short(value, limit=300):
    text = repr(value)
    return text if len(text) <= limit else text[:limit] + "..."


def random_graph(rng):
    n = rng.randint(1, 7)
    pairs = [(u, v) for u in range(n) for v in range(u, n)]
    edges = []
    for _ in range(rng.randint(0, 12)):
        u, v = rng.choice(pairs)
        edges.append((v, u) if rng.random() < 0.5 else (u, v))
    ids = [rng.randrange(n) for _ in range(rng.randint(0, n))]  # may repeat an id
    start, dest = rng.randrange(n), rng.randrange(n)
    if rng.random() < 0.1:
        dest = start
    return n, edges, ids, start, dest


class BrokenRouteDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def same(label, got, want, inp):
            if got != want:
                self.fail(f"{label} got {_short(got)} want {_short(want)} seed {SEED} {_short(inp)}")

        def builder_case(n, edges, inp):
            nonlocal checked
            built = solution.build_adjacency(n, list(edges))
            same("build_adjacency neighbor sets", [set(row) for row in built],
                 oracle_neighbors(n, edges), inp)
            checked += 1

        def query_case(adj, routes, ids, start, dest, ks, inp, text=None):
            nonlocal checked
            broken = set(ids)
            same("shortest_route_avoiding",
                 solution.shortest_route_avoiding(fresh(adj), broken_input(ids, rng), start, dest),
                 oracle_avoid(routes, broken), inp)
            got = solution.shortest_route_path(fresh(adj), broken_input(ids, rng), start, dest)
            best = oracle_best_routes(routes, broken)
            if not best:
                same("shortest_route_path", got, None, inp)
            elif not isinstance(got, list) or tuple(got) not in best:
                self.fail(f"shortest_route_path returned {_short(got)}, which is not one shortest "
                          f"valid route, seed {SEED} {_short(inp)}")
            same("shortest_route_ignoring_broken",
                 solution.shortest_route_ignoring_broken(fresh(adj), start, dest),
                 oracle_ignore(routes), inp)
            same("fewest_broken_then_shortest",
                 solution.fewest_broken_then_shortest(fresh(adj), broken_input(ids, rng), start, dest),
                 oracle_lex(routes, broken), inp)
            checked += 4
            for k in ks:
                same(f"shortest_route_with_budget k={k}",
                     solution.shortest_route_with_budget(fresh(adj), broken_input(ids, rng), start, dest, k),
                     oracle_budget(routes, broken, k), inp)
                checked += 1
            if text is not None:
                same("solve_from_text", solution.solve_from_text(text), oracle_avoid(routes, broken), inp)
                checked += 1

        def small_case(n, edges, ids, start, dest):
            inp = (n, edges, ids, start, dest)
            builder_case(n, edges, inp)
            routes = all_routes(n, edges, start, dest)
            adj = adjacency_input(n, edges, rng)
            text = practice_text(n, edges, ids, start, dest, trailing_newline=rng.random() < 0.7)
            query_case(adj, routes, ids, start, dest, (0, 1, 2, 3, n + 1), inp, text)

        # Hand-picked edge cases first.
        cycle6 = [(i, (i + 1) % 6) for i in range(6)]
        k5 = list(itertools.combinations(range(5), 2))
        for args in [
            (5, EXAMPLE_EDGES, [1], 0, 2),
            (5, EXAMPLE_EDGES, [], 0, 2),
            (5, EXAMPLE_EDGES, [1, 4], 0, 2),
            (5, EXAMPLE_EDGES, [1, 1, 1], 0, 2),
            (5, EXAMPLE_EDGES, [0], 0, 2),
            (5, EXAMPLE_EDGES, [2], 0, 2),
            (5, EXAMPLE_EDGES, [0, 2], 2, 0),
            (5, EXAMPLE_EDGES, [], 3, 3),
            (5, EXAMPLE_EDGES, [3], 3, 3),
            (1, [], [], 0, 0),
            (1, [], [0], 0, 0),
            (1, [], [0, 0], 0, 0),
            (1, [(0, 0)], [], 0, 0),
            (2, [], [], 0, 1),
            (2, [(0, 1)], [], 1, 0),
            (2, [(0, 1), (0, 1), (1, 0)], [], 0, 1),
            (2, [(0, 1)], [1], 0, 1),
            (3, [(0, 0), (0, 1), (0, 1), (1, 1), (1, 2), (2, 1)], [], 0, 2),
            (6, [(0, 1), (1, 2), (3, 4), (4, 5), (5, 3)], [], 0, 4),
            (6, [(0, 1), (1, 2), (3, 4), (4, 5), (5, 3)], [], 3, 5),
            (5, TIE_EDGES, [], 0, 4),
            (5, TIE_EDGES, [1], 0, 4),
            (5, TIE_EDGES, [1, 2], 0, 4),
            (5, TIE_EDGES, [1, 2, 3], 0, 4),
            (6, [(0, 1), (1, 5), (0, 2), (2, 3), (3, 4), (4, 5)], [1], 0, 5),
            (7, [(0, 1), (1, 3), (0, 2), (2, 5), (5, 3), (3, 4), (4, 6)], [1, 4], 0, 6),
            (6, cycle6, [], 0, 3),
            (6, cycle6, [1], 0, 3),
            (6, cycle6, [1, 4], 0, 3),
            (6, cycle6, [1, 2, 4], 0, 3),
            (5, k5, [1, 2, 3], 0, 4),
            (5, k5, [0, 1, 2, 3, 4], 0, 4),
            (4, [(0, 1), (1, 2), (2, 3), (3, 0)], [0, 1, 2, 3], 0, 2),
        ]:
            small_case(*args)

        # The largest graphs question.md allows, where the routes are known in closed form.
        n = BIG_N
        cycle = [(i, (i + 1) % n) for i in range(n)]
        builder_case(n, cycle, ("cycle", n))
        cycle_adj = adjacency_input(n, cycle, rng, shape=3)
        for ids, start, dest, with_text in [
            ([n // 6], 0, n // 3, True),
            ([n // 6, n // 2 + n // 4], 0, n // 3, False),
            ([7, 7], 7, 7, False),
        ]:
            inp = ("cycle", n, ids, start, dest)
            text = practice_text(n, cycle, ids, start, dest) if with_text else None
            query_case(cycle_adj, cycle_routes(n, start, dest), ids, start, dest, (0, 1), inp, text)
        line = [(i, i + 1) for i in range(n - 1)]
        line_adj = adjacency_input(n, line, rng, shape=3)
        inp = ("line", n, [], 0, n - 1)
        query_case(line_adj, line_routes(0, n - 1), [], 0, n - 1, (0,), inp)

        # A mid-size cycle for equal arcs and for routes that wrap past node 0.
        n = 2000
        cycle = [(i, (i + 1) % n) for i in range(n)]
        cycle_adj = adjacency_input(n, cycle, rng, shape=0)
        for ids, start, dest in [([], 0, n // 2), ([n - 1, 1], 0, n // 2), ([], n - 3, 5), ([2], n - 3, 5)]:
            inp = ("cycle", n, ids, start, dest)
            query_case(cycle_adj, cycle_routes(n, start, dest), ids, start, dest, (0, 1, 2), inp)

        # Random small inputs until at least 500 comparisons and RANDOM_GRAPHS graphs have run.
        graphs = 0
        while checked < 500 or graphs < RANDOM_GRAPHS:
            small_case(*random_graph(rng))
            graphs += 1


if __name__ == "__main__":
    unittest.main()

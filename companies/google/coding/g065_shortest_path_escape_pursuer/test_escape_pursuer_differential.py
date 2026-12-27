"""Every fewest-edge route by exhaustive search, with Bob's possible positions simulated one step at a time."""
from __future__ import annotations

import random
import unittest
from collections import Counter

SEED = 20261211
RULES = ((False, False), (False, True), (True, False), (True, True))

G1 = (6, [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (2, 5)])
G1B = (7, [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (2, 6), (6, 5)])
G2 = (7, [(0, 1), (1, 2), (2, 3), (0, 4), (4, 5), (5, 3), (6, 4)])


def oracle_neighbors(n, edges):
    """Distinct neighbors of each node. A self-loop never helps anyone move."""
    nbrs = [set() for _ in range(n)]
    for u, v in edges:
        if u != v:
            nbrs[u].add(v)
            nbrs[v].add(u)
    return nbrs


def oracle_adjacency_counts(n, edges):
    """For each node, how many times each other node is listed as its neighbor."""
    counts = [Counter() for _ in range(n)]
    for u, v in edges:
        if u != v:
            counts[u][v] += 1
            counts[v][u] += 1
    return counts


def oracle_multiplicity(edges):
    """How many parallel copies each undirected edge has."""
    return Counter((min(u, v), max(u, v)) for u, v in edges if u != v)


def oracle_shortest_routes(n, nbrs, s, t):
    """Try every simple path with 0, 1, 2, ... edges and return all of the first length that reaches t."""
    for length in range(n):
        found = []

        def walk(path, seen):
            u = path[-1]
            if len(path) - 1 == length:
                if u == t:
                    found.append(list(path))
                return
            for v in sorted(nbrs[u]):
                if v not in seen:
                    seen.add(v)
                    path.append(v)
                    walk(path, seen)
                    path.pop()
                    seen.remove(v)

        walk([s], {s})
        if found:
            return found
    return []


def oracle_count(routes, mult):
    """Count routes edge by edge, so each parallel copy of an edge gives a separate route."""
    total = 0
    for route in routes:
        ways = 1
        for a, b in zip(route, route[1:]):
            ways *= mult[(min(a, b), max(a, b))]
        total += ways
    return total


def bob_positions(nbrs, bob, steps):
    """reach[i] is every node Bob can stand on at time i when he may move or wait each step."""
    reach = [{bob}]
    for _ in range(steps):
        cur = set(reach[-1])
        for x in reach[-1]:
            cur |= nbrs[x]
        reach.append(cur)
    return reach


def caught_on_arrival(x, i, prev, reach, target, ties_safe, target_safe):
    """Alice stands on x at time i after standing on prev at time i - 1 (prev is None at the start)."""
    if ties_safe or (target_safe and x == target):
        # A tie is safe, so only a Bob who already stood on x before Alice arrived catches her.
        return prev is not None and prev != x and x in reach[i - 1]
    return x in reach[i]


def caught_in_step(u, v, i, reach, target, ties_safe, target_safe):
    """Alice moves from u at time i to v at time i + 1, or waits when u == v."""
    if v != u and v in reach[i]:
        return True  # Bob walks the same edge the other way and they meet mid-step.
    return caught_on_arrival(v, i + 1, u, reach, target, ties_safe, target_safe)


def route_caught(route, reach, target, ties_safe, target_safe):
    if caught_on_arrival(route[0], 0, None, reach, target, ties_safe, target_safe):
        return True
    return any(caught_in_step(route[i], route[i + 1], i, reach, target, ties_safe, target_safe)
               for i in range(len(route) - 1))


def oracle_safe_routes(n, nbrs, routes, target, bob, ties_safe, target_safe):
    reach = bob_positions(nbrs, bob, n + 2)
    return [r for r in routes if not route_caught(r, reach, target, ties_safe, target_safe)]


def oracle_any_route(n, nbrs, s, t, bob, ties_safe, target_safe):
    """Grow the set of nodes Alice can safely stand on at each time, letting her move or wait."""
    horizon = 2 * n + 2
    reach = bob_positions(nbrs, bob, horizon + 2)
    if caught_on_arrival(s, 0, None, reach, t, ties_safe, target_safe):
        return False
    frontier = {s}
    for i in range(horizon):
        if t in frontier:
            return True
        frontier = {v for u in frontier for v in nbrs[u] | {u}
                    if not caught_in_step(u, v, i, reach, t, ties_safe, target_safe)}
        if not frontier:
            return False
    return t in frontier


def random_graph(rng):
    n = rng.randint(1, 7)
    p = rng.choice([0.2, 0.35, 0.5, 0.7])
    edges = [(u, v) if rng.random() < 0.5 else (v, u)
             for u in range(n) for v in range(u + 1, n) if rng.random() < p]
    if rng.random() < 0.3:
        x = rng.randrange(n)
        edges.append((x, x))
    if edges and rng.random() < 0.3:
        u, v = rng.choice(edges)
        edges.append((v, u) if rng.random() < 0.5 else (u, v))
    rng.shuffle(edges)
    s, t, b = rng.randrange(n), rng.randrange(n), rng.randrange(n)
    roll = rng.random()
    if roll < 0.12:
        b = s
    elif roll < 0.24:
        b = t
    elif roll < 0.36:
        t = s
    return n, edges, s, t, b


class EscapePursuerDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        def check(n, edges, s, t, b):
            case = (n, edges, s, t, b)
            nbrs = oracle_neighbors(n, edges)
            routes = oracle_shortest_routes(n, nbrs, s, t)
            # The contract does not say how often a self-loop is listed, so only other nodes are compared.
            adj = solution.build_adjacency(n, list(edges))
            want_adj = oracle_adjacency_counts(n, edges)
            if len(adj) != n or any(Counter(x for x in adj[u] if x != u) != want_adj[u] for u in range(n)):
                self.fail(f"build_adjacency seed {SEED} {case!r}")
            want_len = len(routes[0]) - 1 if routes else -1
            if solution.shortest_path_length(n, list(edges), s, t) != want_len:
                self.fail(f"shortest_path_length seed {SEED} {case!r}")
            if solution.nodes_on_shortest_paths(n, list(edges), s, t) != {x for r in routes for x in r}:
                self.fail(f"nodes_on_shortest_paths seed {SEED} {case!r}")
            if solution.count_shortest_paths(n, list(edges), s, t) != oracle_count(routes, oracle_multiplicity(edges)):
                self.fail(f"count_shortest_paths seed {SEED} {case!r}")
            done = 4
            for ts, tg in RULES:
                rule_case = (n, edges, s, t, b, ts, tg)
                safe = oracle_safe_routes(n, nbrs, routes, t, b, ts, tg)
                if solution.can_escape(n, list(edges), s, t, b, ties_safe=ts, target_safe=tg) != bool(safe):
                    self.fail(f"can_escape seed {SEED} {rule_case!r}")
                got = solution.escape_route(n, list(edges), s, t, b, ties_safe=ts, target_safe=tg)
                if (got is None) != (not safe) or (got is not None and list(got) not in safe):
                    self.fail(f"escape_route seed {SEED} {rule_case!r} got {got!r}")
                want_any = oracle_any_route(n, nbrs, s, t, b, ts, tg)
                if solution.can_escape_any_route(n, list(edges), s, t, b, ties_safe=ts, target_safe=tg) != want_any:
                    self.fail(f"can_escape_any_route seed {SEED} {rule_case!r}")
                done += 3
                if not ts and not tg:
                    if solution.can_escape_fast(n, list(edges), s, t, b) != bool(safe):
                        self.fail(f"can_escape_fast seed {SEED} {case!r}")
                    done += 1
            return done

        # The oracle must reproduce the worked examples in question.md.
        g1_nbrs = oracle_neighbors(*G1)
        g1_routes = oracle_shortest_routes(6, g1_nbrs, 0, 4)
        self.assertEqual(sorted(g1_routes), [[0, 1, 3, 4], [0, 2, 3, 4]])
        self.assertEqual(oracle_safe_routes(6, g1_nbrs, g1_routes, 4, 5, False, False), [])
        g1b_nbrs = oracle_neighbors(*G1B)
        g1b_routes = oracle_shortest_routes(7, g1b_nbrs, 0, 4)
        self.assertEqual(len(oracle_safe_routes(7, g1b_nbrs, g1b_routes, 4, 5, False, False)), 2)
        g2_nbrs = oracle_neighbors(*G2)
        g2_routes = oracle_shortest_routes(7, g2_nbrs, 0, 3)
        self.assertEqual(oracle_safe_routes(7, g2_nbrs, g2_routes, 3, 6, False, False), [])
        self.assertEqual(oracle_safe_routes(7, g2_nbrs, g2_routes, 3, 6, False, True), [[0, 1, 2, 3]])

        checked = 0
        # Hand-picked graphs, tried with every choice of start, target and Bob.
        samples = [
            (1, []),
            (1, [(0, 0)]),
            (2, [(0, 1)]),
            (2, []),
            (3, [(0, 0), (0, 1), (0, 1), (1, 2)]),
            (3, [(0, 1), (1, 0), (1, 2), (2, 1), (2, 2)]),
            (4, [(0, 1), (1, 2), (2, 3)]),
            (4, [(0, 1), (0, 2), (1, 2), (1, 3), (2, 3)]),
            (4, [(0, 1), (1, 2), (2, 3), (3, 0)]),
            (4, [(u, v) for u in range(4) for v in range(u + 1, 4)]),
            (5, [(0, 1), (2, 3)]),
            (5, [(0, 1), (1, 2), (2, 3), (3, 4), (4, 0)]),
            (6, [(0, 1), (0, 2), (1, 3), (2, 3), (3, 5), (2, 4), (4, 5)]),
            (6, [(0, 1), (2, 3), (4, 5), (0, 2), (1, 3), (2, 4), (3, 5)]),
            # Bob ties Alice at the only inner node and at the target, and a same-level
            # edge 5-2 offers a longer detour that is not a shortest route.
            (6, [(0, 1), (1, 2), (3, 1), (0, 4), (4, 5), (5, 2)]),
            G1,
            G1B,
            G2,
        ]
        for n, edges in samples:
            for s in range(n):
                for t in range(n):
                    for b in range(n):
                        checked += check(n, edges, s, t, b)

        rng = random.Random(SEED)
        rounds = 0
        while checked < 500 or rounds < 1500:
            checked += check(*random_graph(rng))
            rounds += 1


if __name__ == "__main__":
    unittest.main()

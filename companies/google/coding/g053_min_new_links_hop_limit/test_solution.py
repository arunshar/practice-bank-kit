"""Tests for g053. Run: practicebank test g053 --target solution"""

import random
import unittest
from itertools import combinations

from solution import (
    UnionFind,
    hub_upper_bound,
    min_links_ttl_one,
    min_links_unlimited,
    min_new_links,
    min_new_links_exact,
    normalize_edges,
)

INF = float("inf")


def brute_force(n, connections, ttl):
    """Try every subset of missing edges and keep the smallest valid one.

    ttl=None means no limit. Uses Floyd-Warshall, independent of solution.py.
    """
    if n <= 1:
        return 0
    limit = INF if ttl is None else ttl
    have = {(min(u, v), max(u, v)) for u, v in connections if u != v}
    missing = [p for p in combinations(range(1, n + 1), 2) if p not in have]
    best = None
    for mask in range(1 << len(missing)):
        size = bin(mask).count("1")
        if best is not None and size >= best:
            continue
        d = [[0 if i == j else INF for j in range(n + 1)] for i in range(n + 1)]
        chosen = list(have) + [missing[i] for i in range(len(missing)) if mask >> i & 1]
        for u, v in chosen:
            d[u][v] = d[v][u] = 1
        for k in range(1, n + 1):
            for i in range(1, n + 1):
                dik = d[i][k]
                for j in range(1, n + 1):
                    if dik + d[k][j] < d[i][j]:
                        d[i][j] = dik + d[k][j]
        if all(d[i][j] < INF and d[i][j] <= limit for i in range(1, n + 1) for j in range(1, n + 1)):
            best = size
    return best


def apply_and_check_diameter(n, connections, extra, ttl):
    adj = {i: set() for i in range(1, n + 1)}
    for u, v in list(connections) + list(extra):
        if u != v:
            adj[u].add(v)
            adj[v].add(u)
    for s in adj:
        dist = {s: 0}
        frontier = [s]
        while frontier:
            nxt = []
            for u in frontier:
                for w in adj[u]:
                    if w not in dist:
                        dist[w] = dist[u] + 1
                        nxt.append(w)
            frontier = nxt
        if len(dist) < n or max(dist.values()) > ttl:
            return False
    return True


class TestRecordExamples(unittest.TestCase):
    def test_ttl_one_example(self):
        self.assertEqual(min_new_links(4, [[1, 2], [2, 3]], 1), 4)
        self.assertEqual(min_links_ttl_one(4, [[1, 2], [2, 3]]), 4)

    def test_unlimited_example(self):
        self.assertEqual(min_new_links(4, [[1, 2], [2, 3]]), 1)
        self.assertEqual(min_links_unlimited(4, [[1, 2], [2, 3]]), 1)


class TestEdgeCases(unittest.TestCase):
    def test_empty_and_single(self):
        self.assertEqual(min_new_links(0, []), 0)
        self.assertEqual(min_new_links(1, []), 0)
        self.assertEqual(min_new_links(1, [], 1), 0)
        self.assertEqual(min_new_links(1, [[1, 1]], 0), 0)

    def test_no_edges(self):
        self.assertEqual(min_new_links(5, []), 4)
        self.assertEqual(min_new_links(5, [], 1), 10)
        self.assertEqual(min_new_links(5, [], 2), 4)  # a star

    def test_duplicates_and_self_loops(self):
        conns = [[1, 2], [2, 1], [1, 2], [3, 3], [2, 3]]
        self.assertEqual(normalize_edges(3, conns), {(1, 2), (2, 3)})
        self.assertEqual(min_new_links(3, conns, 1), 1)
        self.assertEqual(min_new_links(3, conns), 0)

    def test_already_complete(self):
        conns = [list(p) for p in combinations(range(1, 6), 2)]
        self.assertEqual(min_new_links(5, conns, 1), 0)
        self.assertEqual(min_new_links(5, conns), 0)

    def test_ttl_at_least_n_minus_one(self):
        # A path of 4 has diameter 3 = n - 1, so nothing is needed.
        path = [[1, 2], [2, 3], [3, 4]]
        self.assertEqual(min_new_links(4, path, 3), 0)
        self.assertEqual(min_new_links(4, path, 100), 0)
        self.assertEqual(min_new_links(4, path, 2), 1)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            min_new_links(3, [[1, 4]])
        with self.assertRaises(ValueError):
            min_new_links(3, [[1, 2]], 0)
        with self.assertRaises(ValueError):
            min_new_links(-1, [])

    def test_large_values(self):
        n = 200_000
        conns = [[i, i + 1] for i in range(1, n, 2)]  # n/2 disjoint pairs
        self.assertEqual(min_new_links(n, conns), n // 2 - 1)
        self.assertEqual(min_links_ttl_one(n, conns), n * (n - 1) // 2 - n // 2)

    def test_hub_plan_can_overshoot(self):
        conns = [[1, 3], [1, 5], [2, 3], [2, 4], [2, 5], [3, 4], [4, 6]]
        self.assertEqual(len(hub_upper_bound(6, conns)), 2)
        self.assertEqual(min_new_links(6, conns, 2), 1)
        self.assertEqual(brute_force(6, conns, 2), 1)

    def test_union_find(self):
        uf = UnionFind(5)
        self.assertTrue(uf.union(1, 2))
        self.assertFalse(uf.union(2, 1))
        self.assertTrue(uf.union(3, 4))
        self.assertTrue(uf.union(2, 4))
        self.assertEqual(uf.find(1), uf.find(3))
        self.assertEqual(uf.components, 2)

    def test_hub_plan_is_valid(self):
        conns = [[1, 2], [3, 4], [4, 5]]
        plan = hub_upper_bound(5, conns)
        self.assertTrue(apply_and_check_diameter(5, conns, plan, 2))


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(53)
        for _ in range(150):
            n = rng.randint(1, 5)
            pairs = list(combinations(range(1, n + 1), 2))
            conns = [list(p) for p in pairs if rng.random() < 0.4]
            if n >= 1 and rng.random() < 0.3:
                v = rng.randint(1, n)
                conns.append([v, v])  # self-loop
            if conns and rng.random() < 0.3:
                u, v = conns[0]
                conns.append([v, u])  # reversed duplicate
            for ttl in [None, 1, 2, 3, 4]:
                expected = brute_force(n, conns, ttl)
                self.assertEqual(min_new_links(n, conns, ttl), expected, (n, conns, ttl))
                if ttl is not None and n >= 2:
                    self.assertEqual(min_new_links_exact(n, conns, ttl), expected)
                    plan = hub_upper_bound(n, conns)
                    if ttl >= 2:
                        self.assertGreaterEqual(len(plan), expected)
                        self.assertTrue(apply_and_check_diameter(n, conns, plan, ttl))


class TestAdversarial(unittest.TestCase):
    def test_two_machines(self):
        self.assertEqual(min_new_links(2, [], 1), 1)
        self.assertEqual(min_new_links(2, [[2, 1]], 1), 0)
        with self.assertRaises(ValueError):
            min_new_links(2, [], 0)

    def test_ttl_n_minus_one_disconnected(self):
        # ttl = n - 1 behaves like no limit even when the graph is split.
        self.assertEqual(min_new_links(5, [[1, 2], [3, 4]], 4), 2)
        self.assertEqual(brute_force(5, [[1, 2], [3, 4]], 4), 2)

    def test_only_self_loops(self):
        conns = [[1, 1], [2, 2], [3, 3]]
        self.assertEqual(min_new_links(3, conns, 1), 3)
        self.assertEqual(min_new_links(3, conns), 2)

    def test_path_needs_more_than_one_for_ttl_two(self):
        path = [[i, i + 1] for i in range(1, 6)]
        self.assertEqual(min_new_links(6, path, 2), brute_force(6, path, 2))


if __name__ == "__main__":
    unittest.main()

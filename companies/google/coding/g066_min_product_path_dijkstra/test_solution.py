"""Tests for g066. Run with: practicebank test g066 --target solution"""

import math
import random
import unittest

from solution import (
    MOD,
    min_product_path,
    min_product_path_log,
    min_product_path_mod,
    min_product_path_undirected,
    min_product_path_with_route,
    min_product_path_with_zeros,
    solve,
)


def brute_force(n, edges, s, t, undirected=False):
    """Enumerate every simple path with DFS. Simple paths suffice because every weight is
    at least 1, so a repeated vertex never lowers the product. Use for positive weights only."""
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
        if undirected:
            adj[v].append((u, w))
    best = [None]
    seen = [False] * n

    def dfs(u, prod):
        if u == t:
            if best[0] is None or prod < best[0]:
                best[0] = prod
            return
        seen[u] = True
        for v, w in adj[u]:
            if not seen[v]:
                dfs(v, prod * w)
        seen[u] = False

    dfs(s, 1)
    return -1 if best[0] is None else best[0]


def brute_force_walks_with_zeros(n, edges, s, t):
    """Bellman-Ford style over walks of length <= 2n, exact integers. Handles zero weights."""
    best = [None] * n
    best[s] = 1
    for _ in range(2 * n + 1):
        changed = False
        for u, v, w in edges:
            if best[u] is not None:
                c = best[u] * w
                if best[v] is None or c < best[v]:
                    best[v] = c
                    changed = True
        if not changed:
            break
    return -1 if best[t] is None else best[t]


def random_graph(rng, n, m, wlo=1, whi=10):
    return [(rng.randrange(n), rng.randrange(n), rng.randint(wlo, whi)) for _ in range(m)]


def path_cost(path, edges, undirected=False):
    """Cheapest product along a given vertex path, using the best parallel edge per step."""
    total = 1
    for a, b in zip(path, path[1:]):
        ws = [w for u, v, w in edges if (u, v) == (a, b) or (undirected and (v, u) == (a, b))]
        assert ws, f"edge {a}->{b} missing"
        total *= min(ws)
    return total


class TestExamples(unittest.TestCase):
    EX1 = (4, [(0, 1, 2), (1, 3, 3), (0, 2, 3), (2, 3, 3)], 0, 3)

    def test_example_1(self):
        self.assertEqual(min_product_path(*self.EX1), 6)

    def test_example_1_route(self):
        cost, path = min_product_path_with_route(*self.EX1)
        self.assertEqual((cost, path), (6, [0, 1, 3]))

    def test_example_1_text(self):
        self.assertEqual(solve("4 4 0 3\n0 1 2\n1 3 3\n0 2 3\n2 3 3\n"), "6")

    def test_unreachable(self):
        self.assertEqual(min_product_path(3, [(0, 1, 5)], 0, 2), -1)
        self.assertEqual(solve("3 1 0 2\n0 1 5\n"), "-1")

    def test_single_vertex(self):
        self.assertEqual(min_product_path(1, [], 0, 0), 1)


class TestEdgeCases(unittest.TestCase):
    def test_no_edges_distinct(self):
        self.assertEqual(min_product_path(2, [], 0, 1), -1)
        self.assertEqual(min_product_path_with_route(2, [], 0, 1), (-1, []))

    def test_s_equals_t_with_self_loop(self):
        self.assertEqual(min_product_path(2, [(0, 0, 1), (0, 1, 4)], 0, 0), 1)

    def test_direction_matters(self):
        edges = [(1, 0, 2)]
        self.assertEqual(min_product_path(2, edges, 0, 1), -1)
        self.assertEqual(min_product_path_undirected(2, edges, 0, 1), 2)

    def test_parallel_edges(self):
        self.assertEqual(min_product_path(2, [(0, 1, 9), (0, 1, 2), (0, 1, 5)], 0, 1), 2)

    def test_more_edges_can_be_cheaper(self):
        # 2*2*2 = 8 beats the direct edge of 9, so hop count does not decide.
        edges = [(0, 3, 9), (0, 1, 2), (1, 2, 2), (2, 3, 2)]
        self.assertEqual(min_product_path(4, edges, 0, 3), 8)

    def test_weight_one_ties(self):
        edges = [(0, 1, 1), (1, 2, 1), (0, 2, 1)]
        cost, path = min_product_path_with_route(3, edges, 0, 2)
        self.assertEqual(cost, 1)
        self.assertEqual(path_cost(path, edges), 1)

    def test_sum_vs_product_differ(self):
        # Weights 1, 1, 10 give sum 12 and product 10. Weights 5, 5 give sum 10 and product 25.
        # Additive Dijkstra would pick the second path, but the product objective picks the first.
        edges = [(0, 1, 1), (1, 2, 1), (2, 3, 10), (0, 4, 5), (4, 3, 5)]
        self.assertEqual(min_product_path(5, edges, 0, 3), 10)

    def test_large_values_exact(self):
        n = 200
        edges = [(i, i + 1, 10) for i in range(n - 1)]
        self.assertEqual(min_product_path(n, edges, 0, n - 1), 10 ** 199)
        self.assertEqual(min_product_path_mod(n, edges, 0, n - 1), pow(10, 199, MOD))

    def test_large_near_tie_exact(self):
        # Three edges of 10 cost 1000. Ten edges of 2 cost 1024. Exact integers pick 1000.
        edges = [(0, 1, 10), (1, 2, 10), (2, 12, 10), (0, 3, 2)]
        edges += [(i, i + 1, 2) for i in range(3, 11)] + [(11, 12, 2)]
        self.assertEqual(min_product_path(13, edges, 0, 12), 1000)


class TestVariants(unittest.TestCase):
    def test_log_variant_matches_example(self):
        self.assertAlmostEqual(min_product_path_log(*TestExamples.EX1), 6.0, places=9)

    def test_log_variant_real_weights(self):
        edges = [(0, 1, 1.5), (1, 2, 1.5), (0, 2, 2.5)]
        self.assertAlmostEqual(min_product_path_log(3, edges, 0, 2), 2.25, places=9)

    def test_log_variant_unreachable_and_overflow(self):
        self.assertEqual(min_product_path_log(2, [], 0, 1), -1.0)
        n = 400
        edges = [(i, i + 1, 10.0) for i in range(n - 1)]
        self.assertEqual(min_product_path_log(n, edges, 0, n - 1), math.inf)

    def test_log_variant_rejects_small_weight(self):
        with self.assertRaises(ValueError):
            min_product_path_log(2, [(0, 1, 0.5)], 0, 1)

    def test_zero_weight(self):
        edges = [(0, 1, 7), (1, 2, 0), (2, 3, 9), (0, 3, 2)]
        self.assertEqual(min_product_path_with_zeros(4, edges, 0, 3), 0)

    def test_zero_weight_unusable(self):
        # The zero edge cannot reach t, so the answer stays positive.
        edges = [(0, 1, 3), (0, 2, 0)]
        self.assertEqual(min_product_path_with_zeros(3, edges, 0, 1), 3)

    def test_zero_cycle_when_s_equals_t(self):
        self.assertEqual(min_product_path_with_zeros(2, [(0, 1, 5), (1, 0, 0)], 0, 0), 0)
        self.assertEqual(min_product_path_with_zeros(2, [(0, 1, 5)], 0, 0), 1)

    def test_mod_unreachable(self):
        self.assertEqual(min_product_path_mod(2, [], 0, 1), -1)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(66)
        for _ in range(400):
            n = rng.randint(1, 7)
            m = rng.randint(0, 12)
            edges = random_graph(rng, n, m)
            s, t = rng.randrange(n), rng.randrange(n)
            expected = brute_force(n, edges, s, t)
            self.assertEqual(min_product_path(n, edges, s, t), expected)
            cost, path = min_product_path_with_route(n, edges, s, t)
            if cost != -1:
                self.assertEqual(path[0], s)
                self.assertEqual(path[-1], t)
                self.assertEqual(path_cost(path, edges), cost)
            self.assertEqual(
                min_product_path_undirected(n, edges, s, t),
                brute_force(n, edges, s, t, undirected=True),
            )
            log_ans = min_product_path_log(n, edges, s, t)
            if expected == -1:
                self.assertEqual(log_ans, -1.0)
            else:
                self.assertTrue(math.isclose(log_ans, expected, rel_tol=1e-9))

    def test_zeros_against_brute_force(self):
        rng = random.Random(660)
        for _ in range(400):
            n = rng.randint(1, 7)
            m = rng.randint(0, 12)
            edges = random_graph(rng, n, m, wlo=0, whi=4)
            s, t = rng.randrange(n), rng.randrange(n)
            self.assertEqual(
                min_product_path_with_zeros(n, edges, s, t),
                brute_force_walks_with_zeros(n, edges, s, t),
            )

    def test_medium_random_against_bellman_ford(self):
        rng = random.Random(6606)
        for _ in range(20):
            n = rng.randint(20, 60)
            edges = random_graph(rng, n, rng.randint(0, 300))
            s, t = rng.randrange(n), rng.randrange(n)
            self.assertEqual(
                min_product_path(n, edges, s, t), brute_force_walks_with_zeros(n, edges, s, t)
            )


class TestAdversarial(unittest.TestCase):
    def test_all_weight_one_long_chain(self):
        n = 200
        edges = [(i, i + 1, 1) for i in range(n - 1)]
        self.assertEqual(min_product_path(n, edges, 0, n - 1), 1)

    def test_dijkstra_must_not_finalize_early_on_fewer_hops(self):
        # Greedy by hops would take 0->3 (weight 10); best is 0->1->2->3 = 1*2*3 = 6.
        edges = [(0, 3, 10), (0, 1, 1), (1, 2, 2), (2, 3, 3)]
        cost, path = min_product_path_with_route(4, edges, 0, 3)
        self.assertEqual((cost, path), (6, [0, 1, 2, 3]))

    def test_dense_max_constraints(self):
        rng = random.Random(66066)
        n, m = 200, 2000
        edges = random_graph(rng, n, m)
        s, t = 0, n - 1
        self.assertEqual(
            min_product_path(n, edges, s, t), brute_force_walks_with_zeros(n, edges, s, t)
        )

    def test_zero_edge_on_cycle_not_reaching_t(self):
        edges = [(0, 1, 2), (1, 0, 0), (2, 3, 5)]
        self.assertEqual(min_product_path_with_zeros(4, edges, 0, 1), 0)
        self.assertEqual(min_product_path_with_zeros(4, edges, 0, 3), -1)

if __name__ == "__main__":
    unittest.main()

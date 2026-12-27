"""Tests for g014. Run with: practicebank test g014 --target solution"""

import random
import unittest
from collections import deque
from typing import List, Sequence

from solution import solve_text, sum_of_distances, sum_of_distances_weighted


def brute_weighted(n: int, edges: Sequence[Sequence[int]]) -> List[int]:
    """O(n^2) baseline: one traversal from every node."""
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))
    out = []
    for s in range(n):
        dist = [-1] * n
        dist[s] = 0
        q = deque([s])
        while q:
            u = q.popleft()
            for v, w in adj[u]:
                if dist[v] < 0:
                    dist[v] = dist[u] + w
                    q.append(v)
        out.append(sum(dist))
    return out


def random_tree(rng: random.Random, n: int, max_w: int) -> list:
    labels = list(range(n))
    rng.shuffle(labels)
    edges = []
    for i in range(1, n):
        j = rng.randrange(i)
        a, b = labels[i], labels[j]
        if rng.random() < 0.5:
            a, b = b, a
        edges.append((a, b, rng.randint(1, max_w)))
    return edges


class TestExamples(unittest.TestCase):
    def test_unit_example(self):
        edges = [[0, 1], [0, 2], [2, 3], [2, 4], [2, 5]]
        self.assertEqual(sum_of_distances(6, edges), [8, 12, 6, 10, 10, 10])

    def test_weighted_example(self):
        self.assertEqual(sum_of_distances_weighted(3, [(0, 1, 2), (1, 2, 3)]), [7, 5, 8])

    def test_weighted_text_example(self):
        self.assertEqual(solve_text("3\n0 1 2\n1 2 3\n"), "7 5 8")


class TestEdgeCases(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(sum_of_distances(0, []), [])
        self.assertEqual(solve_text(""), "")

    def test_single(self):
        self.assertEqual(sum_of_distances(1, []), [0])
        self.assertEqual(solve_text("1\n"), "0")

    def test_two_nodes(self):
        self.assertEqual(sum_of_distances(2, [[1, 0]]), [1, 1])

    def test_star_ties(self):
        n = 5
        edges = [[0, i] for i in range(1, n)]
        self.assertEqual(sum_of_distances(n, edges), [4, 7, 7, 7, 7])

    def test_large_weights_exceed_32_bits(self):
        w = 10**9
        ans = sum_of_distances_weighted(3, [(0, 1, w), (1, 2, w)])
        self.assertEqual(ans, [3 * w, 2 * w, 3 * w])
        self.assertGreater(ans[0], 2**31)

    def test_long_chain_no_recursion(self):
        n = 200000
        edges = [(i, i + 1, 10**9) for i in range(n - 1)]
        ans = sum_of_distances_weighted(n, edges)
        expected_end = 10**9 * (n - 1) * n // 2
        self.assertEqual(ans[0], expected_end)
        self.assertEqual(ans[-1], expected_end)
        mid = n // 2
        left = mid * (mid + 1) // 2
        right = (n - 1 - mid) * (n - mid) // 2
        self.assertEqual(ans[mid], 10**9 * (left + right))


class TestAdversarial(unittest.TestCase):
    def test_large_star_heavy_weights(self):
        # Node 0 is a leaf here, so the BFS root is not the center.
        n = 200000
        w = 10**9
        edges = [(i, n - 1, w) for i in range(n - 1)]
        ans = sum_of_distances_weighted(n, edges)
        self.assertEqual(ans[n - 1], w * (n - 1))
        leaf_sum = w + 2 * w * (n - 2)
        self.assertEqual(ans[0], leaf_sum)
        self.assertEqual(ans[n // 2], leaf_sum)

    def test_heavy_middle_edge(self):
        # Path 0 -1- 1 -100- 2 -1- 3: a heavy middle edge.
        edges = [(1, 0, 1), (2, 1, 100), (3, 2, 1)]
        self.assertEqual(sum_of_distances_weighted(4, edges), brute_weighted(4, edges))
        self.assertEqual(sum_of_distances_weighted(4, edges), [204, 202, 202, 204])

    def test_text_with_odd_whitespace(self):
        self.assertEqual(solve_text("  3 0 1 2\t1 2 3  \n"), "7 5 8")


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(14)
        for _ in range(300):
            n = rng.randint(1, 40)
            max_w = rng.choice([1, 5, 10**9])
            edges = random_tree(rng, n, max_w)
            self.assertEqual(sum_of_distances_weighted(n, edges), brute_weighted(n, edges))

    def test_unit_matches_brute(self):
        rng = random.Random(834)
        for _ in range(200):
            n = rng.randint(1, 30)
            edges = random_tree(rng, n, 1)
            pairs = [(u, v) for u, v, _ in edges]
            self.assertEqual(sum_of_distances(n, pairs), brute_weighted(n, edges))


if __name__ == "__main__":
    unittest.main()

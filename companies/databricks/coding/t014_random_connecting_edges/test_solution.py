"""Tests for t014. The brute force below lists every valid answer directly."""

import math
import random
import unittest
from collections import Counter
from itertools import combinations

from solution import (
    connecting_edge_set_at,
    count_connecting_edge_sets,
    random_connecting_edges,
    random_connecting_edges_for_graph,
)


def as_set(edges):
    """Ignore edge direction and edge order."""
    return frozenset(frozenset(edge) for edge in edges)


def joins_all(groups, edges):
    """Return True when the edges join all the groups into one."""
    parent = list(range(len(groups)))
    owner = {node: i for i, group in enumerate(groups) for node in group}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    left = len(groups)
    for u, v in edges:
        a, b = find(owner[u]), find(owner[v])
        if a != b:
            parent[a] = b
            left -= 1
    return left <= 1


def brute_force(groups):
    """Return every valid answer by trying all edge subsets of the right size."""
    if not groups:
        return {frozenset()}
    pairs = [
        (u, v)
        for first, second in combinations(groups, 2)
        for u in first
        for v in second
    ]
    return {
        as_set(chosen)
        for chosen in combinations(pairs, len(groups) - 1)
        if joins_all(groups, chosen)
    }


def make_groups(sizes):
    groups, label = [], 0
    for size in sizes:
        groups.append(list(range(label, label + size)))
        label += size
    return groups


class UniformityMixin:
    def assert_uniform(self, draw, valid, runs):
        """Chi-square test whose limit a correct sampler passes with p near 1 - 1e-6."""
        counts = Counter(as_set(draw()) for _ in range(runs))
        self.assertEqual(set(counts), set(valid))
        expected = runs / len(valid)
        statistic = sum((counts[s] - expected) ** 2 / expected for s in valid)
        df = len(valid) - 1
        spread = 2 / (9 * df)
        limit = df * (1 - spread + 4.75 * math.sqrt(spread)) ** 3
        self.assertLess(statistic, limit)


class TestRandomConnectingEdges(UniformityMixin, unittest.TestCase):
    def test_example_1(self):
        rng = random.Random(1)
        valid = {as_set([(1, 2)]), as_set([(1, 3)])}
        self.assert_uniform(
            lambda: random_connecting_edges([[1], [2, 3]], rng), valid, 10_000
        )

    def test_example_2(self):
        rng = random.Random(2)
        valid = {
            as_set(pair)
            for pair in [
                ("ab", "ac"), ("ab", "ad"), ("ab", "bc"), ("ab", "bd"),
                ("ac", "bc"), ("ac", "bd"), ("ad", "bc"), ("ad", "bd"),
            ]
        }
        groups = [["a"], ["b"], ["c", "d"]]
        self.assertEqual(valid, brute_force(groups))
        self.assert_uniform(
            lambda: random_connecting_edges(groups, rng), valid, 40_000
        )

    def test_example_3_one_group_and_no_groups(self):
        self.assertEqual(random_connecting_edges([[1, 2, 3]]), [])
        self.assertEqual(random_connecting_edges([]), [])

    def test_example_4_four_single_nodes(self):
        groups = [[0], [1], [2], [3]]
        valid = brute_force(groups)
        self.assertEqual(len(valid), 16)
        rng = random.Random(4)
        self.assert_uniform(
            lambda: random_connecting_edges(groups, rng), valid, 100_000
        )

    def test_uniform_with_uneven_groups(self):
        for seed, sizes in enumerate([[1, 1, 4], [4, 1, 1], [3, 2], [2, 1, 1, 2]]):
            with self.subTest(sizes=sizes):
                groups = make_groups(sizes)
                rng = random.Random(seed)
                self.assert_uniform(
                    lambda: random_connecting_edges(groups, rng),
                    brute_force(groups),
                    40_000,
                )

    def test_random_inputs_give_valid_answers(self):
        rng = random.Random(5)
        for _ in range(300):
            sizes = [rng.randint(1, 5) for _ in range(rng.randint(1, 12))]
            groups = make_groups(sizes)
            edges = random_connecting_edges(groups, rng)
            self.assertEqual(len(edges), len(groups) - 1)
            self.assertEqual(len(as_set(edges)), len(edges))
            self.assertTrue(joins_all(groups, edges))

    def test_same_seed_same_answer_and_input_unchanged(self):
        groups = make_groups([3, 1, 4, 1, 5])
        first = random_connecting_edges(groups, random.Random(9))
        random.seed(123)
        second = random_connecting_edges(groups, random.Random(9))
        self.assertEqual(first, second)
        self.assertEqual(groups, make_groups([3, 1, 4, 1, 5]))

    def test_default_rng(self):
        groups = make_groups([2, 2, 2])
        self.assertIn(as_set(random_connecting_edges(groups)), brute_force(groups))

    def test_bad_groups(self):
        for groups in ([[1], []], [[]], [[1], [1]], [[1, 1], [2]], [[1, 1]]):
            with self.subTest(groups=groups):
                with self.assertRaises(ValueError):
                    random_connecting_edges(groups)
                with self.assertRaises(ValueError):
                    count_connecting_edge_sets(groups)
                with self.assertRaises(ValueError):
                    connecting_edge_set_at(groups, 0)

    def test_large_inputs(self):
        for sizes in ([1] * 60_000, [60_000, 1, 1], [3] * 20_000):
            groups = make_groups(sizes)
            edges = random_connecting_edges(groups, random.Random(6))
            self.assertEqual(len(edges), len(groups) - 1)
            self.assertTrue(joins_all(groups, edges))


class TestCountAndIndex(unittest.TestCase):
    def test_example_counts(self):
        self.assertEqual(count_connecting_edge_sets([[1], [2, 3]]), 2)
        self.assertEqual(count_connecting_edge_sets([["a"], ["b"], ["c", "d"]]), 8)
        self.assertEqual(count_connecting_edge_sets([[1, 2, 3]]), 1)
        self.assertEqual(count_connecting_edge_sets([[0], [1], [2], [3]]), 16)
        self.assertEqual(count_connecting_edge_sets([]), 1)

    def test_count_at_the_size_limit(self):
        # 100,000 nodes in groups of 1, 2 and 3. Compare modulo a prime.
        sizes = [1, 2, 3, 2, 2] * 10_000
        prime = 2**61 - 1
        expected = pow(100_000, len(sizes) - 2, prime)
        for size in sizes:
            expected = expected * size % prime
        self.assertEqual(count_connecting_edge_sets(make_groups(sizes)) % prime, expected)

    def test_labels_of_mixed_types(self):
        groups = [[None, 0], [""], [(1, 2), -1]]
        count = count_connecting_edge_sets(groups)
        self.assertEqual(count, 5 * 2 * 1 * 2)
        listed = {as_set(connecting_edge_set_at(groups, i)) for i in range(count)}
        self.assertEqual(listed, brute_force(groups))

    def test_indices_cover_every_answer_once(self):
        rng = random.Random(7)
        cases = [[], [3], [1, 1], [2, 3], [1, 1, 1, 1, 1], [2, 2, 1, 1]]
        cases += [[rng.randint(1, 3) for _ in range(rng.randint(2, 4))] for _ in range(12)]
        for sizes in cases:
            with self.subTest(sizes=sizes):
                groups = make_groups(sizes)
                valid = brute_force(groups)
                count = count_connecting_edge_sets(groups)
                self.assertEqual(count, len(valid))
                listed = [as_set(connecting_edge_set_at(groups, i)) for i in range(count)]
                self.assertEqual(len(set(listed)), count)
                self.assertEqual(set(listed), valid)

    def test_bad_index(self):
        groups = [["a"], ["b"], ["c", "d"]]
        for index in (-1, 8, 1.0, True, "0", None):
            with self.subTest(index=index):
                with self.assertRaises(ValueError):
                    connecting_edge_set_at(groups, index)
        self.assertEqual(connecting_edge_set_at([[1, 2]], 0), [])
        with self.assertRaises(ValueError):
            connecting_edge_set_at([[1, 2]], 1)


class TestGraphInput(UniformityMixin, unittest.TestCase):
    def test_uniform_from_edge_list(self):
        # The components are {0, 3}, {1} and {2, 4}.
        edges = [(3, 0), (4, 2), (2, 4), (1, 1)]
        valid = brute_force([[0, 3], [1], [2, 4]])
        rng = random.Random(8)
        self.assert_uniform(
            lambda: random_connecting_edges_for_graph(5, edges, rng), valid, 40_000
        )

    def test_connected_and_empty(self):
        self.assertEqual(random_connecting_edges_for_graph(0, []), [])
        self.assertEqual(random_connecting_edges_for_graph(1, []), [])
        self.assertEqual(random_connecting_edges_for_graph(3, [(0, 1), (1, 2)]), [])

    def test_bad_graph(self):
        bad = [(-1, []), (True, []), (2.0, []), (2, [(0, 2)]), (2, [(-1, 0)]),
               (2, [(0, True)]), (0, [(0, 0)]), (2, [5]), (2, [(0,)]), (2, [(0, 1, 1)])]
        for n, edges in bad:
            with self.subTest(n=n, edges=edges):
                with self.assertRaises(ValueError):
                    random_connecting_edges_for_graph(n, edges)

    def test_long_paths(self):
        n = 50_000
        edges = [(i, i + 1) for i in range(n - 1) if i not in (9_999, 29_999)]
        groups = [
            list(range(0, 10_000)), list(range(10_000, 30_000)), list(range(30_000, n))
        ]
        added = random_connecting_edges_for_graph(n, edges, random.Random(3))
        self.assertEqual(len(added), 2)
        self.assertTrue(joins_all(groups, added))


if __name__ == "__main__":
    unittest.main()

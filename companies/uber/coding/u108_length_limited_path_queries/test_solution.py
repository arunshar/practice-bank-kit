"""Tests for u108. Run: practicebank test u108 --target solution"""

import copy
import random
import unittest

from solution import LimitedPathService, limited_paths_exist, reachable_counts

SOURCE_1 = (3, [[0, 1, 2], [1, 2, 4], [2, 0, 8], [1, 0, 16]])
SOURCE_2 = (5, [[0, 1, 10], [1, 2, 5], [2, 3, 9], [3, 4, 13]])


def ask_service(n, edge_list, queries):
    service = LimitedPathService(n, edge_list)
    return [service.path_exists(*query) for query in queries]


BOTH_WAYS = (limited_paths_exist, ask_service)


def brute_reach(n, edge_list, start, limit):
    """Search from start along the allowed edges and return the nodes found."""
    found, stack = {start}, [start]
    while stack:
        node = stack.pop()
        for u, v, length in edge_list:
            if length < limit and node in (u, v):
                other = v if node == u else u
                if other not in found:
                    found.add(other)
                    stack.append(other)
    return found


def random_graph(rng, most_nodes, most_edges, top):
    n = rng.randint(1, most_nodes)
    edges = [[rng.randrange(n), rng.randrange(n), rng.randint(1, top)]
             for _ in range(rng.randint(0, most_edges))]
    return n, edges


class PathQueryTests(unittest.TestCase):
    def check(self, n, edge_list, queries, expected):
        for function in BOTH_WAYS:
            with self.subTest(function=function.__name__, queries=queries):
                self.assertEqual(function(n, edge_list, queries), expected)

    def test_source_examples(self):
        self.check(*SOURCE_1, [[0, 1, 2], [0, 2, 5]], [False, True])
        self.check(*SOURCE_2, [[0, 4, 14], [1, 4, 13]], [True, False])

    def test_own_example(self):
        self.check(4, [[0, 1, 3], [2, 3, 3]], [[0, 1, 4], [0, 3, 100], [0, 1, 3]],
                   [True, False, False])

    def test_answers_follow_the_query_order(self):
        # The limits fall, so the answers must be put back in input order.
        queries = [[0, 4, 14], [0, 4, 13], [0, 3, 11], [0, 3, 10], [1, 2, 6], [1, 2, 5]]
        self.check(*SOURCE_2, queries, [True, False, True, False, True, False])
        self.check(*SOURCE_2, queries[::-1], [False, True, False, True, False, True])

    def test_equal_limits_and_repeated_queries(self):
        self.check(3, [[0, 1, 5], [1, 2, 5]], [[0, 2, 6], [0, 2, 5], [2, 0, 6], [0, 2, 6]],
                   [True, False, True, True])

    def test_parallel_edges(self):
        self.check(2, [[0, 1, 9], [1, 0, 3], [0, 1, 7]], [[0, 1, 3], [0, 1, 4], [1, 0, 9]],
                   [False, True, True])

    def test_detour_over_shorter_edges(self):
        # The direct edge is too long, and the detour has a larger total length.
        self.check(4, [[0, 3, 10], [0, 1, 6], [1, 2, 6], [2, 3, 6]], [[0, 3, 7], [0, 3, 6]],
                   [True, False])

    def test_same_node_self_edge_and_empty_lists(self):
        self.check(2, [[0, 0, 1]], [[0, 0, 1], [1, 1, 1], [0, 1, 10**9]], [True, True, False])
        self.check(1, [], [[0, 0, 5]], [True])
        self.check(3, [], [], [])
        self.check(*SOURCE_1, [], [])

    def test_largest_values(self):
        big = 10**9
        self.check(2, [[0, 1, big]], [[0, 1, big]], [False])
        self.check(2, [[0, 1, big - 1]], [[0, 1, big]], [True])

    def test_input_is_not_changed(self):
        n, edges = copy.deepcopy(SOURCE_2)
        queries = [[0, 4, 14], [1, 4, 13]]
        before = copy.deepcopy((edges, queries))
        for function in BOTH_WAYS:
            function(n, edges, queries)
        reachable_counts(n, edges, [[1, 10]])
        self.assertEqual((edges, queries), before)

    def test_random_against_search(self):
        rng = random.Random(108)
        for _ in range(500):
            n, edges = random_graph(rng, 8, 12, 6)
            queries = [[rng.randrange(n), rng.randrange(n), rng.randint(1, 7)]
                       for _ in range(8)]
            expected = [q in brute_reach(n, edges, p, limit) for p, q, limit in queries]
            with self.subTest(n=n, edges=edges):
                self.check(n, edges, queries, expected)

    def test_large_line(self):
        # Node i and node i + 1 share an edge of length i + 1.
        n = 30_000
        edges = [[i, i + 1, i + 1] for i in range(n - 1)]
        random.Random(1).shuffle(edges)
        queries = [[0, i, i + shift] for i in range(1, n, 7) for shift in (0, 1)]
        expected = [bool(shift) for _ in range(1, n, 7) for shift in (0, 1)]
        for function in BOTH_WAYS:
            self.assertEqual(function(n, edges, queries), expected)


class LongestEdgeTests(unittest.TestCase):
    def test_examples(self):
        service = LimitedPathService(*SOURCE_2)
        self.assertEqual(service.longest_edge_needed(1, 4), 13)
        self.assertEqual(service.longest_edge_needed(1, 3), 9)
        self.assertEqual(service.longest_edge_needed(2, 2), 0)
        self.assertIsNone(LimitedPathService(3, [[0, 1, 4]]).longest_edge_needed(0, 2))

    def test_equal_lengths(self):
        service = LimitedPathService(4, [[0, 1, 5], [2, 3, 5], [1, 2, 5]])
        for p in range(4):
            for q in range(4):
                self.assertEqual(service.longest_edge_needed(p, q), 0 if p == q else 5)

    def test_random_against_search(self):
        rng = random.Random(109)
        for _ in range(400):
            n, edges = random_graph(rng, 8, 12, 6)
            service = LimitedPathService(n, edges)
            for p in range(n):
                for q in range(n):
                    limits = [t for t in range(1, 8) if q in brute_reach(n, edges, p, t)]
                    expected = 0 if p == q else limits[0] - 1 if limits else None
                    with self.subTest(n=n, edges=edges, p=p, q=q):
                        self.assertEqual(service.longest_edge_needed(p, q), expected)


class ReachableCountTests(unittest.TestCase):
    def test_examples(self):
        n, edges = SOURCE_2
        self.assertEqual(
            reachable_counts(n, edges, [[1, 10], [4, 13], [4, 14], [1, 5]]), [3, 1, 5, 1])
        self.assertEqual(reachable_counts(1, [], [[0, 1]]), [1])
        self.assertEqual(reachable_counts(2, [[0, 1, 1]], []), [])

    def test_random_against_search(self):
        rng = random.Random(110)
        for _ in range(500):
            n, edges = random_graph(rng, 8, 12, 6)
            queries = [[rng.randrange(n), rng.randint(1, 7)] for _ in range(6)]
            with self.subTest(n=n, edges=edges, queries=queries):
                self.assertEqual(reachable_counts(n, edges, queries),
                                 [len(brute_reach(n, edges, p, t)) for p, t in queries])


class BadInputTests(unittest.TestCase):
    def test_bad_graph(self):
        good = [0, 1, 5]
        bad_edges = [[0, 2, 5], [-1, 1, 5], [0, 1, 0], [0, 1, -3], [0, 1, 1.5], [0, 1, True],
                     [0, True, 5], ["0", 1, 5], [0, 1], [0, 1, 5, 5], None, "012"]
        for function in (limited_paths_exist, reachable_counts, ask_service):
            for bad in bad_edges:
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(2, [good, bad], [])
            for n in (0, -1, 2.0, True, None):
                with self.subTest(function=function.__name__, n=n), self.assertRaises(ValueError):
                    function(n, [], [])

    def test_bad_queries(self):
        for bad in ([0, 2, 5], [-1, 1, 5], [0, 1, 0], [0, 1, 1.5], [0, 1, True], [True, 1, 5]):
            for function in BOTH_WAYS:
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(2, [[0, 1, 5]], [[0, 1, 5], bad])
        for bad in ([0, 1], [0, 1, 5, 5], None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                limited_paths_exist(2, [[0, 1, 5]], [bad])
        for bad in ([2, 5], [0, 0], [0], [0, 1, 5], [-1, 5], [0, True]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                reachable_counts(2, [[0, 1, 5]], [bad])
        service = LimitedPathService(2, [[0, 1, 5]])
        for p, q in ((0, 2), (-1, 0), (0, None), (True, 0)):
            with self.subTest(p=p, q=q), self.assertRaises(ValueError):
                service.longest_edge_needed(p, q)


class AdversarialTests(unittest.TestCase):
    def test_every_edge_has_the_same_length(self):
        n = 40
        edges = [[i, i // 2, 7] for i in range(1, n)] + [[i, n - 1 - i, 7] for i in range(n // 2)]
        queries = [[0, i, limit] for i in range(1, n) for limit in (8, 7)]
        expected = [limit == 8 for _ in range(1, n) for limit in (8, 7)]
        for function in BOTH_WAYS:
            self.assertEqual(function(n, edges, queries), expected)
        self.assertEqual(reachable_counts(n, edges, [[3, 8], [3, 7]]), [n, 1])

    def test_the_shortest_edge_comes_last_and_sits_in_the_middle(self):
        edges = [[0, 1, 9], [2, 3, 9], [1, 2, 1]]
        queries = [[0, 3, 10], [0, 3, 9], [1, 2, 2], [0, 2, 9]]
        for function in BOTH_WAYS:
            self.assertEqual(function(4, edges, queries), [True, False, True, False])
        service = LimitedPathService(4, edges)
        self.assertEqual(service.longest_edge_needed(0, 3), 9)
        self.assertEqual(service.longest_edge_needed(2, 1), 1)
        self.assertEqual(reachable_counts(4, edges, [[1, 9], [0, 10], [0, 9]]), [2, 4, 1])


if __name__ == "__main__":
    unittest.main()

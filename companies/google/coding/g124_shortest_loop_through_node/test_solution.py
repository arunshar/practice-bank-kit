import random
import time
import unittest

from solution import (
    lightest_cycle_through,
    shortest_cycle_nodes,
    shortest_cycle_through,
    shortest_undirected_cycle_through,
)


def simple_cycles(edges, v, smallest):
    """Yield every cycle through v as a list of edge indexes, by full search.

    Each edge is (source, target, ...). No node repeats inside a cycle, and a
    cycle has at least `smallest` edges.
    """

    def extend(node, used, seen):
        for i, edge in enumerate(edges):
            if edge[0] != node:
                continue
            if edge[1] == v:
                if len(used) + 1 >= smallest:
                    yield used + [i]
            elif edge[1] not in seen:
                yield from extend(edge[1], used + [i], seen | {edge[1]})

    yield from extend(v, [], {v})


def brute_length(edges, v):
    return min((len(c) for c in simple_cycles(edges, v, 1)), default=-1)


def brute_weight(edges, v):
    sums = (sum(edges[i][2] for i in c) for c in simple_cycles(edges, v, 1))
    return min(sums, default=-1)


def brute_undirected(edges, v):
    both_ways = sorted({pair for a, b in edges for pair in ((a, b), (b, a))})
    return min((len(c) for c in simple_cycles(both_ways, v, 3)), default=-1)


def random_edges(rng, nodes, most):
    return [
        (rng.randrange(nodes), rng.randrange(nodes))
        for _ in range(rng.randint(0, most))
    ]


class LengthTests(unittest.TestCase):
    def check(self, edges, v, expected):
        self.assertEqual(shortest_cycle_through(edges, v), expected)
        self.assertEqual(brute_length(edges, v), expected)

    def test_source_examples(self):
        self.check([(0, 1), (1, 2), (2, 0)], 0, 3)
        self.check([(0, 1), (1, 2)], 0, -1)

    def test_shorter_cycle_that_misses_v(self):
        self.check([(0, 1), (1, 2), (2, 1), (2, 3), (3, 0)], 0, 4)

    def test_cycle_that_v_reaches_but_is_not_on(self):
        self.check([(0, 1), (1, 2), (2, 1)], 0, -1)
        self.check([(1, 0), (1, 2), (2, 1)], 0, -1)

    def test_edge_to_itself_and_two_nodes(self):
        self.check([(0, 1), (1, 0), (0, 0)], 0, 1)
        self.check([(0, 1), (1, 0)], 0, 2)
        self.check([(1, 1), (0, 1)], 0, -1)

    def test_one_edge_is_not_a_way_back(self):
        self.check([(0, 1)], 0, -1)

    def test_two_cycles_of_different_length(self):
        self.check([(0, 1), (1, 2), (2, 0), (0, 3), (3, 0)], 0, 2)

    def test_repeated_edges_and_unknown_node(self):
        self.check([(0, 1), (0, 1), (1, 0), (1, 0)], 0, 2)
        self.check([(0, 1)], 9, -1)
        self.check([], 0, -1)

    def test_text_labels_and_an_iterator(self):
        edges = [("a", "b"), ("b", "a")]
        self.assertEqual(shortest_cycle_through(iter(edges), "b"), 2)

    def test_random(self):
        rng = random.Random(124)
        for _ in range(2500):
            nodes = rng.randint(1, 6)
            edges = random_edges(rng, nodes, 9)
            v = rng.randrange(nodes)
            self.assertEqual(shortest_cycle_through(edges, v), brute_length(edges, v))

    def test_long_cycle(self):
        n = 200_000
        edges = [(i, (i + 1) % n) for i in range(n)]
        began = time.perf_counter()
        self.assertEqual(shortest_cycle_through(edges, 5), n)
        self.assertLess(time.perf_counter() - began, 3)


class NodeListTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(shortest_cycle_nodes([(0, 1), (1, 2), (2, 0)], 0), [0, 1, 2])
        self.assertEqual(shortest_cycle_nodes([(0, 1), (1, 2), (2, 0)], 1), [1, 2, 0])
        self.assertEqual(shortest_cycle_nodes([(4, 4)], 4), [4])
        self.assertEqual(shortest_cycle_nodes([(0, 1), (1, 2)], 0), [])

    def test_random(self):
        rng = random.Random(5)
        for _ in range(1500):
            nodes = rng.randint(1, 6)
            edges = random_edges(rng, nodes, 10)
            v = rng.randrange(nodes)
            cycle = shortest_cycle_nodes(edges, v)
            length = brute_length(edges, v)
            self.assertEqual(len(cycle), max(length, 0))
            if cycle:
                self.assertEqual(cycle[0], v)
                self.assertEqual(len(set(cycle)), len(cycle))
                for a, b in zip(cycle, cycle[1:] + [v]):
                    self.assertIn((a, b), edges)


class WeightTests(unittest.TestCase):
    def test_example(self):
        edges = [(0, 1, 9), (1, 0, 9), (0, 2, 1), (2, 3, 1), (3, 0, 1)]
        self.assertEqual(lightest_cycle_through(edges, 0), 3)
        self.assertEqual(lightest_cycle_through(edges[:2], 0), 18)

    def test_first_way_back_is_not_the_lightest(self):
        # Node 1 has a direct edge back, and the detour through 2 is lighter.
        edges = [(0, 1, 1), (1, 0, 10), (1, 2, 1), (2, 0, 1)]
        self.assertEqual(lightest_cycle_through(edges, 0), 3)
        self.assertEqual(shortest_cycle_through([(a, b) for a, b, _ in edges], 0), 2)

    def test_zero_weights_and_edge_to_itself(self):
        self.assertEqual(lightest_cycle_through([(0, 1, 0), (1, 0, 0)], 0), 0)
        self.assertEqual(lightest_cycle_through([(0, 0, 4), (0, 1, 1), (1, 0, 2)], 0), 3)
        self.assertEqual(lightest_cycle_through([(0, 1, 2)], 0), -1)
        self.assertEqual(lightest_cycle_through([], 0), -1)

    def test_labels_that_cannot_be_compared(self):
        edges = [("a", 1, 1), ("a", "b", 1), (1, "a", 1), ("b", "a", 1)]
        self.assertEqual(lightest_cycle_through(edges, "a"), 2)

    def test_bad_weights(self):
        for bad in (-1, 1.5, True, None):
            with self.assertRaises(ValueError):
                lightest_cycle_through([(0, 1, bad)], 0)

    def test_random(self):
        rng = random.Random(6)
        for _ in range(2000):
            nodes = rng.randint(1, 6)
            edges = [(a, b, rng.randint(0, 6)) for a, b in random_edges(rng, nodes, 9)]
            v = rng.randrange(nodes)
            self.assertEqual(lightest_cycle_through(edges, v), brute_weight(edges, v))


class UndirectedTests(unittest.TestCase):
    def test_examples(self):
        triangle = [(0, 1), (1, 2), (2, 0)]
        self.assertEqual(shortest_undirected_cycle_through(triangle, 0), 3)
        # One edge used twice is not a cycle, in either of these inputs.
        self.assertEqual(shortest_undirected_cycle_through([(0, 1), (1, 0)], 0), -1)
        self.assertEqual(shortest_undirected_cycle_through([(0, 0), (0, 1)], 0), -1)

    def test_first_meeting_is_one_too_long(self):
        # Nodes 1 and 2 meet at 5 and give length 4, before 3 and 4 give length 3.
        edges = [(0, 1), (0, 2), (0, 3), (0, 4), (1, 5), (2, 5), (3, 4)]
        self.assertEqual(shortest_undirected_cycle_through(edges, 0), 3)
        self.assertEqual(shortest_undirected_cycle_through(edges[:-1], 0), 4)

    def test_triangle_that_hangs_off_v(self):
        edges = [(0, 1), (1, 2), (2, 3), (3, 1)]
        self.assertEqual(shortest_undirected_cycle_through(edges, 0), -1)
        self.assertEqual(shortest_undirected_cycle_through(edges, 1), 3)

    def test_random(self):
        rng = random.Random(8)
        for _ in range(1500):
            nodes = rng.randint(1, 7)
            edges = random_edges(rng, nodes, 9)
            v = rng.randrange(nodes)
            self.assertEqual(
                shortest_undirected_cycle_through(edges, v), brute_undirected(edges, v)
            )


if __name__ == "__main__":
    unittest.main()

"""Tests for w071. They import only public names from the solution module."""

import math
import random
import unittest

from solution import (
    distances_to_targets,
    distances_with_negative_weights,
    nearest_target_distance,
    network_delay_time,
    route_to_nearest_target,
)

EDGES = [("S", "A", 4), ("S", "B", 1), ("B", "A", 2), ("A", "C", 1), ("B", "C", 7), ("D", "S", 1)]


def all_pairs(nodes, edges):
    """Shortest distances between all pairs, by allowing one more middle node at a time."""
    dist = {(u, v): 0 if u == v else math.inf for u in nodes for v in nodes}
    for u, v, w in edges:
        dist[u, v] = min(dist[u, v], w)
    for m in nodes:
        for u in nodes:
            for v in nodes:
                dist[u, v] = min(dist[u, v], dist[u, m] + dist[m, v])
    return dist


def random_graph(rng, low):
    """Names of mixed types, which Python cannot compare with < in a heap entry."""
    nodes = rng.sample([0, 1, 2, "a", "b", "c", (1, 2), None], rng.randrange(1, 9))
    edges = [
        (rng.choice(nodes), rng.choice(nodes), rng.randrange(low, 7)) for _ in range(rng.randrange(18))
    ]
    return nodes, edges


class DijkstraTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(distances_to_targets("S", ["A", "C", "D"], EDGES), [3, 4, None])
        self.assertEqual(distances_to_targets("S", ["C", "S", "C"], EDGES), [4, 0, 4])
        self.assertEqual(distances_to_targets("S", [], EDGES), [])
        self.assertEqual(distances_to_targets("S", ["S", "X"], []), [0, None])
        self.assertEqual(nearest_target_distance("S", ["C", "A"], EDGES), 3)
        self.assertEqual(nearest_target_distance("S", ["A", "S"], EDGES), 0)
        self.assertIsNone(nearest_target_distance("S", ["D", "X"], EDGES))
        self.assertIsNone(nearest_target_distance("S", [], EDGES))
        self.assertEqual(route_to_nearest_target("S", ["C"], EDGES), ["S", "B", "A", "C"])
        self.assertEqual(route_to_nearest_target("S", ["S", "A"], EDGES), ["S"])
        self.assertIsNone(route_to_nearest_target("S", ["D"], EDGES))

    def test_random(self):
        rng = random.Random(71)
        for _ in range(1500):
            nodes, edges = random_graph(rng, 0)
            dist = all_pairs(nodes, edges)
            source = rng.choice(nodes)
            targets = [rng.choice(nodes) for _ in range(rng.randrange(5))]
            want = [dist[source, t] for t in targets]
            shown = [None if d == math.inf else d for d in want]
            self.assertEqual(distances_to_targets(source, targets, edges), shown)
            self.assertEqual(distances_with_negative_weights(source, targets, edges), shown)
            best = min(want, default=math.inf)
            nearest = nearest_target_distance(source, targets, iter(edges))
            route = route_to_nearest_target(source, targets, edges)
            if best == math.inf:
                self.assertIsNone(nearest)
                self.assertIsNone(route)
                continue
            self.assertEqual(nearest, best)
            self.assertEqual(route[0], source)
            self.assertIn(route[-1], targets)
            steps = [min(w for a, b, w in edges if (a, b) == pair) for pair in zip(route, route[1:])]
            self.assertEqual(sum(steps), best)

    def test_bad_weights(self):
        for weight in (-1, -0.5, math.nan, math.inf, "3", None, True):
            edges = [("a", "b", 1), ("x", "y", weight)]  # the bad edge is out of reach
            for function in (distances_to_targets, nearest_target_distance, route_to_nearest_target):
                for targets in (["b"], ["a"], []):
                    with self.subTest(weight=weight), self.assertRaises(ValueError):
                        function("a", targets, edges)
            if weight not in (-1, -0.5):
                with self.assertRaises(ValueError):
                    distances_with_negative_weights("a", ["b"], edges)

    def test_numbers(self):
        self.assertEqual(distances_to_targets(0, [2], [(0, 1, 0.5), (1, 2, 0.25)]), [0.75])
        big = 10**400
        self.assertEqual(distances_to_targets(0, [1], [(0, 1, big), (0, 1, big + 1)]), [big])

    def test_large_graph(self):
        rng = random.Random(5)
        n = 20000
        edges = [(i, i + 1, 1) for i in range(n - 1)]
        edges += [(rng.randrange(n), rng.randrange(n), n) for _ in range(40000)]
        self.assertEqual(distances_to_targets(0, [n - 1, 5], edges), [n - 1, 5])


class DelayTests(unittest.TestCase):
    def test_examples(self):
        times = [(2, 1, 1), (2, 3, 1), (3, 4, 1)]
        self.assertEqual(network_delay_time(times, 4, 2), 2)
        self.assertEqual(network_delay_time(times, 4, 1), -1)
        self.assertEqual(network_delay_time([], 1, 1), 0)
        self.assertEqual(network_delay_time([(1, 2, 0)], 2, 1), 0)
        self.assertEqual(network_delay_time([(1, 2, 5)], 3, 1), -1)

    def test_random(self):
        rng = random.Random(6)
        for _ in range(500):
            n = rng.randrange(1, 7)
            times = [(rng.randint(1, n), rng.randint(1, n), rng.randrange(9)) for _ in range(rng.randrange(20))]
            k = rng.randint(1, n)
            dist = all_pairs(range(1, n + 1), times)
            worst = max(dist[k, v] for v in range(1, n + 1))
            self.assertEqual(network_delay_time(times, n, k), -1 if worst == math.inf else worst)

    def test_bad_nodes(self):
        for times, n, k in (([], 2, 0), ([], 2, 3), ([(1, 3, 1)], 2, 1), ([(0, 1, 1)], 2, 1), ([], 0, 1),
                            ([], 2, True), ([(1, 2, -1)], 2, 1)):
            with self.subTest(times=times, k=k), self.assertRaises(ValueError):
                network_delay_time(times, n, k)


class NegativeTests(unittest.TestCase):
    def test_examples(self):
        edges = [("S", "A", 4), ("S", "B", 5), ("B", "A", -3), ("A", "C", 1)]
        self.assertEqual(distances_with_negative_weights("S", ["A", "C", "X"], edges), [2, 3, None])
        edges += [("C", "D", 1), ("D", "C", -2), ("D", "E", 9), ("X", "Y", 1), ("Y", "X", -5)]
        self.assertEqual(
            distances_with_negative_weights("S", ["S", "A", "C", "D", "E", "X"], edges),
            [0, 2, -math.inf, -math.inf, -math.inf, None],
        )
        self.assertEqual(distances_with_negative_weights("S", ["S"], [("S", "S", -1)]), [-math.inf])
        self.assertEqual(distances_with_negative_weights("S", ["S"], [("S", "S", 0)]), [0])

    def test_random(self):
        rng = random.Random(8)
        seen = set()
        for _ in range(2500):
            nodes, edges = random_graph(rng, rng.choice((-1, -2, -4)))
            dist = all_pairs(nodes, edges)
            source = rng.choice(nodes)
            reach = all_pairs(nodes, [(u, v, 0) for u, v, _ in edges])
            want = []
            for t in nodes:
                if any(dist[c, c] < 0 and reach[source, c] == reach[c, t] == 0 for c in nodes):
                    want.append(-math.inf)
                else:
                    want.append(None if dist[source, t] == math.inf else dist[source, t])
            self.assertEqual(distances_with_negative_weights(source, nodes, edges), want)
            seen.update("none" if w is None else "low" if w == -math.inf else "neg" if w < 0 else "pos" for w in want)
        self.assertEqual(seen, {"none", "low", "neg", "pos"})


class AdversarialTests(unittest.TestCase):
    def test_distances_that_improve_many_times(self):
        # Every node first gets a long direct edge, and then each new node shortens it.
        n = 300
        edges = [(i, j, 2 * (j - i) - 1) for i in range(n) for j in range(n - 1, i, -1)]
        self.assertEqual(distances_to_targets(0, [n - 1, 1, n], edges), [n - 1, 1, None])
        self.assertEqual(route_to_nearest_target(0, [n - 1], edges), list(range(n)))
        self.assertEqual(distances_with_negative_weights(0, [n - 1], edges), [n - 1])

    def test_cycles_of_length_zero(self):
        edges = [("S", "A", 0), ("A", "B", 0), ("B", "A", 0), ("A", "S", 0), ("B", "T", 0), ("T", "T", 0)]
        route = route_to_nearest_target("S", ["T"], edges)
        self.assertEqual(route, ["S", "A", "B", "T"])
        edges = [("S", "A", 5), ("A", "B", -3), ("B", "A", 3), ("B", "T", 1), ("N", "N", -1), ("N", "T", 0)]
        # The cycle A, B has length 0, and the negative loop at N cannot be reached.
        self.assertEqual(distances_with_negative_weights("S", ["A", "B", "T", "N"], edges), [5, 2, 3, None])


if __name__ == "__main__":
    unittest.main()

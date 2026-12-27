import random
import unittest
from collections import deque

from solution import (
    closest_cycle_nodes,
    distances_or_unreachable,
    distances_to_any_cycle,
    distances_to_cycle,
)

MIXED = (7, [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (3, 5), (1, 6)])
SQUARE = (4, [(0, 1), (1, 2), (2, 3), (3, 0)])
SCRAMBLED = (6, [(5, 2), (2, 4), (4, 0), (0, 5), (3, 0), (1, 3)])
TWO_PARTS = (7, [(0, 1), (1, 2), (2, 0), (2, 3), (4, 5)])
TWO_RINGS = (
    8,
    [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 5)],
)
ONE_CYCLE_FUNCTIONS = (
    distances_to_cycle,
    distances_or_unreachable,
    closest_cycle_nodes,
)
ALL_FUNCTIONS = ONE_CYCLE_FUNCTIONS + (distances_to_any_cycle,)


def walk(n, edges, start):
    """Distances from start, by a plain search over the raw edge list."""
    distance = {start: 0}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for a, b in edges:
            for here, there in ((a, b), (b, a)):
                if here == node and there not in distance:
                    distance[there] = distance[node] + 1
                    queue.append(there)
    return distance


def brute_cycle_nodes(n, edges):
    """An edge is on a cycle when its ends stay connected without it."""
    found = set()
    for i, (a, b) in enumerate(edges):
        if b in walk(n, edges[:i] + edges[i + 1:], a):
            found.update((a, b))
    return found


def brute(n, edges):
    """Return (distances, closest cycle nodes), with -1 for unreachable."""
    cycle = brute_cycle_nodes(n, edges)
    distances, closest = [], []
    for node in range(n):
        reach = walk(n, edges, node)
        best = min(((reach[c], c) for c in cycle if c in reach), default=(-1, -1))
        distances.append(best[0])
        closest.append(best[1])
    return distances, closest


def scramble(rng, n, edges):
    """Rename the nodes, flip some pairs and shuffle the list."""
    names = list(range(n))
    rng.shuffle(names)
    result = [(names[a], names[b]) for a, b in edges]
    result = [(b, a) if rng.random() < 0.5 else (a, b) for a, b in result]
    rng.shuffle(result)
    return result


def one_cycle_graph(rng, n, extra_parts):
    """A ring with random trees, plus separate trees when extra_parts is true."""
    ring = rng.randint(3, n)
    edges = [(i, (i + 1) % ring) for i in range(ring)]
    for node in range(ring, n):
        if not (extra_parts and rng.random() < 0.3):
            edges.append((rng.randrange(node), node))
    return scramble(rng, n, edges)


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(distances_to_cycle(*MIXED), [0, 0, 0, 1, 2, 2, 1])
        self.assertEqual(distances_to_cycle(*SQUARE), [0, 0, 0, 0])
        self.assertEqual(distances_to_cycle(*SCRAMBLED), [0, 2, 0, 1, 0, 0])

    def test_smallest_graph(self):
        self.assertEqual(distances_to_cycle(3, [(0, 1), (1, 2), (2, 0)]), [0, 0, 0])

    def test_unreachable_nodes(self):
        self.assertEqual(
            distances_or_unreachable(*TWO_PARTS), [0, 0, 0, 1, -1, -1, -1]
        )

    def test_unreachable_larger_tree(self):
        edges = [(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 6)]
        self.assertEqual(
            distances_or_unreachable(7, edges), [0, 0, 0, -1, -1, -1, -1]
        )

    def test_closest_nodes(self):
        self.assertEqual(closest_cycle_nodes(*MIXED), [0, 1, 2, 2, 2, 2, 1])
        self.assertEqual(closest_cycle_nodes(*SCRAMBLED), [0, 0, 2, 0, 4, 5])

    def test_path_between_two_rings_is_not_on_a_cycle(self):
        self.assertEqual(distances_to_any_cycle(*TWO_RINGS), [0, 0, 0, 1, 1, 0, 0, 0])

    def test_rings_that_share_one_node(self):
        edges = [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 2), (4, 5)]
        self.assertEqual(distances_to_any_cycle(6, edges), [0, 0, 0, 0, 0, 1])

    def test_no_cycle(self):
        self.assertEqual(distances_to_any_cycle(1, []), [-1])
        self.assertEqual(distances_to_any_cycle(2, [(0, 1)]), [-1, -1])


class ErrorTests(unittest.TestCase):
    def assert_rejected(self, functions, n, edges):
        for function in functions:
            with self.subTest(function=function.__name__, n=n, edges=edges):
                with self.assertRaises(ValueError):
                    function(n, edges)

    def test_bad_labels(self):
        for label in (-1, 3, True, "1", 1.0, None):
            edges = [(0, 1), (1, 2), (2, label)]
            self.assert_rejected(ALL_FUNCTIONS, 3, edges)
            self.assert_rejected(ALL_FUNCTIONS, 3, [(b, a) for a, b in edges])

    def test_bad_node_count(self):
        for n in (0, -1, True, 2.0, None):
            self.assert_rejected(ALL_FUNCTIONS, n, [])

    def test_self_loop(self):
        self.assert_rejected(ALL_FUNCTIONS, 3, [(0, 1), (1, 2), (2, 2)])

    def test_repeated_edge(self):
        self.assert_rejected(ALL_FUNCTIONS, 3, [(0, 1), (1, 2), (0, 1)])
        self.assert_rejected(ALL_FUNCTIONS, 3, [(0, 1), (1, 2), (1, 0)])

    def test_wrong_number_of_cycles(self):
        self.assert_rejected(ONE_CYCLE_FUNCTIONS, 1, [])
        self.assert_rejected(ONE_CYCLE_FUNCTIONS, 3, [(0, 1), (1, 2)])
        self.assert_rejected(ONE_CYCLE_FUNCTIONS, *TWO_RINGS)
        self.assert_rejected(ONE_CYCLE_FUNCTIONS, 4, SQUARE[1] + [(0, 2)])

    def test_disconnected(self):
        strict = (distances_to_cycle, closest_cycle_nodes)
        self.assert_rejected(strict, *TWO_PARTS)
        # The edge count equals n here, but one part has several cycles.
        edges = [(0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (5, 4)]
        self.assert_rejected(ONE_CYCLE_FUNCTIONS, 6, edges)


class LargeAndRandomTests(unittest.TestCase):
    def test_long_tail(self):
        n = 100_000
        edges = [(0, 1), (1, 2), (2, 0)] + [(i - 1, i) for i in range(3, n)]
        expected = [0, 0, 0] + list(range(1, n - 2))
        self.assertEqual(distances_to_cycle(n, edges), expected)
        self.assertEqual(distances_to_any_cycle(n, edges), expected)
        self.assertEqual(closest_cycle_nodes(n, edges), [0, 1] + [2] * (n - 2))

    def test_input_is_not_changed(self):
        for function in ALL_FUNCTIONS:
            edges = list(MIXED[1])
            function(7, edges)
            self.assertEqual(edges, MIXED[1])

    def test_random_connected(self):
        rng = random.Random(59)
        for _ in range(300):
            n = rng.randint(3, 12)
            edges = one_cycle_graph(rng, n, extra_parts=False)
            distances, closest = brute(n, edges)
            self.assertEqual(distances_to_cycle(n, edges), distances, edges)
            self.assertEqual(distances_or_unreachable(n, edges), distances, edges)
            self.assertEqual(distances_to_any_cycle(n, edges), distances, edges)
            self.assertEqual(closest_cycle_nodes(n, edges), closest, edges)

    def test_every_simple_graph_with_five_nodes(self):
        """All 1024 graphs, including those that the strict functions reject."""
        n = 5
        pairs = [(a, b) for b in range(n) for a in range(b)]
        for mask in range(1 << len(pairs)):
            edges = [pair for i, pair in enumerate(pairs) if mask >> i & 1]
            distances, closest = brute(n, edges)
            self.assertEqual(distances_to_any_cycle(n, edges), distances, edges)
            parts = len({min(walk(n, edges, node)) for node in range(n)})
            one_cycle = len(edges) - n + parts == 1
            for function, expected, allowed in (
                (distances_to_cycle, distances, one_cycle and parts == 1),
                (closest_cycle_nodes, closest, one_cycle and parts == 1),
                (distances_or_unreachable, distances, one_cycle),
            ):
                if allowed:
                    self.assertEqual(function(n, edges), expected, edges)
                else:
                    with self.assertRaises(ValueError):
                        function(n, edges)

    def test_deep_structures_for_the_any_cycle_search(self):
        # One ring of 50000 nodes, a path of 40000 nodes, and a far triangle.
        ring, path = 50_000, 40_000
        edges = [(i, (i + 1) % ring) for i in range(ring)]
        end = ring + path
        edges += [(i - 1, i) for i in range(ring, end + 1)]
        edges += [(end, end + 1), (end + 1, end + 2), (end + 2, end)]
        expected = [0] * ring
        expected += [min(i, path + 1 - i) for i in range(1, path + 1)] + [0] * 3
        self.assertEqual(distances_to_any_cycle(end + 3, edges), expected)

    def test_random_disconnected(self):
        rng = random.Random(590)
        for _ in range(300):
            n = rng.randint(3, 12)
            edges = one_cycle_graph(rng, n, extra_parts=True)
            self.assertEqual(
                distances_or_unreachable(n, edges), brute(n, edges)[0], edges
            )

    def test_random_any_graph(self):
        rng = random.Random(5900)
        for _ in range(500):
            n = rng.randint(1, 9)
            pairs = [(a, b) for b in range(n) for a in range(b)]
            size = rng.randint(0, min(len(pairs), n + 2))
            edges = scramble(rng, n, rng.sample(pairs, size))
            self.assertEqual(
                distances_to_any_cycle(n, edges), brute(n, edges)[0], edges
            )


if __name__ == "__main__":
    unittest.main()

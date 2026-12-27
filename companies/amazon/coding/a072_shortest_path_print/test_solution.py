import contextlib
import io
import random
import unittest

from solution import (
    all_shortest_paths,
    cheapest_path,
    cheapest_path_signed,
    format_path,
    print_shortest_path,
    shortest_path,
    smallest_shortest_path,
)

E1 = [(0, 1), (1, 2), (2, 3), (0, 4), (4, 3), (3, 5)]
DIAMOND = [(0, 2), (2, 3), (0, 1), (1, 3)]
WEIGHTED = [(0, 1, 4), (0, 2, 1), (2, 1, 2), (1, 3, 5), (2, 3, 8), (3, 4, 3)]
SIGNED = [(0, 1, 4), (0, 2, 5), (2, 1, -3), (1, 3, 2)]


def step_costs(edges, directed):
    """Cheapest weight for each ordered pair of adjacent nodes."""
    steps = {}
    for a, b, w in edges:
        for pair in [(a, b)] if directed else [(a, b), (b, a)]:
            steps[pair] = min(w, steps.get(pair, w))
    return steps


def simple_paths(n, steps, source, target):
    """Brute force: every (cost, path) that repeats no node. Small n only."""
    found = []

    def extend(path, cost):
        if path[-1] == target:
            found.append((cost, list(path)))
            return
        for nxt in range(n):
            if nxt not in path and (path[-1], nxt) in steps:
                path.append(nxt)
                extend(path, cost + steps[path[-2], nxt])
                path.pop()

    extend([source], 0)
    return found


def has_bad_cycle(n, steps, source, target):
    """Brute force: is a negative cycle on some route from source to target?"""
    for v in range(n):
        if not simple_paths(n, steps, source, v) or not simple_paths(n, steps, v, target):
            continue
        for x in range(n):
            if (v, x) in steps:
                for cost, _ in simple_paths(n, steps, x, v):
                    if steps[v, x] + cost < 0:
                        return True
    return False


class PathCase(unittest.TestCase):
    def check_path(self, path, steps, source, target, cost):
        self.assertEqual(path[0], source)
        self.assertEqual(path[-1], target)
        self.assertEqual(len(set(path)), len(path))
        for pair in zip(path, path[1:]):
            self.assertIn(pair, steps)
        self.assertEqual(sum(steps[p] for p in zip(path, path[1:])), cost)


class BaseTests(PathCase):
    def test_examples(self):
        self.assertEqual(shortest_path(6, E1, 0, 5), [0, 4, 3, 5])
        self.assertEqual(shortest_path(6, E1, 5, 0), [5, 3, 4, 0])
        self.assertEqual(shortest_path(6, E1, 5, 0, directed=True), [])
        self.assertEqual(shortest_path(6, E1, 2, 2), [2])
        self.assertEqual(shortest_path(4, [(0, 1), (2, 3)], 0, 3), [])

    def test_directed_forward(self):
        self.assertEqual(shortest_path(6, E1, 0, 5, directed=True), [0, 4, 3, 5])

    def test_single_node_and_direct_edge(self):
        self.assertEqual(shortest_path(1, [], 0, 0), [0])
        self.assertEqual(shortest_path(2, [(0, 1)], 1, 0), [1, 0])
        self.assertEqual(shortest_path(2, [], 0, 1), [])

    def test_loops_and_repeats(self):
        edges = [(0, 0), (0, 1), (0, 1), (1, 0), (1, 1), (1, 2)]
        self.assertEqual(shortest_path(3, edges, 0, 2), [0, 1, 2])

    def test_any_tie_is_accepted(self):
        self.assertIn(shortest_path(4, DIAMOND, 0, 3), ([0, 1, 3], [0, 2, 3]))

    def test_long_chain(self):
        n = 100_000
        chain = [(i, i + 1) for i in range(n - 1)]
        self.assertEqual(shortest_path(n, chain, 0, n - 1), list(range(n)))

    def test_format(self):
        self.assertEqual(format_path([0, 4, 3, 5]), "0 -> 4 -> 3 -> 5")
        self.assertEqual(format_path([0]), "0")
        self.assertEqual(format_path([]), "No path")

    def test_print(self):
        for args, line in [
            ((6, E1, 0, 5), "0 -> 4 -> 3 -> 5\n"),
            ((6, E1, 5, 0, True), "No path\n"),
            ((6, E1, 2, 2), "2\n"),
        ]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                print_shortest_path(*args)
            self.assertEqual(out.getvalue(), line)


class WeightedTests(PathCase):
    def test_example(self):
        self.assertEqual(cheapest_path(5, WEIGHTED, 0, 4), (11, [0, 2, 1, 3, 4]))

    def test_no_path_and_same_node(self):
        self.assertIsNone(cheapest_path(3, [(0, 1, 2)], 0, 2))
        self.assertIsNone(cheapest_path(2, [(0, 1, 2)], 1, 0, directed=True))
        self.assertEqual(cheapest_path(2, [(0, 1, 2)], 1, 1), (0, [1]))

    def test_repeated_edges_use_the_cheapest(self):
        self.assertEqual(cheapest_path(2, [(0, 1, 9), (0, 1, 3), (1, 0, 5)], 0, 1), (3, [0, 1]))

    def test_zero_weight_cycle(self):
        edges = [(0, 1, 0), (1, 2, 0), (2, 0, 0), (2, 3, 1)]
        self.assertEqual(cheapest_path(4, edges, 0, 3, directed=True), (1, [0, 1, 2, 3]))

    def test_target_first_seen_at_a_worse_cost(self):
        edges = [(0, 2, 10), (0, 1, 1), (1, 2, 1)]
        self.assertEqual(cheapest_path(3, edges, 0, 2), (2, [0, 1, 2]))


class SignedTests(PathCase):
    def test_example(self):
        self.assertEqual(cheapest_path_signed(4, SIGNED, 0, 3), (4, [0, 2, 1, 3]))

    def test_improvement_needs_every_round(self):
        # The edges are listed backward, so each round fixes only one node.
        n = 7
        edges = [(i, i + 1, -1) for i in reversed(range(n - 1))]
        self.assertEqual(cheapest_path_signed(n, edges, 0, n - 1), (1 - n, list(range(n))))

    def test_negative_cycle_on_route(self):
        with self.assertRaises(ValueError):
            cheapest_path_signed(4, [(0, 1, 1), (1, 2, -2), (2, 1, 1), (2, 3, 1)], 0, 3)
        with self.assertRaises(ValueError):
            cheapest_path_signed(2, [(0, 1, 1), (0, 0, -1)], 0, 1)
        with self.assertRaises(ValueError):
            cheapest_path_signed(1, [(0, 0, -1)], 0, 0)

    def test_negative_cycle_elsewhere(self):
        dead_end = [(0, 1, 5), (0, 2, 1), (2, 2, -1)]
        self.assertEqual(cheapest_path_signed(3, dead_end, 0, 1), (5, [0, 1]))
        not_reached = [(0, 1, 5), (2, 2, -1), (2, 1, 1)]
        self.assertEqual(cheapest_path_signed(3, not_reached, 0, 1), (5, [0, 1]))

    def test_zero_cycle_is_fine(self):
        edges = [(0, 1, 2), (1, 0, -2), (1, 2, 3)]
        self.assertEqual(cheapest_path_signed(3, edges, 0, 2), (5, [0, 1, 2]))

    def test_no_path_and_same_node(self):
        self.assertIsNone(cheapest_path_signed(2, [(0, 1, -1)], 1, 0))
        self.assertEqual(cheapest_path_signed(2, [(0, 1, -1)], 0, 0), (0, [0]))


class TieTests(PathCase):
    def test_examples(self):
        self.assertEqual(smallest_shortest_path(4, DIAMOND, 0, 3), [0, 1, 3])
        self.assertEqual(all_shortest_paths(4, DIAMOND, 0, 3), [[0, 1, 3], [0, 2, 3]])

    def test_small_label_that_is_a_detour(self):
        edges = [(0, 1), (1, 2), (2, 4), (0, 3), (3, 4)]
        self.assertEqual(smallest_shortest_path(5, edges, 0, 4), [0, 3, 4])

    def test_repeats_give_one_path(self):
        self.assertEqual(all_shortest_paths(2, [(0, 1), (0, 1), (1, 0)], 0, 1), [[0, 1]])

    def test_same_node_and_no_path(self):
        self.assertEqual(all_shortest_paths(2, [(0, 1)], 0, 0), [[0]])
        self.assertEqual(smallest_shortest_path(2, [(0, 1)], 0, 0), [0])
        self.assertEqual(all_shortest_paths(2, [], 0, 1), [])
        self.assertEqual(smallest_shortest_path(2, [], 0, 1), [])

    def test_long_chain(self):
        n = 5_000
        chain = [(i, i + 1) for i in range(n - 1)]
        self.assertEqual(smallest_shortest_path(n, chain, 0, n - 1), list(range(n)))
        self.assertEqual(all_shortest_paths(n, chain, 0, n - 1), [list(range(n))])


class ValidationTests(unittest.TestCase):
    def test_bad_labels(self):
        plain = (shortest_path, smallest_shortest_path, all_shortest_paths)
        costed = (cheapest_path, cheapest_path_signed)
        for bad in (-1, 3, 1.0, "1", True, None):
            for func in plain + costed:
                with self.subTest(func=func.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        func(3, [], bad, 0)
                    with self.assertRaises(ValueError):
                        func(3, [], 0, bad)
                    tail = () if func in plain else (1,)
                    with self.assertRaises(ValueError):
                        func(3, [(0, bad) + tail], 0, 0)
                    with self.assertRaises(ValueError):
                        func(3, [(bad, 0) + tail], 0, 0)

    def test_empty_graph(self):
        with self.assertRaises(ValueError):
            shortest_path(0, [], 0, 0)

    def test_bad_weights(self):
        for bad in (-1, 1.5, "2", True, None):
            with self.assertRaises(ValueError):
                cheapest_path(2, [(0, 1, bad)], 0, 1)
        for bad in (1.5, "2", True, None):
            with self.assertRaises(ValueError):
                cheapest_path_signed(2, [(0, 1, bad)], 0, 1)


class RandomTests(PathCase):
    def test_against_brute_force(self):
        rng = random.Random(72)
        for _ in range(1500):
            n = rng.randint(1, 6)
            directed = rng.random() < 0.5
            edges = [
                (rng.randrange(n), rng.randrange(n), rng.randint(0, 6))
                for _ in range(rng.randint(0, 11))
            ]
            s, t = rng.randrange(n), rng.randrange(n)
            pairs = [(a, b) for a, b, _ in edges]

            unit = step_costs([(a, b, 1) for a, b in pairs], directed)
            found = simple_paths(n, unit, s, t)
            fewest = min((c for c, _ in found), default=None)
            expected = sorted(p for c, p in found if c == fewest)
            got = shortest_path(n, pairs, s, t, directed)
            if expected:
                self.check_path(got, unit, s, t, fewest)
            else:
                self.assertEqual(got, [])
            self.assertEqual(all_shortest_paths(n, pairs, s, t, directed), expected)
            self.assertEqual(
                smallest_shortest_path(n, pairs, s, t, directed),
                expected[0] if expected else [],
            )

            steps = step_costs(edges, directed)
            found = simple_paths(n, steps, s, t)
            result = cheapest_path(n, edges, s, t, directed)
            if found:
                self.assertEqual(result[0], min(c for c, _ in found))
                self.check_path(result[1], steps, s, t, result[0])
            else:
                self.assertIsNone(result)

    def test_signed_against_brute_force(self):
        rng = random.Random(720)
        raised = solved = 0
        for _ in range(1500):
            n = rng.randint(1, 5)
            edges = [
                (rng.randrange(n), rng.randrange(n), rng.randint(-3, 6))
                for _ in range(rng.randint(0, 9))
            ]
            s, t = rng.randrange(n), rng.randrange(n)
            steps = step_costs(edges, True)
            found = simple_paths(n, steps, s, t)
            if not found:
                self.assertIsNone(cheapest_path_signed(n, edges, s, t))
            elif has_bad_cycle(n, steps, s, t):
                raised += 1
                with self.assertRaises(ValueError):
                    cheapest_path_signed(n, edges, s, t)
            else:
                solved += 1
                cost, path = cheapest_path_signed(n, edges, s, t)
                self.assertEqual(cost, min(c for c, _ in found))
                self.check_path(path, steps, s, t, cost)
        self.assertGreater(raised, 50)
        self.assertGreater(solved, 50)


class AdversarialTests(PathCase):
    def test_long_weighted_chain_does_not_recurse(self):
        n = 50_000
        chain = [(i, i + 1, 0) for i in range(n - 1)]
        self.assertEqual(cheapest_path(n, chain, 0, n - 1), (0, list(range(n))))

    def test_bad_edge_is_found_when_the_endpoints_are_equal(self):
        for func in (shortest_path, smallest_shortest_path, all_shortest_paths):
            with self.assertRaises(ValueError):
                func(2, [(0, 1), (1, 2)], 0, 0)

    def test_row_of_diamonds_has_every_combination(self):
        k = 8
        edges = []
        for i in range(k):
            a = 3 * i
            edges += [(a, a + 2), (a, a + 1), (a + 2, a + 3), (a + 1, a + 3)]
        paths = all_shortest_paths(3 * k + 1, edges, 0, 3 * k)
        self.assertEqual(len(paths), 2**k)
        self.assertEqual(paths, sorted(paths))
        self.assertEqual(paths[0], smallest_shortest_path(3 * k + 1, edges, 0, 3 * k))

    def test_two_node_negative_cycle_at_the_target(self):
        with self.assertRaises(ValueError):
            cheapest_path_signed(3, [(0, 1, 5), (1, 2, 1), (2, 1, -2)], 0, 1)


if __name__ == "__main__":
    unittest.main()

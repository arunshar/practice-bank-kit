import copy
import itertools
import random
import unittest

from solution import (
    fewest_edges_acyclic,
    fewest_edges_between,
    least_cost_between,
    most_edges_between,
    valid_order,
)

SHORTCUT = [[0, 1], [1, 2], [2, 3], [0, 3]]
DISTANCE_FUNCTIONS = (
    fewest_edges_between, fewest_edges_acyclic, most_edges_between)


def respects(order, edges):
    place = {node: i for i, node in enumerate(order)}
    return all(place[u] < place[v] for u, v in edges)


def brute_has_order(n, edges):
    return any(respects(p, edges) for p in itertools.permutations(range(n)))


def brute_route_costs(weighted_edges, source, target):
    """List the cost of every route that visits no node twice."""
    costs = []

    def walk(node, seen, cost):
        if node == target:
            costs.append(cost)
            return
        for u, v, c in weighted_edges:
            if u == node and v not in seen:
                walk(v, seen | {v}, cost + c)

    walk(source, {source}, 0)
    return costs


def random_edges(rng, n, acyclic):
    names = list(range(n))
    rng.shuffle(names)
    edges = []
    for _ in range(rng.randint(0, 9)):
        a, b = rng.randrange(n), rng.randrange(n)
        if acyclic:
            if a == b:
                continue
            a, b = min(a, b), max(a, b)
        edges.append([names[a], names[b]])
    return edges


class ValidOrderTests(unittest.TestCase):
    def assert_valid(self, n, edges):
        order = valid_order(n, edges)
        self.assertEqual(sorted(order), list(range(n)))
        self.assertTrue(respects(order, edges))

    def test_source_example_chain(self):
        self.assertEqual(valid_order(4, [[0, 1], [1, 2], [2, 3]]), [0, 1, 2, 3])

    def test_source_example_cycle(self):
        self.assertEqual(valid_order(2, [[0, 1], [1, 0]]), [])

    def test_repeated_rule_and_free_task(self):
        self.assert_valid(4, [[2, 0], [2, 0], [0, 3]])

    def test_self_rule_is_a_cycle(self):
        self.assertEqual(valid_order(3, [[1, 1]]), [])
        self.assertEqual(valid_order(1, [[0, 0]]), [])

    def test_no_rules(self):
        self.assert_valid(1, [])
        self.assert_valid(5, [])

    def test_cycle_in_one_component_only(self):
        self.assertEqual(valid_order(5, [[0, 1], [2, 3], [3, 4], [4, 2]]), [])

    def test_diamond(self):
        self.assert_valid(4, [[3, 1], [3, 2], [1, 0], [2, 0]])

    def test_input_is_unchanged(self):
        edges = [[2, 0], [0, 1]]
        before = copy.deepcopy(edges)
        valid_order(3, edges)
        self.assertEqual(edges, before)

    def test_bad_input(self):
        for n, edges in [
            (0, []), (-1, []), (True, []), (2.0, []),
            (2, [[-1, 0]]), (2, [[0, -1]]), (2, [[2, 0]]), (2, [[0, 2]]),
            (2, [[0]]), (2, [[0, 1, 1]]), (2, [[0, True]]), (2, [["0", 1]]),
            (2, [[0, 1.0]]), (2, ["01"]), (2, [7]),
        ]:
            with self.subTest(n=n, edges=edges), self.assertRaises(ValueError):
                valid_order(n, edges)

    def test_random_against_all_permutations(self):
        rng = random.Random(46)
        seen = set()
        for trial in range(500):
            n = rng.randint(1, 5)
            edges = random_edges(rng, n, acyclic=trial % 2 == 0)
            possible = brute_has_order(n, edges)
            seen.add(possible)
            if possible:
                self.assert_valid(n, edges)
            else:
                self.assertEqual(valid_order(n, edges), [])
        self.assertEqual(seen, {True, False})

    def test_large_input(self):
        n = 100_000
        edges = [[i + 1, i] for i in range(n - 1)]
        edges += [[n - 1, i] for i in range(n - 1)]
        self.assertEqual(valid_order(n, edges), list(range(n - 1, -1, -1)))


class DistanceTests(unittest.TestCase):
    def test_table_from_question(self):
        rows = [(0, 3, 1, 3), (0, 2, 2, 2), (3, 0, None, None), (4, 4, 0, 0)]
        for source, target, fewest, most in rows:
            with self.subTest(source=source, target=target):
                args = (5, SHORTCUT, source, target)
                self.assertEqual(fewest_edges_between(*args), fewest)
                self.assertEqual(fewest_edges_acyclic(*args), fewest)
                self.assertEqual(most_edges_between(*args), most)

    def test_same_node_on_a_route(self):
        for function in DISTANCE_FUNCTIONS:
            self.assertEqual(function(5, SHORTCUT, 0, 0), 0)

    def test_cycle_is_fine_for_the_general_function(self):
        edges = [[0, 0], [0, 1], [1, 0], [1, 2], [2, 1]]
        self.assertEqual(fewest_edges_between(4, edges, 0, 2), 2)
        self.assertEqual(fewest_edges_between(4, edges, 0, 0), 0)
        self.assertIsNone(fewest_edges_between(4, edges, 0, 3))

    def test_cycle_anywhere_is_rejected_by_the_others(self):
        edges = [[0, 1], [2, 3], [3, 2]]
        for function in (fewest_edges_acyclic, most_edges_between):
            for target in (0, 1):
                with self.assertRaises(ValueError):
                    function(4, edges, 0, target)
        with self.assertRaises(ValueError):
            least_cost_between(4, [e + [1] for e in edges], 0, 1)

    def test_direction_can_be_ignored(self):
        edges = [[1, 0], [1, 2], [3, 2]]
        self.assertIsNone(fewest_edges_between(5, edges, 0, 3))
        self.assertEqual(
            fewest_edges_between(5, edges, 0, 3, ignore_direction=True), 3)
        self.assertIsNone(
            fewest_edges_between(5, edges, 0, 4, ignore_direction=True))

    def test_costs(self):
        edges = [[0, 1, 5], [0, 2, 1], [1, 3, -4], [2, 3, 1], [0, 1, 9]]
        self.assertEqual(least_cost_between(5, edges, 0, 3), 1)
        self.assertEqual(least_cost_between(5, edges, 0, 1), 5)
        self.assertEqual(least_cost_between(5, edges, 1, 3), -4)
        self.assertEqual(least_cost_between(5, edges, 3, 3), 0)
        self.assertIsNone(least_cost_between(5, edges, 3, 0))
        self.assertIsNone(least_cost_between(5, edges, 0, 4))
        self.assertEqual(least_cost_between(2, [[0, 1, 0.5]], 0, 1), 0.5)

    def test_very_large_integer_costs_are_exact(self):
        big = 10 ** 400
        edges = [[0, 1, big], [1, 2, -big], [0, 2, 1], [0, 1, big + 1]]
        self.assertEqual(least_cost_between(3, edges, 0, 1), big)
        self.assertEqual(least_cost_between(3, edges, 0, 2), 0)

    def test_dead_ends_repeats_and_nodes_past_the_target(self):
        # Node 1 cannot reach 3, node 4 lies past 3, and [0, 2] repeats.
        edges = [[0, 1], [0, 2], [0, 2], [2, 3], [3, 4], [2, 1]]
        for function in DISTANCE_FUNCTIONS:
            self.assertEqual(function(5, edges, 0, 3), 2)
            self.assertIsNone(function(5, edges, 1, 3))
            self.assertIsNone(function(5, edges, 4, 3))

    def test_bad_labels(self):
        for source, target in [(-1, 0), (0, -1), (2, 0), (0, 2), (False, 1)]:
            for function in DISTANCE_FUNCTIONS:
                with self.subTest(f=function.__name__, s=source, t=target):
                    with self.assertRaises(ValueError):
                        function(2, [[0, 1]], source, target)
            with self.assertRaises(ValueError):
                least_cost_between(2, [[0, 1, 1]], source, target)

    def test_bad_edges(self):
        for edge in ([0], [0, 1, 1], [-1, 0], [0, 2]):
            for function in DISTANCE_FUNCTIONS:
                with self.subTest(f=function.__name__, edge=edge):
                    with self.assertRaises(ValueError):
                        function(2, [edge], 0, 0)
        for edge in ([0, 1], [0, 1, float("nan")], [0, 1, float("inf")],
                     [0, 1, True], [0, 1, "1"], [0, -1, 1]):
            with self.subTest(edge=edge), self.assertRaises(ValueError):
                least_cost_between(2, [edge], 0, 1)

    def test_random_acyclic_against_all_routes(self):
        rng = random.Random(1046)
        for _ in range(500):
            n = rng.randint(1, 6)
            edges = random_edges(rng, n, acyclic=True)
            weighted = [e + [rng.randint(-4, 6)] for e in edges]
            s, t = rng.randrange(n), rng.randrange(n)
            lengths = brute_route_costs([e + [1] for e in edges], s, t)
            costs = brute_route_costs(weighted, s, t)
            fewest = min(lengths, default=None)
            self.assertEqual(fewest_edges_between(n, edges, s, t), fewest)
            self.assertEqual(fewest_edges_acyclic(n, edges, s, t), fewest)
            self.assertEqual(
                most_edges_between(n, edges, s, t), max(lengths, default=None))
            self.assertEqual(
                least_cost_between(n, weighted, s, t), min(costs, default=None))

    def test_random_general_against_all_routes(self):
        rng = random.Random(2046)
        for _ in range(500):
            n = rng.randint(1, 6)
            edges = random_edges(rng, n, acyclic=False)
            s, t = rng.randrange(n), rng.randrange(n)
            one_way = [e + [1] for e in edges]
            both_ways = one_way + [[v, u, 1] for u, v in edges]
            self.assertEqual(
                fewest_edges_between(n, edges, s, t),
                min(brute_route_costs(one_way, s, t), default=None))
            self.assertEqual(
                fewest_edges_between(n, edges, s, t, ignore_direction=True),
                min(brute_route_costs(both_ways, s, t), default=None))

    def test_long_chain(self):
        n = 50_000
        edges = [[i, i + 1] for i in range(n - 1)]
        for function in DISTANCE_FUNCTIONS:
            self.assertEqual(function(n, edges, 0, n - 1), n - 1)

    def test_many_routes(self):
        # Sixty diamonds in a row hold 2 ** 60 routes from end to end.
        edges = []
        for start in range(0, 180, 3):
            edges += [[start, start + 1], [start, start + 2],
                      [start + 1, start + 3], [start + 2, start + 3]]
        for function in DISTANCE_FUNCTIONS:
            self.assertEqual(function(182, edges, 0, 180), 120)
            self.assertIsNone(function(182, edges, 0, 181))


if __name__ == "__main__":
    unittest.main()

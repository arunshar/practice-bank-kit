"""Tests for x001. They import only from the module solution."""

import itertools
import math
import random
import unittest

from solution import (
    count_orders,
    find_cycle,
    is_valid_order,
    iter_orders,
    parallel_rounds,
    several_orders,
    smallest_order,
    solve,
    task_order,
)

GRAPH_FUNCTIONS = (
    task_order,
    iter_orders,  # the error must come at the call, before any iteration
    count_orders,
    smallest_order,
    parallel_rounds,
    find_cycle,
    lambda n, edges: several_orders(n, edges, 1),
    lambda n, edges: is_valid_order(n, edges, []),
)


def brute_orders(n, edges):
    """Every valid order, in lexicographic order, by trying all of them."""
    found = []
    for candidate in itertools.permutations(range(n)):
        place = {v: i for i, v in enumerate(candidate)}
        if all(place[u] < place[v] for u, v in edges):
            found.append(list(candidate))
    return found


def brute_rounds(n, edges):
    """Rounds of an acyclic graph, by relaxing the round numbers n times."""
    level = [0] * n
    for _ in range(n):
        for u, v in edges:
            level[v] = max(level[v], level[u] + 1)
    return [[v for v in range(n) if level[v] == k] for k in range(max(level, default=-1) + 1)]


def obeys(n, edges, order):
    """A checker that does not depend on the code under test."""
    if order is None or sorted(order) != list(range(n)):
        return False
    place = {v: i for i, v in enumerate(order)}
    return all(place[u] < place[v] for u, v in edges)


def as_text(n, edges):
    return "\n".join([f"{n} {len(edges)}"] + [f"{u} {v}" for u, v in edges]) + "\n"


SOURCE_EDGES = [[0, 1], [1, 2], [0, 3]]
SOURCE_ORDERS = [[0, 1, 2, 3], [0, 1, 3, 2], [0, 3, 1, 2]]


class Base(unittest.TestCase):
    def test_source_example(self):
        self.assertIn(task_order(4, SOURCE_EDGES), SOURCE_ORDERS)
        self.assertTrue(is_valid_order(4, SOURCE_EDGES, [0, 1, 3, 2]))

    def test_source_example_as_text(self):
        printed = solve("4 3\n0 1\n1 2\n0 3\n")
        self.assertIn(printed, ["0 1 2 3", "0 1 3 2", "0 3 1 2"])

    def test_own_examples(self):
        self.assertEqual(solve("2 2\n0 1\n1 0"), "IMPOSSIBLE")
        self.assertEqual(solve("1 0"), "0")
        self.assertEqual(solve("3 3\n2 0\n2 0\n0 1"), "2 0 1")
        self.assertEqual(solve("2 1\n1 1"), "IMPOSSIBLE")

    def test_empty_single_and_self_loop(self):
        self.assertEqual(task_order(0, []), [])
        self.assertEqual(task_order(1, []), [0])
        self.assertIsNone(task_order(1, [[0, 0]]))

    def test_edge_direction(self):
        self.assertEqual(task_order(2, [[1, 0]]), [1, 0])

    def test_tasks_without_edges_are_included(self):
        self.assertTrue(obeys(5, [[4, 1]], task_order(5, [[4, 1]])))

    def test_repeats_from_two_tasks(self):
        edges = [[2, 0], [2, 0], [3, 0], [2, 0], [0, 1]]
        self.assertTrue(obeys(4, edges, task_order(4, edges)))

    def test_cycle_in_one_piece_only(self):
        self.assertIsNone(task_order(5, [[0, 1], [2, 3], [3, 4], [4, 2]]))

    def test_input_is_not_changed(self):
        edges = [[2, 0], [2, 0], [1, 0]]
        for function in GRAPH_FUNCTIONS:
            function(3, edges)
        self.assertEqual(edges, [[2, 0], [2, 0], [1, 0]])


class BadInput(unittest.TestCase):
    def test_bad_graphs(self):
        cases = [
            (-1, []), (True, []), (2.0, []), ("2", []),
            (2, [[-1, 0]]), (2, [[0, -1]]), (2, [[2, 0]]), (2, [[0, 2]]),
            (0, [[0, 0]]), (2, [[0, True]]), (2, [[0, 1.0]]),
            (2, [[0]]), (2, [[0, 1, 1]]), (2, ["01"]), (2, [5]),
        ]
        for n, edges in cases:
            for index, function in enumerate(GRAPH_FUNCTIONS):
                with self.subTest(n=n, edges=edges, function=index):
                    with self.assertRaises(ValueError):
                        function(n, edges)

    def test_bad_text(self):
        for text in (
            "", "3", "0 0", "-1 0", "2 1\n0", "2 1\n0 1\n1", "2 1\n0 1\n1 0", "2 1",
            "2 1\n0 2", "2 1\n0 -1", "2 1\n0 +1", "2 1\n0 1.0", "2 1\n0 a",
            "1_0 0", "\u0662 0", "\u00b2 0",
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)

    def test_bad_limit(self):
        for limit in (-1, True, 1.0, None, "1"):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                several_orders(2, [], limit)


class Orders(unittest.TestCase):
    def test_all_orders_of_the_source_example(self):
        self.assertEqual(sorted(iter_orders(4, SOURCE_EDGES)), SOURCE_ORDERS)
        self.assertEqual(count_orders(4, SOURCE_EDGES), 3)

    def test_edge_cases(self):
        self.assertEqual(list(iter_orders(0, [])), [[]])
        self.assertEqual(count_orders(0, []), 1)
        self.assertEqual(list(iter_orders(1, [])), [[0]])
        self.assertEqual(list(iter_orders(1, [[0, 0]])), [])
        self.assertEqual(count_orders(1, [[0, 0]]), 0)
        self.assertEqual(count_orders(3, [[1, 2], [2, 1]]), 0)

    def test_no_edges_gives_every_arrangement(self):
        orders = {tuple(order) for order in iter_orders(6, [])}
        self.assertEqual(len(orders), math.factorial(6))
        self.assertEqual(count_orders(10, []), math.factorial(10))

    def test_orders_are_separate_lists(self):
        orders = iter_orders(3, [[0, 1]])
        first = next(orders)
        first.clear()
        self.assertEqual(len(list(orders)), 2)

    def test_several_orders(self):
        for limit, size in ((0, 0), (1, 1), (2, 2), (3, 3), (4, 3), (10**30, 3)):
            with self.subTest(limit=limit):
                orders = several_orders(4, SOURCE_EDGES, limit)
                self.assertEqual(len(orders), size)
                self.assertEqual(len({tuple(order) for order in orders}), size)
                for order in orders:
                    self.assertIn(order, SOURCE_ORDERS)
        self.assertEqual(several_orders(2, [[0, 1], [1, 0]], 5), [])

    def test_cycle_beside_many_free_tasks_is_quick(self):
        # 25 free tasks have 25! arrangements, and none of them can be completed.
        self.assertEqual(list(iter_orders(27, [[25, 26], [26, 25]])), [])


class OtherVariants(unittest.TestCase):
    def test_smallest_order(self):
        self.assertEqual(smallest_order(4, SOURCE_EDGES), [0, 1, 2, 3])
        self.assertEqual(smallest_order(3, [[1, 0]]), [1, 0, 2])
        self.assertEqual(smallest_order(4, [[3, 0], [2, 1]]), [2, 1, 3, 0])
        self.assertEqual(smallest_order(0, []), [])
        self.assertIsNone(smallest_order(2, [[0, 1], [1, 0]]))

    def test_parallel_rounds(self):
        self.assertEqual(parallel_rounds(4, SOURCE_EDGES), [[0], [1, 3], [2]])
        self.assertEqual(parallel_rounds(4, [[0, 3], [1, 2]]), [[0, 1], [2, 3]])
        self.assertEqual(parallel_rounds(3, [[0, 1], [1, 2], [0, 2]]), [[0], [1], [2]])
        self.assertEqual(parallel_rounds(0, []), [])
        self.assertIsNone(parallel_rounds(3, [[1, 2], [2, 1]]))

    def test_find_cycle(self):
        self.assertEqual(find_cycle(0, []), [])
        self.assertEqual(find_cycle(4, SOURCE_EDGES), [])
        self.assertEqual(find_cycle(2, [[1, 1]]), [1])
        # A tail leads into the cycle, and another tail leads out of it.
        cycle = find_cycle(6, [[0, 1], [1, 2], [2, 3], [3, 1], [3, 4], [4, 5]])
        self.assertIn(cycle, [[1, 2, 3], [2, 3, 1], [3, 1, 2]])

    def test_is_valid_order(self):
        for order in ([0, 2, 1, 3], [0, 1, 2], [0, 1, 2, 2], [0, 1, 2, 4],
                      [0, 1, 2, -1], [0, 1, 2, 3, 3], [], [False, 1, 2, 3]):
            with self.subTest(order=order):
                self.assertFalse(is_valid_order(4, SOURCE_EDGES, order))
        self.assertTrue(is_valid_order(0, [], []))
        self.assertFalse(is_valid_order(1, [[0, 0]], [0]))


class AgainstBruteForce(unittest.TestCase):
    def compare(self, n, edges):
        orders = brute_orders(n, edges)
        self.assertEqual(sorted(iter_orders(n, edges)), orders)
        self.assertEqual(count_orders(n, edges), len(orders))
        some = several_orders(n, edges, 2)
        self.assertEqual(len(some), min(2, len(orders)))
        printed = solve(as_text(n, edges))
        cycle = find_cycle(n, edges)
        if orders:
            self.assertIn(task_order(n, edges), orders)
            self.assertIn([int(word) for word in printed.split(" ")], orders)
            self.assertEqual(smallest_order(n, edges), orders[0])
            self.assertEqual(parallel_rounds(n, edges), brute_rounds(n, edges))
            self.assertEqual(cycle, [])
        else:
            self.assertIsNone(task_order(n, edges))
            self.assertEqual(printed, "IMPOSSIBLE")
            self.assertIsNone(smallest_order(n, edges))
            self.assertIsNone(parallel_rounds(n, edges))
            self.assertTrue(cycle)
            self.assertEqual(len(cycle), len(set(cycle)))
            for u, v in zip(cycle, cycle[1:] + cycle[:1]):
                self.assertIn([u, v], edges)

    def test_every_graph_on_three_tasks(self):
        pairs = [[u, v] for u in range(3) for v in range(3)]
        for mask in range(1 << len(pairs)):
            edges = [pair for i, pair in enumerate(pairs) if mask >> i & 1]
            with self.subTest(edges=edges):
                self.compare(3, edges)

    def test_random_graphs(self):
        rng = random.Random(1)
        for trial in range(500):
            n = rng.randint(1, 6)
            edges = [[rng.randrange(n), rng.randrange(n)] for _ in range(rng.randint(0, 8))]
            if trial % 4:  # keep most graphs acyclic, under hidden ranks
                rank = rng.sample(range(n), n)
                edges = [[u, v] if rank[u] < rank[v] else [v, u] for u, v in edges if u != v]
            edges += rng.choices(edges, k=2) if edges else []  # repeats
            rng.shuffle(edges)
            with self.subTest(n=n, edges=edges):
                self.compare(n, edges)

    def test_random_orders_for_the_checker(self):
        rng = random.Random(60)
        for _ in range(300):
            n = rng.randint(1, 4)
            edges = [[rng.randrange(n), rng.randrange(n)] for _ in range(rng.randint(0, 3))]
            order = rng.sample(range(n), n)
            if rng.random() < 0.2:
                order = [rng.randrange(n) for _ in range(n)]
            with self.subTest(n=n, edges=edges, order=order):
                self.assertEqual(is_valid_order(n, edges, order), obeys(n, edges, order))


class Large(unittest.TestCase):
    N = 200_000

    def test_deep_chain(self):
        n = self.N
        edges = [(v, v - 1) for v in range(1, n)]
        expected = list(range(n - 1, -1, -1))
        self.assertEqual(task_order(n, edges), expected)
        self.assertEqual(several_orders(n, edges, 2), [expected])
        self.assertTrue(is_valid_order(n, edges, expected))

    def test_long_cycle(self):
        n = self.N
        edges = [(v, (v + 1) % n) for v in range(n)]
        self.assertEqual(solve(as_text(n, edges)), "IMPOSSIBLE")
        self.assertEqual(len(find_cycle(n, edges)), n)

    def test_wide_star(self):
        n = self.N
        edges = [(n - 1, v) for v in range(n - 1)]
        order = task_order(n, edges)
        self.assertEqual(order[0], n - 1)
        self.assertEqual(sorted(order), list(range(n)))

    def test_three_orders_without_edges(self):
        n = self.N
        orders = several_orders(n, [], 3)
        self.assertEqual(len({tuple(order) for order in orders}), 3)
        for order in orders:
            self.assertEqual(sorted(order), list(range(n)))


class Adversarial(unittest.TestCase):
    def test_text_limits(self):
        for text in ("200001 0", "999999999999999999999 0", "1 200001" + " 0 0" * 200_001):
            with self.subTest(text=text[:25]), self.assertRaises(ValueError):
                solve(text)
        self.assertEqual(len(solve("200000 0").split(" ")), 200_000)

    def test_many_copies_of_one_edge(self):
        edges = [(1, 0)] * self.COPIES
        self.assertEqual(task_order(2, edges), [1, 0])
        self.assertEqual(list(iter_orders(2, edges)), [[1, 0]])
        self.assertEqual(parallel_rounds(2, edges), [[1], [0]])
        self.assertEqual(find_cycle(2, edges), [])
        self.assertIn(find_cycle(2, edges + [(0, 1)]), [[0, 1], [1, 0]])

    COPIES = 200_000

    def test_cycle_that_waits_behind_a_long_chain(self):
        # The start of the backward walk may lie far outside the cycle.
        n = 50_000
        edges = [(v, v - 1) for v in range(1, n)] + [(n - 2, n - 1)]
        self.assertIsNone(task_order(n, edges))
        self.assertEqual(sorted(find_cycle(n, edges)), [n - 2, n - 1])


if __name__ == "__main__":
    unittest.main()

"""Tests for b054. They import only from `solution`."""
import random
import unittest
from itertools import combinations, islice, permutations

from solution import (
    all_simple_paths,
    canonical_cycle,
    has_cycle,
    iter_simple_cycles,
    iter_simple_paths,
    simple_cycles,
    simple_cycles_plain,
    simple_paths,
    simple_paths_plain,
    solve,
)

PATH_FUNCTIONS = (simple_paths, simple_paths_plain)
CYCLE_FUNCTIONS = (simple_cycles, simple_cycles_plain)

# Example 1: two routes to node 3 and two cycles through node 0.
MAIN_EDGES = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 0), (2, 3)]
BOTH_WAYS_TRIANGLE = [(0, 1), (1, 0), (1, 2), (2, 1), (0, 2), (2, 0)]


def complete_graph(nodes):
    return [(u, v) for u in nodes for v in nodes if u != v]


def brute_all_paths(n, edges):
    """Every arrangement of two or more distinct nodes whose neighbors are joined by edges."""
    present = set(edges)
    return sorted(
        list(order)
        for size in range(2, n + 1)
        for order in permutations(range(n), size)
        if all(step in present for step in zip(order, order[1:]))
    )


def brute_paths(n, edges, s, t):
    if s == t:
        return [[s]]
    return [path for path in brute_all_paths(n, edges) if path[0] == s and path[-1] == t]


def brute_cycles(n, edges, loops):
    """Fix the smallest node of each node set first, then try every arrangement of the rest."""
    present = set(edges)
    found = []
    for size in range(1 if loops else 2, n + 1):
        for chosen in combinations(range(n), size):
            for rest in permutations(chosen[1:]):
                closed = [chosen[0], *rest, chosen[0]]
                if all(step in present for step in zip(closed, closed[1:])):
                    found.append(closed)
    return sorted(found)


class Examples(unittest.TestCase):
    def test_example_1_two_routes_and_two_cycles(self):
        self.assertEqual(solve("4 6 0 3\n0 1\n0 2\n1 2\n1 3\n2 0\n2 3\n"),
                         "PATHS 3\n0 1 2 3\n0 1 3\n0 2 3\nCYCLES 2\n0 1 2 0\n0 2 0")

    def test_example_2_triangle_in_both_directions(self):
        self.assertEqual(solve("3 6 0 2\n0 1\n1 0\n1 2\n2 1\n0 2\n2 0"),
                         "PATHS 2\n0 1 2\n0 2\nCYCLES 5\n0 1 0\n0 1 2 0\n0 2 0\n0 2 1 0\n1 2 1")

    def test_example_3_start_equals_target(self):
        self.assertEqual(solve("2 2 0 0\n0 1\n1 0"), "PATHS 1\n0\nCYCLES 1\n0 1 0")

    def test_example_4_no_edges(self):
        self.assertEqual(solve("3 0 0 2"), "PATHS 0\nCYCLES 0")

    def test_source_cycle_form(self):
        self.assertEqual(solve("3 3 0 0\n1 2\n2 0\n0 1"), "PATHS 1\n0\nCYCLES 1\n0 1 2 0")


class Paths(unittest.TestCase):
    def check(self, n, edges, s, t, expected):
        for function in PATH_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(n, edges, s, t), expected)

    def test_start_equals_target_is_one_node_even_on_a_cycle(self):
        self.check(1, [], 0, 0, [[0]])
        self.check(3, [(0, 1), (1, 2), (2, 0)], 1, 1, [[1]])

    def test_direction_matters(self):
        self.check(2, [(0, 1)], 0, 1, [[0, 1]])
        self.check(2, [(0, 1)], 1, 0, [])

    def test_path_stops_at_the_target(self):
        self.check(3, [(0, 1), (1, 2), (2, 1)], 0, 1, [[0, 1]])

    def test_node_can_be_used_again_by_another_path(self):
        self.check(4, [(0, 1), (0, 2), (1, 2), (2, 1), (1, 3), (2, 3)], 0, 3,
                   [[0, 1, 2, 3], [0, 1, 3], [0, 2, 1, 3], [0, 2, 3]])

    def test_order_is_numeric(self):
        self.check(12, [(0, 10), (0, 2), (10, 11), (2, 11)], 0, 11, [[0, 2, 11], [0, 10, 11]])

    def test_repeated_edges_and_self_loops_change_nothing(self):
        self.check(3, [(0, 1), (0, 1), (0, 0), (1, 1), (1, 2), (2, 2)], 0, 2, [[0, 1, 2]])

    def test_start_can_have_a_larger_number_than_the_target(self):
        self.check(4, [(3, 1), (1, 0), (3, 0)], 3, 0, [[3, 0], [3, 1, 0]])


class Cycles(unittest.TestCase):
    def check(self, n, edges, expected, **options):
        for function in CYCLE_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(n, edges, **options), expected)

    def test_no_cycle(self):
        self.check(1, [], [])
        self.check(4, [(0, 1), (0, 2), (1, 3), (2, 3)], [])

    def test_two_node_cycle_counts(self):
        self.check(2, [(1, 0), (0, 1)], [[0, 1, 0]])

    def test_opposite_directions_are_two_cycles(self):
        self.check(3, BOTH_WAYS_TRIANGLE, [[0, 1, 0], [0, 1, 2, 0], [0, 2, 0], [0, 2, 1, 0], [1, 2, 1]])

    def test_cycle_that_the_smallest_node_leads_into(self):
        self.check(4, [(0, 3), (3, 1), (1, 2), (2, 3)], [[1, 2, 3, 1]])

    def test_two_cycles_that_share_one_node(self):
        # 0 1 2 1 0 is not simple, so the figure eight gives two cycles.
        self.check(3, [(0, 1), (1, 0), (1, 2), (2, 1)], [[0, 1, 0], [1, 2, 1]])

    def test_cycle_through_the_last_node_only(self):
        self.check(4, [(3, 2), (2, 3), (0, 3), (1, 2)], [[2, 3, 2]])
        self.check(4, [(3, 3), (0, 3)], [[3, 3]], include_self_loops=True)

    def test_cycle_order_is_numeric(self):
        edges = [(0, 10), (10, 0), (0, 2), (2, 0), (2, 10)]
        self.check(11, edges, [[0, 2, 0], [0, 2, 10, 0], [0, 10, 0]])

    def test_separate_parts(self):
        self.check(5, [(3, 4), (4, 3), (0, 1), (1, 0)], [[0, 1, 0], [3, 4, 3]])

    def test_self_loops_are_off_by_default(self):
        edges = [(0, 0), (0, 1), (1, 0), (1, 1), (1, 1)]
        self.check(2, edges, [[0, 1, 0]])
        self.check(2, edges, [[0, 0], [0, 1, 0], [1, 1]], include_self_loops=True)

    def test_repeated_edges_give_one_cycle(self):
        self.check(2, [(0, 1), (0, 1), (1, 0), (1, 0)], [[0, 1, 0]])

    def test_complete_graph_counts(self):
        # Sum over k of C(6, k) * (k - 1)! for k = 2..6 is 15 + 40 + 90 + 144 + 120 = 409.
        self.check(6, complete_graph(range(6)), brute_cycles(6, complete_graph(range(6)), False))
        self.assertEqual(len(simple_cycles(6, complete_graph(range(6)))), 409)


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(54)
        for _ in range(400):
            n = rng.randint(1, 5)
            density = rng.random()
            edges = [(u, v) for u in range(n) for v in range(n) if rng.random() < density]
            edges += [rng.choice(edges) for _ in range(rng.randint(0, 2)) if edges]
            rng.shuffle(edges)
            s, t = rng.randrange(n), rng.randrange(n)
            with self.subTest(n=n, edges=edges, s=s, t=t):
                for function in PATH_FUNCTIONS:
                    self.assertEqual(function(n, edges, s, t), brute_paths(n, edges, s, t))
                for loops in (False, True):
                    expected = brute_cycles(n, edges, loops)
                    for function in CYCLE_FUNCTIONS:
                        self.assertEqual(function(n, edges, include_self_loops=loops), expected)
                    self.assertEqual(has_cycle(n, edges, include_self_loops=loops), bool(expected))
                self.assertEqual(all_simple_paths(n, edges), brute_all_paths(n, edges))


class LargeInputs(unittest.TestCase):
    def test_dead_end_region_is_never_searched(self):
        # Node 0 enters a complete region of 17 nodes that cannot reach node 1.
        edges = [(0, 1), (0, 2)] + complete_graph(range(2, 19))
        self.assertEqual(simple_paths(19, edges, 0, 1), [[0, 1]])

    def test_region_closed_off_by_the_path_is_never_searched(self):
        # The region 2..18 reaches the target only through node 1, which the path has used.
        edges = [(0, 1), (1, 2), (2, 1), (1, 19)] + complete_graph(range(2, 19))
        self.assertEqual(simple_paths(20, edges, 0, 19), [[0, 1, 19]])

    def test_first_cycles_of_a_huge_list(self):
        found = islice(iter_simple_cycles(30, complete_graph(range(30))), 3)
        whole = [*range(30), 0]
        self.assertEqual(list(found), [[0, 1, 0], [0, 1, 2, 0], [0, 1, 2, 3, 0]])
        self.assertEqual(next(iter_simple_paths(30, complete_graph(range(30)), 0, 29)), whole[:-1])

    def test_paths_and_cycles_longer_than_the_recursion_limit(self):
        n = 1500
        ring = [(i, (i + 1) % n) for i in range(n)]
        self.assertEqual(simple_paths(n, ring, 0, n - 1), [list(range(n))])
        self.assertEqual(list(islice(iter_simple_cycles(n, ring), 1)), [[*range(n), 0]])
        self.assertTrue(has_cycle(n, ring))
        self.assertFalse(has_cycle(n, ring[:-1]))


class VariantAndFollowUps(unittest.TestCase):
    def test_all_simple_paths(self):
        self.assertEqual(all_simple_paths(3, [(0, 1), (1, 2), (2, 0)]),
                         [[0, 1], [0, 1, 2], [1, 2], [1, 2, 0], [2, 0], [2, 0, 1]])
        self.assertEqual(all_simple_paths(2, []), [])
        self.assertEqual(all_simple_paths(1, [(0, 0)]), [])

    def test_all_simple_paths_deeper_than_the_recursion_limit(self):
        # A chain has one path for each pair of a start and a later end.
        n = 1100
        found = all_simple_paths(n, [(i, i + 1) for i in range(n - 1)])
        self.assertEqual(len(found), n * (n - 1) // 2)

    def test_has_cycle(self):
        self.assertFalse(has_cycle(1, []))
        self.assertFalse(has_cycle(4, [(0, 1), (0, 2), (1, 3), (2, 3)]))  # a diamond has no cycle
        self.assertTrue(has_cycle(4, [(0, 1), (2, 3), (3, 2)]))
        self.assertFalse(has_cycle(1, [(0, 0)]))
        self.assertTrue(has_cycle(1, [(0, 0)], include_self_loops=True))

    def test_has_cycle_visits_shared_nodes_once(self):
        # A chain of 2,000 diamonds has 2**2000 routes, so finished nodes must stay finished.
        blocks = 2000
        edges = []
        for a in range(0, 3 * blocks, 3):
            edges += [(a, a + 1), (a, a + 2), (a + 1, a + 3), (a + 2, a + 3)]
        n = 3 * blocks + 1
        self.assertFalse(has_cycle(n, edges))
        self.assertTrue(has_cycle(n, edges + [(n - 1, n - 2)]))

    def test_canonical_cycle(self):
        for rotation in ([0, 1, 2], [1, 2, 0], [2, 0, 1]):
            self.assertEqual(canonical_cycle(rotation), [0, 1, 2, 0])
        self.assertEqual(canonical_cycle([2, 1, 0]), [0, 2, 1, 0])
        self.assertEqual(canonical_cycle([7]), [7, 7])
        for bad in ([], [0, 1, 0]):
            with self.assertRaises(ValueError):
                canonical_cycle(bad)


class BadInput(unittest.TestCase):
    def test_bad_graph(self):
        cases = [
            (0, []), (-1, []), (True, []), (2.0, []),
            (2, [(0, 2)]), (2, [(-1, 0)]), (2, [(0, -1)]), (2, [(2, 0)]),
            (2, [(0, True)]), (2, [("0", 1)]), (2, [(0, 1, 1)]), (2, [(0,)]),
        ]
        for n, edges in cases:
            with self.subTest(n=n, edges=edges):
                for function in (simple_cycles, simple_cycles_plain, iter_simple_cycles,
                                 all_simple_paths, has_cycle):
                    with self.assertRaises(ValueError):
                        function(n, edges)
                for function in (simple_paths, simple_paths_plain, iter_simple_paths):
                    with self.assertRaises(ValueError):
                        function(n, edges, 0, 0)

    def test_bad_start_or_target(self):
        for s, t in ((-1, 1), (0, -1), (2, 0), (0, 2), (2, 2), (-1, -1)):
            for function in (simple_paths, simple_paths_plain, iter_simple_paths):
                with self.subTest(s=s, t=t, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(2, [(0, 1)], s, t)

    def test_bad_text(self):
        cases = ["", "  \n", "2 0 0", "2 0 0 1 1", "2 2 0 1\n0 1", "2 0 0 1\n0 1", "2 1 0 1\n0",
                 "2 1 0 1\n0 1 1", "2 1 0 1\n0 -1", "2 1 0 1\n0 +1", "2 1 0 1\n0 x",
                 "2 1 0 1\n0 \u0661", "2 1 0 1\n0 \u00b2", "0 0 0 0", "2 0 0 2", "2 1 0 1\n0 2"]
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve(text)

    def test_blank_lines_and_extra_spaces_are_fine(self):
        self.assertEqual(solve("\n 2  1 0 1 \n\n 0   1 \n\n"), "PATHS 1\n0 1\nCYCLES 0")


if __name__ == "__main__":
    unittest.main()

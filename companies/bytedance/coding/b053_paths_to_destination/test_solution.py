"""Tests for b053. The brute force follows every walk one step at a time."""
import random
import unittest
from itertools import product

from solution import (
    every_walk_visits,
    find_bad_walk,
    leads_to_destination,
    solve,
    sources_that_lead,
)


def brute(n, edges, source, destination, stop_at_first_visit=False):
    """Follow every walk. A walk with n edges must repeat a vertex, so a cycle is reachable."""

    def every_walk_ends_well(vertex, steps):
        if stop_at_first_visit and vertex == destination:
            return True
        targets = {v for u, v in edges if u == vertex}
        if not targets:
            return vertex == destination
        if steps == n:
            return False
        return all(every_walk_ends_well(v, steps + 1) for v in targets)

    return every_walk_ends_well(source, 0)


def as_text(n, edges, source, destination):
    rows = [(n, len(edges)), *edges, (source, destination)]
    return "\n".join(f"{a} {b}" for a, b in rows) + "\n"


def random_graph(rng, max_n):
    """Mix free graphs with mostly forward edges, so that True answers are common enough."""
    n = rng.randint(1, max_n)
    edges = []
    for _ in range(rng.randint(0, 2 * n)):
        u, v = rng.randrange(n), rng.randrange(n)
        if rng.random() < 0.9 and u != v:
            u, v = min(u, v), max(u, v)
        edges.append((u, v))
    if rng.random() < 0.6:  # join most dead ends to the last vertex
        starts = {u for u, _ in edges}
        edges += [(u, n - 1) for u in range(n - 1) if u not in starts]
    rng.shuffle(edges)
    return n, edges


# n, edges, source, destination, answer. The first row is the source example.
CASES = [
    (4, [(0, 1), (0, 2), (1, 3), (2, 3)], 0, 3, True),
    (3, [(0, 1), (0, 2)], 0, 2, False),
    (4, [(0, 1), (1, 2), (2, 1), (1, 3)], 0, 3, False),
    (2, [(0, 1), (1, 1)], 0, 1, False),
    (5, [(0, 1), (2, 3), (3, 2)], 0, 1, True),
    (1, [], 0, 0, True),
]


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        for n, edges, source, destination, expected in CASES:
            with self.subTest(edges=edges):
                self.assertIs(leads_to_destination(n, edges, source, destination), expected)

    def test_examples_as_text(self):
        for n, edges, source, destination, expected in CASES:
            with self.subTest(edges=edges):
                text = as_text(n, edges, source, destination)
                self.assertEqual(solve(text), "true" if expected else "false")

    def test_source_example_literal_text(self):
        self.assertEqual(solve("4 4\n0 1\n0 2\n1 3\n2 3\n0 3\n"), "true")


class EdgeCaseTests(unittest.TestCase):
    def test_source_equals_destination(self):
        self.assertTrue(leads_to_destination(2, [(1, 0)], 0, 0))
        self.assertFalse(leads_to_destination(2, [(0, 1)], 0, 0))
        self.assertFalse(leads_to_destination(2, [(0, 1), (1, 0)], 0, 0))
        self.assertFalse(leads_to_destination(1, [(0, 0)], 0, 0))

    def test_source_is_a_wrong_dead_end(self):
        self.assertFalse(leads_to_destination(2, [], 0, 1))

    def test_destination_not_reachable(self):
        self.assertFalse(leads_to_destination(4, [(0, 1), (2, 3)], 0, 3))

    def test_destination_has_an_outgoing_edge(self):
        self.assertFalse(leads_to_destination(3, [(0, 1), (1, 2)], 0, 1))

    def test_self_loop_reached_or_not(self):
        self.assertFalse(leads_to_destination(3, [(0, 1), (1, 1), (1, 2)], 0, 2))
        self.assertTrue(leads_to_destination(3, [(0, 2), (1, 1), (1, 2)], 0, 2))

    def test_dead_end_reached_only_by_the_last_branch(self):
        self.assertFalse(leads_to_destination(4, [(0, 1), (1, 3), (0, 2)], 0, 3))

    def test_repeated_edges(self):
        self.assertTrue(leads_to_destination(3, [(0, 1), (0, 1), (1, 2), (1, 2)], 0, 2))
        self.assertEqual(sources_that_lead(3, [(0, 1), (0, 1), (1, 2), (1, 2)], 2), [0, 1, 2])

    def test_long_cycle_back_to_the_source(self):
        # Every vertex can still reach the destination, but a walk can also go around forever.
        edges = [(0, 1), (1, 2), (2, 3), (3, 0), (3, 4)]
        self.assertFalse(leads_to_destination(5, edges, 0, 4))
        self.assertEqual(find_bad_walk(5, edges, 0, 4), [0, 1, 2, 3, 0])
        self.assertEqual(sources_that_lead(5, edges, 4), [4])

    def test_cycle_behind_a_finished_branch(self):
        # The branch through 1 is good. The cycle 2, 3 is found only after 1 is done.
        edges = [(0, 1), (1, 4), (0, 2), (2, 1), (2, 3), (3, 2)]
        self.assertFalse(leads_to_destination(5, edges, 0, 4))
        self.assertEqual(find_bad_walk(5, edges, 0, 4), [0, 2, 3, 2])
        self.assertEqual(sources_that_lead(5, edges, 4), [1, 4])

    def test_shared_vertex_is_not_a_cycle(self):
        # Vertex 1 is seen a second time through 2, after it is fully checked.
        self.assertTrue(leads_to_destination(4, [(0, 1), (0, 2), (2, 1), (1, 3)], 0, 3))

    def test_input_is_not_changed(self):
        edges = [[1, 2], [0, 1]]
        leads_to_destination(3, edges, 0, 2)
        every_walk_visits(3, edges, 0, 1)
        sources_that_lead(3, edges, 2)
        find_bad_walk(3, edges, 0, 2)
        self.assertEqual(edges, [[1, 2], [0, 1]])

    def test_edges_may_be_a_generator(self):
        self.assertTrue(leads_to_destination(3, ((i, i + 1) for i in range(2)), 0, 2))


class ValidationTests(unittest.TestCase):
    def test_bad_graphs(self):
        bad = [
            (0, [], 0, 0),
            (-1, [], 0, 0),
            (True, [], 0, 0),
            (2.0, [], 0, 1),
            (2, [], -1, 1),
            (2, [], 2, 1),
            (2, [], 0, -1),
            (2, [], 0, 2),
            (2, [], False, 1),
            (2, [(0, 2)], 0, 1),
            (2, [(2, 0)], 0, 1),
            (2, [(0, -1)], 0, 1),
            (2, [(-2, 1)], 0, 1),
            (2, [(0, "1")], 0, 1),
            (2, [(0, 1, 1)], 0, 1),
            (2, [(0,)], 0, 1),
            (3, [(0, 1), (2, 3)], 0, 1),  # the bad edge is not reachable, but it is checked
        ]
        for n, edges, source, destination in bad:
            for function in (leads_to_destination, every_walk_visits, find_bad_walk):
                with self.subTest(function=function.__name__, n=n, edges=edges):
                    with self.assertRaises(ValueError):
                        function(n, edges, source, destination)

    def test_bad_input_for_all_sources(self):
        for n, edges, destination in [(0, [], 0), (2, [], -1), (2, [], 2), (2, [(0, -1)], 1)]:
            with self.subTest(n=n, edges=edges, destination=destination):
                with self.assertRaises(ValueError):
                    sources_that_lead(n, edges, destination)

    def test_bad_text(self):
        bad = [
            "",
            " \n\n",
            "2 1",
            "2 1\n0 1",  # the last line is missing
            "2 0\n0 1\n0 1",  # one line too many
            "2 1\n0 1 1\n0 1",
            "2 1\n0\n0 1",
            "2 1\n0 -1\n0 1",
            "2 1\n0 x\n0 1",
            "2 1\n0 \u0661\n0 1",  # an Arabic-Indic digit one
            "2 1\n0 \u00b9\n0 1",  # a superscript one
            "2 1\n0 2\n0 1",
            "0 0\n0 0",
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve(text)

    def test_blank_lines_and_spaces_are_ignored(self):
        self.assertEqual(solve("\n 2   1 \r\n\r\n0 1\r\n0 1"), "true")


class VariantTests(unittest.TestCase):
    def test_every_walk_visits(self):
        self.assertTrue(every_walk_visits(3, [(0, 1), (1, 2)], 0, 1))
        self.assertTrue(every_walk_visits(2, [(0, 1), (1, 0)], 0, 1))
        self.assertTrue(every_walk_visits(2, [(0, 1), (1, 1)], 0, 1))
        self.assertTrue(every_walk_visits(2, [(0, 1), (1, 0)], 0, 0))
        self.assertFalse(every_walk_visits(3, [(0, 1), (0, 2)], 0, 1))
        self.assertFalse(every_walk_visits(2, [(0, 0), (0, 1)], 0, 1))

    def test_sources_that_lead(self):
        edges = [(0, 1), (0, 2), (1, 3), (2, 3), (4, 3), (4, 5), (6, 6), (6, 3)]
        self.assertEqual(sources_that_lead(7, edges, 3), [0, 1, 2, 3])
        self.assertEqual(sources_that_lead(7, edges, 5), [5])
        self.assertEqual(sources_that_lead(7, edges, 0), [])

    def test_find_bad_walk(self):
        self.assertIsNone(find_bad_walk(4, [(0, 1), (0, 2), (1, 3), (2, 3)], 0, 3))
        self.assertEqual(find_bad_walk(3, [(0, 1), (0, 2)], 0, 2), [0, 1])
        self.assertEqual(find_bad_walk(3, [(0, 1), (1, 2), (2, 1)], 0, 2), [0, 1, 2, 1])
        self.assertEqual(find_bad_walk(2, [], 0, 1), [0])
        self.assertEqual(find_bad_walk(1, [(0, 0)], 0, 0), [0, 0])


class BruteForceTests(unittest.TestCase):
    def check(self, n, edges, source, destination):
        expected = brute(n, edges, source, destination)
        self.assertIs(leads_to_destination(n, edges, source, destination), expected)
        self.assertIs(
            every_walk_visits(n, edges, source, destination),
            brute(n, edges, source, destination, stop_at_first_visit=True),
        )
        walk = find_bad_walk(n, edges, source, destination)
        self.assertEqual(walk is None, expected)
        if walk is not None:
            self.check_bad_walk(edges, source, destination, walk)
        return expected

    def check_bad_walk(self, edges, source, destination, walk):
        self.assertEqual(walk[0], source)
        for step in zip(walk, walk[1:]):
            self.assertIn(step, edges)
        self.assertEqual(len(set(walk[:-1])), len(walk) - 1)
        if walk[-1] not in walk[:-1]:
            self.assertNotEqual(walk[-1], destination)
            self.assertFalse([edge for edge in edges if edge[0] == walk[-1]])

    def test_every_graph_with_up_to_three_vertices(self):
        for n in (1, 2, 3):
            possible = list(product(range(n), repeat=2))
            for mask in range(1 << len(possible)):
                edges = [edge for i, edge in enumerate(possible) if mask >> i & 1]
                for destination in range(n):
                    good = [s for s in range(n) if self.check(n, edges, s, destination)]
                    self.assertEqual(sources_that_lead(n, edges, destination), good)

    def test_seeded_random_graphs(self):
        rng = random.Random(53)
        counts = {True: 0, False: 0}
        for _ in range(3000):
            n, edges = random_graph(rng, 7)
            destination = n - 1 if rng.random() < 0.7 else rng.randrange(n)
            good = []
            for source in range(n):
                answer = self.check(n, edges, source, destination)
                counts[answer] += 1
                if answer:
                    good.append(source)
            self.assertEqual(sources_that_lead(n, edges, destination), good)
        self.assertGreater(counts[True], 1000)
        self.assertGreater(counts[False], 1000)


class LargeInputTests(unittest.TestCase):
    def test_long_chain_has_no_recursion_limit(self):
        n = 50_000
        chain = [(i, i + 1) for i in range(n - 1)]
        self.assertTrue(leads_to_destination(n, chain, 0, n - 1))
        self.assertTrue(every_walk_visits(n, chain, 0, n - 1))
        self.assertIsNone(find_bad_walk(n, chain, 0, n - 1))
        self.assertEqual(len(sources_that_lead(n, chain, n - 1)), n)
        looped = chain + [(n - 2, 0)]
        self.assertFalse(leads_to_destination(n, looped, 0, n - 1))
        self.assertEqual(sources_that_lead(n, looped, n - 1), [n - 1])

    def test_exponentially_many_walks(self):
        # Each block 3i splits to 3i+1 and 3i+2, which join at 3i+3. There are 2**3000 walks.
        blocks = 3000
        edges = []
        for start in range(0, 3 * blocks, 3):
            edges += [(start, start + 1), (start, start + 2)]
            edges += [(start + 1, start + 3), (start + 2, start + 3)]
        n = 3 * blocks + 1
        self.assertTrue(leads_to_destination(n, edges, 0, n - 1))
        self.assertIsNone(find_bad_walk(n, edges, 0, n - 1))


if __name__ == "__main__":
    unittest.main()

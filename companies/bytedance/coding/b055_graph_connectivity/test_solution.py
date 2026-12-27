"""Tests for b055. Run with: practicebank test b055 --target solution"""

import random
import unittest

from solution import (
    ConnectivityStream,
    edges_until_connected,
    find_path,
    has_path,
    has_path_directed,
    has_path_union_find,
    solve,
)

# (n, edges, source, destination, expected). The first two are from the source.
EXAMPLES = [
    (3, [(0, 1), (1, 2), (2, 0)], 0, 2, True),
    (6, [(0, 1), (0, 2), (3, 5)], 0, 5, False),
    (1, [], 0, 0, True),
    (2, [], 0, 1, False),
    (4, [(3, 2), (2, 1), (1, 0)], 0, 3, True),
    (3, [(0, 1), (0, 1), (1, 1)], 0, 2, False),
]

FAR = 10 ** 9


def brute_distances(n, edges, directed=False):
    """Floyd-Warshall distances, which share no idea with BFS or union-find."""
    dist = [[0 if i == j else FAR for j in range(n)] for i in range(n)]
    for u, v in edges:
        if u != v:
            dist[u][v] = 1
            if not directed:
                dist[v][u] = 1
    for k in range(n):
        for i in range(n):
            for j in range(n):
                dist[i][j] = min(dist[i][j], dist[i][k] + dist[k][j])
    return dist


def random_graph(rng):
    n = rng.randint(1, 8)
    m = rng.randint(0, 10)
    edges = [(rng.randrange(n), rng.randrange(n)) for _ in range(m)]
    return n, edges


def to_text(n, edges, source, destination):
    lines = [f"{n} {len(edges)}"]
    lines += [f"{u} {v}" for u, v in edges]
    lines.append(f"{source} {destination}")
    return "\n".join(lines) + "\n"


class BaseProblemTest(unittest.TestCase):
    def test_examples(self):
        for n, edges, s, d, expected in EXAMPLES:
            with self.subTest(n=n, edges=edges, s=s, d=d):
                self.assertIs(has_path(n, edges, s, d), expected)
                self.assertIs(has_path_union_find(n, edges, s, d), expected)
                word = "true" if expected else "false"
                self.assertEqual(solve(to_text(n, edges, s, d)), word)

    def test_same_node_without_edges_in_a_larger_graph(self):
        self.assertIs(has_path(4, [(0, 1)], 3, 3), True)
        self.assertIs(has_path_union_find(4, [(0, 1)], 3, 3), True)

    def test_first_and_last_labels(self):
        edges = [(0, 4), (4, 2)]
        self.assertIs(has_path(5, edges, 2, 0), True)
        self.assertIs(has_path(5, edges, 0, 3), False)

    def test_input_is_unchanged_and_lists_are_accepted(self):
        edges = [[0, 1], [1, 2]]
        self.assertIs(has_path(3, edges, 0, 2), True)
        self.assertEqual(edges, [[0, 1], [1, 2]])

    def test_random_against_brute_force(self):
        rng = random.Random(55)
        for _ in range(600):
            n, edges = random_graph(rng)
            dist = brute_distances(n, edges)
            for s in range(n):
                for d in range(n):
                    expected = dist[s][d] < FAR
                    self.assertIs(has_path(n, edges, s, d), expected)
                    self.assertIs(has_path_union_find(n, edges, s, d), expected)

    def test_full_size_chain(self):
        # Deep enough to break a recursive DFS at Python's default limit.
        n = 200_000
        chain = [(i, i + 1) for i in range(n - 1)]
        self.assertIs(has_path(n, chain, 0, n - 1), True)
        self.assertIs(has_path_union_find(n, chain, 0, n - 1), True)
        broken = chain[: n // 2] + chain[n // 2 + 1:]
        self.assertIs(has_path(n, broken, 0, n - 1), False)
        self.assertIs(has_path_union_find(n, broken, 0, n - 1), False)

    def test_many_copies_of_edges_and_self_loops(self):
        # The number of edges is at its limit, and the last edge alone decides the answer.
        m = 200_000
        edges = [(0, 1), (1, 0), (1, 1), (0, 0)] * (m // 4)
        self.assertIs(has_path(4, edges, 0, 3), False)
        self.assertIs(has_path_union_find(4, edges, 0, 3), False)
        edges[-1] = (3, 1)
        self.assertIs(has_path(4, edges, 0, 3), True)
        self.assertIs(has_path_union_find(4, edges, 0, 3), True)

    def test_merges_must_join_the_two_roots(self):
        # Each new edge names nodes that are not the roots of their sets.
        edges = [(0, 1), (2, 3), (1, 3), (4, 5), (6, 7), (5, 7), (3, 7)]
        for s in range(8):
            for d in range(8):
                self.assertIs(has_path_union_find(8, edges, s, d), True)
                self.assertIs(has_path_union_find(8, edges[:-1], s, d), (s < 4) == (d < 4))

    def test_full_size_star(self):
        n = 200_000
        star = [(0, i) for i in range(1, n)]
        self.assertIs(has_path(n, star, 1, n - 1), True)


class ValidationTest(unittest.TestCase):
    FUNCTIONS = (
        has_path,
        has_path_union_find,
        find_path,
        edges_until_connected,
        has_path_directed,
    )

    def assert_all_reject(self, n, edges, s, d):
        for function in self.FUNCTIONS:
            with self.subTest(function=function.__name__, n=n, edges=edges, s=s, d=d):
                with self.assertRaises(ValueError):
                    function(n, edges, s, d)

    def test_bad_edge_labels(self):
        for bad in (-1, 3, True, 1.0, "1", None):
            self.assert_all_reject(3, [(0, bad)], 0, 2)
            self.assert_all_reject(3, [(bad, 0)], 0, 2)

    def test_bad_query_labels(self):
        for bad in (-1, 3, False, 0.0, "0"):
            self.assert_all_reject(3, [(0, 1)], bad, 2)
            self.assert_all_reject(3, [(0, 1)], 2, bad)

    def test_bad_n(self):
        for bad in (0, -2, True, 2.0):
            self.assert_all_reject(bad, [], 0, 0)

    def test_edges_are_checked_when_the_nodes_are_equal(self):
        for function in (has_path, has_path_union_find, find_path, has_path_directed):
            with self.assertRaises(ValueError):
                function(3, [(0, -1)], 1, 1)

    def test_edge_must_have_two_endpoints(self):
        self.assert_all_reject(3, [(0, 1, 2)], 0, 2)
        self.assert_all_reject(3, [(0,)], 0, 2)

    def test_stream_rejects_bad_labels(self):
        stream = ConnectivityStream(3)
        for bad in (-1, 3, True):
            with self.assertRaises(ValueError):
                stream.add_edge(0, bad)
            with self.assertRaises(ValueError):
                stream.connected(bad, 0)
        self.assertEqual(stream.component_count, 3)
        with self.assertRaises(ValueError):
            ConnectivityStream(0)


class TextFormatTest(unittest.TestCase):
    def test_source_example_as_text(self):
        self.assertEqual(solve("3 3\n0 1\n1 2\n2 0\n0 2\n"), "true")

    def test_no_edges_and_extra_whitespace(self):
        self.assertEqual(solve("2 0\n0 1"), "false")
        self.assertEqual(solve("  2 0 \r\n\n 1 1 \n\n"), "true")

    def test_multi_digit_labels(self):
        self.assertEqual(solve("12 1\n10 11\n11 10\n"), "true")
        self.assertEqual(solve("12 1\n10 11\n1 0\n"), "false")

    def test_malformed_text(self):
        bad_inputs = [
            "",
            "3",
            "3 0",                 # no query
            "3 1\n0 1\n0",         # half a query
            "3 1\n0 1\n0 2\n1",    # extra number
            "3 2\n0 1\n0 2",       # one edge is missing
            "3 1\n0 -1\n0 2",      # minus sign
            "3 1\n0 +1\n0 2",
            "3 1\n0 1.0\n0 2",
            "3 1\n0 \u0661\n0 1",  # Arabic-Indic digit one
            "3 1\n0 \u00b2\n0 1",  # superscript two
            "3 1\n0 3\n0 1",       # label equal to n
            "0 0\n0 0",
        ]
        for text in bad_inputs:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class FindPathTest(unittest.TestCase):
    def test_example(self):
        edges = [(0, 1), (1, 2), (2, 3), (0, 4), (4, 3)]
        self.assertEqual(find_path(5, edges, 0, 3), [0, 4, 3])

    def test_same_node_and_no_path(self):
        self.assertEqual(find_path(3, [(0, 1)], 2, 2), [2])
        self.assertIsNone(find_path(3, [(0, 1)], 0, 2))

    def test_source_zero_is_not_mistaken_for_undiscovered(self):
        self.assertEqual(find_path(3, [(0, 1), (1, 2)], 0, 2), [0, 1, 2])
        self.assertEqual(find_path(3, [(0, 1), (1, 2)], 2, 0), [2, 1, 0])

    def test_random_paths_are_valid_and_shortest(self):
        rng = random.Random(1971)
        for _ in range(400):
            n, edges = random_graph(rng)
            dist = brute_distances(n, edges)
            steps = set(edges) | {(v, u) for u, v in edges}
            for s in range(n):
                for d in range(n):
                    path = find_path(n, edges, s, d)
                    if dist[s][d] >= FAR:
                        self.assertIsNone(path)
                        continue
                    self.assertEqual((path[0], path[-1]), (s, d))
                    self.assertEqual(len(path) - 1, dist[s][d])
                    for step in zip(path, path[1:]):
                        self.assertIn(step, steps)


class StreamTest(unittest.TestCase):
    def test_example(self):
        stream = ConnectivityStream(4)
        self.assertIs(stream.add_edge(0, 1), True)
        self.assertIs(stream.add_edge(2, 3), True)
        self.assertIs(stream.connected(0, 3), False)
        self.assertIs(stream.add_edge(1, 2), True)
        self.assertIs(stream.connected(0, 3), True)

    def test_repeats_and_self_loops_do_not_merge(self):
        stream = ConnectivityStream(3)
        self.assertEqual(stream.component_count, 3)
        self.assertIs(stream.add_edge(1, 1), False)
        self.assertIs(stream.add_edge(0, 1), True)
        self.assertIs(stream.add_edge(1, 0), False)
        self.assertEqual(stream.component_count, 2)

    def test_random_interleaving(self):
        rng = random.Random(7)
        for _ in range(150):
            n, edges = random_graph(rng)
            stream = ConnectivityStream(n)
            for count, (u, v) in enumerate(edges, start=1):
                stream.add_edge(u, v)
                dist = brute_distances(n, edges[:count])
                for a in range(n):
                    for b in range(n):
                        self.assertIs(stream.connected(a, b), dist[a][b] < FAR)
                components = {tuple(x < FAR for x in row) for row in dist}
                self.assertEqual(stream.component_count, len(components))


class EdgesUntilConnectedTest(unittest.TestCase):
    def test_example_and_edge_cases(self):
        edges = [(0, 1), (2, 3), (1, 2), (0, 3)]
        self.assertEqual(edges_until_connected(4, edges, 0, 3), 3)
        self.assertEqual(edges_until_connected(4, edges, 1, 0), 1)
        self.assertEqual(edges_until_connected(4, edges, 2, 2), 0)
        self.assertIsNone(edges_until_connected(5, edges, 0, 4))
        self.assertIsNone(edges_until_connected(2, [], 0, 1))

    def test_stops_reading_at_the_connecting_edge(self):
        def stream():
            yield (0, 1)
            yield (1, 2)
            raise AssertionError("read past the connecting edge")

        self.assertEqual(edges_until_connected(3, stream(), 0, 2), 2)

    def test_random_against_prefixes(self):
        rng = random.Random(3)
        for _ in range(200):
            n, edges = random_graph(rng)
            s, d = rng.randrange(n), rng.randrange(n)
            expected = None
            for count in range(len(edges) + 1):
                if brute_distances(n, edges[:count])[s][d] < FAR:
                    expected = count
                    break
            self.assertEqual(edges_until_connected(n, edges, s, d), expected)


class DirectedTest(unittest.TestCase):
    def test_example(self):
        edges = [(0, 1), (1, 2)]
        self.assertIs(has_path_directed(3, edges, 0, 2), True)
        self.assertIs(has_path_directed(3, edges, 2, 0), False)
        self.assertIs(has_path_directed(3, edges, 2, 2), True)

    def test_shared_target_does_not_connect_the_sources(self):
        edges = [(0, 2), (1, 2)]
        self.assertIs(has_path_directed(3, edges, 0, 1), False)
        self.assertIs(has_path(3, edges, 0, 1), True)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(400):
            n, edges = random_graph(rng)
            dist = brute_distances(n, edges, directed=True)
            for s in range(n):
                for d in range(n):
                    self.assertIs(has_path_directed(n, edges, s, d), dist[s][d] < FAR)


if __name__ == "__main__":
    unittest.main()

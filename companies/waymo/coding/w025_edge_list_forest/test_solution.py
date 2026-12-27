"""Tests for w025. The brute force below follows the definition of a forest."""

import itertools
import random
import unittest

from solution import count_trees, first_bad_edge, is_forest, is_forest_second_method

# (name, edges, is_forest, count_trees, first_bad_edge)
EXAMPLES = [
    ("one tree", [("a", "b"), ("a", "c"), ("b", "d")], True, 1, None),
    ("two trees", [("a", "b"), ("x", "y")], True, 2, None),
    ("two parents", [("a", "c"), ("b", "c")], False, None, 1),
    ("self-loop", [("a", "a")], False, None, 0),
    ("longer cycle", [("a", "b"), ("b", "c"), ("c", "a")], False, None, 2),
    ("duplicate edge", [("a", "b"), ("a", "b")], False, None, 1),
    ("empty", [], True, 0, None),
    ("tree beside cycle", [("r", "s"), ("a", "b"), ("b", "a")], False, None, 2),
    ("child edges first", [("c", "d"), ("b", "c"), ("a", "b")], True, 1, None),
]


def brute_roots(edges):
    """Return the nodes that no edge names as a child."""
    nodes = {label for edge in edges for label in edge}
    return {n for n in nodes if all(child != n for _, child in edges)}


def brute_is_forest(edges):
    """Count directed walks from all roots. A forest gives each node exactly one."""
    nodes = {label for edge in edges for label in edge}
    current = {n: 0 for n in nodes}
    for root in brute_roots(edges):
        current[root] = 1
    total = dict(current)
    # A walk of at most len(nodes) edges is long enough to go around any cycle.
    for _ in range(len(nodes)):
        following = {n: 0 for n in nodes}
        for parent, child in edges:
            following[child] += current[parent]
        current = following
        for n in nodes:
            total[n] += current[n]
    return all(count == 1 for count in total.values())


def brute_first_bad(edges):
    """Test every prefix from the shortest to the longest."""
    for end in range(1, len(edges) + 1):
        if not brute_is_forest(edges[:end]):
            return end - 1
    return None


class ForestTest(unittest.TestCase):
    def check(self, edges):
        expected = brute_is_forest(edges)
        self.assertIs(is_forest(edges), expected, edges)
        self.assertIs(is_forest_second_method(edges), expected, edges)
        self.assertEqual(first_bad_edge(edges), brute_first_bad(edges), edges)
        trees = len(brute_roots(edges)) if expected else None
        self.assertEqual(count_trees(edges), trees, edges)

    def test_examples(self):
        for name, edges, forest, trees, bad in EXAMPLES:
            with self.subTest(name):
                self.assertIs(is_forest(edges), forest)
                self.assertIs(is_forest_second_method(edges), forest)
                self.assertEqual(count_trees(edges), trees)
                self.assertEqual(first_bad_edge(edges), bad)
                self.assertIs(brute_is_forest(edges), forest)

    def test_two_node_cycle(self):
        self.check([("a", "b"), ("b", "a")])

    def test_diamond_has_two_paths(self):
        self.check([("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")])

    def test_tail_below_a_cycle(self):
        self.check([("c", "tail"), ("a", "b"), ("b", "c"), ("c", "a")])

    def test_two_trees_joined_at_their_roots(self):
        self.check([("a", "b"), ("x", "y"), ("a", "x")])

    def test_cycle_closed_through_a_tree_root(self):
        # The last edge gives the root its first parent, so only the cycle
        # check can reject it.
        self.check([("a", "b"), ("a", "c"), ("c", "d"), ("d", "a")])

    def test_second_parent_from_another_tree(self):
        self.check([("a", "b"), ("x", "y"), ("x", "b")])
        self.check([("a", "b"), ("x", "y"), ("b", "x"), ("y", "a")])

    def test_wide_star_with_a_late_error(self):
        star = [("hub", str(i)) for i in range(50_000)]
        self.assertEqual(count_trees(star), 1)
        self.assertEqual(first_bad_edge(star + [("7", "hub")]), 50_000)
        self.assertEqual(first_bad_edge(star + [("7", "8")]), 50_000)
        self.assertFalse(is_forest_second_method(star + [("7", "hub")]))

    def test_labels_are_compared_exactly(self):
        self.assertEqual(count_trees([("a", "b"), ("A", "B")]), 2)
        self.assertTrue(is_forest([("a", "b"), ("c", "b ")]))
        self.assertTrue(is_forest([("0", "-1"), ("-1", "\u00e9")]))

    def test_extra_nodes(self):
        self.assertEqual(count_trees([], ["a"]), 1)
        self.assertEqual(count_trees([], ["a", "a", "b"]), 2)
        self.assertEqual(count_trees([("a", "b")], ["a", "b", "z"]), 2)
        self.assertIsNone(count_trees([("a", "a")], ["z"]))

    def test_malformed_input(self):
        bad_edges = [
            "ab", ("a",), ("a", "b", "c"), (), None, 5,
            ("", "b"), ("a", ""), (None, "b"), ("a", None), (-1, "b"), ("a", 0),
        ]
        functions = (is_forest, is_forest_second_method, count_trees, first_bad_edge)
        for function in functions:
            for bad in bad_edges:
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function([bad])
                    # A bad edge still raises after the forest is already broken.
                    with self.assertRaises(ValueError):
                        function([("a", "a"), bad])
        for label in ("", None, -1):
            with self.assertRaises(ValueError):
                count_trees([], [label])
            with self.assertRaises(ValueError):
                count_trees([("a", "a")], [label])

    def test_lists_and_iterators_are_accepted_and_input_is_unchanged(self):
        edges = [["a", "b"], ["b", "c"]]
        self.assertTrue(is_forest(edges))
        self.assertTrue(is_forest_second_method(iter(edges)))
        self.assertEqual(count_trees(iter(edges)), 1)
        self.assertEqual(edges, [["a", "b"], ["b", "c"]])

    def test_every_small_graph(self):
        pairs = list(itertools.product("abc", repeat=2))
        for size in range(5):
            for edges in itertools.product(pairs, repeat=size):
                self.check(list(edges))

    def test_random_graphs(self):
        rng = random.Random(25)
        seen = {True: 0, False: 0}
        for _ in range(3000):
            labels = [f"n{i}" for i in range(rng.randint(2, 9))]
            # Build a forest: each node may take an earlier node as its parent.
            edges = [
                (labels[rng.randrange(i)], labels[i])
                for i in range(1, len(labels))
                if rng.random() < 0.8
            ]
            if rng.random() < 0.6:  # One extra edge often breaks it.
                edges.append((rng.choice(labels), rng.choice(labels)))
            rng.shuffle(edges)
            self.check(edges)
            seen[brute_is_forest(edges)] += 1
        self.assertGreater(min(seen.values()), 500)

    def test_deep_path_and_deep_cycle(self):
        n = 100_000
        path = [(str(i), str(i + 1)) for i in range(n)]
        for edges in (path, path[::-1]):
            self.assertTrue(is_forest(edges))
            self.assertTrue(is_forest_second_method(edges))
            self.assertEqual(count_trees(edges), 1)
        cycle = path + [(str(n), "0")]
        self.assertEqual(first_bad_edge(cycle), n)
        self.assertFalse(is_forest_second_method(cycle))


if __name__ == "__main__":
    unittest.main()

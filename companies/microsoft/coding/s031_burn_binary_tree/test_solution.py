import random
import tracemalloc
import unittest

from solution import (
    Node,
    build_tree,
    burn_time,
    burn_time_by_value,
    burn_time_from_values,
    burn_time_small_memory,
)

WITH_PARENTS = (burn_time, burn_time_small_memory)
SOURCE = [1, 5, 3, None, 4, 10, 6, 9, 2]


def link(size, edges, vals=None, parents=True):
    """Make nodes and join them with (parent, side, child) index edges."""
    vals = list(range(1, size + 1)) if vals is None else vals
    nodes = [Node(v) for v in vals]
    for parent, side, child in edges:
        setattr(nodes[parent], side, nodes[child])
        if parents:
            nodes[child].parent = nodes[parent]
    return nodes


def random_edges(rng, size):
    free = [(0, "left"), (0, "right")]
    edges = []
    for child in range(1, size):
        parent, side = free.pop(rng.randrange(len(free)))
        edges.append((parent, side, child))
        free += [(child, "left"), (child, "right")]
    return edges


def chain_edges(size, sides):
    return [(i - 1, sides[i % len(sides)], i) for i in range(1, size)]


def brute(size, edges, start):
    """Replay the fire second by second over the plain edge list."""
    burning, seconds = {start}, 0
    while len(burning) < size:
        fresh = set()
        for a, _, b in edges:
            if a in burning:
                fresh.add(b)
            if b in burning:
                fresh.add(a)
        burning |= fresh
        seconds += 1
    return seconds


class TestExamples(unittest.TestCase):
    def check(self, values, target, expected):
        self.assertEqual(burn_time_from_values(values, target), expected)
        self.assertEqual(burn_time_by_value(build_tree(values), target), expected)

    def test_source_example(self):
        self.check(SOURCE, 3, 4)

    def test_single_node(self):
        self.check([7], 7, 0)

    def test_root_and_leaf(self):
        self.check([1, 2, 3, 4, 5], 1, 2)
        self.check([1, 2, 3, 4, 5], 4, 3)

    def test_chain(self):
        self.check([1, 2, None, 3, None, 4], 3, 2)
        self.check([1, 2, None, 3, None, 4], 1, 3)
        self.check([1, 2, None, 3, None, 4], 4, 3)

    def test_two_nodes(self):
        for target in (1, 2):
            self.check([1, 2], target, 1)
            self.check([1, None, 2], target, 1)


class TestNodeForms(unittest.TestCase):
    def test_node_input(self):
        # Root 0, children 1 and 2, and node 3 below node 2.
        nodes = link(4, [(0, "left", 1), (0, "right", 2), (2, "left", 3)])
        for solve in WITH_PARENTS:
            self.assertEqual([solve(n) for n in nodes], [2, 3, 2, 3], solve.__name__)

    def test_equal_values_are_different_nodes(self):
        nodes = link(3, [(0, "left", 1), (1, "left", 2)], vals=[5, 5, 5])
        for solve in WITH_PARENTS:
            self.assertEqual([solve(n) for n in nodes], [2, 1, 2])

    def test_none_target(self):
        for solve in WITH_PARENTS:
            with self.assertRaises(ValueError):
                solve(None)

    def test_tree_is_unchanged(self):
        rng = random.Random(5)
        nodes = link(40, random_edges(rng, 40))
        before = [(n.val, n.left, n.right, n.parent) for n in nodes]
        for node in nodes:
            burn_time(node)
            burn_time_small_memory(node)
            burn_time_by_value(nodes[0], node.val)
        self.assertEqual(before, [(n.val, n.left, n.right, n.parent) for n in nodes])


class TestStandardForm(unittest.TestCase):
    def test_wrong_parent_links_are_not_read(self):
        nodes = link(3, [(0, "left", 1), (1, "right", 2)], parents=False)
        for node in nodes:
            node.parent = nodes[2]
        self.assertEqual([burn_time_by_value(nodes[0], v) for v in (1, 2, 3)], [2, 1, 2])

    def test_errors(self):
        with self.assertRaises(ValueError):
            burn_time_by_value(None, 1)
        with self.assertRaises(ValueError):
            burn_time_by_value(build_tree(SOURCE), 99)
        repeated = link(3, [(0, "left", 1), (0, "right", 2)], vals=[1, 2, 2])
        with self.assertRaises(ValueError):
            burn_time_by_value(repeated[0], 2)


class TestArray(unittest.TestCase):
    def test_links(self):
        root = build_tree(SOURCE)
        four = root.left.right
        self.assertIsNone(root.parent)
        self.assertIsNone(root.left.left)
        self.assertEqual([four.val, four.left.val, four.right.val], [4, 9, 2])
        self.assertIs(four.right.parent, four)
        self.assertIs(four.parent, root.left)

    def test_trailing_nulls(self):
        self.assertEqual(burn_time_from_values([1, 2, None, None, None, None, None], 2), 1)

    def test_bad_arrays(self):
        for values in ([], [None], [None, 1], [1, None, None, 2], [1, 2, 2]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                build_tree(values)

    def test_missing_target(self):
        with self.assertRaises(ValueError):
            burn_time_from_values(SOURCE, 99)


class TestRandomAndLarge(unittest.TestCase):
    def test_random_against_brute_force(self):
        rng = random.Random(31)
        for _ in range(400):
            size = rng.randint(1, 14)
            edges = random_edges(rng, size)
            vals = rng.sample(range(1, 100), size)
            nodes = link(size, edges, vals)
            bare = link(size, edges, vals, parents=False)
            for start in range(size):
                expected = brute(size, edges, start)
                for solve in WITH_PARENTS:
                    self.assertEqual(solve(nodes[start]), expected, (edges, start))
                self.assertEqual(
                    burn_time_by_value(bare[0], vals[start]), expected, (edges, start)
                )

    def test_deep_chains(self):
        size = 100000
        for sides in (["left"], ["right"], ["left", "right"]):
            nodes = link(size, chain_edges(size, sides))
            for start, expected in ((0, 99999), (size - 1, 99999), (30000, 69999)):
                for solve in WITH_PARENTS:
                    self.assertEqual(solve(nodes[start]), expected)
                self.assertEqual(burn_time_by_value(nodes[0], start + 1), expected)

    def test_small_memory_uses_little_memory(self):
        size = 20000
        nodes = link(size, random_edges(random.Random(8), size))
        expected = burn_time(nodes[-1])
        tracemalloc.start()
        try:
            result = burn_time_small_memory(nodes[-1])
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(result, expected)
        self.assertLess(peak, 5000)


class TestAdversarial(unittest.TestCase):
    def test_zero_and_negative_labels(self):
        # A label of 0 is a real node, so a truth test on values would drop it.
        cases = (
            ([-1, 0, -2, None, None, 5], 0, 3),
            ([-1, 0, -2], -1, 1),
            ([-1, 0, -2], -2, 2),
            ([-1, 0, 5], 5, 2),
        )
        for tree, target, expected in cases:
            self.assertEqual(burn_time_from_values(tree, target), expected)
            self.assertEqual(burn_time_by_value(build_tree(tree), target), expected)

    def test_longest_way_turns_below_the_root(self):
        # Root 0 has child 1. Node 1 holds the start 2 and a chain 3, 4, 5, 6.
        edges = [(0, "left", 1), (1, "left", 2), (1, "right", 3)]
        edges += [(i, "left", i + 1) for i in range(3, 6)]
        nodes = link(7, edges)
        for solve in WITH_PARENTS:
            self.assertEqual(solve(nodes[2]), 5)
            self.assertEqual(solve(nodes[6]), 5)
        self.assertEqual(burn_time_by_value(nodes[0], 3), 5)

    def test_repeated_labels_elsewhere_do_not_matter(self):
        nodes = link(4, [(0, "left", 1), (0, "right", 2), (2, "right", 3)],
                     vals=[8, 1, 8, 8])
        self.assertEqual(burn_time_by_value(nodes[0], 1), 3)


if __name__ == "__main__":
    unittest.main()

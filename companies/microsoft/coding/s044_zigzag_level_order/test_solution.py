"""Tests for s044. The random tests compare against a sort by path from the root."""

import random
import unittest
from itertools import islice

from solution import (
    NaryNode,
    TreeNode,
    zigzag_from_array,
    zigzag_level_order,
    zigzag_level_order_alternate,
    zigzag_level_order_nary,
    zigzag_values,
)

EXAMPLES = [
    ([3, 9, 20, None, None, 15, 7], [[3], [20, 9], [15, 7]]),
    ([1, 2, 3, 4, 5, 6, 7, 8], [[1], [3, 2], [4, 5, 6, 7], [8]]),
    ([1, 2, 3, 4, None, None, 5], [[1], [3, 2], [4, 5]]),
    ([1, 2, 3, 4, 5, None, None, None, None, 6, 7], [[1], [3, 2], [4, 5], [7, 6]]),
    ([], []),
]


def T(val, left=None, right=None):
    return TreeNode(val, left, right)


def N(val, *children):
    return NaryNode(val, list(children))


def example_trees():
    """The trees of EXAMPLES, built by hand in the same order."""
    return [
        T(3, T(9), T(20, T(15), T(7))),
        T(1, T(2, T(4, T(8)), T(5)), T(3, T(6), T(7))),
        T(1, T(2, T(4)), T(3, None, T(5))),
        T(1, T(2, T(4), T(5, T(6), T(7))), T(3)),
        None,
    ]


def binary_children(node):
    return [(0, node.left), (1, node.right)]


def nary_children(node):
    return list(enumerate(node.children))


def brute(root, children_of):
    """Sort all nodes by path, group them by depth, and flip every odd depth."""
    records = []
    stack = [] if root is None else [((), root)]
    while stack:
        path, node = stack.pop()
        records.append((path, node.val))
        for side, child in children_of(node):
            if child is not None:
                stack.append((path + (side,), child))
    levels = []
    for depth in range(max((len(path) for path, _ in records), default=-1) + 1):
        level = sorted((r for r in records if len(r[0]) == depth), key=lambda r: r[0])
        values = [value for _, value in level]
        levels.append(values[::-1] if depth % 2 else values)
    return levels


def random_tree(rng, size, bound):
    """Attach each new node to a random free slot."""
    if size == 0:
        return None
    root = T(rng.randint(-bound, bound))
    slots = [(root, "left"), (root, "right")]
    for _ in range(size - 1):
        parent, side = slots.pop(rng.randrange(len(slots)))
        node = T(rng.randint(-bound, bound))
        setattr(parent, side, node)
        slots += [(node, "left"), (node, "right")]
    return root


def random_nary(rng, size):
    if size == 0:
        return None
    nodes = [N(rng.randint(-9, 9))]
    for _ in range(size - 1):
        node = N(rng.randint(-9, 9))
        children = rng.choice(nodes).children
        children.insert(rng.randint(0, len(children)), node)
        nodes.append(node)
    return nodes[0]


def to_array(root):
    """Write a tree in the compact level-order format, with trailing nulls kept."""
    out, queue = [], [root]
    for node in queue:
        out.append(None if node is None else node.val)
        if node is not None:
            queue += [node.left, node.right]
    return out


def left_chain(size):
    root = None
    for value in range(size - 1, -1, -1):
        root = T(value, root)
    return root


class TestBase(unittest.TestCase):
    def test_examples_as_nodes(self):
        for root, (_, expected) in zip(example_trees(), EXAMPLES):
            with self.subTest(expected=expected):
                self.assertEqual(zigzag_level_order(root), expected)

    def test_single_node(self):
        self.assertEqual(zigzag_level_order(T(0)), [[0]])

    def test_order_ignores_values(self):
        self.assertEqual(zigzag_level_order(T(5, T(9), T(1))), [[5], [1, 9]])

    def test_duplicates_are_kept(self):
        self.assertEqual(zigzag_level_order(T(1, T(1), T(1, T(1)))), [[1], [1, 1], [1]])

    def test_tree_is_unchanged_and_calls_repeat(self):
        root = example_trees()[1]
        before = to_array(root)
        first = zigzag_level_order(root)
        self.assertEqual(zigzag_level_order(root), first)
        self.assertEqual(to_array(root), before)

    def test_deep_chain(self):
        size = 50_000
        self.assertEqual(zigzag_level_order(left_chain(size)), [[v] for v in range(size)])


class TestAdversarial(unittest.TestCase):
    def test_gaps_do_not_change_the_direction(self):
        # Each level has one or two nodes, and they sit under different sides.
        root = T(0, T(-1, None, T(-3, T(-5))), T(-2, T(-4, None, T(-6))))
        expected = [[0], [-2, -1], [-3, -4], [-6, -5]]
        self.assertEqual(zigzag_level_order(root), expected)
        self.assertEqual(list(zigzag_values(root)), sum(expected, []))

    def test_full_tree_with_a_wide_last_level(self):
        depth = 12
        expected = []
        for level in range(depth):
            values = list(range(2**level, 2 ** (level + 1)))
            expected.append(values[::-1] if level % 2 else values)
        self.assertEqual(zigzag_from_array(range(1, 2**depth)), expected)

    def test_mirrored_tree_reverses_every_level(self):
        def mirror(node):
            return None if node is None else T(node.val, mirror(node.right), mirror(node.left))

        rng = random.Random(7)
        for _ in range(200):
            root = random_tree(rng, rng.randint(0, 30), 3)
            expected = [level[::-1] for level in zigzag_level_order(root)]
            self.assertEqual(zigzag_level_order(mirror(root)), expected)
            self.assertEqual(zigzag_level_order_alternate(mirror(root)), expected)

    def test_deep_path_that_turns_at_every_node(self):
        size = 20_000
        root = None
        for value in range(size - 1, -1, -1):
            root = T(value, root) if value % 2 else T(value, None, root)
        expected = [[value] for value in range(size)]
        for solve in (zigzag_level_order, zigzag_level_order_alternate):
            with self.subTest(solve=solve.__name__):
                self.assertEqual(solve(root), expected)

    def test_nary_level_that_mixes_leaves_and_parents(self):
        root = N(0, N(1), N(2, N(5), N(0)), N(3), N(4, N(6)))
        self.assertEqual(zigzag_level_order_nary(root), [[0], [4, 3, 2, 1], [5, 0, 6]])


class TestArray(unittest.TestCase):
    def test_examples(self):
        for values, expected in EXAMPLES:
            with self.subTest(values=values):
                self.assertEqual(zigzag_from_array(values), expected)

    def test_empty_forms(self):
        self.assertEqual(zigzag_from_array([None]), [])
        self.assertEqual(zigzag_from_array([None, None, None]), [])

    def test_trailing_nulls(self):
        self.assertEqual(zigzag_from_array([1, 2, None, None, None, None, None]), [[1], [2]])

    def test_zero_is_a_real_value(self):
        self.assertEqual(zigzag_from_array([0, 0, 0]), [[0], [0, 0]])

    def test_orphan_value(self):
        for values in ([None, 1], [1, None, None, 2], [1, 2, None, None, None, 3]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                zigzag_from_array(values)


class TestAlternate(unittest.TestCase):
    def test_examples(self):
        for root, (_, expected) in zip(example_trees(), EXAMPLES):
            with self.subTest(expected=expected):
                self.assertEqual(zigzag_level_order_alternate(root), expected)

    def test_empty_and_single(self):
        self.assertEqual(zigzag_level_order_alternate(None), [])
        self.assertEqual(zigzag_level_order_alternate(T(0)), [[0]])

    def test_one_sided_trees(self):
        left = T(1, T(2, T(3, T(4))))
        right = T(1, None, T(2, None, T(3, None, T(4))))
        for root in (left, right):
            for solve in (zigzag_level_order, zigzag_level_order_alternate):
                with self.subTest(solve=solve.__name__):
                    self.assertEqual(solve(root), [[1], [2], [3], [4]])

    def test_third_level_order(self):
        # The third level is the first one that a fixed push order gets wrong.
        root = T(1, T(2, T(4), T(5)), T(3, T(6), T(7)))
        self.assertEqual(zigzag_level_order_alternate(root), [[1], [3, 2], [4, 5, 6, 7]])

    def test_tree_is_unchanged_and_calls_repeat(self):
        root = example_trees()[1]
        before = to_array(root)
        first = zigzag_level_order_alternate(root)
        self.assertEqual(zigzag_level_order_alternate(root), first)
        self.assertEqual(to_array(root), before)

    def test_deep_chain(self):
        size = 50_000
        self.assertEqual(zigzag_level_order_alternate(left_chain(size)), [[v] for v in range(size)])


class TestStream(unittest.TestCase):
    def test_examples(self):
        for root, (_, expected) in zip(example_trees(), EXAMPLES):
            with self.subTest(expected=expected):
                self.assertEqual(list(zigzag_values(root)), sum(expected, []))

    def test_is_an_iterator(self):
        stream = zigzag_values(example_trees()[0])
        self.assertEqual(next(stream), 3)
        self.assertEqual(next(stream), 20)
        self.assertEqual(list(stream), [9, 15, 7])

    def test_two_streams_are_independent(self):
        root = example_trees()[0]
        first, second = zigzag_values(root), zigzag_values(root)
        self.assertEqual(list(islice(first, 3)), [3, 20, 9])
        self.assertEqual(list(second), [3, 20, 9, 15, 7])
        self.assertEqual(list(first), [15, 7])

    def test_deep_chain(self):
        self.assertEqual(list(zigzag_values(left_chain(50_000))), list(range(50_000)))


class TestNary(unittest.TestCase):
    def test_example(self):
        root = N(1, N(2, N(5), N(6)), N(3), N(4, N(7)))
        self.assertEqual(zigzag_level_order_nary(root), [[1], [4, 3, 2], [5, 6, 7]])

    def test_empty_and_single(self):
        self.assertEqual(zigzag_level_order_nary(None), [])
        self.assertEqual(zigzag_level_order_nary(N(4)), [[4]])

    def test_none_child(self):
        for root in (N(1, None), N(1, N(2), N(3, N(4), None))):
            with self.assertRaises(ValueError):
                zigzag_level_order_nary(root)

    def test_deep_chain(self):
        root = N(4999)
        for value in range(4998, -1, -1):
            root = N(value, root)
        self.assertEqual(zigzag_level_order_nary(root), [[v] for v in range(5000)])


class TestRandom(unittest.TestCase):
    def test_binary(self):
        rng = random.Random(48)
        for _ in range(1500):
            root = random_tree(rng, rng.randint(0, 40), rng.choice([1, 100]))
            expected = brute(root, binary_children)
            self.assertEqual(zigzag_level_order(root), expected)
            self.assertEqual(zigzag_level_order_alternate(root), expected)
            self.assertEqual(zigzag_from_array(to_array(root)), expected)
            self.assertEqual(list(zigzag_values(root)), sum(expected, []))

    def test_nary(self):
        rng = random.Random(103)
        for _ in range(1000):
            root = random_nary(rng, rng.randint(0, 40))
            self.assertEqual(zigzag_level_order_nary(root), brute(root, nary_children))


if __name__ == "__main__":
    unittest.main()

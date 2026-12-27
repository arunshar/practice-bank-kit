"""Tests for a125: Maximum sum BST in a binary tree."""

import random
import unittest

from solution import (
    TreeNode,
    largest_bst_size,
    max_sum_bst,
    max_sum_bst_subtree,
    max_sum_nonempty_bst,
)


def build(spec):
    """Build a tree from None, an int leaf, or a (value, left, right) tuple."""
    if spec is None:
        return None
    if isinstance(spec, tuple):
        value, left, right = spec
        return TreeNode(value, build(left), build(right))
    return TreeNode(spec)


# name: (tree, max sum, max sum with at least one node, largest size)
EXAMPLES = {
    "A": ((5, (9, 2, 12), (3, 1, 4)), 23, 23, 3),
    "B": ((10, (5, 2, 7), 15), 39, 39, 5),
    "C": ((-3, -8, None), 0, -8, 2),
    "D": ((2, -9, (6, 5, 8)), 19, 19, 5),
    "E": ((10, (5, 2, 12), 15), 19, 19, 3),
    "F": ((5, 5, None), 5, 5, 1),
}


def in_order(node):
    if node is None:
        return []
    return in_order(node.left) + [node.value] + in_order(node.right)


def nodes_children_first(node):
    if node is None:
        return []
    return nodes_children_first(node.left) + nodes_children_first(node.right) + [node]


def brute_force(root):
    """Return (node, values) for each BST subtree, checking each one from scratch."""
    found = []
    for node in nodes_children_first(root):
        values = in_order(node)
        if all(a < b for a, b in zip(values, values[1:])):
            found.append((node, values))
    return found


def random_tree(rng, size, low, high):
    """Build a random shape with random values."""
    if size == 0:
        return None
    left_size = rng.randrange(size)
    return TreeNode(
        rng.randint(low, high),
        random_tree(rng, left_size, low, high),
        random_tree(rng, size - 1 - left_size, low, high),
    )


def random_near_bst(rng, size):
    """Build a random BST, then overwrite up to two values."""
    values = sorted(rng.sample(range(-12, 13), size))

    def place(start, end):
        if start == end:
            return None
        middle = rng.randrange(start, end)
        return TreeNode(values[middle], place(start, middle), place(middle + 1, end))

    root = place(0, size)
    nodes = nodes_children_first(root)
    for _ in range(rng.randrange(3)):
        if nodes:
            rng.choice(nodes).value = rng.randint(-12, 12)
    return root


class ExampleTests(unittest.TestCase):
    def test_max_sum(self):
        for name, (spec, expected, _, _) in EXAMPLES.items():
            with self.subTest(name):
                self.assertEqual(max_sum_bst(build(spec)), expected)

    def test_nonempty(self):
        for name, (spec, _, expected, _) in EXAMPLES.items():
            with self.subTest(name):
                self.assertEqual(max_sum_nonempty_bst(build(spec)), expected)

    def test_size(self):
        for name, (spec, _, _, expected) in EXAMPLES.items():
            with self.subTest(name):
                self.assertEqual(largest_bst_size(build(spec)), expected)

    def test_subtree(self):
        root = build(EXAMPLES["D"][0])
        self.assertIs(max_sum_bst_subtree(root), root.right)
        self.assertIsNone(max_sum_bst_subtree(build(EXAMPLES["C"][0])))


class EdgeTests(unittest.TestCase):
    def test_empty_tree(self):
        self.assertEqual(max_sum_bst(None), 0)
        self.assertEqual(largest_bst_size(None), 0)
        self.assertIsNone(max_sum_bst_subtree(None))
        with self.assertRaises(ValueError):
            max_sum_nonempty_bst(None)

    def test_single_node(self):
        for value in (-4, 0, 7):
            with self.subTest(value):
                node = TreeNode(value)
                self.assertEqual(max_sum_bst(node), max(0, value))
                self.assertEqual(max_sum_nonempty_bst(node), value)
                self.assertEqual(largest_bst_size(node), 1)
                self.assertIs(max_sum_bst_subtree(node), node if value > 0 else None)

    def test_equal_value_on_each_side(self):
        for spec in ((5, 5, None), (5, None, 5)):
            with self.subTest(spec):
                self.assertEqual(max_sum_bst(build(spec)), 5)
                self.assertEqual(largest_bst_size(build(spec)), 1)

    def test_equal_value_deep_on_each_side(self):
        # The root equals the largest left value, then the smallest right value.
        self.assertEqual(max_sum_bst(build((7, (3, None, 7), None))), 10)
        self.assertEqual(max_sum_bst(build((7, None, (9, 7, None)))), 16)

    def test_deep_violation_on_the_right(self):
        # The 1 is a correct left child of 15 but is smaller than the root.
        self.assertEqual(max_sum_bst(build((10, 5, (15, 1, 20)))), 36)

    def test_broken_child_spoils_every_ancestor(self):
        # The subtree at 3 is not a BST, although 3 fits under 10 and 20.
        root = build((20, (10, (3, 4, None), None), None))
        self.assertEqual(max_sum_bst(root), 4)
        self.assertEqual(largest_bst_size(root), 1)

    def test_values_beyond_the_usual_range(self):
        big = 10**30
        self.assertEqual(max_sum_bst(build((0, -big, big + 1))), big + 1)

    def test_tie_returns_first_in_children_first_order(self):
        root = build((1, 6, 6))
        self.assertIs(max_sum_bst_subtree(root), root.left)
        # The whole tree also sums to 6, but its child is listed first.
        chain = build((0, None, 6))
        self.assertIs(max_sum_bst_subtree(chain), chain.right)

    def test_tie_prefers_left_over_depth(self):
        # The right 6 sits one level deeper, but the left subtree wins the tie.
        root = build((1, 6, (6, 6, None)))
        self.assertIs(max_sum_bst_subtree(root), root.left)

    def test_all_zero_and_zero_total(self):
        self.assertEqual(max_sum_bst(build((0, 0, 0))), 0)
        self.assertEqual(max_sum_nonempty_bst(build((0, -3, 3))), 3)
        self.assertEqual(max_sum_nonempty_bst(build((0, -3, None))), -3)
        self.assertIsNone(max_sum_bst_subtree(build((0, -3, None))))

    def test_tree_is_not_changed(self):
        root = build(EXAMPLES["A"][0])
        nodes = nodes_children_first(root)
        before = [(n, n.value, n.left, n.right) for n in nodes]
        max_sum_bst(root)
        max_sum_bst_subtree(root)
        after = [(n, n.value, n.left, n.right) for n in nodes_children_first(root)]
        self.assertEqual(before, after)


class ValidationTests(unittest.TestCase):
    functions = (
        max_sum_bst,
        max_sum_nonempty_bst,
        largest_bst_size,
        max_sum_bst_subtree,
    )

    def assert_all_reject(self, root):
        for function in self.functions:
            with self.subTest(function.__name__), self.assertRaises(ValueError):
                function(root)

    def test_values_that_are_not_integers(self):
        for bad in (None, "3", 1.5, float("nan"), True):
            self.assert_all_reject(TreeNode(4, TreeNode(bad)))

    def test_shared_child(self):
        shared = TreeNode(3)
        self.assert_all_reject(TreeNode(4, shared, shared))

    def test_cycle(self):
        root = TreeNode(4, TreeNode(2))
        root.left.left = root
        self.assert_all_reject(root)


class ScaleTests(unittest.TestCase):
    def test_long_chains(self):
        size = 40_000
        for side in ("left", "right"):
            with self.subTest(side):
                # The deepest node is made first, and each parent stays in order.
                values = range(1, size + 1)
                root = None
                for value in values if side == "left" else reversed(values):
                    parent = TreeNode(value)
                    setattr(parent, side, root)
                    root = parent
                self.assertEqual(max_sum_bst(root), size * (size + 1) // 2)
                self.assertEqual(largest_bst_size(root), size)
                self.assertIs(max_sum_bst_subtree(root), root)


    def test_long_zigzag_chain(self):
        # The path turns at every node: 1, 40000, 2, 39999, and so on.
        size = 40_000
        path = []
        low, high = 1, size
        while low <= high:
            path.append((low, "right"))
            if low < high:
                path.append((high, "left"))
            low, high = low + 1, high - 1
        root = None
        for value, side in reversed(path):
            parent = TreeNode(value)
            setattr(parent, side, root)
            root = parent
        self.assertEqual(max_sum_bst(root), size * (size + 1) // 2)
        root.value = size + 1  # Only the whole tree breaks now.
        self.assertEqual(max_sum_bst(root), size * (size + 1) // 2 - 1)
        self.assertEqual(largest_bst_size(root), size - 1)


class RandomTests(unittest.TestCase):
    def check(self, root):
        found = brute_force(root)
        totals = [sum(values) for _, values in found]
        best = max(totals, default=0)
        self.assertEqual(max_sum_bst(root), max(0, best))
        self.assertEqual(
            largest_bst_size(root), max((len(v) for _, v in found), default=0)
        )
        if root is not None:
            self.assertEqual(max_sum_nonempty_bst(root), best)
        expected = found[totals.index(best)][0] if best > 0 else None
        self.assertIs(max_sum_bst_subtree(root), expected)

    def test_random_shapes_and_values(self):
        rng = random.Random(125)
        for _ in range(3000):
            self.check(random_tree(rng, rng.randrange(9), -4, 6))

    def test_trees_close_to_a_bst(self):
        rng = random.Random(521)
        for _ in range(3000):
            self.check(random_near_bst(rng, rng.randrange(13)))


if __name__ == "__main__":
    unittest.main()

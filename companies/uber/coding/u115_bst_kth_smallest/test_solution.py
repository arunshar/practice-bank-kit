"""Tests for u115: kth smallest value in a binary search tree."""

import collections
import itertools
import random
import tracemalloc
import unittest

from solution import (
    RankedSet,
    TreeNode,
    kth_largest,
    kth_smallest,
    kth_smallest_low_memory,
)

SMALLEST_FUNCTIONS = (kth_smallest, kth_smallest_low_memory)


def from_levels(values):
    """Build a tree from a list that goes level by level. None marks a missing child."""
    if not values:
        return None
    root = TreeNode(values[0])
    parents, rest = collections.deque([root]), iter(values[1:])
    while parents:
        node = parents.popleft()
        for side in ("left", "right"):
            value = next(rest, None)
            if value is not None:
                setattr(node, side, TreeNode(value))
                parents.append(getattr(node, side))
    return root


def example_tree():
    """Build the tree of Examples 3 to 5."""
    return TreeNode(
        8,
        TreeNode(3, TreeNode(1), TreeNode(6, TreeNode(5))),
        TreeNode(12, TreeNode(10)),
    )


def chain(size, side):
    """Build a one-sided search tree that holds 1..size."""
    root = None
    values = range(size, 0, -1) if side == "right" else range(1, size + 1)
    for value in values:
        if side == "right":
            root = TreeNode(value, None, root)
        else:
            root = TreeNode(value, root, None)
    return root


def random_tree(ordered, rng):
    """Build a random tree whose values, read from left to right, are the given list."""
    if not ordered:
        return None
    at = rng.randrange(len(ordered))
    return TreeNode(
        ordered[at],
        random_tree(ordered[:at], rng),
        random_tree(ordered[at + 1 :], rng),
    )


def all_values(root):
    """Collect every value, in no special order."""
    values, todo = [], [root]
    while todo:
        node = todo.pop()
        if node is not None:
            values.append(node.val)
            todo += [node.left, node.right]
    return values


def links(root):
    """Record each node with its two children, by identity. Stop if a node repeats."""
    found, todo = {}, [root]
    while todo:
        node = todo.pop()
        if node is None:
            continue
        if id(node) in found:
            raise AssertionError("a node is reachable twice")
        found[id(node)] = (node.val, id(node.left), id(node.right))
        todo += [node.left, node.right]
    return found


class KthSmallestTests(unittest.TestCase):
    def test_source_examples(self):
        for function in SMALLEST_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(from_levels([2, 1, 3]), 1), 1)
                self.assertEqual(function(from_levels([4, 3, 5, 2, None]), 4), 5)

    def test_largest_size_in_the_constraints(self):
        rng = random.Random(1000)
        ordered = sorted(rng.sample(range(1001), 1000))
        root = random_tree(ordered, rng)
        for k in (1, 2, 500, 999, 1000):
            for function in SMALLEST_FUNCTIONS:
                self.assertEqual(function(root, k), ordered[k - 1])
            self.assertEqual(kth_largest(root, k), ordered[-k])

    def test_examples_three_to_five(self):
        for function in SMALLEST_FUNCTIONS:
            for k, expected in ((1, 1), (4, 6), (7, 12)):
                with self.subTest(function=function.__name__, k=k):
                    self.assertEqual(function(example_tree(), k), expected)

    def test_examples_six_and_seven_chains(self):
        for function in SMALLEST_FUNCTIONS:
            for side in ("left", "right"):
                for k in (1, 2, 3, 4):
                    with self.subTest(function=function.__name__, side=side, k=k):
                        self.assertEqual(function(chain(4, side), k), k)

    def test_single_node_with_zero(self):
        for function in (*SMALLEST_FUNCTIONS, kth_largest):
            self.assertEqual(function(TreeNode(0), 1), 0)

    def test_negative_values(self):
        for function in SMALLEST_FUNCTIONS:
            root = TreeNode(-2, TreeNode(-9), TreeNode(0))
            self.assertEqual([function(root, k) for k in (1, 2, 3)], [-9, -2, 0])

    def test_repeated_values_each_take_a_rank(self):
        trees = (
            TreeNode(2, None, TreeNode(2, None, TreeNode(3))),
            TreeNode(2, TreeNode(2), TreeNode(3)),
        )
        for function in SMALLEST_FUNCTIONS:
            for root in trees:
                self.assertEqual([function(root, k) for k in (1, 2, 3)], [2, 2, 3])

    def test_invalid_ranks(self):
        for function in (*SMALLEST_FUNCTIONS, kth_largest):
            for k in (-1, 0, 8):
                with self.subTest(function=function.__name__, k=k):
                    with self.assertRaises(ValueError):
                        function(example_tree(), k)

    def test_empty_tree(self):
        for function in (*SMALLEST_FUNCTIONS, kth_largest):
            with self.assertRaises(ValueError):
                function(None, 1)

    def test_long_chains(self):
        size = 50_000
        for side in ("left", "right"):
            root = chain(size, side)
            for k in (1, size // 2, size):
                for function in SMALLEST_FUNCTIONS:
                    self.assertEqual(function(root, k), k)
                self.assertEqual(kth_largest(root, k), size + 1 - k)

    def test_random_trees_against_sorting(self):
        rng = random.Random(50)
        for _ in range(400):
            size = rng.randint(1, 14)
            ordered = sorted(rng.randint(-8, 8) for _ in range(size))
            root = random_tree(ordered, rng)
            before = links(root)
            expected = sorted(all_values(root))
            for k in range(1, size + 1):
                self.assertEqual(kth_smallest(root, k), expected[k - 1])
                self.assertEqual(kth_smallest_low_memory(root, k), expected[k - 1])
                self.assertEqual(kth_largest(root, k), expected[-k])
                self.assertEqual(links(root), before)
            for function in (*SMALLEST_FUNCTIONS, kth_largest):
                with self.assertRaises(ValueError):
                    function(root, size + 1)
                self.assertEqual(links(root), before)


class KthLargestTests(unittest.TestCase):
    def test_example_eight_and_all_ranks(self):
        self.assertEqual(kth_largest(example_tree(), 2), 10)
        self.assertEqual(
            [kth_largest(example_tree(), k) for k in range(1, 8)],
            [12, 10, 8, 6, 5, 3, 1],
        )

    def test_repeated_values_each_take_a_rank(self):
        root = TreeNode(2, TreeNode(2, TreeNode(-1)), TreeNode(3, None, TreeNode(3)))
        self.assertEqual([kth_largest(root, k) for k in range(1, 6)], [3, 3, 2, 2, -1])


class LowMemoryTests(unittest.TestCase):
    def test_chains_keep_their_shape_after_an_error(self):
        for side in ("left", "right"):
            root = chain(300, side)
            before = links(root)
            for k in (0, 301):
                with self.assertRaises(ValueError):
                    kth_smallest_low_memory(root, k)
                self.assertEqual(links(root), before)

    def test_every_small_shape_is_restored_for_every_rank(self):
        def shapes(low, high):
            if low > high:
                return [None]
            return [
                (at, left, right)
                for at in range(low, high + 1)
                for left in shapes(low, at - 1)
                for right in shapes(at + 1, high)
            ]

        def build(shape):
            if shape is None:
                return None
            return TreeNode(shape[0], build(shape[1]), build(shape[2]))

        for size in range(1, 7):
            for shape in shapes(1, size):
                root = build(shape)
                before = links(root)
                for k in range(1, size + 1):
                    self.assertEqual(kth_smallest_low_memory(root, k), k, shape)
                    self.assertEqual(links(root), before, (shape, k))

    def test_memory_does_not_grow_with_the_tree(self):
        root = chain(20_000, "left")
        tracemalloc.start()
        try:
            answer = kth_smallest_low_memory(root, 10_000)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(answer, 10_000)
        # A list of 20,000 references alone would need about 160,000 bytes.
        self.assertLess(peak, 20_000)


class RankedSetTests(unittest.TestCase):
    def test_example_ten(self):
        ranked = RankedSet()
        self.assertEqual([ranked.add(v) for v in (8, 3, 12, 6)], [True] * 4)
        self.assertEqual(ranked.kth(2), 6)
        self.assertTrue(ranked.remove(3))
        self.assertEqual(ranked.kth(2), 8)
        self.assertEqual(len(ranked), 3)

    def test_repeated_add_and_missing_remove_change_nothing(self):
        ranked = RankedSet()
        for value in (5, 2, 9):
            ranked.add(value)
        self.assertFalse(ranked.add(2))
        self.assertFalse(ranked.remove(7))
        self.assertEqual(len(ranked), 3)
        self.assertEqual([ranked.kth(k) for k in (1, 2, 3)], [2, 5, 9])

    def test_invalid_ranks(self):
        ranked = RankedSet()
        with self.assertRaises(ValueError):
            ranked.kth(1)
        ranked.add(4)
        for k in (-1, 0, 2):
            with self.assertRaises(ValueError):
                ranked.kth(k)

    def test_remove_until_empty_and_reuse(self):
        ranked = RankedSet()
        ranked.add(0)
        self.assertTrue(ranked.remove(0))
        self.assertEqual(len(ranked), 0)
        self.assertFalse(ranked.remove(0))
        self.assertTrue(ranked.add(0))
        self.assertEqual(ranked.kth(1), 0)

    def test_every_insertion_order_and_every_removal(self):
        values = (-2, -1, 0, 1, 2)
        for order in itertools.permutations(values):
            for gone in values:
                ranked = RankedSet()
                for value in order:
                    ranked.add(value)
                self.assertTrue(ranked.remove(gone))
                left = [value for value in values if value != gone]
                self.assertEqual([ranked.kth(k) for k in (1, 2, 3, 4)], left)
                with self.assertRaises(ValueError):
                    ranked.kth(5)

    def test_values_added_in_sorted_order(self):
        ranked = RankedSet()
        for value in range(1, 1501):
            ranked.add(value)
        self.assertEqual([ranked.kth(k) for k in (1, 750, 1500)], [1, 750, 1500])

    def test_random_operations_against_a_plain_set(self):
        rng = random.Random(51)
        for _ in range(60):
            ranked, model = RankedSet(), set()
            for _ in range(80):
                value = rng.randint(-12, 12)
                if rng.random() < 0.55:
                    self.assertEqual(ranked.add(value), value not in model)
                    model.add(value)
                else:
                    self.assertEqual(ranked.remove(value), value in model)
                    model.discard(value)
                expected = sorted(model)
                self.assertEqual(len(ranked), len(expected))
                self.assertEqual(
                    [ranked.kth(k) for k in range(1, len(expected) + 1)], expected
                )


class AdversarialTests(unittest.TestCase):
    def test_zigzag_tree_is_restored_after_every_call(self):
        # Each node is the only child of the one above it, on alternating sides.
        size = 1001
        low, high, order = 1, size, []
        while low <= high:
            order.append(high)
            high -= 1
            if low <= high:
                order.append(low)
                low += 1
        root = node = TreeNode(order[0])
        for depth, value in enumerate(order[1:]):
            child = TreeNode(value)
            setattr(node, "left" if depth % 2 == 0 else "right", child)
            node = child
        before = links(root)
        for k in (1, 2, 500, 501, 502, 1000, 1001):
            self.assertEqual(kth_smallest(root, k), k)
            self.assertEqual(kth_smallest_low_memory(root, k), k)
            self.assertEqual(kth_largest(root, k), size + 1 - k)
            self.assertEqual(links(root), before)
        with self.assertRaises(ValueError):
            kth_smallest_low_memory(root, size + 1)
        self.assertEqual(links(root), before)

    def test_equal_values_in_every_node(self):
        root = TreeNode(5, TreeNode(5, TreeNode(5), TreeNode(5)), TreeNode(5, TreeNode(5)))
        before = links(root)
        for function in (*SMALLEST_FUNCTIONS, kth_largest):
            self.assertEqual([function(root, k) for k in range(1, 7)], [5] * 6)
            self.assertEqual(links(root), before)
            with self.assertRaises(ValueError):
                function(root, 7)


if __name__ == "__main__":
    unittest.main()

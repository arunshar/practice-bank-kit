"""Tests for f017. Run: practicebank test f017 --target solution"""

import random
import threading
import unittest

from solution import (
    TreeNode,
    subtree_sums_level_order,
    write_subtree_sums,
    write_subtree_sums_parallel,
)


def complete(values):
    """Build a complete tree from a level-order list."""
    nodes = [TreeNode(v) for v in values]
    for i, node in enumerate(nodes):
        if 2 * i + 1 < len(nodes):
            node.left = nodes[2 * i + 1]
        if 2 * i + 2 < len(nodes):
            node.right = nodes[2 * i + 2]
    return nodes[0] if nodes else None


def level_order(root):
    """List the values level by level, without gaps."""
    out, level = [], [root] if root else []
    while level:
        out.extend(node.val for node in level)
        level = [c for n in level for c in (n.left, n.right) if c]
    return out


def random_pair(rng, size):
    """Build two trees of one random shape with different values."""
    if size == 0:
        return None, None
    left = rng.randint(0, size - 1)
    l1, l2 = random_pair(rng, left)
    r1, r2 = random_pair(rng, size - 1 - left)
    return (
        TreeNode(rng.randint(-10, 10), l1, r1),
        TreeNode(rng.randint(-10, 10), l2, r2),
    )


def slow_sum(node):
    return 0 if node is None else node.val + slow_sum(node.left) + slow_sum(node.right)


def slow_answer(node):
    """Brute force: nested (sum, left, right), with a fresh walk per node."""
    if node is None:
        return None
    return (slow_sum(node), slow_answer(node.left), slow_answer(node.right))


def nested(node):
    return None if node is None else (node.val, nested(node.left), nested(node.right))


def chain(size, value, side):
    root = None
    for _ in range(size):
        node = TreeNode(value)
        setattr(node, side, root)
        root = node
    return root


class SharedCases:
    """Cases that both tree functions must pass."""

    def run_it(self, root1, root2):
        raise NotImplementedError

    def check(self, first, second, expected):
        root1, root2 = complete(first), complete(second)
        result = self.run_it(root1, root2)
        self.assertIs(result, root2)
        self.assertEqual(level_order(result), expected)
        self.assertEqual(level_order(root1), first)

    def test_source_example_1(self):
        self.check([5, 2, 3, 1, 4, 6, 7], [9] * 7, [28, 7, 16, 1, 4, 6, 7])

    def test_source_example_2(self):
        self.check([1, 2, 3, 4, 5, 6], [0] * 6, [21, 11, 9, 4, 5, 6])

    def test_single_node(self):
        self.check([-4], [8], [-4])

    def test_sum_can_be_zero(self):
        self.check([3, -5, 2], [1, 1, 1], [0, -5, 2])

    def test_left_child_only(self):
        self.check([1, 2], [7, 7], [3, 2])

    def test_empty_trees(self):
        self.assertIsNone(self.run_it(None, None))

    def test_one_empty_tree(self):
        with self.assertRaises(ValueError):
            self.run_it(None, TreeNode(1))
        with self.assertRaises(ValueError):
            self.run_it(TreeNode(1), None)

    def test_same_tree_twice(self):
        root = complete([5, 2, 3, 1, 4, 6, 7])
        self.assertIs(self.run_it(root, root), root)
        self.assertEqual(level_order(root), [28, 7, 16, 1, 4, 6, 7])

    def test_same_size_but_mirrored_shape(self):
        root2 = TreeNode(5, None, TreeNode(6))
        with self.assertRaises(ValueError):
            self.run_it(TreeNode(1, TreeNode(2)), root2)
        self.assertEqual(nested(root2), (5, None, (6, None, None)))

    def test_deep_mismatch_leaves_second_tree_unchanged(self):
        for sizes in ((200, 201), (201, 200), (200, 199)):
            before = list(range(1000, 1000 + sizes[1]))
            root2 = complete(before)
            with self.assertRaises(ValueError):
                self.run_it(complete([1] * sizes[0]), root2)
            self.assertEqual(level_order(root2), before)

    def test_mismatch_in_first_subtree(self):
        root1, root2 = complete([1] * 255), complete([3] * 255)
        node = root2
        while node.left.left:
            node = node.left
        node.left = None
        before = level_order(root2)
        with self.assertRaises(ValueError):
            self.run_it(root1, root2)
        self.assertEqual(level_order(root2), before)

    def test_long_chains(self):
        size = 100_000
        for side in ("left", "right"):
            node = self.run_it(chain(size, 2, side), chain(size, 0, side))
            for remaining in range(size, 0, -1):
                if node.val != 2 * remaining:
                    self.fail(f"wrong sum with {remaining} nodes left")
                node = getattr(node, side)
            self.assertIsNone(node)

    def test_largest_complete_tree(self):
        size = 100_000
        result = self.run_it(complete([-10_000] * size), complete([0] * size))
        self.assertEqual(result.val, -1_000_000_000)

    def test_sizes_around_full_levels(self):
        for size in (3, 4, 7, 8, 15, 16, 17, 31, 32, 33, 127, 128, 129):
            values = [(-1) ** i * (i % 5) for i in range(size)]  # many zeros
            self.check(values, [1] * size, subtree_sums_level_order(values))

    def test_extra_node_at_the_end_of_a_chain(self):
        for extra in ("left", "right"):
            root2 = chain(3000, 7, "left")
            end = root2
            while end.left:
                end = end.left
            setattr(end, extra, TreeNode(7))
            with self.assertRaises(ValueError):
                self.run_it(chain(3000, 1, "left"), root2)
            node = root2
            while node:
                self.assertEqual(node.val, 7)
                node = node.left

    def test_random_shapes(self):
        rng = random.Random(17)
        for _ in range(300):
            root1, root2 = random_pair(rng, rng.randint(1, 60))
            before, expected = nested(root1), slow_answer(root1)
            self.assertIs(self.run_it(root1, root2), root2)
            self.assertEqual(nested(root2), expected)
            self.assertEqual(nested(root1), before)


class SerialTest(SharedCases, unittest.TestCase):
    def run_it(self, root1, root2):
        return write_subtree_sums(root1, root2)


class OneWorkerTest(SharedCases, unittest.TestCase):
    def run_it(self, root1, root2):
        return write_subtree_sums_parallel(root1, root2, 1)


class ThreeWorkersTest(SharedCases, unittest.TestCase):
    def run_it(self, root1, root2):
        return write_subtree_sums_parallel(root1, root2, 3)


class WorkerLimitTest(unittest.TestCase):
    def test_bad_worker_counts(self):
        for workers in (0, -1, 1.5, "2", None, True):
            with self.subTest(workers=workers), self.assertRaises(ValueError):
                write_subtree_sums_parallel(TreeNode(1), TreeNode(2), workers)
            with self.subTest(empty=workers), self.assertRaises(ValueError):
                write_subtree_sums_parallel(None, None, workers)

    def test_more_workers_than_nodes(self):
        root2 = complete([0, 0, 0])
        write_subtree_sums_parallel(complete([1, 2, 3]), root2, 16)
        self.assertEqual(level_order(root2), [6, 2, 3])

    def test_thread_limit(self):
        seen = set()

        class Recorder(TreeNode):
            def __setattr__(self, name, value):
                seen.add(threading.current_thread())
                super().__setattr__(name, value)

        nodes = [Recorder(0) for _ in range(5000)]
        for i in range(1, len(nodes)):
            setattr(nodes[(i - 1) // 2], "left" if i % 2 else "right", nodes[i])
        seen.clear()
        write_subtree_sums_parallel(complete([1] * 5000), nodes[0], 2)
        self.assertEqual(nodes[0].val, 5000)
        self.assertLessEqual(len(seen - {threading.current_thread()}), 2)


class LevelOrderTest(unittest.TestCase):
    def test_examples(self):
        for values, expected in (
            ([5, 2, 3, 1, 4, 6, 7], [28, 7, 16, 1, 4, 6, 7]),
            ([1, 2, 3, 4, 5, 6], [21, 11, 9, 4, 5, 6]),
            ([-4], [-4]),
            ([1, 2], [3, 2]),
            ([], []),
        ):
            with self.subTest(values=values):
                before = list(values)
                self.assertEqual(subtree_sums_level_order(values), expected)
                self.assertEqual(values, before)

    def test_missing_entry(self):
        for values in ([None], [1, None, 3], [1, 2, None]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                subtree_sums_level_order(values)

    def test_random_against_brute_force(self):
        rng = random.Random(71)
        for size in range(1, 130):
            values = [rng.randint(-10_000, 10_000) for _ in range(size)]

            def total(i):
                if i >= size:
                    return 0
                return values[i] + total(2 * i + 1) + total(2 * i + 2)

            self.assertEqual(
                subtree_sums_level_order(values), [total(i) for i in range(size)]
            )


if __name__ == "__main__":
    unittest.main()

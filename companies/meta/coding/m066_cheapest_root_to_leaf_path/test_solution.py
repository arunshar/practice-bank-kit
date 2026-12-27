"""Tests for m066. Run with: practicebank test m066 --target solution"""
import random
import unittest
from collections import deque

from solution import TreeNode, all_min_sum_paths, has_path_with_sum, min_sum_path


def tree(values):
    """Build a tree from a level-by-level list, where None is a missing child."""
    if not values:
        return None
    root = TreeNode(values[0])
    parents, rest = deque([root]), iter(values[1:])
    while parents:
        parent = parents.popleft()
        for side in ("left", "right"):
            value = next(rest, None)
            if value is not None:
                child = TreeNode(value)
                setattr(parent, side, child)
                parents.append(child)
    return root


def chain(values, side):
    """Build a one-sided tree with values[0] at the root."""
    node = None
    for value in reversed(values):
        node = TreeNode(value, **{side: node})
    return node


def random_tree(rng, size, low, high):
    """Attach each new node to a random free slot."""
    if size == 0:
        return None
    root = TreeNode(rng.randint(low, high))
    slots = [(root, "left"), (root, "right")]
    for _ in range(size - 1):
        parent, side = slots.pop(rng.randrange(len(slots)))
        child = TreeNode(rng.randint(low, high))
        setattr(parent, side, child)
        slots += [(child, "left"), (child, "right")]
    return root


def every_path(node):
    """Brute force: list every root-to-leaf path, left to right."""
    if node is None:
        return []
    below = every_path(node.left) + every_path(node.right)
    return [[node.val] + path for path in below] or [[node.val]]


def snapshot(node):
    return None if node is None else (node.val, snapshot(node.left), snapshot(node.right))


class MinSumPathTest(unittest.TestCase):
    def test_question_examples(self):
        cases = [
            ([5, 3, 8, 4, 1, None, 2], [5, 3, 1]),
            ([10, 1, 5, None, None, -20], [10, 5, -20]),
            ([1, 2], [1, 2]),
            ([-7], [-7]),
            ([], []),
        ]
        for values, expected in cases:
            with self.subTest(values=values):
                self.assertEqual(min_sum_path(tree(values)), expected)

    def test_tie_accepts_any_smallest_path(self):
        self.assertIn(min_sum_path(tree([1, 4, 2, None, None, 2])), ([1, 4], [1, 2, 2]))

    def test_node_with_only_one_child_is_not_a_leaf(self):
        self.assertEqual(min_sum_path(tree([1, None, 2])), [1, 2])
        # Stopping at 3 would give the smaller sum 4, but 3 has a child.
        self.assertEqual(min_sum_path(tree([1, 3, 9, 50])), [1, 9])
        self.assertEqual(min_sum_path(tree([1, 3, 9, None, 50])), [1, 9])

    def test_locally_smaller_child_is_a_trap(self):
        self.assertEqual(min_sum_path(tree([1, 2, 3, 100, None, 1])), [1, 3, 1])

    def test_zero_leaf_stays_in_the_path(self):
        self.assertEqual(min_sum_path(tree([0, 0])), [0, 0])
        self.assertEqual(min_sum_path(tree([2, 0, 1])), [2, 0])

    def test_all_negative(self):
        self.assertEqual(min_sum_path(tree([-1, -2, -3, -4])), [-1, -2, -4])

    def test_large_values(self):
        big = 10 ** 18
        self.assertEqual(min_sum_path(tree([big, big + 1, big])), [big, big])

    def test_late_negative_leaf_beats_a_finished_path(self):
        # The running sum 9 is above the finished sum 1 until the last node.
        root = tree([0, 1, 5, None, None, 4, None, -20])
        self.assertEqual(min_sum_path(root), [0, 5, 4, -20])
        self.assertIs(has_path_with_sum(root, -11), True)
        self.assertIs(has_path_with_sum(root, 9), False)

    def test_zero_tail_makes_a_tie_of_different_lengths(self):
        root = tree([0, 0, 0, 0])
        self.assertIn(min_sum_path(root), ([0, 0], [0, 0, 0]))
        self.assertEqual(all_min_sum_paths(root), [[0, 0, 0], [0, 0]])

    def test_long_spine_with_a_leaf_at_every_node(self):
        # Copying every path here would write more than 10^9 values.
        size = 50_000
        node = TreeNode(-1)
        for _ in range(size):
            node = TreeNode(-1, TreeNode(0), node)
        self.assertEqual(min_sum_path(node), [-1] * (size + 1))

    def test_deep_chains(self):
        values = list(range(100_000))
        for side in ("left", "right"):
            with self.subTest(side=side):
                root = chain(values, side)
                self.assertEqual(min_sum_path(root), values)
                self.assertEqual(all_min_sum_paths(root), [values])
                self.assertTrue(has_path_with_sum(root, sum(values)))


class VariantTest(unittest.TestCase):
    def test_all_tied_paths_left_to_right(self):
        self.assertEqual(all_min_sum_paths(tree([1, 4, 2, None, None, 2])), [[1, 4], [1, 2, 2]])
        self.assertEqual(all_min_sum_paths(tree([5, 3, 8, 4, 1, None, 2])), [[5, 3, 1]])

    def test_equal_values_at_two_leaves_are_two_paths(self):
        self.assertEqual(all_min_sum_paths(tree([1, 2, 2])), [[1, 2], [1, 2]])

    def test_all_paths_empty_and_single(self):
        self.assertEqual(all_min_sum_paths(None), [])
        self.assertEqual(all_min_sum_paths(tree([0])), [[0]])

    def test_target_examples(self):
        root = tree([5, 3, 8, 4, 1, None, 2])
        for target, expected in [(9, True), (12, True), (15, True), (8, False), (5, False), (13, False)]:
            with self.subTest(target=target):
                self.assertIs(has_path_with_sum(root, target), expected)

    def test_target_on_empty_and_single(self):
        self.assertIs(has_path_with_sum(None, 0), False)
        self.assertIs(has_path_with_sum(tree([0]), 0), True)
        self.assertIs(has_path_with_sum(tree([-3]), -3), True)


class NodeTest(unittest.TestCase):
    def test_non_integer_values_are_rejected(self):
        for bad in (True, 1.5, "1", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                TreeNode(bad)


class RandomizedTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(66)
        for trial in range(3000):
            # The narrow range makes ties common.
            low, high = rng.choice([(-2, 2), (-50, 50), (0, 3)])
            root = random_tree(rng, rng.randint(0, 14), low, high)
            before = snapshot(root)
            paths = every_path(root)
            best = min(map(sum, paths), default=None)
            expected = [path for path in paths if sum(path) == best]
            with self.subTest(trial=trial, tree=before):
                if expected:
                    self.assertIn(min_sum_path(root), expected)
                else:
                    self.assertEqual(min_sum_path(root), [])
                self.assertEqual(all_min_sum_paths(root), expected)
                sums = set(map(sum, paths))
                for target in range(-6, 7):
                    self.assertIs(has_path_with_sum(root, target), target in sums)
                self.assertEqual(snapshot(root), before)


if __name__ == "__main__":
    unittest.main()

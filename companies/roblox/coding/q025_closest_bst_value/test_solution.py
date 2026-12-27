"""Tests for q025. Run with: practicebank test q025 --target solution"""

import math
import random
import unittest
from fractions import Fraction

from solution import (
    RepeatedClosest,
    TreeNode,
    build_tree,
    closest_k_values,
    closest_value,
    closest_values_tied,
)


class Node:
    """A plain node, so that these tests do not depend on build_tree."""

    def __init__(self, val, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


class CountingNode:
    """A node that records its value in `seen` when any field is read."""

    def __init__(self, val, left, right, seen):
        self._fields = (val, left, right)
        self._seen = seen

    def _read(self, index):
        self._seen.add(self._fields[0])
        return self._fields[index]

    val = property(lambda self: self._read(0))
    left = property(lambda self: self._read(1))
    right = property(lambda self: self._read(2))


def balanced(values, make=Node):
    """Build a balanced tree from sorted values."""
    if not values:
        return None
    middle = len(values) // 2
    return make(
        values[middle],
        balanced(values[:middle], make),
        balanced(values[middle + 1 :], make),
    )


def random_shape(values, rng):
    """Build a tree of random shape from a short sorted list."""
    if not values:
        return None
    cut = rng.randrange(len(values))
    return Node(
        values[cut],
        random_shape(values[:cut], rng),
        random_shape(values[cut + 1 :], rng),
    )


def chain(values, side):
    """Build a path. Pass descending values for left and ascending for right."""
    root = None
    for value in reversed(values):
        root = Node(value, root, None) if side == "left" else Node(value, None, root)
    return root


def nearest_first(values, target):
    """Sort by exact distance and then by value."""
    exact = Fraction(target)
    return sorted(values, key=lambda value: (abs(Fraction(value) - exact), value))


def ask_repeated(root, target):
    return RepeatedClosest(root).query(target)


SOLVERS = {"closest_value": closest_value, "RepeatedClosest": ask_repeated}


class SolverCase(unittest.TestCase):
    def check(self, root, target, winners):
        """winners lists every value at the smallest distance, ascending."""
        for name, solve in SOLVERS.items():
            with self.subTest(solver=name, target=target):
                self.assertEqual(solve(root, target), winners[0])
        with self.subTest(solver="closest_values_tied", target=target):
            self.assertEqual(closest_values_tied(root, target), winners)
        with self.subTest(solver="closest_k_values", target=target):
            self.assertEqual(closest_k_values(root, target, 1), winners[:1])

    def check_error(self, root, target):
        for name, solve in {**SOLVERS, "tied": closest_values_tied}.items():
            with self.subTest(solver=name, target=target):
                with self.assertRaises(ValueError):
                    solve(root, target)
        with self.assertRaises(ValueError):
            closest_k_values(root, target, 1)


class TestExamples(SolverCase):
    CASES = [
        ([4, 2, 5, 1, 3], 3.714286, [4]),
        ([2, 1, 3], 2.5, [2, 3]),
        ([10, 5, 20, 1, 7], 9, [10]),
        ([10, 5, 20, 1, 7, None, 40], 100, [40]),
        ([1], 4.5, [1]),
    ]

    def test_with_plain_nodes(self):
        roots = [
            Node(4, Node(2, Node(1), Node(3)), Node(5)),
            Node(2, Node(1), Node(3)),
            Node(10, Node(5, Node(1), Node(7)), Node(20)),
            Node(10, Node(5, Node(1), Node(7)), Node(20, None, Node(40))),
            Node(1),
        ]
        for root, (_, target, winners) in zip(roots, self.CASES):
            self.check(root, target, winners)

    def test_through_build_tree(self):
        for level_order, target, winners in self.CASES:
            self.check(build_tree(level_order), target, winners)


class TestEdges(SolverCase):
    def test_outside_the_range_of_the_tree(self):
        root = balanced([10, 20, 30, 40, 50])
        self.check(root, -999, [10])
        self.check(root, 999.5, [50])

    def test_target_equals_a_node(self):
        root = balanced([10, 20, 30, 40, 50])
        for value in (10, 20, 30, 40, 50):
            self.check(root, value, [value])
            self.check(root, float(value), [value])

    def test_tie_and_just_past_it(self):
        root = balanced([10, 20, 30, 40, 50])
        self.check(root, 25, [20, 30])
        self.check(root, math.nextafter(25, 0), [20])
        self.check(root, math.nextafter(25, 99), [30])

    def test_tie_does_not_depend_on_which_value_is_higher_in_the_tree(self):
        self.check(Node(1, None, Node(3)), 2, [1, 3])
        self.check(Node(3, Node(1), None), 2, [1, 3])

    def test_answer_is_the_root_after_a_long_detour(self):
        # The path goes left from 100 and then right to 60.
        root = Node(100, Node(10, None, Node(40, None, Node(60))), None)
        self.check(root, 90, [100])
        self.check(root, 80, [60, 100])

    def test_distance_grows_and_then_shrinks_along_the_path(self):
        root = Node(10, Node(5, Node(1), Node(7)), Node(20))
        self.check(root, 8, [7])

    def test_negative_values_and_zero(self):
        root = balanced([-8, -3, 0, 4])
        self.check(root, -1.5, [-3, 0])
        self.check(root, -1, [0])
        self.check(root, 0, [0])
        self.check(root, -0.0, [0])
        self.check(Node(0), -5, [0])
        self.check(Node(0), 5, [0])

    def test_tiny_target_is_not_a_false_tie(self):
        # In doubles, 10**9 - 1e-9 rounds to 10**9, so both distances look equal.
        big = 10**9
        self.assertEqual(abs(big - 1e-9), abs(-big - 1e-9))
        self.check(balanced([-big, big]), 1e-9, [big])
        self.check(balanced([-big, big]), -1e-9, [-big])

    def test_targets_far_outside_the_limits(self):
        # Doubling 1e308 overflows to infinity, and the answer must stay right.
        root = balanced([-3, 0, 4, 9])
        self.check(root, 1e308, [9])
        self.check(root, -1e308, [-3])
        self.check(root, 10**400, [9])

    def test_values_that_doubles_cannot_hold(self):
        # float(2**53 + 1) rounds to 2**53, so a conversion to float would lose a value.
        big = 2**53
        self.check(balanced([big - 1, big + 1]), float(big), [big - 1, big + 1])
        self.check(balanced([big + 1, big + 3]), big + 1, [big + 1])
        self.check(balanced([-big - 1, big + 1]), 0.0, [-big - 1, big + 1])
        self.check(balanced([-big - 1, big + 1]), 5e-324, [big + 1])

    def test_repeated_values(self):
        root = Node(5, Node(5, Node(3), None), Node(5, None, Node(8)))
        self.check(root, 5, [5])
        self.check(root, 6, [5])
        self.check(root, 4, [3, 5])
        self.check(root, 6.5, [5, 8])

    def test_deep_trees(self):
        up = list(range(10_000))
        for root in (chain(up, "right"), chain(up[::-1], "left")):
            self.check(root, 5000.25, [5000])
            self.check(root, 5000.5, [5000, 5001])
            self.check(root, -1, [0])
            self.check(root, 10**6, [9999])


class TestErrors(SolverCase):
    def test_empty_tree(self):
        self.check_error(None, 2.0)

    def test_bad_target(self):
        root = balanced([1, 2, 3])
        for target in (float("nan"), float("inf"), float("-inf"), "2", None, True):
            self.check_error(root, target)

    def test_bad_k(self):
        root = balanced([1, 2, 3])
        for k in (0, -1, 4, 1.0, True, None):
            with self.subTest(k=k), self.assertRaises(ValueError):
                closest_k_values(root, 2.0, k)


class TestClosestK(unittest.TestCase):
    def test_ascending_order_and_ties(self):
        root = balanced([10, 20, 30, 40, 50])
        self.assertEqual(closest_k_values(root, 30, 2), [20, 30])
        self.assertEqual(closest_k_values(root, 30, 4), [10, 20, 30, 40])
        self.assertEqual(closest_k_values(root, 25, 3), [10, 20, 30])
        self.assertEqual(closest_k_values(root, 999, 2), [40, 50])
        self.assertEqual(closest_k_values(root, -999, 2), [10, 20])
        self.assertEqual(closest_k_values(root, 0, 5), [10, 20, 30, 40, 50])

    def test_repeated_values_count_separately(self):
        root = Node(5, Node(5, Node(3), None), Node(5, None, Node(8)))
        self.assertEqual(closest_k_values(root, 6, 4), [5, 5, 5, 8])

    def test_deep_trees(self):
        up = list(range(10_000))
        for root in (chain(up, "right"), chain(up[::-1], "left")):
            self.assertEqual(closest_k_values(root, 5000.25, 3), [4999, 5000, 5001])


class TestZigzag(SolverCase):
    def test_long_path_that_turns_at_every_node(self):
        # The path is 0, 9999, 1, 9998, 2, ... and it ends in the middle.
        order, low, high = [], 0, 9_999
        while low <= high:
            order.append(low)
            if low < high:
                order.append(high)
            low, high = low + 1, high - 1
        root = None
        for value in reversed(order):
            if root is None:
                root = Node(value)
            elif root.val > value:
                root = Node(value, None, root)
            else:
                root = Node(value, root, None)
        self.check(root, 4999.5, [4999, 5000])
        self.check(root, -7, [0])
        self.check(root, 2.5, [2, 3])
        self.assertEqual(closest_k_values(root, 2.5, 7), list(range(7)))
        self.assertEqual(closest_k_values(root, 1, 10_000), list(range(10_000)))


class TestNodesRead(unittest.TestCase):
    SIZE = 2**14 - 1  # a full tree with 14 levels

    def setUp(self):
        self.seen = set()
        self.root = balanced(
            list(range(self.SIZE)),
            lambda val, left, right: CountingNode(val, left, right, self.seen),
        )
        self.seen.clear()

    def test_single_queries_read_at_most_one_node_per_level(self):
        size = self.SIZE
        for target in (-5, 0, size / 3, size // 2, size / 2, size - 1, size + 5):
            for solve in (closest_value, closest_values_tied):
                with self.subTest(target=target, solve=solve.__name__):
                    self.seen.clear()
                    solve(self.root, target)
                    self.assertLessEqual(len(self.seen), 14)

    def test_small_k_reads_few_nodes(self):
        for target in (-5, self.SIZE / 3, self.SIZE // 2, self.SIZE + 5):
            with self.subTest(target=target):
                self.seen.clear()
                self.assertEqual(len(closest_k_values(self.root, target, 5)), 5)
                self.assertLess(len(self.seen), 200)

    def test_repeated_queries_do_not_read_the_whole_tree_again(self):
        asker = RepeatedClosest(self.root)
        self.seen.clear()
        self.assertEqual(asker.query(700.5), 700)
        self.assertEqual(asker.query(-3), 0)
        self.assertEqual(asker.query(700.5), 700)
        self.assertLessEqual(len(self.seen), 42)


class TestBuildTree(unittest.TestCase):
    def test_missing_nodes_take_no_children(self):
        root = build_tree([5, 3, 8, None, 4, 7, None, None, None, 6])
        self.assertIsInstance(root, TreeNode)
        self.assertEqual((root.val, root.left.val, root.right.val), (5, 3, 8))
        self.assertIsNone(root.left.left)
        self.assertEqual(root.left.right.val, 4)
        self.assertEqual(root.right.left.val, 7)
        self.assertIsNone(root.right.right)
        self.assertEqual(root.right.left.left.val, 6)
        self.assertIsNone(root.right.left.right)

    def test_empty(self):
        self.assertIsNone(build_tree([]))
        self.assertIsNone(build_tree([None]))

    def test_trailing_missing_entries(self):
        root = build_tree([1, None, None])
        self.assertEqual(root.val, 1)
        self.assertIsNone(root.left)
        self.assertIsNone(root.right)

    def test_bad_lists(self):
        for bad in ([None, 1], [1, None, None, 2], [1, "2"], [1.5], [True]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                build_tree(bad)


class TestRandom(SolverCase):
    def test_against_brute_force(self):
        rng = random.Random(25)
        for _ in range(2000):
            size = rng.randint(1, 14)
            values = sorted(rng.sample(range(-20, 21), size))
            root = random_shape(values, rng)
            # Quarter steps create many exact ties.
            target = rng.randint(-100, 100) / 4
            order = nearest_first(values, target)
            best = abs(Fraction(order[0]) - Fraction(target))
            winners = [v for v in values if abs(Fraction(v) - Fraction(target)) == best]
            self.check(root, target, winners)
            k = rng.randint(1, size)
            self.assertEqual(
                closest_k_values(root, target, k),
                sorted(order[:k]),
                (values, target, k),
            )


if __name__ == "__main__":
    unittest.main()

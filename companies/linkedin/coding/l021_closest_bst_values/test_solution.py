"""Tests for l021. Run with: practicebank test l021 --target solution"""

import math
import random
import unittest
from fractions import Fraction

from solution import (
    RepeatedClosest,
    TreeNode,
    build_tree,
    closest_k_values,
    closest_k_values_balanced,
    iter_closest,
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


def brute_force(values, target, k):
    return sorted(nearest_first(values, target)[:k])


def ask_repeated(root, target, k):
    return RepeatedClosest(root).query(target, k)


SOLVERS = {
    "closest_k_values": closest_k_values,
    "closest_k_values_balanced": closest_k_values_balanced,
    "RepeatedClosest": ask_repeated,
}


class SolverCase(unittest.TestCase):
    def check(self, root, target, k, expected):
        for name, solve in SOLVERS.items():
            with self.subTest(solver=name, target=target, k=k):
                self.assertEqual(solve(root, target, k), expected)

    def check_error(self, root, target, k):
        for name, solve in SOLVERS.items():
            with self.subTest(solver=name, target=target, k=k):
                with self.assertRaises(ValueError):
                    solve(root, target, k)


class TestExamples(SolverCase):
    def test_source_example_1(self):
        root = Node(4, Node(2, Node(1), Node(3)), Node(5))
        self.check(root, 3.714286, 2, [3, 4])

    def test_source_example_2_tie(self):
        self.check(Node(2, Node(1), Node(3)), 2.5, 1, [2])

    def test_own_examples(self):
        root = Node(10, Node(5, Node(1), Node(7)), Node(20, None, Node(40)))
        self.check(root, 8, 3, [5, 7, 10])
        self.check(root, 100, 2, [20, 40])

    def test_examples_through_build_tree(self):
        self.check(build_tree([4, 2, 5, 1, 3]), 3.714286, 2, [3, 4])
        self.check(build_tree([2, 1, 3]), 2.5, 1, [2])


class TestEdges(SolverCase):
    def test_single_node(self):
        self.check(Node(-7), 1000.5, 1, [-7])

    def test_k_equals_n(self):
        self.check(balanced([1, 2, 3, 4, 5, 6]), -3.5, 6, [1, 2, 3, 4, 5, 6])

    def test_target_below_minimum_and_above_maximum(self):
        root = balanced([10, 20, 30, 40, 50])
        self.check(root, -999, 2, [10, 20])
        self.check(root, 999, 2, [40, 50])

    def test_target_equals_minimum_and_maximum(self):
        root = balanced([10, 20, 30, 40, 50])
        self.check(root, 10, 1, [10])
        self.check(root, 50, 1, [50])

    def test_target_equals_a_node(self):
        root = balanced([10, 20, 30, 40, 50])
        self.check(root, 30, 1, [30])
        self.check(root, 30.0, 3, [20, 30, 40])

    def test_tie_goes_to_the_smaller_value(self):
        root = balanced([10, 20, 30, 40, 50])
        self.check(root, 30, 2, [20, 30])
        self.check(root, 30, 4, [10, 20, 30, 40])
        self.check(root, 25, 1, [20])
        self.check(root, 25, 3, [10, 20, 30])

    def test_just_past_a_tie(self):
        root = balanced([10, 20, 30, 40, 50])
        self.check(root, 25.000001, 1, [30])
        self.check(root, 24.999999, 1, [20])

    def test_limits_of_the_value_range(self):
        big = 10**9
        self.check(balanced([-big, 0, big]), float(big), 1, [big])
        self.check(balanced([-big, 0, big]), float(-big), 2, [-big, 0])

    def test_tiny_target_is_not_a_false_tie(self):
        # In doubles, 10**9 - 1e-9 rounds to 10**9, so both distances look equal.
        big = 10**9
        self.assertEqual(abs(big - 1e-9), abs(-big - 1e-9))
        self.check(balanced([-big, big]), 1e-9, 1, [big])
        self.check(balanced([-big, big]), -1e-9, 1, [-big])

    def test_near_ties_between_neighbors_are_exact(self):
        # The midpoint is 0.5, and nextafter gives the closest doubles around it.
        root = balanced([-(10**9), 0, 1, 10**9])
        self.check(root, 0.5, 1, [0])
        self.check(root, math.nextafter(0.5, 1), 1, [1])
        self.check(root, math.nextafter(0.5, 0), 1, [0])

    def test_targets_far_outside_the_limits(self):
        # Doubling 1e308 overflows to infinity, and the answer must stay right.
        root = balanced([-3, 0, 4, 9])
        self.check(root, 1e308, 2, [4, 9])
        self.check(root, -1e308, 2, [-3, 0])
        self.check(root, 10**400, 1, [9])

    def test_zigzag_path(self):
        # Every link changes direction, so the stacks fill and empty in turn.
        size = 10_000
        low, high, order = 0, size - 1, []
        while low <= high:
            order.append(low)
            low += 1
            if low <= high:
                order.append(high)
                high -= 1
        root = None
        for value in reversed(order):
            if root is None:
                root = Node(value)
            elif root.val > value:
                root = Node(value, None, root)
            else:
                root = Node(value, root, None)
        middle = size // 2
        self.check(root, middle, 3, [middle - 1, middle, middle + 1])
        self.check(root, -1, 3, [0, 1, 2])
        self.check(root, size, 3, [size - 3, size - 2, size - 1])

    def test_repeated_values(self):
        root = Node(5, Node(5, Node(3), None), Node(5, None, Node(8)))
        self.check(root, 5, 2, [5, 5])
        self.check(root, 6, 4, [5, 5, 5, 8])
        self.check(root, 4, 4, [3, 5, 5, 5])

    def test_deep_trees(self):
        up = list(range(10_000))
        for root in (chain(up, "right"), chain(up[::-1], "left")):
            self.check(root, 5000.25, 3, [4999, 5000, 5001])
            self.check(root, -1, 2, [0, 1])
            self.check(root, 10**6, 2, [9998, 9999])


class TestErrors(SolverCase):
    def test_bad_k(self):
        root = balanced([1, 2, 3])
        for k in (0, -1, 4, 1.0, True, None):
            self.check_error(root, 2.0, k)

    def test_empty_tree(self):
        self.check_error(None, 2.0, 1)

    def test_bad_target(self):
        root = balanced([1, 2, 3])
        for target in (float("nan"), float("inf"), float("-inf"), "2", None, True):
            self.check_error(root, target, 1)
            with self.assertRaises(ValueError):
                iter_closest(root, target)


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


class TestIterClosest(unittest.TestCase):
    def test_order(self):
        root = balanced([10, 20, 30, 40, 50])
        self.assertEqual(list(iter_closest(root, 30)), [30, 20, 40, 10, 50])
        self.assertEqual(list(iter_closest(root, 0)), [10, 20, 30, 40, 50])
        self.assertEqual(list(iter_closest(root, 60)), [50, 40, 30, 20, 10])

    def test_empty(self):
        self.assertEqual(list(iter_closest(None, 1.5)), [])

    def test_one_value_at_a_time(self):
        values = iter_closest(balanced([1, 2, 4, 8]), 5)
        self.assertEqual(next(values), 4)
        self.assertEqual(next(values), 2)
        self.assertEqual(next(values), 8)
        self.assertEqual(next(values), 1)
        with self.assertRaises(StopIteration):
            next(values)


class TestNodesRead(unittest.TestCase):
    def test_balanced_version_reads_few_nodes(self):
        size = 2**14 - 1
        seen = set()
        root = balanced(
            list(range(size)),
            lambda val, left, right: CountingNode(val, left, right, seen),
        )
        for target in (-5, 0, size / 3, size // 2, size / 2, size - 1, size + 5):
            with self.subTest(target=target):
                seen.clear()
                answer = closest_k_values_balanced(root, target, 5)
                self.assertEqual(len(answer), 5)
                self.assertLess(len(seen), 200)


class TestRepeatedQueries(unittest.TestCase):
    def test_queries_do_not_affect_each_other(self):
        asker = RepeatedClosest(balanced([1, 3, 6, 10]))
        first = asker.query(4, 2)
        self.assertEqual(first, [3, 6])
        first.append(99)
        self.assertEqual(asker.query(4, 2), [3, 6])
        self.assertEqual(asker.query(100, 1), [10])
        self.assertEqual(asker.query(-100, 4), [1, 3, 6, 10])


class TestRandom(SolverCase):
    def test_against_brute_force(self):
        rng = random.Random(21)
        for _ in range(1500):
            size = rng.randint(1, 14)
            values = sorted(rng.sample(range(-20, 21), size))
            root = random_shape(values, rng)
            # Quarter steps create many exact ties.
            target = rng.randint(-100, 100) / 4
            k = rng.randint(1, size)
            expected = brute_force(values, target, k)
            for name, solve in SOLVERS.items():
                self.assertEqual(
                    solve(root, target, k), expected, (name, values, target, k)
                )
            self.assertEqual(
                list(iter_closest(root, target)), nearest_first(values, target)
            )


if __name__ == "__main__":
    unittest.main()

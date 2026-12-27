"""Tests for l047. Run with: practicebank test l047 --target solution"""

import random
import unittest

from solution import (
    TournamentTree,
    TreeNode,
    k_smallest,
    second_distinct_minimum,
    second_minimum,
    two_smallest,
)


class Node:
    """A plain node, so that most tests do not depend on TreeNode."""

    def __init__(self, val, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


class CountingNode:
    """A node that adds its id to `seen` when any field is read."""

    def __init__(self, val, left, right, seen):
        self._fields = (val, left, right)
        self._seen = seen

    def _read(self, position):
        self._seen.add(id(self))
        return self._fields[position]

    @property
    def val(self):
        return self._read(0)

    @property
    def left(self):
        return self._read(1)

    @property
    def right(self):
        return self._read(2)


class CountedInt(int):
    """An integer that counts every comparison it takes part in."""

    count = 0

    def _compare(self, other, method):
        CountedInt.count += 1
        return getattr(int, method)(self, other)

    def __lt__(self, other):
        return self._compare(other, "__lt__")

    def __le__(self, other):
        return self._compare(other, "__le__")

    def __gt__(self, other):
        return self._compare(other, "__gt__")

    def __ge__(self, other):
        return self._compare(other, "__ge__")

    def __eq__(self, other):
        return self._compare(other, "__eq__")

    def __ne__(self, other):
        return self._compare(other, "__ne__")

    __hash__ = int.__hash__


def tree(leaves, make=Node):
    """Build a tree with all leaves at one depth. The count is a power of two."""
    level = [(v, make(v, None, None)) for v in leaves]
    while len(level) > 1:
        level = [
            (min(a[0], b[0]), make(min(a[0], b[0]), a[1], b[1]))
            for a, b in zip(level[::2], level[1::2])
        ]
    return level[0][1]


def random_shape(rng, leaves):
    """Join random neighbors until one root is left, so the depths differ."""
    level = [Node(v) for v in leaves]
    while len(level) > 1:
        i = rng.randrange(len(level) - 1)
        a, b = level[i], level[i + 1]
        level[i:i + 2] = [Node(min(a.val, b.val), a, b)]
    return level[0]


def path_tree(leaves):
    """Join the leaves one by one, so the first two leaves are the deepest."""
    node = Node(leaves[0])
    for v in leaves[1:]:
        node = Node(min(node.val, v), node, Node(v))
    return node


def brute_second_distinct(leaves):
    distinct = sorted(set(leaves))
    return distinct[1] if len(distinct) > 1 else None


class SecondMinimumTest(unittest.TestCase):
    def test_source_example(self):
        root = TreeNode(
            1,
            TreeNode(1, TreeNode(4), TreeNode(1)),
            TreeNode(3, TreeNode(3), TreeNode(8)),
        )
        self.assertEqual(second_minimum(root), 3)

    def test_own_examples(self):
        for leaves, want in [
            ([2, 2, 5, 9], 2),
            ([7, 9], 9),
            ([-5, 0, -3, 4], -3),
            ([1, 2, 3, 4], 2),
            ([6], -1),
        ]:
            with self.subTest(leaves=leaves):
                self.assertEqual(second_minimum(tree(leaves)), want)

    def test_empty_tree(self):
        self.assertEqual(second_minimum(None), -1)

    def test_minimum_repeated_far_apart_and_all_equal(self):
        self.assertEqual(second_minimum(tree([2, 9, 5, 2])), 2)
        self.assertEqual(second_minimum(tree([4] * 8)), 4)

    def test_32_bit_limits_and_minus_one_as_a_value(self):
        low, high = -(2 ** 31), 2 ** 31 - 1
        self.assertEqual(second_minimum(tree([high, low])), high)
        self.assertEqual(second_minimum(tree([low, low])), low)
        self.assertEqual(second_minimum(tree([high, high])), high)
        self.assertEqual(second_minimum(tree([-1, -2])), -1)

    def test_every_order_of_four_leaves(self):
        for code in range(4 ** 4):
            leaves = [code // 4 ** i % 4 for i in range(4)]
            self.assertEqual(second_minimum(tree(leaves)), sorted(leaves)[1])

    def test_random_against_sorting(self):
        rng = random.Random(47)
        for _ in range(1500):
            leaves = [rng.randint(-9, 9) for _ in range(2 ** rng.randint(1, 5))]
            self.assertEqual(second_minimum(tree(leaves)), sorted(leaves)[1])
            leaves = [rng.randint(-20, 20) for _ in range(rng.randint(2, 20))]
            self.assertEqual(
                second_minimum(random_shape(rng, leaves)), sorted(leaves)[1]
            )

    def test_reads_few_nodes(self):
        height = 13
        for leaves in (list(range(2 ** height)), [5] * 2 ** height):
            seen = set()
            root = tree(leaves, lambda v, a, b: CountingNode(v, a, b, seen))
            self.assertEqual(second_minimum(root), sorted(leaves)[1])
            self.assertLessEqual(len(seen), 2 * height + 1)

    def test_deep_path(self):
        self.assertEqual(second_minimum(path_tree(list(range(5000)))), 1)

    def test_answer_at_every_leaf_position(self):
        # The minimum and the second value take every pair of places.
        for size in (2, 4, 8, 16):
            for first in range(size):
                for second in range(size):
                    if first != second:
                        leaves = [9] * size
                        leaves[first], leaves[second] = -3, 0
                        self.assertEqual(second_minimum(tree(leaves)), 0)

    def test_deep_path_with_the_winner_near_the_root(self):
        leaves = [7] * 5000 + [0, -4]
        self.assertEqual(second_minimum(path_tree(leaves)), 0)
        self.assertEqual(second_minimum(path_tree([7] * 5000 + [-4])), 7)

    def test_invalid_nodes(self):
        for bad in (
            Node(1, Node(1), None),
            Node(1, None, Node(1)),
            Node(1, Node(2), Node(3)),
            Node(3, Node(2), Node(3)),
            Node(1, Node(1, Node(1), None), Node(3)),
        ):
            with self.assertRaises(ValueError):
                second_minimum(bad)


class SecondDistinctMinimumTest(unittest.TestCase):
    def test_small_cases(self):
        for leaves, want in [
            ([4, 1, 3, 8], 3),
            ([2, 2, 5, 9], 5),
            ([2, 2, 2, 5], 5),
            ([2, 2, 2, 2], None),
            ([-1, -2], -1),
            ([6], None),
        ]:
            with self.subTest(leaves=leaves):
                self.assertEqual(second_distinct_minimum(tree(leaves)), want)
        self.assertIsNone(second_distinct_minimum(None))

    def test_random_against_sorting(self):
        rng = random.Random(671)
        for _ in range(1500):
            top = rng.choice([1, 3, 30])
            leaves = [rng.randint(-1, top) for _ in range(rng.randint(1, 20))]
            self.assertEqual(
                second_distinct_minimum(random_shape(rng, leaves)),
                brute_second_distinct(leaves),
            )

    def test_deep_path(self):
        self.assertEqual(second_distinct_minimum(path_tree([0] * 5000 + [7])), 7)

    def test_invalid_node(self):
        with self.assertRaises(ValueError):
            second_distinct_minimum(Node(1, Node(1), None))
        with self.assertRaises(ValueError):
            second_distinct_minimum(Node(1, Node(2), Node(3)))


class TwoSmallestTest(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(two_smallest([4, 1, 3, 8]), (1, 3))
        self.assertEqual(two_smallest([9, 7]), (7, 9))
        self.assertEqual(two_smallest([2, 5, 2]), (2, 2))
        self.assertEqual(two_smallest((5, 4, 3, 2, 1)), (1, 2))

    def test_random_values_and_comparison_limit(self):
        rng = random.Random(1)
        for n in list(range(2, 70)) + [255, 256, 257]:
            for _ in range(8):
                values = [rng.randint(0, 2 * n) for _ in range(n)]
                counted = [CountedInt(v) for v in values]
                CountedInt.count = 0
                got = two_smallest(counted)
                used = CountedInt.count
                self.assertEqual([int(v) for v in got], sorted(values)[:2])
                # (n - 1).bit_length() is log2(n) rounded up.
                self.assertLessEqual(used, n + (n - 1).bit_length() - 2)

    def test_input_is_not_changed(self):
        values = [3, 1, 2]
        two_smallest(values)
        self.assertEqual(values, [3, 1, 2])

    def test_invalid_input(self):
        for bad in ([], [1], [1, None], [1, 2.0], [True, 2]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                two_smallest(bad)


class KSmallestTest(unittest.TestCase):
    def test_small_cases(self):
        leaves = [4, 1, 3, 8]
        for k in range(1, 5):
            self.assertEqual(k_smallest(tree(leaves), k), sorted(leaves)[:k])
        self.assertEqual(k_smallest(tree([2, 2, 2, 2]), 3), [2, 2, 2])
        self.assertEqual(k_smallest(Node(6), 1), [6])

    def test_random_against_sorting(self):
        rng = random.Random(3)
        for _ in range(800):
            leaves = [rng.randint(-9, 9) for _ in range(rng.randint(1, 20))]
            k = rng.randint(1, len(leaves))
            self.assertEqual(
                k_smallest(random_shape(rng, leaves), k), sorted(leaves)[:k]
            )

    def test_reads_few_nodes(self):
        height, k = 13, 4
        seen = set()
        leaves = list(range(2 ** height))
        random.Random(5).shuffle(leaves)
        root = tree(leaves, lambda v, a, b: CountingNode(v, a, b, seen))
        self.assertEqual(k_smallest(root, k), [0, 1, 2, 3])
        self.assertLessEqual(len(seen), k * (2 * height + 1))

    def test_deep_path(self):
        self.assertEqual(k_smallest(path_tree(list(range(5000))), 3), [0, 1, 2])

    def test_invalid_k_and_invalid_node(self):
        for bad in (0, -1, 5, 1.0, True, None):
            with self.subTest(k=bad), self.assertRaises(ValueError):
                k_smallest(tree([4, 1, 3, 8]), bad)
        with self.assertRaises(ValueError):
            k_smallest(None, 1)
        with self.assertRaises(ValueError):
            k_smallest(Node(1, Node(1), None), 2)


class TournamentTreeTest(unittest.TestCase):
    def test_replace_changes_the_answer(self):
        scores = TournamentTree([4, 1, 3, 8])
        self.assertEqual(scores.second_minimum(), 3)
        scores.replace(1, 9)
        self.assertEqual(scores.second_minimum(), 4)
        scores.replace(3, 3)
        self.assertEqual(scores.second_minimum(), 3)
        scores.replace(0, -7)
        self.assertEqual(scores.second_minimum(), 3)

    def test_one_value(self):
        scores = TournamentTree([5])
        self.assertEqual(scores.second_minimum(), -1)
        scores.replace(0, 2)
        self.assertEqual(scores.second_minimum(), -1)

    def test_random_against_sorting(self):
        rng = random.Random(8)
        for n in range(2, 40):
            values = [rng.randint(-15, 15) for _ in range(n)]
            scores = TournamentTree(values)
            self.assertEqual(scores.second_minimum(), sorted(values)[1])
            for _ in range(40):
                index, value = rng.randrange(n), rng.randint(-15, 15)
                values[index] = value
                scores.replace(index, value)
                self.assertEqual(scores.second_minimum(), sorted(values)[1])

    def test_caller_list_is_not_shared(self):
        values = [4, 1, 3]
        scores = TournamentTree(values)
        values[0] = 0
        self.assertEqual(scores.second_minimum(), 3)
        scores.replace(1, 9)
        self.assertEqual(values, [0, 1, 3])

    def test_invalid_input(self):
        for bad in ([], [1, "2"], [False, 1]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                TournamentTree(bad)
        scores = TournamentTree([4, 1, 3])
        for index in (-1, 3, 1.0, True, None):
            with self.subTest(index=index), self.assertRaises(ValueError):
                scores.replace(index, 0)
        with self.assertRaises(ValueError):
            scores.replace(0, None)
        self.assertEqual(scores.second_minimum(), 3)


if __name__ == "__main__":
    unittest.main()

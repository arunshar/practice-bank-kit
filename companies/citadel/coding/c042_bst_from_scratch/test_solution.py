"""Tests for c042. They use only the public names of the solution."""

import itertools
import random
import unittest
from collections import deque

from solution import BalancedSearchTree, BinarySearchTree

BOTH = (BinarySearchTree, BalancedSearchTree)
SAMPLE = [50, 30, 70, 20, 40, 60, 80]


def model_from_levels(levels):
    """Rebuild the one search tree that has these levels, as {value: [left, right]}.

    Adding values level by level gives back the same tree, so a wrong order or a wrong
    link in the reported tree shows up as different levels.
    """
    links = {}
    root = None
    for value in itertools.chain.from_iterable(levels):
        if root is None:
            root = value
        else:
            at = root
            while True:
                side = 0 if value < at else 1
                if links[at][side] is None:
                    links[at][side] = value
                    break
                at = links[at][side]
        assert value not in links, "a value appears twice"
        links[value] = [None, None]
    return root, links


def levels_of_model(root, links):
    result = []
    queue = deque([(root, 0)] if root is not None else [])
    while queue:
        value, depth = queue.popleft()
        if depth == len(result):
            result.append([])
        result[depth].append(value)
        queue.extend((child, depth + 1) for child in links[value] if child is not None)
    return result


def expected_levels(values):
    """Brute force: the first value is the root, and the rest split into two smaller problems."""
    result = []

    def place(rest, depth):
        if not rest:
            return
        if depth == len(result):
            result.append([])
        result[depth].append(rest[0])
        place([v for v in rest if v < rest[0]], depth + 1)
        place([v for v in rest if v > rest[0]], depth + 1)

    place(list(values), 0)
    return result


def fewest_nodes_levels(height):
    """Levels of a smallest tree of this height whose subtrees differ by at most 1."""
    counts = [0, 1]
    while len(counts) <= height:
        counts.append(1 + counts[-1] + counts[-2])
    result = [[] for _ in range(height)]

    def place(h, low, depth):
        if h <= 0:
            return
        value = low + counts[h - 1]
        result[depth].append(value)
        place(h - 1, low, depth + 1)
        place(h - 2, value + 1, depth + 1)

    place(height, 0, 0)
    return result


class TreeCase(unittest.TestCase):
    def check(self, tree, expected):
        """Check the contents, the order and the shape promises of a tree."""
        expected = sorted(expected)
        self.assertEqual(tree.to_list(), expected)
        self.assertEqual(len(tree), len(expected))
        levels = tree.levels()
        self.assertEqual(sorted(itertools.chain.from_iterable(levels)), expected)
        root, links = model_from_levels(levels)
        self.assertEqual(levels_of_model(root, links), levels)
        self.assertEqual(tree.height(), len(levels))
        if isinstance(tree, BalancedSearchTree):
            heights = {None: 0}
            for value in reversed(list(itertools.chain.from_iterable(levels))):
                left, right = (heights[child] for child in links[value])
                self.assertLessEqual(abs(left - right), 1, f"unbalanced at {value}")
                heights[value] = 1 + max(left, right)


class ExampleTests(TreeCase):
    def test_sequence_from_the_question(self):
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                tree = cls()
                self.assertEqual([tree.insert(v) for v in SAMPLE], [True] * 7)
                self.assertEqual(tree.levels(), [[50], [30, 70], [20, 40, 60, 80]])
                self.assertEqual(tree.height(), 3)
                self.assertIs(tree.insert(40), False)
                self.assertEqual(len(tree), 7)
                self.assertIs(tree.search(60), True)
                self.assertIs(tree.search(65), False)
                self.assertIs(tree.delete(20), True)
                self.assertEqual(tree.levels(), [[50], [30, 70], [40, 60, 80]])
                self.assertIs(tree.delete(30), True)
                self.assertEqual(tree.levels(), [[50], [40, 70], [60, 80]])
                self.assertIs(tree.delete(50), True)
                self.check(tree, [40, 60, 70, 80])
                self.assertIs(tree.delete(50), False)
                self.assertEqual(tree.to_list(), [40, 60, 70, 80])

    def test_sorted_input_example(self):
        plain = BinarySearchTree([1, 2, 3, 4, 5])
        self.assertEqual(plain.levels(), [[1], [2], [3], [4], [5]])
        self.assertEqual(plain.height(), 5)
        balanced = BalancedSearchTree([1, 2, 3, 4, 5])
        self.assertEqual(balanced.height(), 3)
        self.check(balanced, [1, 2, 3, 4, 5])


class SharedBehaviourTests(TreeCase):
    def test_empty_tree(self):
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                tree = cls()
                self.check(tree, [])
                self.assertEqual(tree.levels(), [])
                self.assertEqual(tree.height(), 0)
                self.assertIs(tree.search(1), False)
                self.assertIs(tree.delete(1), False)
                self.assertEqual(len(tree), 0)

    def test_delete_the_only_value_then_reuse(self):
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                tree = cls([5])
                self.assertIs(tree.delete(5), True)
                self.check(tree, [])
                self.assertIs(tree.insert(5), True)
                self.check(tree, [5])

    def test_root_with_one_child(self):
        for cls in BOTH:
            for child in (1, 9):
                with self.subTest(cls=cls.__name__, child=child):
                    tree = cls([5, child])
                    self.assertIs(tree.delete(5), True)
                    self.assertEqual(tree.levels(), [[child]])

    def test_zero_negative_and_huge_values(self):
        values = [0, -1, 1, -(10**30), 10**30]
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                tree = cls(values)
                self.check(tree, values)
                self.assertIs(tree.search(0), True)
                self.assertIs(tree.delete(0), True)
                self.assertIs(tree.search(0), False)
                self.check(tree, values[1:])

    def test_repeated_value_is_stored_once(self):
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                tree = cls([2, 2, 1, 2, 3, 3])
                self.check(tree, [1, 2, 3])
                self.assertIs(tree.delete(2), True)
                self.assertIs(tree.search(2), False)
                self.assertIs(tree.delete(2), False)
                self.check(tree, [1, 3])

    def test_wrong_types_raise_and_change_nothing(self):
        for cls in BOTH:
            for bad in (None, "3", 3.0, float("nan"), True):
                with self.subTest(cls=cls.__name__, bad=bad):
                    tree = cls([1, 3])
                    for method in (tree.insert, tree.search, tree.delete):
                        with self.assertRaises(TypeError):
                            method(bad)
                    with self.assertRaises(TypeError):
                        cls([bad])
                    self.check(tree, [1, 3])

    def test_returned_lists_are_copies(self):
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                tree = cls([2, 1, 3])
                tree.to_list().clear()
                tree.levels()[0].clear()
                self.check(tree, [1, 2, 3])

    def test_every_order_and_every_delete_of_five(self):
        for cls in BOTH:
            for order in itertools.permutations(range(5)):
                for gone in range(5):
                    tree = cls(order)
                    before = tree.height()
                    self.assertIs(tree.delete(gone), True)
                    self.check(tree, [v for v in range(5) if v != gone])
                    self.assertLessEqual(tree.height(), before)

    def test_successor_places_at_the_root(self):
        cases = [
            [5, 3, 8, 9],  # the successor is the direct right child and has a right child
            [5, 3, 9, 7, 10, 8],  # the successor is deeper and has a right child
            [5, 3, 6],  # the successor is a leaf next to the root
        ]
        for cls in BOTH:
            for values in cases:
                with self.subTest(cls=cls.__name__, values=values):
                    tree = cls(values)
                    self.assertIs(tree.delete(5), True)
                    self.check(tree, [v for v in values if v != 5])

    def test_delete_the_root_until_empty(self):
        rng = random.Random(420)
        for cls in BOTH:
            values = rng.sample(range(-200, 200), 150)
            tree, left = cls(values), set(values)
            while left:
                root = tree.levels()[0][0]
                self.assertIs(tree.delete(root), True)
                left.remove(root)
                self.check(tree, left)

    def test_random_operations_against_a_set(self):
        rng = random.Random(42)
        for cls in BOTH:
            for span in (6, 25, 120):
                tree, model = cls(), set()
                for _ in range(1500):
                    value = rng.randint(-span, span)
                    action = rng.choice(("insert", "delete", "search"))
                    present = value in model
                    if action == "insert":
                        self.assertIs(tree.insert(value), not present)
                        model.add(value)
                    elif action == "delete":
                        before = tree.height()
                        self.assertIs(tree.delete(value), present)
                        model.discard(value)
                        self.assertLessEqual(tree.height(), before)
                    else:
                        self.assertIs(tree.search(value), present)
                    self.check(tree, model)


class PlainShapeTests(TreeCase):
    def test_insert_only_shape_matches_brute_force(self):
        rng = random.Random(7)
        for _ in range(200):
            values = [rng.randint(0, 40) for _ in range(rng.randint(0, 30))]
            self.assertEqual(BinarySearchTree(values).levels(), expected_levels(values))

    def test_very_deep_tree(self):
        size = 3000  # far more than the default recursion limit
        for values in (range(size), range(size - 1, -1, -1)):
            tree = BinarySearchTree(values)
            self.assertEqual(tree.height(), size)
            self.assertEqual(tree.to_list(), list(range(size)))
            for value in (0, size // 2, size - 1):
                self.assertIs(tree.search(value), True)
                self.assertIs(tree.delete(value), True)
                self.assertIs(tree.search(value), False)
            self.assertEqual(tree.height(), size - 3)


class BalancedShapeTests(TreeCase):
    def test_all_orders_of_three_give_the_same_shape(self):
        for order in itertools.permutations([1, 2, 3]):
            with self.subTest(order=order):
                self.assertEqual(BalancedSearchTree(order).levels(), [[2], [1, 3]])

    def test_every_delete_from_the_thinnest_trees(self):
        for height in range(1, 8):
            levels = fewest_nodes_levels(height)
            values = list(itertools.chain.from_iterable(levels))
            for sign in (1, -1):  # -1 gives the mirror image
                for gone in values:
                    tree = BalancedSearchTree(sign * v for v in values)
                    self.assertEqual(tree.height(), height)
                    self.assertIs(tree.delete(sign * gone), True)
                    self.check(tree, [sign * v for v in values if v != gone])

    def test_large_sorted_input_stays_shallow(self):
        size = 20000
        for values in (range(size), range(size - 1, -1, -1)):
            tree = BalancedSearchTree(values)
            self.check(tree, range(size))
            self.assertLessEqual(tree.height(), 20)
            for value in range(0, size, 2):
                self.assertIs(tree.delete(value), True)
            self.check(tree, range(1, size, 2))
            self.assertLessEqual(tree.height(), 18)


if __name__ == "__main__":
    unittest.main()

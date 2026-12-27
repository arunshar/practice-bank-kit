"""Tests for m038. The helpers in this file build every tree."""
import random
import tracemalloc
import unittest

from solution import (TreeNode, sum_root_to_leaf, sum_root_to_leaf_constant_space,
                      sum_root_to_leaf_mod, sum_root_to_leaf_recursive)

EXACT = (sum_root_to_leaf, sum_root_to_leaf_recursive, sum_root_to_leaf_constant_space)
ANY_DEPTH = (sum_root_to_leaf, sum_root_to_leaf_constant_space)
BIG = 10 ** 9 + 7


def t(val, left=None, right=None):
    return TreeNode(val, left, right)


def chain(digits, sides):
    """Hang each node on the next side ("L" or "R") of the node before it."""
    root = node = t(digits[0])
    for i, digit in enumerate(digits[1:]):
        child = t(digit)
        if sides[i % len(sides)] == "L":
            node.left = child
        else:
            node.right = child
        node = child
    return root


def comb(levels, spine_side):
    """A chain of zeros in which every node but the last also has a leaf on the other side."""
    root = node = t(0)
    for _ in range(levels - 1):
        if spine_side == "L":
            node.left, node.right = t(0), t(0)
            node = node.left
        else:
            node.left, node.right = t(0), t(0)
            node = node.right
    return root


def snapshot(root):
    """List every node with its value and links, without recursion."""
    rows, stack = [], [root] if root else []
    while stack:
        node = stack.pop()
        rows.append((id(node), node.val, id(node.left), id(node.right)))
        stack.extend(child for child in (node.right, node.left) if child is not None)
    return rows


def random_tree(rng, size, digits=range(10)):
    """Attach each new node at a random free place."""
    if size == 0:
        return None
    root = t(rng.choice(digits))
    free = [(root, "left"), (root, "right")]
    for _ in range(size - 1):
        parent, side = free.pop(rng.randrange(len(free)))
        child = t(rng.choice(digits))
        setattr(parent, side, child)
        free += [(child, "left"), (child, "right")]
    return root


def brute_force(root):
    """Collect the text of every path, then convert and add."""
    def paths(node):
        if node.left is None and node.right is None:
            return [str(node.val)]
        return [str(node.val) + tail
                for child in (node.left, node.right) if child is not None
                for tail in paths(child)]
    return sum(int(text) for text in paths(root)) if root else 0


class ExampleTests(unittest.TestCase):
    def check(self, root, expected):
        before = snapshot(root)
        for function in EXACT:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(root), expected)
                self.assertEqual(snapshot(root), before)
        self.assertEqual(sum_root_to_leaf_mod(root, BIG), expected % BIG)
        self.assertEqual(sum_root_to_leaf_mod(root, 7), expected % 7)

    def test_two_leaves(self):
        self.check(t(3, t(1), t(6)), 67)

    def test_three_leaves(self):
        self.check(t(2, t(7, None, t(5)), t(4, t(8), t(1))), 764)

    def test_single_node(self):
        self.check(t(7), 7)

    def test_skewed(self):
        self.check(t(5, None, t(2, None, t(9))), 529)

    def test_zero_digits(self):
        self.check(t(0, t(4), t(0, t(0), t(6))), 10)

    def test_empty_tree(self):
        self.check(None, 0)

    def test_single_zero(self):
        self.check(t(0), 0)

    def test_one_child_is_not_a_leaf(self):
        self.check(t(1, t(2)), 12)
        self.check(t(1, None, t(2)), 12)
        self.check(t(1, t(2, t(3)), t(4)), 137)

    def test_zero_child_still_counts_as_a_node(self):
        self.check(t(1, t(0)), 10)
        self.check(t(1, t(0), t(0)), 20)

    def test_equal_numbers_both_count(self):
        self.check(t(1, t(2), t(2)), 24)

    def test_left_subtree_ends_in_a_node_with_a_left_child(self):
        self.check(t(1, t(2, t(3), t(4, t(5))), t(6)), 123 + 1245 + 16)


class ValidationTests(unittest.TestCase):
    def test_bad_values_raise_and_leave_the_tree_alone(self):
        for bad in (-1, 10, 12, "3", "\u0663", None, 2.0, True):
            for place in range(3):
                values = [1, 2, 3]
                values[place] = bad
                root = t(4, t(values[0], t(5), t(values[1])), t(values[2]))
                before = snapshot(root)
                for function in EXACT + (lambda r: sum_root_to_leaf_mod(r, 11),):
                    with self.subTest(bad=bad, place=place):
                        with self.assertRaises(ValueError):
                            function(root)
                        self.assertEqual(snapshot(root), before)

    def test_bad_root_raises(self):
        for function in EXACT:
            with self.assertRaises(ValueError):
                function(t(-1))

    def test_bad_modulus_raises(self):
        for bad in (0, -5, 2.0, "7", None, True):
            for root in (None, t(1)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    sum_root_to_leaf_mod(root, bad)

    def test_modulus_one(self):
        self.assertEqual(sum_root_to_leaf_mod(t(3, t(1), t(6)), 1), 0)

    def test_sum_equal_to_the_modulus(self):
        self.assertEqual(sum_root_to_leaf_mod(t(3, t(1), t(6)), 67), 0)
        self.assertEqual(sum_root_to_leaf_mod(t(3, t(1), t(6)), 68), 67)


class DeepTreeTests(unittest.TestCase):
    def test_moderate_height_for_every_version(self):
        for sides in ("L", "R", "LR"):
            root = chain([1] * 500, sides)
            for function in EXACT:
                with self.subTest(sides=sides, function=function.__name__):
                    self.assertEqual(function(root), (10 ** 500 - 1) // 9)

    def test_very_deep_chain(self):
        # A chain of n ones spells (10^n - 1) / 9.
        for sides in ("L", "R", "LR"):
            root = chain([1] * 20_000, sides)
            for function in ANY_DEPTH:
                with self.subTest(sides=sides, function=function.__name__):
                    self.assertTrue(function(root) == (10 ** 20_000 - 1) // 9)

    def test_modulus_on_a_chain_of_100_000(self):
        n = 100_000
        expected = (pow(10, n, 9 * BIG) - 1) // 9 % BIG
        self.assertEqual(sum_root_to_leaf_mod(chain([1] * n, "LR"), BIG), expected)

    def test_modulus_keeps_numbers_small(self):
        # Full-size prefixes of a 5,000-level comb would need several megabytes.
        for side in "LR":
            root = comb(5_000, side)
            node = root
            while node is not None:
                node.val = 9
                node = node.left if side == "L" else node.right
            tracemalloc.start()
            try:
                sum_root_to_leaf_mod(root, BIG)
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            self.assertLess(peak, 2_000_000)

    def test_constant_space_does_not_grow_with_height(self):
        # All digits are zero, so the numbers stay tiny and only node storage could grow.
        for side in "LR":
            root = comb(20_000, side)
            tracemalloc.start()
            try:
                result = sum_root_to_leaf_constant_space(root)
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            with self.subTest(side=side):
                self.assertEqual(result, 0)
                self.assertLess(peak, 50_000)


class AdversarialTests(unittest.TestCase):
    def test_bad_leaf_of_a_deep_tree_raises_and_restores_links(self):
        for sides in ("L", "R", "LR"):
            root = chain([1] * 3_000 + [10], sides)
            before = snapshot(root)
            for function in ANY_DEPTH:
                with self.subTest(sides=sides, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(root)
                    self.assertTrue(snapshot(root) == before)

    def test_deep_return_drops_the_right_number_of_digits(self):
        # The left subtree is a right chain of 9s, and the right child follows the root digit.
        for length in (1, 2, 3, 50):
            root = t(9, chain([9] * length, "R"), t(8))
            for function in EXACT:
                with self.subTest(length=length, function=function.__name__):
                    self.assertEqual(function(root), 10 ** (length + 1) - 1 + 98)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(38)
        for _ in range(2_000):
            digits = rng.choice([range(10), (0, 1), (0, 9)])
            root = random_tree(rng, rng.randrange(0, 25), digits)
            expected = brute_force(root)
            before = snapshot(root)
            for function in EXACT:
                self.assertEqual(function(root), expected, function.__name__)
                self.assertEqual(snapshot(root), before)
            modulus = rng.randrange(1, 200)
            self.assertEqual(sum_root_to_leaf_mod(root, modulus), expected % modulus)


if __name__ == "__main__":
    unittest.main()

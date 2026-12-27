"""Tests for b060. Any valid tree is accepted, so the tests check rules and not one shape.

Every helper and every input node class lives in this file. The tests import only functions.
"""
import random
import unittest
from dataclasses import dataclass
from typing import Any

from solution import (
    is_height_balanced_bst,
    rebalance_bst,
    sorted_array_to_bst,
    sorted_array_to_count_bst,
    sorted_list_to_bst,
)


class Node:
    """An input tree node."""

    def __init__(self, val, left=None, right=None):
        self.val, self.left, self.right = val, left, right


@dataclass
class DataNode:
    """A dataclass node. It compares by value, so Python makes it unhashable."""

    val: int
    left: Any = None
    right: Any = None


class Link:
    """An input linked list node."""

    def __init__(self, val, next=None):
        self.val, self.next = val, next


def make_list(values):
    head = None
    for value in reversed(values):
        head = Link(value, head)
    return head


def read_list(head):
    out = []
    while head is not None:
        out.append(head.val)
        head = head.next
    return out


def items(root):
    """In-order nodes, by recursion. It is used only on output trees and small trees."""
    return [] if root is None else items(root.left) + [root] + items(root.right)


def values_of(root):
    return [node.val for node in items(root)]


def height(root):
    return 0 if root is None else 1 + max(height(root.left), height(root.right))


def brute_balanced(root):
    """The definition, written directly: recompute both heights at every node."""
    return root is None or (abs(height(root.left) - height(root.right)) <= 1
                            and brute_balanced(root.left) and brute_balanced(root.right))


def shape(root):
    return None if root is None else (root.val, shape(root.left), shape(root.right))


def all_trees(values):
    """Every search tree on these increasing values, as nested tuples."""
    if not values:
        return [None]
    return [(values[i], left, right) for i in range(len(values))
            for left in all_trees(values[:i]) for right in all_trees(values[i + 1:])]


def to_nodes(tree):
    return None if tree is None else Node(tree[0], to_nodes(tree[1]), to_nodes(tree[2]))


def all_balanced_trees(values):
    return {t for t in all_trees(values) if brute_balanced(to_nodes(t))}


def plain_insert(values):
    """Insert the values one by one into an unbalanced search tree."""
    root = None
    for value in values:
        if root is None:
            root = Node(value)
            continue
        node = root
        while True:
            side = "left" if value < node.val else "right"
            child = getattr(node, side)
            if child is None:
                setattr(node, side, Node(value))
                break
            node = child
    return root


def chain(values, side):
    """A chain that starts at values[0] and goes down on one side."""
    root = Node(values[0])
    node = root
    for value in values[1:]:
        setattr(node, side, Node(value))
        node = getattr(node, side)
    return root


class Base(unittest.TestCase):
    def check(self, root, values):
        self.assertEqual(values_of(root), list(values))
        self.assertTrue(brute_balanced(root), values)

    def test_question_examples(self):
        for values in ([-8, -3, 0, 4, 9], [2, 5], [7], [1, 2, 3, 4, 5, 6, 7]):
            self.check(sorted_array_to_bst(values), values)

    def test_empty(self):
        self.assertIsNone(sorted_array_to_bst([]))

    def test_single_value_is_a_leaf(self):
        root = sorted_array_to_bst([7])
        self.assertEqual((root.val, root.left, root.right), (7, None, None))

    def test_three_values_have_one_valid_shape(self):
        root = sorted_array_to_bst([1, 2, 3])
        self.assertEqual(shape(root), (2, (1, None, None), (3, None, None)))

    def test_every_small_size_against_brute_force(self):
        counts = []
        for n in range(9):
            values = [3 * i - 7 for i in range(n)]
            valid = all_balanced_trees(values)
            counts.append(len(valid))
            self.assertIn(shape(sorted_array_to_bst(values)), valid)
        self.assertEqual(counts[:7], [1, 1, 2, 1, 4, 6, 4])

    def test_every_size_to_300(self):
        for n in range(301):
            self.check(sorted_array_to_bst(list(range(n))), range(n))

    def test_height_is_the_smallest_possible(self):
        # A tree of height h holds at most 2**h - 1 values.
        for n in range(200):
            values = list(range(-n, n, 2))
            trees = [sorted_array_to_bst(values), sorted_list_to_bst(make_list(values)),
                     sorted_array_to_count_bst(values)]
            self.assertEqual([height(t) for t in trees], [n.bit_length()] * 3)

    def test_error_at_the_very_end_of_a_long_array(self):
        for last in (998, 999):
            with self.assertRaises(ValueError):
                sorted_array_to_bst(list(range(1000)) + [last])

    def test_random(self):
        rng = random.Random(60)
        for _ in range(300):
            values = sorted(rng.sample(range(-1000, 1000), rng.randint(0, 60)))
            self.check(sorted_array_to_bst(values), values)

    def test_input_is_unchanged_and_tuple_works(self):
        values = [1, 4, 6, 9]
        sorted_array_to_bst(values)
        self.assertEqual(values, [1, 4, 6, 9])
        self.check(sorted_array_to_bst((1, 4, 6, 9)), values)

    def test_large_input(self):
        n = 100_000
        root = sorted_array_to_bst(range(n))
        seen, stack = [], [root]
        while stack:
            node = stack.pop()
            if node is not None:
                seen.append(node.val)
                stack += [node.left, node.right]
        self.assertEqual(sorted(seen), list(range(n)))
        self.assertTrue(brute_balanced(root))

    def test_bad_input(self):
        for bad in ([1, 1], [2, 1], [1, 2, 3, 3], [0, 5, 4], [1.0], [True], ["1"], [None],
                    [1, 2.5]):
            with self.assertRaises(ValueError, msg=bad):
                sorted_array_to_bst(bad)


class FromLinkedList(unittest.TestCase):
    def test_example_and_edges(self):
        self.assertIsNone(sorted_list_to_bst(None))
        for values in ([-8, -3, 0, 4, 9], [7], [2, 5]):
            root = sorted_list_to_bst(make_list(values))
            self.assertEqual(values_of(root), values)
            self.assertTrue(brute_balanced(root))

    def test_every_size_and_list_is_unchanged(self):
        for n in range(150):
            values = [2 * i - 50 for i in range(n)]
            head = make_list(values)
            root = sorted_list_to_bst(head)
            self.assertEqual(values_of(root), values)
            self.assertTrue(brute_balanced(root))
            self.assertEqual(read_list(head), values)

    def test_long_list(self):
        n = 50_000
        root = sorted_list_to_bst(make_list(range(n)))
        self.assertEqual(values_of(root), list(range(n)))
        self.assertTrue(brute_balanced(root))

    def test_bad_input(self):
        for bad in ([1, 1], [3, 2], [1, 2, 2], [False], [1.5], [1, "2"]):
            with self.assertRaises(ValueError, msg=bad):
                sorted_list_to_bst(make_list(bad))

    def test_cycle_is_rejected(self):
        head = make_list([1, 2, 3])
        head.next.next.next = head.next
        with self.assertRaises(ValueError):
            sorted_list_to_bst(head)


class WithRepeats(unittest.TestCase):
    def pairs(self, root):
        return [(node.val, node.count) for node in items(root)]

    def test_examples(self):
        root = sorted_array_to_count_bst([1, 1, 2, 3, 3, 3])
        self.assertEqual(self.pairs(root), [(1, 2), (2, 1), (3, 3)])
        self.assertEqual(root.val, 2)
        root = sorted_array_to_count_bst([2, 2, 2])
        self.assertEqual((self.pairs(root), height(root)), ([(2, 3)], 1))
        self.assertIsNone(sorted_array_to_count_bst([]))

    def test_random(self):
        rng = random.Random(61)
        for _ in range(300):
            values = sorted(rng.randint(-8, 8) for _ in range(rng.randint(0, 40)))
            root = sorted_array_to_count_bst(values)
            expected = [(v, values.count(v)) for v in sorted(set(values))]
            self.assertEqual(self.pairs(root), expected)
            self.assertTrue(brute_balanced(root))

    def test_bad_input(self):
        for bad in ([2, 1], [1, 1, 0], [1, True], [1.0]):
            with self.assertRaises(ValueError, msg=bad):
                sorted_array_to_count_bst(bad)


class Rebalance(unittest.TestCase):
    def test_example_and_empty(self):
        self.assertIsNone(rebalance_bst(None))
        old = chain([1, 2, 3, 4, 5], "right")
        new = rebalance_bst(old)
        self.assertEqual(values_of(new), [1, 2, 3, 4, 5])
        self.assertTrue(brute_balanced(new))
        self.assertEqual(height(old), 5)  # the input tree is unchanged

    def test_random(self):
        rng = random.Random(62)
        for _ in range(200):
            values = rng.sample(range(-200, 200), rng.randint(0, 40))
            old = plain_insert(values)
            before = shape(old)
            new = rebalance_bst(old)
            self.assertEqual(values_of(new), sorted(values))
            self.assertTrue(brute_balanced(new))
            self.assertEqual(shape(old), before)

    def test_deep_chains(self):
        n = 20_000
        for old in (chain(range(n), "right"), chain(range(n - 1, -1, -1), "left")):
            new = rebalance_bst(old)
            self.assertEqual(values_of(new), list(range(n)))
            self.assertTrue(brute_balanced(new))

    def test_not_a_search_tree(self):
        for bad in (Node(1, Node(2)), Node(1, None, Node(1)),
                    Node(5, Node(3, None, Node(6)), Node(8))):
            with self.assertRaises(ValueError):
                rebalance_bst(bad)


class Checker(unittest.TestCase):
    def test_every_small_tree(self):
        for n in range(8):
            values = list(range(n))
            valid = all_balanced_trees(values)
            for tree in all_trees(values):
                self.assertIs(is_height_balanced_bst(to_nodes(tree)), tree in valid)

    def test_order_errors(self):
        self.assertFalse(is_height_balanced_bst(Node(1, Node(2))))
        self.assertFalse(is_height_balanced_bst(Node(1, Node(1))))
        self.assertFalse(is_height_balanced_bst(Node(1, None, Node(1))))
        # Each parent and child pair is fine here, but 6 sits on the left of 5.
        self.assertFalse(is_height_balanced_bst(Node(5, Node(3, None, Node(6)), Node(8))))

    def test_balance_is_checked_below_the_root(self):
        # The root has two subtrees of height 3, but nodes 3 and 5 are not balanced.
        left = Node(3, Node(2, Node(1)))
        right = Node(5, None, Node(6, None, Node(7)))
        self.assertFalse(is_height_balanced_bst(Node(4, left, right)))

    def test_unhashable_nodes(self):
        self.assertTrue(is_height_balanced_bst(DataNode(2, DataNode(1), DataNode(3))))
        self.assertFalse(is_height_balanced_bst(DataNode(1, None, DataNode(2, None, DataNode(3)))))

    def test_deep_chain(self):
        self.assertFalse(is_height_balanced_bst(chain(range(20_000), "right")))


if __name__ == "__main__":
    unittest.main()

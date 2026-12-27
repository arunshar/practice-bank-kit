"""Tests for f061. Run with: practicebank test f061 --target solution"""

import random
import unittest
from collections import deque

from solution import (
    DirectionIndex,
    ParentNode,
    TreeNode,
    directions,
    directions_with_parents,
)

EXAMPLE = [5, 1, 2, 3, None, 6, 4]
EXAMPLE_CASES = [
    (3, 6, "UURL"),
    (6, 3, "UULL"),
    (5, 4, "RR"),
    (4, 5, "UU"),
    (6, 4, "UR"),
]


def build(values):
    """Build a tree from a level-order list with None for a missing child."""
    if not values:
        return None
    root = TreeNode(values[0])
    queue = deque([root])
    rest = iter(values[1:])
    while queue:
        node = queue.popleft()
        for side in ("left", "right"):
            value = next(rest, None)
            if value is not None:
                child = TreeNode(value)
                setattr(node, side, child)
                queue.append(child)
    return root


def with_parents(root):
    """Copy a tree into ParentNode objects and return them keyed by value."""
    copies = {root.val: ParentNode(root.val)}
    stack = [root]
    while stack:
        node = stack.pop()
        for side in ("left", "right"):
            child = getattr(node, side)
            if child is not None:
                copy = ParentNode(child.val, parent=copies[node.val])
                setattr(copies[node.val], side, copy)
                copies[child.val] = copy
                stack.append(child)
    return copies


def random_tree(rng, size):
    """Attach nodes one by one to random free slots, with shuffled values."""
    values = list(range(1, size + 1))
    rng.shuffle(values)
    root = TreeNode(values[0])
    slots = [(root, "left"), (root, "right")]
    for value in values[1:]:
        # Favor recent slots half of the time, so that some trees are deep.
        low = max(0, len(slots) - 2) if rng.random() < 0.5 else 0
        parent, side = slots.pop(rng.randrange(low, len(slots)))
        node = TreeNode(value)
        setattr(parent, side, node)
        slots += [(node, "left"), (node, "right")]
    return root


def brute_force(root, start, dest):
    """Flood out from start over all edges, carrying the letters so far."""
    edges = {}
    stack = [root]
    while stack:
        node = stack.pop()
        edges.setdefault(node.val, [])
        for letter, child in (("L", node.left), ("R", node.right)):
            if child is not None:
                edges[node.val].append((letter, child.val))
                edges.setdefault(child.val, []).append(("U", node.val))
                stack.append(child)
    queue = deque([(start, "")])
    seen = {start}
    while queue:
        value, path = queue.popleft()
        if value == dest:
            return path
        for letter, other in edges[value]:
            if other not in seen:
                seen.add(other)
                queue.append((other, path + letter))
    raise AssertionError("dest was not reached")


def chain(size, side):
    """Build a chain with values 1 to size from the top down."""
    root = node = TreeNode(1)
    for value in range(2, size + 1):
        child = TreeNode(value)
        setattr(node, side, child)
        node = child
    return root


class DirectionsTest(unittest.TestCase):
    def test_examples(self):
        root = build(EXAMPLE)
        for start, dest, expected in EXAMPLE_CASES:
            with self.subTest(start=start, dest=dest):
                self.assertEqual(directions(root, start, dest), expected)
        self.assertEqual(directions(build([2, 1]), 2, 1), "L")

    def test_same_node_gives_empty_walk(self):
        root = build(EXAMPLE)
        for value in range(1, 7):
            self.assertEqual(directions(root, value, value), "")
        self.assertEqual(directions(build([1]), 1, 1), "")

    def test_equal_letters_after_the_split_are_kept(self):
        # Both walks from the root end in "L", but only the start is shared.
        root = build([1, 2, 3, 4, None, 5])
        self.assertEqual(directions(root, 4, 5), "UURL")

    def test_missing_targets(self):
        root = build(EXAMPLE)
        for bad in (0, -1, 7, None, "3", 3.0, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    directions(root, bad, 3)
                with self.assertRaises(ValueError):
                    directions(root, 3, bad)
                with self.assertRaises(ValueError):
                    directions(root, bad, bad)

    def test_empty_tree(self):
        with self.assertRaises(ValueError):
            directions(None, 1, 1)

    def test_bad_node_values(self):
        for values in ([1, 2, 2], [1, 3], [0, 1], [2], [-1, 1], [1, "2"]):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    directions(build(values), 1, 1)

    def test_cycle_is_reported(self):
        root = build([1, 2])
        root.left.left = root
        with self.assertRaises(ValueError):
            directions(root, 1, 2)

    def test_deep_chains(self):
        size = 100_000
        for side, letter in (("left", "L"), ("right", "R")):
            root = chain(size, side)
            self.assertEqual(directions(root, 1, size), letter * (size - 1))
            self.assertEqual(directions(root, size, 1), "U" * (size - 1))

    def test_random_trees_against_brute_force(self):
        rng = random.Random(61)
        for _ in range(400):
            size = rng.randint(1, 14)
            root = random_tree(rng, size)
            index = DirectionIndex(root)
            nodes = with_parents(root)
            for _ in range(12):
                start, dest = rng.randint(1, size), rng.randint(1, size)
                expected = brute_force(root, start, dest)
                self.assertEqual(directions(root, start, dest), expected)
                self.assertEqual(index.directions(start, dest), expected)
                self.assertEqual(
                    directions_with_parents(nodes[start], nodes[dest]), expected
                )


    def test_two_long_arms(self):
        # The answer goes all the way up one arm and down the other one. Both
        # arms repeat one letter, so only the first move tells them apart.
        size = 30_001
        half = size // 2
        root = TreeNode(1)
        ends = []
        for side, first in (("left", 2), ("right", 2 + half)):
            node = root
            for value in range(first, first + half):
                child = TreeNode(value)
                # The first move leaves the root, and all later moves are "L".
                setattr(node, side if node is root else "left", child)
                node = child
            ends.append(node.val)
        expected = "U" * half + "R" + "L" * (half - 1)
        nodes = with_parents(root)
        self.assertEqual(directions(root, *ends), expected)
        self.assertEqual(DirectionIndex(root).directions(*ends), expected)
        self.assertEqual(
            directions_with_parents(nodes[ends[0]], nodes[ends[1]]), expected
        )


class ParentLinksTest(unittest.TestCase):
    def test_examples(self):
        nodes = with_parents(build(EXAMPLE))
        for start, dest, expected in EXAMPLE_CASES:
            with self.subTest(start=start, dest=dest):
                self.assertEqual(
                    directions_with_parents(nodes[start], nodes[dest]), expected
                )

    def test_same_node(self):
        lone = ParentNode(1)
        self.assertEqual(directions_with_parents(lone, lone), "")

    def test_repeated_values_are_safe(self):
        root = ParentNode(7)
        root.left = ParentNode(7, parent=root)
        root.right = ParentNode(7, parent=root)
        self.assertEqual(directions_with_parents(root.left, root.right), "UR")
        self.assertEqual(directions_with_parents(root.right, root.left), "UL")

    def test_different_trees(self):
        with self.assertRaises(ValueError):
            directions_with_parents(ParentNode(1), ParentNode(1))

    def test_broken_link(self):
        root = ParentNode(1)
        stray = ParentNode(2, parent=root)
        with self.assertRaises(ValueError):
            directions_with_parents(root, stray)
        with self.assertRaises(ValueError):
            directions_with_parents(stray, root)

    def test_deep_chain(self):
        size = 50_000
        nodes = with_parents(chain(size, "right"))
        self.assertEqual(
            directions_with_parents(nodes[1], nodes[size]), "R" * (size - 1)
        )
        self.assertEqual(
            directions_with_parents(nodes[size], nodes[1]), "U" * (size - 1)
        )


class DirectionIndexTest(unittest.TestCase):
    def test_examples(self):
        index = DirectionIndex(build(EXAMPLE))
        for start, dest, expected in EXAMPLE_CASES:
            with self.subTest(start=start, dest=dest):
                self.assertEqual(index.directions(start, dest), expected)
        self.assertEqual(index.directions(2, 2), "")

    def test_missing_targets(self):
        index = DirectionIndex(build(EXAMPLE))
        for bad in (0, -1, 7, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    index.directions(bad, 3)
                with self.assertRaises(ValueError):
                    index.directions(3, bad)
                with self.assertRaises(ValueError):
                    index.directions(bad, bad)

    def test_index_answers_for_the_tree_as_it_was_built(self):
        root = build(EXAMPLE)
        index = DirectionIndex(root)
        root.left, root.right = root.right, root.left
        self.assertEqual(index.directions(3, 6), "UURL")
        self.assertEqual(directions(root, 3, 6), "UULL")

    def test_empty_and_bad_trees(self):
        with self.assertRaises(ValueError):
            DirectionIndex(None).directions(1, 1)
        with self.assertRaises(ValueError):
            DirectionIndex(build([1, 2, 2]))

    def test_deep_tree_with_many_short_queries(self):
        size = 100_000
        index = DirectionIndex(chain(size, "left"))
        for value in range(size - 20_000, size):
            self.assertEqual(index.directions(value, value + 1), "L")
            self.assertEqual(index.directions(value + 1, value), "U")


if __name__ == "__main__":
    unittest.main()

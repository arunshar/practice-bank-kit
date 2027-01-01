"""Tests for g136. They import only public names from the module solution."""

import random
import unittest
from collections import deque

from solution import (TreeNode, longest_path_any_direction, longest_path_in_graph,
                      longest_path_nodes, longest_rising_path)


def build(values):
    """Build a binary tree from a level-order list with None for a gap."""
    if not values:
        return None
    root = TreeNode(values[0])
    waiting = deque([root])
    i = 1
    while i < len(values):
        node = waiting.popleft()
        for side in ("left", "right"):
            if i < len(values):
                if values[i] is not None:
                    child = TreeNode(values[i])
                    setattr(node, side, child)
                    waiting.append(child)
                i += 1
    return root


def brute(values, edges, directed=False):
    """Walk from every node to neighbors with value + 1, and keep the longest walk.

    With directed=True, a walk uses each edge only from first to second.
    """
    links = {i: set() for i in range(len(values))}
    for u, v in edges:
        links[u].add(v)
        if not directed:
            links[v].add(u)

    def walk(node):
        return 1 + max((walk(b) for b in links[node] if values[b] == values[node] + 1), default=0)

    return max(map(walk, links), default=0)


def random_binary(rng, n, low, high):
    """Return a random binary tree of n nodes, its values and its edges."""
    values = [rng.randint(low, high)]
    nodes, edges = [TreeNode(values[0])], []
    free = [(0, "left"), (0, "right")]
    for i in range(1, n):
        slot = rng.randrange(len(free)) if rng.random() < 0.5 else len(free) - 1
        parent, side = free.pop(slot)
        # Values near the parent's value make long chains common.
        value = values[parent] + rng.choice((-1, 1, 1, 0)) if rng.random() < 0.8 else rng.randint(low, high)
        values.append(value)
        nodes.append(TreeNode(value))
        setattr(nodes[parent], side, nodes[i])
        edges.append((parent, i))
        free += [(i, "left"), (i, "right")]
    return nodes[0], values, edges


def chain(values, side="left"):
    """Return the nodes of a tree that is one long chain."""
    nodes = [TreeNode(value) for value in values]
    for a, b in zip(nodes, nodes[1:]):
        setattr(a, side, b)
    return nodes


def take_apart(nodes):
    """Cut all links, so that freeing a deep chain is not deeply nested."""
    for node in nodes:
        node.left = node.right = None


# tree, longest downward path, longest path in any direction
CASES = [
    ([1, None, 3, 2, 4, None, None, None, 5], 3, 4),
    ([2, 1, 3], 2, 3),
    ([5, 4, 4, 3, None, None, 6], 1, 3),
    ([3, 4, 4, 5, None, None, 5], 3, 3),
    ([7, 7, 7], 1, 1),
    ([4], 1, 1),
    ([], 0, 0),
    ([1, 2], 2, 2),
    ([2, 1], 1, 2),
    ([2, None, 1], 1, 2),
    ([1, 3, 3], 1, 1),
    ([0, -1, 1, -2, None, None, 2], 3, 5),
    ([-1, 0], 2, 2),
    ([9, 1, 1, 2, 0, 2, None, 3], 3, 4),
    ([1, 2, 2], 2, 2),
]


class TreeTests(unittest.TestCase):
    def check_nodes(self, root, expected_length):
        path = longest_path_nodes(root)
        self.assertEqual(len(path), expected_length)
        for a, b in zip(path, path[1:]):
            self.assertEqual(b.val, a.val + 1)
            self.assertTrue(any(x is y for x, y in
                                ((a.left, b), (a.right, b), (b.left, a), (b.right, a))))
        found = [root] if root else []
        for node in found:
            found += [child for child in (node.left, node.right) if child]
        self.assertTrue({id(node) for node in path} <= {id(node) for node in found})

    def test_small_trees(self):
        for values, downward, any_direction in CASES:
            with self.subTest(values=values):
                root = build(values)
                self.assertEqual(longest_rising_path(root), downward)
                self.assertEqual(longest_path_any_direction(root), any_direction)
                self.check_nodes(root, any_direction)

    def test_values_on_the_path(self):
        root = build([1, None, 3, 2, 4, None, None, None, 5])
        self.assertEqual([node.val for node in longest_path_nodes(root)], [2, 3, 4, 5])

    def test_rising_and_falling_arms_do_not_mix(self):
        # Both children are above the parent, so 5-4-5 is not a rising path.
        self.assertEqual(longest_path_any_direction(build([4, 5, 5])), 2)
        self.assertEqual(longest_path_any_direction(build([4, 3, 3])), 2)

    def test_longer_of_two_equal_children(self):
        # Both children hold 5, and only one of them leads on to 6 and 7.
        for values in ([4, 5, 5, 6, None, None, None, 7], [4, 5, 5, None, None, 6, None, 7]):
            with self.subTest(values=values):
                root = build(values)
                self.assertEqual(longest_rising_path(root), 4)
                self.assertEqual(longest_path_any_direction(root), 4)
                self.check_nodes(root, 4)

    def test_best_path_lies_deep_below_a_break(self):
        # The root and its child do not belong to the path 1, 2, 3, 4, 5 around the 3.
        root = TreeNode(50, None, TreeNode(50, build([3, 2, 4, 1, None, None, 5])))
        self.assertEqual(longest_rising_path(root), 3)
        self.assertEqual(longest_path_any_direction(root), 5)
        self.assertEqual([node.val for node in longest_path_nodes(root)], [1, 2, 3, 4, 5])

    def test_deep_chains(self):
        n = 100_000
        for side in ("left", "right"):
            nodes = chain(range(n), side)
            self.assertEqual(longest_rising_path(nodes[0]), n)
            self.assertEqual(longest_path_any_direction(nodes[0]), n)
            self.assertEqual(len(longest_path_nodes(nodes[0])), n)
            take_apart(nodes)
        nodes = chain(range(n, 0, -1))
        self.assertEqual(longest_rising_path(nodes[0]), 1)
        self.assertEqual(longest_path_any_direction(nodes[0]), n)
        take_apart(nodes)

    def test_random_against_brute_force(self):
        rng = random.Random(136)
        longest = 0
        for _ in range(1000):
            root, values, edges = random_binary(rng, rng.randint(1, 16), -2, 3)
            expected = brute(values, edges)
            longest = max(longest, expected)
            self.assertEqual(longest_rising_path(root), brute(values, edges, directed=True),
                             (values, edges))
            self.assertEqual(longest_path_any_direction(root), expected, (values, edges))
            self.assertEqual(longest_path_in_graph(values, edges), expected, (values, edges))
            self.check_nodes(root, expected)
        self.assertGreaterEqual(longest, 7)


class GraphTests(unittest.TestCase):
    def test_question_examples(self):
        self.assertEqual(longest_path_in_graph([3, 2, 4, 4, 5], [(0, 1), (0, 2), (0, 3), (3, 4)]), 4)
        self.assertEqual(longest_path_in_graph([1, 2, 3, 2], [(0, 1), (1, 2), (2, 3), (3, 0)]), 3)

    def test_small_inputs(self):
        self.assertEqual(longest_path_in_graph([], []), 0)
        self.assertEqual(longest_path_in_graph([5], []), 1)
        self.assertEqual(longest_path_in_graph([5, 6], []), 1)
        self.assertEqual(longest_path_in_graph([6, 5], [(0, 1)]), 2)
        self.assertEqual(longest_path_in_graph([6, 5], [(0, 1), (1, 0), (0, 0)]), 2)

    def test_random_graphs(self):
        rng = random.Random(298)
        for _ in range(1000):
            n = rng.randint(1, 9)
            values = [rng.randint(0, 5) for _ in range(n)]
            edges = [(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randint(0, 18))]
            self.assertEqual(longest_path_in_graph(values, edges), brute(values, edges),
                             (values, edges))

    def test_large_star_and_chain(self):
        n = 100_000
        self.assertEqual(longest_path_in_graph(range(n), [(i + 1, i) for i in range(n - 1)]), n)
        self.assertEqual(longest_path_in_graph([1] + [2] * (n - 1), [(0, i) for i in range(1, n)]), 2)

    def test_bad_edges(self):
        for edge in ((0, 2), (-1, 0), (0, "1"), (0, True), (0, 1.0), (0,), (0, 1, 1)):
            with self.subTest(edge=edge), self.assertRaises(ValueError):
                longest_path_in_graph([1, 2], [edge])
        with self.assertRaises(ValueError):
            longest_path_in_graph([], [(0, 0)])


if __name__ == "__main__":
    unittest.main()

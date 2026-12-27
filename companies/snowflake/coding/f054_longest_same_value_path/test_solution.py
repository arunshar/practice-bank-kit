"""Tests for f054. Run with: practicebank test f054 --target solution"""
import copy
import random
import unittest
from collections import deque

from solution import (TreeNode, longest_same_value_descent,
                      longest_same_value_edges, longest_same_value_nodes,
                      longest_same_value_path)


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
    """Walk from every node through equal values and keep the longest walk.

    With directed=True, a walk follows each edge only from first to second.
    """
    links = {i: [] for i in range(len(values))}
    for u, v in edges:
        links[u].append(v)
        if not directed:
            links[v].append(u)
    best = 0
    for start in links:
        stack = [(start, None, 0)]
        while stack:
            node, came_from, length = stack.pop()
            best = max(best, length)
            for other in links[node]:
                if other != came_from and values[other] == values[start]:
                    stack.append((other, node, length + 1))
    return best


def random_binary(rng, n, kinds):
    """Return a random binary tree of n nodes, its values and its edges."""
    values = [rng.randint(-1, kinds - 2) for _ in range(n)]
    nodes = [TreeNode(value) for value in values]
    free = [(0, "left"), (0, "right")]
    edges = []
    for i in range(1, n):
        slot = rng.randrange(len(free))
        if rng.random() < 0.5:
            slot = len(free) - 1
        parent, side = free.pop(slot)
        setattr(nodes[parent], side, nodes[i])
        edges.append((parent, i))
        free += [(i, "left"), (i, "right")]
    return nodes[0], values, edges


def all_nodes(root):
    found = [] if root is None else [root]
    for node in found:
        found += [c for c in (node.left, node.right) if c is not None]
    return found


# tree, longest path, longest downward path
CASES = [
    ([5, 4, 5, 1, 1, None, 5], 2, 2),
    ([2, 9, None, 9, 9, 9, None, None, 9], 4, 2),
    ([3, 1, 3, 3], 1, 1),
    ([7, 7, 7, 7, 7], 3, 2),
    ([1, 2, 3], 0, 0),
    ([], 0, 0),
    ([1], 0, 0),
    ([0, 0], 1, 1),
    ([0, None, 0], 1, 1),
    ([-1, -1, -1], 2, 1),
    ([4, 5, 5], 0, 0),                 # equal siblings, different parent
    ([1, 1, 1, 2, 2, 2, 2], 2, 1),     # the children of the arms do not match
    ([1, 4, 5, 4, 4, None, 5], 2, 1),  # a bend below the root
]


class BinaryTreeTests(unittest.TestCase):
    def check_nodes(self, root, expected_length):
        path = longest_same_value_nodes(root)
        self.assertEqual(len(path), expected_length + 1)
        self.assertEqual(len({id(node) for node in path}), len(path))
        self.assertEqual(len({node.val for node in path}), 1)
        for a, b in zip(path, path[1:]):
            self.assertTrue(b is a.left or b is a.right or a is b.left or a is b.right)
        members = {id(node) for node in all_nodes(root)}
        self.assertTrue(all(id(node) in members for node in path))

    def test_small_trees(self):
        for values, length, descent in CASES:
            with self.subTest(values=values):
                root = build(values)
                self.assertEqual(longest_same_value_path(root), length)
                self.assertEqual(longest_same_value_descent(root), descent)
                if root is not None:
                    self.check_nodes(root, length)

    def test_empty_tree_has_no_nodes(self):
        self.assertEqual(longest_same_value_nodes(None), [])

    def test_nodes_of_the_first_example(self):
        root = build([5, 4, 5, 1, 1, None, 5])
        ids = [id(node) for node in longest_same_value_nodes(root)]
        expected = [id(root), id(root.right), id(root.right.right)]
        self.assertIn(ids, (expected, expected[::-1]))

    def test_deep_chain(self):
        n = 100_000
        for side in ("left", "right"):
            root = node = TreeNode(0)
            for _ in range(n - 1):
                child = TreeNode(0)
                setattr(node, side, child)
                node = child
            self.assertEqual(longest_same_value_path(root), n - 1)
            self.assertEqual(longest_same_value_descent(root), n - 1)
            self.assertEqual(len(longest_same_value_nodes(root)), n)
            # Take the chain apart so that cleanup is not deeply nested.
            while root is not None:
                following = getattr(root, side)
                setattr(root, side, None)
                root = following

    def test_equal_values_in_different_objects(self):
        # Large integers built at run time are equal but are not the same object.
        values = [int("1" + "0" * 30) for _ in range(5)]
        self.assertIsNot(values[0], values[1])
        root = build(values)
        self.assertEqual(longest_same_value_path(root), 3)
        self.assertEqual(longest_same_value_descent(root), 2)
        self.check_nodes(root, 3)
        self.assertEqual(longest_same_value_edges(
            values, [(0, 1), (0, 2), (1, 3), (1, 4)]), 3)

    def test_deep_zigzag_with_one_different_node(self):
        n, cut = 50_001, 20_000
        nodes = [TreeNode(-1 if i == cut else 0) for i in range(n)]
        for i in range(n - 1):
            setattr(nodes[i], "left" if i % 2 else "right", nodes[i + 1])
        self.assertEqual(longest_same_value_path(nodes[0]), n - cut - 2)
        self.assertEqual(longest_same_value_descent(nodes[0]), n - cut - 2)
        path = longest_same_value_nodes(nodes[0])
        self.assertEqual({id(path[0]), id(path[-1])}, {id(nodes[cut + 1]), id(nodes[-1])})
        for node in nodes:  # take the chain apart before cleanup
            node.left = node.right = None

    def test_random_against_brute_force(self):
        rng = random.Random(54)
        for _ in range(900):
            root, values, edges = random_binary(rng, rng.randint(1, 18), rng.randint(1, 3))
            expected = brute(values, edges)
            self.assertEqual(longest_same_value_path(root), expected, (values, edges))
            self.assertEqual(longest_same_value_descent(root),
                             brute(values, edges, directed=True), (values, edges))
            self.check_nodes(root, expected)
            self.assertEqual(longest_same_value_edges(values, edges), expected)

    def test_tree_is_not_changed(self):
        root, _, _ = random_binary(random.Random(3), 15, 2)

        def picture():
            return [(id(x), x.val, id(x.left), id(x.right)) for x in all_nodes(root)]

        before = picture()
        longest_same_value_path(root)
        longest_same_value_nodes(root)
        longest_same_value_descent(root)
        self.assertEqual(picture(), before)


class EdgeListTests(unittest.TestCase):
    def test_question_examples(self):
        self.assertEqual(longest_same_value_edges(
            [1, 1, 1, 1, 2], [(0, 1), (0, 2), (0, 3), (3, 4)]), 2)
        self.assertEqual(longest_same_value_edges(
            [4, 4, 4, 4, 4, 6, 4],
            [(0, 1), (1, 2), (2, 3), (1, 4), (4, 5), (5, 6)]), 3)

    def test_smallest_inputs(self):
        self.assertEqual(longest_same_value_edges([], []), 0)
        self.assertEqual(longest_same_value_edges([8], []), 0)
        self.assertEqual(longest_same_value_edges([8, 8], [(1, 0)]), 1)
        self.assertEqual(longest_same_value_edges([8, 9], [(1, 0)]), 0)

    def test_arms_in_any_order(self):
        # Node 0 has matching arms of length 1, 2 and 3, so the answer is 2 + 3.
        edges = [(0, 1), (0, 2), (2, 3), (0, 4), (4, 5), (5, 6)]
        for shift in range(len(edges)):
            self.assertEqual(
                longest_same_value_edges([5] * 7, edges[shift:] + edges[:shift]), 5)

    def test_random_against_brute_force(self):
        rng = random.Random(687)
        for _ in range(900):
            n = rng.randint(1, 18)
            names = list(range(n))
            rng.shuffle(names)
            reach = rng.choice([1, 2, 3, n])  # a small reach makes thin trees
            edges = []
            for i in range(1, n):
                pair = [names[i], names[rng.randrange(max(0, i - reach), i)]]
                rng.shuffle(pair)
                edges.append(tuple(pair))
            rng.shuffle(edges)
            values = [rng.choice([1, 1, 1, 2]) for _ in range(n)]
            self.assertEqual(longest_same_value_edges(values, edges),
                             brute(values, edges), (values, edges))

    def test_large_chain_and_star(self):
        n = 100_000
        chain = [(i, i + 1) for i in range(n - 1)]
        self.assertEqual(longest_same_value_edges([1] * n, chain), n - 1)
        star = [(0, i) for i in range(1, n)]
        self.assertEqual(longest_same_value_edges([1] * n, star), 2)

    def test_bad_input(self):
        cases = {
            "negative label": ([1, 1], [(0, -1)]),
            "label too large": ([1, 1], [(0, 2)]),
            "text label": ([1, 1], [(0, "1")]),
            "boolean label": ([1, 1], [(0, True)]),
            "float label": ([1, 1], [(0, 1.0)]),
            "self-loop": ([1, 1], [(1, 1)]),
            "repeated edge": ([1, 1, 1], [(0, 1), (1, 0)]),
            "cycle and a lone node": ([1] * 4, [(0, 1), (1, 2), (2, 0)]),
            "too few edges": ([1, 1], []),
            "too many edges": ([1, 1], [(0, 1), (0, 1)]),
            "edge without nodes": ([], [(0, 1)]),
            "three labels": ([1, 1], [(0, 1, 1)]),
            "one label": ([1, 1], [(0,)]),
        }
        for name, (values, edges) in cases.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                longest_same_value_edges(values, edges)

    def test_input_is_not_changed(self):
        given = ([1, 1, 2], [[2, 1], [1, 0]])
        before = copy.deepcopy(given)
        longest_same_value_edges(*given)
        self.assertEqual(given, before)


if __name__ == "__main__":
    unittest.main()

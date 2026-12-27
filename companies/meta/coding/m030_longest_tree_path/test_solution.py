"""Tests for m030. Run with: practicebank test m030 --target solution"""
import copy
import random
import unittest
from collections import deque

from solution import (TreeNode, longest_path_binary, longest_path_edges,
                      longest_path_nodes, longest_weighted_path)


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


def brute_weighted(edges):
    """Walk from every node to every other node and keep the largest sum."""
    n = len(edges) + 1
    links = {i: [] for i in range(n)}
    for u, v, w in edges:
        links[u].append((v, w))
        links[v].append((u, w))
    best = 0
    for start in range(n):
        stack = [(start, None, 0)]
        while stack:
            node, came_from, total = stack.pop()
            best = max(best, total)
            for other, w in links[node]:
                if other != came_from:
                    stack.append((other, node, total + w))
    return best


def brute(edges):
    return brute_weighted([(u, v, 1) for u, v in edges])


def random_edges(rng, n):
    """Return a random tree with shuffled labels, edge order and direction."""
    names = list(range(n))
    rng.shuffle(names)
    reach = rng.choice([1, 2, 3, n])  # a small reach makes long thin trees
    edges = []
    for i in range(1, n):
        j = rng.randrange(max(0, i - reach), i)
        pair = [names[i], names[j]]
        rng.shuffle(pair)
        edges.append(tuple(pair))
    rng.shuffle(edges)
    return edges


def random_binary(rng, n):
    """Return a random binary tree of n nodes and its edges."""
    nodes = [TreeNode(rng.randint(-3, 3)) for _ in range(n)]
    free = [(0, "left"), (0, "right")]
    edges = []
    for i in range(1, n):
        slot = rng.randrange(len(free))
        if rng.random() < 0.6:
            slot = len(free) - 1
        parent, side = free.pop(slot)
        setattr(nodes[parent], side, nodes[i])
        edges.append((parent, i))
        free += [(i, "left"), (i, "right")]
    return nodes[0], edges


class BinaryTreeTests(unittest.TestCase):
    def test_question_examples(self):
        self.assertEqual(longest_path_binary(build([1, 2, 3, 4, None, None, 5, 6])), 5)
        off_root = [1, 2, None, 3, 6, 4, None, None, 7, 5, None, None, 8]
        self.assertEqual(longest_path_binary(build(off_root)), 6)
        self.assertEqual(longest_path_binary(build([1, 2])), 1)
        self.assertEqual(longest_path_binary(build([1])), 0)
        self.assertEqual(longest_path_binary(None), 0)

    def test_one_sided_children(self):
        self.assertEqual(longest_path_binary(build([1, None, 2])), 1)
        self.assertEqual(longest_path_binary(build([1, 2, 3])), 2)

    def test_repeated_values(self):
        self.assertEqual(longest_path_binary(build([7, 7, 7, 7, 7])), 3)

    def test_best_path_deep_below_a_long_stem(self):
        # Two arms of length 3 hang below a stem of length 2, and 6 beats 2 + 3.
        def chain(length):
            node = None
            for _ in range(length):
                node = TreeNode(0, node)
            return node

        fork = TreeNode(0, chain(3), chain(3))
        self.assertEqual(longest_path_binary(TreeNode(0, None, TreeNode(0, fork))), 6)

    def test_deep_chain(self):
        for side in ("left", "right"):
            root = node = TreeNode(0)
            for _ in range(99_999):
                child = TreeNode(0)
                setattr(node, side, child)
                node = child
            self.assertEqual(longest_path_binary(root), 99_999)
            # Take the chain apart so that cleanup is not deeply nested.
            while root is not None:
                following = getattr(root, side)
                setattr(root, side, None)
                root = following

    def test_random_against_brute_force(self):
        rng = random.Random(30)
        for _ in range(500):
            root, edges = random_binary(rng, rng.randint(1, 16))
            self.assertEqual(longest_path_binary(root), brute(edges), edges)


class EdgeListTests(unittest.TestCase):
    def check_path(self, edges):
        path = longest_path_nodes(edges)
        allowed = {frozenset(edge) for edge in edges}
        self.assertEqual(len(set(path)), len(path))
        for u, v in zip(path, path[1:]):
            self.assertIn(frozenset((u, v)), allowed)
        self.assertEqual(len(path) - 1, brute(edges))

    def test_question_examples(self):
        edges = [(0, 1), (1, 2), (2, 3), (1, 4), (4, 5)]
        self.assertEqual(longest_path_edges(edges), 4)
        self.assertIn(longest_path_nodes(edges), ([3, 2, 1, 4, 5], [5, 4, 1, 2, 3]))
        self.assertEqual(longest_path_edges([(0, 1), (0, 2), (0, 3)]), 2)

    def test_single_node_and_single_edge(self):
        self.assertEqual(longest_path_edges([]), 0)
        self.assertEqual(longest_path_nodes([]), [0])
        self.assertEqual(longest_path_edges([(1, 0)]), 1)
        self.assertIn(longest_path_nodes([(1, 0)]), ([0, 1], [1, 0]))

    def test_tied_paths(self):
        self.check_path([(0, 1), (0, 2), (0, 3), (0, 4)])

    def test_two_longest_arms_arrive_in_any_order(self):
        # Node 0 has arms of length 1, 2 and 3, so the answer is 2 + 3.
        edges = [(0, 1), (0, 2), (2, 3), (0, 4), (4, 5), (5, 6)]
        for shift in range(len(edges)):
            self.assertEqual(longest_path_edges(edges[shift:] + edges[:shift]), 5)
            self.check_path(edges[shift:] + edges[:shift])

    def test_random_against_brute_force(self):
        rng = random.Random(1245)
        for _ in range(500):
            edges = random_edges(rng, rng.randint(1, 16))
            self.assertEqual(longest_path_edges(edges), brute(edges), edges)
            self.check_path(edges)

    def test_large_chain_and_star(self):
        n = 100_000
        chain = [(i, i + 1) for i in range(n - 1)]
        self.assertEqual(longest_path_edges(chain), n - 1)
        self.assertEqual(len(longest_path_nodes(chain)), n)
        star = [(0, i) for i in range(1, n)]
        self.assertEqual(longest_path_edges(star), 2)


class WeightedTests(unittest.TestCase):
    def test_question_examples(self):
        self.assertEqual(
            longest_weighted_path([(0, 1, 4), (1, 2, -3), (1, 3, 2), (3, 4, 5)]), 11)
        self.assertEqual(longest_weighted_path([(0, 1, -5), (1, 2, 3)]), 3)
        self.assertEqual(longest_weighted_path([(0, 1, -2)]), 0)

    def test_edges_of_the_rules(self):
        self.assertEqual(longest_weighted_path([]), 0)
        self.assertEqual(longest_weighted_path([(0, 1, 0)]), 0)
        # Crossing a negative edge pays off here: 5 - 1 + 5.
        self.assertEqual(longest_weighted_path([(0, 1, 5), (1, 2, -1), (2, 3, 5)]), 9)

    def test_negative_arm_between_positive_ones(self):
        # The arm through node 2 loses 4 before it gains 3, so it is left out.
        self.assertEqual(
            longest_weighted_path([(0, 1, 2), (0, 2, -4), (2, 3, 3), (0, 4, 1)]), 3)

    def test_random_against_brute_force(self):
        rng = random.Random(99)
        for low in (-9, 0):
            for _ in range(400):
                edges = [(u, v, rng.randint(low, 9))
                         for u, v in random_edges(rng, rng.randint(1, 14))]
                self.assertEqual(longest_weighted_path(edges),
                                 brute_weighted(edges), edges)

    def test_bad_weights(self):
        for weight in (1.5, "2", None, True):
            with self.subTest(weight=weight), self.assertRaises(ValueError):
                longest_weighted_path([(0, 1, weight)])


class ValidationTests(unittest.TestCase):
    BAD = {
        "negative label": [(0, -1)],
        "label too large": [(0, 2)],
        "label too large later": [(0, 1), (1, 3)],
        "text label": [(0, "1")],
        "boolean label": [(0, True)],
        "float label": [(0, 1.0)],
        "self-loop": [(0, 1), (2, 2)],
        "self-loop at the start": [(0, 0)],
        "repeated edge": [(0, 1), (1, 0)],
        "cycle and a lone node": [(0, 1), (1, 2), (2, 0)],
    }

    def test_bad_edge_lists(self):
        for name, edges in self.BAD.items():
            weighted = [(u, v, 1) for u, v in edges]
            for function, value in ((longest_path_edges, edges),
                                    (longest_path_nodes, edges),
                                    (longest_weighted_path, weighted)):
                with self.subTest(name=name, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(value)

    def test_wrong_edge_size(self):
        for function, value in ((longest_path_edges, [(0, 1, 2)]),
                                (longest_path_nodes, [(0,)]),
                                (longest_weighted_path, [(0, 1)])):
            with self.subTest(function=function.__name__):
                with self.assertRaises(ValueError):
                    function(value)

    def test_inputs_are_not_changed(self):
        edges = [[2, 1], [1, 0]]
        weighted = [[2, 1, 4], [1, 0, -1]]
        before = copy.deepcopy((edges, weighted))
        longest_path_edges(edges)
        longest_path_nodes(edges)
        longest_weighted_path(weighted)
        self.assertEqual((edges, weighted), before)


if __name__ == "__main__":
    unittest.main()

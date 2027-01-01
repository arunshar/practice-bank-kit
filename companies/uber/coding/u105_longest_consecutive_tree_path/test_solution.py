"""Tests for u105. Run: practicebank test u105 --target solution"""

import random
import unittest
from collections import deque

from solution import (
    TreeNode,
    longest_consecutive,
    longest_consecutive_in_graph,
    longest_consecutive_nodes,
    longest_downward_increasing,
)

# (tree, longest consecutive path, longest downward increasing path)
CASES = [
    # From the source.
    ([1, 2, 3], 2, 2),
    ([2, 1, 3], 3, 2),
    # Written for this bank.
    ([5], 1, 1),
    ([2, 3, 3], 2, 2),
    ([2, 1, 1], 2, 1),
    ([4, 4, 4], 1, 1),
    ([3, 2, 1], 2, 1),
    ([9, 3, None, 2, 4, 1, None, None, 5], 5, 3),
    ([1, None, 2, None, 3, None, 4], 4, 4),
    ([4, 3, None, 2, None, 1], 4, 1),
    ([-1, -2, 0], 3, 2),
    ([1, 3, -1], 1, 1),  # a step of 2 does not count
    ([3, 2, 5, 1, None, None, 6], 3, 2),  # 1, 2, 3 stops before the 5
    ([], 0, 0),
]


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


def brute_graph(values, edges):
    """Extend every path one node at a time and keep the longest monotone one."""
    links = {i: set() for i in range(len(values))}
    for u, v in edges:
        links[u].add(v)
        links[v].add(u)
    best = 0
    stack = [[i] for i in links]
    while stack:
        path = stack.pop()
        steps = [values[b] - values[a] for a, b in zip(path, path[1:])]
        if all(s == 1 for s in steps) or all(s == -1 for s in steps):
            best = max(best, len(path))
            stack += [path + [i] for i in links[path[-1]] if i not in path]
    return best


def brute_downward(node):
    """Return (best in this subtree, best path that starts at node)."""
    if node is None:
        return 0, 0
    best, start = 1, 1
    for child in (node.left, node.right):
        child_best, child_start = brute_downward(child)
        best = max(best, child_best)
        if child is not None and child.val == node.val + 1:
            start = max(start, child_start + 1)
    return max(best, start), start


def random_binary(rng, n):
    """Return the nodes of a random binary tree and its edges by position.

    Most children differ from their parent by 1, so long paths are common."""
    nodes = [TreeNode(rng.randint(-2, 2))]
    free = [(0, "left"), (0, "right")]
    edges = []
    for i in range(1, n):
        slot = len(free) - 1 if rng.random() < 0.5 else rng.randrange(len(free))
        parent, side = free.pop(slot)
        nodes.append(TreeNode(nodes[parent].val + rng.choice([-1, -1, 1, 1, 0, 2])))
        setattr(nodes[parent], side, nodes[i])
        edges.append((parent, i))
        free += [(i, "left"), (i, "right")]
    return nodes, edges


def take_apart(root, side):
    """Unlink a long chain, so that cleanup is not deeply nested."""
    while root is not None:
        following = getattr(root, side)
        setattr(root, side, None)
        root = following


class TreeTests(unittest.TestCase):
    def test_cases(self):
        for tree, longest, downward in CASES:
            with self.subTest(tree=tree):
                self.assertEqual(longest_consecutive(build(tree)), longest)
                self.assertEqual(longest_downward_increasing(build(tree)), downward)

    def test_random_against_brute_force(self):
        rng = random.Random(105)
        for _ in range(800):
            nodes, edges = random_binary(rng, rng.randint(1, 14))
            values = [node.val for node in nodes]
            with self.subTest(values=values, edges=edges):
                expected = brute_graph(values, edges)
                self.assertEqual(longest_consecutive(nodes[0]), expected)
                self.assertEqual(longest_consecutive_in_graph(values, edges), expected)
                self.assertEqual(
                    longest_downward_increasing(nodes[0]), brute_downward(nodes[0])[0])
                self.assertEqual([node.val for node in nodes], values)

    def test_deep_chains(self):
        size = 30_000
        for side in ("left", "right"):
            for step, downward in ((1, size), (-1, 1)):
                root = node = TreeNode(0)
                for i in range(1, size):
                    child = TreeNode(step * i)
                    setattr(node, side, child)
                    node = child
                with self.subTest(side=side, step=step):
                    self.assertEqual(longest_consecutive(root), size)
                    self.assertEqual(longest_downward_increasing(root), downward)
                    self.assertEqual(len(longest_consecutive_nodes(root)), size)
                take_apart(root, side)


class PathTests(unittest.TestCase):
    def check(self, root, links, expected):
        path = longest_consecutive_nodes(root)
        self.assertEqual(len(path), expected)
        for a, b in zip(path, path[1:]):
            self.assertEqual(b.val, a.val + 1)
            self.assertIn(frozenset((id(a), id(b))), links)

    def test_examples(self):
        self.assertEqual([n.val for n in longest_consecutive_nodes(build([2, 1, 3]))], [1, 2, 3])
        off_root = build([9, 3, None, 2, 4, 1, None, None, 5])
        self.assertEqual([n.val for n in longest_consecutive_nodes(off_root)], [1, 2, 3, 4, 5])
        self.assertEqual(longest_consecutive_nodes(None), [])

    def test_the_longer_of_two_equal_children_is_followed(self):
        # Both children hold 2, and only the right one goes on to 3.
        root = build([1, 2, 2, None, None, None, 3])
        self.assertEqual(longest_consecutive_nodes(root), [root, root.right, root.right.right])

    def test_random_paths_are_real(self):
        rng = random.Random(106)
        for _ in range(500):
            nodes, edges = random_binary(rng, rng.randint(1, 14))
            links = {frozenset((id(nodes[u]), id(nodes[v]))) for u, v in edges}
            self.check(nodes[0], links, brute_graph([n.val for n in nodes], edges))


class GraphTests(unittest.TestCase):
    def test_cases(self):
        cycle = [(0, 1), (1, 2), (2, 3), (3, 0)]
        for values, edges, expected in [
            ([1, 2, 3, 2], cycle, 3),
            ([1, 2, 3, 4], cycle, 4),
            ([5, 5, 5, 5], cycle, 1),
            ([], [], 0),
            ([7], [], 1),
            ([1, 2, 8, 9, 10], [(1, 0), (3, 2), (3, 4)], 3),
            ([1, 2], [(0, 0), (0, 1), (1, 0)], 2),
        ]:
            with self.subTest(values=values, edges=edges):
                self.assertEqual(longest_consecutive_in_graph(values, edges), expected)

    def test_random_graphs_against_brute_force(self):
        rng = random.Random(107)
        for _ in range(800):
            n = rng.randint(1, 7)
            values = [rng.randint(0, 5) for _ in range(n)]
            edges = [(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randint(0, 12))]
            with self.subTest(values=values, edges=edges):
                self.assertEqual(
                    longest_consecutive_in_graph(values, edges), brute_graph(values, edges))

    def test_bad_input(self):
        for values, edges in [
            ([1, 2], [(0, 2)]), ([1, 2], [(-1, 0)]), ([1, 2], [(0, True)]),
            ([1, 2], [(0, "1")]), ([1, 2], [(0, 1, 1)]), ([1, 2], [(0,)]),
            ([1, 2], [None]), ([1, 2.0], []), ([True, 2], []), ([], [(0, 0)]),
        ]:
            with self.subTest(values=values, edges=edges), self.assertRaises(ValueError):
                longest_consecutive_in_graph(values, edges)


class AdversarialTests(unittest.TestCase):
    def test_two_long_rising_children_do_not_join(self):
        # Both sides run 2, 3, 4. Joining them would count seven nodes.
        root = build([1, 2, 2, 3, None, None, 3, 4, None, None, 4])
        self.assertEqual(longest_consecutive(root), 4)
        self.assertEqual(longest_downward_increasing(root), 4)
        self.assertEqual([n.val for n in longest_consecutive_nodes(root)], [1, 2, 3, 4])

    def test_path_that_turns_left_and_right_and_crosses_zero(self):
        low = TreeNode(-1, TreeNode(0), TreeNode(-2, TreeNode(-3)))
        high = TreeNode(1, TreeNode(2), TreeNode(0))
        root = TreeNode(0, low, high)
        self.assertEqual(longest_consecutive(root), 6)
        self.assertEqual(
            [n.val for n in longest_consecutive_nodes(root)], [-3, -2, -1, 0, 1, 2])
        self.assertEqual(longest_downward_increasing(root), 3)


if __name__ == "__main__":
    unittest.main()

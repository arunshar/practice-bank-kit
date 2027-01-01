"""Tests for m030. Run with: practicebank test m030 --target solution"""
import copy
import random
import unittest
from collections import deque

from solution import (NaryNode, TreeNode, longest_path_binary, longest_path_edges,
                      longest_path_nary, longest_path_nodes, longest_sorted_path_bst,
                      longest_weighted_path)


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


def random_nary(rng, n):
    """Return a random tree with child lists, and its edges."""
    nodes = [NaryNode(rng.randint(-3, 3)) for _ in range(n)]
    reach = rng.choice([1, 2, 4, n])
    edges = []
    for i in range(1, n):
        parent = rng.randrange(max(0, i - reach), i)
        siblings = nodes[parent].children
        siblings.insert(rng.randint(0, len(siblings)), nodes[i])
        edges.append((parent, i))
    return nodes[0], edges


def search_tree(values):
    """Insert the values one by one into a binary search tree."""
    root = None
    for value in values:
        if root is None:
            root = TreeNode(value)
            continue
        node = root
        while True:
            side = "left" if value < node.val else "right"
            following = getattr(node, side)
            if following is None:
                setattr(node, side, TreeNode(value))
                break
            node = following
    return root


def brute_sorted_path(root):
    """Walk from every node along links that lead to a larger value only."""
    links = {}
    stack = [root] if root else []
    while stack:
        node = stack.pop()
        for child in (node.left, node.right):
            if child is not None:
                links.setdefault(node.val, []).append(child.val)
                links.setdefault(child.val, []).append(node.val)
                stack.append(child)
    best = 0
    for start in links:
        walks = [(start, 0)]
        while walks:
            value, steps = walks.pop()
            best = max(best, steps)
            walks.extend((other, steps + 1) for other in links[value] if other > value)
    return best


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
    def test_source_example(self):
        self.assertEqual(longest_path_binary(build([1, 2, 3, 4, 5])), 3)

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


class NaryTreeTests(unittest.TestCase):
    def test_question_examples(self):
        tree = NaryNode(1, [NaryNode(2, [NaryNode(5), NaryNode(6, [NaryNode(8)])]),
                            NaryNode(3), NaryNode(4, [NaryNode(7)])])
        self.assertEqual(longest_path_nary(tree), 5)
        self.assertEqual(longest_path_nary(NaryNode(1, [NaryNode(2), NaryNode(3), NaryNode(4)])), 2)
        self.assertEqual(longest_path_nary(NaryNode(1)), 0)
        self.assertEqual(longest_path_nary(None), 0)

    def test_same_answer_as_the_binary_form(self):
        tree = NaryNode(1, [NaryNode(2, [NaryNode(4), NaryNode(5)]), NaryNode(3)])
        self.assertEqual(longest_path_nary(tree), 3)

    def test_longest_chains_in_any_child_order(self):
        def chain(length):
            node = NaryNode(0)
            for _ in range(length - 1):
                node = NaryNode(0, [node])
            return node

        for lengths in ((1, 2, 3), (3, 2, 1), (2, 3, 1), (3, 1, 2), (1, 3, 2), (2, 1, 3)):
            with self.subTest(lengths=lengths):
                self.assertEqual(longest_path_nary(NaryNode(0, [chain(k) for k in lengths])), 5)
        # Two equal longest chains must both count.
        self.assertEqual(longest_path_nary(NaryNode(0, [chain(3), chain(1), chain(3)])), 6)

    def test_best_path_far_below_the_root(self):
        # Three chains of length 4, 2 and 5 meet at a node that hangs 3 links below the root.
        def chain(length):
            node = NaryNode(0)
            for _ in range(length - 1):
                node = NaryNode(0, [node])
            return node

        tree = NaryNode(0, [chain(4), chain(2), chain(5)])
        for _ in range(3):
            tree = NaryNode(0, [tree])
        self.assertEqual(longest_path_nary(tree), 9)

    def test_children_lists_are_not_shared_or_changed(self):
        first, second = NaryNode(1), NaryNode(2)
        first.children.append(NaryNode(3))
        self.assertEqual(second.children, [])
        longest_path_nary(first)
        self.assertEqual([child.val for child in first.children], [3])

    def test_wide_and_deep_trees(self):
        self.assertEqual(longest_path_nary(NaryNode(0, [NaryNode(i) for i in range(50_000)])), 2)
        nodes = [NaryNode(i) for i in range(50_000)]
        for above, below in zip(nodes, nodes[1:]):
            above.children.append(below)
        self.assertEqual(longest_path_nary(nodes[0]), 49_999)
        for node in nodes:  # take the chain apart so that cleanup is not deeply nested
            node.children.clear()

    def test_random_against_brute_force(self):
        rng = random.Random(559)
        for _ in range(500):
            root, edges = random_nary(rng, rng.randint(1, 16))
            self.assertEqual(longest_path_nary(root), brute(edges), edges)


class SortedPathTests(unittest.TestCase):
    def test_question_examples(self):
        # The longest path of any kind has 5 edges, but its values are not sorted.
        root = search_tree([10, 5, 20, 3, 7, 30, 6])
        self.assertEqual(longest_sorted_path_bst(root), 4)
        self.assertEqual(longest_path_binary(root), 5)
        self.assertEqual(longest_sorted_path_bst(search_tree([10, 5, 7])), 1)

    def test_small_trees(self):
        self.assertEqual(longest_sorted_path_bst(None), 0)
        self.assertEqual(longest_sorted_path_bst(TreeNode(4)), 0)
        self.assertEqual(longest_sorted_path_bst(search_tree([1, 2])), 1)
        self.assertEqual(longest_sorted_path_bst(search_tree([2, 1])), 1)
        self.assertEqual(longest_sorted_path_bst(search_tree([2, 1, 3])), 2)

    def test_best_path_below_the_root(self):
        root = search_tree([1, 20, 10, 30, 5, 40, 3, 50])
        self.assertEqual(longest_sorted_path_bst(root), 6)

    def test_zigzag_never_grows(self):
        # Each step turns, so no path of two edges has sorted values.
        self.assertEqual(longest_sorted_path_bst(search_tree([1, 9, 2, 8, 3, 7, 4, 6])), 1)

    def test_deep_chains(self):
        for side in ("left", "right"):
            nodes = [TreeNode(i if side == "right" else -i) for i in range(50_000)]
            for above, below in zip(nodes, nodes[1:]):
                setattr(above, side, below)
            self.assertEqual(longest_sorted_path_bst(nodes[0]), 49_999)
            for node in nodes:
                setattr(node, side, None)

    def test_random_against_brute_force(self):
        rng = random.Random(230)
        for _ in range(600):
            values = rng.sample(range(-40, 40), rng.randint(0, 16))
            root = search_tree(values)
            self.assertEqual(longest_sorted_path_bst(root), brute_sorted_path(root), values)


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

    def test_very_large_weights_stay_exact(self):
        big = 10 ** 18
        # The path 0, 1, 2, 3 loses 1 on its middle edge, so the path 0, 1, 4 wins by 1.
        self.assertEqual(
            longest_weighted_path([[0, 1, big], [1, 2, -1], [2, 3, big], [1, 4, big]]), 2 * big)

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

    def test_deep_weighted_chain(self):
        n = 100_000
        edges = [(i, i + 1, 1) for i in range(n - 1)]
        self.assertEqual(longest_weighted_path(edges), n - 1)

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

"""Tests for t006. The brute force builds small trees and searches them."""

import random
import unittest
from collections import deque

from solution import (
    fibonacci_tree_directions,
    fibonacci_tree_path,
    fibonacci_tree_path_inorder,
    fibonacci_tree_path_level_order,
    fibonacci_tree_path_postorder,
    multiway_fibonacci_tree_path,
    tree_size,
)


class Node:
    def __init__(self, children):
        self.children = children  # None marks an empty child
        self.label = 0


def build(order, max_children=2):
    if order <= 0:
        return None
    return Node([build(order - i, max_children) for i in range(1, max_children + 1)])


def visit(node, numbering):
    """List the nodes of a binary tree in the order of the given numbering."""
    if numbering == "level":
        found, queue = [], deque([node])
        while queue:
            current = queue.popleft()
            found.append(current)
            queue.extend(c for c in current.children if c)
        return found
    if node is None:
        return []
    parts = [visit(child, numbering) for child in node.children]
    if numbering == "pre":
        return [node] + [n for part in parts for n in part]
    if numbering == "post":
        return [n for part in parts for n in part] + [node]
    return parts[0] + [node] + parts[1]


def neighbors(root, numbering):
    """Map each label to a dict of neighbor label -> move."""
    nodes = visit(root, numbering)
    for label, node in enumerate(nodes, start=1):
        node.label = label
    graph = {node.label: {} for node in nodes}
    for node in nodes:
        for i, child in enumerate(node.children):
            if child:
                graph[node.label][child.label] = "Left" if i == 0 else "Right"
                graph[child.label][node.label] = "Up"
    return graph


def search(graph, start, end):
    """Return the shortest path by breadth-first search on the real tree."""
    parent = {start: None}
    queue = deque([start])
    while queue:
        here = queue.popleft()
        for there in graph[here]:
            if there not in parent:
                parent[there] = here
                queue.append(there)
    path = [end]
    while path[-1] != start:
        path.append(parent[path[-1]])
    return path[::-1]


def moves(graph, path):
    return [graph[a][b] for a, b in zip(path, path[1:])]


def fib(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def node_count(order):
    return fib(order + 2) - 1


def closed_form_route(order, root, target):
    """Second method for large orders: recursion with the F(k+1) ranges."""
    if root == target:
        return [root]
    if target <= root + fib(order + 1) - 1:
        return [root] + closed_form_route(order - 1, root + 1, target)
    return [root] + closed_form_route(order - 2, root + fib(order + 1), target)


PATHS = {
    "pre": fibonacci_tree_path,
    "in": fibonacci_tree_path_inorder,
    "post": fibonacci_tree_path_postorder,
    "level": fibonacci_tree_path_level_order,
}


class ExampleTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(fibonacci_tree_path(4, 4, 7), [4, 3, 2, 1, 6, 7])
        self.assertEqual(fibonacci_tree_path(4, 3, 5), [3, 2, 5])
        self.assertEqual(fibonacci_tree_path(4, 2, 5), [2, 5])
        self.assertEqual(fibonacci_tree_path(5, 3, 10), [3, 2, 1, 9, 10])

    def test_source_sizes(self):
        self.assertEqual([tree_size(k) for k in range(6)], [0, 1, 2, 4, 7, 12])
        self.assertEqual(tree_size(45), 2_971_215_072)

    def test_size_closed_form(self):
        for k in range(100):
            self.assertEqual(tree_size(k), fib(k + 2) - 1)

    def test_variant_examples(self):
        self.assertEqual(
            fibonacci_tree_directions(4, 4, 7), ["Up", "Up", "Up", "Right", "Left"]
        )
        self.assertEqual(fibonacci_tree_path_inorder(4, 1, 6), [1, 2, 3, 5, 7, 6])
        self.assertEqual(fibonacci_tree_path_postorder(4, 1, 5), [1, 2, 4, 7, 6, 5])
        self.assertEqual(fibonacci_tree_path_level_order(4, 7, 6), [7, 4, 2, 1, 3, 6])
        self.assertEqual(multiway_fibonacci_tree_path(4, 3, 4, 8), [4, 3, 2, 1, 8])


class EdgeTests(unittest.TestCase):
    def test_single_node_tree(self):
        for path in PATHS.values():
            self.assertEqual(path(1, 1, 1), [1])
        self.assertEqual(fibonacci_tree_directions(1, 1, 1), [])
        self.assertEqual(multiway_fibonacci_tree_path(1, 3, 1, 1), [1])

    def test_same_node(self):
        self.assertEqual(fibonacci_tree_path(4, 5, 5), [5])
        self.assertEqual(fibonacci_tree_directions(4, 5, 5), [])

    def test_ancestor_and_descendant(self):
        self.assertEqual(fibonacci_tree_path(4, 1, 4), [1, 2, 3, 4])
        self.assertEqual(fibonacci_tree_path(4, 4, 1), [4, 3, 2, 1])
        self.assertEqual(fibonacci_tree_directions(4, 1, 4), ["Left"] * 3)
        self.assertEqual(fibonacci_tree_directions(4, 4, 1), ["Up"] * 3)

    def test_last_left_and_first_right_label(self):
        # For k=5 the left subtree holds 2..8 and the right subtree holds 9..12.
        self.assertEqual(fibonacci_tree_path(5, 1, 8), [1, 2, 7, 8])
        self.assertEqual(fibonacci_tree_path(5, 1, 9), [1, 9])

    def test_chain_when_one_child(self):
        self.assertEqual(multiway_fibonacci_tree_path(5, 1, 2, 5), [2, 3, 4, 5])


class ValidationTests(unittest.TestCase):
    def test_bad_order(self):
        for path in [*PATHS.values(), fibonacci_tree_directions]:
            for k in (0, -1, 2.0, "3", None, True):
                with self.subTest(path=path.__name__, k=k), self.assertRaises(ValueError):
                    path(k, 1, 1)
        for k in (-1, 1.0, False):
            with self.assertRaises(ValueError):
                tree_size(k)

    def test_bad_labels(self):
        for path in [*PATHS.values(), fibonacci_tree_directions]:
            for bad in (0, -1, 8, 1.0, "1", None, True):
                with self.subTest(path=path.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        path(4, bad, 1)
                    with self.assertRaises(ValueError):
                        path(4, 1, bad)

    def test_bad_multiway_arguments(self):
        # The tree with k=4 and three children per node has 8 nodes.
        for args in ((0, 3, 1, 1), (4, 0, 1, 1), (4, -1, 1, 1), (4, True, 1, 1),
                     (4, 3, 0, 1), (4, 3, 1, 9), (4, 3, -1, 1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                multiway_fibonacci_tree_path(*args)


class BruteForceTests(unittest.TestCase):
    def test_all_pairs_in_small_trees(self):
        for numbering, path in PATHS.items():
            for k in range(1, 7):
                graph = neighbors(build(k), numbering)
                for start in graph:
                    for end in graph:
                        expected = search(graph, start, end)
                        self.assertEqual(path(k, start, end), expected, (numbering, k))
                        if numbering == "pre":
                            self.assertEqual(
                                fibonacci_tree_directions(k, start, end),
                                moves(graph, expected),
                            )

    def test_random_pairs_in_larger_trees(self):
        rng = random.Random(6)
        for numbering, path in PATHS.items():
            for k in (9, 12, 14):
                graph = neighbors(build(k), numbering)
                for _ in range(40):
                    start, end = rng.randint(1, len(graph)), rng.randint(1, len(graph))
                    expected = search(graph, start, end)
                    self.assertEqual(path(k, start, end), expected, (numbering, k))
                    if numbering == "pre":
                        self.assertEqual(
                            fibonacci_tree_directions(k, start, end),
                            moves(graph, expected),
                        )

    def test_multiway_all_pairs(self):
        for max_children in range(1, 6):
            for k in range(1, 6):
                graph = neighbors(build(k, max_children), "pre")
                for start in graph:
                    for end in graph:
                        self.assertEqual(
                            multiway_fibonacci_tree_path(k, max_children, start, end),
                            search(graph, start, end),
                            (k, max_children),
                        )


class LargeTreeTests(unittest.TestCase):
    def test_random_labels_at_order_45(self):
        rng = random.Random(45)
        last = node_count(45)
        for _ in range(300):
            start, end = rng.randint(1, last), rng.randint(1, last)
            up = closed_form_route(45, 1, start)
            down = closed_form_route(45, 1, end)
            while len(up) > 1 and len(down) > 1 and up[1] == down[1]:
                up.pop(0)
                down.pop(0)
            expected = up[::-1] + down[1:]
            self.assertEqual(fibonacci_tree_path(45, start, end), expected)
            self.assertEqual(multiway_fibonacci_tree_path(45, 2, start, end), expected)
            self.assertEqual(
                len(fibonacci_tree_directions(45, start, end)), len(expected) - 1
            )

    def test_longest_path_at_order_45(self):
        # Label 45 is the deepest node. The deepest node on the right side ends
        # a left chain below the right child, whose label is F(46) + 1.
        right = fib(46) + 1
        path = fibonacci_tree_path(45, 45, right + 42)
        self.assertEqual(path, list(range(45, 0, -1)) + list(range(right, right + 43)))
        self.assertEqual(len(path), 2 * 45 - 2)

    def test_other_labelings_at_order_45(self):
        last = node_count(45)
        # The left chain has inorder labels 1, 2, 4, 7, ... which are tree sizes.
        chain = [node_count(i - 1) + 1 for i in range(1, 46)]
        self.assertEqual(fibonacci_tree_path_inorder(45, 1, chain[-1]), chain)
        # In postorder the left chain ends each tree, so its labels are the sizes.
        sizes = [node_count(i) for i in range(1, 46)]
        self.assertEqual(fibonacci_tree_path_postorder(45, 1, last), sizes)
        # In level order the last label is the only node on the deepest level.
        path = fibonacci_tree_path_level_order(45, 1, last)
        self.assertEqual(len(path), 45)
        self.assertEqual(path[:5], [1, 2, 4, 8, 16])

    def test_depth_above_the_recursion_limit(self):
        k = 3000
        self.assertEqual(fibonacci_tree_path(k, k, 1), list(range(k, 0, -1)))
        self.assertEqual(fibonacci_tree_directions(k, 1, k), ["Left"] * (k - 1))
        self.assertEqual(len(fibonacci_tree_path_inorder(k, 1, node_count(k))), 4499)
        self.assertEqual(len(fibonacci_tree_path_postorder(k, 1, node_count(k))), k)
        self.assertEqual(multiway_fibonacci_tree_path(k, 1, 1, k), list(range(1, k + 1)))


class IdentityTests(unittest.TestCase):
    """Checks at order 45 that use facts about labels, and no second descent by size."""

    def test_same_node_in_three_numberings(self):
        # For a node with L left turns above it, at depth D:
        #   inorder label = preorder label - L + size of its left subtree
        #   postorder label = preorder label - 1 - D + size of its own subtree
        rng = random.Random(61)
        for _ in range(300):
            order, turns, pre = 45, [], [1]
            while order >= 2 and rng.random() < 0.93:
                go_right = order >= 3 and rng.random() < 0.4
                pre.append(pre[-1] + 1 + (node_count(order - 1) if go_right else 0))
                order -= 2 if go_right else 1
                turns.append("Right" if go_right else "Left")
            here, inorder, postorder = 45, [], []
            for depth, label in enumerate(pre):
                lefts = turns[:depth].count("Left")
                inorder.append(label - lefts + node_count(here - 1))
                postorder.append(label - 1 - depth + node_count(here))
                if depth < len(turns):
                    here -= 1 if turns[depth] == "Left" else 2
            self.assertEqual(fibonacci_tree_path(45, 1, pre[-1]), pre)
            self.assertEqual(fibonacci_tree_directions(45, 1, pre[-1]), turns)
            self.assertEqual(
                fibonacci_tree_path_inorder(45, inorder[0], inorder[-1]), inorder)
            self.assertEqual(
                fibonacci_tree_path_postorder(45, postorder[0], postorder[-1]), postorder)

    def test_level_order_parents_never_go_backward(self):
        rng = random.Random(62)
        last = node_count(45)
        for _ in range(200):
            label = rng.randint(2, last - 1)
            parent = fibonacci_tree_path_level_order(45, 1, label)[-2]
            following = fibonacci_tree_path_level_order(45, 1, label + 1)[-2]
            self.assertLessEqual(parent, following)

    def test_reversed_query_gives_the_reversed_path(self):
        rng = random.Random(63)
        last = node_count(45)
        for path in PATHS.values():
            for _ in range(50):
                a, b = rng.randint(1, last), rng.randint(1, last)
                self.assertEqual(path(45, a, b), path(45, b, a)[::-1])


if __name__ == "__main__":
    unittest.main()

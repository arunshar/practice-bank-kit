"""Tests for a131. Run with: practicebank test a131 --target solution"""

import random
import tracemalloc
import unittest

from solution import (
    NaryNode,
    TreeNode,
    left_side_view,
    right_side_view,
    right_side_view_nary,
    right_side_view_wide,
)

# (tree level by level, right view, left view)
CASES = [
    ([1, 2, 3, None, 5, None, 4], [1, 3, 4], [1, 2, 5]),
    ([1, 2, 3, 4], [1, 3, 4], [1, 2, 4]),
    ([1, 2, 3, None, 5], [1, 3, 5], [1, 2, 5]),
    ([1, None, 3], [1, 3], [1, 3]),
    ([], [], []),
    ([7], [7], [7]),
    ([0], [0], [0]),
    ([1, 2], [1, 2], [1, 2]),
    # Repeated and negative values are told apart by position.
    ([5, 5, 5, 5], [5, 5, 5], [5, 5, 5]),
    ([-1, 0, -3, None, -2], [-1, -3, -2], [-1, 0, -2]),
    # The deepest right-hand node hangs under the left child of the root.
    ([1, 2, 3, 4, 5, None, None, None, None, 6, 7], [1, 3, 5, 7], [1, 2, 4, 6]),
    # The deepest left-hand node hangs under the right child of the root.
    ([1, 2, 3, None, None, 4, 5, 6], [1, 3, 5, 6], [1, 2, 4, 6]),
]


def tree(values):
    """Build a tree from its level-by-level list, None for a missing child."""
    if not values:
        return None
    root = TreeNode(values[0])
    parents, i = [root], 1
    for parent in parents:  # the list grows while we read it
        for side in ("left", "right"):
            if i < len(values) and values[i] is not None:
                child = TreeNode(values[i])
                setattr(parent, side, child)
                parents.append(child)
            i += 1
    return root


def chain(length, sides):
    """A tree with one node per level; sides(i) names the side of node i."""
    root = node = TreeNode(0)
    for i in range(1, length):
        child = TreeNode(i)
        setattr(node, sides(i), child)
        node = child
    return root


def perfect(height):
    """A full tree with values 1, 2, 3, ... in level order."""
    nodes = [TreeNode(v) for v in range(1, 2 ** (height + 1))]
    for i in range(len(nodes) // 2):
        nodes[i].left = nodes[2 * i + 1]
        nodes[i].right = nodes[2 * i + 2]
    return nodes[0]


def brute(root, children_of, pick):
    """Search the whole tree again for each depth and keep one end of the list."""

    def at_depth(node, depth):
        if depth == 0:
            return [node.value]
        return [v for c in children_of(node) for v in at_depth(c, depth - 1)]

    out, depth = [], 0
    while root is not None:
        values = at_depth(root, depth)
        if not values:
            break
        out.append(values[pick])
        depth += 1
    return out


def binary_children(node):
    return [c for c in (node.left, node.right) if c is not None]


def random_tree(rng, size):
    """Attach each new node at a random free place. Values repeat often."""
    if size == 0:
        return None
    root = TreeNode(rng.randint(-5, 5))
    free = [(root, "left"), (root, "right")]
    for _ in range(size - 1):
        parent, side = free.pop(rng.randrange(len(free)))
        child = TreeNode(rng.randint(-5, 5))
        setattr(parent, side, child)
        free += [(child, "left"), (child, "right")]
    return root


class RightSideViewTest(unittest.TestCase):
    def test_cases(self):
        for values, expected, _ in CASES:
            with self.subTest(values=values):
                self.assertEqual(right_side_view(tree(values)), expected)

    def test_deep_chains(self):
        n = 100_000
        for sides in (lambda i: "left", lambda i: "right",
                      lambda i: "left" if i % 2 else "right"):
            self.assertEqual(right_side_view(chain(n, sides)), list(range(n)))

    def test_input_is_not_changed(self):
        left, right = TreeNode(2), TreeNode(3)
        root = TreeNode(1, left, right)
        self.assertEqual(right_side_view(root), [1, 3])
        self.assertEqual(right_side_view(root), [1, 3])
        self.assertIs(root.left, left)
        self.assertIs(root.right, right)

    def test_random_against_brute_force(self):
        rng = random.Random(131)
        for _ in range(1500):
            root = random_tree(rng, rng.randint(0, 14))
            self.assertEqual(right_side_view(root), brute(root, binary_children, -1))


class LeftSideViewTest(unittest.TestCase):
    def test_cases(self):
        for values, _, expected in CASES:
            with self.subTest(values=values):
                self.assertEqual(left_side_view(tree(values)), expected)

    def test_deep_chain(self):
        root = chain(100_000, lambda i: "right")
        self.assertEqual(left_side_view(root), list(range(100_000)))

    def test_random_against_brute_force(self):
        rng = random.Random(132)
        for _ in range(1500):
            root = random_tree(rng, rng.randint(0, 14))
            self.assertEqual(left_side_view(root), brute(root, binary_children, 0))


class WideTreeTest(unittest.TestCase):
    def test_cases(self):
        for values, expected, _ in CASES:
            with self.subTest(values=values):
                self.assertEqual(right_side_view_wide(tree(values)), expected)

    def test_deep_chains(self):
        n = 100_000
        for side in ("left", "right"):
            root = chain(n, lambda i: side)
            self.assertEqual(right_side_view_wide(root), list(range(n)))

    def test_memory_does_not_follow_the_width(self):
        # The last level has 32,768 nodes. One list of them needs about 256 KB.
        root = perfect(15)
        tracemalloc.start()
        try:
            view = right_side_view_wide(root)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(view, [2 ** (d + 1) - 1 for d in range(16)])
        self.assertLess(peak, 50_000)

    def test_random_against_brute_force(self):
        rng = random.Random(133)
        for _ in range(1500):
            root = random_tree(rng, rng.randint(0, 14))
            self.assertEqual(right_side_view_wide(root), brute(root, binary_children, -1))

    def test_leaf_beside_every_node_of_a_deep_spine(self):
        # The leaf is visible when the spine goes left, and hidden when it goes right.
        n = 20_000
        for spine, side in (("left", "right"), ("right", "left")):
            root = node = TreeNode(0)
            for i in range(1, n):
                setattr(node, spine, TreeNode(i))
                setattr(node, side, TreeNode(-i))
                node = getattr(node, spine)
            sign = -1 if side == "right" else 1
            expected = [sign * i for i in range(n)]
            self.assertEqual(right_side_view_wide(root), expected)
            self.assertEqual(right_side_view(root), expected)
            self.assertEqual(left_side_view(root), [-v for v in expected])

    def test_random_larger_trees(self):
        rng = random.Random(135)
        for _ in range(150):
            root = random_tree(rng, rng.randint(30, 150))
            right = brute(root, binary_children, -1)
            self.assertEqual(right_side_view(root), right)
            self.assertEqual(right_side_view_wide(root), right)
            self.assertEqual(left_side_view(root), brute(root, binary_children, 0))


class NaryTest(unittest.TestCase):
    def test_small_trees(self):
        self.assertEqual(right_side_view_nary(None), [])
        self.assertEqual(right_side_view_nary(NaryNode(4)), [4])
        # The last child is a leaf, so the third level is seen under the first one.
        root = NaryNode(1, [NaryNode(2, [NaryNode(5), NaryNode(6)]), NaryNode(3), NaryNode(4)])
        self.assertEqual(right_side_view_nary(root), [1, 4, 6])

    def test_none_child_is_rejected(self):
        for children in ([None], [None, NaryNode(2)], [NaryNode(2), None]):
            with self.assertRaises(ValueError):
                right_side_view_nary(NaryNode(1, children))

    def test_deep_chain(self):
        root = node = NaryNode(0)
        for i in range(1, 20_000):
            node.children.append(NaryNode(i))
            node = node.children[0]
        self.assertEqual(right_side_view_nary(root), list(range(20_000)))

    def test_random_against_brute_force(self):
        rng = random.Random(134)
        for _ in range(1500):
            nodes = [NaryNode(rng.randint(-5, 5))]
            for _ in range(rng.randint(0, 13)):
                child = NaryNode(rng.randint(-5, 5))
                siblings = rng.choice(nodes).children
                siblings.insert(rng.randint(0, len(siblings)), child)
                nodes.append(child)
            expected = brute(nodes[0], lambda node: node.children, -1)
            self.assertEqual(right_side_view_nary(nodes[0]), expected)


if __name__ == "__main__":
    unittest.main()

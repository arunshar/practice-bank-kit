"""Tests for p050. Run with: practicebank test p050 --target solution"""

import random
import tracemalloc
import unittest

from solution import (
    MAX_SHALLOW_HEIGHT,
    TreeNode,
    flatten_tree,
    flatten_tree_frugal,
    flatten_tree_shallow,
)

ALL_VERSIONS = (flatten_tree, flatten_tree_shallow, flatten_tree_frugal)
ANY_HEIGHT = (flatten_tree, flatten_tree_frugal)


def build(entries):
    """Build a tree from level-order entries, where None marks a missing child."""
    if not entries or entries[0] is None:
        return None
    root = TreeNode(entries[0])
    parents = [root]
    position = 1
    for parent in parents:  # the list grows while the loop runs
        for side in ("left", "right"):
            if position < len(entries):
                value = entries[position]
                position += 1
                if value is not None:
                    child = TreeNode(value)
                    setattr(parent, side, child)
                    parents.append(child)
    return root


def preorder(node):
    """Brute force: list the nodes in preorder before anything is changed."""
    if node is None:
        return []
    return [node] + preorder(node.left) + preorder(node.right)


def line(count, side_of):
    """Build a tree with one node per level. Return its nodes from the top down."""
    nodes = [TreeNode(i) for i in range(count)]
    for i in range(count - 1):
        setattr(nodes[i], side_of(i), nodes[i + 1])
    return nodes


def random_tree(rng, count):
    """Attach each new node to a random free slot."""
    if count == 0:
        return None
    root = TreeNode(rng.randint(-3, 3))
    slots = [(root, "left"), (root, "right")]
    for _ in range(count - 1):
        parent, side = slots.pop(rng.randrange(len(slots)))
        child = TreeNode(rng.randint(-3, 3))
        setattr(parent, side, child)
        slots += [(child, "left"), (child, "right")]
    return root


class ChainCase(unittest.TestCase):
    def assert_chain(self, expected):
        """Check that these exact node objects form the chain, in this order."""
        for i, node in enumerate(expected):
            following = expected[i + 1] if i + 1 < len(expected) else None
            if node.left is not None:
                self.fail(f"node {i} still has a left link")
            if node.right is not following:
                self.fail(f"node {i} has the wrong right link")

    def check(self, flatten, root, values=None):
        expected = preorder(root)
        if values is not None:
            self.assertEqual([node.val for node in expected], values)
        before = [node.val for node in expected]
        self.assertIsNone(flatten(root))
        self.assert_chain(expected)
        self.assertEqual([node.val for node in expected], before)


class ExampleTests(ChainCase):
    CASES = (
        ([1, 2, 5, 3, 4, None, 6], [1, 2, 3, 4, 5, 6]),
        ([], []),
        ([0], [0]),
        ([1, 2, None, 3], [1, 2, 3]),
        ([1, 2, 6, 3, 5, None, None, None, 4], [1, 2, 3, 4, 5, 6]),
        ([7, 7, 7], [7, 7, 7]),
    )

    def test_question_examples(self):
        for flatten in ALL_VERSIONS:
            for entries, values in self.CASES:
                with self.subTest(version=flatten.__name__, entries=entries):
                    self.check(flatten, build(entries), values)


class EdgeTests(ChainCase):
    def test_two_nodes(self):
        for flatten in ALL_VERSIONS:
            for entries in ([1, 2], [1, None, 2]):
                with self.subTest(version=flatten.__name__, entries=entries):
                    self.check(flatten, build(entries), [1, 2])

    def test_rightmost_node_of_left_subtree_has_a_left_child(self):
        for flatten in ALL_VERSIONS:
            with self.subTest(version=flatten.__name__):
                root = build([1, 2, 5, None, 3, None, None, 4])
                self.check(flatten, root, [1, 2, 3, 4, 5])

    def test_falsy_and_negative_values(self):
        for flatten in ALL_VERSIONS:
            with self.subTest(version=flatten.__name__):
                self.check(flatten, build([0, -100, 0, 100]), [0, -100, 100, 0])

    def test_second_call_changes_nothing(self):
        for flatten in ALL_VERSIONS:
            with self.subTest(version=flatten.__name__):
                root = build([1, 2, 5, 3, 4, None, 6])
                expected = preorder(root)
                flatten(root)
                self.assert_chain(expected)  # stop here if the first call was wrong
                flatten(root)
                self.assert_chain(expected)


def all_shapes(count):
    """Yield every binary tree shape as nested (left, right) pairs."""
    if count == 0:
        yield None
        return
    for left_count in range(count):
        for left in all_shapes(left_count):
            for right in all_shapes(count - 1 - left_count):
                yield (left, right)


def from_shape(shape):
    """Build fresh nodes for a nested (left, right) shape. All values are 0."""
    if shape is None:
        return None
    return TreeNode(0, from_shape(shape[0]), from_shape(shape[1]))


class ExhaustiveTests(ChainCase):
    def test_every_shape_with_up_to_seven_nodes(self):
        for flatten in ALL_VERSIONS:
            shapes = 0
            for count in range(8):
                for shape in all_shapes(count):
                    shapes += 1
                    self.check(flatten, from_shape(shape))
            # The Catalan numbers 1, 1, 2, 5, 14, 42, 132 and 429 add up to 626.
            self.assertEqual(shapes, 626)

    def test_full_tree(self):
        for flatten in ALL_VERSIONS:
            with self.subTest(version=flatten.__name__):
                self.check(flatten, build(list(range(2**12 - 1))))


class RandomTests(ChainCase):
    def test_random_trees_against_brute_force(self):
        for flatten in ALL_VERSIONS:
            rng = random.Random(50)
            for trial in range(1500):
                with self.subTest(version=flatten.__name__, trial=trial):
                    self.check(flatten, random_tree(rng, rng.randint(0, 25)))


class TallTreeTests(ChainCase):
    SHAPES = {
        "left": lambda i: "left",
        "right": lambda i: "right",
        "zigzag": lambda i: "left" if i % 2 else "right",
    }

    def test_tall_lines(self):
        for flatten in ANY_HEIGHT:
            for name, side_of in self.SHAPES.items():
                with self.subTest(version=flatten.__name__, shape=name):
                    nodes = line(50_000, side_of)
                    flatten(nodes[0])
                    self.assert_chain(nodes)

    def test_tall_left_line_with_right_leaves(self):
        for flatten in ANY_HEIGHT:
            with self.subTest(version=flatten.__name__):
                spine = line(20_000, lambda i: "left")
                leaves = [TreeNode(-1) for _ in spine]
                for node, leaf in zip(spine, leaves):
                    node.right = leaf
                flatten(spine[0])
                self.assert_chain(spine + leaves[::-1])


class ShallowLimitTests(ChainCase):
    def test_limit_value(self):
        self.assertEqual(MAX_SHALLOW_HEIGHT, 500)

    def test_tallest_accepted_tree(self):
        for side in ("left", "right"):
            with self.subTest(side=side):
                nodes = line(500, lambda i: side)
                flatten_tree_shallow(nodes[0])
                self.assert_chain(nodes)

    def test_one_level_more_is_refused_and_unchanged(self):
        for side, other in (("left", "right"), ("right", "left")):
            with self.subTest(side=side):
                nodes = line(501, lambda i: side)
                with self.assertRaises(ValueError):
                    flatten_tree_shallow(nodes[0])
                for i, node in enumerate(nodes):
                    child = nodes[i + 1] if i < 500 else None
                    self.assertIs(getattr(node, side), child)
                    self.assertIsNone(getattr(node, other))


class FrugalMemoryTests(ChainCase):
    def test_extra_memory_does_not_grow(self):
        spine = line(20_000, lambda i: "left")
        leaves = [TreeNode(-1) for _ in spine]
        for node, leaf in zip(spine, leaves):
            node.right = leaf
        tracemalloc.start()
        try:
            flatten_tree_frugal(spine[0])
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assert_chain(spine + leaves[::-1])
        self.assertLess(peak, 10_000)  # one link per level would need 160,000 bytes


if __name__ == "__main__":
    unittest.main()

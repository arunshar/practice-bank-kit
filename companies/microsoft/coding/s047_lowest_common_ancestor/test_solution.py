"""Tests for s047. They import only from the module named solution."""

import itertools
import random
import unittest

from solution import (
    TreeNode,
    lowest_common_ancestor,
    lowest_common_ancestor_any_tree,
    lowest_common_ancestor_any_tree_shallow,
    lowest_common_ancestor_of_many,
    lowest_common_ancestor_shallow,
    lowest_common_ancestor_value,
    lowest_common_ancestor_with_duplicates,
)


def insert_all(values):
    """Build a search tree by insertion, with equal values to the right. Return (root, nodes)."""
    root, nodes = None, []
    for value in values:
        new = TreeNode(value)
        nodes.append(new)
        if root is None:
            root = new
            continue
        at = root
        while True:
            side = "left" if value < at.val else "right"
            if getattr(at, side) is None:
                setattr(at, side, new)
                break
            at = getattr(at, side)
    return root, nodes


def chain(size, side):
    """Build a one-sided search tree of 0..size-1. Return the nodes from the top down."""
    order = range(size) if side == "right" else range(size - 1, -1, -1)
    nodes = [TreeNode(value) for value in order]
    for upper, lower in zip(nodes, nodes[1:]):
        setattr(upper, side, lower)
    return nodes


def brute_force(root, targets):
    """Compare whole root-to-target paths and keep the last node that all of them share."""
    paths, stack = {}, [(root, [root])]
    while stack:
        node, path = stack.pop()
        paths[node] = path
        for child in (node.left, node.right):
            if child is not None:
                stack.append((child, path + [child]))
    best = None
    for level in zip(*(paths[target] for target in targets)):
        if any(node is not level[0] for node in level):
            break
        best = level[0]
    return best


def level_order(values):
    """Build a tree from a level-by-level list, where None marks a missing child.

    Return (root, nodes by value).
    """
    nodes = [None if value is None else TreeNode(value) for value in values]
    children = iter(nodes[1:])
    for node in nodes:
        if node is not None:
            node.left = next(children, None)
            node.right = next(children, None)
    return nodes[0], {node.val: node for node in nodes if node is not None}


# The two trees that the source shows.
SOURCE_SEARCH_TREE = [6, 2, 8, 0, 4, 7, 9, None, None, 3, 5]
SOURCE_ANY_TREE = [3, 5, 1, 6, 2, 0, 8, None, None, 7, 4]

EXAMPLE = [50, 30, 70, 20, 40, 60, 80, 35]

SEARCH_TREE_SOLVERS = (
    lowest_common_ancestor,
    lowest_common_ancestor_shallow,
    lowest_common_ancestor_with_duplicates,
)
ANY_TREE_SOLVERS = (lowest_common_ancestor_any_tree, lowest_common_ancestor_any_tree_shallow)


class SourceExampleTests(unittest.TestCase):
    def check(self, tree, a, b, expected, solvers):
        root, by_value = level_order(tree)
        for x, y in ((a, b), (b, a)):
            for solve in solvers:
                with self.subTest(solve=solve.__name__, x=x, y=y):
                    self.assertIs(solve(root, by_value[x], by_value[y]), by_value[expected])

    def test_source_example_a_search_tree(self):
        self.check(SOURCE_SEARCH_TREE, 2, 8, 6, SEARCH_TREE_SOLVERS + ANY_TREE_SOLVERS)

    def test_source_example_b_any_tree(self):
        self.check(SOURCE_ANY_TREE, 5, 1, 3, ANY_TREE_SOLVERS)

    def test_one_target_above_the_other(self):
        self.check(SOURCE_SEARCH_TREE, 2, 5, 2, SEARCH_TREE_SOLVERS + ANY_TREE_SOLVERS)
        self.check(SOURCE_ANY_TREE, 5, 4, 5, ANY_TREE_SOLVERS)

    def test_deep_pairs(self):
        self.check(SOURCE_SEARCH_TREE, 3, 5, 4, SEARCH_TREE_SOLVERS + ANY_TREE_SOLVERS)
        self.check(SOURCE_ANY_TREE, 6, 4, 5, ANY_TREE_SOLVERS)

    def test_largest_and_smallest_allowed_values(self):
        limit = 10**9
        self.check([0, -limit, limit], -limit, limit, 0, SEARCH_TREE_SOLVERS + ANY_TREE_SOLVERS)


class ShallowTests(unittest.TestCase):
    def test_none_raises(self):
        node = TreeNode(1)
        for solve in (lowest_common_ancestor_shallow, lowest_common_ancestor_any_tree_shallow):
            for args in ((None, node, node), (node, None, node), (node, node, None)):
                with self.subTest(solve=solve.__name__, args=args):
                    with self.assertRaises(ValueError):
                        solve(*args)

    def test_five_hundred_levels(self):
        for side in ("left", "right"):
            nodes = chain(500, side)
            for solve in (lowest_common_ancestor_shallow, lowest_common_ancestor_any_tree_shallow):
                with self.subTest(side=side, solve=solve.__name__):
                    self.assertIs(solve(nodes[0], nodes[-1], nodes[-2]), nodes[-2])

    def test_random_search_trees(self):
        rng = random.Random(235)
        for _ in range(300):
            root, nodes = insert_all(rng.sample(range(-100, 100), rng.randint(1, 40)))
            p, q = rng.choice(nodes), rng.choice(nodes)
            self.assertIs(lowest_common_ancestor_shallow(root, p, q), brute_force(root, [p, q]))


class BaseTests(unittest.TestCase):
    def check(self, values, a, b, expected):
        root, nodes = insert_all(values)
        by_value = {node.val: node for node in nodes}
        for x, y in ((a, b), (b, a)):
            for solve in (
                lowest_common_ancestor,
                lowest_common_ancestor_any_tree,
                lowest_common_ancestor_with_duplicates,
            ):
                with self.subTest(solve=solve.__name__, x=x, y=y):
                    self.assertIs(solve(root, by_value[x], by_value[y]), by_value[expected])

    def test_example_1_opposite_sides(self):
        self.check(EXAMPLE, 20, 60, 50)

    def test_example_2_target_is_the_answer(self):
        self.check(EXAMPLE, 30, 35, 30)

    def test_example_3_deep_in_one_subtree(self):
        self.check(EXAMPLE, 20, 35, 30)

    def test_example_4_one_sided_tree(self):
        self.check([1, 2, 3, 4], 3, 4, 3)

    def test_deep_on_the_right(self):
        self.check(EXAMPLE, 60, 80, 70)

    def test_root_is_a_target(self):
        self.check(EXAMPLE, 50, 35, 50)

    def test_negative_and_zero_values(self):
        self.check([0, -10, 10, -20, -5], -20, -5, -10)

    def test_same_node_twice(self):
        self.check(EXAMPLE, 40, 40, 40)

    def test_single_node(self):
        self.check([7], 7, 7, 7)

    def test_none_raises(self):
        node = TreeNode(1)
        for solve in (
            lowest_common_ancestor,
            lowest_common_ancestor_any_tree,
            lowest_common_ancestor_with_duplicates,
        ):
            for args in ((None, node, node), (node, None, node), (node, node, None)):
                with self.subTest(solve=solve.__name__, args=args):
                    with self.assertRaises(ValueError):
                        solve(*args)

    def test_long_one_sided_trees(self):
        size = 100_000
        for side in ("left", "right"):
            nodes = chain(size, side)
            for solve in (
                lowest_common_ancestor,
                lowest_common_ancestor_any_tree,
                lowest_common_ancestor_with_duplicates,
            ):
                with self.subTest(side=side, solve=solve.__name__):
                    self.assertIs(solve(nodes[0], nodes[-1], nodes[-2]), nodes[-2])

    def test_split_at_the_bottom_of_a_deep_zigzag(self):
        # The path turns at every level, and only the last node separates the targets.
        # The values are ten apart, which leaves room for two leaves at the bottom.
        low, high = 0, 600_000
        root = at = TreeNode(low)
        for step in range(29_000):
            if step % 2 == 0:
                at.right = TreeNode(high)
                at, high = at.right, high - 10
            else:
                low += 10
                at.left = TreeNode(low)
                at = at.left
        at.left, at.right = TreeNode(at.val - 1), TreeNode(at.val + 1)
        targets = (at.left, at.right)
        for solve in (lowest_common_ancestor, lowest_common_ancestor_any_tree,
                      lowest_common_ancestor_with_duplicates):
            with self.subTest(solve=solve.__name__):
                self.assertIs(solve(root, *targets), at)

    def test_every_small_tree_and_pair(self):
        for size in range(1, 6):
            for order in itertools.permutations(range(size)):
                root, nodes = insert_all(order)
                for p, q in itertools.product(nodes, repeat=2):
                    expected = brute_force(root, [p, q])
                    self.assertIs(lowest_common_ancestor(root, p, q), expected)
                    self.assertIs(lowest_common_ancestor_any_tree(root, p, q), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(24)
        for _ in range(400):
            values = rng.sample(range(-100, 100), rng.randint(2, 40))
            root, nodes = insert_all(values)
            p, q = rng.sample(nodes, 2)
            self.assertIs(lowest_common_ancestor(root, p, q), brute_force(root, [p, q]))


class AnyTreeTests(unittest.TestCase):
    def test_example_5_values_without_order(self):
        four, six = TreeNode(4), TreeNode(6)
        two = TreeNode(2, four, six)
        root = TreeNode(1, two, TreeNode(5))
        for solve in ANY_TREE_SOLVERS:
            with self.subTest(solve=solve.__name__):
                self.assertIs(solve(root, four, six), two)

    def test_missing_target_raises(self):
        root = TreeNode(2, TreeNode(1), TreeNode(3))
        for args in ((root.left, TreeNode(3)), (TreeNode(1), root.right)):
            with self.assertRaises(ValueError):
                lowest_common_ancestor_any_tree(root, *args)

    def test_random_shapes_with_repeated_values(self):
        rng = random.Random(236)
        for _ in range(300):
            nodes = [TreeNode(rng.randint(0, 3)) for _ in range(rng.randint(1, 30))]
            slots = [(nodes[0], "left"), (nodes[0], "right")]
            for node in nodes[1:]:
                parent, side = slots.pop(rng.randrange(len(slots)))
                setattr(parent, side, node)
                slots += [(node, "left"), (node, "right")]
            p, q = rng.choice(nodes), rng.choice(nodes)
            expected = brute_force(nodes[0], [p, q])
            for solve in ANY_TREE_SOLVERS:
                self.assertIs(solve(nodes[0], p, q), expected)


class ValueTests(unittest.TestCase):
    def test_example_6(self):
        root, _ = insert_all(EXAMPLE)
        self.assertEqual(lowest_common_ancestor_value(root, 35, 20), 30)
        self.assertIsNone(lowest_common_ancestor_value(root, 20, 65))

    def test_empty_tree(self):
        self.assertIsNone(lowest_common_ancestor_value(None, 1, 2))

    def test_zero_is_a_real_answer(self):
        root, _ = insert_all([0, -1, 1])
        self.assertEqual(lowest_common_ancestor_value(root, -1, 1), 0)

    def test_absent_value_below_a_long_chain(self):
        root = chain(50_000, "right")[0]
        self.assertEqual(lowest_common_ancestor_value(root, 49_999, 49_998), 49_998)
        self.assertIsNone(lowest_common_ancestor_value(root, 49_999, 50_000))
        self.assertIsNone(lowest_common_ancestor_value(root, -1, 0))

    def test_all_pairs_present_and_absent(self):
        rng = random.Random(7)
        for _ in range(60):
            root, nodes = insert_all(rng.sample(range(12), rng.randint(1, 9)))
            by_value = {node.val: node for node in nodes}
            for a, b in itertools.product(range(-1, 13), repeat=2):
                expected = None
                if a in by_value and b in by_value:
                    expected = brute_force(root, [by_value[a], by_value[b]]).val
                self.assertEqual(lowest_common_ancestor_value(root, a, b), expected)


class ManyTests(unittest.TestCase):
    def test_example_7(self):
        root, nodes = insert_all(EXAMPLE)
        by_value = {node.val: node for node in nodes}
        targets = [by_value[v] for v in (35, 20, 40)]
        self.assertIs(lowest_common_ancestor_of_many(root, targets), by_value[30])

    def test_one_target_and_repeats(self):
        root, nodes = insert_all(EXAMPLE)
        self.assertIs(lowest_common_ancestor_of_many(root, [nodes[4]]), nodes[4])
        self.assertIs(lowest_common_ancestor_of_many(root, [nodes[4]] * 3), nodes[4])

    def test_bad_input_raises(self):
        root = TreeNode(1)
        for args in ((root, []), (root, [root, None]), (None, [root])):
            with self.assertRaises(ValueError):
                lowest_common_ancestor_of_many(*args)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(300):
            root, nodes = insert_all(rng.sample(range(100), rng.randint(1, 30)))
            targets = rng.sample(nodes, rng.randint(1, len(nodes)))
            self.assertIs(
                lowest_common_ancestor_of_many(root, targets), brute_force(root, targets)
            )


class InputTests(unittest.TestCase):
    def test_the_tree_is_not_changed(self):
        root, nodes = insert_all(EXAMPLE)
        before = [(node.val, node.left, node.right) for node in nodes]
        p, q = nodes[3], nodes[7]
        for solve in SEARCH_TREE_SOLVERS + ANY_TREE_SOLVERS:
            solve(root, p, q)
        lowest_common_ancestor_of_many(root, [q, p, nodes[5]])
        lowest_common_ancestor_value(root, 20, 35)
        self.assertEqual([(node.val, node.left, node.right) for node in nodes], before)

    def test_many_targets_in_every_order_with_an_ancestor_among_them(self):
        root, nodes = insert_all(EXAMPLE)
        by_value = {node.val: node for node in nodes}
        for order in itertools.permutations((35, 30, 40)):
            targets = [by_value[value] for value in order]
            self.assertIs(lowest_common_ancestor_of_many(root, targets), by_value[30])
            self.assertEqual([target.val for target in targets], list(order))


class DuplicateTests(unittest.TestCase):
    def test_all_values_equal(self):
        root, nodes = insert_all([0, 0, 0, 0])
        for i, j in itertools.product(range(4), repeat=2):
            answer = lowest_common_ancestor_with_duplicates(root, nodes[i], nodes[j])
            self.assertIs(answer, nodes[min(i, j)])

    def test_example_8(self):
        root, nodes = insert_all([2, 2, 3])
        self.assertIs(lowest_common_ancestor_with_duplicates(root, nodes[1], nodes[2]), nodes[1])

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(500):
            root, nodes = insert_all([rng.randint(0, 6) for _ in range(rng.randint(1, 25))])
            p, q = rng.choice(nodes), rng.choice(nodes)
            self.assertIs(
                lowest_common_ancestor_with_duplicates(root, p, q), brute_force(root, [p, q])
            )


if __name__ == "__main__":
    unittest.main()

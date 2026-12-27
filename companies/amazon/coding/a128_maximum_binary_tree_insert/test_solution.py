"""Tests for a128. Run with: practicebank test a128 --target solution"""

import random
import unittest

from solution import (
    AppendOnlyMaxTree,
    TreeNode,
    build_max_tree,
    insert_at_front,
    insert_into_max_tree,
    insert_without_mutation,
    join_max_trees,
    recover_list,
    remove_last,
)

# (list behind the given tree, new value, expected tree level by level)
EXAMPLES = [
    ([2, 6, 1, 4], 5, [6, 2, 5, None, None, 4, None, 1]),
    ([2, 6, 1, 4], 3, [6, 2, 4, None, None, 1, 3]),
    ([2, 6, 1, 4], 9, [9, 6, None, 2, 4, None, None, 1]),
    ([7], 3, [7, None, 3]),
]


def brute_build(values):
    """Follow the definition directly. The lists given to this helper are short."""
    if not values:
        return None
    top = values.index(max(values))
    return TreeNode(values[top], brute_build(values[:top]), brute_build(values[top + 1:]))


def level_order(root):
    """Values level by level, None for a missing child, no trailing None."""
    out, queue = [], [root]
    for node in queue:  # the list grows while we read it
        if len(out) > 1000:
            raise AssertionError("the result is far too large, so it may have a cycle")
        out.append(None if node is None else node.value)
        if node is not None:
            queue.append(node.left)
            queue.append(node.right)
    while out and out[-1] is None:
        out.pop()
    return out


def in_order(root, limit):
    """Values from left to right. It uses no recursion, and it fails after limit steps."""
    values, waiting, node = [], [], root
    for _ in range(limit):
        if node is None and not waiting:
            return values
        if node is not None:
            waiting.append(node)
            node = node.left
        else:
            node = waiting.pop()
            values.append(node.value)
            node = node.right
    raise AssertionError("the result has too many nodes, so it may have a cycle")


def random_list(rng, longest=12):
    return rng.sample(range(-20, 21), rng.randint(0, longest))


def right_chain(size):
    """The tree for size, size - 1, ..., 1."""
    root = None
    for value in range(1, size + 1):
        root = TreeNode(value, right=root)
    return root


def left_chain(size):
    """The tree for 1, 2, ..., size."""
    root = None
    for value in range(1, size + 1):
        root = TreeNode(value, left=root)
    return root


class InsertTest(unittest.TestCase):
    def test_examples(self):
        for values, value, expected in EXAMPLES:
            for insert in (insert_into_max_tree, insert_without_mutation):
                with self.subTest(values=values, value=value, insert=insert.__name__):
                    self.assertEqual(level_order(insert(brute_build(values), value)), expected)

    def test_empty_tree(self):
        for insert in (insert_into_max_tree, insert_without_mutation, insert_at_front):
            self.assertEqual(level_order(insert(None, 0)), [0])

    def test_negative_values_and_zero(self):
        self.assertEqual(level_order(insert_into_max_tree(brute_build([-5, -2]), -3)), [-2, -5, -3])
        self.assertEqual(level_order(insert_into_max_tree(brute_build([-5, -2]), 0)), [0, -2, None, -5])

    def test_random_against_the_definition(self):
        rng = random.Random(128)
        for _ in range(1500):
            values = random_list(rng)
            value = rng.choice([v for v in range(-25, 26) if v not in values])
            expected = level_order(brute_build(values + [value]))
            self.assertEqual(level_order(insert_into_max_tree(brute_build(values), value)), expected)
            original = brute_build(values)
            self.assertEqual(level_order(insert_without_mutation(original, value)), expected)
            self.assertEqual(level_order(original), level_order(brute_build(values)))
            self.assertEqual(
                level_order(insert_at_front(brute_build(values), value)),
                level_order(brute_build([value] + values)),
            )

    def test_values_beyond_64_bits_and_neighbors(self):
        big = 2**70
        root = brute_build([-big, big, -1, 1])
        self.assertEqual(level_order(insert_into_max_tree(root, big - 1)),
                         [big, -big, big - 1, None, None, 1, None, -1])
        root = brute_build([-big, big, -1, 1])
        self.assertEqual(level_order(insert_into_max_tree(root, 0)),
                         [big, -big, 1, None, None, -1, 0])

    def test_old_tree_survives_many_versions(self):
        versions = [None]
        values = [5, 1, 4, 2, 3, 0, 9, 7]
        for value in values:
            versions.append(insert_without_mutation(versions[-1], value))
        for count, root in enumerate(versions):
            self.assertEqual(level_order(root), level_order(brute_build(values[:count])))

    def test_tie_raises_and_changes_nothing(self):
        for insert in (insert_into_max_tree, insert_without_mutation):
            for value in (6, 4):  # both lie on the path that the new value follows
                root = brute_build([2, 6, 1, 4])
                with self.assertRaises(ValueError):
                    insert(root, value)
                self.assertEqual(level_order(root), [6, 2, 4, None, None, 1])
        for value in (6, 2):
            root = brute_build([2, 6, 1, 4])
            with self.assertRaises(ValueError):
                insert_at_front(root, value)
            self.assertEqual(level_order(root), [6, 2, 4, None, None, 1])

    def test_repeat_that_is_never_compared_is_accepted(self):
        for insert in (insert_into_max_tree, insert_without_mutation):
            self.assertEqual(level_order(insert(brute_build([2, 6, 1, 4]), 2)),
                             [6, 2, 4, None, None, 1, 2])

    def test_value_must_be_an_int(self):
        for insert in (insert_into_max_tree, insert_without_mutation, insert_at_front):
            for bad in (None, "3", 2.5, True):
                with self.subTest(insert=insert.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        insert(brute_build([5]), bad)

    def test_deep_trees(self):
        size = 50_000
        for insert in (insert_into_max_tree, insert_without_mutation):
            node = insert(right_chain(size), 0)
            for value in range(size, 0, -1):
                self.assertEqual(node.value, value)
                node = node.right
            self.assertEqual((node.value, node.left, node.right), (0, None, None))
        node = insert_at_front(left_chain(size), 0)
        for _ in range(size):
            node = node.left
        self.assertEqual((node.value, node.left, node.right), (0, None, None))


class BuildTest(unittest.TestCase):
    def test_small(self):
        self.assertIsNone(build_max_tree([]))
        self.assertEqual(level_order(build_max_tree([2, 6, 1, 4])), [6, 2, 4, None, None, 1])

    def test_random_against_the_definition(self):
        rng = random.Random(1280)
        for _ in range(500):
            values = random_list(rng)
            self.assertEqual(level_order(build_max_tree(values)), level_order(brute_build(values)))

    def test_bad_values(self):
        for bad in ([1, 5, 1], [3, 3], [1, None], [True]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    build_max_tree(bad)

    def test_growing_tree_is_correct_after_every_step(self):
        rng = random.Random(1281)
        for _ in range(100):
            values = random_list(rng)
            tree = AppendOnlyMaxTree()
            self.assertIsNone(tree.root())
            for count, value in enumerate(values, 1):
                tree.append(value)
                self.assertEqual(level_order(tree.root()), level_order(brute_build(values[:count])))

    def test_rejected_append_changes_nothing(self):
        tree = AppendOnlyMaxTree()
        for value in (1, 5, 3):
            tree.append(value)
        for bad in (1, 5, 3, "x", False):
            with self.assertRaises(ValueError):
                tree.append(bad)
        tree.append(4)
        self.assertEqual(level_order(tree.root()), [5, 1, 4, None, None, 3])

    def test_long_inputs(self):
        size = 50_000
        for values in (list(range(size)), list(range(size, 0, -1))):
            self.assertEqual(in_order(build_max_tree(values), 3 * size), values)


class FollowUpTest(unittest.TestCase):
    def test_recover_list(self):
        self.assertEqual(recover_list(None), [])
        rng = random.Random(1282)
        for _ in range(300):
            values = random_list(rng)
            self.assertEqual(recover_list(brute_build(values)), values)
        size = 50_000
        self.assertEqual(recover_list(left_chain(size)), list(range(1, size + 1)))
        self.assertEqual(recover_list(right_chain(size)), list(range(size, 0, -1)))

    def test_remove_last(self):
        self.assertIsNone(remove_last(TreeNode(4)))
        with self.assertRaises(ValueError):
            remove_last(None)
        rng = random.Random(1283)
        for _ in range(500):
            values = random_list(rng) or [1]
            self.assertEqual(level_order(remove_last(brute_build(values))),
                             level_order(brute_build(values[:-1])))

    def test_remove_last_reverses_an_insert(self):
        rng = random.Random(1285)
        for _ in range(500):
            values = random_list(rng)
            value = rng.choice([v for v in range(-25, 26) if v not in values])
            root = remove_last(insert_into_max_tree(brute_build(values), value))
            self.assertEqual(level_order(root), level_order(brute_build(values)))

    def test_remove_last_keeps_a_deep_left_part(self):
        size = 50_000
        root = remove_last(TreeNode(size + 1, right=left_chain(size)))
        self.assertEqual(root.value, size + 1)
        self.assertEqual(in_order(root.right, 3 * size), list(range(1, size)))

    def test_join_example_and_empty_sides(self):
        joined = join_max_trees(brute_build([2, 6, 1]), brute_build([4, 9, 3]))
        self.assertEqual(level_order(joined), [9, 6, 3, 2, 4, None, None, None, None, 1])
        self.assertIsNone(join_max_trees(None, None))
        self.assertEqual(level_order(join_max_trees(TreeNode(1), None)), [1])
        self.assertEqual(level_order(join_max_trees(None, TreeNode(1))), [1])

    def test_join_random(self):
        rng = random.Random(1284)
        for _ in range(1500):
            values = random_list(rng, 16)
            cut = rng.randint(0, len(values))
            joined = join_max_trees(brute_build(values[:cut]), brute_build(values[cut:]))
            self.assertEqual(level_order(joined), level_order(brute_build(values)))

    def test_join_tie_raises_and_changes_nothing(self):
        first, second = brute_build([9, 5]), brute_build([5, 7])
        with self.assertRaises(ValueError):
            join_max_trees(first, second)
        self.assertEqual(level_order(first), [9, None, 5])
        self.assertEqual(level_order(second), [7, 5])

    def test_join_deep(self):
        size = 50_000
        # Odd values fall in the first list, and even values rise in the second.
        first = second = None
        for value in range(1, size, 2):
            first = TreeNode(value, right=first)
            second = TreeNode(value + 1, left=second)
        expected = list(range(size - 1, 0, -2)) + list(range(2, size + 1, 2))
        self.assertEqual(in_order(join_max_trees(first, second), 3 * size), expected)


if __name__ == "__main__":
    unittest.main()

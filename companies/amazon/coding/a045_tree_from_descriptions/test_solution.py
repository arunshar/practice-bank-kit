"""Tests for a045. Run with: practicebank test a045 --target solution"""

import random
import unittest

from solution import TreeBuilder, TreeNode, build_tree, build_tree_checked

EXAMPLE_1 = [(7, 3, 1), (7, 9, 0), (3, 1, 1), (3, 5, 0)]
EXAMPLE_2 = [(3, 1, 1), (9, 8, 1), (3, 5, 0), (9, 12, 0), (7, 9, 0), (7, 3, 1)]


def level_order(root):
    """Values level by level, None for a missing child, no trailing None."""
    out, queue = [], [root]
    for node in queue:  # the list grows while we read it
        if len(out) > 1000:  # the trees given to this helper are small
            raise AssertionError("the result has a cycle")
        out.append(None if node is None else node.value)
        if node is not None:
            queue.append(node.left)
            queue.append(node.right)
    while out and out[-1] is None:
        out.pop()
    return out


def feed(descriptions):
    """Build through TreeBuilder, one description at a time."""
    builder = TreeBuilder()
    for parent, child, is_left in descriptions:
        builder.add(parent, child, is_left)
    return builder.root()


def brute_build(descriptions):
    """Reference for valid input: no dict and no set, only linear searches."""
    nodes = []

    def find(value):
        for node in nodes:
            if node.value == value:
                return node
        nodes.append(TreeNode(value))
        return nodes[-1]

    for parent, child, is_left in descriptions:
        if is_left:
            find(parent).left = find(child)
        else:
            find(parent).right = find(child)
    for node in nodes:
        if all(child != node.value for _, child, _ in descriptions):
            return node
    raise AssertionError("the reference needs valid input")


def brute_is_valid(descriptions):
    """Check the definition: free slots, one parent each, and all climb to one root."""
    edges = []
    for edge in descriptions:
        if edge not in edges:
            edges.append(edge)
    values = {v for parent, child, _ in edges for v in (parent, child)}
    for i, (parent, child, side) in enumerate(edges):
        for other_parent, other_child, other_side in edges[i + 1:]:
            if child == other_child or (parent, side) == (other_parent, other_side):
                return False
    tops = set()
    for value in values:
        for _ in range(len(values) + 1):
            above = [parent for parent, child, _ in edges if child == value]
            if not above:
                tops.add(value)
                break
            value = above[0]
        else:
            return False  # still climbing after more steps than values
    return len(tops) == 1


def random_tree(rng, size):
    """Descriptions of a random tree with `size` >= 2 distinct values, parents first."""
    values = rng.sample(range(-50, 51), size)
    free = [(values[0], 1), (values[0], 0)]
    out = []
    for value in values[1:]:
        parent, side = free.pop(rng.randrange(len(free)))
        out.append((parent, value, side))
        free += [(value, 1), (value, 0)]
    return out


ALL_BUILDERS = (build_tree, build_tree_checked, feed)


class ValidInput(unittest.TestCase):
    def check(self, descriptions, expected):
        for build in ALL_BUILDERS:
            with self.subTest(build=build.__name__):
                self.assertEqual(level_order(build(descriptions)), expected)

    def test_example_1(self):
        self.check(EXAMPLE_1, [7, 3, 9, 1, 5])

    def test_example_2_shuffled_forest(self):
        self.check(EXAMPLE_2, [7, 3, 9, 1, 5, 8, 12])

    def test_example_3_one_right_child(self):
        self.check([(4, -2, 0)], [4, None, -2])

    def test_one_left_child(self):
        self.check([(4, -2, 1)], [4, -2])

    def test_zero_and_negative_values(self):
        self.check([(-1, 0, 1), (0, -5, 0), (-1, -2, 0)], [-1, 0, -2, None, -5])

    def test_zero_as_root(self):
        self.check([(0, 1, 0)], [0, None, 1])

    def test_boolean_flags(self):
        self.check([(1, 2, True), (1, 3, False)], [1, 2, 3])

    def test_root_first_seen_last(self):
        self.check([(2, 1, 1), (3, 2, 1), (4, 3, 1)], [4, 3, None, 2, None, 1])

    def test_repeated_description(self):
        self.check([(1, 2, 1), (1, 3, 0), (1, 2, 1)], [1, 2, 3])

    def test_input_is_not_modified(self):
        for build in ALL_BUILDERS:
            data = list(EXAMPLE_2)
            build(data)
            self.assertEqual(data, EXAMPLE_2)

    def test_deep_chain_in_both_orders(self):
        size = 20000
        chain = [(i, i + 1, i % 2) for i in range(size)]
        for build in ALL_BUILDERS:
            for data in (chain, chain[::-1]):
                node = build(data)
                for i in range(size):
                    self.assertEqual(node.value, i)
                    empty = node.right if i % 2 else node.left
                    self.assertIsNone(empty)
                    node = node.left if i % 2 else node.right
                self.assertEqual((node.value, node.left, node.right), (size, None, None))

    def test_random_against_linear_search(self):
        rng = random.Random(45)
        for _ in range(600):
            data = random_tree(rng, rng.randint(2, 14))
            expected = level_order(brute_build(data))
            rng.shuffle(data)
            self.check(data, expected)


class BadInput(unittest.TestCase):
    def rejected(self, descriptions, builders):
        for build in builders:
            with self.subTest(build=build.__name__, data=descriptions):
                with self.assertRaises(ValueError):
                    build(descriptions)

    def test_every_function_rejects(self):
        self.rejected([], ALL_BUILDERS)
        self.rejected([(1, 2, 1), (3, 4, 1)], ALL_BUILDERS)  # two trees
        self.rejected([(1, 2, 1), (2, 1, 1)], ALL_BUILDERS)  # only a cycle
        self.rejected([(1, 1, 1)], ALL_BUILDERS)  # its own parent

    def test_bad_flag(self):
        for flag in (2, -1, None, "left", "right", "1"):
            self.rejected([(1, 2, flag)], ALL_BUILDERS)

    def test_conflicts(self):
        strict = (build_tree_checked, feed)
        self.rejected([(1, 3, 1), (2, 3, 1), (1, 2, 0)], strict)  # Example 4
        self.rejected([(1, 2, 1), (3, 4, 1), (4, 3, 1)], strict)  # Example 5
        self.rejected([(1, 2, 1), (1, 2, 0)], strict)  # one child on both sides
        self.rejected([(1, 2, 1), (1, 3, 1)], strict)  # two left children
        self.rejected([(1, 2, 0), (1, 3, 0)], strict)  # two right children
        self.rejected([(1, 2, 1), (3, 3, 1)], strict)  # self link beside a tree

    def test_random_against_definition(self):
        rng = random.Random(2196)
        seen = {True: 0, False: 0}
        for _ in range(6000):
            if rng.random() < 0.5:
                data = [
                    (rng.randint(0, 4), rng.randint(0, 4), rng.randint(0, 1))
                    for _ in range(rng.randint(0, 4))
                ]
            else:  # a real tree with one entry replaced
                data = random_tree(rng, rng.randint(2, 6))
                values = [v for parent, child, _ in data for v in (parent, child)]
                data[rng.randrange(len(data))] = (
                    rng.choice(values), rng.choice(values), rng.randint(0, 1))
                rng.shuffle(data)
            valid = brute_is_valid(data)
            seen[valid] += 1
            if valid:
                expected = level_order(brute_build(data))
                for build in ALL_BUILDERS:
                    self.assertEqual(level_order(build(data)), expected, data)
            else:
                self.rejected(data, (build_tree_checked, feed))
        self.assertGreater(min(seen.values()), 500)  # both kinds were covered


class Builder(unittest.TestCase):
    def test_example_6_tree_counts(self):
        builder, counts = TreeBuilder(), []
        self.assertEqual(builder.tree_count(), 0)
        for description in EXAMPLE_2:
            builder.add(*description)
            counts.append(builder.tree_count())
        self.assertEqual(counts, [1, 2, 2, 2, 2, 1])

    def test_root_is_refused_until_one_tree(self):
        builder = TreeBuilder()
        with self.assertRaises(ValueError):
            builder.root()
        builder.add(1, 2, 1)
        self.assertEqual(builder.root().value, 1)
        builder.add(3, 4, 1)
        with self.assertRaises(ValueError):
            builder.root()
        builder.add(4, 1, 0)
        self.assertEqual(level_order(builder.root()), [3, 4, None, None, 1, 2])

    def test_rejected_add_changes_nothing(self):
        builder = TreeBuilder()
        builder.add(1, 2, 1)
        builder.add(2, 3, 1)
        bad = [(8, 2, 1), (1, 9, 1), (3, 1, 0), (2, 1, 0), (7, 7, 1), (1, 6, 5), (1, 2, 0)]
        for description in bad:
            with self.subTest(description=description):
                with self.assertRaises(ValueError):
                    builder.add(*description)
                self.assertEqual(builder.tree_count(), 1)
                self.assertEqual(level_order(builder.root()), [1, 2, None, 3])
        # The values from the rejected calls are still free to use.
        builder.add(3, 9, 0)
        builder.add(8, 1, 0)
        self.assertEqual(level_order(builder.root()), [8, None, 1, 2, None, 3, None, None, 9])

    def test_repeat_keeps_the_count(self):
        builder = TreeBuilder()
        builder.add(1, 2, 1)
        builder.add(1, 2, True)
        self.assertEqual(builder.tree_count(), 1)

    def test_random_counts(self):
        rng = random.Random(7)
        for _ in range(200):
            data = random_tree(rng, rng.randint(2, 14))
            rng.shuffle(data)
            builder = TreeBuilder()
            for i, description in enumerate(data):
                builder.add(*description)
                parents = {parent for parent, _, _ in data[: i + 1]}
                children = {child for _, child, _ in data[: i + 1]}
                # Each tree of a valid forest has exactly one value without a parent.
                self.assertEqual(builder.tree_count(), len(parents - children))


class Adversarial(unittest.TestCase):
    def test_small_new_root_above_a_large_tree(self):
        # The new top has the smaller set, so the root must not follow the size.
        builder = TreeBuilder()
        for i in range(1, 30):
            builder.add(i, i + 1, 1)
        builder.add(0, 1, 0)
        self.assertEqual(builder.root().value, 0)
        builder.add(-1, 0, 1)
        self.assertEqual(builder.root().value, -1)
        self.assertEqual(builder.tree_count(), 1)

    def test_long_cycles_are_found_without_recursion(self):
        size = 20000
        ring = [(i, (i + 1) % size, 1) for i in range(size)]
        for build in ALL_BUILDERS:
            with self.assertRaises(ValueError):
                build(ring)
        # A ring beside a good tree leaves one root, so counting is not enough.
        for build in (build_tree_checked, feed):
            with self.assertRaises(ValueError):
                build(ring + [(-1, -2, 1)])

    def test_builder_against_definition_step_by_step(self):
        rng = random.Random(4500)
        for _ in range(400):
            builder, kept = TreeBuilder(), []
            for _ in range(10):
                new = (rng.randint(0, 6), rng.randint(0, 6), rng.randint(0, 1))
                trial = kept if new in kept else kept + [new]
                free = all(
                    new == old or (new[1] != old[1] and new[::2] != old[::2])
                    for old in kept
                )
                above, steps = {c: p for p, c, _ in trial}, 0
                value = new[1]
                while value in above and steps <= len(trial):
                    value, steps = above[value], steps + 1
                if free and steps <= len(trial):
                    builder.add(*new)
                    kept = trial
                else:
                    with self.assertRaises(ValueError):
                        builder.add(*new)
                tops = {p for p, _, _ in kept} - {c for _, c, _ in kept}
                self.assertEqual(builder.tree_count(), len(tops))
                if len(tops) == 1:
                    self.assertEqual(builder.root().value, tops.pop())

    def test_full_width_digit_is_not_a_flag(self):
        for build in ALL_BUILDERS:
            with self.assertRaises(ValueError):
                build([(1, 2, "\uff11")])


if __name__ == "__main__":
    unittest.main()

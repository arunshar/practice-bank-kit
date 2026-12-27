"""Tests for b075. Run: practicebank test b075 --target solution"""
import itertools
import random
import time
import unittest

from solution import (BinaryNode, Node, build_tree, count_paths, count_paths_binary, count_root_to_leaf,
                      count_turning_paths, list_paths, path_sum)

DEEP = 50_000


def make_tree(values, parents):
    """Link plain nodes without checks. The parent of the root is None."""
    nodes = [Node(value) for value in values]
    root = None
    for node, parent in zip(nodes, parents):
        if parent is None:
            root = node
        else:
            nodes[parent].children.append(node)
    return root


def snapshot(node):
    """A nested tuple of a shallow tree, used to see whether a call changed it."""
    return (node.val, tuple(snapshot(child) for child in node.children))


def branch_to(index, parents):
    """Indices from the root down to one node."""
    branch = []
    while index is not None:
        branch.append(index)
        index = parents[index]
    return branch[::-1]


def brute_paths(values, parents, target):
    """Try every start above every end node. Return the value lists, in no special order."""
    found = []
    for end in range(len(values)):
        branch = [values[i] for i in branch_to(end, parents)]
        found.extend(branch[start:] for start in range(len(branch)) if sum(branch[start:]) == target)
    return found


def brute_root_to_leaf(values, parents, target):
    leaves = [i for i in range(len(values)) if i not in parents]
    return sum(sum(values[i] for i in branch_to(leaf, parents)) == target for leaf in leaves)


def brute_turning(values, parents, target):
    """Try every unordered pair of ends, where both ends may be the same node."""
    total = 0
    for a in range(len(values)):
        for b in range(a, len(values)):
            up, down = branch_to(a, parents), branch_to(b, parents)
            shared = [i for i in up if i in down]
            on_path = (set(up) ^ set(down)) | {shared[-1]}  # the deepest shared node is the top
            total += sum(values[i] for i in on_path) == target
    return total


def random_shape(rng, size):
    return [None] + [rng.randrange(i) for i in range(1, size)]


EXAMPLE_VALUES = [2, 1, 3, -2, 2, -1, 1, 3]
EXAMPLE_PARENTS = [None, 0, 0, 0, 1, 1, 3, 3]


def example():
    return make_tree(EXAMPLE_VALUES, EXAMPLE_PARENTS)


class CountPathsTest(unittest.TestCase):
    def test_examples(self):
        for target, expected in [(3, 5), (5, 2), (0, 2), (2, 3), (4, 0)]:
            with self.subTest(target=target):
                self.assertEqual(count_paths(example(), target), expected)

    def test_empty_tree(self):
        self.assertEqual(count_paths(None, 0), 0)
        self.assertEqual(count_paths(None, 5), 0)

    def test_single_node(self):
        self.assertEqual(count_paths(Node(5), 5), 1)
        self.assertEqual(count_paths(Node(5), 0), 0)
        self.assertEqual(count_paths(Node(-5), -5), 1)

    def test_target_zero_needs_a_real_path(self):
        self.assertEqual(count_paths(make_tree([1, 2], [None, 0]), 0), 0)
        self.assertEqual(count_paths(Node(0), 0), 1)

    def test_zeros_count_every_start_and_end(self):
        # A chain of three zeros has 3 + 2 + 1 downward paths.
        self.assertEqual(count_paths(make_tree([0, 0, 0], [None, 0, 1]), 0), 6)

    def test_siblings_do_not_share_prefix_sums(self):
        # 1 + 2 lies on two sibling branches, and no downward path joins them.
        self.assertEqual(count_paths(make_tree([10, 1, 2], [None, 0, 0]), 3), 0)
        # The left child has prefix 1. The right child has prefix 4, and 4 - 1 = 3 is a false match.
        self.assertEqual(count_paths(make_tree([0, 1, 4], [None, 0, 0]), 3), 0)

    def test_repeated_prefix_survives_after_a_child_leaves(self):
        # The zero child repeats the root's prefix. Its exit must remove only one copy.
        self.assertEqual(count_paths(make_tree([1, 0, 5], [None, 0, 0]), 5), 1)

    def test_none_child_is_skipped(self):
        root = Node(1, [None, Node(2), None, Node(2)])
        self.assertEqual(count_paths(root, 3), 2)
        self.assertEqual(list_paths(root, 3), [[1, 2], [1, 2]])
        self.assertEqual(count_turning_paths(root, 5), 1)
        self.assertEqual(count_root_to_leaf(root, 3), 2)
        self.assertEqual(count_root_to_leaf(Node(1, [None]), 1), 1)

    def test_large_values(self):
        big = 10 ** 18
        self.assertEqual(count_paths(make_tree([big, big, -big], [None, 0, 1]), big), 3)

    def test_tree_is_not_changed(self):
        root = example()
        before = snapshot(root)
        for function in (count_paths, count_root_to_leaf, list_paths, count_turning_paths):
            first = function(root, 3)
            self.assertEqual(function(root, 3), first)
        self.assertEqual(snapshot(root), before)

    def test_deep_chain(self):
        root = make_tree([0] * DEEP, [None] + list(range(DEEP - 1)))
        self.assertEqual(count_paths(root, 0), DEEP * (DEEP + 1) // 2)

    def test_wide_star(self):
        root = make_tree([1] * DEEP, [None] + [0] * (DEEP - 1))
        self.assertEqual(count_paths(root, 2), DEEP - 1)

    def test_random_against_brute_force(self):
        rng = random.Random(75)
        for _ in range(3000):
            size = rng.randint(1, 10)
            values = [rng.randint(-3, 3) for _ in range(size)]
            parents = random_shape(rng, size)
            target = rng.randint(-5, 5)
            with self.subTest(values=values, parents=parents, target=target):
                self.assertEqual(count_paths(make_tree(values, parents), target),
                                 len(brute_paths(values, parents, target)))


class PathSumTest(unittest.TestCase):
    """The signature that the source shows."""

    def test_examples(self):
        for target, expected in [(3, 5), (5, 2), (0, 2), (4, 0)]:
            with self.subTest(target=target):
                self.assertEqual(path_sum(example(), target), expected)

    def test_match_in_the_middle_of_a_branch(self):
        chain = make_tree([5, 1, 2, 7], [None, 0, 1, 2])
        self.assertEqual(path_sum(chain, 3), 1)

    def test_sum_passes_the_target_and_comes_back(self):
        # A sliding window drops the first node and misses the path [1, 2, -2].
        self.assertEqual(path_sum(make_tree([1, 2, -2], [None, 0, 1]), 1), 2)

    def test_each_branch_starts_from_the_same_ancestors(self):
        # Both leaves end a path [2, 3, 4] that shares its first two nodes with the other one.
        self.assertEqual(path_sum(make_tree([2, 3, 4, 4], [None, 0, 1, 1]), 9), 2)

    def test_empty(self):
        self.assertEqual(path_sum(None, 0), 0)


class BinaryTest(unittest.TestCase):
    def test_example(self):
        root = BinaryNode(4, BinaryNode(1, BinaryNode(3), BinaryNode(-1)), BinaryNode(-2, None, BinaryNode(6)))
        self.assertEqual(count_paths_binary(root, 4), 4)
        self.assertEqual(count_paths_binary(root, 8), 2)

    def test_empty_and_one_sided(self):
        self.assertEqual(count_paths_binary(None, 0), 0)
        self.assertEqual(count_paths_binary(BinaryNode(1, None, BinaryNode(2)), 3), 1)
        self.assertEqual(count_paths_binary(BinaryNode(1, BinaryNode(2), None), 3), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(76)
        for _ in range(1500):
            size = rng.randint(1, 10)
            values = [rng.randint(-3, 3) for _ in range(size)]
            nodes = [BinaryNode(value) for value in values]
            parents = [None]
            free = [(0, "left"), (0, "right")]
            for i in range(1, size):
                parent, side = free.pop(rng.randrange(len(free)))
                setattr(nodes[parent], side, nodes[i])
                parents.append(parent)
                free += [(i, "left"), (i, "right")]
            target = rng.randint(-5, 5)
            with self.subTest(values=values, parents=parents, target=target):
                self.assertEqual(count_paths_binary(nodes[0], target),
                                 len(brute_paths(values, parents, target)))


class RootToLeafTest(unittest.TestCase):
    def test_examples(self):
        for target, expected in [(3, 1), (5, 2), (1, 1), (0, 0), (4, 0)]:
            with self.subTest(target=target):
                self.assertEqual(count_root_to_leaf(example(), target), expected)

    def test_must_end_at_a_leaf(self):
        chain = make_tree([1, 2, 3], [None, 0, 1])
        self.assertEqual(count_root_to_leaf(chain, 3), 0)
        self.assertEqual(count_root_to_leaf(chain, 6), 1)

    def test_empty_and_single(self):
        self.assertEqual(count_root_to_leaf(None, 0), 0)
        self.assertEqual(count_root_to_leaf(Node(0), 0), 1)

    def test_deep_chain(self):
        root = make_tree([1] * DEEP, [None] + list(range(DEEP - 1)))
        self.assertEqual(count_root_to_leaf(root, DEEP), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(77)
        for _ in range(1500):
            size = rng.randint(1, 10)
            values = [rng.randint(-3, 3) for _ in range(size)]
            parents = random_shape(rng, size)
            target = rng.randint(-5, 5)
            with self.subTest(values=values, parents=parents, target=target):
                self.assertEqual(count_root_to_leaf(make_tree(values, parents), target),
                                 brute_root_to_leaf(values, parents, target))


class ListPathsTest(unittest.TestCase):
    def test_examples_and_order(self):
        self.assertEqual(list_paths(example(), 3), [[2, 1], [1, 2], [3], [2, -2, 3], [3]])
        self.assertEqual(list_paths(example(), 4), [])

    def test_same_end_goes_from_longest_to_shortest(self):
        self.assertEqual(list_paths(make_tree([0, 0, 1], [None, 0, 1]), 1), [[0, 0, 1], [0, 1], [1]])

    def test_empty(self):
        self.assertEqual(list_paths(None, 0), [])

    def test_deep_chain(self):
        root = make_tree([1] * DEEP, [None] + list(range(DEEP - 1)))
        self.assertEqual(list_paths(root, DEEP - 1), [[1] * (DEEP - 1)] * 2)

    def test_random_against_brute_force(self):
        rng = random.Random(78)
        for _ in range(2000):
            size = rng.randint(1, 10)
            values = [rng.randint(-3, 3) for _ in range(size)]
            parents = random_shape(rng, size)
            target = rng.randint(-5, 5)
            with self.subTest(values=values, parents=parents, target=target):
                self.assertEqual(sorted(list_paths(make_tree(values, parents), target)),
                                 sorted(brute_paths(values, parents, target)))


class TurningPathsTest(unittest.TestCase):
    def test_examples(self):
        for target, expected in [(3, 8), (5, 3), (0, 3), (4, 3), (7, 0)]:
            with self.subTest(target=target):
                self.assertEqual(count_turning_paths(example(), target), expected)

    def test_empty_and_single(self):
        self.assertEqual(count_turning_paths(None, 0), 0)
        self.assertEqual(count_turning_paths(Node(4), 4), 1)
        self.assertEqual(count_turning_paths(Node(4), 0), 0)
        self.assertEqual(count_turning_paths(Node(4), 8), 0)  # a node is not used twice

    def test_both_ends_never_share_a_child_branch(self):
        # Nodes 2 and 3 sit below the same child, so their path turns at node 1 and has sum 11.
        root = make_tree([100, 1, 4, 6], [None, 0, 1, 1])
        self.assertEqual(count_turning_paths(root, 11), 1)
        self.assertEqual(count_turning_paths(root, 112), 0)

    def test_deep_chain_and_wide_star(self):
        chain = make_tree([0] * DEEP, [None] + list(range(DEEP - 1)))
        self.assertEqual(count_turning_paths(chain, 0), DEEP * (DEEP + 1) // 2)
        star = make_tree([0] * DEEP, [None] + [0] * (DEEP - 1))
        self.assertEqual(count_turning_paths(star, 0), DEEP * (DEEP + 1) // 2)

    def test_long_chain_with_a_leaf_on_each_node(self):
        # All chain prefixes differ, so merging the large counter into the small one is quadratic.
        length = 20_000
        values, parents = [1], [None]
        chain_end = 0
        for _ in range(length - 1):
            values += [1, 1]
            parents += [chain_end, chain_end]
            chain_end = len(values) - 1
        # With only ones, target 2 counts the edges of the tree.
        root = make_tree(values, parents)
        start = time.perf_counter()
        self.assertEqual(count_turning_paths(root, 2), 2 * (length - 1))
        self.assertLess(time.perf_counter() - start, 3.0)  # the reference needs well under a second

    def test_random_against_brute_force(self):
        rng = random.Random(79)
        for _ in range(2000):
            size = rng.randint(1, 10)
            values = [rng.randint(-3, 3) for _ in range(size)]
            parents = random_shape(rng, size)
            target = rng.randint(-5, 5)
            with self.subTest(values=values, parents=parents, target=target):
                self.assertEqual(count_turning_paths(make_tree(values, parents), target),
                                 brute_turning(values, parents, target))


class AdversarialTest(unittest.TestCase):
    def test_every_small_tree(self):
        for size in range(1, 5):
            for tail in itertools.product(*(range(i) for i in range(1, size))):
                parents = [None, *tail]
                for values in itertools.product((-1, 0, 1), repeat=size):
                    root = make_tree(values, parents)
                    for target in range(-2, 3):
                        with self.subTest(values=values, parents=parents, target=target):
                            paths = brute_paths(values, parents, target)
                            self.assertEqual(count_paths(root, target), len(paths))
                            self.assertEqual(sorted(list_paths(root, target)), sorted(paths))
                            self.assertEqual(count_root_to_leaf(root, target),
                                             brute_root_to_leaf(values, parents, target))
                            self.assertEqual(count_turning_paths(root, target),
                                             brute_turning(values, parents, target))

    def test_leaf_prefix_does_not_leak_to_a_later_branch(self):
        # This is the example in follow-up 2. A counter that is never cleaned gives 6.
        self.assertEqual(count_paths(example(), 3), 5)
        # A deep branch ends with the prefixes 1 to 6, and its sibling must see none of them.
        root = make_tree([0, 1, 1, 1, 1, 1, 1, 7], [None, 0, 1, 2, 3, 4, 5, 0])
        self.assertEqual(count_paths(root, 5), 2 + 1)
        self.assertEqual(count_paths(root, 7), 2)

    def test_negative_target_and_sum_that_passes_the_target(self):
        self.assertEqual(count_paths(make_tree([-2, -3, 4, -4], [None, 0, 1, 2]), -5), 2)
        self.assertEqual(count_paths(make_tree([9, -4], [None, 0]), 5), 1)

    def test_turning_paths_between_equal_child_groups(self):
        # Four equal leaves give 6 pairs, and each pair joins two different children.
        root = make_tree([10, 1, 1, 1, 1], [None, 0, 0, 0, 0])
        self.assertEqual(count_turning_paths(root, 12), 6)
        self.assertEqual(count_turning_paths(root, 11), 4)
        self.assertEqual(count_turning_paths(root, 2), 0)


class BuildTreeTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(snapshot(build_tree(EXAMPLE_VALUES, EXAMPLE_PARENTS)), snapshot(example()))

    def test_parent_may_come_later(self):
        root = build_tree([7, 5, 6], [2, 0, None])
        self.assertEqual(snapshot(root), (6, ((7, ((5, ()),)),)))

    def test_empty(self):
        self.assertIsNone(build_tree([], []))

    def test_bad_input(self):
        bad = {
            "lengths differ": ([1, 2], [None]),
            "no root": ([1, 2], [1, 0]),
            "two roots": ([1, 2], [None, None]),
            "minus one is not None": ([1, 2], [-1, 0]),
            # Python would read index -2 as node 1 and build a tree that looks valid.
            "negative index": ([1, 2, 3], [None, 0, -2]),
            "index equal to the length": ([1, 2], [None, 2]),
            "a bool is not an index": ([1, 2, 3], [None, 0, True]),
            "a string is not an index": ([1, 2], [None, "0"]),
            "own parent": ([1, 2], [None, 1]),
            "cycle beside the root": ([1, 2, 3], [None, 2, 1]),
        }
        for name, (values, parents) in bad.items():
            with self.subTest(name), self.assertRaises(ValueError):
                build_tree(values, parents)


class DeepAndRepeatedTest(unittest.TestCase):
    def test_deep_binary_chain_on_one_side(self):
        for side in ("left", "right"):
            root = node = BinaryNode(0)
            for _ in range(DEEP - 1):
                setattr(node, side, BinaryNode(0))
                node = getattr(node, side)
            self.assertEqual(count_paths_binary(root, 0), DEEP * (DEEP + 1) // 2)

    def test_prefix_that_returns_to_zero_many_times(self):
        # Prefixes alternate 1, 0, 1, 0. Sum 0 takes an even count of nodes.
        size = 200
        values = [1, -1] * (size // 2)
        root = make_tree(values, [None] + list(range(size - 1)))
        expected = sum(size - length + 1 for length in range(2, size + 1, 2))
        self.assertEqual(path_sum(root, 0), expected)


if __name__ == "__main__":
    unittest.main()

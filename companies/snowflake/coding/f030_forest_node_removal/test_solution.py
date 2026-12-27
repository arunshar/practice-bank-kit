"""Tests for f030. Every example in question.md is ours, not the source's."""

import itertools
import random
import unittest

from solution import (
    delete_node,
    delete_node_in_place,
    delete_node_keep_ancestry,
    delete_nodes,
    delete_nodes_keep_ancestry,
    delete_subtree,
    is_valid_forest,
)

COPYING_SINGLE = (delete_node, delete_node_keep_ancestry, delete_subtree)
COPYING_BATCH = (delete_nodes, delete_nodes_keep_ancestry)


def random_forest(rng, size):
    """Build a random forest whose numbering is shuffled."""
    labels = list(range(size))
    rng.shuffle(labels)
    parent = [0] * size
    for position, label in enumerate(labels):
        if position == 0 or rng.random() < 0.25:
            parent[label] = label
        else:
            parent[label] = labels[rng.randrange(position)]
    return parent


def ancestors(parent, node):
    """Return the proper ancestors of node, nearest first."""
    chain = []
    while parent[node] != node:
        node = parent[node]
        chain.append(node)
    return chain


def brute(parent, gone, rule):
    """Slow reference: decide each survivor's parent by name, then look it up."""
    gone = set(gone)
    if rule == "subtree":
        gone = {
            i for i in range(len(parent))
            if i in gone or gone & set(ancestors(parent, i))
        }
    survivors = [i for i in range(len(parent)) if i not in gone]
    result = []
    for i in survivors:
        chain = ancestors(parent, i)
        if rule == "ancestry":
            chain = [a for a in chain if a not in gone]
        target = chain[0] if chain and chain[0] not in gone else i
        result.append(survivors.index(target))
    return result


class DeleteNodeTests(unittest.TestCase):
    def check(self, parent, node, expected):
        self.assertEqual(delete_node(parent, node), expected)
        changed = list(parent)
        self.assertIsNone(delete_node_in_place(changed, node))
        self.assertEqual(changed, expected)

    def test_example_1_middle_node(self):
        self.check([0, 0, 0, 1, 1], 1, [0, 0, 2, 3])

    def test_example_2_root_with_two_children(self):
        self.check([0, 0, 0, 1, 2], 0, [0, 1, 0, 1])

    def test_example_3_parent_number_above_deleted(self):
        self.check([3, 0, 2, 3, 0], 1, [2, 1, 2, 0])

    def test_example_4_leaf_with_several_roots(self):
        self.check([0, 1, 1, 0], 2, [0, 1, 0])

    def test_example_5_only_node(self):
        self.check([0], 0, [])

    def test_last_node(self):
        self.check([2, 2, 2], 2, [0, 1])

    def test_child_of_next_node_is_not_promoted(self):
        # Node 2 becomes node 1, the number that the deleted node had.
        self.check([0, 0, 2, 2], 1, [0, 1, 1])

    def test_deleted_node_own_parent_is_higher(self):
        self.check([2, 0, 2], 0, [0, 1])

    def test_all_roots(self):
        self.check([0, 1, 2, 3], 1, [0, 1, 2])


class VariantTests(unittest.TestCase):
    def test_keep_ancestry(self):
        self.assertEqual(delete_node_keep_ancestry([0, 0, 0, 1, 1], 1), [0, 0, 0, 0])
        self.assertEqual(delete_node_keep_ancestry([3, 0, 2, 3, 0], 0), [2, 1, 2, 2])

    def test_keep_ancestry_deleted_root(self):
        self.assertEqual(delete_node_keep_ancestry([0, 0, 0, 1, 2], 0), [0, 1, 0, 1])
        self.assertEqual(delete_node_keep_ancestry([0], 0), [])

    def test_subtree(self):
        self.assertEqual(delete_subtree([0, 0, 0, 1, 1], 1), [0, 0])
        self.assertEqual(delete_subtree([3, 0, 2, 3, 0], 0), [0, 1])
        self.assertEqual(delete_subtree([0, 0, 1], 0), [])

    def test_several_nodes(self):
        self.assertEqual(delete_nodes([0, 0, 1, 2, 3], {1, 2}), [0, 1, 1])
        self.assertEqual(
            delete_nodes_keep_ancestry([0, 0, 1, 2, 3], {1, 2}), [0, 0, 1]
        )

    def test_several_nodes_edges(self):
        parent = [0, 0, 1, 2, 3]
        for function in COPYING_BATCH:
            with self.subTest(function=function.__name__):
                unchanged = function(parent, [])
                self.assertEqual(unchanged, parent)
                self.assertIsNot(unchanged, parent)
                self.assertEqual(function(parent, range(5)), [])
                self.assertEqual(function(parent, [1, 1]), function(parent, [1]))
                self.assertEqual(function([], []), [])

    def test_ancestry_with_deleted_root_chain(self):
        self.assertEqual(delete_nodes_keep_ancestry([0, 0, 1, 1], [0, 1]), [0, 1])

    def test_inputs_are_not_changed(self):
        parent = [3, 0, 2, 3, 0]
        for function in COPYING_SINGLE:
            function(parent, 0)
        for function in COPYING_BATCH:
            function(parent, [0, 3])
        self.assertEqual(parent, [3, 0, 2, 3, 0])


class ValidationTests(unittest.TestCase):
    def test_bad_node_numbers(self):
        for bad in (-1, 3, None, True, 1.0, "1"):
            for function in COPYING_SINGLE + (delete_node_in_place,):
                with self.subTest(bad=bad, function=function.__name__):
                    parent = [0, 0, 1]
                    with self.assertRaises(ValueError):
                        function(parent, bad)
                    self.assertEqual(parent, [0, 0, 1])
            for function in COPYING_BATCH:
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([0, 0, 1], [0, bad])

    def test_empty_forest_has_no_node_to_delete(self):
        for function in COPYING_SINGLE + (delete_node_in_place,):
            with self.subTest(function=function.__name__):
                with self.assertRaises(ValueError):
                    function([], 0)

    def test_bad_parent_arrays(self):
        for bad in ([0, -1, 1], [0, 3, 1], [0, None, 1], [0, 2, 1]):
            for function in COPYING_SINGLE:
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(bad, 0)
            for function in COPYING_BATCH:
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(bad, [0])

    def test_in_place_leaves_bad_list_unchanged(self):
        for last in (-1, 4, None):
            with self.subTest(last=last):
                parent = [0, 0, 1, last]
                with self.assertRaises(ValueError):
                    delete_node_in_place(parent, 0)
                self.assertEqual(parent, [0, 0, 1, last])

    def test_is_valid_forest(self):
        for good in ([], [0], [0, 1], [1, 1], [3, 0, 2, 3, 0]):
            with self.subTest(good=good):
                self.assertIs(is_valid_forest(good), True)
        for bad in ([1], [-1], [1, 0], [0, 2, 3, 1], [1, 2, 1], [None], [False]):
            with self.subTest(bad=bad):
                self.assertIs(is_valid_forest(bad), False)


class RandomTests(unittest.TestCase):
    def test_single_deletions_against_brute_force(self):
        rng = random.Random(30)
        for _ in range(1500):
            parent = random_forest(rng, rng.randint(1, 9))
            node = rng.randrange(len(parent))
            promoted = brute(parent, [node], "promote")
            self.assertEqual(delete_node(parent, node), promoted)
            changed = list(parent)
            delete_node_in_place(changed, node)
            self.assertEqual(changed, promoted)
            self.assertEqual(
                delete_node_keep_ancestry(parent, node),
                brute(parent, [node], "ancestry"),
            )
            self.assertEqual(
                delete_subtree(parent, node), brute(parent, [node], "subtree")
            )
            self.assertTrue(is_valid_forest(promoted))

    def test_batches_against_brute_force_and_repeated_single(self):
        rng = random.Random(31)
        for _ in range(1500):
            parent = random_forest(rng, rng.randint(1, 9))
            nodes = [i for i in range(len(parent)) if rng.random() < 0.45]
            rng.shuffle(nodes)
            cases = (
                (delete_nodes, delete_node, "promote"),
                (delete_nodes_keep_ancestry, delete_node_keep_ancestry, "ancestry"),
            )
            for batch, single, rule in cases:
                expected = brute(parent, nodes, rule)
                self.assertEqual(batch(parent, nodes), expected)
                # Going from high to low keeps the smaller numbers unchanged.
                step = parent
                for node in sorted(nodes, reverse=True):
                    step = single(step, node)
                self.assertEqual(step, expected)

    def test_validity_against_brute_force(self):
        rng = random.Random(32)
        for _ in range(1500):
            size = rng.randint(1, 6)
            parent = [rng.randrange(size) for _ in range(size)]
            expected = True
            for start in range(size):
                current = start
                for _ in range(size):
                    current = parent[current]
                expected = expected and parent[current] == current
            self.assertIs(is_valid_forest(parent), expected)

    def test_deep_chain(self):
        size = 100_000
        chain = [max(0, i - 1) for i in range(size)]
        shorter = chain[:-1]
        self.assertEqual(delete_node_keep_ancestry(chain, 50_000), shorter)
        self.assertEqual(delete_subtree(chain, 1), [0])
        self.assertEqual(
            delete_nodes_keep_ancestry(chain, range(1, size - 1)), [0, 0]
        )
        promoted = delete_node(chain, 50_000)
        self.assertEqual(promoted[50_000], 50_000)
        self.assertEqual(promoted[:50_000], chain[:50_000])
        self.assertEqual(promoted[50_001:], shorter[50_001:])

class AdversarialTests(unittest.TestCase):
    def test_every_small_forest(self):
        # Every valid parent array with up to five nodes, and every node.
        for size in range(1, 6):
            for entries in itertools.product(range(size), repeat=size):
                if not is_valid_forest(entries):
                    continue
                for node in range(size):
                    promoted = brute(entries, [node], "promote")
                    self.assertEqual(delete_node(entries, node), promoted)
                    changed = list(entries)
                    delete_node_in_place(changed, node)
                    self.assertEqual(changed, promoted)
                    self.assertEqual(delete_node_keep_ancestry(entries, node),
                                     brute(entries, [node], "ancestry"))
                    self.assertEqual(delete_subtree(entries, node),
                                     brute(entries, [node], "subtree"))

    def test_deep_chain_that_points_upward(self):
        # Every parent has a higher number, and the root is the last node.
        size = 50_000
        chain = [min(i + 1, size - 1) for i in range(size)]
        self.assertTrue(is_valid_forest(chain))
        self.assertEqual(delete_node_keep_ancestry(chain, size - 1),
                         chain[:size - 2] + [size - 2])
        self.assertEqual(delete_subtree(chain, size - 2), [0])
        self.assertEqual(delete_nodes_keep_ancestry(chain, range(1, size - 1)), [1, 1])

    def test_long_deleted_chain_with_many_children(self):
        # Without stored answers this takes hundreds of millions of steps.
        half = 20_000
        parent = [max(0, i - 1) for i in range(half)] + [half - 1] * half
        self.assertEqual(delete_nodes_keep_ancestry(parent, range(1, half)),
                         [0] * (half + 1))

    def test_text_digits_are_not_numbers(self):
        for bad in ("1", "\u0661"):
            self.assertIs(is_valid_forest([0, bad]), False)
            with self.assertRaises(ValueError):
                delete_node([0, 1], bad)


if __name__ == "__main__":
    unittest.main()

import itertools
import random
import unittest

from solution import (
    EDGES,
    NODES,
    deepest_min_deletion_set,
    deepest_min_deletion_totals,
    min_deletion_set,
    min_deletions,
    parents_from_edges,
    parents_from_level_order,
    parents_from_list,
    remaining_height,
)

# Trees from the reported question.
FIRST = {1: None, 2: 1, 3: 1, 4: 2, 5: 2, 6: 3, 7: 6}
RETAINED = {1: None, 2: 1, 3: 1, 4: 3, 5: 3, 6: 5}
FORK = {1: None, 2: 1, 3: 1}
STEM = {1: None, 2: 1, 3: 2, 4: 2}


def path_to_root(parent, node):
    path = []
    while node is not None:
        path.append(node)
        node = parent[node]
    return path


def brute_height(parent, deleted):
    """Count survivors on every node-to-root path, in nodes."""
    return max(
        (sum(x not in deleted for x in path_to_root(parent, node)) for node in parent),
        default=0,
    )


def depth_sum(parent, nodes):
    return sum(len(path_to_root(parent, node)) - 1 for node in nodes)


def brute_best(parent, budget, keep_root):
    """Return (size, depth sum) of the best set by trying every subset."""
    free = [n for n in parent if not (keep_root and parent[n] is None)]
    for size in range(len(free) + 1):
        sums = [
            depth_sum(parent, subset)
            for subset in itertools.combinations(free, size)
            if brute_height(parent, set(subset)) <= budget
        ]
        if sums:
            return size, max(sums)
    raise AssertionError("no feasible subset")


def random_tree(rng, size, reach=None):
    """Random tree with shuffled labels and shuffled insertion order."""
    labels = rng.sample(range(-50, 50 + 2 * size), size)
    pairs = [(labels[0], None)]
    for i in range(1, size):
        low = 0 if reach is None else max(0, i - reach)
        pairs.append((labels[i], labels[rng.randrange(low, i)]))
    rng.shuffle(pairs)
    return dict(pairs)


class SourceExamples(unittest.TestCase):
    def test_first_example_counts_edges(self):
        self.assertEqual(remaining_height(FIRST, {2}, EDGES), 3)
        self.assertEqual(remaining_height(FIRST, {2}, NODES), 4)

    def test_retained_root_example_counts_nodes(self):
        self.assertEqual(remaining_height(RETAINED, {3}, NODES, keep_root=True), 3)

    def test_deletion_set_examples(self):
        self.assertEqual(min_deletion_set(FORK, 1, keep_root=True), {2, 3})
        self.assertEqual(min_deletion_set(STEM, 2, keep_root=True), {2})

    def test_binary_example(self):
        self.assertEqual(min_deletions(parents_from_level_order([1, 2, 3]), 1), 1)

    def test_edge_limit_zero_keeps_all_but_the_inner_nodes(self):
        # FIRST has three leaves (4, 5, 7) among seven nodes.
        self.assertEqual(min_deletions(FIRST, 0, EDGES), 4)
        self.assertEqual(min_deletions(FIRST, 0, EDGES, keep_root=True), 6)


class BaseHeight(unittest.TestCase):
    def test_empty_tree(self):
        self.assertEqual(remaining_height({}, set()), 0)
        self.assertEqual(remaining_height({}, set(), EDGES), -1)

    def test_single_node(self):
        self.assertEqual(remaining_height({5: None}, []), 1)
        self.assertEqual(remaining_height({5: None}, [], EDGES), 0)
        self.assertEqual(remaining_height({5: None}, [5]), 0)
        self.assertEqual(remaining_height({5: None}, [5], EDGES), -1)

    def test_deleted_root_leaves_a_forest(self):
        self.assertEqual(remaining_height(FIRST, {1}), 3)

    def test_consecutive_deletions_and_all_leaves(self):
        self.assertEqual(remaining_height(FIRST, {3, 6}), 3)
        self.assertEqual(remaining_height(FIRST, {4, 5, 7}), 3)
        self.assertEqual(remaining_height(FIRST, {1, 3, 6}), 2)

    def test_everything_deleted(self):
        self.assertEqual(remaining_height(FIRST, FIRST), 0)

    def test_repeated_deletion_counts_once(self):
        self.assertEqual(remaining_height(FIRST, [6, 6]), 3)

    def test_input_is_not_changed(self):
        tree, gone = dict(FIRST), {2, 6}
        remaining_height(tree, gone)
        min_deletion_set(tree, 1)
        deepest_min_deletion_set(tree, 1)
        self.assertEqual((tree, gone), (FIRST, {2, 6}))

    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            remaining_height(FIRST, {99})
        with self.assertRaises(ValueError):
            remaining_height({}, {1})
        with self.assertRaises(ValueError):
            remaining_height(FIRST, set(), "levels")
        with self.assertRaises(ValueError):
            remaining_height(FIRST, {1}, keep_root=True)


class InputForms(unittest.TestCase):
    def test_edges(self):
        pairs = [(6, 7), (1, 2), (2, 4), (1, 3), (2, 5), (3, 6)]
        self.assertEqual(parents_from_edges(pairs, 1), FIRST)
        self.assertEqual(parents_from_edges([], "a"), {"a": None})

    def test_bad_edges(self):
        for pairs in ([(1, 2), (1, 2)], [(1, 3), (2, 3), (1, 2)], [(2, 1)], [(8, 9)],
                      [(2, 3), (3, 2)]):
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                parents_from_edges(pairs, 1)

    def test_parent_list(self):
        self.assertEqual(parents_from_list([1, -1, 1]), {0: 1, 1: None, 2: 1})
        self.assertEqual(parents_from_list([]), {})

    def test_bad_parent_list(self):
        for items in ([-1, -2], [-1, 2], [-1, -1], [0], [1, 0], [-1, 2, 1]):
            with self.subTest(items=items), self.assertRaises(ValueError):
                parents_from_list(items)

    def test_level_order(self):
        self.assertEqual(
            parents_from_level_order([1, None, 2, 3, None, None, 4]),
            {1: None, 2: 1, 3: 2, 4: 3},
        )
        self.assertEqual(parents_from_level_order([]), {})
        self.assertEqual(parents_from_level_order([None]), {})
        self.assertEqual(parents_from_level_order([1, None, None, None]), {1: None})

    def test_bad_level_order(self):
        for values in ([1, 1], [None, 1], [1, None, None, 2]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                parents_from_level_order(values)

    def test_none_is_not_a_label(self):
        with self.assertRaises(ValueError):
            parents_from_edges([(1, None)], 1)
        with self.assertRaises(ValueError):
            remaining_height({1: None, None: 1}, set())

    def test_bad_parent_map(self):
        for tree in ({1: 2}, {1: None, 2: None}, {1: None, 2: 3, 3: 2}, {1: 1}):
            with self.subTest(tree=tree):
                with self.assertRaises(ValueError):
                    remaining_height(tree, set())
                with self.assertRaises(ValueError):
                    min_deletions(tree, 1)


class MinimumDeletions(unittest.TestCase):
    ALL = (min_deletions, min_deletion_set, deepest_min_deletion_set,
           deepest_min_deletion_totals)

    def test_limit_at_the_original_height(self):
        self.assertEqual(min_deletions(FIRST, 4), 0)
        self.assertEqual(min_deletions(FIRST, 3), 1)
        self.assertEqual(min_deletions(FIRST, 3, EDGES), 0)
        self.assertEqual(min_deletions(FIRST, 2, EDGES), 1)
        self.assertEqual(deepest_min_deletion_set(FIRST, 10**9), set())
        self.assertEqual(deepest_min_deletion_totals(FIRST, 10**9), (0, 0))

    def test_limit_zero_in_nodes_deletes_everything(self):
        self.assertEqual(min_deletion_set(FIRST, 0), set(FIRST))
        self.assertEqual(deepest_min_deletion_set(FIRST, 0), set(FIRST))
        self.assertEqual(deepest_min_deletion_totals(FIRST, 0), (7, 11))

    def test_kept_root_alone(self):
        self.assertEqual(min_deletion_set({5: None}, 1, keep_root=True), set())
        self.assertEqual(deepest_min_deletion_set({5: None}, 1, keep_root=True), set())
        self.assertEqual(min_deletion_set({5: None}, 0, EDGES, keep_root=True), set())

    def test_empty_tree(self):
        for keep_root in (False, True):
            self.assertEqual(min_deletion_set({}, 0, keep_root=keep_root), set())
            self.assertEqual(deepest_min_deletion_set({}, 0, keep_root=keep_root), set())
            self.assertEqual(
                deepest_min_deletion_totals({}, 0, keep_root=keep_root), (0, 0))

    def test_limits_that_cannot_be_met(self):
        for function in self.ALL:
            with self.subTest(function=function.__name__):
                with self.assertRaises(ValueError):
                    function(FIRST, 0, keep_root=True)
                for bad in (-1, 1.5, True):
                    with self.assertRaises(ValueError):
                        function(FIRST, bad)
                with self.assertRaises(ValueError):
                    function(FIRST, -1, EDGES)
                with self.assertRaises(ValueError):
                    function(FIRST, 1, "levels")

    def test_labels_that_are_falsy_or_not_ascii(self):
        tree = {0: None, -1: 0, "": -1, "\u0663": "", (): 0}
        self.assertEqual(remaining_height(tree, {0, ""}), 2)
        self.assertEqual(min_deletion_set(tree, 3), {0})
        self.assertEqual(min_deletion_set(tree, 3, keep_root=True), {-1})
        self.assertEqual(deepest_min_deletion_set(tree, 3, keep_root=True), {"\u0663"})

    def test_size_beats_depth_on_a_broom(self):
        # A handle 0-1-2-3 ends in five leaves. One handle node beats five deep leaves.
        broom = {0: None, 1: 0, 2: 1, 3: 2, **{leaf: 3 for leaf in range(4, 9)}}
        self.assertEqual(deepest_min_deletion_set(broom, 4), {3})
        self.assertEqual(deepest_min_deletion_totals(broom, 4), (1, 3))
        self.assertEqual(deepest_min_deletion_set(broom, 1), {0, 1, 2, 3})
        self.assertEqual(deepest_min_deletion_totals(broom, 2, keep_root=True), (3, 6))

    def test_depth_preference(self):
        chain = {"a": None, "b": "a", "c": "b", "d": "c"}
        self.assertEqual(deepest_min_deletion_set(chain, 2), {"c", "d"})
        self.assertEqual(deepest_min_deletion_totals(chain, 2), (2, 5))
        # Size comes first: {3, 4} is deeper than {2}, but it is larger.
        self.assertEqual(deepest_min_deletion_set(STEM, 2, keep_root=True), {2})

    def check(self, tree, budget, keep_root):
        size, depths = brute_best(tree, budget, keep_root)
        plain = min_deletion_set(tree, budget, keep_root=keep_root)
        deep = deepest_min_deletion_set(tree, budget, keep_root=keep_root)
        root = next(n for n in tree if tree[n] is None)
        for answer in (plain, deep):
            self.assertEqual(len(answer), size)
            self.assertLessEqual(brute_height(tree, answer), budget)
            self.assertFalse(keep_root and root in answer)
        self.assertEqual(depth_sum(tree, deep), depths)
        self.assertEqual(min_deletions(tree, budget, keep_root=keep_root), size)
        self.assertEqual(
            deepest_min_deletion_totals(tree, budget, keep_root=keep_root), (size, depths))
        if budget >= 1:
            self.assertEqual(
                min_deletions(tree, budget - 1, EDGES, keep_root=keep_root), size)
            self.assertEqual(
                deepest_min_deletion_set(tree, budget - 1, EDGES, keep_root=keep_root), deep)

    def test_every_small_tree_against_brute_force(self):
        for size in range(1, 6):
            for uppers in itertools.product(*(range(i) for i in range(1, size))):
                tree = {0: None, **{i + 1: up for i, up in enumerate(uppers)}}
                for budget in range(size + 2):
                    for keep_root in (False, True):
                        if budget or not keep_root:
                            self.check(tree, budget, keep_root)


class Randomized(unittest.TestCase):
    check = MinimumDeletions.check

    def test_height_against_brute_force(self):
        rng = random.Random(1)
        for _ in range(400):
            tree = random_tree(rng, rng.randint(1, 14), rng.choice([None, 1, 2, 3]))
            gone = {n for n in tree if rng.random() < 0.4}
            expected = brute_height(tree, gone)
            self.assertEqual(remaining_height(tree, gone), expected)
            self.assertEqual(remaining_height(tree, gone, EDGES), expected - 1)

    def test_deletions_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(150):
            tree = random_tree(rng, rng.randint(6, 9), rng.choice([None, 2, 3]))
            keep_root = rng.random() < 0.5
            self.check(tree, rng.randint(1, 4), keep_root)

    def test_set_and_totals_agree_on_larger_trees(self):
        rng = random.Random(3)
        for _ in range(60):
            tree = random_tree(rng, rng.randint(50, 200), rng.choice([None, 2, 5, 20]))
            keep_root = rng.random() < 0.5
            limit = rng.randint(1, 12)
            deep = deepest_min_deletion_set(tree, limit, keep_root=keep_root)
            self.assertLessEqual(brute_height(tree, deep), limit)
            self.assertEqual(len(deep), min_deletions(tree, limit, keep_root=keep_root))
            self.assertEqual(
                deepest_min_deletion_totals(tree, limit, keep_root=keep_root),
                (len(deep), depth_sum(tree, deep)))


class DeepTrees(unittest.TestCase):
    def test_long_chain(self):
        size = 50_000
        chain = parents_from_list([-1] + list(range(size - 1)))
        self.assertEqual(remaining_height(chain, range(0, size, 2)), size // 2)
        self.assertEqual(min_deletions(chain, 10), size - 10)
        self.assertEqual(
            deepest_min_deletion_set(chain, 3, keep_root=True), set(range(3, size)))
        half = size // 2
        self.assertEqual(
            deepest_min_deletion_totals(chain, half), (half, sum(range(half, size))))


if __name__ == "__main__":
    unittest.main()

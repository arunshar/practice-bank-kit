import random
import unittest

from solution import (
    DELETED,
    compact_forest,
    compact_in_place,
    compact_survivors,
    compact_with_payload,
    delete_subtree,
    mark_subtree,
    mark_subtree_ordered,
    mark_subtrees,
)

EXAMPLE = [0, 0, 0, 2, 4, 4]


def brute_mark(parent, targets):
    """Walk from every node to its root and look for a target."""
    out = []
    for i, p in enumerate(parent):
        if p == -1:
            out.append(-1)
            continue
        node, hit = i, i in targets
        while parent[node] != node:
            node = parent[node]
            hit = hit or node in targets
        out.append(-1 if hit else p)
    return out


def brute_compact(marked):
    """Count the live slots before each parent."""
    out = []
    for p in marked:
        if p != -1:
            out.append(sum(1 for q in marked[:p] if q != -1))
    return out + [-1] * (len(marked) - len(out))


def random_forest(rng, n, ordered):
    """Build a forest. The labels are shuffled unless ordered is True."""
    labels = list(range(n))
    if not ordered:
        rng.shuffle(labels)
    parent = [0] * n
    for k in range(n):
        up = k if k == 0 or rng.random() < 0.25 else rng.randrange(k)
        parent[labels[k]] = labels[up]
    return parent


class SourceExample(unittest.TestCase):
    def test_deleted_constant(self):
        self.assertEqual(DELETED, -1)

    def test_part_one(self):
        self.assertEqual(mark_subtree(EXAMPLE, 2), [0, 0, -1, -1, 4, 4])

    def test_part_two_same_length(self):
        self.assertEqual(compact_forest([0, 0, -1, -1, 4, 4]), [0, 0, 2, 2, -1, -1])

    def test_part_two_survivors_only(self):
        self.assertEqual(compact_survivors([0, 0, -1, -1, 4, 4]), [0, 0, 2, 2])

    def test_both_parts(self):
        self.assertEqual(delete_subtree(EXAMPLE, 2), [0, 0, 2, 2, -1, -1])


class Marking(unittest.TestCase):
    def test_leaf(self):
        self.assertEqual(mark_subtree(EXAMPLE, 3), [0, 0, 0, -1, 4, 4])

    def test_first_index_root_with_descendants(self):
        self.assertEqual(mark_subtree(EXAMPLE, 0), [-1, -1, -1, -1, 4, 4])

    def test_last_index(self):
        self.assertEqual(mark_subtree(EXAMPLE, 5), [0, 0, 0, 2, 4, -1])

    def test_every_node(self):
        self.assertEqual(mark_subtree([1, 1, 1], 1), [-1, -1, -1])

    def test_single_node(self):
        self.assertEqual(mark_subtree([0], 0), [-1])

    def test_children_before_parents(self):
        # 3 is the root, 1 is its child, and 0 and 2 are children of 1.
        self.assertEqual(mark_subtree([1, 3, 1, 3], 1), [-1, -1, -1, 3])

    def test_input_is_not_changed(self):
        data = list(EXAMPLE)
        mark_subtree(data, 2)
        mark_subtrees(data, [2, 4])
        mark_subtree_ordered(data, 2)
        delete_subtree(data, 2)
        self.assertEqual(data, EXAMPLE)

    def test_second_deletion_keeps_old_marks(self):
        self.assertEqual(mark_subtree([0, 0, -1, -1, 4, 4], 4), [0, 0, -1, -1, -1, -1])

    def test_deep_chain(self):
        n = 50_000
        chain = [max(i - 1, 0) for i in range(n)]
        self.assertEqual(mark_subtree(chain, 1), [0] + [-1] * (n - 1))
        reverse = [min(i + 1, n - 1) for i in range(n)]
        self.assertEqual(delete_subtree(reverse, n - 2), [0] + [-1] * (n - 1))

    def test_bad_targets(self):
        for mark in (mark_subtree, mark_subtree_ordered, delete_subtree):
            for target in (-1, -6, 6, 1.0, True, None):
                with self.subTest(mark=mark.__name__, target=target):
                    with self.assertRaises(ValueError):
                        mark(EXAMPLE, target)
            with self.assertRaises(ValueError):
                mark([], 0)
            with self.assertRaises(ValueError):
                mark([0, -1], 1)  # already deleted

    def test_bad_forests(self):
        bad = {
            "below -1": [0, -2],
            "equal to n": [0, 2],
            "deleted parent": [0, -1, 1],
            "bool": [0, False],
            "float": [0, 0.0],
        }
        for name, forest in bad.items():
            for call in (
                lambda f: mark_subtree(f, 0),
                lambda f: mark_subtree_ordered(f, 0),
                compact_forest,
                compact_survivors,
                compact_in_place,
            ):
                with self.subTest(name=name):
                    copy = list(forest)
                    with self.assertRaises(ValueError):
                        call(copy)
                    self.assertEqual(copy, forest)

    def test_cycles(self):
        for forest in ([0, 2, 1], [0, 2, 3, 1], [0, 2, 1, 1]):
            for call in (
                lambda f: mark_subtree(f, 0),
                lambda f: mark_subtree(f, 1),
                lambda f: mark_subtree_ordered(f, 0),
                compact_forest,
                compact_survivors,
            ):
                with self.subTest(forest=forest):
                    with self.assertRaises(ValueError):
                        call(forest)


class ManyTargets(unittest.TestCase):
    def test_none(self):
        result = mark_subtrees(EXAMPLE, [])
        self.assertEqual(result, EXAMPLE)
        self.assertIsNot(result, EXAMPLE)

    def test_nested_and_repeated(self):
        for targets in ([2, 3], [3, 2], [2, 2, 3]):
            self.assertEqual(mark_subtrees(EXAMPLE, targets), [0, 0, -1, -1, 4, 4])

    def test_two_trees(self):
        self.assertEqual(mark_subtrees(EXAMPLE, [1, 4]), [0, -1, 0, 2, -1, -1])

    def test_one_bad_target(self):
        with self.assertRaises(ValueError):
            mark_subtrees(EXAMPLE, [2, -1])


class Ordered(unittest.TestCase):
    def test_example(self):
        self.assertEqual(mark_subtree_ordered(EXAMPLE, 2), [0, 0, -1, -1, 4, 4])

    def test_order_violation(self):
        with self.assertRaises(ValueError):
            mark_subtree_ordered([1, 1], 1)


class Compaction(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(compact_forest([]), [])
        self.assertEqual(compact_survivors([]), [])
        data = []
        self.assertEqual(compact_in_place(data), 0)
        self.assertEqual(data, [])

    def test_nothing_deleted(self):
        self.assertEqual(compact_forest(EXAMPLE), EXAMPLE)

    def test_everything_deleted(self):
        self.assertEqual(compact_forest([-1, -1]), [-1, -1])
        self.assertEqual(compact_survivors([-1, -1]), [])

    def test_leaf_deleted(self):
        self.assertEqual(delete_subtree(EXAMPLE, 3), [0, 0, 0, 3, 3, -1])

    def test_whole_first_tree_deleted(self):
        self.assertEqual(delete_subtree(EXAMPLE, 0), [0, 0, -1, -1, -1, -1])

    def test_parent_after_child(self):
        # Survivors 1, 2 and 4 move to 0, 1 and 2, and 4 is the root.
        self.assertEqual(compact_forest([-1, 4, 1, -1, 4]), [2, 0, 2, -1, -1])

    def test_payload(self):
        self.assertEqual(
            compact_with_payload([0, 0, -1, -1, 4, 4], list("abcdef")),
            ([0, 0, 2, 2, -1, -1], ["a", "b", "e", "f", None, None]),
        )
        with self.assertRaises(ValueError):
            compact_with_payload([0, 0], ["a"])

    def test_in_place(self):
        data = [-1, 4, 1, -1, 4]
        self.assertEqual(compact_in_place(data), 3)
        self.assertEqual(data, [2, 0, 2, -1, -1])


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(7)
        for trial in range(2500):
            n = rng.randint(1, 14)
            ordered = trial % 2 == 0
            parent = random_forest(rng, n, ordered)
            target = rng.randrange(n)
            marked = brute_mark(parent, {target})
            expected = brute_compact(marked)
            self.assertEqual(mark_subtree(parent, target), marked)
            if ordered:
                self.assertEqual(mark_subtree_ordered(parent, target), marked)
            self.assertEqual(compact_forest(marked), expected)
            self.assertEqual(delete_subtree(parent, target), expected)

            data = list(marked)
            alive = sum(p != -1 for p in marked)
            self.assertEqual(compact_in_place(data), alive)
            self.assertEqual(data, expected)

            # Pointers stay in the live prefix, and roots point to themselves.
            survivors = compact_survivors(marked)
            self.assertEqual(survivors, expected[:alive])
            old = [i for i, p in enumerate(marked) if p != -1]
            for new, p in enumerate(survivors):
                self.assertTrue(0 <= p < alive)
                self.assertEqual(old[p], parent[old[new]])
                self.assertEqual(p == new, parent[old[new]] == old[new])

            targets = [rng.randrange(n) for _ in range(rng.randint(0, 3))]
            self.assertEqual(mark_subtrees(parent, targets), brute_mark(parent, set(targets)))

            # A second deletion works on an array that already has -1 slots.
            if old:
                again = rng.choice(old)
                self.assertEqual(mark_subtree(marked, again), brute_mark(marked, {again}))


class Adversarial(unittest.TestCase):
    def test_all_roots(self):
        n = 6
        for target in range(n):
            expected = list(range(n - 1)) + [-1]
            self.assertEqual(delete_subtree(list(range(n)), target), expected)

    def test_last_index_is_the_root_of_everything(self):
        # The largest parent index and the largest new index meet in one slot.
        data = [-1, 4, 4, 4, 4]
        self.assertEqual(compact_forest(data), [3, 3, 3, 3, -1])
        self.assertEqual(compact_in_place(data), 4)
        self.assertEqual(data, [3, 3, 3, 3, -1])

    def test_deep_chain_compaction(self):
        # The parent of every node comes right after it, and slot 0 is empty.
        n = 50_000
        marked = [-1] + [min(i + 1, n - 1) for i in range(1, n)]
        expected = [min(i + 1, n - 2) for i in range(n - 1)] + [-1]
        self.assertEqual(compact_forest(marked), expected)
        self.assertEqual(compact_in_place(marked), n - 1)
        self.assertEqual(marked, expected)

    def test_repeated_deletion_with_compaction_between(self):
        parent = delete_subtree(EXAMPLE, 2)
        self.assertEqual(parent, [0, 0, 2, 2, -1, -1])
        parent = delete_subtree(parent, 0)
        self.assertEqual(parent, [0, 0, -1, -1, -1, -1])
        self.assertEqual(delete_subtree(parent, 0), [-1] * 6)


if __name__ == "__main__":
    unittest.main()

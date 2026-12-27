"""Tests for g055. Run: practicebank test g055 --target solution"""

import random
import unittest

from solution import (
    BinaryLifting,
    LCAIndex,
    build_parent,
    find_root,
    lowest_common_manager,
    lowest_common_manager_from_parents,
    parse_input,
    solve,
)

# Example tree used across the bank entry (employee IDs 0..8):
#
#               0
#             /   \
#            1     2
#           / \   / \
#          3   4 5   6
#             / \
#            7   8
LEFT = [1, 3, 5, -1, 7, -1, -1, -1, -1]
RIGHT = [2, 4, 6, -1, 8, -1, -1, -1, -1]

EXAMPLE_INPUT = """9
1 2
3 4
5 6
-1 -1
7 8
-1 -1
-1 -1
-1 -1
-1 -1
3
3 7 8
"""


def brute_lca(parent, targets):
    """Ancestor-path intersection: deepest node common to every root path."""
    def path(v):
        out = []
        while v != -1:
            out.append(v)
            v = parent[v]
        return out[::-1]  # root first

    paths = [path(t) for t in targets]
    ans = paths[0][0]
    for i in range(min(len(p) for p in paths)):
        if all(p[i] == paths[0][i] for p in paths):
            ans = paths[0][i]
        else:
            break
    return ans


def random_binary_tree(rng, k):
    """Random binary tree on labels 0..k-1 with a shuffled labelling."""
    labels = list(range(k))
    rng.shuffle(labels)
    left = [-1] * k
    right = [-1] * k
    open_slots = [(labels[0], 0), (labels[0], 1)]
    for lab in labels[1:]:
        idx = rng.randrange(len(open_slots))
        node, side = open_slots[idx]
        open_slots[idx] = open_slots[-1]
        open_slots.pop()
        if side == 0:
            left[node] = lab
        else:
            right[node] = lab
        open_slots.append((lab, 0))
        open_slots.append((lab, 1))
    return left, right


def all_methods(left, right, targets):
    parent = build_parent(left, right)
    return [
        lowest_common_manager(left, right, targets),
        LCAIndex(left, right).lca_set(targets),
        BinaryLifting(parent).lca_set(targets),
        lowest_common_manager_from_parents(parent, targets),
    ]


class TestExamples(unittest.TestCase):
    def check(self, targets, expected):
        self.assertEqual(all_methods(LEFT, RIGHT, targets), [expected] * 4)

    def test_parse_and_solve(self):
        left, right, targets = parse_input(EXAMPLE_INPUT)
        self.assertEqual((left, right, targets), (LEFT, RIGHT, [3, 7, 8]))
        self.assertEqual(solve(EXAMPLE_INPUT), "1")

    def test_siblings(self):
        self.check([7, 8], 4)

    def test_across_root(self):
        self.check([7, 5], 0)
        self.check([3, 8, 6], 0)

    def test_target_is_manager_of_others(self):
        self.check([4, 7, 8], 4)
        self.check([1, 8], 1)
        self.check([0, 6], 0)

    def test_single_target(self):
        self.check([7], 7)
        self.check([0], 0)

    def test_duplicates(self):
        self.check([7, 7, 8, 8], 4)
        self.check([5, 5], 5)

    def test_all_employees(self):
        self.check(list(range(9)), 0)

    def test_find_root_with_nonzero_root(self):
        # Root is 2: 2 -> (0, 1)
        left, right = [-1, -1, 0], [-1, -1, 1]
        self.assertEqual(find_root(left, right), 2)
        self.assertEqual(all_methods(left, right, [0, 1]), [2] * 4)


class TestEdges(unittest.TestCase):
    def test_single_node_tree(self):
        self.assertEqual(all_methods([-1], [-1], [0]), [0] * 4)

    def test_empty_targets_raise(self):
        with self.assertRaises(ValueError):
            lowest_common_manager(LEFT, RIGHT, [])
        with self.assertRaises(ValueError):
            LCAIndex(LEFT, RIGHT).lca_set([])
        with self.assertRaises(ValueError):
            BinaryLifting(build_parent(LEFT, RIGHT)).lca_set([])
        with self.assertRaises(ValueError):
            lowest_common_manager_from_parents(build_parent(LEFT, RIGHT), [])

    def test_kth_ancestor(self):
        bl = BinaryLifting(build_parent(LEFT, RIGHT))
        self.assertEqual(bl.kth_ancestor(7, 1), 4)
        self.assertEqual(bl.kth_ancestor(7, 2), 1)
        self.assertEqual(bl.kth_ancestor(7, 3), 0)
        self.assertEqual(bl.kth_ancestor(7, 99), 0)

    def test_deep_chain_max_size(self):
        # K = 2 * 10^5 left-leaning chain: recursion would overflow.
        k = 200_000
        left = list(range(1, k)) + [-1]
        right = [-1] * k
        self.assertEqual(lowest_common_manager(left, right, [k - 1, k // 2]), k // 2)
        self.assertEqual(lowest_common_manager(left, right, [k - 1]), k - 1)
        parent = build_parent(left, right)
        self.assertEqual(
            lowest_common_manager_from_parents(parent, [k - 1, 1234, 99_999]), 1234
        )

    def test_deep_chain_indexes(self):
        k = 30_000
        left = list(range(1, k)) + [-1]
        right = [-1] * k
        idx = LCAIndex(left, right)
        self.assertEqual(idx.lca(k - 1, 5), 5)
        self.assertEqual(idx.lca_set([k - 1, k - 2, 777]), 777)
        bl = BinaryLifting(build_parent(left, right))
        self.assertEqual(bl.lca(k - 1, 5), 5)

    def test_n_ary_parent_variant(self):
        # Root 0 with three reports; 3 has reports 4 and 5.
        parent = [-1, 0, 0, 0, 3, 3]
        self.assertEqual(lowest_common_manager_from_parents(parent, [4, 5]), 3)
        self.assertEqual(lowest_common_manager_from_parents(parent, [1, 2, 5]), 0)
        self.assertEqual(lowest_common_manager_from_parents(parent, [3, 5]), 3)
        bl = BinaryLifting(parent)
        self.assertEqual(bl.lca_set([4, 5]), 3)
        self.assertEqual(bl.lca_set([1, 4]), 0)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(55)
        for _ in range(300):
            k = rng.randint(1, 60)
            left, right = random_binary_tree(rng, k)
            parent = build_parent(left, right)
            idx = LCAIndex(left, right)
            bl = BinaryLifting(parent)
            for _ in range(5):
                m = rng.randint(1, k)
                targets = [rng.randrange(k) for _ in range(m)]
                want = brute_lca(parent, targets)
                self.assertEqual(lowest_common_manager(left, right, targets), want)
                self.assertEqual(idx.lca_set(targets), want)
                self.assertEqual(bl.lca_set(targets), want)
                self.assertEqual(
                    lowest_common_manager_from_parents(parent, targets), want
                )
                u, v = rng.randrange(k), rng.randrange(k)
                self.assertEqual(idx.lca(u, v), brute_lca(parent, [u, v]))

    def test_random_n_ary(self):
        rng = random.Random(7)
        for _ in range(200):
            k = rng.randint(1, 50)
            parent = [-1] + [rng.randrange(i) for i in range(1, k)]
            for _ in range(5):
                targets = [rng.randrange(k) for _ in range(rng.randint(1, k))]
                want = brute_lca(parent, targets)
                self.assertEqual(
                    lowest_common_manager_from_parents(parent, targets), want
                )
                self.assertEqual(BinaryLifting(parent).lca_set(targets), want)


class TestAdversarialReview(unittest.TestCase):
    def test_binary_lifting_early_exit_at_root(self):
        bl = BinaryLifting(build_parent(LEFT, RIGHT))
        # After 3 and 5 the running answer is the root; later targets cannot change it.
        self.assertEqual(bl.lca_set([3, 5, 7, 8, 6]), 0)
        self.assertEqual(bl.lca_set([0, 8]), 0)

    def test_right_chain_with_nonzero_root(self):
        # Right-leaning chain whose root is the last label: k-1 -> k-2 -> ... -> 0.
        k = 5000
        left = [-1] * k
        right = [-1] + list(range(0, k - 1))
        self.assertEqual(find_root(left, right), k - 1)
        self.assertEqual(all_methods(left, right, [0, 10, 4000]), [4000] * 4)
        self.assertEqual(all_methods(left, right, [3]), [3] * 4)

    def test_large_balanced_tree_all_leaves(self):
        # Complete binary tree with 2^17 - 1 nodes, heap layout.
        k = (1 << 17) - 1
        left = [2 * i + 1 if 2 * i + 1 < k else -1 for i in range(k)]
        right = [2 * i + 2 if 2 * i + 2 < k else -1 for i in range(k)]
        leaves_left_half = list(range(k // 2, k // 2 + (k + 1) // 4))
        self.assertEqual(lowest_common_manager(left, right, leaves_left_half), 1)
        idx = LCAIndex(left, right)
        self.assertEqual(idx.lca_set(leaves_left_half), 1)
        self.assertEqual(idx.lca(k - 1, k - 2), (k - 2 - 1) // 2)

    def test_differential_kth_ancestor_large_steps(self):
        # Found by the seeded differential test: employee 1 sits one level below root 0, so 4 levels up is the root, 0.
        self.assertEqual(BinaryLifting([-1, 0]).kth_ancestor(1, 4), 0)

    def test_differential_single_missing_target(self):
        # Found by the seeded differential test: the tree has only employee 0, so target 1 is missing and question.md says ValueError.
        with self.assertRaises(ValueError):
            lowest_common_manager([-1], [-1], [1])

    def test_lca_set_on_a_deep_chain(self):
        # On a 7-node chain the jump table's top level does not reach the root from node 6, so the set answer must still be 0.
        self.assertEqual(BinaryLifting([-1, 0, 1, 2, 3, 4, 5]).lca_set([6, 2, 0]), 0)
        self.assertEqual(BinaryLifting([-1, 0, 1, 2, 3, 4, 5]).kth_ancestor(6, 100), 0)


if __name__ == "__main__":
    unittest.main()

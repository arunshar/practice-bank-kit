"""Tests for u117. Every tree is built by helpers inside this file."""
import random
import unittest

from solution import (NaryNode, ParentNode, TreeNode, lca_nary, lca_or_none,
                      lca_search_tree, lca_with_parents, lowest_common_ancestor,
                      lowest_common_ancestor_shallow)

SOURCE = [3, 5, 1, 6, 2, 0, 8, None, None, 7, 4]
SOURCE_ANSWERS = [(5, 1, 3), (5, 4, 5), (7, 4, 2), (6, 7, 5), (7, 8, 3), (3, 0, 3), (0, 0, 0)]
SEARCH_TREE = [10, 4, 15, 2, 7, None, 20, None, None, 6, 9]
SEARCH_TREE_ANSWERS = [(6, 9, 7), (2, 9, 4), (7, 9, 7), (6, 20, 10), (4, 4, 4)]


def tree_from_levels(values):
    """Return (root, {value: node}) for a level-order list of distinct values."""
    root = TreeNode(values[0])
    nodes, queue, i = {values[0]: root}, [root], 1
    for parent in queue:
        for side in ("left", "right"):
            if i < len(values):
                if values[i] is not None:
                    child = TreeNode(values[i])
                    setattr(parent, side, child)
                    nodes[values[i]] = child
                    queue.append(child)
                i += 1
    return root, nodes


def nary_from_parents(parents):
    """Return nodes 0..n-1, where parents[i] < i is the parent of node i."""
    nodes = [NaryNode(i) for i in range(len(parents))]
    for i, parent in enumerate(parents):
        if parent is not None:
            nodes[parent].children.append(nodes[i])
    return nodes


def random_binary(rng, size):
    """Return (nodes, parents). Values repeat, and node 0 is the root."""
    nodes = [TreeNode(rng.randint(-3, 3)) for _ in range(size)]
    parents = [None] * size
    free = [(0, "left"), (0, "right")]
    for i in range(1, size):
        parent, side = free.pop(rng.randrange(len(free)))
        setattr(nodes[parent], side, nodes[i])
        parents[i] = parent
        free += [(i, "left"), (i, "right")]
    return nodes, parents


def random_search_tree(rng, size):
    """Return (nodes, parents) for distinct values inserted in random order."""
    nodes = [TreeNode(v) for v in rng.sample(range(-50, 50), size)]
    parents = [None] * size
    for i in range(1, size):
        at = 0
        while True:
            side = "left" if nodes[i].val < nodes[at].val else "right"
            child = getattr(nodes[at], side)
            if child is None:
                setattr(nodes[at], side, nodes[i])
                parents[i] = at
                break
            at = nodes.index(child)
    return nodes, parents


def brute_lca(parents, i, j):
    """List the ancestors of i, then climb from j to the first shared one."""
    ancestors = set()
    while i is not None:
        ancestors.add(i)
        i = parents[i]
    while j not in ancestors:
        j = parents[j]
    return j


class BinaryTreeTests(unittest.TestCase):
    def test_source_tree(self):
        root, nodes = tree_from_levels(SOURCE)
        for solve in (lowest_common_ancestor, lca_or_none,
                      lowest_common_ancestor_shallow):
            for p, q, want in SOURCE_ANSWERS:
                with self.subTest(solve=solve.__name__, p=p, q=q):
                    self.assertIs(solve(root, nodes[p], nodes[q]), nodes[want])
                    self.assertIs(solve(root, nodes[q], nodes[p]), nodes[want])

    def test_search_tree_examples(self):
        root, nodes = tree_from_levels(SEARCH_TREE)
        for solve in (lowest_common_ancestor, lca_or_none, lca_search_tree,
                      lowest_common_ancestor_shallow):
            for p, q, want in SEARCH_TREE_ANSWERS:
                with self.subTest(solve=solve.__name__, p=p, q=q):
                    self.assertIs(solve(root, nodes[p], nodes[q]), nodes[want])
                    self.assertIs(solve(root, nodes[q], nodes[p]), nodes[want])

    def test_single_node(self):
        node = TreeNode(0)
        for solve in (lowest_common_ancestor, lca_or_none, lca_search_tree,
                      lowest_common_ancestor_shallow):
            self.assertIs(solve(node, node, node), node)

    def test_repeated_values_use_identity(self):
        left, right = TreeNode(1), TreeNode(1)
        root = TreeNode(1, left, right)
        self.assertIs(lowest_common_ancestor(root, left, right), root)
        self.assertIs(lowest_common_ancestor(root, right, right), right)
        self.assertIsNone(lca_or_none(root, left, TreeNode(1)))

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(400):
            nodes, parents = random_binary(rng, rng.randint(1, 14))
            i, j = rng.randrange(len(nodes)), rng.randrange(len(nodes))
            want = nodes[brute_lca(parents, i, j)]
            for solve in (lowest_common_ancestor, lca_or_none,
                          lowest_common_ancestor_shallow):
                self.assertIs(solve(nodes[0], nodes[i], nodes[j]), want)

    def test_only_identity_counts(self):
        class Awkward(TreeNode):
            """A node that is falsy and that equals every other object."""

            def __bool__(self):
                return False

            def __eq__(self, other):
                return True

            __hash__ = object.__hash__

        low = Awkward(0)
        left, right = Awkward(0, None, low), Awkward(0)
        root = Awkward(0, left, right)
        for solve in (lowest_common_ancestor, lca_or_none,
                      lowest_common_ancestor_shallow):
            self.assertIs(solve(root, low, right), root)
            self.assertIs(solve(root, low, left), left)
        self.assertIsNone(lca_or_none(root, low, Awkward(0)))

    def test_tree_is_not_changed(self):
        root, nodes = tree_from_levels(SEARCH_TREE)
        before = [(n.val, n.left, n.right) for n in nodes.values()]
        lowest_common_ancestor(root, nodes[6], nodes[20])
        self.assertEqual(before, [(n.val, n.left, n.right) for n in nodes.values()])

    def test_shallow_version_supports_500_levels(self):
        nodes = [TreeNode(i) for i in range(500)]
        for a, b in zip(nodes, nodes[1:]):
            a.left = b
        self.assertIs(
            lowest_common_ancestor_shallow(nodes[0], nodes[499], nodes[300]),
            nodes[300])


class MissingTargetTests(unittest.TestCase):
    def test_one_or_both_missing(self):
        root, nodes = tree_from_levels(SEARCH_TREE)
        stranger, other = TreeNode(99), TreeNode(98)
        for p, q in ((nodes[7], stranger), (stranger, nodes[7]),
                     (nodes[10], stranger), (stranger, other),
                     (stranger, stranger)):
            self.assertIsNone(lca_or_none(root, p, q))
            with self.assertRaises(ValueError):
                lowest_common_ancestor(root, p, q)

    def test_empty_tree(self):
        node = TreeNode(1)
        self.assertIsNone(lca_or_none(None, node, node))
        self.assertIsNone(lca_nary(None, NaryNode(1), NaryNode(2)))
        for solve in (lowest_common_ancestor, lca_search_tree):
            with self.assertRaises(ValueError):
                solve(None, node, node)

    def test_target_outside_the_given_subtree(self):
        _, nodes = tree_from_levels(SEARCH_TREE)
        self.assertIsNone(lca_or_none(nodes[4], nodes[6], nodes[20]))

    def test_none_target_is_rejected(self):
        node = TreeNode(1)
        for solve in (lowest_common_ancestor, lca_or_none, lca_search_tree,
                      lowest_common_ancestor_shallow):
            for p, q in ((node, None), (None, node), (None, None)):
                with self.assertRaises(ValueError):
                    solve(node, p, q)
        nary, linked = NaryNode(1), ParentNode(1)
        for p, q in ((nary, None), (None, nary)):
            with self.assertRaises(ValueError):
                lca_nary(nary, p, q)
        for p, q in ((linked, None), (None, linked), (None, None)):
            with self.assertRaises(ValueError):
                lca_with_parents(p, q)


class SearchTreeTests(unittest.TestCase):
    def test_random_against_brute_force(self):
        rng = random.Random(235)
        for _ in range(400):
            nodes, parents = random_search_tree(rng, rng.randint(1, 14))
            i, j = rng.randrange(len(nodes)), rng.randrange(len(nodes))
            self.assertIs(lca_search_tree(nodes[0], nodes[i], nodes[j]),
                          nodes[brute_lca(parents, i, j)])

    def test_missing_target_is_rejected(self):
        root, nodes = tree_from_levels(SEARCH_TREE)
        # 5 has no node, 7 has a different node, and 99 is past the maximum.
        for value in (5, 7, 99):
            stranger = TreeNode(value)
            for p, q in ((nodes[2], stranger), (stranger, nodes[2]),
                         (stranger, stranger)):
                with self.assertRaises(ValueError):
                    lca_search_tree(root, p, q)

    def test_missing_target_below_the_other_target_is_rejected(self):
        root, nodes = tree_from_levels(SEARCH_TREE)
        for present, value in ((7, 5), (4, 5), (10, 99)):
            stranger = TreeNode(value)
            for p, q in ((nodes[present], stranger), (stranger, nodes[present])):
                with self.subTest(present=present, missing=value):
                    with self.assertRaises(ValueError):
                        lca_search_tree(root, p, q)


    def test_node_with_the_value_of_a_target_is_not_the_target(self):
        # The twin has the value of a present node, but it is not in the tree.
        root, nodes = tree_from_levels(SEARCH_TREE)
        for value in (10, 7, 9):
            twin = TreeNode(value)
            for p, q in ((nodes[value], twin), (twin, nodes[value]), (root, twin)):
                with self.subTest(value=value):
                    self.assertIsNone(lca_or_none(root, p, q))
                    with self.assertRaises(ValueError):
                        lca_search_tree(root, p, q)


class NaryTreeTests(unittest.TestCase):
    def test_examples(self):
        # Index 0 is unused, so index and value agree with the question.
        n = [NaryNode(i) for i in range(11)]
        n[1].children = [n[2], n[3], n[4]]
        n[2].children = [n[5], n[6]]
        n[4].children = [n[7]]
        n[7].children = [n[8], n[9], n[10]]
        for p, q, want in ((5, 6, 2), (8, 10, 7), (6, 9, 1), (4, 8, 4), (3, 3, 3)):
            self.assertIs(lca_nary(n[1], n[p], n[q]), n[want])
            self.assertIs(lca_nary(n[1], n[q], n[p]), n[want])
        self.assertIsNone(lca_nary(n[1], n[8], NaryNode(8)))

    def test_none_children_are_skipped(self):
        a, b = NaryNode(1), NaryNode(2)
        root = NaryNode(0, [None, a, None, b])
        self.assertIs(lca_nary(root, a, b), root)

    def test_random_against_brute_force(self):
        rng = random.Random(1644)
        for _ in range(400):
            size = rng.randint(1, 16)
            parents = [None] + [rng.randrange(i) for i in range(1, size)]
            nodes = nary_from_parents(parents)
            i, j = rng.randrange(size), rng.randrange(size)
            self.assertIs(lca_nary(nodes[0], nodes[i], nodes[j]),
                          nodes[brute_lca(parents, i, j)])


class ParentLinkTests(unittest.TestCase):
    def test_random_against_brute_force(self):
        rng = random.Random(1650)
        for _ in range(400):
            size = rng.randint(1, 16)
            parents = [None] + [rng.randrange(i) for i in range(1, size)]
            nodes = []
            for i, parent in enumerate(parents):
                nodes.append(ParentNode(i, None if parent is None else nodes[parent]))
            i, j = rng.randrange(size), rng.randrange(size)
            self.assertIs(lca_with_parents(nodes[i], nodes[j]),
                          nodes[brute_lca(parents, i, j)])

    def test_different_trees(self):
        root = ParentNode(1)
        deep = ParentNode(3, ParentNode(2, root))
        self.assertIsNone(lca_with_parents(deep, ParentNode(1)))
        self.assertIsNone(lca_with_parents(ParentNode(1), root))


class DeepTreeTests(unittest.TestCase):
    SIZE = 100_000

    def test_binary_chain(self):
        nodes = [TreeNode(i) for i in range(self.SIZE)]
        for a, b in zip(nodes, nodes[1:]):
            a.right = b  # increasing to the right, so it is a search tree too
        for solve in (lowest_common_ancestor, lca_or_none, lca_search_tree):
            self.assertIs(solve(nodes[0], nodes[-1], nodes[-2]), nodes[-2])
        self.assertIsNone(lca_or_none(nodes[0], nodes[-1], TreeNode(0)))

    def test_zigzag_with_side_leaves(self):
        # The chain turns at every level, and each of its nodes has a leaf on the other side.
        chain, leaves = [TreeNode(0)], []
        for depth in range(1, self.SIZE // 2):
            below, leaf = TreeNode(depth), TreeNode(-depth)
            above = chain[-1]
            above.left, above.right = (below, leaf) if depth % 2 else (leaf, below)
            chain.append(below)
            leaves.append(leaf)  # leaves[i] hangs from chain[i]
        middle = len(leaves) // 2
        for solve in (lowest_common_ancestor, lca_or_none):
            for p, q, want in ((chain[-1], leaves[middle], chain[middle]),
                               (leaves[middle], leaves[-1], chain[middle]),
                               (leaves[0], chain[-1], chain[0])):
                self.assertIs(solve(chain[0], p, q), want)
                self.assertIs(solve(chain[0], q, p), want)

    def test_two_long_branches(self):
        # The answer moves up one long branch before the second one is searched.
        half = self.SIZE // 2
        parents = [None, 0, 0] + list(range(1, 2 * half - 1))
        nodes = nary_from_parents(parents)
        self.assertIs(lca_nary(nodes[0], nodes[-1], nodes[-2]), nodes[0])

    def test_one_node_with_many_children(self):
        children = [NaryNode(0) for _ in range(self.SIZE)]
        root = NaryNode(0, children)
        self.assertIs(lca_nary(root, children[0], children[-1]), root)
        self.assertIs(lca_nary(root, children[-1], root), root)

    def test_parent_chain(self):
        nodes = [ParentNode(0)]
        for i in range(1, self.SIZE):
            nodes.append(ParentNode(i, nodes[-1]))
        self.assertIs(lca_with_parents(nodes[-1], nodes[5]), nodes[5])


if __name__ == "__main__":
    unittest.main()

import itertools
import math
import random
import unittest

from solution import (
    TreeNode,
    build_tree,
    min_cut_cost,
    min_cut_cost_nary,
    min_cut_cost_with_negatives,
    min_cut_edges,
)


def brute_force(n, edges, root=0):
    """Try every subset of edges. Return the smallest cost that separates the
    root from every original leaf, or inf if no subset works."""
    if n == 0:
        return 0
    has_child = [False] * n
    for p, _, _ in edges:
        has_child[p] = True
    leaves = {v for v in range(n) if not has_child[v]}
    best = math.inf
    m = len(edges)
    for mask in range(1 << m):
        kept = [[] for _ in range(n)]
        cost = 0
        for i, (p, c, w) in enumerate(edges):
            if mask >> i & 1:
                cost += w
            else:
                kept[p].append(c)
        seen, stack, ok = {root}, [root], True
        while stack:
            v = stack.pop()
            if v in leaves:
                ok = False
                break
            for c in kept[v]:
                if c not in seen:
                    seen.add(c)
                    stack.append(c)
        if ok and cost < best:
            best = cost
    return best


def random_binary_tree(rng, n, lo, hi):
    edges = []
    open_slots = [0, 0]
    for v in range(1, n):
        idx = rng.randrange(len(open_slots))
        parent = open_slots.pop(idx)
        edges.append((parent, v, rng.randint(lo, hi)))
        open_slots += [v, v]
    return edges


class TestExamples(unittest.TestCase):
    def test_two_leaves_on_root(self):
        t = build_tree(3, [(0, 1, 3), (0, 2, 5)])
        self.assertEqual(min_cut_cost(t), 8)

    def test_cut_lower_edges(self):
        t = build_tree(4, [(0, 1, 10), (1, 2, 2), (1, 3, 4)])
        self.assertEqual(min_cut_cost(t), 6)
        cost, cuts = min_cut_edges(t)
        self.assertEqual(cost, 6)
        self.assertEqual(sorted((p.val, c.val) for p, c in cuts), [(1, 2), (1, 3)])

    def test_reported_negative_chain(self):
        edges = [(0, 1, -1), (1, 2, -1)]
        t = build_tree(3, edges)
        self.assertEqual(min_cut_cost_with_negatives(t), -2)
        self.assertEqual(brute_force(3, edges), -2)
        # The original recurrence is wrong here: it returns -1.
        self.assertEqual(min_cut_cost(t), -1)


class TestEdgeCases(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(min_cut_cost(None), 0)
        self.assertEqual(min_cut_cost_with_negatives(None), 0)
        self.assertEqual(min_cut_edges(None), (0, []))
        self.assertEqual(min_cut_cost_nary(0, []), 0)

    def test_single_node(self):
        t = TreeNode(val=0)
        self.assertEqual(min_cut_cost(t), math.inf)
        self.assertEqual(min_cut_cost_with_negatives(t), math.inf)
        self.assertEqual(min_cut_edges(t), (math.inf, []))
        self.assertEqual(min_cut_cost_nary(1, []), math.inf)

    def test_root_with_one_child_is_not_leaf(self):
        t = build_tree(2, [(0, 1, 7)])
        self.assertEqual(min_cut_cost(t), 7)

    def test_zero_weights(self):
        t = build_tree(4, [(0, 1, 0), (1, 2, 5), (1, 3, 5)])
        self.assertEqual(min_cut_cost(t), 0)

    def test_tie(self):
        t = build_tree(4, [(0, 1, 6), (1, 2, 2), (1, 3, 4)])
        self.assertEqual(min_cut_cost(t), 6)
        cost, cuts = min_cut_edges(t)
        self.assertEqual(cost, 6)
        self.assertEqual(sum(1 for _ in cuts), 1)

    def test_large_values(self):
        big = 2**31 - 1
        t = build_tree(3, [(0, 1, big), (0, 2, big)])
        self.assertEqual(min_cut_cost(t), 2 * big)

    def test_deep_chain_no_recursion_error(self):
        n = 100_000
        edges = [(i, i + 1, 1 + i % 3) for i in range(n - 1)]
        t = build_tree(n, edges)
        self.assertEqual(min_cut_cost(t), 1)
        self.assertEqual(min_cut_cost_nary(n, edges), 1)

    def test_negative_mixed(self):
        # Positive top edge, negative edges below it.
        edges = [(0, 1, 5), (1, 2, -3), (1, 3, 2)]
        t = build_tree(4, edges)
        self.assertEqual(min_cut_cost_with_negatives(t), brute_force(4, edges))
        self.assertEqual(min_cut_cost_with_negatives(t), -1)

    def test_nary_star(self):
        edges = [(0, i, i) for i in range(1, 6)]
        self.assertEqual(min_cut_cost_nary(6, edges), 15)

    def test_build_tree_rejects_third_child(self):
        with self.assertRaises(ValueError):
            build_tree(4, [(0, 1, 1), (0, 2, 1), (0, 3, 1)])


class TestRandomized(unittest.TestCase):
    def test_nonnegative_against_brute_force(self):
        rng = random.Random(54)
        for _ in range(300):
            n = rng.randint(1, 12)
            edges = random_binary_tree(rng, n, 0, 9)
            expected = brute_force(n, edges)
            t = build_tree(n, edges)
            self.assertEqual(min_cut_cost(t), expected)
            cost, cuts = min_cut_edges(t)
            self.assertEqual(cost, expected)
            if cost != math.inf:
                w = {(p, c): x for p, c, x in edges}
                self.assertEqual(sum(w[(p.val, c.val)] for p, c in cuts), expected)
            self.assertEqual(min_cut_cost_nary(n, edges), expected)

    def test_negative_against_brute_force(self):
        rng = random.Random(540)
        for _ in range(300):
            n = rng.randint(1, 12)
            edges = random_binary_tree(rng, n, -6, 6)
            expected = brute_force(n, edges)
            self.assertEqual(min_cut_cost_with_negatives(build_tree(n, edges)), expected)
            self.assertEqual(min_cut_cost_nary(n, edges, allow_negative=True), expected)

    def test_nary_against_brute_force(self):
        rng = random.Random(5400)
        for _ in range(200):
            n = rng.randint(1, 11)
            edges = [(rng.randrange(v), v, rng.randint(-4, 8)) for v in range(1, n)]
            neg = brute_force(n, edges)
            self.assertEqual(min_cut_cost_nary(n, edges, allow_negative=True), neg)
            pos_edges = [(p, c, abs(w)) for p, c, w in edges]
            self.assertEqual(min_cut_cost_nary(n, pos_edges), brute_force(n, pos_edges))


class TestAdversarial(unittest.TestCase):
    def test_negative_edge_under_cheap_cut(self):
        # Cutting the zero edge at the top frees the -5 edge below it.
        edges = [(0, 1, 0), (1, 2, -5), (1, 3, 4)]
        t = build_tree(4, edges)
        self.assertEqual(min_cut_cost_with_negatives(t), -5)
        self.assertEqual(brute_force(4, edges), -5)

    def test_all_zero_weights(self):
        edges = [(0, 1, 0), (0, 2, 0), (1, 3, 0)]
        self.assertEqual(min_cut_cost(build_tree(4, edges)), 0)

    def test_deep_chain_cheapest_at_bottom(self):
        n = 50_000
        edges = [(i, i + 1, 100 if i < n - 2 else 1) for i in range(n - 1)]
        self.assertEqual(min_cut_cost(build_tree(n, edges)), 1)
        self.assertEqual(min_cut_cost_nary(n, edges, allow_negative=True), 1)

    def test_nonnegative_input_both_recurrences_agree(self):
        rng = random.Random(5401)
        for _ in range(200):
            n = rng.randint(1, 30)
            edges = random_binary_tree(rng, n, 0, 20)
            t = build_tree(n, edges)
            self.assertEqual(min_cut_cost(t), min_cut_cost_with_negatives(t))


if __name__ == "__main__":
    unittest.main()

"""Tests for g003. Run: practicebank test g003 --target solution"""

import itertools
import random
import unittest
from functools import lru_cache

from solution import (
    can_finish,
    can_merge,
    find_order,
    find_order_levels,
    is_valid_order,
    merge_order,
    min_damaged_path,
    path_avoiding_damage,
    unusable_nodes,
    usable_order,
)


# ---------------------------------------------------------------------------
# Brute-force references (small inputs only)
# ---------------------------------------------------------------------------

def brute_has_order(n, prereqs):
    for perm in itertools.permutations(range(n)):
        pos = {c: i for i, c in enumerate(perm)}
        if all(pos[p] < pos[c] for c, p in prereqs):
            return True
    return n == 0


def brute_levels(n, prereqs):
    """Level of a course = length of its longest prerequisite chain."""
    if not brute_has_order(n, prereqs):
        return []
    pre = {i: [p for c, p in prereqs if c == i] for i in range(n)}

    @lru_cache(maxsize=None)
    def depth(c):
        return 0 if not pre[c] else 1 + max(depth(p) for p in pre[c])

    out = {}
    for i in range(n):
        out.setdefault(depth(i), []).append(i)
    return [sorted(out[k]) for k in sorted(out)] if n else []


def is_subsequence(sub, seq):
    it = iter(seq)
    return all(x in it for x in sub)


def brute_can_merge(a, b):
    values = list(dict.fromkeys(list(a) + list(b)))
    for perm in itertools.permutations(values):
        if is_subsequence(a, perm) and is_subsequence(b, perm):
            return True
    return False


def brute_reachable_bad(n, edges, damaged):
    bad = set(damaged)
    changed = True
    while changed:
        changed = False
        for u, v in edges:
            if u in bad and v not in bad:
                bad.add(v)
                changed = True
    return bad


def all_simple_paths(n, edges, s, t):
    adj = {i: [] for i in range(n)}
    for u, v in edges:
        adj[u].append(v)
    paths = []

    def dfs(u, path, seen):
        if u == t:
            paths.append(list(path))
            return
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                path.append(v)
                dfs(v, path, seen)
                path.pop()
                seen.remove(v)

    dfs(s, [s], {s})
    return paths


def is_path(edges, path, s, t):
    es = set(edges)
    return (
        path[0] == s
        and path[-1] == t
        and all((x, y) in es for x, y in zip(path, path[1:]))
    )


# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------

class TestFindOrder(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(find_order(0, []), [])
        self.assertTrue(can_finish(0, []))

    def test_single(self):
        self.assertEqual(find_order(1, []), [0])

    def test_isolated_courses_included(self):
        order = find_order(4, [(1, 0)])
        self.assertTrue(is_valid_order(4, [(1, 0)], order))

    def test_chain(self):
        pre = [(1, 0), (2, 1), (3, 2)]
        self.assertEqual(find_order(4, pre), [0, 1, 2, 3])

    def test_independent_choices(self):
        pre = [(1, 0), (2, 0), (3, 1), (3, 2)]
        order = find_order(4, pre)
        self.assertTrue(is_valid_order(4, pre, order))

    def test_directed_cycle(self):
        self.assertEqual(find_order(3, [(1, 0), (2, 1), (0, 2)]), [])
        self.assertFalse(can_finish(3, [(1, 0), (2, 1), (0, 2)]))

    def test_self_loop(self):
        self.assertEqual(find_order(2, [(1, 1)]), [])

    def test_duplicate_edges(self):
        pre = [(1, 0), (1, 0)]
        self.assertEqual(find_order(2, pre), [0, 1])

    def test_bad_label(self):
        with self.assertRaises(ValueError):
            find_order(2, [(5, 0)])

    def test_checker_rejects_bad_orders(self):
        pre = [(1, 0)]
        self.assertFalse(is_valid_order(2, pre, [1, 0]))
        self.assertFalse(is_valid_order(2, pre, [0]))
        self.assertFalse(is_valid_order(2, pre, [0, 0]))

    def test_large_chain(self):
        n = 100_000
        pre = [(i + 1, i) for i in range(n - 1)]
        self.assertEqual(find_order(n, pre), list(range(n)))

    def test_random_against_brute(self):
        rng = random.Random(3)
        for _ in range(300):
            n = rng.randint(0, 6)
            m = rng.randint(0, 8) if n else 0
            pre = [(rng.randrange(n), rng.randrange(n)) for _ in range(m)]
            order = find_order(n, pre)
            expect = brute_has_order(n, pre)
            self.assertEqual(can_finish(n, pre), expect)
            if expect and n:
                self.assertTrue(is_valid_order(n, pre, order))
            elif n:
                self.assertEqual(order, [])


class TestLevels(unittest.TestCase):
    def test_example(self):
        pre = [(1, 0), (2, 0), (3, 1), (3, 2)]
        self.assertEqual(find_order_levels(4, pre), [[0], [1, 2], [3]])

    def test_isolated_go_first(self):
        self.assertEqual(find_order_levels(3, [(2, 0)]), [[0, 1], [2]])

    def test_cycle_and_empty(self):
        self.assertEqual(find_order_levels(2, [(0, 1), (1, 0)]), [])
        self.assertEqual(find_order_levels(0, []), [])

    def test_random_against_brute(self):
        rng = random.Random(5)
        for _ in range(300):
            n = rng.randint(1, 6)
            pre = [(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randint(0, 7))]
            self.assertEqual(find_order_levels(n, pre), brute_levels(n, pre))


# ---------------------------------------------------------------------------
# Damaged-node variant
# ---------------------------------------------------------------------------

class TestDamaged(unittest.TestCase):
    # 0 -> 1 -> 3 -> 5, 0 -> 2 -> 4 -> 5, 2 -> 3
    EDGES = [(0, 1), (1, 3), (3, 5), (0, 2), (2, 4), (4, 5), (2, 3)]

    def test_downstream_spread(self):
        self.assertEqual(unusable_nodes(6, self.EDGES, [4]), {4, 5})
        self.assertEqual(unusable_nodes(6, self.EDGES, [1]), {1, 3, 5})

    def test_usable_order(self):
        order = usable_order(6, self.EDGES, [1])
        self.assertEqual(sorted(order), [0, 2, 4])
        self.assertLess(order.index(2), order.index(4))

    def test_no_damage_is_plain_topo(self):
        order = usable_order(6, self.EDGES, [])
        self.assertEqual(len(order), 6)
        pos = {c: i for i, c in enumerate(order)}
        self.assertTrue(all(pos[u] < pos[v] for u, v in self.EDGES))

    def test_everything_damaged(self):
        self.assertEqual(usable_order(6, self.EDGES, [0]), [])

    def test_path_avoiding(self):
        self.assertEqual(path_avoiding_damage(6, self.EDGES, [], 0, 5), [0, 1, 3, 5])
        self.assertEqual(path_avoiding_damage(6, self.EDGES, [1], 0, 4), [0, 2, 4])
        self.assertIsNone(path_avoiding_damage(6, self.EDGES, [1], 0, 5))
        self.assertEqual(path_avoiding_damage(6, self.EDGES, [], 2, 2), [2])

    def test_min_damaged(self):
        cost, path = min_damaged_path(6, self.EDGES, [1, 3, 4], 0, 5)
        self.assertEqual(cost, 1)
        self.assertTrue(is_path(self.EDGES, path, 0, 5))
        self.assertIsNone(min_damaged_path(6, self.EDGES, [], 5, 0))
        self.assertEqual(min_damaged_path(6, self.EDGES, [0], 0, 0), (1, [0]))

    def test_random_against_brute(self):
        rng = random.Random(11)
        for _ in range(300):
            n = rng.randint(1, 7)
            edges = list({(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randint(0, 12))})
            edges = [(u, v) for u, v in edges if u != v]
            damaged = [i for i in range(n) if rng.random() < 0.3]
            s, t = rng.randrange(n), rng.randrange(n)
            bad = brute_reachable_bad(n, edges, damaged)
            self.assertEqual(unusable_nodes(n, edges, damaged), bad)

            paths = all_simple_paths(n, edges, s, t)
            clean = [p for p in paths if not set(p) & bad]
            got = path_avoiding_damage(n, edges, damaged, s, t)
            if clean:
                self.assertTrue(is_path(edges, got, s, t))
                self.assertFalse(set(got) & bad)
                self.assertEqual(len(got), min(len(p) for p in clean))
            else:
                self.assertIsNone(got)

            res = min_damaged_path(n, edges, damaged, s, t)
            if paths:
                best = min(sum(x in set(damaged) for x in p) for p in paths)
                self.assertEqual(res[0], best)
                self.assertTrue(is_path(edges, res[1], s, t))
                self.assertEqual(sum(x in set(damaged) for x in res[1]), best)
            else:
                self.assertIsNone(res)


# ---------------------------------------------------------------------------
# Merge variant
# ---------------------------------------------------------------------------

class TestMerge(unittest.TestCase):
    def test_example_true(self):
        a, b = [1, 2, 3], [2, 4, 5]
        self.assertTrue(can_merge(a, b))
        out = merge_order(a, b)
        self.assertTrue(is_subsequence(a, out) and is_subsequence(b, out))
        self.assertEqual(sorted(out), [1, 2, 3, 4, 5])

    def test_example_false(self):
        self.assertFalse(can_merge([1, 6, 4], [4, 1]))

    def test_empty_and_single(self):
        self.assertTrue(can_merge([], []))
        self.assertEqual(merge_order([], []), [])
        self.assertEqual(merge_order([7], []), [7])

    def test_disjoint(self):
        out = merge_order([1, 2], [3, 4])
        self.assertTrue(is_subsequence([1, 2], out) and is_subsequence([3, 4], out))

    def test_repeated_value_conflict(self):
        self.assertFalse(can_merge([1, 1], []))
        self.assertFalse(can_merge([1, 2, 1], [3]))

    def test_large_values(self):
        big = 10**18
        self.assertTrue(can_merge([big, -big], [-big, 0]))

    def test_many_sequences(self):
        self.assertIsNotNone(merge_order([1, 2], [2, 3], [3, 4]))
        self.assertIsNone(merge_order([1, 2], [2, 3], [3, 1]))

    def test_random_against_brute(self):
        rng = random.Random(7)
        for _ in range(400):
            vals = list(range(rng.randint(1, 6)))
            a = rng.sample(vals, rng.randint(0, len(vals)))
            b = rng.sample(vals, rng.randint(0, len(vals)))
            expect = brute_can_merge(a, b)
            self.assertEqual(can_merge(a, b), expect, (a, b))
            if expect:
                out = merge_order(a, b)
                self.assertTrue(is_subsequence(a, out) and is_subsequence(b, out))


class TestAdversarialReview(unittest.TestCase):
    """Added in the adversarial review: bad labels, ties and large inputs."""

    EDGES = [(0, 1), (1, 3), (3, 5), (0, 2), (2, 4), (4, 5), (2, 3)]

    def test_negative_labels_rejected(self):
        # Before the fix, -1 silently wrapped to the last node.
        with self.assertRaises(ValueError):
            path_avoiding_damage(6, self.EDGES, [], -1, 5)
        with self.assertRaises(ValueError):
            min_damaged_path(6, self.EDGES, [], 0, -1)
        with self.assertRaises(ValueError):
            unusable_nodes(6, self.EDGES, [-1])
        with self.assertRaises(ValueError):
            min_damaged_path(6, self.EDGES, [6], 0, 5)

    def test_source_equals_target(self):
        self.assertEqual(path_avoiding_damage(6, self.EDGES, [], 2, 2), [2])
        self.assertEqual(min_damaged_path(6, self.EDGES, [2], 2, 2), (1, [2]))

    def test_tie_between_damaged_paths(self):
        cost, path = min_damaged_path(6, self.EDGES, [1, 3, 4], 0, 5)
        self.assertEqual(cost, 1)
        self.assertEqual(sum(1 for v in path if v in {1, 3, 4}), 1)

    def test_large_inputs(self):
        n = 100_000
        pairs = [(i + 1, i) for i in range(n - 1)]
        self.assertEqual(len(find_order_levels(n, pairs)), n)
        seq = list(range(n))
        self.assertEqual(merge_order(seq, seq[::2], seq[1::2]), seq)
        self.assertIsNone(merge_order(seq, [n - 1, 0]))


if __name__ == "__main__":
    unittest.main()

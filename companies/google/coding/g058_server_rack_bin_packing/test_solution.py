"""Tests for g058. Run: practicebank test g058 --target solution"""

import random
import unittest
from typing import List, Sequence

from solution import (
    first_fit_decreasing,
    lower_bound,
    min_racks,
    min_racks_1d,
    min_racks_backtracking,
    min_racks_multi,
    pack_multi,
    pack_servers,
)


def brute_force(demands: Sequence[Sequence[int]], caps: Sequence[int]) -> int:
    """Enumerate every set partition and keep the smallest feasible one."""
    if any(any(x > c for x, c in zip(d, caps)) for d in demands):
        return -1
    n = len(demands)
    best = [n]
    loads: List[List[int]] = []

    def go(i: int) -> None:
        if len(loads) >= best[0]:
            return
        if i == n:
            best[0] = len(loads)
            return
        d = demands[i]
        for load in loads:
            if all(a + b <= c for a, b, c in zip(load, d, caps)):
                for t in range(len(caps)):
                    load[t] += d[t]
                go(i + 1)
                for t in range(len(caps)):
                    load[t] -= d[t]
        loads.append(list(d))
        go(i + 1)
        loads.pop()

    go(0)
    return best[0]


def assert_valid_packing(tc: unittest.TestCase, groups, demands, caps) -> None:
    seen = sorted(i for g in groups for i in g)
    tc.assertEqual(seen, list(range(len(demands))))
    for g in groups:
        tc.assertTrue(g)
        for k in range(len(caps)):
            tc.assertLessEqual(sum(demands[i][k] for i in g), caps[k])


class TestExamples(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(min_racks([6, 4, 5, 5], [4, 6, 5, 5], 10, 10), 2)

    def test_example_2(self):
        self.assertEqual(min_racks([6, 5, 4], [6, 5, 4], 10, 10), 2)

    def test_example_3_impossible(self):
        self.assertEqual(min_racks([11, 1], [1, 1], 10, 10), -1)
        self.assertIsNone(pack_servers([11, 1], [1, 1], 10, 10))

    def test_example_1_assignment(self):
        bw, pw = [6, 4, 5, 5], [4, 6, 5, 5]
        groups = pack_servers(bw, pw, 10, 10)
        self.assertEqual(len(groups), 2)
        assert_valid_packing(self, groups, list(zip(bw, pw)), (10, 10))


class TestEdgeCases(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(min_racks([], [], 5, 5), 0)
        self.assertEqual(pack_servers([], [], 5, 5), [])
        self.assertEqual(min_racks_backtracking([], (5, 5)), 0)
        self.assertEqual(min_racks_1d([], 5), 0)

    def test_single(self):
        self.assertEqual(min_racks([3], [3], 5, 5), 1)
        self.assertEqual(min_racks([5], [5], 5, 5), 1)  # exactly at capacity

    def test_power_is_the_binding_limit(self):
        # Bandwidth would allow one rack, but power forces three.
        self.assertEqual(min_racks([1, 1, 1], [9, 9, 9], 100, 10), 3)

    def test_two_dims_beat_volume_bound(self):
        # Here the volume bound of 2 is tight.
        demands = [(6, 1), (1, 6), (6, 1), (1, 6)]
        self.assertEqual(lower_bound(demands, (10, 10)), 2)
        self.assertEqual(min_racks_multi(demands, (10, 10)), 2)

    def test_large_values(self):
        big = 10 ** 9
        # A server that uses all the bandwidth cannot share a rack with anyone.
        self.assertEqual(min_racks([big, big, 1], [1, 1, big - 1], big, big), 3)
        self.assertEqual(min_racks([big - 1, 1], [1, big - 1], big, big), 1)
        self.assertEqual(min_racks([big // 2] * 4, [big // 2] * 4, big, big), 2)

    def test_ties_identical_servers(self):
        self.assertEqual(min_racks([3] * 9, [3] * 9, 9, 9), 3)
        self.assertEqual(min_racks_backtracking([(3, 3)] * 9, (9, 9)), 3)

    def test_mismatched_lengths(self):
        with self.assertRaises(ValueError):
            min_racks([1, 2], [1], 5, 5)

    def test_three_resources(self):
        demands = [(5, 1, 1), (1, 5, 1), (1, 1, 5), (5, 5, 5)]
        self.assertEqual(min_racks_multi(demands, (6, 6, 6)), 3)

    def test_ffd_suboptimal_but_valid(self):
        # FFD must always return a valid packing that is never better than optimal.
        demands = [(s, 0) for s in [7, 5, 5, 4, 4, 3, 2]]
        caps = (15, 1)
        groups = first_fit_decreasing(demands, caps)
        assert_valid_packing(self, groups, demands, caps)
        self.assertGreaterEqual(len(groups), min_racks_multi(demands, caps))


class TestRandomized(unittest.TestCase):
    def test_against_brute_force_2d(self):
        rng = random.Random(58)
        for _ in range(250):
            n = rng.randint(0, 8)
            B, P = rng.randint(5, 20), rng.randint(5, 20)
            bw = [rng.randint(1, B + 2) for _ in range(n)]
            pw = [rng.randint(1, P + 2) for _ in range(n)]
            demands = list(zip(bw, pw))
            expected = brute_force(demands, (B, P))
            self.assertEqual(min_racks(bw, pw, B, P), expected)
            self.assertEqual(min_racks_backtracking(demands, (B, P)), expected)
            groups = pack_servers(bw, pw, B, P)
            if expected == -1:
                self.assertIsNone(groups)
            else:
                self.assertEqual(len(groups), expected)
                assert_valid_packing(self, groups, demands, (B, P))
                ffd = first_fit_decreasing(demands, (B, P))
                assert_valid_packing(self, ffd, demands, (B, P))
                self.assertGreaterEqual(len(ffd), expected)
                self.assertLessEqual(lower_bound(demands, (B, P)), expected)

    def test_against_brute_force_1d_and_3d(self):
        rng = random.Random(1058)
        for _ in range(150):
            n = rng.randint(0, 8)
            cap = rng.randint(5, 25)
            sizes = [rng.randint(1, cap) for _ in range(n)]
            self.assertEqual(min_racks_1d(sizes, cap), brute_force([(s,) for s in sizes], (cap,)))
            caps = (rng.randint(4, 12), rng.randint(4, 12), rng.randint(4, 12))
            demands = [tuple(rng.randint(1, c) for c in caps) for _ in range(n)]
            exp = brute_force(demands, caps)
            self.assertEqual(min_racks_multi(demands, caps), exp)
            groups = pack_multi(demands, caps)
            self.assertEqual(len(groups), exp)
            assert_valid_packing(self, groups, demands, caps)

    def test_medium_n_agreement(self):
        rng = random.Random(7)
        for _ in range(3):
            n = 12
            demands = [(rng.randint(1, 10), rng.randint(1, 10)) for _ in range(n)]
            self.assertEqual(min_racks_multi(demands, (20, 20)),
                             min_racks_backtracking(demands, (20, 20)))


def naive_single_load_dp(demands, caps) -> int:
    """The 1D trick applied to 2D: keep one lexicographically smallest (racks, bw, power)."""
    n = len(demands)
    size = 1 << n
    dp = [(n + 1, 0, 0)] * size
    dp[0] = (1, 0, 0)
    for m in range(size):
        r, b, p = dp[m]
        for j in range(n):
            if m >> j & 1:
                continue
            x, y = demands[j]
            c = (r, b + x, p + y) if b + x <= caps[0] and p + y <= caps[1] else (r + 1, x, y)
            if c < dp[m | 1 << j]:
                dp[m | 1 << j] = c
    return dp[size - 1][0]


class TestSingleLoadTrickFails(unittest.TestCase):
    def test_counterexample(self):
        demands = [(6, 3), (3, 8), (1, 12), (8, 5), (4, 2), (2, 8)]
        caps = (17, 20)
        self.assertEqual(naive_single_load_dp(demands, caps), 3)
        self.assertEqual(min_racks_multi(demands, caps), 2)
        self.assertEqual(brute_force(demands, caps), 2)


class TestAdversarialReview(unittest.TestCase):
    def test_complementary_shapes_need_frontier(self):
        # Bandwidth-heavy and power-heavy servers pair perfectly. Volume bound is 3.
        bw = [9, 1, 9, 1, 9, 1]
        pw = [1, 9, 1, 9, 1, 9]
        self.assertEqual(min_racks(bw, pw, 10, 10), 3)
        groups = pack_servers(bw, pw, 10, 10)
        self.assertEqual(len(groups), 3)
        assert_valid_packing(self, groups, list(zip(bw, pw)), (10, 10))

    def test_exact_capacity_all_in_one(self):
        bw = [1, 2, 3, 4]
        pw = [4, 3, 2, 1]
        self.assertEqual(min_racks(bw, pw, 10, 10), 1)
        self.assertEqual(min_racks(bw, pw, 9, 10), 2)

    def test_more_than_half_servers_never_share(self):
        # Every server uses 6 of 10 bandwidth, so each needs its own rack.
        n = 14
        bw = [6] * n
        pw = [1] * n
        self.assertEqual(min_racks(bw, pw, 10, 10), n)
        self.assertEqual(min_racks_backtracking(list(zip(bw, pw)), (10, 10)), n)

    def test_impossible_by_power_only(self):
        self.assertEqual(min_racks([1, 1], [1, 11], 10, 10), -1)
        self.assertIsNone(pack_servers([1, 1], [1, 11], 10, 10))

    def test_backtracking_at_max_n(self):
        rng = random.Random(2058)
        for _ in range(3):
            demands = [(rng.randint(1, 10**9), rng.randint(1, 10**9)) for _ in range(20)]
            caps = (2 * 10**9, 2 * 10**9)
            k = min_racks_backtracking(demands, caps)
            self.assertGreaterEqual(k, lower_bound(demands, caps))
            self.assertLessEqual(k, len(first_fit_decreasing(demands, caps)))

    def test_dp_vs_backtracking_n14(self):
        rng = random.Random(14)
        demands = [(rng.randint(1, 10), rng.randint(1, 10)) for _ in range(14)]
        caps = (17, 19)
        self.assertEqual(min_racks_multi(demands, caps), min_racks_backtracking(demands, caps))


if __name__ == "__main__":
    unittest.main()

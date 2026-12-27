"""Tests for g027. Run with: practicebank test g027 --target solution"""

import itertools
import random
import unittest

from solution import (
    CapacityQuery,
    bounded_knapsack,
    choose_copies,
    max_value,
    max_value_dp,
    max_value_equal_weight,
    max_value_exact,
    max_value_sorted,
)

BASE = (max_value, max_value_sorted, max_value_dp)


def brute_force(items, W):
    """Try every count vector. Only for tiny inputs."""
    best = 0
    for combo in itertools.product(*[range(c + 1) for _, c in items]):
        if sum(combo) <= W:
            best = max(best, sum(v * k for (v, _), k in zip(items, combo)))
    return best


def brute_exact(items, W):
    best = None
    for combo in itertools.product(*[range(c + 1) for _, c in items]):
        if sum(combo) == W:
            val = sum(v * k for (v, _), k in zip(items, combo))
            best = val if best is None else max(best, val)
    return best


def brute_general(items, W):
    best = 0
    for combo in itertools.product(*[range(c + 1) for _, _, c in items]):
        if sum(w * k for (_, w, _), k in zip(items, combo)) <= W:
            best = max(best, sum(v * k for (v, _, _), k in zip(items, combo)))
    return best


EXAMPLES = [
    ([(5, 2), (3, 4), (8, 1)], 4, 21),
    ([(5, 2), (3, 4), (8, 1)], 10, 30),
    ([(4, 3)], 0, 0),
    ([], 5, 0),
    ([(7, 3), (7, 2), (1, 10)], 4, 28),
]


class TestBase(unittest.TestCase):
    def test_examples(self):
        for items, W, want in EXAMPLES:
            for f in BASE:
                with self.subTest(f=f.__name__, items=items, W=W):
                    self.assertEqual(f(items, W), want)

    def test_single_type(self):
        for f in BASE:
            self.assertEqual(f([(9, 5)], 3), 27)
            self.assertEqual(f([(9, 5)], 8), 45)

    def test_nonpositive_values_skipped(self):
        items = [(-3, 4), (0, 2), (2, 1)]
        for f in BASE:
            self.assertEqual(f(items, 5), 2)

    def test_zero_counts(self):
        for f in BASE:
            self.assertEqual(f([(10, 0), (1, 1)], 3), 1)

    def test_all_ties(self):
        items = [(4, 2)] * 6
        for f in BASE:
            self.assertEqual(f(items, 7), 28)

    def test_large_values(self):
        items = [(10**18, 10**12), (10**9, 10**15)]
        W = 10**13
        want = 10**18 * 10**12 + 10**9 * (W - 10**12)
        self.assertEqual(max_value(items, W, seed=1), want)
        self.assertEqual(max_value_sorted(items, W), want)

    def test_many_types_linear(self):
        rng = random.Random(7)
        items = [(rng.randint(1, 10**6), rng.randint(0, 50)) for _ in range(50000)]
        W = 600000
        self.assertEqual(max_value(items, W, seed=3), max_value_sorted(items, W))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            max_value([(1, 1)], -1)
        with self.assertRaises(ValueError):
            max_value([(1, -1)], 1)

    def test_randomized_against_brute(self):
        rng = random.Random(2027)
        for _ in range(300):
            n = rng.randint(0, 4)
            items = [(rng.randint(-5, 10), rng.randint(0, 4)) for _ in range(n)]
            W = rng.randint(0, 12)
            want = brute_force(items, W)
            for f in BASE:
                self.assertEqual(f(items, W), want, (f.__name__, items, W))


class TestChooseCopies(unittest.TestCase):
    def check(self, items, W):
        total, taken = choose_copies(items, W, seed=5)
        self.assertEqual(total, max_value_sorted(items, W))
        self.assertEqual(len(taken), len(items))
        self.assertLessEqual(sum(taken), W)
        for (v, c), k in zip(items, taken):
            self.assertTrue(0 <= k <= c)
        self.assertEqual(sum(v * k for (v, _), k in zip(items, taken)), total)

    def test_examples(self):
        for items, W, _ in EXAMPLES:
            self.check(items, W)

    def test_narrowed_set_fits_exactly(self):
        # Regression: after quickselect narrows to the high side and that side
        # fits exactly, the low types must not be marked as taken.
        for seed in range(20):
            total, taken = choose_copies([(10, 2), (1, 5), (3, 4)], 2, seed=seed)
            self.assertEqual((total, taken), (20, [2, 0, 0]))

    def test_randomized(self):
        rng = random.Random(11)
        for _ in range(300):
            items = [(rng.randint(-3, 6), rng.randint(0, 5)) for _ in range(rng.randint(0, 8))]
            self.check(items, rng.randint(0, 25))


class TestVariants(unittest.TestCase):
    def test_equal_weight(self):
        items = [(5, 2), (3, 4), (8, 1)]
        self.assertEqual(max_value_equal_weight(items, 9, 2), 21)  # 4 copies fit
        self.assertEqual(max_value_equal_weight(items, 1, 2), 0)
        with self.assertRaises(ValueError):
            max_value_equal_weight(items, 4, 0)

    def test_capacity_query(self):
        items = [(5, 2), (3, 4), (8, 1), (-1, 3)]
        cq = CapacityQuery(items)
        for W in range(0, 15):
            self.assertEqual(cq.query(W), max_value_sorted(items, W))
        self.assertEqual(CapacityQuery([]).query(4), 0)

    def test_capacity_query_random(self):
        rng = random.Random(99)
        for _ in range(100):
            items = [(rng.randint(-4, 9), rng.randint(0, 6)) for _ in range(rng.randint(0, 7))]
            cq = CapacityQuery(items)
            for W in range(0, 30, 3):
                self.assertEqual(cq.query(W), brute_force(items, W) if len(items) <= 4 else max_value_sorted(items, W))

    def test_exact(self):
        self.assertEqual(max_value_exact([(5, 1), (-2, 3)], 3), 1)
        self.assertIsNone(max_value_exact([(5, 1)], 2))
        self.assertEqual(max_value_exact([], 0), 0)
        rng = random.Random(4)
        for _ in range(200):
            items = [(rng.randint(-6, 6), rng.randint(0, 3)) for _ in range(rng.randint(0, 4))]
            W = rng.randint(0, 10)
            self.assertEqual(max_value_exact(items, W, seed=2), brute_exact(items, W))

    def test_general_weights(self):
        # Greedy by value fails here: one heavy 10 versus two light 6s.
        items = [(10, 2, 1), (6, 1, 2)]
        self.assertEqual(bounded_knapsack(items, 2), 12)
        rng = random.Random(8)
        for _ in range(200):
            items = [(rng.randint(-2, 9), rng.randint(1, 4), rng.randint(0, 3))
                     for _ in range(rng.randint(0, 4))]
            W = rng.randint(0, 12)
            self.assertEqual(bounded_knapsack(items, W), brute_general(items, W))


class TestAdversarialReview(unittest.TestCase):
    """Added in the adversarial review pass."""

    def test_many_duplicate_values_and_exact_with_negatives(self):
        rng = random.Random(2027)
        items = [(rng.choice([-2, 0, 3, 3, 3, 9]), rng.randint(0, 5)) for _ in range(3000)]
        total_copies = sum(c for _, c in items)
        for W in (0, 1, 7, total_copies // 2, total_copies, total_copies + 1):
            want = max_value_sorted(items, W)
            for seed in range(3):
                self.assertEqual(max_value(items, W, seed=seed), want)
                got_total, taken = choose_copies(items, W, seed=seed)
                self.assertEqual(got_total, want)
                self.assertLessEqual(sum(taken), W)
                self.assertEqual(sum(t * v for t, (v, _) in zip(taken, items)), want)
                self.assertTrue(all(0 <= t <= c for t, (_, c) in zip(taken, items)))
        # Exactly W copies must include negatives once positives run out.
        self.assertEqual(max_value_exact([(5, 1), (-3, 2), (0, 1)], 3), 5 + 0 - 3)
        self.assertIsNone(max_value_exact([(5, 1)], 2))

    def test_huge_counts_and_large_n(self):
        big = 10 ** 18
        items = [(10 ** 9, big), (7, big), (1, 3)]
        self.assertEqual(max_value(items, big + 5, seed=1), 10 ** 9 * big + 7 * 5)
        self.assertEqual(CapacityQuery(items).query(2 * big + 2), 10 ** 9 * big + 7 * big + 2)
        rng = random.Random(9)
        items = [(rng.randint(-50, 10 ** 6), rng.randint(0, 10 ** 6)) for _ in range(200_000)]
        W = 10 ** 10
        self.assertEqual(max_value(items, W, seed=3), max_value_sorted(items, W))


if __name__ == "__main__":
    unittest.main()

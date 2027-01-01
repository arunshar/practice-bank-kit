"""Tests for g076. Run with: practicebank test g076 --target solution"""

import random
import unittest

from solution import (
    RangeSum,
    WeightedPicker,
    all_disagreements,
    buggy_pick,
    buggy_pick_distribution,
    buggy_pick_random,
    buggy_range_sum,
    build_prefix,
    exact_distribution,
    first_disagreement,
    pick,
    range_sum,
    small_pick_inputs,
    small_range_inputs,
)


def brute_pick(weights, r):
    """Reference written from the contract: expand each index w times."""
    if not weights or any(w < 0 for w in weights) or sum(weights) == 0:
        raise ValueError("bad weights")
    if not 0 <= r < sum(weights):
        raise ValueError("bad r")
    slots = []
    for i, w in enumerate(weights):
        slots.extend([i] * w)
    return slots[r]


def brute_range_sum(nums, left, right):
    if not 0 <= left <= right < len(nums):
        raise ValueError("bad bounds")
    return sum(nums[left:right + 1])


class TestQuestionExamples(unittest.TestCase):
    """Every row of the failing inputs table in solution.md."""

    def test_boundary_r_equals_prefix(self):
        self.assertEqual(buggy_pick([1, 3], 1), 0)
        self.assertEqual(pick([1, 3], 1), 1)

    def test_zero_weight_first(self):
        self.assertEqual(buggy_pick([0, 5], 0), 0)
        self.assertEqual(pick([0, 5], 0), 1)

    def test_zero_weights_in_middle(self):
        self.assertEqual(buggy_pick([2, 0, 0, 3], 2), 0)
        self.assertEqual(pick([2, 0, 0, 3], 2), 3)

    def test_empty(self):
        self.assertEqual(buggy_pick([], 0), 0)
        with self.assertRaises(ValueError):
            pick([], 0)

    def test_all_zero(self):
        self.assertEqual(buggy_pick([0, 0], 0), 0)
        with self.assertRaises(ValueError):
            pick([0, 0], 0)

    def test_negative_weight(self):
        self.assertEqual(buggy_pick([3, -1, 2], 2), 0)
        with self.assertRaises(ValueError):
            pick([3, -1, 2], 2)

    def test_r_out_of_range(self):
        self.assertEqual(buggy_pick([4], 4), 0)
        with self.assertRaises(ValueError):
            pick([4], 4)
        with self.assertRaises(ValueError):
            pick([4], -1)

    def test_buggy_distribution_skew(self):
        # randint(0, 2) gives r in {0, 1, 2}, and the snippet maps them to 0, 0 and 1.
        dist = buggy_pick_distribution([1, 1])
        self.assertAlmostEqual(dist[0], 2 / 3)
        self.assertAlmostEqual(dist[1], 1 / 3)
        self.assertEqual(exact_distribution([1, 1]), [0.5, 0.5])


class TestCorrectPick(unittest.TestCase):
    def test_single(self):
        self.assertEqual(pick([1], 0), 0)
        self.assertEqual(pick([7], 6), 0)

    def test_ties_equal_weights(self):
        self.assertEqual([pick([2, 2, 2], r) for r in range(6)], [0, 0, 1, 1, 2, 2])

    def test_trailing_zero_never_picked(self):
        self.assertEqual([pick([1, 2, 0], r) for r in range(3)], [0, 1, 1])

    def test_large_values(self):
        big = 10 ** 18
        w = [big, 1, big]
        self.assertEqual(pick(w, big - 1), 0)
        self.assertEqual(pick(w, big), 1)
        self.assertEqual(pick(w, big + 1), 2)
        self.assertEqual(pick(w, 2 * big), 2)

    def test_prefix_validation(self):
        self.assertEqual(build_prefix([1, 0, 2]), [1, 1, 3])

    def test_exact_distribution_matches_weights(self):
        w = [3, 0, 1, 4]
        self.assertEqual(exact_distribution(w), [x / 8 for x in w])

    def test_picker_class_seeded(self):
        p = WeightedPicker([0, 5, 0, 5], rng=random.Random(7))
        self.assertEqual(p.total, 10)
        seen = {p.pick_random() for _ in range(2000)}
        self.assertEqual(seen, {1, 3})
        self.assertEqual(p.pick_with(5), 3)

    def test_picker_never_out_of_range(self):
        # The buggy caller can draw r == total; the fixed picker cannot.
        rng = random.Random(1)
        p = WeightedPicker([1], rng=rng)
        self.assertTrue(all(p.pick_random() == 0 for _ in range(200)))
        rng2 = random.Random(1)
        draws = [buggy_pick_random([1, 1], rng2) for _ in range(3000)]
        self.assertGreater(draws.count(0), draws.count(1))


class TestRangeSumVariant(unittest.TestCase):
    def test_left_zero_bug(self):
        nums = [5, 1, 2]
        # prefix = [5, 6, 8]; buggy computes prefix[1] - prefix[-1] = 6 - 8
        self.assertEqual(buggy_range_sum(nums, 0, 1), -2)
        self.assertEqual(range_sum(nums, 0, 1), 6)

    def test_reversed_and_out_of_range(self):
        for args in [([1, 2], 1, 0), ([1, 2], 0, 2), ([1, 2], -1, 0), ([], 0, 0)]:
            with self.assertRaises(ValueError):
                range_sum(*args)

    def test_class_matches_function(self):
        nums = [3, -1, 4, 1, -5]
        rs = RangeSum(nums)
        for l in range(5):
            for r in range(l, 5):
                self.assertEqual(rs.query(l, r), range_sum(nums, l, r))
        with self.assertRaises(ValueError):
            rs.query(2, 1)


class TestBugFinder(unittest.TestCase):
    def test_finds_smallest_pick_bug(self):
        hit = first_disagreement(buggy_pick, brute_pick, small_pick_inputs())
        self.assertIsNotNone(hit)
        args, got, want = hit
        # The very first input is the empty list, where buggy returns 0.
        self.assertEqual(args, ([], -1))
        self.assertEqual(got, ("ok", 0))
        self.assertEqual(want, ("raise", "ValueError"))

    def test_finds_boundary_bug_on_valid_inputs(self):
        def valid_only():
            for ws, r in small_pick_inputs(min_w=0):
                if ws and sum(ws) > 0 and 0 <= r < sum(ws):
                    yield ws, r

        hit = first_disagreement(buggy_pick, brute_pick, valid_only())
        self.assertIsNotNone(hit)
        args, got, want = hit
        self.assertEqual(args, ([0, 1], 0))  # zero weight picked
        hits = all_disagreements(buggy_pick, brute_pick, valid_only())
        self.assertIn((([1, 1], 1), ("ok", 0), ("ok", 1)), hits)

    def test_fixed_pick_has_no_disagreement(self):
        self.assertIsNone(first_disagreement(pick, brute_pick, small_pick_inputs()))

    def test_range_bug_found_and_fixed(self):
        hit = first_disagreement(buggy_range_sum, brute_range_sum, small_range_inputs())
        self.assertIsNotNone(hit)
        self.assertIsNone(first_disagreement(range_sum, brute_range_sum, small_range_inputs()))


class TestRandomized(unittest.TestCase):
    def test_pick_matches_brute(self):
        rng = random.Random(20261211)
        for _ in range(3000):
            n = rng.randint(1, 8)
            w = [rng.choice([0, 0, rng.randint(0, 6)]) for _ in range(n)]
            if sum(w) == 0:
                w[rng.randrange(n)] = rng.randint(1, 5)
            r = rng.randrange(sum(w))
            self.assertEqual(pick(w, r), brute_pick(w, r), (w, r))

    def test_range_sum_matches_brute(self):
        rng = random.Random(76)
        for _ in range(2000):
            n = rng.randint(1, 10)
            nums = [rng.randint(-10 ** 9, 10 ** 9) for _ in range(n)]
            l = rng.randrange(n)
            r = rng.randrange(l, n)
            self.assertEqual(range_sum(nums, l, r), brute_range_sum(nums, l, r))


class TestAdversarialReview(unittest.TestCase):
    """Added in adversarial review: length-4 exhaustive check and long zero runs."""

    def test_fixed_pick_exhaustive_length_four(self):
        self.assertIsNone(first_disagreement(pick, brute_pick, small_pick_inputs(max_len=4)))

    def test_long_zero_runs_and_large_n(self):
        w = [0] * 5000 + [1] + [0] * 5000 + [2] + [0] * 5000
        self.assertEqual(pick(w, 0), 5000)
        self.assertEqual(pick(w, 1), 10001)
        self.assertEqual(pick(w, 2), 10001)
        p = WeightedPicker(w, rng=random.Random(3))
        self.assertTrue({p.pick_random() for _ in range(500)} <= {5000, 10001})

    def test_buggy_snippet_returns_last_index_for_r_equal_total(self):
        # randint can draw r == total, and the snippet silently maps it to the last index.
        self.assertEqual(buggy_pick([1, 2, 3], 6), 2)
        with self.assertRaises(ValueError):
            pick([1, 2, 3], 6)


if __name__ == "__main__":
    unittest.main()

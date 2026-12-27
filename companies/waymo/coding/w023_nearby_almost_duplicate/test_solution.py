"""Tests for w023. Run with: practicebank test w023 --target solution"""

import random
import unittest

from solution import (
    find_nearby_similar_pair,
    has_nearby_similar_pair,
    has_nearby_similar_reals,
    has_similar_pair,
)

EXAMPLES = [
    # nums, index_diff, value_diff, expected pair
    ([10, 4, 17, 6, 30], 2, 2, (1, 3)),
    ([2, 8, 14, 2, 8, 14], 2, 5, None),
    ([-1, 1], 1, 1, None),
    ([5, 5], 0, 100, None),
    ([7, 3, 7], 2, 0, (0, 2)),
]


def brute_pair(nums, index_diff, value_diff):
    """Check every pair, smallest j first and then largest i."""
    for j in range(len(nums)):
        for i in range(j - 1, -1, -1):
            if j - i <= index_diff and abs(nums[i] - nums[j]) <= value_diff:
                return i, j
    return None


class IntegerTests(unittest.TestCase):
    def check(self, nums, index_diff, value_diff, expected):
        args = (nums, index_diff, value_diff)
        with self.subTest(args=args):
            self.assertEqual(find_nearby_similar_pair(*args), expected)
            self.assertIs(has_nearby_similar_pair(*args), expected is not None)
            self.assertIs(has_nearby_similar_reals(*args), expected is not None)

    def test_examples(self):
        for case in EXAMPLES:
            self.check(*case)

    def test_short_arrays(self):
        self.check([], 3, 3, None)
        self.check([1], 3, 3, None)

    def test_index_limit_is_inclusive(self):
        self.check([1, 100, 200, 1], 3, 0, (0, 3))
        self.check([1, 100, 200, 1], 2, 0, None)

    def test_value_limit_is_inclusive_on_both_sides(self):
        self.check([10, 13], 1, 3, (0, 1))
        self.check([13, 10], 1, 3, (0, 1))
        self.check([10, 14], 1, 3, None)
        self.check([14, 10], 1, 3, None)

    def test_negative_values_around_zero(self):
        self.check([-1, 1], 1, 2, (0, 1))
        self.check([-3, 3], 1, 5, None)
        self.check([-5, -7], 1, 2, (0, 1))
        self.check([-5, -8], 1, 2, None)

    def test_zero_index_limit_matches_nothing(self):
        self.check([4, 4, 4, 4], 0, 0, None)

    def test_limits_larger_than_the_input(self):
        self.check([-10**9, 10**9], 10**12, 2 * 10**9, (0, 1))
        self.check([-10**9, 10**9], 10**12, 2 * 10**9 - 1, None)

    def test_pair_tie_prefers_largest_first_position(self):
        self.check([0, 4, 2], 2, 2, (1, 2))
        self.check([4, 0, 2], 2, 2, (1, 2))

    def test_expired_value_shares_a_bucket_with_the_new_one(self):
        # Removal must come before the insert, or the new entry is lost.
        self.check([6, 50, 7, 90, 8], 1, 2, None)
        self.check([6, 50, 7, 90, 8, 8], 1, 2, (4, 5))
        self.check([-1, 20, -3, -2], 1, 2, (2, 3))

    def test_values_at_the_limits_of_the_range(self):
        top = 10**9
        self.check([-top, top, -top + 1], 2, 1, (0, 2))
        self.check([-top, top, -top + 1], 1, 1, None)
        self.check([top, -top, top - 1], 2, 0, None)

    def test_input_is_not_changed(self):
        nums = [9, 1, 5]
        find_nearby_similar_pair(nums, 2, 1)
        has_nearby_similar_reals(nums, 2, 1)
        has_similar_pair(nums, 1)
        self.assertEqual(nums, [9, 1, 5])

    def test_random_against_brute_force(self):
        rng = random.Random(23)
        for _ in range(6000):
            span = rng.choice([3, 12, 60])
            nums = [rng.randint(-span, span) for _ in range(rng.randint(0, 12))]
            index_diff, value_diff = rng.randint(0, 13), rng.randint(0, 6)
            expected = brute_pair(nums, index_diff, value_diff)
            self.check(nums, index_diff, value_diff, expected)

    def test_large_inputs_without_a_match(self):
        nums = [3 * ((i * 7919) % 100_000) - 150_000 for i in range(100_000)]
        for index_diff in (1_000, 100_000):
            self.assertFalse(has_nearby_similar_pair(nums, index_diff, 2))
        self.assertFalse(has_nearby_similar_reals(nums, 1_000, 2))


class RealTests(unittest.TestCase):
    def test_examples(self):
        self.assertFalse(has_nearby_similar_reals([0.0, 0.75], 1, 0.5))
        self.assertTrue(has_nearby_similar_reals([0.0, 0.75], 1, 0.75))
        self.assertTrue(has_nearby_similar_reals([0.75, 0.0], 1, 0.75))

    def test_signed_zero_and_overflowing_difference(self):
        self.assertTrue(has_nearby_similar_reals([0.0, -0.0], 1, 0))
        self.assertFalse(has_nearby_similar_reals([-1.7e308, 1.7e308], 1, 1e308))
        # The expired value must leave the window even when zeros compare equal.
        self.assertFalse(has_nearby_similar_reals([0.0, 9.0, -0.0], 1, 0.5))

    def test_random_quarters_against_brute_force(self):
        rng = random.Random(220)
        for _ in range(3000):
            nums = [rng.randint(-60, 60) / 4 for _ in range(rng.randint(0, 10))]
            index_diff, value_diff = rng.randint(0, 11), rng.randint(0, 8) / 4
            expected = brute_pair(nums, index_diff, value_diff) is not None
            self.assertIs(
                has_nearby_similar_reals(nums, index_diff, value_diff),
                expected,
                (nums, index_diff, value_diff),
            )

    def test_invalid_inputs(self):
        nan, inf = float("nan"), float("inf")
        bad = [
            ([1.0, nan], 1, 1.0),
            ([1.0, inf], 1, 1.0),
            ([1, 2.0], 1, 1.0),
            ([True, 2], 1, 1.0),
            (["1"], 1, 1.0),
            ([1.0], -1, 1.0),
            ([1.0], 1.0, 1.0),
            ([1.0], 1, -0.5),
            ([1.0], 1, nan),
            ([1.0], 1, inf),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                has_nearby_similar_reals(*args)


class NoIndexLimitTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertIs(has_similar_pair([2, 8, 14, 2], 0), True)
        self.assertIs(has_similar_pair([2, 8, 14], 5), False)
        self.assertIs(has_similar_pair([2, 8, 14], 6), True)
        self.assertIs(has_similar_pair([], 5), False)
        self.assertIs(has_similar_pair([1], 5), False)

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(2000):
            nums = [rng.randint(-40, 40) for _ in range(rng.randint(0, 9))]
            limit = rng.randint(0, 5)
            expected = brute_pair(nums, len(nums), limit) is not None
            self.assertIs(has_similar_pair(nums, limit), expected)


class ValidationTests(unittest.TestCase):
    def test_bad_limits_and_values(self):
        bad = [
            ([1, 2], -1, 0),
            ([1, 2], 0, -1),
            ([], -1, 0),
            ([1, 2], 1.0, 0),
            ([1, 2], 1, 0.5),
            ([1, 2], True, 0),
            ([1, 2.5], 1, 0),
            ([1, True], 1, 0),
            ([1, 1, "x"], 1, 0),
        ]
        for function in (has_nearby_similar_pair, find_nearby_similar_pair):
            for args in bad:
                with self.subTest(function=function.__name__, args=args):
                    with self.assertRaises(ValueError):
                        function(*args)

    def test_bad_input_without_index_limit(self):
        for args in [([1, 2], -1), ([1, 2], 0.5), ([1, 2.0], 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                has_similar_pair(*args)


if __name__ == "__main__":
    unittest.main()

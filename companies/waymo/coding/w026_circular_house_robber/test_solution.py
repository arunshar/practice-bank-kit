"""Tests for w026. Run with: practicebank test w026 --target solution"""

import functools
import itertools
import random
import unittest

from solution import (
    choose_houses_circle,
    max_loot_circle,
    max_loot_circle_with_gap,
    max_loot_row,
)

CIRCLE_CASES = [
    ([2, 3, 2], 3),  # source example 1
    ([1, 2, 3, 1], 4),  # source example 2
    ([1, 2, 3], 3),  # source example 3
    ([7], 7),
    ([4, 9], 9),
    ([5, 1, 1, 5, 1, 1], 10),
    ([3, 4, 3, 0], 6),
]


def brute_force(nums, gap, ring):
    """Try every subset of houses and return the best allowed total."""
    n = len(nums)
    best = 0
    for mask in range(1 << n):
        chosen = [i for i in range(n) if mask >> i & 1]
        allowed = True
        for a, i in enumerate(chosen):
            for j in chosen[a + 1:]:
                distance = min(j - i, n - j + i) if ring else j - i
                if distance <= gap:
                    allowed = False
        if allowed:
            best = max(best, sum(nums[i] for i in chosen))
    return best


@functools.lru_cache(maxsize=None)
def allowed_sets(n, gap):
    """List every set of ring houses in which all distances are above gap."""
    result = set()
    for size in range(n + 1):
        for chosen in itertools.combinations(range(n), size):
            pairs = itertools.combinations(chosen, 2)
            if all(min(j - i, n - j + i) > gap for i, j in pairs):
                result.add(chosen)
    return result


def brute_force_cached(nums, gap):
    """Return the best ring total over the allowed sets."""
    return max(sum(nums[i] for i in s) for s in allowed_sets(len(nums), gap))


class CircleTests(unittest.TestCase):
    def test_examples(self):
        for nums, expected in CIRCLE_CASES:
            with self.subTest(nums=nums):
                self.assertEqual(max_loot_circle(nums), expected)

    def test_empty(self):
        self.assertEqual(max_loot_circle([]), 0)

    def test_two_houses_in_both_orders(self):
        self.assertEqual(max_loot_circle([9, 4]), 9)
        self.assertEqual(max_loot_circle([4, 9]), 9)

    def test_rich_first_and_last_cannot_both_be_used(self):
        self.assertEqual(max_loot_circle([10, 1, 1, 10]), 11)

    def test_best_choice_needs_the_first_house(self):
        self.assertEqual(max_loot_circle([10, 1, 5, 1]), 15)

    def test_best_choice_needs_the_last_house(self):
        self.assertEqual(max_loot_circle([1, 5, 1, 10]), 15)

    def test_all_zero(self):
        self.assertEqual(max_loot_circle([0, 0, 0, 0]), 0)

    def test_large_ring(self):
        self.assertEqual(max_loot_circle([1] * 100_000), 50_000)
        self.assertEqual(max_loot_circle([1] * 99_999), 49_999)

    def test_input_is_not_changed(self):
        nums = [5, 1, 1, 5, 1, 1]
        max_loot_circle(nums)
        choose_houses_circle(nums)
        max_loot_circle_with_gap(nums, 2)
        max_loot_row(nums)
        self.assertEqual(nums, [5, 1, 1, 5, 1, 1])

    def test_random_against_brute_force(self):
        rng = random.Random(26)
        for _ in range(500):
            nums = [rng.randint(0, 12) for _ in range(rng.randint(0, 9))]
            with self.subTest(nums=nums):
                self.assertEqual(
                    max_loot_circle(nums), brute_force(nums, 1, True)
                )


class RowTests(unittest.TestCase):
    def test_small_cases(self):
        cases = [
            ([], 0),
            ([7], 7),
            ([4, 9], 9),
            ([2, 3, 2], 4),
            ([10, 1, 1, 10], 20),
        ]
        for nums, expected in cases:
            with self.subTest(nums=nums):
                self.assertEqual(max_loot_row(nums), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(27)
        for _ in range(300):
            nums = [rng.randint(0, 12) for _ in range(rng.randint(0, 9))]
            with self.subTest(nums=nums):
                self.assertEqual(
                    max_loot_row(nums), brute_force(nums, 1, False)
                )


class ChooseHousesTests(unittest.TestCase):
    def check_choice(self, nums, expected_total):
        chosen = choose_houses_circle(nums)
        n = len(nums)
        self.assertEqual(chosen, sorted(set(chosen)))
        for index in chosen:
            self.assertTrue(0 <= index < n)
        if n >= 2:
            for index in chosen:
                self.assertNotIn((index + 1) % n, chosen)
        self.assertEqual(sum(nums[i] for i in chosen), expected_total)

    def test_examples(self):
        for nums, expected in CIRCLE_CASES:
            with self.subTest(nums=nums):
                self.check_choice(nums, expected)

    def test_unique_choices(self):
        self.assertEqual(choose_houses_circle([1, 2, 3, 1]), [0, 2])
        self.assertEqual(choose_houses_circle([5, 1, 1, 5, 1, 1]), [0, 3])
        self.assertEqual(choose_houses_circle([1, 5, 1, 10]), [1, 3])
        self.assertEqual(choose_houses_circle([7]), [0])

    def test_empty(self):
        self.assertEqual(choose_houses_circle([]), [])

    def test_random_against_brute_force(self):
        rng = random.Random(28)
        for _ in range(500):
            nums = [rng.randint(0, 6) for _ in range(rng.randint(0, 9))]
            with self.subTest(nums=nums):
                self.check_choice(nums, brute_force(nums, 1, True))


class GapTests(unittest.TestCase):
    def test_distance_equal_to_gap_is_not_allowed(self):
        nums = [5, 1, 1, 5, 1, 1]
        self.assertEqual(max_loot_circle_with_gap(nums, 2), 10)
        self.assertEqual(max_loot_circle_with_gap(nums, 3), 5)

    def test_gap_zero_allows_every_house(self):
        self.assertEqual(max_loot_circle_with_gap([1, 2, 3], 0), 6)
        self.assertEqual(max_loot_circle_with_gap([4], 0), 4)

    def test_gap_larger_than_ring(self):
        self.assertEqual(max_loot_circle_with_gap([1, 2, 3], 50), 3)

    def test_empty(self):
        self.assertEqual(max_loot_circle_with_gap([], 2), 0)

    def test_gap_one_matches_the_base_task(self):
        for nums, expected in CIRCLE_CASES:
            with self.subTest(nums=nums):
                self.assertEqual(max_loot_circle_with_gap(nums, 1), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(29)
        for _ in range(600):
            nums = [rng.randint(0, 12) for _ in range(rng.randint(0, 10))]
            gap = rng.randint(0, 5)
            with self.subTest(nums=nums, gap=gap):
                self.assertEqual(
                    max_loot_circle_with_gap(nums, gap),
                    brute_force(nums, gap, True),
                )


class ExhaustiveTests(unittest.TestCase):
    """Cover every short ring, so ties, zeros and the ring seam are all hit."""

    def test_every_short_ring_and_gap(self):
        for n in range(8):
            for nums in itertools.product((0, 1, 3), repeat=n):
                for gap in range(n // 2 + 2):
                    expected = brute_force_cached(nums, gap)
                    self.assertEqual(
                        max_loot_circle_with_gap(nums, gap), expected, (nums, gap)
                    )
                    if gap == 1:
                        self.assertEqual(max_loot_circle(nums), expected, nums)
                        chosen = choose_houses_circle(nums)
                        self.assertIn(tuple(chosen), allowed_sets(n, 1), nums)
                        self.assertEqual(sum(nums[i] for i in chosen), expected, nums)

    def test_wrap_distance_at_the_gap_limit(self):
        # Houses 1 and 6 are 5 steps apart one way and 3 steps the other way.
        nums = [0, 9, 0, 0, 0, 0, 9, 0]
        self.assertEqual(max_loot_circle_with_gap(nums, 2), 18)
        self.assertEqual(max_loot_circle_with_gap(nums, 3), 9)


class ValidationTests(unittest.TestCase):
    def test_bad_amounts(self):
        functions = [
            max_loot_circle,
            max_loot_row,
            choose_houses_circle,
            lambda nums: max_loot_circle_with_gap(nums, 1),
        ]
        for number, function in enumerate(functions):
            for nums in ([-1], [1, -2, 3], [1, 2.5], [True, 2], ["3"], [None]):
                with self.subTest(function=number, nums=nums):
                    with self.assertRaises(ValueError):
                        function(nums)

    def test_bad_gap(self):
        for gap in (-1, 1.0, True, "1", None):
            with self.subTest(gap=gap):
                with self.assertRaises(ValueError):
                    max_loot_circle_with_gap([1, 2, 3], gap)


if __name__ == "__main__":
    unittest.main()

"""Tests for m064."""

import random
import unittest

from solution import (
    answer_from_text,
    has_subarray_with_sum,
    longest_length_nonnegative,
    longest_subarray_bounds,
    longest_subarray_length,
)


def brute_bounds(nums, target):
    """Try every block. Prefer the longest, then the smallest start."""
    best = None
    for start in range(len(nums)):
        for end in range(start + 1, len(nums) + 1):
            if sum(nums[start:end]) == target:
                if best is None or end - start > best[1] - best[0]:
                    best = (start, end)
    return best


# (nums, target, expected longest length)
CASES = [
    ([1, 2, -1, 4, 0], 3, 3),
    ([1, -1, 5, -2, 3], 3, 4),
    ([1, 2, 3], 7, 0),
    ([1, 2, 3], 0, 0),
    ([2, -2, 5], 0, 2),
]


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(answer_from_text("5 3\n1 2 -1 4 0\n"), "True")
        self.assertIs(has_subarray_with_sum([1, 2, -1, 4, 0], 3), True)

    def test_table_examples(self):
        for nums, target, length in CASES:
            with self.subTest(nums=nums, target=target):
                self.assertIs(has_subarray_with_sum(nums, target), length > 0)
                self.assertEqual(longest_subarray_length(nums, target), length)


class EdgeTests(unittest.TestCase):
    def check(self, nums, target, bounds):
        length = 0 if bounds is None else bounds[1] - bounds[0]
        self.assertIs(has_subarray_with_sum(nums, target), bounds is not None)
        self.assertEqual(longest_subarray_bounds(nums, target), bounds)
        self.assertEqual(longest_subarray_length(nums, target), length)

    def test_empty_list(self):
        self.check([], 0, None)
        self.check([], 5, None)
        self.assertEqual(longest_length_nonnegative([], 0), 0)

    def test_single_element(self):
        self.check([5], 5, (0, 1))
        self.check([5], 0, None)
        self.check([5], -5, None)
        self.check([0], 0, (0, 1))
        self.check([-7], -7, (0, 1))

    def test_empty_block_never_counts(self):
        self.check([1, 1, 1], 0, None)

    def test_block_at_each_end_and_whole_list(self):
        self.check([4, 5, 100], 9, (0, 2))
        self.check([100, 4, 5], 9, (1, 3))
        self.check([4, 5, 6], 15, (0, 3))

    def test_negative_target(self):
        self.check([3, -5, -2, 9], -7, (1, 3))

    def test_repeated_running_sum_keeps_the_longest(self):
        self.check([1, -1, 1, -1, 3], 3, (0, 5))
        self.check([0, 0, 0], 0, (0, 3))

    def test_tie_goes_to_smallest_start(self):
        self.check([1, 2, 9, 2, 1], 3, (0, 2))
        self.check([5, 1, 5], 5, (0, 1))

    def test_noncontiguous_sum_is_rejected(self):
        self.check([1, 10, 2], 3, None)

    def test_large_magnitudes(self):
        self.check([10**9] * 1000, 10**12, (0, 1000))
        self.check([-(10**9)] * 1000, -(10**12), (0, 1000))

    def test_input_is_not_changed(self):
        nums = [3, 0, 2, 1]
        has_subarray_with_sum(nums, 3)
        longest_subarray_bounds(nums, 3)
        longest_subarray_length(nums, 3)
        longest_length_nonnegative(nums, 3)
        self.assertEqual(nums, [3, 0, 2, 1])


class NonnegativeTests(unittest.TestCase):
    def test_zeros_extend_the_block(self):
        self.assertEqual(longest_length_nonnegative([0, 0, 3, 0, 1], 3), 4)
        self.assertEqual(longest_length_nonnegative([0, 0, 5, 0], 0), 2)

    def test_no_match(self):
        self.assertEqual(longest_length_nonnegative([2, 2], 3), 0)
        self.assertEqual(longest_length_nonnegative([4, 5], 0), 0)

    def test_negative_target_gives_zero(self):
        self.assertEqual(longest_length_nonnegative([0, 1, 2], -1), 0)

    def test_negative_value_is_rejected(self):
        for nums, target in (([1, -1], 1), ([-1], -1), ([3, 0, -2], 3)):
            with self.subTest(nums=nums):
                with self.assertRaises(ValueError):
                    longest_length_nonnegative(nums, target)


class TextTests(unittest.TestCase):
    def test_answers(self):
        self.assertEqual(answer_from_text("3 7\n1 2 3"), "False")
        self.assertEqual(answer_from_text("1 -4\n-4\n"), "True")
        self.assertEqual(answer_from_text("  2   +3 \n\n 1\n2 "), "True")

    def test_malformed_text(self):
        bad = [
            "",
            "3",
            "0 0",
            "-1 0",
            "2 3\n1",
            "2 3\n1 2 3",
            "2 3\n1 x",
            "2 3\n1 2.0",
            "1 1_0\n10",
            "1 \u0663\n3",  # An Arabic-Indic digit three.
            "1 -\n3",
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    answer_from_text(text)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(64)
        for _ in range(4000):
            nums = [rng.randint(-4, 4) for _ in range(rng.randint(0, 10))]
            target = rng.randint(-8, 8)
            expected = brute_bounds(nums, target)
            length = 0 if expected is None else expected[1] - expected[0]
            self.assertIs(
                has_subarray_with_sum(nums, target), expected is not None
            )
            self.assertEqual(longest_subarray_bounds(nums, target), expected)
            self.assertEqual(longest_subarray_length(nums, target), length)

    def test_nonnegative_against_brute_force(self):
        rng = random.Random(65)
        for _ in range(4000):
            nums = [rng.randint(0, 3) for _ in range(rng.randint(0, 10))]
            target = rng.randint(-1, 9)
            expected = brute_bounds(nums, target)
            length = 0 if expected is None else expected[1] - expected[0]
            self.assertEqual(longest_length_nonnegative(nums, target), length)


class ScaleTests(unittest.TestCase):
    def test_maximum_size(self):
        n = 200_000
        # Every value is even, so an odd target cannot be reached.
        rng = random.Random(66)
        nums = [2 * rng.randint(-(10**8), 10**8) for _ in range(n)]
        self.assertIs(has_subarray_with_sum(nums, 1), False)
        self.assertEqual(longest_subarray_length(nums, 1), 0)
        self.assertEqual(longest_subarray_length(nums, sum(nums)), n)
        self.assertEqual(longest_length_nonnegative([1] * n, n // 2), n // 2)


class AdversarialTests(unittest.TestCase):
    def test_running_sum_returns_to_an_old_value(self):
        # The sum 1 appears after 1, 3 and 5 elements. Only the first counts.
        nums = [1, 4, -4, 7, -7, 2]
        self.assertEqual(longest_subarray_bounds(nums, 2), (1, 6))
        self.assertEqual(longest_subarray_bounds(nums, 0), (1, 5))

    def test_ties_with_target_zero(self):
        self.assertEqual(longest_subarray_bounds([3, -3, 5, 6, -6], 0), (0, 2))
        self.assertEqual(longest_subarray_bounds([4, 0, 5, 0], 0), (1, 2))

    def test_other_digits_are_rejected_in_every_place(self):
        for text in ("\uff11 3\n3", "1 3\n\uff13", "1 3\n\u00b3", "1 3\n\u0969"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                answer_from_text(text)

    def test_full_size_zeros_and_limits(self):
        n = 200_000
        self.assertIs(has_subarray_with_sum([0] * n, 1), False)
        self.assertEqual(longest_subarray_bounds([0] * n, 0), (0, n))
        self.assertEqual(longest_length_nonnegative([0] * n, 0), n)
        text = "%d %d\n%s" % (n, -(10**14), " ".join(["-1000000000"] * n))
        self.assertEqual(answer_from_text(text), "True")

    def test_window_larger_than_target_by_one_element(self):
        self.assertEqual(longest_length_nonnegative([9, 0, 0, 9], 0), 2)
        self.assertEqual(longest_length_nonnegative([1, 0, 1, 0, 1], 2), 4)


if __name__ == "__main__":
    unittest.main()

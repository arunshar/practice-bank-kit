import random
import unittest
from itertools import combinations, count

from solution import (
    count_longest,
    largest_increasing_sum,
    lengths_ending_at_each,
    lis_length,
    lis_length_dp,
    longest_increasing_subsequence,
    longest_non_decreasing_length,
    reaches_length,
)

EXAMPLES = [
    ([4, 1, 6, 2, 3, 8, 5], 4),
    ([1, 9, 2, 8, 3, 7], 4),
    ([3, 5, 6, 2, 1], 3),
    ([-3, -1, -2, 0], 3),
    ([9, 7, 4], 1),
    ([5, 5, 5], 1),
    ([3, 5, 5, 6, 2, 2, 1], 3),
    ([], 0),
]


def is_strict(values):
    return all(a < b for a, b in zip(values, values[1:]))


def is_non_decreasing(values):
    return all(a <= b for a, b in zip(values, values[1:]))


def all_choices(nums):
    """Every choice of positions, as tuples of indices."""
    for size in range(len(nums) + 1):
        yield from combinations(range(len(nums)), size)


def brute(nums):
    """Try every choice of positions and collect the answer to each problem."""
    strict = []
    loose_length = 0
    ending = [0] * len(nums)
    for positions in all_choices(nums):
        values = [nums[p] for p in positions]
        if is_non_decreasing(values):
            loose_length = max(loose_length, len(values))
        if is_strict(values):
            strict.append(values)
            if positions:
                ending[positions[-1]] = max(ending[positions[-1]], len(values))
    longest = max(len(values) for values in strict)
    return {
        "length": longest,
        "loose": loose_length,
        "ending": ending,
        "count": sum(len(values) == longest for values in strict),
        "sum": max(sum(values) for values in strict),
    }


def is_subsequence(part, whole):
    remaining = iter(whole)
    return all(any(value == other for other in remaining) for value in part)


class BaseProblemTests(unittest.TestCase):
    def test_examples_with_both_solutions(self):
        for nums, expected in EXAMPLES:
            with self.subTest(nums=nums):
                self.assertEqual(lis_length(nums), expected)
                self.assertEqual(lis_length_dp(nums), expected)

    def test_single_value(self):
        self.assertEqual(lis_length([7]), 1)
        self.assertEqual(lis_length_dp([7]), 1)

    def test_equal_values_never_extend(self):
        self.assertEqual(lis_length([1, 2, 2, 3]), 3)
        self.assertEqual(lis_length_dp([1, 2, 2, 3]), 3)

    def test_zero_between_negative_and_positive_values(self):
        for solve in (lis_length, lis_length_dp):
            self.assertEqual(solve([0, -1, 0, 1, 0]), 3)
            self.assertEqual(solve([0, 0]), 1)
            self.assertEqual(solve([-5]), 1)

    def test_best_choice_ends_before_the_last_value(self):
        for solve in (lis_length, lis_length_dp):
            self.assertEqual(solve([1, 2, 0]), 2)
            self.assertEqual(solve([2, 5, 3, 7, 11, 1, 1]), 4)

    def test_large_magnitudes(self):
        nums = [-(10**30), 0, 10**30, 10**30 + 1]
        self.assertEqual(lis_length(nums), 4)
        self.assertEqual(lis_length_dp(nums), 4)

    def test_solutions_agree_at_the_standard_limit(self):
        rng = random.Random(65)
        nums = [rng.randint(-10_000, 10_000) for _ in range(2500)]
        self.assertEqual(lis_length(nums), lis_length_dp(nums))

    def test_fast_solution_on_long_sorted_input(self):
        size = 100_000
        self.assertEqual(lis_length(range(size)), size)
        self.assertEqual(lis_length(range(size, 0, -1)), 1)


class AdversarialTests(unittest.TestCase):
    def test_smaller_and_equal_values_at_every_slot(self):
        for solve in (lis_length, lis_length_dp):
            # Each later value equals or undercuts an earlier one.
            self.assertEqual(solve([0, 8, 4, 4, 0, 0, -1, 8]), 3)
            self.assertEqual(solve([2, 2, 2, 3, 3, 2]), 2)
            self.assertEqual(solve([10, 9, 2, 5, 3, 7, 101, 18]), 4)

    def test_long_runs_of_ties_and_a_one_pass_stream(self):
        self.assertEqual(lis_length([0] * 100_000), 1)
        stream = (v for value in range(-3, 3) for v in (value, value))
        self.assertTrue(reaches_length(stream, 6))
        self.assertEqual(list(stream), [2])  # Only the last copy is unread.


class VariantTests(unittest.TestCase):
    def check_subsequence(self, nums, expected_length):
        result = longest_increasing_subsequence(nums)
        self.assertEqual(len(result), expected_length)
        self.assertTrue(is_strict(result))
        self.assertTrue(is_subsequence(result, nums))

    def test_returned_values(self):
        for nums, expected in EXAMPLES:
            with self.subTest(nums=nums):
                self.check_subsequence(nums, expected)

    def test_returned_values_when_tails_is_not_a_subsequence(self):
        # The tails list ends as [1, 5, 6], which is not a subsequence.
        self.assertEqual(longest_increasing_subsequence([3, 5, 6, 2, 1]), [3, 5, 6])

    def test_returned_values_on_long_input(self):
        size = 50_000  # Far above the default recursion limit.
        self.assertEqual(
            longest_increasing_subsequence(range(size)), list(range(size))
        )

    def test_non_decreasing(self):
        self.assertEqual(longest_non_decreasing_length([5, 5, 5]), 3)
        self.assertEqual(longest_non_decreasing_length([2, 1, 2, 2, 1]), 3)
        self.assertEqual(longest_non_decreasing_length([3, 2, 1]), 1)
        self.assertEqual(longest_non_decreasing_length([]), 0)

    def test_dry_run_with_repeated_values(self):
        nums = [3, 5, 5, 6, 2, 2, 1]
        self.assertEqual(lengths_ending_at_each(nums), [1, 2, 2, 3, 1, 1, 1])
        self.assertEqual(longest_increasing_subsequence(nums), [3, 5, 6])
        self.assertEqual(count_longest(nums), 2)

    def test_lengths_ending_at_each(self):
        self.assertEqual(
            lengths_ending_at_each([4, 1, 6, 2, 3, 8, 5]), [1, 1, 2, 2, 3, 4, 4]
        )
        self.assertEqual(lengths_ending_at_each([5, 5, 5]), [1, 1, 1])
        self.assertEqual(lengths_ending_at_each([]), [])

    def test_count(self):
        self.assertEqual(count_longest([4, 1, 6, 2, 3, 8, 5]), 2)
        self.assertEqual(count_longest([5, 5, 5]), 3)
        self.assertEqual(count_longest([1, 2, 2, 3]), 2)
        self.assertEqual(count_longest([]), 1)

    def test_largest_sum(self):
        self.assertEqual(largest_increasing_sum([1, 2, 40, 3, 4]), 43)
        self.assertEqual(largest_increasing_sum([5, 5, 5]), 5)
        self.assertEqual(largest_increasing_sum([-4, 3]), 3)
        self.assertEqual(largest_increasing_sum([-4, -2]), 0)
        self.assertEqual(largest_increasing_sum([]), 0)

    def test_reaches_length(self):
        self.assertTrue(reaches_length([3, 5, 6, 2, 1], 3))
        self.assertFalse(reaches_length([3, 5, 6, 2, 1], 4))
        self.assertFalse(reaches_length([5, 5, 5], 2))
        self.assertFalse(reaches_length([], 1))
        self.assertTrue(reaches_length([], 0))

    def test_reaches_length_stops_early(self):
        stream = count()  # An endless stream: 0, 1, 2, ...
        self.assertTrue(reaches_length(stream, 0))
        self.assertEqual(next(stream), 0)  # k = 0 read nothing.
        self.assertTrue(reaches_length(stream, 3))
        self.assertEqual(next(stream), 4)  # k = 3 read exactly 1, 2 and 3.

    def test_reaches_length_rejects_negative_k(self):
        with self.assertRaises(ValueError):
            reaches_length([1, 2], -1)


class RandomizedTests(unittest.TestCase):
    def test_everything_against_brute_force(self):
        rng = random.Random(20260)
        for _ in range(600):
            size = rng.randint(0, 9)
            spread = rng.choice([1, 3, 12])  # A small spread gives many ties.
            nums = [rng.randint(-spread, spread) for _ in range(size)]
            original = list(nums)
            expected = brute(nums)
            with self.subTest(nums=nums):
                self.assertEqual(lis_length(nums), expected["length"])
                self.assertEqual(lis_length_dp(nums), expected["length"])
                self.assertEqual(
                    longest_non_decreasing_length(nums), expected["loose"]
                )
                self.assertEqual(lengths_ending_at_each(nums), expected["ending"])
                self.assertEqual(count_longest(nums), expected["count"])
                self.assertEqual(largest_increasing_sum(nums), expected["sum"])
                chosen = longest_increasing_subsequence(nums)
                self.assertEqual(len(chosen), expected["length"])
                self.assertTrue(is_strict(chosen))
                self.assertTrue(is_subsequence(chosen, nums))
                for k in range(size + 2):
                    self.assertEqual(reaches_length(nums, k), k <= expected["length"])
                self.assertEqual(nums, original)  # The input did not change.


if __name__ == "__main__":
    unittest.main()

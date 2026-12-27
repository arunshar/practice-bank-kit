"""Tests for b092: Wiggle sort. Run: practicebank test b092 --target solution"""

import random
import unittest
from collections import Counter
from itertools import combinations_with_replacement, count, islice, permutations

from solution import (
    is_wiggle,
    kth_smallest,
    wiggle_sort,
    wiggle_sort_by_sorting,
    wiggle_sort_strict,
    wiggle_sort_strict_linear,
    wiggle_stream,
)


def follows_rule(nums, strict=False, peak_first=False):
    """Independent checker, written with signs so it shares no code."""
    sign = -1 if peak_first else 1
    for left, right in zip(nums, nums[1:]):
        step = sign * (right - left)
        if step < 0 or (strict and step == 0):
            return False
        sign = -sign
    return True


def brute_force(nums, strict=False):
    """Try every order and return the first valid one, or None."""
    for order in permutations(nums):
        if follows_rule(order, strict):
            return list(order)
    return None


class CheckerTests(unittest.TestCase):
    def test_literal_cases(self):
        self.assertTrue(is_wiggle([]))
        self.assertTrue(is_wiggle([4], strict=True))
        self.assertTrue(is_wiggle([1, 2, 1]))
        self.assertFalse(is_wiggle([2, 1]))
        self.assertTrue(is_wiggle([2, 1], peak_first=True))
        self.assertTrue(is_wiggle([2, 2, 2]))
        self.assertFalse(is_wiggle([2, 2], strict=True))
        self.assertFalse(is_wiggle([1, 3, 3], strict=True))
        self.assertFalse(is_wiggle([1, 2, 3]))

    def test_matches_independent_checker(self):
        for length in range(6):
            for values in combinations_with_replacement(range(3), length):
                for order in set(permutations(values)):
                    for strict in (False, True):
                        for peak in (False, True):
                            self.assertEqual(
                                is_wiggle(order, strict, peak),
                                follows_rule(order, strict, peak),
                            )


class NonStrictTests(unittest.TestCase):
    def test_example_1(self):
        nums = [7, 2, 9, 4, 4, 1]
        self.assertIsNone(wiggle_sort(nums))
        self.assertEqual(nums, [2, 9, 4, 7, 1, 4])

    def test_example_2_all_equal(self):
        nums = [5, 5, 5]
        wiggle_sort(nums)
        self.assertEqual(nums, [5, 5, 5])

    def test_example_3_sorted_input(self):
        nums = [1, 2, 3, 4, 5]
        wiggle_sort(nums)
        self.assertEqual(nums, [1, 3, 2, 5, 4])

    def test_empty_single_and_pair(self):
        for given, expected in (([], []), ([8], [8]), ([2, 1], [1, 2]), ([1, 2], [1, 2])):
            nums = list(given)
            wiggle_sort(nums)
            self.assertEqual(nums, expected)

    def test_negative_values_and_strings(self):
        nums = [0, -3, -3, 2, -7]
        wiggle_sort(nums)
        self.assertTrue(follows_rule(nums))
        words = ["pear", "apple", "fig"]
        wiggle_sort(words)
        self.assertEqual(words, ["apple", "pear", "fig"])

    def test_equal_pair_is_not_swapped(self):
        # 1 and 1.0 compare equal, so their types reveal a needless swap.
        nums = [1, 1.0, 1]
        wiggle_sort(nums)
        self.assertEqual([type(x) for x in nums], [int, float, int])

    def test_peak_first(self):
        nums = [1, 2, 3, 4, 5]
        wiggle_sort(nums, peak_first=True)
        self.assertEqual(nums, [2, 1, 4, 3, 5])

    def test_uses_n_minus_1_comparisons(self):
        counter = [0]

        class Counted:
            def __init__(self, value):
                self.value = value

            def __lt__(self, other):
                counter[0] += 1
                return self.value < other.value

            def __gt__(self, other):
                counter[0] += 1
                return self.value > other.value

        rng = random.Random(1)
        nums = [Counted(rng.randint(0, 50)) for _ in range(200)]
        wiggle_sort(nums)
        self.assertEqual(counter[0], 199)
        self.assertTrue(follows_rule([x.value for x in nums]))

    def test_random_against_brute_force(self):
        rng = random.Random(92)
        for _ in range(600):
            original = [rng.randint(-3, 3) for _ in range(rng.randint(0, 7))]
            # The brute force shows that a non-strict answer exists.
            self.assertIsNotNone(brute_force(original))
            for peak in (False, True):
                nums = list(original)
                wiggle_sort(nums, peak_first=peak)
                self.assertTrue(follows_rule(nums, peak_first=peak), (original, nums))
                self.assertEqual(Counter(nums), Counter(original))
            nums = list(original)
            wiggle_sort_by_sorting(nums)
            self.assertTrue(follows_rule(nums), (original, nums))
            self.assertEqual(Counter(nums), Counter(original))


class StreamTests(unittest.TestCase):
    def test_same_output_as_in_place(self):
        rng = random.Random(5)
        for _ in range(300):
            original = [rng.randint(0, 5) for _ in range(rng.randint(0, 12))]
            nums = list(original)
            wiggle_sort(nums)
            self.assertEqual(list(wiggle_stream(iter(original))), nums)

    def test_equal_values_keep_their_order(self):
        output = list(wiggle_stream([1, 1.0, 1]))
        self.assertEqual([type(x) for x in output], [int, float, int])

    def test_reads_only_one_value_ahead(self):
        consumed = []

        def source():
            for value in [3, 1, 2, 9]:
                consumed.append(value)
                yield value

        stream = wiggle_stream(source())
        self.assertEqual(next(stream), 1)
        self.assertEqual(consumed, [3, 1])


class StrictTests(unittest.TestCase):
    solvers = (wiggle_sort_strict, wiggle_sort_strict_linear)

    def test_example_4(self):
        nums = [2, 2, 3, 1]
        wiggle_sort_strict(nums)
        self.assertEqual(nums, [2, 3, 1, 2])

    def test_greedy_pass_does_not_solve_the_strict_rule(self):
        nums = [1, 2, 2, 3]
        wiggle_sort(nums)
        self.assertEqual(nums, [1, 2, 2, 3])
        self.assertFalse(follows_rule(nums, strict=True))
        for solve in self.solvers:
            nums = [1, 2, 2, 3]
            solve(nums)
            self.assertEqual(nums, [2, 3, 1, 2])

    def test_sorted_interleave_literal(self):
        nums = [1, 2, 3, 4, 5]
        wiggle_sort_strict(nums)
        self.assertEqual(nums, [3, 5, 2, 4, 1])

    def test_repeated_minimum_may_fill_every_valley(self):
        for solve in self.solvers:
            nums = [1, 1, 6, 1, 4]
            solve(nums)
            self.assertEqual(nums[0::2], [1, 1, 1])
            self.assertEqual(sorted(nums[1::2]), [4, 6])

    def test_no_arrangement_raises(self):
        for bad in ([5, 5], [2, 1, 2], [1, 2, 2, 2], [1, 2, 2, 2, 3], [1, 1, 1, 2]):
            for solve in self.solvers:
                nums = list(bad)
                with self.assertRaises(ValueError):
                    solve(nums)
                self.assertEqual(Counter(nums), Counter(bad))
            nums = list(bad)
            with self.assertRaises(ValueError):
                wiggle_sort_strict(nums)
            self.assertEqual(nums, bad)

    def test_empty_and_single(self):
        for solve in self.solvers:
            for given in ([], [3]):
                nums = list(given)
                solve(nums)
                self.assertEqual(nums, given)

    def test_every_small_multiset_against_brute_force(self):
        rng = random.Random(920)
        for length in range(8):
            for values in combinations_with_replacement(range(4), length):
                possible = brute_force(values, strict=True) is not None
                for solve in self.solvers:
                    nums = list(values)
                    rng.shuffle(nums)
                    given = list(nums)
                    if possible:
                        solve(nums)
                        self.assertTrue(follows_rule(nums, strict=True), (given, nums))
                    else:
                        with self.assertRaises(ValueError, msg=str(given)):
                            solve(nums)
                    self.assertEqual(Counter(nums), Counter(values))

    def test_large_input(self):
        rng = random.Random(7)
        for size in (20000, 20001):
            original = [rng.randint(0, 9) for _ in range(size)]
            for solve in self.solvers:
                nums = list(original)
                solve(nums)
                self.assertTrue(follows_rule(nums, strict=True))
                self.assertEqual(Counter(nums), Counter(original))


class KthSmallestTests(unittest.TestCase):
    def test_against_sorting(self):
        rng = random.Random(3)
        for _ in range(300):
            nums = [rng.randint(-4, 4) for _ in range(rng.randint(1, 12))]
            for k in range(len(nums)):
                self.assertEqual(kth_smallest(list(nums), k, rng), sorted(nums)[k])

    def test_rank_out_of_range_raises(self):
        for nums, k in (([1, 2], -1), ([1, 2], 2), ([], 0)):
            # Check the message, because random.randint also raises ValueError.
            with self.assertRaisesRegex(ValueError, "k must be in"):
                kth_smallest(list(nums), k)


class AdversarialTests(unittest.TestCase):
    def test_strict_boundary_on_the_number_of_copies(self):
        # Put the frequent value at the bottom, in the middle and at the top.
        for size in range(2, 14):
            peaks = size // 2
            for copies in range(1, size + 1):
                others = size - copies
                layouts = {
                    "minimum": [0] * copies + list(range(1, others + 1)),
                    "middle": [0] * copies + [-1 - i if i % 2 else 1 + i for i in range(others)],
                    "maximum": [0] * copies + list(range(-others, 0)),
                }
                for place, original in layouts.items():
                    lowest = min(original) == 0
                    possible = copies <= peaks or (
                        size % 2 == 1 and copies == peaks + 1 and lowest)
                    for solve in (wiggle_sort_strict, wiggle_sort_strict_linear):
                        with self.subTest(size=size, copies=copies, place=place,
                                          solve=solve.__name__):
                            nums = list(original)
                            if possible:
                                solve(nums)
                                self.assertTrue(follows_rule(nums, strict=True), nums)
                            else:
                                with self.assertRaises(ValueError):
                                    solve(nums)
                            self.assertEqual(Counter(nums), Counter(original))

    def test_stream_without_an_end(self):
        prefix = list(islice(wiggle_stream(count()), 1001))
        self.assertTrue(follows_rule(prefix))
        self.assertEqual(prefix[:5], [0, 2, 1, 4, 3])

    def test_unlucky_pivots_still_give_the_right_answer(self):
        class LowestIndex(random.Random):
            def randint(self, low, high):
                return low

        nums = list(range(300))
        self.assertEqual(kth_smallest(nums, 299, LowestIndex()), 299)
        self.assertEqual(sorted(nums), list(range(300)))
        nums = list(range(301, 0, -1))
        wiggle_sort_strict_linear(nums, LowestIndex())
        self.assertTrue(follows_rule(nums, strict=True))


if __name__ == "__main__":
    unittest.main()

"""Tests for b046. The brute force below is the reference answer."""

import random
import unittest

from solution import (
    RunningSmallerCounter,
    count_at_most_after,
    count_inversions,
    count_smaller_after,
    count_smaller_after_merge,
    count_smaller_within,
    solve_text,
)


def brute_smaller(nums, k=None):
    """Compare every pair, and look at most k places ahead when k is given."""
    n = len(nums)
    reach = n if k is None else k
    return [
        sum(1 for j in range(i + 1, min(n, i + reach + 1)) if nums[j] < nums[i])
        for i in range(n)
    ]


def brute_at_most(nums):
    return [sum(1 for later in nums[i + 1:] if later <= nums[i]) for i in range(len(nums))]


# The first row is the source example. The other rows are additions.
EXAMPLES = [
    ([5, 2, 6, 1], [2, 1, 1, 0]),
    ([7], [0]),
    ([2, 2, 2], [0, 0, 0]),
    ([-1, -1, -2], [1, 1, 0]),
    ([1, 2, 3, 4], [0, 0, 0, 0]),
    ([4, 3, 2, 1], [3, 2, 1, 0]),
    ([10000, -10000, 0, -10000], [3, 0, 1, 0]),
]


class BaseProblem(unittest.TestCase):
    methods = (count_smaller_after, count_smaller_after_merge)

    def check(self, nums, expected):
        for method in self.methods:
            with self.subTest(method=method.__name__, nums=nums[:12]):
                self.assertEqual(method(nums), expected)

    def test_examples(self):
        for nums, expected in EXAMPLES:
            self.check(nums, expected)

    def test_empty(self):
        self.check([], [])

    def test_equal_values_do_not_count(self):
        self.check([3, 1, 3, 1, 3], [2, 0, 1, 0, 0])

    def test_values_outside_the_stated_limits(self):
        self.check([10**12, -(10**12), 5], [2, 0, 0])

    def test_input_is_not_changed(self):
        nums = [5, 2, 6, 1]
        self.check(nums, [2, 1, 1, 0])
        self.assertEqual(nums, [5, 2, 6, 1])

    def test_tuple_input(self):
        self.check((5, 2, 6, 1), [2, 1, 1, 0])

    def test_every_short_array(self):
        # All arrays of length 0 to 5 over three values cover every tie pattern.
        arrays = [[]]
        for _ in range(5):
            arrays += [a + [v] for a in arrays for v in (-1, 0, 1) if len(a) < 5]
        unique = {tuple(a) for a in arrays}
        self.assertEqual(len(unique), sum(3**length for length in range(6)))
        for array in unique:
            self.check(array, brute_smaller(array))

    def test_random_against_brute_force(self):
        rng = random.Random(46)
        for _ in range(500):
            spread = rng.choice([1, 3, 20, 10000])
            nums = [rng.randint(-spread, spread) for _ in range(rng.randint(0, 40))]
            self.check(nums, brute_smaller(nums))

    def test_lengths_around_powers_of_two(self):
        # The last block of the merge sort is short or alone at these lengths.
        for n in (7, 8, 9, 15, 16, 17, 31, 32, 33):
            self.check(list(range(n, 0, -1)), list(range(n - 1, -1, -1)))
            self.check([0] * (n - 1) + [-1], [1] * (n - 1) + [0])

    def test_descending_run(self):
        n = 3000
        self.check(list(range(n, 0, -1)), list(range(n - 1, -1, -1)))

    def test_largest_size(self):
        rng = random.Random(4600)
        nums = [rng.randint(-10000, 10000) for _ in range(100000)]
        expected = count_smaller_after_merge(nums)
        self.assertEqual(count_smaller_after(nums), expected)
        for i in (0, 1, 50000, 99998, 99999):
            self.assertEqual(expected[i], sum(1 for v in nums[i + 1:] if v < nums[i]))


class Inversions(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(count_inversions([]), 0)
        self.assertEqual(count_inversions([5, 2, 6, 1]), 4)
        self.assertEqual(count_inversions([2, 2, 2]), 0)
        self.assertEqual(count_inversions([4, 3, 2, 1]), 6)

    def test_random(self):
        rng = random.Random(1)
        for _ in range(200):
            nums = [rng.randint(-5, 5) for _ in range(rng.randint(0, 30))]
            self.assertEqual(count_inversions(nums), sum(brute_smaller(nums)))


class AtMost(unittest.TestCase):
    def test_equal_values_count(self):
        self.assertEqual(count_at_most_after([2, 2, 2]), [2, 1, 0])
        self.assertEqual(count_at_most_after([5, 2, 6, 1]), [2, 1, 1, 0])
        self.assertEqual(count_at_most_after([]), [])

    def test_random(self):
        rng = random.Random(2)
        for _ in range(200):
            nums = [rng.randint(-5, 5) for _ in range(rng.randint(0, 30))]
            self.assertEqual(count_at_most_after(nums), brute_at_most(nums))


class Within(unittest.TestCase):
    def test_window_edges(self):
        nums = [4, 3, 2, 1]
        self.assertEqual(count_smaller_within(nums, 0), [0, 0, 0, 0])
        self.assertEqual(count_smaller_within(nums, 1), [1, 1, 1, 0])
        self.assertEqual(count_smaller_within(nums, 2), [2, 2, 1, 0])
        self.assertEqual(count_smaller_within(nums, 3), [3, 2, 1, 0])
        self.assertEqual(count_smaller_within(nums, 99), [3, 2, 1, 0])
        self.assertEqual(count_smaller_within([], 2), [])

    def test_equal_values_do_not_count(self):
        self.assertEqual(count_smaller_within([2, 2, 1, 2], 2), [1, 1, 0, 0])

    def test_equal_value_leaves_the_window_once(self):
        # Two copies of 1 are in play, and only the copy that left may be subtracted.
        self.assertEqual(count_smaller_within([5, 1, 1, 5, 1], 2), [2, 0, 0, 1, 0])
        self.assertEqual(count_smaller_within([5, 1, 1, 5, 1], 10**18), [3, 0, 0, 1, 0])

    def test_negative_k(self):
        with self.assertRaises(ValueError):
            count_smaller_within([1, 2], -1)

    def test_random(self):
        rng = random.Random(3)
        for _ in range(400):
            nums = [rng.randint(-5, 5) for _ in range(rng.randint(0, 25))]
            k = rng.randint(0, 27)
            self.assertEqual(count_smaller_within(nums, k), brute_smaller(nums, k))


class Running(unittest.TestCase):
    def test_right_to_left_gives_the_base_answer(self):
        counter = RunningSmallerCounter(-10000, 10000)
        self.assertEqual([counter.push(v) for v in [1, 6, 2, 5]], [0, 1, 1, 2])

    def test_both_ends_of_the_range(self):
        counter = RunningSmallerCounter(-2, 2)
        self.assertEqual([counter.push(v) for v in [-2, 2, -2, 2]], [0, 1, 0, 2])

    def test_one_value_range(self):
        counter = RunningSmallerCounter(7, 7)
        self.assertEqual([counter.push(7), counter.push(7)], [0, 0])

    def test_value_outside_the_range(self):
        counter = RunningSmallerCounter(-2, 2)
        for value in (-3, 3, -100):
            with self.subTest(value=value), self.assertRaises(ValueError):
                counter.push(value)
        # A rejected value must leave no trace.
        self.assertEqual(counter.push(2), 0)

    def test_empty_range(self):
        with self.assertRaises(ValueError):
            RunningSmallerCounter(3, 2)

    def test_random(self):
        rng = random.Random(4)
        for _ in range(200):
            nums = [rng.randint(-5, 5) for _ in range(rng.randint(0, 30))]
            counter = RunningSmallerCounter(-5, 5)
            backwards = [counter.push(v) for v in reversed(nums)]
            self.assertEqual(backwards[::-1], brute_smaller(nums))


class TextFormat(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve_text("4\n5 2 6 1\n"), "2 1 1 0")

    def test_one_value(self):
        self.assertEqual(solve_text("1\n-10000"), "0")

    def test_short_negative_values_and_negative_zero(self):
        # -0 equals 0, so neither of them counts the other.
        self.assertEqual(solve_text("4\n0 -0 -5 -0"), "1 1 0 0")

    def test_any_whitespace(self):
        self.assertEqual(solve_text("  3\t2\r\n\n1 0  "), "2 1 0")

    def test_bad_input(self):
        bad = [
            "",  # no n
            "0",  # n is below 1
            "-1\n5",  # n is negative
            "3\n1 2",  # one value is missing
            "2\n1 2 3",  # one value is extra
            "2\n1 x",
            "2\n1 -",
            "2\n1 --2",
            "2\n1 +2",
            "2\n1 2.0",
            "2\n1 1_0",
            "2\n1 \u0663",  # an Arabic-Indic digit
            "2\n1 \u00b2",  # a superscript two
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_text(text)


if __name__ == "__main__":
    unittest.main()

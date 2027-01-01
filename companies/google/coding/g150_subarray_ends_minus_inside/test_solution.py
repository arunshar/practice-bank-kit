"""Tests for g150. Run with: practicebank test g150 --target solution"""

import random
import unittest

from solution import (
    EndScoreStream,
    RangeEndScore,
    best_end_indices,
    best_end_indices_max_length,
    max_end_score,
)


def score_of(nums, left, right):
    """The definition, written out literally."""
    return nums[left] + nums[right] - sum(nums[left + 1:right])


def brute(nums, k=None):
    """Return (score, [L, R]) with the smallest L, then the smallest R, on ties."""
    best = None
    n = len(nums)
    for left in range(n):
        for right in range(left + 1, n):
            if k is not None and right - left + 1 > k:
                break
            s = score_of(nums, left, right)
            if best is None or s > best[0]:
                best = (s, [left, right])
    return best if best is not None else (0, [])


class TestBase(unittest.TestCase):
    def check(self, nums, score, indices):
        self.assertEqual(max_end_score(nums), score)
        self.assertEqual(best_end_indices(nums), indices)

    def test_reported_example(self):
        self.check([3, 1, 2, 5, 4], 9, [3, 4])

    def test_negative_inside_helps(self):
        self.check([4, -3, -2, 1], 10, [0, 3])

    def test_every_score_negative(self):
        self.check([-3, -1, -2], -3, [1, 2])
        self.check([-4, -9], -13, [0, 1])

    def test_all_negative_with_positive_score(self):
        self.check([-1, -5, -1], 3, [0, 2])

    def test_short_input(self):
        self.check([], 0, [])
        self.check([7], 0, [])
        self.check([-7], 0, [])

    def test_two_elements(self):
        self.check([2, 3], 5, [0, 1])

    def test_ties(self):
        self.check([2, 1, 5], 6, [0, 2])
        self.check([1, 1, 1], 2, [0, 1])
        self.check([0, 0, 0, 0], 0, [0, 1])

    def test_one_large_value_is_not_used_twice(self):
        # An end may not pair with itself, so 100 + 100 is not a score.
        self.check([1, 100, 1], 101, [0, 1])
        self.check([1, 2, 100], 102, [1, 2])

    def test_differs_from_plain_pair_sum(self):
        # The best sum of two elements is 7 + 6, but the 5 between them costs too much.
        self.check([7, 5, 6], 12, [0, 1])

    def test_best_may_be_longer_without_negatives(self):
        self.check([4, 0, 2], 6, [0, 2])

    def test_random_against_brute(self):
        rng = random.Random(150)
        for _ in range(1500):
            nums = [rng.randint(-5, 5) for _ in range(rng.randint(0, 9))]
            score, indices = brute(nums)
            self.check(nums, score, indices)

    def test_input_is_not_changed(self):
        nums = [3, 1, 2]
        max_end_score(nums)
        best_end_indices(nums)
        self.assertEqual(nums, [3, 1, 2])

    def test_large_input(self):
        n = 200_000
        big = 10 ** 9
        # Every inside element is -10^9, so the whole array is best.
        nums = [big] + [-big] * (n - 2) + [big]
        self.check(nums, n * big, [0, n - 1])


class TestMaxLength(unittest.TestCase):
    def test_examples(self):
        nums = [4, -3, -2, 1]
        self.assertEqual(best_end_indices_max_length(nums, 4), [0, 3])
        # Scores with at most 3 elements: 1, 5, -5, 0, -1. The best is 4 - 2 + 3.
        self.assertEqual(best_end_indices_max_length(nums, 3), [0, 2])
        self.assertEqual(best_end_indices_max_length(nums, 2), [0, 1])

    def test_short_input_and_bad_limit(self):
        self.assertEqual(best_end_indices_max_length([], 2), [])
        self.assertEqual(best_end_indices_max_length([5], 9), [])
        for k in (1, 0, -3):
            with self.assertRaises(ValueError):
                best_end_indices_max_length([1, 2], k)

    def test_equal_left_ends_both_stay_in_the_window(self):
        # The left ends 0 and 1 are equally good. Index 0 is too old for R = 2, so
        # code that dropped the equal index 1 has no left end at all.
        self.assertEqual(best_end_indices_max_length([0, 0, 5], 2), [1, 2])
        self.assertEqual(best_end_indices_max_length([0, 0, 5], 3), [0, 2])

    def test_random_against_brute(self):
        rng = random.Random(151)
        for _ in range(1500):
            nums = [rng.randint(-5, 5) for _ in range(rng.randint(0, 9))]
            k = rng.randint(2, 10)
            self.assertEqual(best_end_indices_max_length(nums, k), brute(nums, k)[1], (nums, k))


class TestStream(unittest.TestCase):
    def test_every_prefix(self):
        rng = random.Random(152)
        for _ in range(100):
            stream = EndScoreStream()
            self.assertEqual((stream.best_score(), stream.best_indices()), (0, []))
            seen = []
            for _ in range(15):
                value = rng.randint(-6, 6)
                stream.add(value)
                seen.append(value)
                self.assertEqual((stream.best_score(), stream.best_indices()), brute(seen), seen)

    def test_returned_list_is_a_copy(self):
        stream = EndScoreStream()
        stream.add(1)
        stream.add(2)
        stream.best_indices().append(99)
        self.assertEqual(stream.best_indices(), [0, 1])


class TestRange(unittest.TestCase):
    def test_example(self):
        array = RangeEndScore([3, 1, 2, 5, 4])
        self.assertEqual(array.query(0, 4), 9)
        self.assertEqual(array.query(0, 2), 4)
        self.assertEqual(array.query(2, 2), 0)
        array.update(1, -10)
        self.assertEqual(array.query(0, 2), 15)
        self.assertEqual(array.query(0, 4), 16)

    def test_values_that_a_float_would_round(self):
        big = 10 ** 18
        nums = [big + 1, -big, big + 3]
        self.assertEqual(RangeEndScore(nums).query(0, 2), 3 * big + 4)
        self.assertEqual(max_end_score(nums), 3 * big + 4)

    def test_bad_index(self):
        array = RangeEndScore([1, 2, 3])
        for a, b in ((-1, 1), (0, 3), (2, 1)):
            with self.assertRaises(IndexError):
                array.query(a, b)
        for index in (-1, 3):
            with self.assertRaises(IndexError):
                array.update(index, 0)
        with self.assertRaises(IndexError):
            RangeEndScore([]).query(0, 0)

    def test_random_against_brute(self):
        rng = random.Random(153)
        for _ in range(120):
            nums = [rng.randint(-6, 6) for _ in range(rng.randint(1, 13))]
            array = RangeEndScore(nums)
            for _ in range(20):
                if rng.random() < 0.4:
                    i = rng.randrange(len(nums))
                    nums[i] = rng.randint(-6, 6)
                    array.update(i, nums[i])
                a = rng.randrange(len(nums))
                b = rng.randrange(a, len(nums))
                self.assertEqual(array.query(a, b), brute(nums[a:b + 1])[0], (nums, a, b))


if __name__ == "__main__":
    unittest.main()

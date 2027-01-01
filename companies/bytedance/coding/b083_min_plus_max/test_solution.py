"""Tests for b083: subarray with the largest min plus max."""

import itertools
import random
import unittest

from solution import (
    MinPlusMaxIndex,
    largest_min_max_sum,
    best_min_plus_max_at_least,
    best_min_times_max,
    best_pair_location,
    smallest_min_plus_max,
)


def brute_scores(values, min_length, combine):
    """Score every subarray of at least min_length elements, straight from the definition."""
    n = len(values)
    return [
        combine(min(values[i:j]), max(values[i:j]))
        for i in range(n)
        for j in range(i + min_length, n + 1)
    ]


def add(low, high):
    return low + high


def multiply(low, high):
    return low * high


class BaseTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([5, 12, 9, 6, 4], 21),  # source example
            ([4, 1, 6, 3, 5], 9),
            ([9, 1, 1, 8, 7], 15),
            ([3, 3, 5], 8),
            ([7, 1], 8),
            ([2, 2, 2], 4),
        ]
        for values, expected in cases:
            with self.subTest(values=values):
                self.assertEqual(largest_min_max_sum(values), expected)

    def test_one_element_does_not_count(self):
        # A single 12 would score 24, so a subarray of length 1 must not be allowed.
        self.assertEqual(largest_min_max_sum([5, 12, 9, 6, 4]), 21)
        self.assertEqual(best_min_plus_max_at_least([5, 12, 9, 6, 4], 1), 24)
        self.assertEqual(largest_min_max_sum([1, 50, 1]), 51)

    def test_too_few_values(self):
        for values in ([], [6]):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    largest_min_max_sum(values)

    def test_best_pair_at_each_end(self):
        self.assertEqual(largest_min_max_sum([8, 9, 1, 2]), 17)
        self.assertEqual(largest_min_max_sum([1, 2, 8, 9]), 17)

    def test_negative_and_zero_values(self):
        self.assertEqual(largest_min_max_sum([-5, -2, -4]), -6)
        self.assertEqual(largest_min_max_sum([0, 0]), 0)

    def test_stream_input(self):
        self.assertEqual(largest_min_max_sum(v for v in [9, 1, 1, 8, 7]), 15)

    def test_input_is_not_changed(self):
        values = [4, 1, 6, 3, 5]
        largest_min_max_sum(values)
        self.assertEqual(values, [4, 1, 6, 3, 5])

    def test_random_against_brute_force(self):
        rng = random.Random(83)
        for _ in range(1500):
            low = rng.choice([1, 1, -8])
            values = [rng.randint(low, 9) for _ in range(rng.randint(2, 9))]
            self.assertEqual(
                largest_min_max_sum(values), max(brute_scores(values, 2, add)), values
            )

    def test_large_input(self):
        values = [1, 1000000000] * 100000 + [1000000000]
        self.assertEqual(largest_min_max_sum(values), 2000000000)


class LocationTests(unittest.TestCase):
    def test_known_locations(self):
        cases = [
            ([5, 12, 9, 6, 4], (1, 2)),  # source example
            ([4, 1, 6, 3, 5], (2, 3)),
            ([9, 1, 1, 8, 7], (3, 4)),
            ([3, 3, 5], (1, 2)),
            ([7, 1], (0, 1)),
            ([-5, -2, -4], (1, 2)),
        ]
        for values, expected in cases:
            with self.subTest(values=values):
                self.assertEqual(best_pair_location(values), expected)

    def test_tie_goes_to_leftmost_pair(self):
        self.assertEqual(best_pair_location([2, 2, 2]), (0, 1))
        self.assertEqual(best_pair_location([1, 4, 5, 1, 5, 4]), (1, 2))

    def test_too_few_values(self):
        for values in ([], [6]):
            with self.assertRaises(ValueError):
                best_pair_location(values)

    def test_random_against_brute_force(self):
        rng = random.Random(831)
        for _ in range(1000):
            values = [rng.randint(-3, 6) for _ in range(rng.randint(2, 9))]
            target = max(brute_scores(values, 2, add))
            expected = next(
                (i, i + 1)
                for i in range(len(values) - 1)
                if values[i] + values[i + 1] == target
            )
            self.assertEqual(best_pair_location(values), expected, values)


class MinimumLengthTests(unittest.TestCase):
    def test_known_answers(self):
        values = [9, 1, 1, 8, 7]
        for min_length, expected in [(1, 18), (2, 15), (3, 10), (4, 10), (5, 10)]:
            with self.subTest(min_length=min_length):
                self.assertEqual(
                    best_min_plus_max_at_least(values, min_length), expected
                )

    def test_bad_length(self):
        for values, min_length in [([1, 2], 0), ([1, 2], -1), ([1, 2], 3), ([], 0), ([], 1)]:
            with self.subTest(values=values, min_length=min_length):
                with self.assertRaises(ValueError):
                    best_min_plus_max_at_least(values, min_length)

    def test_all_negative(self):
        self.assertEqual(best_min_plus_max_at_least([-5, -2, -4], 3), -7)

    def test_random_against_brute_force(self):
        rng = random.Random(832)
        for _ in range(1500):
            values = [rng.randint(-5, 9) for _ in range(rng.randint(1, 10))]
            min_length = rng.randint(1, len(values))
            self.assertEqual(
                best_min_plus_max_at_least(values, min_length),
                max(brute_scores(values, min_length, add)),
                (values, min_length),
            )

    def test_large_sorted_input(self):
        values = list(range(1, 100001))
        # The last window of 50000 values is 50001..100000.
        self.assertEqual(best_min_plus_max_at_least(values, 50000), 150001)


class ProductTests(unittest.TestCase):
    def test_known_answers(self):
        cases = [
            ([1, 9, 1, 4, 5], 20),
            ([-5, -1, -5], 5),
            ([-3, 4], -12),
            ([-3, 0, 4], 0),
            ([-4, -3, 2], 12),
        ]
        for values, expected in cases:
            with self.subTest(values=values):
                self.assertEqual(best_min_times_max(values), expected)

    def test_too_few_values(self):
        for values in ([], [6]):
            with self.assertRaises(ValueError):
                best_min_times_max(values)

    def test_random_against_brute_force(self):
        rng = random.Random(833)
        for _ in range(2000):
            low, high = rng.choice([(1, 9), (-9, 9), (-9, -1)])
            values = [rng.randint(low, high) for _ in range(rng.randint(2, 9))]
            self.assertEqual(
                best_min_times_max(values),
                max(brute_scores(values, 2, multiply)),
                values,
            )


class SmallestScoreTests(unittest.TestCase):
    def test_known_answers(self):
        self.assertEqual(smallest_min_plus_max([9, 1, 1, 8, 7]), 2)
        self.assertEqual(smallest_min_plus_max([7, 1]), 8)
        self.assertEqual(smallest_min_plus_max([5, 9, 1, 2]), 3)

    def test_too_few_values(self):
        for values in ([], [6]):
            with self.assertRaises(ValueError):
                smallest_min_plus_max(values)

    def test_random_against_brute_force(self):
        rng = random.Random(834)
        for _ in range(1000):
            values = [rng.randint(-5, 9) for _ in range(rng.randint(2, 9))]
            self.assertEqual(
                smallest_min_plus_max(values),
                min(brute_scores(values, 2, add)),
                values,
            )


class RangeQueryTests(unittest.TestCase):
    def test_known_queries_and_updates(self):
        index = MinPlusMaxIndex([9, 1, 1, 8, 7])
        self.assertEqual(index.query(0, 4), 15)
        self.assertEqual(index.query(0, 3), 10)
        self.assertEqual(index.query(1, 2), 2)
        index.update(2, 20)
        self.assertEqual(index.query(0, 4), 28)
        self.assertEqual(index.query(1, 2), 21)
        self.assertEqual(index.query(3, 4), 15)

    def test_two_values(self):
        index = MinPlusMaxIndex([7, 1])
        self.assertEqual(index.query(0, 1), 8)
        index.update(1, 3)
        self.assertEqual(index.query(0, 1), 10)
        index.update(0, -4)
        self.assertEqual(index.query(0, 1), -1)

    def test_bad_arguments(self):
        for values in ([], [6]):
            with self.assertRaises(ValueError):
                MinPlusMaxIndex(values)
        index = MinPlusMaxIndex([4, 1, 6])
        for left, right in [(-1, 1), (0, 3), (1, 1), (2, 1), (-2, -1)]:
            with self.subTest(left=left, right=right):
                with self.assertRaises(ValueError):
                    index.query(left, right)
        for position in (-1, 3):
            with self.subTest(position=position):
                with self.assertRaises(ValueError):
                    index.update(position, 5)

    def test_caller_list_is_copied(self):
        values = [4, 1, 6]
        index = MinPlusMaxIndex(values)
        index.update(0, 50)
        self.assertEqual(values, [4, 1, 6])
        values[2] = 100
        index.update(1, 2)
        self.assertEqual(index.query(1, 2), 8)

    def test_random_against_brute_force(self):
        rng = random.Random(835)
        for _ in range(150):
            values = [rng.randint(-5, 9) for _ in range(rng.randint(2, 12))]
            index = MinPlusMaxIndex(values)
            for _ in range(15):
                if rng.random() < 0.4:
                    position = rng.randrange(len(values))
                    values[position] = rng.randint(-5, 9)
                    index.update(position, values[position])
                left, right = sorted(rng.sample(range(len(values)), 2))
                self.assertEqual(
                    index.query(left, right),
                    max(brute_scores(values[left : right + 1], 2, add)),
                    (values, left, right),
                )


class AdversarialTests(unittest.TestCase):
    def test_every_small_array(self):
        for size in range(2, 6):
            for values in itertools.product((-2, 0, 1, 3), repeat=size):
                sums = brute_scores(values, 2, add)
                self.assertEqual(largest_min_max_sum(values), max(sums), values)
                self.assertEqual(smallest_min_plus_max(values), min(sums), values)
                products = brute_scores(values, 2, multiply)
                self.assertEqual(best_min_times_max(values), max(products), values)

    def test_window_expiry_with_equal_extremes(self):
        # The extreme value leaves the window while an equal copy may still be inside.
        for values in ([5, 5, 1, 1, 1], [9, 1, 9, 1, 1, 1], [1, 1, 5, 5, 1, 5]):
            for min_length in range(1, len(values) + 1):
                with self.subTest(values=values, min_length=min_length):
                    self.assertEqual(
                        best_min_plus_max_at_least(values, min_length),
                        max(brute_scores(values, min_length, add)),
                    )

    def test_length_two_matches_the_base_problem(self):
        rng = random.Random(836)
        for _ in range(500):
            values = [rng.randint(-9, 9) for _ in range(rng.randint(2, 15))]
            self.assertEqual(best_min_plus_max_at_least(values, 2), largest_min_max_sum(values))

    def test_every_query_for_every_small_size(self):
        # Sizes that are not powers of two are the usual trap in an iterative segment tree.
        for size in range(2, 19):
            values = [(-1) ** i * (i * 7 % 11) - 12 for i in range(size)]
            index = MinPlusMaxIndex(values)
            for left in range(size):
                for right in range(left + 1, size):
                    expected = max(brute_scores(values[left : right + 1], 2, add))
                    self.assertEqual(index.query(left, right), expected, (size, left, right))

    def test_update_can_lower_the_maximum(self):
        index = MinPlusMaxIndex([1, 50, 1, 2, 2])
        index.update(1, -50)
        self.assertEqual(index.query(0, 4), 4)
        self.assertEqual(index.query(0, 2), -49)


class ReviewTests(unittest.TestCase):
    def test_reversal_and_shift(self):
        # Reading the array backwards changes no score, and adding c to each value adds 2c.
        rng = random.Random(837)
        for _ in range(400):
            values = [rng.randint(-9, 9) for _ in range(rng.randint(2, 20))]
            shift = rng.randint(-50, 50)
            moved = [value + shift for value in values]
            min_length = rng.randint(1, len(values))
            for solve in (largest_min_max_sum, smallest_min_plus_max,
                          lambda v: best_min_plus_max_at_least(v, min_length)):
                self.assertEqual(solve(values[::-1]), solve(values), values)
                self.assertEqual(solve(moved), solve(values) + 2 * shift, values)
            self.assertEqual(best_pair_location(moved), best_pair_location(values))

    def test_best_pair_avoids_the_two_largest_values(self):
        # 100 and 99 have only weak neighbors, so the middle pair wins. A method that sorts, or
        # that starts from the largest value, returns something else.
        values = [100, 1, 1, 60, 59, 1, 1, 99]
        self.assertEqual(largest_min_max_sum(values), 119)
        self.assertEqual(best_pair_location(values), (3, 4))
        self.assertEqual(best_min_plus_max_at_least(values, 3), 101)
        self.assertEqual(MinPlusMaxIndex(values).query(4, 7), 100)


if __name__ == "__main__":
    unittest.main()

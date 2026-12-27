"""Tests for c034. They import only public names from the solution module."""

import random
import unittest

from solution import (
    ValueBag,
    max_per_window,
    top_k_distinct_per_window,
    top_k_per_window,
    top_k_per_window_second_method,
    top_k_sum_per_window,
)


def brute_top_k(values, window, k):
    return [
        sorted(values[i:i + window], reverse=True)[:k]
        for i in range(len(values) - window + 1)
    ]


def brute_distinct(values, window, k):
    return [
        sorted(set(values[i:i + window]), reverse=True)[:k]
        for i in range(len(values) - window + 1)
    ]


EXAMPLES = [
    ([5, 3, 8, 1, 6], 3, 2, [[8, 5], [8, 3], [8, 6]]),
    ([4, 9, 1, 9, 3, 7], 4, 2, [[9, 9], [9, 9], [9, 7]]),
    ([-2, -7, -1], 2, 1, [[-2], [-1]]),
    ([2, 1, 3], 3, 3, [[3, 2, 1]]),
    ([2, 1], 3, 1, []),
]


class BaseCases:
    """Shared cases for both methods of the base problem."""

    def solve(self, values, window, k):
        raise NotImplementedError

    def test_examples(self):
        for values, window, k, expected in EXAMPLES:
            with self.subTest(values=values):
                self.assertEqual(self.solve(values, window, k), expected)

    def test_empty_array(self):
        self.assertEqual(self.solve([], 1, 1), [])

    def test_window_of_one_returns_each_element(self):
        self.assertEqual(self.solve([3, -1, 3], 1, 1), [[3], [-1], [3]])

    def test_window_equal_to_array(self):
        self.assertEqual(self.solve([1, 4, 2], 3, 2), [[4, 2]])

    def test_window_one_longer_than_array(self):
        self.assertEqual(self.solve([1, 4, 2], 4, 2), [])

    def test_all_equal_values_count_separately(self):
        self.assertEqual(self.solve([7] * 5, 3, 2), [[7, 7]] * 3)

    def test_leaving_copy_removes_only_one_copy(self):
        self.assertEqual(
            self.solve([5, 5, 1, 2, 0], 3, 2), [[5, 5], [5, 2], [2, 1]]
        )

    def test_floats_and_infinities(self):
        inf = float("inf")
        self.assertEqual(
            self.solve([0.5, -inf, inf, 0.25], 3, 2),
            [[inf, 0.5], [inf, 0.25]],
        )

    def test_input_is_unchanged(self):
        values = [3, 1, 2, 5]
        self.solve(values, 2, 2)
        self.assertEqual(values, [3, 1, 2, 5])

    def test_result_lists_are_independent(self):
        result = self.solve([4, 4, 4, 4], 2, 1)
        result[0].append(99)
        self.assertEqual(result[1:], [[4], [4]])

    def test_bad_arguments(self):
        for window, k in [(0, 1), (-1, 1), (2, 0), (2, -1), (2, 3),
                          (True, 1), (2, True), (2.0, 1), (2, 1.0)]:
            for values in ([1, 2, 3], []):
                with self.subTest(window=window, k=k, values=values):
                    with self.assertRaises(ValueError):
                        self.solve(values, window, k)

    def test_nan_is_rejected(self):
        with self.assertRaises(ValueError):
            self.solve([1.0, float("nan"), 2.0], 2, 1)

    def test_random_against_brute_force(self):
        rng = random.Random(3401)
        for _ in range(1500):
            n = rng.randint(0, 25)
            spread = rng.choice([1, 4, 100])
            values = [rng.randint(-spread, spread) for _ in range(n)]
            window = rng.randint(1, 10)
            k = rng.randint(1, window)
            self.assertEqual(
                self.solve(values, window, k),
                brute_top_k(values, window, k),
                (values, window, k),
            )

    def test_lengths_around_multiples_of_the_window(self):
        for window in (1, 2, 3, 5):
            for n in range(window, 4 * window + 2):
                values = [(7 * i * i) % 11 - 5 for i in range(n)]
                for k in range(1, window + 1):
                    with self.subTest(window=window, n=n, k=k):
                        self.assertEqual(
                            self.solve(values, window, k),
                            brute_top_k(values, window, k),
                        )

    def test_integers_too_close_for_floats(self):
        big = 2**53
        self.assertEqual(
            self.solve([big + 1, big, big + 2, -big - 1, -big], 3, 2),
            [[big + 2, big + 1], [big + 2, big], [big + 2, -big]],
        )

    def test_long_sorted_inputs(self):
        n, window = 12000, 5000
        rising = list(range(n))
        self.assertEqual(
            self.solve(rising, window, 2),
            [[end, end - 1] for end in range(window - 1, n)],
        )
        falling = rising[::-1]
        self.assertEqual(
            self.solve(falling, window, 2),
            [[n - 1 - i, n - 2 - i] for i in range(n - window + 1)],
        )


class TopKPerWindowTest(BaseCases, unittest.TestCase):
    def solve(self, values, window, k):
        return top_k_per_window(values, window, k)


class SecondMethodTest(BaseCases, unittest.TestCase):
    def solve(self, values, window, k):
        return top_k_per_window_second_method(values, window, k)


class MaxPerWindowTest(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(max_per_window([6, 2, 5, 1, 3, 4], 3), [6, 5, 5, 4])
        self.assertEqual(max_per_window([5, 3, 8, 1, 6], 3), [8, 8, 8])
        self.assertEqual(max_per_window([2, 2, 1, 0], 2), [2, 2, 1])
        self.assertEqual(max_per_window([], 2), [])
        self.assertEqual(max_per_window([1], 2), [])

    def test_bad_arguments(self):
        for window in (0, -3, True, 1.5):
            with self.subTest(window=window), self.assertRaises(ValueError):
                max_per_window([1, 2], window)
        with self.assertRaises(ValueError):
            max_per_window([float("nan")], 1)

    def test_random_against_brute_force(self):
        rng = random.Random(3402)
        for _ in range(1500):
            values = [rng.randint(-5, 5) for _ in range(rng.randint(0, 25))]
            window = rng.randint(1, 10)
            expected = [row[0] for row in brute_top_k(values, window, 1)]
            self.assertEqual(max_per_window(values, window), expected)


class DistinctTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            top_k_distinct_per_window([4, 9, 1, 9, 3, 7], 4, 2),
            [[9, 4], [9, 3], [9, 7]],
        )

    def test_short_answer_when_values_repeat(self):
        self.assertEqual(
            top_k_distinct_per_window([7, 7, 7, 2], 3, 2), [[7], [7, 2]]
        )

    def test_no_window_and_bad_arguments(self):
        self.assertEqual(top_k_distinct_per_window([1], 2, 1), [])
        for window, k in [(0, 1), (2, 0), (2, 3)]:
            with self.subTest(window=window, k=k):
                with self.assertRaises(ValueError):
                    top_k_distinct_per_window([1, 2], window, k)

    def test_random_against_brute_force(self):
        rng = random.Random(3403)
        for _ in range(1500):
            values = [rng.randint(-3, 3) for _ in range(rng.randint(0, 25))]
            window = rng.randint(1, 10)
            k = rng.randint(1, window)
            self.assertEqual(
                top_k_distinct_per_window(values, window, k),
                brute_distinct(values, window, k),
            )


class SumTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            top_k_sum_per_window([4, 9, 1, 9, 3, 7], 4, 2), [18, 18, 16]
        )

    def test_all_negative(self):
        self.assertEqual(top_k_sum_per_window([-5, -1, -3], 2, 1), [-1, -1])

    def test_boundary_ties_and_full_window(self):
        values = [2, 2, 2, 1, 2, 0, -1, 0, 0]
        for window in range(1, 6):
            for k in range(1, window + 1):
                with self.subTest(window=window, k=k):
                    self.assertEqual(
                        top_k_sum_per_window(values, window, k),
                        [sum(row) for row in brute_top_k(values, window, k)],
                    )

    def test_no_window_and_bad_arguments(self):
        self.assertEqual(top_k_sum_per_window([1], 2, 1), [])
        for values, window, k in [
            ([1, 2], 0, 1), ([1, 2], 2, 0), ([1, 2], 2, 3),
            ([1, 0.5], 2, 1), ([1, float("inf")], 2, 1), ([1, True], 2, 1),
        ]:
            with self.subTest(values=values, window=window, k=k):
                with self.assertRaises(ValueError):
                    top_k_sum_per_window(values, window, k)

    def test_random_against_brute_force(self):
        rng = random.Random(3404)
        for _ in range(1500):
            spread = rng.choice([1, 4, 100])
            values = [
                rng.randint(-spread, spread)
                for _ in range(rng.randint(0, 25))
            ]
            window = rng.randint(1, 10)
            k = rng.randint(1, window)
            expected = [sum(row) for row in brute_top_k(values, window, k)]
            self.assertEqual(top_k_sum_per_window(values, window, k), expected)


class ValueBagTest(unittest.TestCase):
    def test_empty_bag(self):
        bag = ValueBag()
        self.assertEqual(len(bag), 0)
        self.assertEqual(bag.largest(3), [])
        with self.assertRaises(ValueError):
            bag.erase(1)

    def test_erase_removes_one_copy(self):
        bag = ValueBag()
        for value in (2, 5, 2):
            bag.insert(value)
        bag.erase(2)
        self.assertEqual(bag.largest(9), [5, 2])
        self.assertEqual(len(bag), 2)

    def test_missing_value_changes_nothing(self):
        bag = ValueBag()
        for value in (1, 3):
            bag.insert(value)
        for missing in (0, 2, 4):
            with self.subTest(missing=missing), self.assertRaises(ValueError):
                bag.erase(missing)
        self.assertEqual(bag.largest(5), [3, 1])
        self.assertEqual(len(bag), 2)

    def test_largest_reads_without_changing(self):
        bag = ValueBag()
        for value in (1, 3, 2):
            bag.insert(value)
        self.assertEqual(bag.largest(0), [])
        self.assertEqual(bag.largest(2), [3, 2])
        self.assertEqual(bag.largest(2), [3, 2])
        self.assertEqual(bag.largest(3), [3, 2, 1])

    def test_bad_arguments(self):
        bag = ValueBag()
        for k in (-1, True, 1.0):
            with self.subTest(k=k), self.assertRaises(ValueError):
                bag.largest(k)
        with self.assertRaises(ValueError):
            bag.insert(float("nan"))
        self.assertEqual(len(bag), 0)

    def test_random_operations_against_plain_list(self):
        rng = random.Random(3405)
        bag, model = ValueBag(), []
        for _ in range(6000):
            value = rng.randint(-20, 20)
            if rng.random() < 0.52:
                bag.insert(value)
                model.append(value)
            elif value in model:
                bag.erase(value)
                model.remove(value)
            else:
                with self.assertRaises(ValueError):
                    bag.erase(value)
            k = rng.randint(0, 8)
            self.assertEqual(bag.largest(k), sorted(model, reverse=True)[:k])
            self.assertEqual(len(bag), len(model))


if __name__ == "__main__":
    unittest.main()

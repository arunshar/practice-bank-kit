"""Tests for a022. Run with: practicebank test a022 --target solution"""

import random
import time
import unittest
from itertools import permutations, product

from solution import (
    best_window_start,
    best_window_starts_for_all_sizes,
    maximize_order_with_repeats,
    maximize_shipment_order,
    minimize_shipment_order,
)


def all_results(values, size):
    """Every list that one operation can give, in order of window start."""
    values = list(values)
    return [
        values[:i] + sorted(values[i:i + size]) + values[i + size:]
        for i in range(len(values) - size + 1)
    ]


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        order = [5, 1, 4, 3, 2]
        self.assertEqual(
            all_results(order, 3),
            [[1, 4, 5, 3, 2], [5, 1, 3, 4, 2], [5, 1, 2, 3, 4]],
        )
        self.assertEqual(maximize_shipment_order(order, 3), [5, 1, 3, 4, 2])
        self.assertEqual(best_window_start(order, 3), 2)

    def test_early_window_beats_last_window(self):
        self.assertEqual(maximize_shipment_order([2, 3, 4, 6, 5, 1], 5), [2, 3, 4, 5, 6, 1])
        self.assertEqual(best_window_start([2, 3, 4, 6, 5, 1], 5), 1)

    def test_sorted_window_keeps_list(self):
        self.assertEqual(maximize_shipment_order([3, 1, 2], 2), [3, 1, 2])
        self.assertEqual(best_window_start([3, 1, 2], 2), 2)

    def test_full_window_is_mandatory(self):
        self.assertEqual(maximize_shipment_order([2, 3, 1], 3), [1, 2, 3])

    def test_minimize_example(self):
        self.assertEqual(minimize_shipment_order([5, 1, 4, 3, 2], 3), [1, 4, 5, 3, 2])

    def test_repeats_example(self):
        self.assertEqual(maximize_order_with_repeats([2, 2, 4, 3, 1, 1], 4), [2, 2, 3, 4, 1, 1])


class EdgeTests(unittest.TestCase):
    def test_single_item(self):
        self.assertEqual(maximize_shipment_order([1], 1), [1])
        self.assertEqual(minimize_shipment_order([1], 1), [1])
        self.assertEqual(best_window_start([1], 1), 1)
        self.assertEqual(best_window_starts_for_all_sizes([1]), [1])
        self.assertEqual(maximize_order_with_repeats([-7], 1), [-7])

    def test_window_size_one(self):
        order = [4, 2, 5, 1, 3]
        self.assertEqual(maximize_shipment_order(order, 1), order)
        self.assertEqual(minimize_shipment_order(order, 1), order)
        self.assertEqual(best_window_start(order, 1), 1)

    def test_descending_list_uses_last_window(self):
        self.assertEqual(maximize_shipment_order([5, 4, 3, 2, 1], 2), [5, 4, 3, 1, 2])
        self.assertEqual(best_window_start([5, 4, 3, 2, 1], 2), 4)

    def test_tie_reports_smallest_start(self):
        # Both starts give the same list here.
        self.assertEqual(all_results([1, 3, 2, 4], 3), [[1, 2, 3, 4], [1, 2, 3, 4]])
        self.assertEqual(best_window_start([1, 3, 2, 4], 3), 1)

    def test_all_equal_and_negative_values(self):
        self.assertEqual(maximize_order_with_repeats([4, 4, 4], 2), [4, 4, 4])
        self.assertEqual(maximize_order_with_repeats([0, -1, -2], 2), [0, -2, -1])

    def test_input_is_not_changed_and_result_is_new(self):
        for order, size in (([5, 1, 4, 3, 2], 3), ([1, 2, 3], 2)):
            before = list(order)
            results = [
                maximize_shipment_order(order, size),
                minimize_shipment_order(order, size),
                maximize_order_with_repeats(order, size),
            ]
            best_window_start(order, size)
            best_window_starts_for_all_sizes(order)
            self.assertEqual(order, before)
            for result in results:
                self.assertIsNot(result, order)

    def test_invalid_size(self):
        for function in (
            maximize_shipment_order,
            minimize_shipment_order,
            best_window_start,
            maximize_order_with_repeats,
        ):
            for order, size in (([2, 1], 0), ([2, 1], -1), ([2, 1], 3), ([2, 1], True),
                                ([2, 1], 1.0), ([], 0), ([], 1)):
                with self.subTest(function=function.__name__, order=order, size=size):
                    with self.assertRaises(ValueError):
                        function(order, size)

    def test_invalid_labels(self):
        for order in ([0, 1], [-1, 1], [1, 1], [1, 3], [1, 2.0], [True, 2], ["1", 2]):
            with self.subTest(order=order):
                for function in (maximize_shipment_order, minimize_shipment_order,
                                 best_window_start):
                    with self.assertRaises(ValueError):
                        function(order, 1)
                with self.assertRaises(ValueError):
                    best_window_starts_for_all_sizes(order)
        with self.assertRaises(ValueError):
            best_window_starts_for_all_sizes([])
        for values in ([1, 2.5], [True, 2], [None]):
            with self.assertRaises(ValueError):
                maximize_order_with_repeats(values, 1)


class BruteForceTests(unittest.TestCase):
    def check_permutation(self, order):
        starts = best_window_starts_for_all_sizes(order)
        self.assertEqual(len(starts), len(order))
        for size in range(1, len(order) + 1):
            results = all_results(order, size)
            best = max(results)
            context = (order, size)
            self.assertEqual(maximize_shipment_order(order, size), best, context)
            self.assertEqual(minimize_shipment_order(order, size), min(results), context)
            self.assertEqual(best_window_start(order, size), results.index(best) + 1, context)
            self.assertEqual(starts[size - 1], results.index(best) + 1, context)

    def test_every_permutation_up_to_seven(self):
        for n in range(1, 8):
            for order in permutations(range(1, n + 1)):
                self.check_permutation(list(order))

    def test_every_short_list_with_repeats(self):
        for n in range(1, 8):
            for values in product((-1, 0, 1), repeat=n):
                for size in range(1, n + 1):
                    self.assertEqual(
                        maximize_order_with_repeats(values, size),
                        max(all_results(values, size)),
                        (values, size),
                    )

    def test_random_longer_lists(self):
        rng = random.Random(22)
        for _ in range(300):
            n = rng.randint(8, 25)
            order = list(range(1, n + 1))
            if rng.random() < 0.5:
                rng.shuffle(order)
            else:  # nearly sorted lists have long runs, so early windows matter
                for _ in range(rng.randint(1, 4)):
                    i, j = rng.randrange(n), rng.randrange(n)
                    order[i], order[j] = order[j], order[i]
            self.check_permutation(order)

    def test_label_just_past_the_window_does_not_matter(self):
        # The 1 sits right after the best window, so it must not affect the choice.
        self.assertEqual(maximize_shipment_order([2, 3, 5, 4, 1], 4), [2, 3, 4, 5, 1])
        self.assertEqual(best_window_start([2, 3, 5, 4, 1], 4), 1)

    def test_random_longer_lists_with_repeats(self):
        rng = random.Random(220)
        for _ in range(1500):
            values = [rng.randint(-3, 3) for _ in range(rng.randint(8, 18))]
            if rng.random() < 0.5:  # long flat or rising stretches test the ties
                cut = rng.randint(2, len(values))
                values[:cut] = sorted(values[:cut])
            size = rng.randint(1, len(values))
            self.assertEqual(maximize_order_with_repeats(values, size),
                             max(all_results(values, size)), (values, size))

    def test_two_operations_never_beat_one(self):
        for order in permutations(range(1, 6)):
            for size in range(1, 6):
                twice = [r for once in all_results(order, size) for r in all_results(once, size)]
                self.assertEqual(maximize_shipment_order(order, size), max(twice))


class LargeInputTests(unittest.TestCase):
    def test_largest_size_is_fast(self):
        n = 200_000
        rng = random.Random(7)
        shuffled = list(range(1, n + 1))
        rng.shuffle(shuffled)
        descending = list(range(n, 0, -1))
        half = n // 2
        # An ascending first half, then a descending second half.
        peak = list(range(1, half + 1)) + list(range(n, half, -1))
        began = time.perf_counter()
        for order in (shuffled, descending, peak):
            for size in (1, half, n):
                result = maximize_shipment_order(order, size)
                self.assertEqual(len(result), n)
            minimize_shipment_order(order, half)
            self.assertEqual(len(best_window_starts_for_all_sizes(order)), n)
        self.assertEqual(maximize_shipment_order(descending, half),
                         descending[:half] + list(range(1, half + 1)))
        self.assertEqual(best_window_start(peak, half + 2), 1)
        self.assertLess(time.perf_counter() - began, 8)


if __name__ == "__main__":
    unittest.main()

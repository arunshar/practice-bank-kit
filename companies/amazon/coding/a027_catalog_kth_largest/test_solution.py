"""Tests for a027. Every example in question.md is covered here."""

import random
import tracemalloc
import unittest
from collections import Counter
from itertools import permutations

from solution import (
    KthLargestStream,
    kth_largest,
    kth_largest_baseline,
    kth_largest_distinct,
    kth_largest_in_place,
    kth_largest_reread,
    top_k_frequent,
    top_k_products,
)

NAN = float("nan")
INF = float("inf")
CATALOG = [12, 45, 7, 45, 30]


def in_place_on_copy(values, k):
    return kth_largest_in_place(list(values), k)


def reread_list(values, k):
    return kth_largest_reread(lambda: iter(values), k)


RANK_FUNCTIONS = {
    "baseline": kth_largest_baseline,
    "main": kth_largest,
    "in_place": in_place_on_copy,
    "reread": reread_list,
}


def brute_rank(values, k):
    """Remove the maximum k - 1 times, then return the maximum."""
    left = list(values)
    for _ in range(k - 1):
        left.remove(max(left))
    return max(left)


class RankByValue(unittest.TestCase):
    def each(self):
        for name, function in RANK_FUNCTIONS.items():
            with self.subTest(function=name):
                yield function

    def test_examples(self):
        cases = [
            (CATALOG, 1, 45),
            (CATALOG, 2, 45),
            (CATALOG, 3, 30),
            ([-5, -1, -9], 3, -9),
            ([8], 1, 8),
        ]
        for function in self.each():
            for values, k, expected in cases:
                self.assertEqual(function(values, k), expected)

    def test_k_equal_to_length_gives_minimum(self):
        for function in self.each():
            self.assertEqual(function(CATALOG, 5), 7)

    def test_all_equal(self):
        for function in self.each():
            for k in (1, 2, 4):
                self.assertEqual(function([6, 6, 6, 6], k), 6)

    def test_two_adjacent_negative_values(self):
        for function in self.each():
            self.assertEqual(function([-2, -1], 1), -1)
            self.assertEqual(function([-2, -1], 2), -2)

    def test_invalid_k(self):
        for function in self.each():
            for bad in (0, -1, 6, 1.0, "1", None, True):
                with self.assertRaises(ValueError):
                    function(CATALOG, bad)

    def test_empty(self):
        for function in self.each():
            with self.assertRaises(ValueError):
                function([], 1)

    def test_nan_rejected(self):
        for function in self.each():
            for values in ([NAN], [1, 2, NAN], [NAN, 1, 2]):
                with self.assertRaises(ValueError):
                    function(values, 1)

    def test_random_against_brute_force(self):
        rng = random.Random(27)
        for _ in range(400):
            values = [rng.randint(-8, 8) for _ in range(rng.randint(1, 14))]
            for k in range(1, len(values) + 1):
                expected = brute_rank(values, k)
                for function in self.each():
                    self.assertEqual(function(values, k), expected)

    def test_large_orders(self):
        n = 20000
        for values in (list(range(n)), list(range(n, 0, -1)), [3] * n):
            ordered = sorted(values, reverse=True)
            for function in self.each():
                for k in (1, 1000, n):
                    self.assertEqual(function(values, k), ordered[k - 1])


class InputHandling(unittest.TestCase):
    def test_floats_and_infinity(self):
        values = [2.5, INF, -INF, 2.75]
        for function in (kth_largest_baseline, kth_largest, in_place_on_copy):
            self.assertEqual(
                [function(values, k) for k in (1, 2, 3, 4)],
                [INF, 2.75, 2.5, -INF],
            )

    def test_main_reads_an_iterator_once(self):
        self.assertEqual(kth_largest((v for v in CATALOG), 3), 30)
        with self.assertRaises(ValueError):
            kth_largest(iter(CATALOG), 6)

    def test_main_does_not_change_input(self):
        values = list(CATALOG)
        kth_largest(values, 2)
        kth_largest_baseline(values, 2)
        self.assertEqual(values, CATALOG)

    def test_in_place_keeps_the_same_values(self):
        rng = random.Random(5)
        for _ in range(100):
            values = [rng.randint(0, 6) for _ in range(rng.randint(1, 20))]
            before = sorted(values)
            kth_largest_in_place(values, rng.randint(1, len(values)))
            self.assertEqual(sorted(values), before)

    def test_in_place_error_leaves_list_unchanged(self):
        values = list(CATALOG)
        with self.assertRaises(ValueError):
            kth_largest_in_place(values, 6)
        self.assertEqual(values, CATALOG)
        mixed = [3, 1, NAN, 2]
        with self.assertRaises(ValueError):
            kth_largest_in_place(mixed, 1)
        self.assertEqual((mixed[0], mixed[1], mixed[3]), (3, 1, 2))

    def test_reread_accepts_only_ints(self):
        for bad in ([1, 2.0], [True, 2], ["3"]):
            with self.assertRaises(ValueError):
                reread_list(bad, 1)

    def test_reread_wide_range(self):
        values = [-(10**18), 10**18, 0, 10**18 - 1]
        self.assertEqual(
            [reread_list(values, k) for k in (1, 2, 3, 4)],
            [10**18, 10**18 - 1, 0, -(10**18)],
        )


class Stream(unittest.TestCase):
    def test_example(self):
        stream = KthLargestStream(3, [40, 10])
        self.assertIsNone(stream.current())
        answers = [stream.add(v) for v in (25, 25, 5, 60, 50)]
        self.assertEqual(answers, [10, 25, 25, 25, 40])
        self.assertEqual(stream.current(), 40)

    def test_too_few_values(self):
        stream = KthLargestStream(3)
        self.assertIsNone(stream.current())
        self.assertIsNone(stream.add(4))
        self.assertIsNone(stream.add(4))
        self.assertEqual(stream.add(4), 4)

    def test_zero_is_an_answer(self):
        stream = KthLargestStream(1)
        self.assertEqual(stream.add(0), 0)
        self.assertEqual(stream.current(), 0)

    def test_initial_longer_than_k(self):
        self.assertEqual(KthLargestStream(2, CATALOG).current(), 45)

    def test_invalid(self):
        for bad in (0, -3, 2.0, None, True):
            with self.assertRaises(ValueError):
                KthLargestStream(bad)
        with self.assertRaises(ValueError):
            KthLargestStream(1, [NAN])

    def test_rejected_value_changes_nothing(self):
        stream = KthLargestStream(2, [9])
        with self.assertRaises(ValueError):
            stream.add(NAN)
        self.assertIsNone(stream.current())
        self.assertEqual(stream.add(3), 3)
        with self.assertRaises(ValueError):
            stream.add(NAN)
        self.assertEqual(stream.current(), 3)

    def test_random_against_brute_force(self):
        rng = random.Random(703)
        for _ in range(200):
            k = rng.randint(1, 6)
            seen = [rng.randint(-5, 5) for _ in range(rng.randint(0, 8))]
            stream = KthLargestStream(k, seen)
            for _ in range(15):
                value = rng.randint(-5, 5)
                seen.append(value)
                expected = brute_rank(seen, k) if len(seen) >= k else None
                self.assertEqual(stream.add(value), expected)
                self.assertEqual(stream.current(), expected)


class Frequent(unittest.TestCase):
    def check(self, values, k):
        """Any tie choice is valid, so compare the sorted counts."""
        counts = Counter(values)
        result = top_k_frequent(values, k)
        self.assertEqual(len(result), k)
        self.assertEqual(len(set(result)), k)
        best = sorted(counts.values(), reverse=True)[:k]
        self.assertEqual(sorted((counts[v] for v in result), reverse=True), best)

    def test_example(self):
        self.assertEqual(set(top_k_frequent([5, 3, 5, 9, 3, 5], 2)), {5, 3})

    def test_all_distinct_values(self):
        self.assertEqual(set(top_k_frequent([5, 3, 5, 9], 3)), {3, 5, 9})

    def test_values_that_cannot_be_ordered(self):
        self.check(["a", 1, None, "a", 1, None, (2, 3)], 3)

    def test_invalid_k(self):
        for bad in (0, -1, 3, 1.0, True):
            with self.assertRaises(ValueError):
                top_k_frequent([5, 5, 3], bad)
        with self.assertRaises(ValueError):
            top_k_frequent([], 1)

    def test_random(self):
        rng = random.Random(347)
        for _ in range(300):
            values = [rng.randint(0, 7) for _ in range(rng.randint(1, 25))]
            for k in range(1, len(set(values)) + 1):
                self.check(values, k)


class Distinct(unittest.TestCase):
    def test_example(self):
        self.assertEqual(kth_largest_distinct(CATALOG, 2), 30)

    def test_invalid(self):
        for bad in (0, -1, 5, 1.0, True):
            with self.assertRaises(ValueError):
                kth_largest_distinct(CATALOG, bad)
        with self.assertRaises(ValueError):
            kth_largest_distinct([1, NAN], 1)

    def test_random(self):
        rng = random.Random(4)
        for _ in range(300):
            values = [rng.randint(-6, 6) for _ in range(rng.randint(1, 20))]
            ordered = sorted(set(values), reverse=True)
            for k, expected in enumerate(ordered, start=1):
                self.assertEqual(kth_largest_distinct(iter(values), k), expected)


class Products(unittest.TestCase):
    ITEMS = [("tent", 120), ("lamp", 35), ("stove", 120), ("rope", 18)]

    def test_example(self):
        self.assertEqual(top_k_products(self.ITEMS, 3), ["stove", "tent", "lamp"])

    def test_tie_at_the_cut(self):
        self.assertEqual(top_k_products(self.ITEMS, 1), ["stove"])

    def test_every_product(self):
        self.assertEqual(
            top_k_products(iter(self.ITEMS), 4), ["stove", "tent", "lamp", "rope"]
        )

    def test_invalid(self):
        for bad in (0, -1, 5, 1.0, True):
            with self.assertRaises(ValueError):
                top_k_products(self.ITEMS, bad)
        with self.assertRaises(ValueError):
            top_k_products([("a", 1), ("b", NAN)], 1)

    def test_random(self):
        rng = random.Random(8)
        for _ in range(300):
            ids = rng.sample(range(100), rng.randint(1, 12))
            items = [(i, rng.randint(-3, 3)) for i in ids]
            ordered = [i for i, s in sorted(items, key=lambda p: (-p[1], p[0]))]
            for k in range(1, len(items) + 1):
                self.assertEqual(top_k_products(items, k), ordered[:k])


class Adversarial(unittest.TestCase):
    @staticmethod
    def peak_bytes(function, *args):
        tracemalloc.start()
        try:
            result = function(*args)
            return result, tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()

    def test_one_pass_does_not_store_the_input(self):
        # The values rise, so every one of them enters the best k for a while.
        result, peak = self.peak_bytes(kth_largest, iter(range(100_000)), 10)
        self.assertEqual(result, 99_990)
        self.assertLess(peak, 100_000)

    def test_in_place_does_not_copy_the_list(self):
        values = [(i * 7919) % 100_003 for i in range(100_000)]
        expected = sorted(values, reverse=True)[499]
        result, peak = self.peak_bytes(kth_largest_in_place, values, 500)
        self.assertEqual(result, expected)
        self.assertLess(peak, 100_000)

    def test_every_order_of_a_list_with_ties(self):
        for values in set(permutations([0, 0, -1, 2, 2, -1])):
            for k, expected in enumerate([2, 2, 0, 0, -1, -1], start=1):
                for function in RANK_FUNCTIONS.values():
                    self.assertEqual(function(values, k), expected)

    def test_infinity_in_a_stream(self):
        stream = KthLargestStream(2, [-INF])
        self.assertIsNone(stream.current())
        self.assertEqual([stream.add(v) for v in (-INF, 0, INF, INF)], [-INF, -INF, 0, INF])

    def test_dropped_distinct_value_that_returns(self):
        # 1 leaves the best two and then comes back several times.
        self.assertEqual(kth_largest_distinct([1, 2, 3, 1, 1, 2, 3], 2), 2)
        self.assertEqual(kth_largest_distinct([1, 2, 3, 1, 1, 4], 3), 2)

    def test_most_frequent_values_that_arrive_last(self):
        values = [1, 2, 3, 4, 4, 5, 5, 5]
        self.assertEqual(set(top_k_frequent(values, 2)), {4, 5})


if __name__ == "__main__":
    unittest.main()

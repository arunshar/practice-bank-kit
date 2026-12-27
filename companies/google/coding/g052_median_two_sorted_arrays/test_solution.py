"""Tests for g052. Run with: practicebank test g052 --target solution"""

import random
import unittest

from solution import (
    MedianFinder,
    find_median_sorted_arrays,
    kth_smallest_two,
    median_k_sorted_heap,
    median_k_sorted_value_search,
)


def brute_median(arrays):
    merged = sorted(x for arr in arrays for x in arr)
    n = len(merged)
    if n % 2:
        return float(merged[n // 2])
    return (merged[n // 2 - 1] + merged[n // 2]) / 2.0


def brute_kth(a, b, k):
    return sorted(list(a) + list(b))[k - 1]


class TestTwoArrayExamples(unittest.TestCase):
    def test_odd_total(self):
        self.assertEqual(find_median_sorted_arrays([1, 3], [2]), 2.0)

    def test_even_total(self):
        self.assertEqual(find_median_sorted_arrays([1, 2], [3, 4]), 2.5)

    def test_one_side_empty(self):
        self.assertEqual(find_median_sorted_arrays([], [5]), 5.0)
        self.assertEqual(find_median_sorted_arrays([5], []), 5.0)

    def test_duplicates(self):
        self.assertEqual(find_median_sorted_arrays([1, 1], [1, 1]), 1.0)

    def test_disjoint_ranges(self):
        self.assertEqual(find_median_sorted_arrays([1, 2, 3], [10, 11, 12, 13]), 10.0)
        self.assertEqual(find_median_sorted_arrays([10, 11, 12, 13], [1, 2, 3]), 10.0)

    def test_both_empty_raises(self):
        with self.assertRaises(ValueError):
            find_median_sorted_arrays([], [])

    def test_returns_float(self):
        self.assertIsInstance(find_median_sorted_arrays([1], [2, 3]), float)

    def test_large_and_negative_values(self):
        big = 10**18
        self.assertEqual(find_median_sorted_arrays([-big], [big]), 0.0)
        self.assertEqual(find_median_sorted_arrays([-5, -3], [-4]), -4.0)

    def test_floats(self):
        self.assertAlmostEqual(find_median_sorted_arrays([0.5, 1.5], [1.0, 2.0]), 1.25)


class TestKthSmallest(unittest.TestCase):
    def test_basic(self):
        a, b = [1, 4, 9], [2, 3, 10, 11]
        for k in range(1, 8):
            self.assertEqual(kth_smallest_two(a, b, k), brute_kth(a, b, k))

    def test_one_empty(self):
        self.assertEqual(kth_smallest_two([], [7, 8], 2), 8)

    def test_bad_k(self):
        with self.assertRaises(ValueError):
            kth_smallest_two([1], [2], 0)
        with self.assertRaises(ValueError):
            kth_smallest_two([1], [2], 3)


class TestManyArrays(unittest.TestCase):
    def test_example(self):
        arrays = [[1, 4, 7], [2, 5], [3, 6, 8, 9]]
        self.assertEqual(median_k_sorted_heap(arrays), 5.0)
        self.assertEqual(median_k_sorted_value_search(arrays), 5.0)

    def test_with_empty_lists(self):
        arrays = [[], [2], [], [1, 3, 4]]
        self.assertEqual(median_k_sorted_heap(arrays), 2.5)
        self.assertEqual(median_k_sorted_value_search(arrays), 2.5)

    def test_single_element(self):
        self.assertEqual(median_k_sorted_heap([[42]]), 42.0)
        self.assertEqual(median_k_sorted_value_search([[42]]), 42.0)

    def test_all_ties(self):
        arrays = [[3, 3], [3], [3, 3, 3]]
        self.assertEqual(median_k_sorted_heap(arrays), 3.0)
        self.assertEqual(median_k_sorted_value_search(arrays), 3.0)

    def test_negative_values(self):
        arrays = [[-10, -3], [-7, -1, 0]]
        self.assertEqual(median_k_sorted_value_search(arrays), -3.0)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            median_k_sorted_heap([[], []])
        with self.assertRaises(ValueError):
            median_k_sorted_value_search([])


class TestMedianFinderContrast(unittest.TestCase):
    def test_stream(self):
        mf = MedianFinder()
        mf.add_num(1)
        mf.add_num(2)
        self.assertEqual(mf.find_median(), 1.5)
        mf.add_num(3)
        self.assertEqual(mf.find_median(), 2.0)


class TestRandomized(unittest.TestCase):
    def test_two_arrays_random(self):
        rng = random.Random(52)
        for _ in range(3000):
            m, n = rng.randint(0, 12), rng.randint(0, 12)
            if m + n == 0:
                continue
            a = sorted(rng.randint(-20, 20) for _ in range(m))
            b = sorted(rng.randint(-20, 20) for _ in range(n))
            self.assertEqual(find_median_sorted_arrays(a, b), brute_median([a, b]))
            k = rng.randint(1, m + n)
            self.assertEqual(kth_smallest_two(a, b, k), brute_kth(a, b, k))

    def test_many_arrays_random(self):
        rng = random.Random(4052)
        for _ in range(800):
            k = rng.randint(1, 6)
            arrays = [
                sorted(rng.randint(-50, 50) for _ in range(rng.randint(0, 8)))
                for _ in range(k)
            ]
            if sum(map(len, arrays)) == 0:
                continue
            expected = brute_median(arrays)
            self.assertEqual(median_k_sorted_heap(arrays), expected)
            self.assertEqual(median_k_sorted_value_search(arrays), expected)


class TestAdversarial(unittest.TestCase):
    def test_very_unequal_sizes(self):
        b = list(range(1, 100002))
        self.assertEqual(find_median_sorted_arrays([0], b), 50000.5)
        self.assertEqual(find_median_sorted_arrays([10 ** 6], b), 50001.5)

    def test_kth_bounds(self):
        a, b = [5, 6], [1, 2, 3]
        self.assertEqual(kth_smallest_two(a, b, 1), 1)
        self.assertEqual(kth_smallest_two(a, b, 5), 6)

    def test_interleaved_duplicates(self):
        self.assertEqual(find_median_sorted_arrays([1, 2, 2, 2], [2, 2, 3]), 2.0)

    def test_many_arrays_large(self):
        rng = random.Random(9)
        arrays = [sorted(rng.randint(-10 ** 9, 10 ** 9) for _ in range(5000)) for _ in range(20)]
        expected = brute_median(arrays)
        self.assertEqual(median_k_sorted_heap(arrays), expected)
        self.assertEqual(median_k_sorted_value_search(arrays), expected)


if __name__ == "__main__":
    unittest.main()

import itertools
import math
import random
import unittest

from solution import (
    MAX_VALUE,
    MODULUS,
    count_arrays,
    count_arrays_basic,
    count_arrays_in_range,
    count_strictly_increasing,
    smallest_array,
)


def digits_total(value):
    return sum(int(c) for c in str(value))


def brute(required, low, high, strict=False):
    """List every valid array, in lexicographic order, by plain enumeration."""
    pools = [
        [v for v in range(low, high + 1) if digits_total(v) == target]
        for target in required
    ]
    found = []
    for array in itertools.product(*pools):
        pairs = list(zip(array, array[1:]))
        if all(a < b if strict else a <= b for a, b in pairs):
            found.append(list(array))
    return found


class CountTests(unittest.TestCase):
    CASES = [
        ([1], 4),  # From the source.
        ([1, 1], 10),
        ([1, 2], 30),
        ([2, 1], 10),
        ([31], 1),
        ([31, 5], 1),
        ([31, 1], 0),
        ([5, 31, 5], 55),
        ([32], 0),
    ]

    def test_constants(self):
        self.assertEqual(MODULUS, 10**9 + 7)
        self.assertEqual(MAX_VALUE, 5000)

    def test_examples(self):
        for required, expected in self.CASES:
            for count in (count_arrays, count_arrays_basic):
                with self.subTest(required=required, count=count.__name__):
                    self.assertEqual(count(required), expected)

    def test_cap_is_included(self):
        # 5000 is the only value with digit sum 5 that can follow 4999.
        self.assertEqual(count_arrays([31, 5], 5000), 1)
        self.assertEqual(count_arrays([31, 5], 4999), 0)
        self.assertEqual(count_arrays_basic([31, 5], 4999), 0)

    def test_every_single_sum_partitions_the_values(self):
        self.assertEqual(sum(count_arrays([s]) for s in range(1, 32)), 5000)

    def test_equal_sums_match_closed_form_at_the_limit(self):
        # A non-decreasing array over g allowed values is a multiset.
        n = 5000
        for target in (1, 16, 31):
            g = sum(1 for v in range(1, 5001) if digits_total(v) == target)
            expected = math.comb(g + n - 1, n) % MODULUS
            self.assertEqual(count_arrays([target] * n), expected)

    def test_basic_version_reduces_modulo(self):
        n = 40
        g = sum(1 for v in range(1, 5001) if digits_total(v) == 16)
        expected = math.comb(g + n - 1, n) % MODULUS
        self.assertEqual(count_arrays_basic([16] * n), expected)

    def test_input_is_not_changed(self):
        required = [3, 4, 3]
        count_arrays(required)
        self.assertEqual(required, [3, 4, 3])

    def test_invalid(self):
        for count in (count_arrays, count_arrays_basic,
                      count_strictly_increasing, smallest_array):
            for bad in ([], [0], [3, -1], [2.0], [True], ["1"]):
                with self.subTest(count=count.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        count(bad)
            for cap in (0, -5, 2.5, True):
                with self.subTest(count=count.__name__, cap=cap):
                    with self.assertRaises(ValueError):
                        count([1], cap)


class VariantTests(unittest.TestCase):
    def test_strict(self):
        self.assertEqual(count_strictly_increasing([1]), 4)
        self.assertEqual(count_strictly_increasing([1, 1]), 6)
        self.assertEqual(count_strictly_increasing([1] * 4), 1)
        self.assertEqual(count_strictly_increasing([1] * 5), 0)

    def test_range(self):
        self.assertEqual(count_arrays_in_range([1], 10, 100), 2)
        self.assertEqual(count_arrays_in_range([1], 11, 99), 0)
        self.assertEqual(count_arrays_in_range([1, 1], 10, 10), 1)
        self.assertEqual(count_arrays_in_range([1, 2], 1, 5000), 30)
        for low, high in ((0, 5), (-3, 5), (6, 5), (1, 0), (1.0, 5)):
            with self.assertRaises(ValueError):
                count_arrays_in_range([1], low, high)

    def test_smallest_array(self):
        self.assertEqual(smallest_array([1]), [1])
        self.assertEqual(smallest_array([1, 1]), [1, 1])
        self.assertEqual(smallest_array([5, 3, 9, 1]), [5, 12, 18, 100])
        self.assertEqual(smallest_array([31, 5]), [4999, 5000])
        self.assertIsNone(smallest_array([31, 1]))
        self.assertIsNone(smallest_array([32]))


class RandomTests(unittest.TestCase):
    def test_against_enumeration(self):
        rng = random.Random(34)
        nonzero = 0
        for _ in range(400):
            cap = rng.randint(1, 60)
            required = [rng.randint(1, 10) for _ in range(rng.randint(1, 4))]
            low = rng.randint(1, cap)
            with self.subTest(required=required, low=low, cap=cap):
                arrays = brute(required, 1, cap)
                nonzero += bool(arrays)
                self.assertEqual(count_arrays(required, cap), len(arrays))
                self.assertEqual(count_arrays_basic(required, cap), len(arrays))
                self.assertEqual(smallest_array(required, cap),
                                 arrays[0] if arrays else None)
                self.assertEqual(count_strictly_increasing(required, cap),
                                 len(brute(required, 1, cap, strict=True)))
                self.assertEqual(count_arrays_in_range(required, low, cap),
                                 len(brute(required, low, cap)))
        self.assertGreater(nonzero, 100)

    def test_two_versions_agree_at_full_cap(self):
        rng = random.Random(35)
        for _ in range(5):
            required = [rng.randint(8, 24) for _ in range(30)]
            self.assertEqual(count_arrays(required), count_arrays_basic(required))


class AdversarialTests(unittest.TestCase):
    def test_closed_forms_above_the_modulus(self):
        # Strict arrays over g values are subsets, and they are not multisets.
        g, n = 365, 180
        self.assertEqual(
            count_strictly_increasing([16] * n), math.comb(g, n) % MODULUS)
        self.assertEqual(count_strictly_increasing([16] * g), 1)
        self.assertEqual(count_strictly_increasing([16] * (g + 1)), 0)
        inside = sum(1 for v in range(1234, 4322) if digits_total(v) == 16)
        self.assertEqual(count_arrays_in_range([16] * n, 1234, 4321),
                         math.comb(inside + n - 1, n) % MODULUS)

    def test_empty_middle_row_stays_zero(self):
        # No value has digit sum 32, so later rows must not recover.
        for count in (count_arrays, count_arrays_basic, count_strictly_increasing):
            self.assertEqual(count([1, 32, 1]), 0)
        self.assertIsNone(smallest_array([1, 32, 1]))

    def test_smallest_cap(self):
        for count in (count_arrays, count_arrays_basic):
            self.assertEqual(count([1, 1, 1], 1), 1)
            self.assertEqual(count([1, 2], 1), 0)

    def test_non_ascii_digit_is_rejected(self):
        with self.assertRaises(ValueError):
            count_arrays(["\u0661"])


if __name__ == "__main__":
    unittest.main()

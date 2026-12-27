"""Tests for m082. They import only from the module solution."""

import random
import unittest

from solution import (
    count_equal,
    first_index_above,
    first_index_above_reader,
    first_index_at_least,
    first_index_below_descending,
    last_index_at_most,
)

EXAMPLES = [
    ([1, 3, 5, 7], 4, 2),
    ([1, 3, 5, 7], 3, 2),
    ([2, 4, 4, 4, 9], 4, 4),
    ([2, 4, 4, 4, 9], 3, 1),
    ([2, 4, 6], 1, 0),
    ([2, 4, 6], 6, None),
    ([5, 5, 5], 5, None),
    ([], 0, None),
]


class CountingList:
    """A read-only list that counts reads and rejects bad indices."""

    def __init__(self, values):
        self._values = values
        self.reads = 0

    def __len__(self):
        return len(self._values)

    def __getitem__(self, index):
        if not 0 <= index < len(self._values):
            raise AssertionError(f"read outside the list: {index}")
        self.reads += 1
        return self._values[index]


class CountingReader:
    """A reader over a list. It gives None past the end and counts calls."""

    def __init__(self, values):
        self._values = values
        self.reads = 0

    def __call__(self, index):
        if index < 0:
            raise AssertionError(f"negative index: {index}")
        self.reads += 1
        return self._values[index] if index < len(self._values) else None


def scan_first(values, test):
    for index, value in enumerate(values):
        if test(value):
            return index
    return None


def scan_last(values, test):
    found = None
    for index, value in enumerate(values):
        if test(value):
            found = index
    return found


class BaseProblem(unittest.TestCase):
    def test_examples(self):
        for values, k, expected in EXAMPLES:
            with self.subTest(values=values, k=k):
                self.assertEqual(first_index_above(values, k), expected)

    def test_one_value(self):
        self.assertEqual(first_index_above([4], 3), 0)
        self.assertIsNone(first_index_above([4], 4))
        self.assertIsNone(first_index_above([4], 5))

    def test_only_the_last_value_is_above(self):
        self.assertEqual(first_index_above([1, 1, 1, 2], 1), 3)

    def test_negative_and_fractional_values(self):
        self.assertEqual(first_index_above([-5, -3, -3, 0], -3), 3)
        self.assertEqual(first_index_above([0.5, 1.5, 2.5], 1.5), 2)
        self.assertEqual(first_index_above([1, 2, 3], 1.5), 1)

    def test_infinite_k(self):
        self.assertEqual(first_index_above([1, 2], float("-inf")), 0)
        self.assertIsNone(first_index_above([1, 2], float("inf")))

    def test_large_integers_against_a_float(self):
        # A conversion to float would make these two values look equal.
        big = 2**53
        self.assertEqual(first_index_above([big, big + 1], float(big)), 1)
        self.assertEqual(count_equal([big, big + 1], float(big)), 1)

    def test_signed_zeros_are_equal(self):
        self.assertIsNone(first_index_above([-0.0, 0.0, 0], -0.0))
        self.assertEqual(count_equal([-1, -0.0, 0.0, 0, 1], 0), 3)

    def test_input_is_not_changed(self):
        values = [1, 2, 2, 3]
        first_index_above(values, 2)
        self.assertEqual(values, [1, 2, 2, 3])

    def test_read_count(self):
        # n.bit_length() equals ceil(log2(n + 1)).
        for size in list(range(0, 40)) + [1000, 1023, 1024]:
            for k in range(-1, size + 1):
                data = CountingList(range(size))
                expected = k + 1 if k + 1 < size else None
                self.assertEqual(first_index_above(data, k), expected)
                self.assertLessEqual(data.reads, size.bit_length())

    def test_very_long_input(self):
        self.assertEqual(first_index_above(range(10**15), 10**14), 10**14 + 1)


class Variants(unittest.TestCase):
    def test_at_least(self):
        self.assertEqual(first_index_at_least([2, 4, 4, 4, 9], 4), 1)
        self.assertEqual(first_index_at_least([2, 4, 4, 4, 9], 5), 4)
        self.assertEqual(first_index_at_least([2, 4], 2), 0)
        self.assertIsNone(first_index_at_least([2, 4], 5))
        self.assertIsNone(first_index_at_least([], 5))

    def test_last_at_most(self):
        self.assertEqual(last_index_at_most([2, 4, 4, 4, 9], 4), 3)
        self.assertEqual(last_index_at_most([2, 4], 9), 1)
        self.assertEqual(last_index_at_most([2, 4], 2), 0)
        self.assertIsNone(last_index_at_most([2, 4], 1))
        self.assertIsNone(last_index_at_most([], 1))

    def test_count_equal(self):
        self.assertEqual(count_equal([2, 4, 4, 4, 9], 4), 3)
        self.assertEqual(count_equal([2, 4, 4, 4, 9], 5), 0)
        self.assertEqual(count_equal([7, 7], 7), 2)
        self.assertEqual(count_equal([], 7), 0)

    def test_count_equal_does_not_walk_the_copies(self):
        data = CountingList([4] * 100_000)
        self.assertEqual(count_equal(data, 4), 100_000)
        self.assertLessEqual(data.reads, 2 * (100_000).bit_length())

    def test_descending(self):
        self.assertEqual(first_index_below_descending([9, 4, 4, 2], 4), 3)
        self.assertEqual(first_index_below_descending([9, 4], 10), 0)
        self.assertIsNone(first_index_below_descending([9, 4], 4))
        self.assertIsNone(first_index_below_descending([], 4))

    def test_reader_examples(self):
        for values, k, expected in EXAMPLES:
            with self.subTest(values=values, k=k):
                reader = CountingReader(values)
                self.assertEqual(first_index_above_reader(reader, k), expected)

    def test_reader_count_depends_on_the_answer(self):
        size = 100_000
        for k in [-1, 0, 1, 2, 5, 6, 7, 100, 65_534, size - 2, size - 1]:
            with self.subTest(k=k):
                reader = CountingReader(range(size))
                expected = k + 1 if k + 1 < size else None
                self.assertEqual(first_index_above_reader(reader, k), expected)
                stop = min(k + 1, size)
                self.assertLessEqual(reader.reads, 2 * stop.bit_length() + 1)

    def test_reader_with_data_that_ends_near_a_probe(self):
        # The probes are 0, 1, 3, 7 and 15, so these lengths surround them.
        for size in range(18):
            with self.subTest(size=size):
                self.assertIsNone(
                    first_index_above_reader(CountingReader([4] * size), 4)
                )
                self.assertEqual(
                    first_index_above_reader(CountingReader([4] * size + [5]), 4),
                    size,
                )

    def test_reader_on_endless_data(self):
        self.assertEqual(first_index_above_reader(lambda i: 3 * i, 300), 101)


class Validation(unittest.TestCase):
    def test_nan_is_rejected(self):
        nan = float("nan")
        for function in (
            first_index_above,
            first_index_at_least,
            last_index_at_most,
            count_equal,
            first_index_below_descending,
        ):
            for values in ([], [1, 2]):
                with self.subTest(function=function.__name__, values=values):
                    with self.assertRaises(ValueError):
                        function(values, nan)
        with self.assertRaises(ValueError):
            first_index_above_reader(CountingReader([1, 2]), nan)


class Randomized(unittest.TestCase):
    def test_against_a_full_scan(self):
        rng = random.Random(82)
        for _ in range(5000):
            size = rng.randint(0, 20)
            spread = rng.choice([1, 4, 30])
            values = sorted(rng.randint(-spread, spread) for _ in range(size))
            k = rng.randint(-spread - 1, spread + 1)
            down = values[::-1]
            with self.subTest(values=values, k=k):
                above = scan_first(values, lambda v: v > k)
                self.assertEqual(first_index_above(values, k), above)
                self.assertEqual(
                    first_index_above_reader(CountingReader(values), k), above
                )
                self.assertEqual(
                    first_index_at_least(values, k),
                    scan_first(values, lambda v: v >= k),
                )
                self.assertEqual(
                    last_index_at_most(values, k),
                    scan_last(values, lambda v: v <= k),
                )
                self.assertEqual(count_equal(values, k), values.count(k))
                self.assertEqual(
                    first_index_below_descending(down, k),
                    scan_first(down, lambda v: v < k),
                )


if __name__ == "__main__":
    unittest.main()

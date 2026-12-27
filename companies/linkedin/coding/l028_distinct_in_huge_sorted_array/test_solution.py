"""Tests for l028: count distinct values in a huge sorted array."""

import random
import unittest
from bisect import bisect_right
from itertools import groupby, product

from solution import (
    count_distinct,
    count_distinct_any_k,
    count_distinct_in_range,
    value_counts,
)


class VirtualArray:
    """A sorted array given as (value, run length) pairs. It counts reads."""

    def __init__(self, runs):
        self.run_values = [value for value, _ in runs]
        self.run_ends = []
        total = 0
        for _, length in runs:
            total += length
            self.run_ends.append(total)
        self.length = total
        self.reads = 0

    def __len__(self):
        return self.length

    def __getitem__(self, index):
        if type(index) is not int:
            raise AssertionError("only single int positions may be read")
        if not 0 <= index < self.length:
            raise AssertionError(f"read outside the array: {index}")
        self.reads += 1
        return self.run_values[bisect_right(self.run_ends, index)]

    def __iter__(self):
        raise AssertionError("the array must not be scanned")


def as_virtual(values):
    return VirtualArray([(value, len(list(group))) for value, group in groupby(values)])


def whole_range(values):
    return count_distinct_in_range(values, 0, len(values) - 1)


def brute_count(values):
    seen = []
    for value in values:
        if value not in seen:
            seen.append(value)
    return len(seen)


def brute_pairs(values):
    return [(value, values.count(value)) for value in sorted(set(values))]


COUNTERS = (count_distinct, whole_range, count_distinct_any_k)

BIG_N = 2_000_000_000
BIG_K = 300


def big_even():
    base, extra = divmod(BIG_N, BIG_K)
    return [(i, base + (i < extra)) for i in range(BIG_K)]


def big_one_long_run_first():
    return [(0, BIG_N - BIG_K + 1)] + [(i, 1) for i in range(1, BIG_K)]


def big_one_long_run_last():
    return [(i, 1) for i in range(BIG_K - 1)] + [(BIG_K, BIG_N - BIG_K + 1)]


class TestCounters(unittest.TestCase):
    def check(self, values, expected):
        for counter in COUNTERS:
            with self.subTest(counter=counter.__name__, values=values[:12]):
                self.assertEqual(counter(values), expected)
                self.assertEqual(counter(as_virtual(values)), expected)

    def test_examples(self):
        self.check([1, 1, 2, 2, 2, 5], 3)
        self.check([7, 7, 7, 7], 1)
        self.check([1, 2, 3, 4], 4)
        self.check([4], 1)
        self.check([], 0)

    def test_final_run(self):
        self.check([1, 1, 1, 2], 2)
        self.check([1, 2, 2, 2], 2)
        self.check([1, 1, 2, 2], 2)

    def test_two_entries(self):
        self.check([3, 3], 1)
        self.check([3, 4], 2)

    def test_value_crosses_the_middle(self):
        self.check([1, 2, 2, 3], 3)
        self.check([1, 2, 2, 2, 3], 3)
        self.check([1, 1, 2, 2, 2, 2, 3, 3], 3)

    def test_negative_numbers_strings_and_mixed_numbers(self):
        self.check([-5, -5, -1, 0, 0, 8], 4)
        self.check(["a", "a", "b", "c", "c"], 3)
        self.check([1, 1.0, 2], 2)

    def test_none_is_an_ordinary_value(self):
        self.check([None, None], 1)

    def test_every_small_sorted_array(self):
        for length in range(9):
            for steps in product((0, 1), repeat=max(length - 1, 0)):
                values = [0] if length else []
                for step in steps:
                    values.append(values[-1] + step)
                self.check(values, brute_count(values))

    def test_random_against_brute_force(self):
        rng = random.Random(28)
        for _ in range(500):
            length = rng.randint(0, 80)
            high = rng.choice((1, 3, 10, 200))
            values = sorted(rng.randint(-high, high) for _ in range(length))
            self.check(values, brute_count(values))

    def test_input_is_not_changed(self):
        values = [1, 1, 2, 3, 3]
        for counter in COUNTERS:
            counter(values)
            self.assertEqual(values, [1, 1, 2, 3, 3])


class TestReads(unittest.TestCase):
    def check_budget(self, function, budget, expected):
        for build in (big_even, big_one_long_run_first, big_one_long_run_last):
            with self.subTest(function=function.__name__, shape=build.__name__):
                runs = build()
                array = VirtualArray(runs)
                self.assertEqual(len(array), BIG_N)
                self.assertEqual(function(array), expected(runs))
                self.assertLessEqual(array.reads, budget * BIG_K)

    def test_billions_of_entries(self):
        self.check_budget(count_distinct, 40, len)
        self.check_budget(whole_range, 200, len)
        self.check_budget(count_distinct_any_k, 60, len)
        self.check_budget(value_counts, 60, list)

    def test_one_value_in_a_huge_array(self):
        for counter in COUNTERS:
            array = VirtualArray([("x", BIG_N)])
            self.assertEqual(counter(array), 1)
            self.assertLessEqual(array.reads, 100)

    def test_any_k_reads_at_most_three_n(self):
        for run_length in (1, 2, 3, 4, 5, 9, 1000):
            array = VirtualArray([(i, run_length) for i in range(5000)])
            self.assertEqual(count_distinct_any_k(array), 5000)
            self.assertLessEqual(array.reads, 3 * len(array))


class TestRange(unittest.TestCase):
    VALUES = [1, 1, 2, 2, 2, 5]

    def test_parts_of_the_array(self):
        self.assertEqual(count_distinct_in_range(self.VALUES, 0, 5), 3)
        self.assertEqual(count_distinct_in_range(self.VALUES, 1, 2), 2)
        self.assertEqual(count_distinct_in_range(self.VALUES, 2, 4), 1)
        self.assertEqual(count_distinct_in_range(self.VALUES, 5, 5), 1)

    def test_empty_ranges(self):
        self.assertEqual(count_distinct_in_range(self.VALUES, 3, 2), 0)
        self.assertEqual(count_distinct_in_range(self.VALUES, 5, 0), 0)
        self.assertEqual(count_distinct_in_range(self.VALUES, 6, 5), 0)
        self.assertEqual(count_distinct_in_range(self.VALUES, 0, -1), 0)
        self.assertEqual(count_distinct_in_range([], 0, -1), 0)

    def test_bad_positions(self):
        bad = [(-1, 3), (0, 6), (7, 5), (0, -2), (True, 3), (0, True), (0.0, 3), (0, "3"), (None, 3)]
        for start, end in bad:
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    count_distinct_in_range(self.VALUES, start, end)
        for start, end in ((0, 0), (1, 0), (1, -1), (-1, -1)):
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    count_distinct_in_range([], start, end)

    def test_every_range_of_random_arrays(self):
        rng = random.Random(29)
        for _ in range(40):
            values = sorted(rng.randint(0, 6) for _ in range(rng.randint(1, 14)))
            for start in range(len(values)):
                for end in range(start, len(values)):
                    expected = brute_count(values[start : end + 1])
                    self.assertEqual(count_distinct_in_range(values, start, end), expected)


class TestValueCounts(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(value_counts([1, 1, 2, 2, 2, 5]), [(1, 2), (2, 3), (5, 1)])
        self.assertEqual(value_counts([7, 7, 7, 7]), [(7, 4)])
        self.assertEqual(value_counts([]), [])

    def test_value_is_the_first_entry_of_the_group(self):
        value, count = value_counts([1, 1.0])[0]
        self.assertIs(type(value), int)
        self.assertEqual(count, 2)

    def test_random_against_brute_force(self):
        rng = random.Random(30)
        for _ in range(500):
            values = sorted(rng.randint(0, 9) for _ in range(rng.randint(0, 70)))
            self.assertEqual(value_counts(values), brute_pairs(values))


class TestAdversarial(unittest.TestCase):
    def test_run_lengths_around_powers_of_two(self):
        for power in range(1, 12):
            for length in (2**power - 1, 2**power, 2**power + 1):
                for lengths in ((length,), (length, 1), (1, length), (length, length, 2)):
                    runs = [(-i, size) for i, size in enumerate(lengths)][::-1]
                    with self.subTest(runs=runs):
                        for counter in COUNTERS:
                            self.assertEqual(counter(VirtualArray(runs)), len(runs))
                        self.assertEqual(value_counts(VirtualArray(runs)), runs)
                        array = VirtualArray(runs)
                        count_distinct_any_k(array)
                        self.assertLessEqual(array.reads, 2 * len(array))

    def test_part_of_a_huge_array(self):
        # Entry i holds i // 1000, so a range covers known values.
        array = VirtualArray([(i, 1000) for i in range(100_000)])
        for start, end in ((999, 1000), (1000, 1999), (999, 2000), (500, 99_999_500)):
            with self.subTest(start=start, end=end):
                expected = end // 1000 - start // 1000 + 1
                self.assertEqual(count_distinct_in_range(array, start, end), expected)

    def test_all_distinct_read_counts(self):
        # The recursive form stays linear here, and plain jumping does not.
        n = 4096
        reads = {}
        for counter in COUNTERS:
            array = VirtualArray([(i, 1) for i in range(n)])
            self.assertEqual(counter(array), n)
            reads[counter.__name__] = array.reads
        self.assertLessEqual(reads["whole_range"], 2 * n)
        self.assertLessEqual(reads["count_distinct_any_k"], 2 * n)
        self.assertGreater(reads["count_distinct"], 5 * n)


if __name__ == "__main__":
    unittest.main()

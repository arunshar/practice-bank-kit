"""Tests for l008. The array object and the brute force live in this file."""

import json
import random
import threading
import time
import unittest

from solution import (
    arraySum,
    sum_kd_array,
    sum_kd_array_alternative,
    sum_positions,
    sum_with_workers,
)


def product(sizes):
    result = 1
    for size in sizes:
        result *= size
    return result


class FakeArray:
    """A strict row-major array that records every read."""

    def __init__(self, sizes, values):
        if len(values) != product(sizes):
            raise AssertionError("the test data does not fit the sizes")
        self._sizes = list(sizes)
        self._values = list(values)
        self.reads = []

    def getDims(self):
        return list(self._sizes)

    def get(self, indices):
        if len(indices) != len(self._sizes):
            raise AssertionError("wrong number of indices")
        position = 0
        for index, size in zip(indices, self._sizes):
            if not 0 <= index < size:
                raise AssertionError(f"index {index} is outside size {size}")
            position = position * size + index
        self.reads.append(position)
        return self._values[position]


class NoSizesArray:
    """Offers get only, as in the version with a separate size list."""

    def __init__(self, sizes, values):
        self._inner = FakeArray(sizes, values)

    def get(self, indices):
        return self._inner.get(indices)


def with_workers(array, sizes):
    return sum_with_workers(array, sizes, 3)


def all_positions(array, sizes):
    return sum_positions(array, sizes, 0, product(sizes))


FULL_SUMS = [
    ("arraySum", lambda array, sizes: arraySum(array)),
    ("sum_kd_array", sum_kd_array),
    ("sum_kd_array_alternative", sum_kd_array_alternative),
    ("sum_positions", all_positions),
    ("sum_with_workers", with_workers),
]


class FullSumTest(unittest.TestCase):
    def check(self, sizes, values, expected):
        for name, function in FULL_SUMS:
            with self.subTest(function=name, sizes=sizes):
                array = FakeArray(sizes, values)
                self.assertEqual(function(array, sizes), expected)
                # Every element is read exactly once.
                self.assertEqual(sorted(array.reads), list(range(len(values))))

    def test_source_example(self):
        data = json.loads('{"dimensions": [2, 3], "values": [1, 2, 3, 4, 5, 6]}')
        self.check(data["dimensions"], data["values"], 21)

    def test_two_by_two_by_three(self):
        values = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
        self.assertEqual(FakeArray([2, 2, 3], values).get([0, 1, 2]), 6)
        self.check([2, 2, 3], values, 78)

    def test_one_dimension(self):
        self.check([4], [5, -5, 9, 1], 10)

    def test_all_sizes_one(self):
        self.check([1, 1, 1], [-7], -7)

    def test_size_one_in_each_place(self):
        for sizes in ([1, 2, 3], [2, 1, 3], [2, 3, 1], [1, 2, 1, 3, 1]):
            self.check(sizes, [1, 10, 100, 1000, 10000, 100000], 111111)

    def test_size_zero_in_each_place(self):
        for sizes in ([0], [0, 3], [3, 0], [3, 0, 2], [0, 0], [1, 0]):
            self.check(sizes, [], 0)

    def test_no_dimensions_means_one_element(self):
        self.check([], [42], 42)

    def test_values_at_the_limits(self):
        self.check([2, 2], [10**9] * 4, 4 * 10**9)
        self.check([2, 2], [-(10**9)] * 4, -4 * 10**9)

    def test_fifteen_dimensions(self):
        self.check([2] * 15, [1] * 2**15, 2**15)

    def test_largest_source_size(self):
        array = FakeArray([200000], range(200000))
        self.assertEqual(sum_kd_array(array, [200000]), 199999 * 100000)

    def test_object_without_get_dims(self):
        for function in (sum_kd_array, sum_kd_array_alternative, with_workers):
            self.assertEqual(function(NoSizesArray([2, 2], [1, 2, 3, 4]), [2, 2]), 10)

    def test_thousands_of_dimensions(self):
        sizes = [1] * 2500 + [2] + [1] * 2500 + [3]
        array = FakeArray(sizes, [1, 2, 3, 4, 5, 6])
        self.assertEqual(sum_kd_array(array, sizes), 21)
        self.assertEqual(sum_with_workers(array, sizes, 2), 21)

    def test_five_hundred_dimensions_for_the_alternative(self):
        sizes = [1] * 499 + [3]
        array = FakeArray(sizes, [1, 2, 3])
        self.assertEqual(sum_kd_array_alternative(array, sizes), 6)

    def test_input_sizes_are_not_changed(self):
        for name, function in FULL_SUMS:
            with self.subTest(function=name):
                sizes = [2, 1, 2]
                function(FakeArray(sizes, [1, 2, 3, 4]), sizes)
                self.assertEqual(sizes, [2, 1, 2])

    def test_sizes_may_be_a_tuple(self):
        self.assertEqual(sum_kd_array(FakeArray((2, 2), [1, 2, 3, 4]), (2, 2)), 10)

    def test_invalid_sizes(self):
        class BadSizes:
            def __init__(self, sizes):
                self.sizes = sizes

            def getDims(self):
                return self.sizes

            def get(self, indices):
                raise AssertionError("get must not be called")

        functions = [
            ("arraySum", lambda array, sizes: arraySum(array)),
            ("sum_kd_array", sum_kd_array),
            ("sum_kd_array_alternative", sum_kd_array_alternative),
            ("sum_positions", lambda array, sizes: sum_positions(array, sizes, 0, 0)),
            ("sum_with_workers", with_workers),
        ]
        for sizes in ([-1], [2, -3], [0, -1], [-1, 0], [-2, -2], [2.0], ["2"], [True]):
            for name, function in functions:
                with self.subTest(function=name, sizes=sizes):
                    with self.assertRaises(ValueError):
                        function(BadSizes(sizes), sizes)


class PositionsTest(unittest.TestCase):
    def test_every_range_of_small_arrays(self):
        for sizes in ([2, 3], [3, 1, 2], [2, 2, 2], [5], [1, 1], [], [2, 0]):
            count = product(sizes)
            values = [10**i for i in range(count)]
            for start in range(count + 1):
                for stop in range(start, count + 1):
                    with self.subTest(sizes=sizes, start=start, stop=stop):
                        array = FakeArray(sizes, values)
                        got = sum_positions(array, sizes, start, stop)
                        self.assertEqual(got, sum(values[start:stop]))
                        self.assertEqual(sorted(array.reads), list(range(start, stop)))

    def test_invalid_ranges(self):
        array = FakeArray([2, 3], [1, 2, 3, 4, 5, 6])
        for start, stop in ((-1, 2), (3, 2), (0, 7), (7, 7), (-2, -1), (0.0, 1), (0, "1")):
            with self.subTest(start=start, stop=stop):
                with self.assertRaises(ValueError):
                    sum_positions(array, [2, 3], start, stop)


class WorkersTest(unittest.TestCase):
    def test_worker_counts(self):
        for workers in (1, 2, 3, 5, 6, 7, 50):
            with self.subTest(workers=workers):
                array = FakeArray([2, 3], [1, 2, 3, 4, 5, 6])
                self.assertEqual(sum_with_workers(array, [2, 3], workers), 21)
                self.assertEqual(sorted(array.reads), [0, 1, 2, 3, 4, 5])

    def test_invalid_worker_counts(self):
        for sizes, values in (([2], [1, 2]), ([0], [])):
            for workers in (0, -1, 1.5, None, True):
                with self.subTest(sizes=sizes, workers=workers):
                    with self.assertRaises(ValueError):
                        sum_with_workers(FakeArray(sizes, values), sizes, workers)

    def test_reads_overlap_in_time(self):
        barrier = threading.Barrier(2)

        class WaitingArray:
            def get(self, indices):
                barrier.wait(timeout=3)  # Fails unless two reads overlap.
                return indices[0] + 1

        self.assertEqual(sum_with_workers(WaitingArray(), [2], 2), 3)

    def test_error_from_get_reaches_the_caller(self):
        class BrokenArray:
            def get(self, indices):
                raise OSError("read failed")

        with self.assertRaises(OSError):
            sum_with_workers(BrokenArray(), [2, 2], 2)


class RandomTest(unittest.TestCase):
    def test_against_brute_force(self):
        """The brute force adds the flat value list, which the solution never sees."""
        rng = random.Random(8)
        for _ in range(400):
            sizes = [rng.choice([0, 1, 1, 2, 2, 3, 3, 4]) for _ in range(rng.randint(0, 6))]
            values = [rng.randint(-(10**9), 10**9) for _ in range(product(sizes))]
            expected = 0
            for value in values:
                expected += value
            for name, function in FULL_SUMS:
                with self.subTest(function=name, sizes=sizes):
                    array = FakeArray(sizes, values)
                    self.assertEqual(function(array, sizes), expected)
                    self.assertEqual(sorted(array.reads), list(range(len(values))))


class AdversarialTest(unittest.TestCase):
    def test_threads_do_not_share_an_index_list(self):
        class SlowArray:
            def get(self, indices):
                before = list(indices)
                time.sleep(0.002)
                if list(indices) != before:
                    raise AssertionError("the index list changed during a read")
                return indices[0] * 100 + indices[1] * 10 + indices[2]

        expected = sum(100 * a + 10 * b + c for a in range(3) for b in range(2) for c in range(4))
        self.assertEqual(sum_with_workers(SlowArray(), [3, 2, 4], 6), expected)

    def test_range_that_starts_inside_with_thousands_of_axes(self):
        sizes = [2] + [1] * 3000 + [3] + [1] * 3000
        array = FakeArray(sizes, [1, 10, 100, 1000, 10000, 100000])
        self.assertEqual(sum_positions(array, sizes, 2, 5), 11100)
        self.assertEqual(array.reads, [2, 3, 4])

    def test_large_first_axis_then_sizes_of_one(self):
        # This shape gives the recursive style its largest number of calls.
        sizes = [2000] + [1] * 14
        for name, function in FULL_SUMS:
            with self.subTest(function=name):
                array = FakeArray(sizes, range(2000))
                self.assertEqual(function(array, sizes), 1999 * 1000)
                self.assertEqual(len(array.reads), 2000)


if __name__ == "__main__":
    unittest.main()

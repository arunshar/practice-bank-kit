"""Tests for p127: Kth largest value in an unsorted array."""

import random
import tracemalloc
import unittest

from solution import (
    kth_largest,
    kth_largest_distinct,
    kth_largest_from_stream,
    kth_largest_in_range,
    kth_largest_guaranteed,
)


def in_wide_range(nums, k):
    return kth_largest_in_range(nums, k, -10_000, 10_000)


def in_tight_range(nums, k):
    return kth_largest_in_range(nums, k, min(nums, default=0), max(nums, default=0))


def from_one_pass(nums, k):
    return kth_largest_from_stream((value for value in nums), k)


# Every function here must agree when copies count separately.
SAME_CONTRACT = {
    "kth_largest": kth_largest,
    "stream": from_one_pass,
    "wide range": in_wide_range,
    "tight range": in_tight_range,
    "guaranteed": kth_largest_guaranteed,
}


class CountingInt(int):
    """An integer that counts how often it is ordered against another one."""

    comparisons = 0

    def __lt__(self, other):
        CountingInt.comparisons += 1
        return int(self) < int(other)

    def __gt__(self, other):
        CountingInt.comparisons += 1
        return int(self) > int(other)


def brute_force(nums, k):
    """Apply the definition: fewer than k values are larger, at least k are as large."""
    for candidate in nums:
        larger = sum(1 for value in nums if value > candidate)
        equal = sum(1 for value in nums if value == candidate)
        if larger < k <= larger + equal:
            return candidate
    raise AssertionError("no answer")


class PositionTests(unittest.TestCase):
    def check(self, nums, k, expected):
        for name, function in SAME_CONTRACT.items():
            with self.subTest(function=name, k=k):
                self.assertEqual(function(nums, k), expected)

    def test_source_example_one(self):
        self.check([3, 2, 1, 5, 6, 4], 2, 5)

    def test_source_example_two(self):
        self.check([3, 2, 3, 1, 2, 4, 5, 5, 6], 4, 4)

    def test_own_examples(self):
        self.check([7], 1, 7)
        self.check([-1, -5, -3], 3, -5)
        self.check([2, 2, 2, 2], 3, 2)

    def test_first_and_last_position(self):
        nums = [4, -2, 9, 0, 9, -7]
        self.check(nums, 1, 9)
        self.check(nums, 2, 9)
        self.check(nums, 3, 4)
        self.check(nums, 6, -7)

    def test_limits_of_the_value_range(self):
        self.check([10_000, -10_000], 1, 10_000)
        self.check([10_000, -10_000], 2, -10_000)

    def test_every_position_of_a_list_with_copies(self):
        nums = [1, 3, 3, 2, 1, 3, 2]
        for k, expected in enumerate([3, 3, 3, 2, 2, 1, 1], start=1):
            self.check(nums, k, expected)

    def test_lists_around_multiples_of_five(self):
        for size in (4, 5, 6, 9, 10, 11, 25, 26):
            nums = [(index * 7) % size if size % 7 else index for index in range(size)]
            for k in range(1, size + 1):
                self.check(nums, k, brute_force(nums, k))

    def test_random_lists_against_brute_force(self):
        rng = random.Random(23)
        for _ in range(500):
            size = rng.randint(1, 30)
            spread = rng.choice([0, 1, 3, 50])
            nums = [rng.randint(-spread, spread) for _ in range(size)]
            k = rng.randint(1, size)
            self.check(nums, k, brute_force(nums, k))

    def test_outliers_around_a_long_run_of_copies(self):
        nums = [0] * 400 + [-3, -2, 7, 8, 9]
        random.Random(127).shuffle(nums)
        for k, expected in ((1, 9), (2, 8), (3, 7), (4, 0), (403, 0), (404, -2), (405, -3)):
            self.check(nums, k, expected)

    def test_full_size_inputs(self):
        size = 100_000
        rng = random.Random(215)
        half = size // 2
        shuffled = [value % 20_001 - 10_000 for value in range(size)]
        rng.shuffle(shuffled)
        cases = {
            "all equal": [5] * size,
            "ascending": [index // 5 - 10_000 for index in range(size)],
            "descending": [10_000 - index // 5 for index in range(size)],
            "two values": [index % 2 for index in range(size)],
            "shuffled": shuffled,
        }
        for name, nums in cases.items():
            with self.subTest(case=name):
                self.check(nums, half, sorted(nums)[size - half])

    def test_partition_work_stays_linear(self):
        # Orders that hurt a fixed pivot rule. Count comparisons, not seconds.
        size = 4000
        organ_pipe = list(range(size // 2)) + list(range(size // 2, 0, -1))
        cases = {
            "ascending": list(range(size)),
            "descending": list(range(size, 0, -1)),
            "organ pipe": organ_pipe,
            "one outlier": [0] * (size - 1) + [1],
        }
        state = random.getstate()
        random.seed(31)
        try:
            for name, nums in cases.items():
                for k in (1, size // 2, size):
                    expected = sorted(nums)[size - k]
                    for function in (kth_largest, kth_largest_guaranteed):
                        with self.subTest(case=name, k=k, function=function.__name__):
                            CountingInt.comparisons = 0
                            items = [CountingInt(value) for value in nums]
                            self.assertEqual(int(function(items, k)), expected)
                            self.assertLess(CountingInt.comparisons, 60 * size)
        finally:
            random.setstate(state)

    def test_large_neighbors_that_floats_would_merge(self):
        big = 2**60
        nums = [big, big + 2, big + 1, -big, -big - 1]
        for function in (kth_largest, from_one_pass, kth_largest_guaranteed):
            got = [function(nums, k) for k in range(1, 6)]
            self.assertEqual(got, [big + 2, big + 1, big, -big, -big - 1])

    def test_values_beyond_the_stated_limits(self):
        nums = [10**30, -(10**30), 0]
        for function in (kth_largest, from_one_pass, kth_largest_guaranteed):
            self.assertEqual(function(nums, 1), 10**30)
            self.assertEqual(function(nums, 3), -(10**30))


class ContractTests(unittest.TestCase):
    def test_input_is_not_changed(self):
        for name, function in {**SAME_CONTRACT, "distinct": kth_largest_distinct}.items():
            with self.subTest(function=name):
                nums = [3, 1, 2, 9, 8, 7, 7]
                function(nums, 2)
                self.assertEqual(nums, [3, 1, 2, 9, 8, 7, 7])

    def test_tuple_input(self):
        self.assertEqual(kth_largest((3, 1, 2), 2), 2)

    def test_bad_k(self):
        for name, function in {**SAME_CONTRACT, "distinct": kth_largest_distinct}.items():
            for k in (0, -1, 4, True, 2.0, "1", None):
                with self.subTest(function=name, k=k):
                    with self.assertRaises(ValueError):
                        function([5, 6, 7], k)

    def test_empty_list(self):
        for name, function in {**SAME_CONTRACT, "distinct": kth_largest_distinct}.items():
            with self.subTest(function=name):
                with self.assertRaises(ValueError):
                    function([], 1)

    def test_bad_values(self):
        functions = (
            kth_largest,
            from_one_pass,
            in_wide_range,
            kth_largest_guaranteed,
            kth_largest_distinct,
        )
        for function in functions:
            for bad in (1.5, float("nan"), True, "3", None):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function([1, bad, 2], 1)

    def test_bad_value_at_the_end_is_still_found(self):
        # The answer is settled before the last value, but the contract covers every value.
        functions = (
            kth_largest,
            from_one_pass,
            in_wide_range,
            kth_largest_guaranteed,
            kth_largest_distinct,
        )
        for function in functions:
            for bad in (-5.0, False, "0"):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function([9, 8, 7, 6, 5, 4, 3, bad], 1)

    def test_no_random_choice_is_made(self):
        nums = [(index * 37) % 101 for index in range(101)]
        before = random.getstate()
        self.assertEqual(kth_largest_guaranteed(nums, 1), 100)
        self.assertEqual(random.getstate(), before)


class StreamTests(unittest.TestCase):
    def test_too_few_values(self):
        with self.assertRaises(ValueError):
            kth_largest_from_stream(iter([1, 2]), 3)

    def test_exactly_k_values(self):
        self.assertEqual(kth_largest_from_stream(iter([4, 9, 6]), 3), 4)

    def test_memory_does_not_grow_with_the_input(self):
        stream = ((index * 7919) % 100_003 for index in range(100_003))
        tracemalloc.start()
        try:
            answer = kth_largest_from_stream(stream, 5)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(answer, 99_998)
        self.assertLess(peak, 100_000)  # a full list needs more than 800,000 bytes


class RangeTests(unittest.TestCase):
    def test_both_ends_are_allowed(self):
        self.assertEqual(kth_largest_in_range([2, 4, 3], 1, 2, 4), 4)
        self.assertEqual(kth_largest_in_range([2, 4, 3], 3, 2, 4), 2)

    def test_range_of_one_value(self):
        self.assertEqual(kth_largest_in_range([6, 6], 2, 6, 6), 6)

    def test_value_just_outside(self):
        for nums in ([1, 3], [5, 3]):
            with self.subTest(nums=nums):
                with self.assertRaises(ValueError):
                    kth_largest_in_range(nums, 1, 2, 4)

    def test_bad_range(self):
        for low, high in ((4, 2), (0.0, 5), (0, True), (None, 5)):
            with self.subTest(low=low, high=high):
                with self.assertRaises(ValueError):
                    kth_largest_in_range([1], 1, low, high)


class DistinctTests(unittest.TestCase):
    def test_copies_count_once(self):
        nums = [3, 2, 3, 1, 2, 4, 5, 5, 6]
        self.assertEqual(kth_largest_distinct(nums, 4), 3)
        self.assertEqual(kth_largest_distinct(nums, 6), 1)

    def test_too_few_different_values(self):
        with self.assertRaises(ValueError):
            kth_largest_distinct([2, 2, 2], 2)

    def test_random_lists(self):
        rng = random.Random(4)
        for _ in range(200):
            nums = [rng.randint(-6, 6) for _ in range(rng.randint(1, 25))]
            different = []
            for value in nums:
                if value not in different:
                    different.append(value)
            k = rng.randint(1, len(different))
            self.assertEqual(kth_largest_distinct(nums, k), brute_force(different, k))


if __name__ == "__main__":
    unittest.main()

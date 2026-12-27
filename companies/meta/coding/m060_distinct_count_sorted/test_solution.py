"""Tests for m060: count distinct values in a sorted array."""
import math
import random
import unittest

from solution import (
    count_distinct,
    count_distinct_in_pieces,
    count_distinct_large,
    count_distinct_large_alt,
    distinct_runs,
)

COUNTERS = (count_distinct, count_distinct_large, count_distinct_large_alt)
FAST_COUNTERS = (count_distinct_large, count_distinct_large_alt)

EXAMPLES = [
    ([1, 1, 2, 2, 2, 5], 3),
    ([4, 4, 4, 4, 4], 1),
    ([-3, -1, 0, 7], 4),
    ([1, 2, 2, 2, 2, 2, 3], 3),
    ([9], 1),
    ([], 0),
]


def brute_runs(nums):
    """Group equal values by reading every element."""
    runs = []
    for value in nums:
        if runs and runs[-1][0] == value:
            runs[-1][1] += 1
        else:
            runs.append([value, 1])
    return [tuple(run) for run in runs]


class CountingArray:
    """A read-only sorted array, stored as runs, that counts its reads."""

    def __init__(self, runs):
        self._runs = [run for run in runs if run[1] > 0]
        self._length = sum(length for _, length in self._runs)
        self.reads = 0

    def __len__(self):
        return self._length

    def __getitem__(self, index):
        if not isinstance(index, int):
            raise AssertionError("only single positions may be read")
        if index == self._length:
            raise IndexError(index)  # lets a plain for loop stop normally
        if not 0 <= index < self._length:
            raise AssertionError("position %d is outside the array" % index)
        self.reads += 1
        for value, length in self._runs:
            if index < length:
                return value
            index -= length
        raise AssertionError("unreachable")


class StrictArray(list):
    """A list that rejects every read outside 0 <= i < len."""

    def __getitem__(self, index):
        if not isinstance(index, int) or not 0 <= index < len(self):
            raise AssertionError("bad read: %r" % (index,))
        return super().__getitem__(index)


class TestCounts(unittest.TestCase):
    def check(self, nums, expected):
        for function in COUNTERS:
            with self.subTest(function=function.__name__, nums=nums):
                self.assertEqual(function(list(nums)), expected)

    def test_examples(self):
        for nums, expected in EXAMPLES:
            self.check(nums, expected)

    def test_two_elements(self):
        self.check([1, 1], 1)
        self.check([1, 2], 2)

    def test_single_value_at_either_end(self):
        for n in range(2, 40):
            self.check([0] + [1] * (n - 1), 2)
            self.check([0] * (n - 1) + [1], 2)

    def test_value_that_covers_the_middle_counts_once(self):
        for left in range(0, 6):
            for middle in range(1, 12):
                for right in range(0, 6):
                    nums = [1] * left + [2] * middle + [3] * right
                    self.check(nums, 1 + (left > 0) + (right > 0))

    def test_every_run_length_pair(self):
        for a in range(1, 36):
            for b in range(1, 36):
                self.check([0] * a + [5] * b, 2)

    def test_non_increasing_order(self):
        self.check([5, 5, 3, 3, 3, 1], 3)

    def test_strings_and_falsy_values(self):
        self.check(["", "", "a", "b", "b"], 3)
        self.check([0, 0, 0], 1)
        self.check([None, None], 1)

    def test_all_small_arrays(self):
        # Each bit says whether the value goes up at that position.
        for n in range(1, 11):
            for mask in range(1 << (n - 1)):
                nums = [0]
                for bit in range(n - 1):
                    nums.append(nums[-1] + 2 * ((mask >> bit) & 1))
                expected = 1 + bin(mask).count("1")
                for function in COUNTERS:
                    self.assertEqual(function(nums), expected, nums)

    def test_random_against_brute_force(self):
        rng = random.Random(60)
        for _ in range(1500):
            n = rng.randrange(0, 80)
            spread = rng.choice([1, 3, 10, 200])
            nums = sorted(rng.randint(-spread, spread) for _ in range(n))
            expected = brute_runs(nums)
            for function in COUNTERS:
                self.assertEqual(function(nums), len(expected), nums)
            self.assertEqual(distinct_runs(nums), expected, nums)

    def test_input_is_not_changed(self):
        nums = [1, 1, 2, 3, 3]
        for function in COUNTERS + (distinct_runs,):
            function(nums)
            self.assertEqual(nums, [1, 1, 2, 3, 3])


class TestReads(unittest.TestCase):
    def test_few_values_in_a_million(self):
        even = [(value, 100_000) for value in range(10)]
        skewed = [(value, 1) for value in range(9)] + [(9, 999_991)]
        reverse = [(0, 999_991)] + [(value, 1) for value in range(1, 10)]
        for runs in (even, skewed, reverse):
            for function in FAST_COUNTERS:
                with self.subTest(function=function.__name__, first=runs[0]):
                    array = CountingArray(runs)
                    self.assertEqual(function(array), 10)
                    self.assertLess(array.reads, 1000)
            array = CountingArray(runs)
            self.assertEqual(distinct_runs(array), runs)
            self.assertLess(array.reads, 1000)

    def test_huge_array(self):
        runs = [(1, 10**12), (2, 1), (3, 10**12 + 7)]
        for function in FAST_COUNTERS:
            array = CountingArray(runs)
            self.assertEqual(function(array), 3)
            self.assertLess(array.reads, 1000)

    def test_all_values_different(self):
        n = 1500
        runs = [(value, 1) for value in range(n)]
        for function in FAST_COUNTERS + (distinct_runs,):
            with self.subTest(function=function.__name__):
                array = CountingArray(runs)
                function(array)
                self.assertLessEqual(array.reads, 3 * n)

    def test_stated_read_bounds(self):
        # The solution page claims these bounds for every sorted array.
        rng = random.Random(62)
        cases = [[r] for r in range(1, 300)]
        cases += [[rng.choice([1, 2, 3, rng.randint(1, 500)])
                   for _ in range(rng.randint(1, 30))] for _ in range(300)]
        for lengths in cases:
            runs = list(enumerate(lengths))
            n = sum(lengths)
            array = CountingArray(runs)
            self.assertEqual(count_distinct_large(array), len(lengths))
            bound = sum(2 + 2 * math.log2(r) for r in lengths)
            self.assertLessEqual(array.reads, min(2 * n, bound + 1e-6), lengths)
            array = CountingArray(runs)
            self.assertEqual(count_distinct_large_alt(array), len(lengths))
            self.assertLessEqual(array.reads, n, lengths)

    def test_reads_stay_inside_the_array(self):
        for n in range(0, 20):
            for nums in ([7] * n, list(range(n)), [i // 3 for i in range(n)]):
                expected = len(set(nums))
                for function in FAST_COUNTERS:
                    self.assertEqual(function(StrictArray(nums)), expected)
                self.assertEqual(len(distinct_runs(StrictArray(nums))), expected)


class TestRuns(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            distinct_runs([1, 1, 2, 2, 2, 5]), [(1, 2), (2, 3), (5, 1)]
        )
        self.assertEqual(distinct_runs([]), [])
        self.assertEqual(distinct_runs([9]), [(9, 1)])


class TestPieces(unittest.TestCase):
    def test_example(self):
        self.assertEqual(count_distinct_in_pieces([[1, 2], [2, 2], [], [2, 3]]), 3)

    def test_edge_cases(self):
        self.assertEqual(count_distinct_in_pieces([]), 0)
        self.assertEqual(count_distinct_in_pieces([[], []]), 0)
        self.assertEqual(count_distinct_in_pieces([[], [1]]), 1)
        self.assertEqual(count_distinct_in_pieces([[1], [], [1], [1]]), 1)
        self.assertEqual(count_distinct_in_pieces([[1], [2], [3]]), 3)
        self.assertEqual(count_distinct_in_pieces([[None], [None]]), 1)

    def test_one_value_over_three_pieces(self):
        pieces = [[-1, 0], [0, 0, 0], [], [0], [0, 1]]
        self.assertEqual(count_distinct_in_pieces(pieces), 3)

    def test_random_cuts(self):
        rng = random.Random(61)
        for _ in range(1000):
            nums = sorted(rng.randint(0, 8) for _ in range(rng.randrange(0, 30)))
            cuts = sorted(rng.randint(0, len(nums)) for _ in range(rng.randrange(0, 6)))
            edges = [0] + cuts + [len(nums)]
            pieces = [nums[a:b] for a, b in zip(edges, edges[1:])]
            self.assertEqual(count_distinct_in_pieces(pieces), len(set(nums)), pieces)


if __name__ == "__main__":
    unittest.main()

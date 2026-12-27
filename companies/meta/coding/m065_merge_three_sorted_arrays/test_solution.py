"""Tests for m065: merge sorted arrays and keep each value once."""
import itertools
import random
import unittest

from solution import (
    merge_many_unique,
    merge_three_unique,
    merge_three_unique_long_runs,
    merge_unique_streams,
    solve,
)


def brute_force(arrays):
    """Repeatedly scan everything for the smallest value above the last one."""
    result = []
    while True:
        larger = [v for arr in arrays for v in arr if not result or v > result[-1]]
        if not larger:
            return result
        result.append(min(larger))


class CountingList:
    """A read-only sequence that counts element reads."""

    def __init__(self, values):
        self.values = values
        self.reads = 0

    def __len__(self):
        return len(self.values)

    def __getitem__(self, index):
        if not 0 <= index < len(self.values):
            raise IndexError(index)
        self.reads += 1
        return self.values[index]


CASES = [
    # The first case is the source example.
    (([1, 2, 2, 8], [2, 3, 8], [0, 1, 3, 3, 9]), [0, 1, 2, 3, 8, 9]),
    (([], [], []), []),
    (([5, 5, 5], [], [5]), [5]),
    (([-3, -1], [-2, -1, 0], [-3]), [-3, -2, -1, 0]),
    (([1, 2], [3, 4], [5, 6]), [1, 2, 3, 4, 5, 6]),
    (([5, 6], [3, 4], [1, 2]), [1, 2, 3, 4, 5, 6]),
    (([], [], [7]), [7]),
    (([], [7, 7], []), [7]),
    (([0], [0], [0]), [0]),
    (([0, 0], [-1], []), [-1, 0]),
    (([-2147483648], [2147483647], [0]), [-2147483648, 0, 2147483647]),
    (([2147483647, 2147483647], [2147483647], []), [2147483647]),
]


class ThreeArrays(unittest.TestCase):
    functions = (merge_three_unique, merge_three_unique_long_runs)

    def test_cases(self):
        for function in self.functions:
            for arrays, expected in CASES:
                with self.subTest(function=function.__name__, arrays=arrays):
                    self.assertEqual(function(*arrays), expected)

    def test_argument_order_does_not_matter(self):
        for function in self.functions:
            for order in itertools.permutations(CASES[0][0]):
                self.assertEqual(function(*order), CASES[0][1])

    def test_input_is_unchanged(self):
        for function in self.functions:
            a, b, c = [1, 1, 2], [2, 3], [0]
            result = function(a, b, c)
            result.append(99)
            self.assertEqual((a, b, c), ([1, 1, 2], [2, 3], [0]))

    def test_result_is_a_new_list(self):
        for function in self.functions:
            a = [1, 2]
            self.assertIsNot(function(a, [], []), a)

    def test_unsorted_input_is_rejected_in_each_place(self):
        for bad in ([2, 1], [1, 2, 3, 2], [0, 0, -1]):
            for place in range(3):
                arrays = [[1], [1], [1]]
                arrays[place] = bad
                with self.subTest(arrays=arrays), self.assertRaises(ValueError):
                    merge_three_unique(*arrays)

    def test_run_lengths(self):
        for function in self.functions:
            for length in range(1, 40):
                self.assertEqual(
                    function([1] * length + [2], [1] * length, [2] * length + [3]),
                    [1, 2, 3],
                )

    def test_random_against_brute_force(self):
        rng = random.Random(65)
        for _ in range(1500):
            top = rng.choice([1, 4, 30])
            arrays = [
                sorted(rng.randint(-top, top) for _ in range(rng.randint(0, 12)))
                for _ in range(3)
            ]
            expected = brute_force(arrays)
            for function in self.functions:
                with self.subTest(function=function.__name__, arrays=arrays):
                    self.assertEqual(function(*arrays), expected)

    def test_full_size(self):
        n = 200_000
        a, b, c = list(range(0, 3 * n, 3)), list(range(1, 3 * n, 3)), list(range(2, 3 * n, 3))
        for function in self.functions:
            # assertTrue avoids a very slow diff of long lists on failure.
            self.assertTrue(function(a, b, c) == list(range(3 * n)), function.__name__)

    def test_long_runs_need_few_reads(self):
        arrays = [
            CountingList([1] * 100_000 + [2] * 100_000),
            CountingList([2] * 200_000),
            CountingList([0] * 50_000 + [1] * 50_000 + [3] * 100_000),
        ]
        self.assertEqual(merge_three_unique_long_runs(*arrays), [0, 1, 2, 3])
        self.assertLess(sum(arr.reads for arr in arrays), 2_000)


class ManyArrays(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(merge_many_unique([[1, 4], [1, 3], [], [2, 4]]), [1, 2, 3, 4])
        self.assertEqual(merge_many_unique([]), [])
        self.assertEqual(merge_many_unique([[], []]), [])
        self.assertEqual(merge_many_unique([[0, 0, 0]]), [0])
        for arrays, expected in CASES:
            self.assertEqual(merge_many_unique(arrays), expected)

    def test_unsorted_input_is_rejected(self):
        for arrays in ([[2, 1]], [[1], [1, 2, 0]], [[], [5, 5, 4], [9]]):
            with self.subTest(arrays=arrays), self.assertRaises(ValueError):
                merge_many_unique(arrays)

    def test_random_against_brute_force(self):
        rng = random.Random(650)
        for _ in range(800):
            arrays = [
                sorted(rng.randint(-8, 8) for _ in range(rng.randint(0, 8)))
                for _ in range(rng.randint(0, 7))
            ]
            with self.subTest(arrays=arrays):
                self.assertEqual(merge_many_unique(arrays), brute_force(arrays))


class Streams(unittest.TestCase):
    def test_endless_streams(self):
        merged = merge_unique_streams([itertools.count(0, 2), itertools.count(0, 3)])
        self.assertEqual(list(itertools.islice(merged, 7)), [0, 2, 3, 4, 6, 8, 9])

    def test_first_result_reads_one_value_per_stream(self):
        reads = [0, 0, 0]

        def stream(number, values):
            for value in values:
                reads[number] += 1
                yield value

        merged = merge_unique_streams(
            [stream(0, [4, 5]), stream(1, [1, 1, 2]), stream(2, [3])]
        )
        self.assertEqual(next(merged), 1)
        self.assertEqual(reads, [1, 1, 1])
        self.assertEqual(list(merged), [2, 3, 4, 5])

    def test_no_streams(self):
        self.assertEqual(list(merge_unique_streams([])), [])
        self.assertEqual(list(merge_unique_streams([iter([])])), [])

    def test_decreasing_stream_is_rejected(self):
        with self.assertRaises(ValueError):
            list(merge_unique_streams([iter([1, 3, 2]), iter([5])]))


class TextFormat(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve("4 1 2 2 8\n3 2 3 8\n5 0 1 3 3 9\n"), "0 1 2 3 8 9")

    def test_empty_arrays_and_blank_lines(self):
        self.assertEqual(solve("0\n0\n0"), "")
        self.assertEqual(solve("\n0\n\n2 -1 4\n1 +4\n\n"), "-1 4")

    def test_malformed_text(self):
        bad_texts = [
            "",
            "1 1\n1 2",
            "0\n0\n0\n0",
            "2 1\n0\n0",
            "1 1 2\n0\n0",
            "-1\n0\n0",
            "1 x\n0\n0",
            "1 1.5\n0\n0",
            "1 1_0\n0\n0",
            "1 \u0663\n0\n0",
            "2 2 1\n0\n0",
        ]
        for text in bad_texts:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class Adversarial(unittest.TestCase):
    def test_only_a_newline_ends_a_line(self):
        self.assertEqual(solve("1 0\r\n0\r\n2 -5 -5\r\n"), "-5 0")
        for separator in ("\x0b", "\x0c", "\x1c", "\u2028"):
            with self.subTest(separator=separator), self.assertRaises(ValueError):
                solve("1 1" + separator + "0\n0")

    def test_first_value_zero_or_negative_is_kept(self):
        for first in (0, -1, -2147483648):
            arrays = [[first, first], [first], [first, 5]]
            self.assertEqual(merge_three_unique(*arrays), [first, 5])
            self.assertEqual(merge_three_unique_long_runs(*arrays), [first, 5])
            self.assertEqual(merge_many_unique(arrays), [first, 5])

    def test_runs_that_end_next_to_a_power_of_two(self):
        for length in (1, 2, 3, 4, 5, 7, 8, 9, 1023, 1024, 1025):
            for tail in ([], [1], [1, 1], [1, 2]):
                values = [0] * length + tail
                self.assertEqual(
                    merge_three_unique_long_runs(values, tail, [0]),
                    sorted(set(values)),
                )

    def test_results_before_a_decrease_are_delivered(self):
        merged = merge_unique_streams([iter([1, 3, 2]), iter([4])])
        self.assertEqual([next(merged), next(merged)], [1, 3])
        with self.assertRaises(ValueError):
            next(merged)

    def test_many_lists_with_equal_values(self):
        self.assertEqual(merge_many_unique([[7, 7]] * 5_000), [7])
        self.assertEqual(
            merge_many_unique([[i, i + 1] for i in range(5_000, 0, -1)]),
            list(range(1, 5_002)),
        )

    def test_distinct_values_cost_few_reads_each(self):
        n = 30_000
        arrays = [CountingList(range(i, 3 * n, 3)) for i in range(3)]
        self.assertEqual(len(merge_three_unique_long_runs(*arrays)), 3 * n)
        self.assertLessEqual(sum(arr.reads for arr in arrays), 5 * 3 * n)


if __name__ == "__main__":
    unittest.main()

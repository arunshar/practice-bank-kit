import ast
import inspect
import random
import unittest
from unittest import mock

import solution
from solution import (
    zero_all_repeated_and_sort,
    zero_repeats,
    zero_repeats_and_sort,
    zero_repeats_and_sort_bounded,
    zero_repeats_and_sort_in_place,
    zero_repeats_and_sort_small,
)

SOURCE_INPUT = [4, 2, 7, 2, 9, 4, 1, 7, 7, 3]
SOURCE_OUTPUT = [0, 0, 0, 0, 1, 2, 3, 4, 7, 9]

CASES = [
    (SOURCE_INPUT, SOURCE_OUTPUT),
    ([1, 2, 2, 3, 3, 3], [0, 0, 0, 1, 2, 3]),
    ([-2, 5, -2, 5], [-2, 0, 0, 5]),
    ([0, 3, 0, 3], [0, 0, 0, 3]),
    ([], []),
    ([7], [7]),
    ([-7], [-7]),
    ([0], [0]),
    ([5, 5, 5, 5], [0, 0, 0, 5]),
    ([-5, -5, -5], [-5, 0, 0]),
    ([3, 2, 1], [1, 2, 3]),
    ([1, 2, 3], [1, 2, 3]),
    ([2, 1], [1, 2]),
    ([-1, -3, -2], [-3, -2, -1]),
    ([10**18, -10**18, 10**18], [-10**18, 0, 10**18]),
]


def brute_keep_first(values):
    zeroed = [0 if values[i] in values[:i] else values[i] for i in range(len(values))]
    return sorted(zeroed)


def brute_zero_all(values):
    return sorted(v if values.count(v) == 1 else 0 for v in values)


def in_place(values):
    work = list(values)
    returned = zero_repeats_and_sort_in_place(work)
    assert returned is None
    return work


GENERAL = [zero_repeats_and_sort, zero_repeats_and_sort_small, in_place]


class BaseTests(unittest.TestCase):
    def test_cases(self):
        for function in GENERAL:
            for values, expected in CASES:
                with self.subTest(function=function.__name__, values=values):
                    self.assertEqual(function(list(values)), expected)

    def test_zeroing_keeps_positions(self):
        self.assertEqual(zero_repeats(SOURCE_INPUT), [4, 2, 7, 0, 9, 0, 1, 0, 0, 3])
        self.assertEqual(zero_repeats([]), [])

    def test_input_not_changed(self):
        for function in (
            zero_repeats,
            zero_repeats_and_sort,
            zero_repeats_and_sort_small,
            zero_all_repeated_and_sort,
        ):
            values = list(SOURCE_INPUT)
            function(values)
            self.assertEqual(values, SOURCE_INPUT, function.__name__)
        values = list(SOURCE_INPUT)
        zero_repeats_and_sort_bounded(values, 9)
        self.assertEqual(values, SOURCE_INPUT)

    def test_builtin_sorted_is_not_called(self):
        banned = AssertionError("sorted is not allowed")
        with mock.patch("builtins.sorted", side_effect=banned):
            results = [function(list(SOURCE_INPUT)) for function in GENERAL]
            results += [zero_repeats_and_sort_bounded(SOURCE_INPUT, 9)]
            zero_all_repeated_and_sort(SOURCE_INPUT)
        for result in results:
            self.assertEqual(result, SOURCE_OUTPUT)


    def test_no_library_sort_or_heap(self):
        # list.sort cannot be patched out, so read the source instead.
        for node in ast.walk(ast.parse(inspect.getsource(solution))):
            if isinstance(node, ast.Attribute):
                self.assertNotIn(node.attr, ("sort", "sorted"))
            elif isinstance(node, ast.Name):
                self.assertNotEqual(node.id, "sorted")
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [alias.name for alias in node.names] + [getattr(node, "module", None)]
                self.assertFalse({"heapq", "bisect"} & set(names))

    def test_comparison_count_stays_n_log_n(self):
        class Counted(int):
            comparisons = 0

        def counting(name):
            def compare(self, other):
                Counted.comparisons += 1
                return getattr(int, name)(self, other)

            return compare

        for name in ("__lt__", "__le__", "__gt__", "__ge__"):
            setattr(Counted, name, counting(name))

        size = 4096
        shuffled = list(range(1, size + 1))
        random.Random(12).shuffle(shuffled)
        for data in (range(size, 0, -1), range(1, size + 1), shuffled):
            for function in (zero_repeats_and_sort, in_place):
                Counted.comparisons = 0
                result = function([Counted(v) for v in data])
                self.assertEqual(result, list(range(1, size + 1)))
                self.assertLess(Counted.comparisons, 3 * size * 12)

    def test_heap_shapes_with_ties(self):
        # Every list of up to 6 items over three values, both signs included.
        lists = [[]]
        for _ in range(6):
            lists = [[*head, v] for head in lists for v in (-1, 0, 1)]
            for values in lists:
                expected = brute_keep_first(values)
                for function in GENERAL:
                    self.assertEqual(function(list(values)), expected, values)


class ZeroAllTests(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(zero_all_repeated_and_sort([1, 2, 2, 3, 3, 3]), [0, 0, 0, 0, 0, 1])
        self.assertEqual(zero_all_repeated_and_sort(SOURCE_INPUT), [0] * 7 + [1, 3, 9])
        self.assertEqual(zero_all_repeated_and_sort([4, -1, 4]), [-1, 0, 0])
        self.assertEqual(zero_all_repeated_and_sort([0, 0]), [0, 0])
        self.assertEqual(zero_all_repeated_and_sort([]), [])


class BoundedTests(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(zero_repeats_and_sort_bounded(SOURCE_INPUT, 9), SOURCE_OUTPUT)
        self.assertEqual(zero_repeats_and_sort_bounded(SOURCE_INPUT, 1000), SOURCE_OUTPUT)
        self.assertEqual(zero_repeats_and_sort_bounded([], 0), [])
        self.assertEqual(zero_repeats_and_sort_bounded([0, 0], 0), [0, 0])
        self.assertEqual(zero_repeats_and_sort_bounded([1, 1], 1), [0, 1])

    def test_out_of_range(self):
        for values, max_value in [([-1], 5), ([2, -3], 5), ([6], 5), ([], -1), ([0], -1)]:
            with self.subTest(values=values, max_value=max_value):
                with self.assertRaises(ValueError):
                    zero_repeats_and_sort_bounded(values, max_value)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(106)
        for _ in range(1500):
            size = rng.randint(0, 80)
            span = rng.choice([1, 3, 20, 1000])
            values = [rng.randint(-span, span) for _ in range(size)]
            expected = brute_keep_first(values)
            for function in GENERAL:
                self.assertEqual(function(list(values)), expected, values)
            self.assertEqual(zero_all_repeated_and_sort(values), brute_zero_all(values), values)
            shifted = [abs(v) for v in values]
            self.assertEqual(
                zero_repeats_and_sort_bounded(shifted, span),
                brute_keep_first(shifted),
                shifted,
            )


if __name__ == "__main__":
    unittest.main()

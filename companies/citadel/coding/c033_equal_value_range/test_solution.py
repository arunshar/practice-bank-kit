"""Tests for c033. Run with: practicebank test c033 --target solution"""

import math
import random
import sys
import unittest
from fractions import Fraction

from solution import (
    count_leading,
    equal_range,
    equal_range_by_order,
    equal_range_integers,
    equal_range_one_search,
    equal_range_with_next,
    next_float,
    next_string,
    same_answers_pair,
)

EXAMPLES = [
    ([1, 2, 2, 2, 5], 2, (1, 4)),
    ([1, 2, 2, 2, 5], 5, (4, 5)),
    ([1, 2, 2, 2, 5], 3, (4, 4)),
    ([1, 2, 2, 2, 5], 0, (0, 0)),
    ([1, 2, 2, 2, 5], 9, (5, 5)),
    ([7, 7, 7], 7, (0, 3)),
    ([], 4, (0, 0)),
]


def scan_range(values, key):
    """Brute force: count smaller and equal elements one by one."""
    left = sum(1 for v in values if v < key)
    return left, left + sum(1 for v in values if not v < key and not key < v)


class Search:
    """search(v) over a hidden array, by a plain scan. It records its calls."""

    def __init__(self, values):
        self.values = values
        self.calls = []

    def __call__(self, value):
        self.calls.append(value)
        return sum(1 for v in self.values if v < value)


class Lazy:
    """A sorted sequence computed on demand. It counts and checks reads."""

    def __init__(self, size, at):
        self.size, self.at, self.reads = size, at, 0

    def __len__(self):
        return self.size

    def __getitem__(self, i):
        if not 0 <= i < self.size:
            raise AssertionError(f"read outside the array: {i}")
        self.reads += 1
        return self.at(i)


class OnlyLess:
    """An item that supports < and nothing else useful."""

    def __init__(self, rank, name):
        self.rank, self.name = rank, name

    def __lt__(self, other):
        return self.rank < other.rank

    def __eq__(self, other):
        raise AssertionError("== must not be used")

    __hash__ = None


class BaselineTests(unittest.TestCase):
    def test_examples(self):
        for values, key, expected in EXAMPLES:
            with self.subTest(values=values, key=key):
                self.assertEqual(equal_range(values, key), expected)

    def test_single_element(self):
        self.assertEqual(equal_range([4], 3), (0, 0))
        self.assertEqual(equal_range([4], 4), (0, 1))
        self.assertEqual(equal_range([4], 5), (1, 1))

    def test_strings_tuples_and_infinities(self):
        self.assertEqual(equal_range(["a", "ab", "ab", "b"], "ab"), (1, 3))
        self.assertEqual(equal_range([(1, 2), (1, 2), (1, 3)], (1, 2)), (0, 2))
        self.assertEqual(equal_range([-math.inf, 0.0, math.inf], math.inf), (2, 3))

    def test_signed_zeros_are_equal(self):
        self.assertEqual(equal_range([-1.0, -0.0, 0.0, 1.0], 0.0), (1, 3))
        self.assertEqual(equal_range([-1.0, -0.0, 0.0, 1.0], -0.0), (1, 3))

    def test_nan_key_is_rejected(self):
        with self.assertRaises(ValueError):
            equal_range([1.0, 2.0], math.nan)

    def test_only_less_than_is_needed(self):
        items = [OnlyLess(1, "a"), OnlyLess(2, "b"), OnlyLess(2, "c")]
        self.assertEqual(equal_range(items, OnlyLess(2, "z")), (1, 3))

    def test_reads_stay_logarithmic(self):
        size = 10**15
        for at, key, expected in [
            (lambda i: i // 10**6, 7, (7 * 10**6, 8 * 10**6)),
            (lambda i: 5, 5, (0, size)),
            (lambda i: 2 * i, 7, (4, 4)),
        ]:
            values = Lazy(size, at)
            self.assertEqual(equal_range(values, key), expected)
            self.assertLessEqual(values.reads, 2 * size.bit_length())


class CountLeadingTests(unittest.TestCase):
    def test_every_split_of_small_lengths(self):
        for length in range(9):
            for split in range(length + 1):
                asked = []

                def holds(i):
                    asked.append(i)
                    return i < split

                self.assertEqual(count_leading(length, holds), split)
                self.assertTrue(all(0 <= i < length for i in asked))
                self.assertLessEqual(len(asked), length.bit_length())

    def test_negative_length(self):
        with self.assertRaises(ValueError):
            count_leading(-1, lambda i: True)


class IntegerSearchTests(unittest.TestCase):
    def test_examples_with_at_most_two_calls(self):
        for values, key, expected in EXAMPLES:
            search = Search(values)
            self.assertEqual(
                equal_range_integers(len(values), search, key), expected
            )
            self.assertLessEqual(len(search.calls), 2)

    def test_adjacent_and_negative_values(self):
        values = [-3, -1, -1, 0, 1]
        self.assertEqual(equal_range_integers(5, Search(values), -1), (1, 3))
        self.assertEqual(equal_range_integers(5, Search(values), -2), (1, 1))
        self.assertEqual(equal_range_integers(5, Search(values), 0), (3, 4))

    def test_largest_fixed_width_value(self):
        top = 2**31 - 1
        for values, key, expected in [
            ([1, top, top], top, (1, 3)),
            ([1, 2], top, (2, 2)),
            ([1, top - 1, top], top - 1, (1, 2)),
        ]:
            search = Search(values)
            result = equal_range_integers(len(values), search, key, top)
            self.assertEqual(result, expected)
            self.assertTrue(all(v <= top for v in search.calls))

    def test_bad_arguments(self):
        for key in (2.5, 2.0, "2", True, None):
            with self.assertRaises(ValueError):
                equal_range_integers(1, Search([3]), key)
        with self.assertRaises(ValueError):
            equal_range_integers(1, Search([3]), 8, 7)
        with self.assertRaises(ValueError):
            equal_range_integers(-1, Search([]), 1)

    def test_bad_search_results(self):
        with self.assertRaises(ValueError):
            equal_range_integers(3, lambda v: -1, 1)
        with self.assertRaises(ValueError):
            equal_range_integers(3, lambda v: 4, 1)
        with self.assertRaises(ValueError):  # only the second result is bad
            equal_range_integers(3, lambda v: 0 if v == 1 else 4, 1)
        with self.assertRaises(ValueError):  # the right end is below the left
            equal_range_integers(3, lambda v: 2 if v == 1 else 1, 1)


class NextValueTests(unittest.TestCase):
    def test_next_float(self):
        self.assertEqual(next_float(1.0), 1.0 + sys.float_info.epsilon)
        self.assertEqual(next_float(0.0), 5e-324)
        self.assertEqual(next_float(-0.0), 5e-324)
        self.assertEqual(next_float(-5e-324), 0.0)
        self.assertEqual(next_float(sys.float_info.max), math.inf)
        self.assertEqual(next_float(-math.inf), -sys.float_info.max)
        self.assertIsNone(next_float(math.inf))
        with self.assertRaises(ValueError):
            next_float(math.nan)

    def test_next_string_has_nothing_in_between(self):
        alphabet = ["\0", "\1", "a", "b", "\U0010ffff"]
        words = [""]
        for _ in range(3):
            words += [w + c for w in words for c in alphabet]
        words = sorted(set(words))
        for word in words:
            following = next_string(word)
            self.assertLess(word, following)
            self.assertFalse(any(word < w < following for w in words))

    def test_float_ranges(self):
        near = 1.0 + sys.float_info.epsilon
        values = [-0.0, 0.0, 1.0, 1.0, near, math.inf, math.inf]
        for key in (-1.0, -0.0, 0.0, 0.5, 1.0, near, 2.0, math.inf):
            with self.subTest(key=key):
                self.assertEqual(
                    equal_range_with_next(7, Search(values), key, next_float),
                    scan_range(values, key),
                )

    def test_string_ranges(self):
        values = ["", "a", "a", "a\0", "aa", "b"]
        for key in ("", "a", "a\0", "aa", "ab", "c"):
            with self.subTest(key=key):
                self.assertEqual(
                    equal_range_with_next(6, Search(values), key, next_string),
                    scan_range(values, key),
                )

    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            equal_range_with_next(1, Search([1.0]), math.nan, next_float)
        with self.assertRaises(ValueError):
            equal_range_with_next(-1, Search([]), 1.0, next_float)


class OrderFunctionTests(unittest.TestCase):
    def test_ties_on_one_field(self):
        trades = [("A", 1), ("B", 3), ("C", 3), ("D", 8)]

        def earlier(a, b):
            return a[1] < b[1]

        self.assertEqual(equal_range_by_order(trades, ("?", 3), earlier), (1, 3))
        self.assertEqual(equal_range_by_order(trades, ("?", 4), earlier), (3, 3))
        self.assertEqual(equal_range_by_order([], ("?", 4), earlier), (0, 0))

    def test_descending_order(self):
        self.assertEqual(
            equal_range_by_order([9, 4, 4, 1], 4, lambda a, b: a > b), (1, 3)
        )


class OneSearchTests(unittest.TestCase):
    def test_examples_with_exactly_one_call(self):
        for values, key, expected in EXAMPLES:
            search = Search(values)
            self.assertEqual(equal_range_one_search(values, search, key), expected)
            self.assertEqual(search.calls, [key])

    def test_every_copy_count_and_tail(self):
        for before in range(3):
            for copies in range(20):
                for after in range(5):
                    values = [1] * before + [2] * copies + [3] * after
                    self.assertEqual(
                        equal_range_one_search(values, Search(values), 2),
                        (before, before + copies),
                    )

    def test_copies_at_the_start_with_a_long_tail(self):
        for copies in range(1, 40):
            values = Lazy(200, lambda i: 0 if i < copies else i)
            self.assertEqual(equal_range_one_search(values, lambda v: 0, 0), (0, copies))

    def test_one_search_uses_only_less_than(self):
        items = [OnlyLess(rank, "x") for rank in (-1, 0, 0, 0, 2)]
        for rank, expected in ((-2, (0, 0)), (0, (1, 4)), (1, (4, 4)), (2, (4, 5)), (3, (5, 5))):
            self.assertEqual(
                equal_range_one_search(items, Search(items), OnlyLess(rank, "z")), expected
            )

    def test_reads_depend_on_copies_not_length(self):
        size = 10**15
        for copies in (1, 2, 1000, 10**9):
            values = Lazy(size, lambda i: i // copies)
            start = 5 * copies
            result = equal_range_one_search(values, lambda v: start, 5)
            self.assertEqual(result, (start, start + copies))
            self.assertLessEqual(values.reads, 2 * copies.bit_length() + 4)

    def test_bad_arguments(self):
        for position in (-1, 4, 0):  # position 0 holds an element below the key
            with self.assertRaises(ValueError):
                equal_range_one_search([1, 2, 3], lambda v: position, 2)
        with self.assertRaises(ValueError):
            equal_range_one_search([1.0], lambda v: 0, math.nan)


class LimitTests(unittest.TestCase):
    def test_pairs_agree_on_all_probes(self):
        key = Fraction(1, 3)
        rng = random.Random(33)
        cases = [[], [key], [key - 1], [key + 1], [key + Fraction(1, 10**30)]]
        for _ in range(100):
            count = rng.randint(1, 12)
            cases.append(
                [Fraction(rng.randint(-20, 20), rng.randint(1, 9)) for _ in range(count)]
            )
        for probes in cases:
            first, second = same_answers_pair(key, probes)
            self.assertEqual(len(first), len(second))
            for values in (first, second):
                self.assertEqual(values, sorted(values))
            self.assertNotEqual(scan_range(first, key), scan_range(second, key))
            for probe in probes:
                self.assertEqual(Search(first)(probe), Search(second)(probe))


class RandomizedTests(unittest.TestCase):
    def test_all_versions_against_a_scan(self):
        rng = random.Random(2026)
        for _ in range(3000):
            values = sorted(rng.randint(-6, 6) for _ in range(rng.randint(0, 25)))
            key = rng.randint(-8, 8)
            size = len(values)
            expected = scan_range(values, key)
            self.assertEqual(equal_range(values, key), expected)
            self.assertEqual(
                equal_range_integers(size, Search(values), key), expected
            )
            self.assertEqual(
                equal_range_integers(size, Search(values), key, 8), expected
            )
            self.assertEqual(
                equal_range_one_search(values, Search(values), key), expected
            )
            self.assertEqual(
                equal_range_by_order(values, key, lambda a, b: a < b), expected
            )


if __name__ == "__main__":
    unittest.main()

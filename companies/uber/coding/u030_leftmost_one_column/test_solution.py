import copy
import itertools
import random
import unittest

from solution import (
    leftmost_column_from_reader,
    leftmost_column_wide,
    leftmost_column_with_one,
    rows_with_leftmost_one,
)

EXAMPLES = [
    ([[0, 0], [1, 1]], 0, [1]),
    ([[0, 0], [0, 0]], -1, []),
    ([[0, 0, 0, 1], [0, 0, 1, 1], [0, 1, 1, 1]], 1, [2]),
    ([[0, 0, 1], [0, 0, 0], [0, 0, 1]], 2, [0, 2]),
    ([[1]], 0, [0]),
]


class CountingReader:
    """Rows given by the index of their first 1. Counts and checks each read."""

    def __init__(self, first_ones, cols):
        self.first_ones = first_ones
        self.cols = cols
        self.reads = 0

    def dimensions(self):
        return len(self.first_ones), self.cols

    def get(self, row, col):
        if not (0 <= row < len(self.first_ones) and 0 <= col < self.cols):
            raise AssertionError(f"read outside the matrix: ({row}, {col})")
        self.reads += 1
        return 1 if col >= self.first_ones[row] else 0


class FixedReader:
    """A reader with chosen sizes and one value for every cell."""

    def __init__(self, dimensions, value=0):
        self._dimensions = dimensions
        self._value = value

    def dimensions(self):
        return self._dimensions

    def get(self, row, col):
        return self._value


def build(first_ones, cols):
    return [[1 if c >= first else 0 for c in range(cols)] for first in first_ones]


def brute(matrix):
    for col in range(len(matrix[0])):
        rows = [r for r in range(len(matrix)) if matrix[r][col] == 1]
        if rows:
            return col, rows
    return -1, []


def walk_limit(rows, cols):
    return rows + cols - 1


def wide_limit(rows, cols):
    # (cols - 1).bit_length() equals ceil(log2(cols)) for cols >= 1.
    return rows * (1 + (cols - 1).bit_length())


class LeftmostColumnTests(unittest.TestCase):
    def check(self, first_ones, cols):
        matrix = build(first_ones, cols)
        column, rows = brute(matrix)
        self.assertEqual(leftmost_column_with_one(matrix), column)
        self.assertEqual(rows_with_leftmost_one(matrix), rows)
        reader = CountingReader(first_ones, cols)
        self.assertEqual(leftmost_column_from_reader(reader), column)
        self.assertLessEqual(reader.reads, walk_limit(len(first_ones), cols))
        for rng in (None, random.Random(7)):
            reader = CountingReader(first_ones, cols)
            self.assertEqual(leftmost_column_wide(reader, rng), column)
            self.assertLessEqual(reader.reads, wide_limit(len(first_ones), cols))

    def test_examples(self):
        for matrix, column, rows in EXAMPLES:
            with self.subTest(matrix=matrix):
                self.assertEqual(leftmost_column_with_one(matrix), column)
                self.assertEqual(rows_with_leftmost_one(matrix), rows)

    def test_every_small_matrix(self):
        for rows in range(1, 5):
            for cols in range(1, 5):
                for firsts in itertools.product(range(cols + 1), repeat=rows):
                    self.check(list(firsts), cols)

    def test_random_against_brute_force(self):
        rng = random.Random(30)
        for _ in range(400):
            rows, cols = rng.randint(1, 14), rng.randint(1, 40)
            low = rng.randint(0, cols)
            self.check([rng.randint(low, cols) for _ in range(rows)], cols)

    def test_largest_listed_size(self):
        self.check([100] * 100, 100)
        self.check([100] * 99 + [0], 100)
        self.check(list(range(99, -1, -1)), 100)

    def test_single_row_and_single_column(self):
        for first in range(8):
            self.check([first], 7)
        self.check([1, 1, 0, 1], 1)
        self.check([1, 1, 1], 1)

    def test_very_wide_matrix(self):
        cols = 1_000_000
        for firsts in ([cols, 765_432, 999_999], [cols] * 3, [0, 5, 9]):
            reader = CountingReader(firsts, cols)
            answer = min(firsts)
            self.assertEqual(
                leftmost_column_wide(reader), answer if answer < cols else -1
            )
            self.assertLessEqual(reader.reads, wide_limit(3, cols))

    def test_rng_lowers_the_average_reads(self):
        # Each row beats all earlier rows, so the given order is a bad one.
        rows, cols = 64, 1024
        firsts = [cols - 1 - 16 * r for r in range(rows)]
        fixed = CountingReader(firsts, cols)
        leftmost_column_wide(fixed)
        total = 0
        for seed in range(200):
            reader = CountingReader(firsts, cols)
            self.assertEqual(
                leftmost_column_wide(reader, random.Random(seed)), firsts[-1]
            )
            total += reader.reads
        self.assertLess(total / 200, fixed.reads / 2)

    def test_ties_in_the_first_and_in_the_last_column(self):
        self.check([0, 0, 0], 6)
        self.check([5, 5, 5], 6)
        self.check([6, 5, 6], 6)
        self.check([0, 6, 6, 0], 6)

    def test_exact_reads_of_the_worst_walk(self):
        # Down all rows first, and then left through all columns.
        reader = CountingReader([9] * 6 + [0], 9)
        self.assertEqual(leftmost_column_from_reader(reader), 0)
        self.assertEqual(reader.reads, 7 + 9 - 1)

    def test_one_read_for_each_row_that_cannot_help(self):
        # The first row needs 1 + 10 reads, and each later row needs one.
        reader = CountingReader([500] * 40, 1024)
        self.assertEqual(leftmost_column_wide(reader), 500)
        self.assertEqual(reader.reads, 11 + 39)

    def test_input_is_not_changed(self):
        matrix = [[0, 0, 1], [0, 1, 1]]
        before = copy.deepcopy(matrix)
        leftmost_column_with_one(matrix)
        rows_with_leftmost_one(matrix)
        self.assertEqual(matrix, before)

    def test_tuples_are_accepted(self):
        self.assertEqual(leftmost_column_with_one(((0, 1), (0, 0))), 1)

    def test_bad_shapes(self):
        bad = [[], [[]], [[0, 1], [1]], [[1], [0, 1]], ["01", "11"], "01", None,
               [[0], None], [[0], []]]
        for matrix in bad:
            for function in (leftmost_column_with_one, rows_with_leftmost_one):
                with self.subTest(matrix=matrix, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(matrix)

    def test_bad_cell_values(self):
        for value in (2, -1, True, False, 1.0, "1", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    leftmost_column_with_one([[value]])
                for function in (leftmost_column_from_reader, leftmost_column_wide):
                    with self.assertRaises(ValueError):
                        function(FixedReader((1, 1), value))

    def test_bad_reader_dimensions(self):
        for size in ((0, 3), (3, 0), (-1, 2), (2, -1), (2.0, 2), (2, True)):
            for function in (leftmost_column_from_reader, leftmost_column_wide):
                with self.subTest(size=size, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(FixedReader(size))


if __name__ == "__main__":
    unittest.main()

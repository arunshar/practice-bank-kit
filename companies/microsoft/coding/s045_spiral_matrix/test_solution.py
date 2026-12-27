"""Tests for s045. Run with: practicebank test s045 --target solution"""

import copy
import itertools
import random
import sys
import tracemalloc
import unittest

from solution import (
    matrix_from_spiral,
    spiral_fill,
    spiral_order,
    spiral_order_counterclockwise,
    spiral_order_from_top_right,
    spiral_positions,
)

# The first three shapes come from the source. All values belong to this bank.
EXAMPLES = [
    ([[1, 2, 3, 4, 5]], [1, 2, 3, 4, 5]),
    ([[1], [2], [3], [4], [5]], [1, 2, 3, 4, 5]),
    ([[1, 2, 3], [4, 5, 6], [7, 8, 9]], [1, 2, 3, 6, 9, 8, 7, 4, 5]),
    ([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]],
     [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]),
    ([[42]], [42]),
    ([], []),
]


def grid(rows, columns):
    """Number the cells row by row from 0, so each value names its cell."""
    return [[r * columns + c for c in range(columns)] for r in range(rows)]


def peel(matrix):
    """Brute force: remove the top row, turn the rest left, and repeat."""
    rest = [tuple(row) for row in matrix]
    result = []
    while rest:
        result.extend(rest[0])
        rest = list(zip(*rest[1:]))[::-1]
    return result


def transpose(matrix):
    return list(zip(*matrix))


def mirror(matrix):
    return [row[::-1] for row in matrix]


# Each reader comes with a brute force for the same walk.
READERS = [
    (spiral_order, peel),
    (spiral_order_counterclockwise, lambda matrix: peel(transpose(matrix))),
    (spiral_order_from_top_right, lambda matrix: peel(mirror(matrix))),
]


class ClockwiseTests(unittest.TestCase):
    def test_examples(self):
        for matrix, expected in EXAMPLES:
            with self.subTest(matrix=matrix):
                self.assertEqual(spiral_order(matrix), expected)

    def test_last_block_is_a_row(self):
        self.assertEqual(
            spiral_order([[1, 2, 3, 4, 5], [6, 7, 8, 9, 10], [11, 12, 13, 14, 15]]),
            [1, 2, 3, 4, 5, 10, 15, 14, 13, 12, 11, 6, 7, 8, 9])

    def test_last_block_is_a_column(self):
        self.assertEqual(
            spiral_order([[1, 2, 3], [4, 5, 6], [7, 8, 9], [10, 11, 12], [13, 14, 15]]),
            [1, 2, 3, 6, 9, 12, 15, 14, 13, 10, 7, 4, 5, 8, 11])


class CounterclockwiseTests(unittest.TestCase):
    def test_source_shapes(self):
        self.assertEqual(spiral_order_counterclockwise([[1, 2, 3, 4, 5]]), [1, 2, 3, 4, 5])
        self.assertEqual(
            spiral_order_counterclockwise([[1], [2], [3], [4], [5]]), [1, 2, 3, 4, 5])
        self.assertEqual(
            spiral_order_counterclockwise([[1, 2, 3], [4, 5, 6], [7, 8, 9]]),
            [1, 4, 7, 8, 9, 6, 3, 2, 5])

    def test_rectangle(self):
        self.assertEqual(
            spiral_order_counterclockwise([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]),
            [1, 5, 9, 10, 11, 12, 8, 4, 3, 2, 6, 7])


class TopRightTests(unittest.TestCase):
    def test_known_results(self):
        self.assertEqual(
            spiral_order_from_top_right([[1, 2, 3], [4, 5, 6], [7, 8, 9]]),
            [3, 2, 1, 4, 7, 8, 9, 6, 5])
        self.assertEqual(spiral_order_from_top_right([[1, 2, 3]]), [3, 2, 1])
        self.assertEqual(spiral_order_from_top_right([[1], [2], [3]]), [1, 2, 3])


class AllReadersTests(unittest.TestCase):
    """Every check runs on the three reading functions."""

    def check(self, matrix):
        for reader, brute in READERS:
            with self.subTest(reader=reader.__name__, matrix=matrix):
                self.assertEqual(reader(matrix), brute(matrix))

    def test_empty(self):
        for matrix in ([], [[]], [[], [], []]):
            for reader, _ in READERS:
                with self.subTest(reader=reader.__name__, matrix=matrix):
                    self.assertEqual(reader(matrix), [])

    def test_every_small_shape(self):
        for rows in range(1, 9):
            for columns in range(1, 9):
                self.check(grid(rows, columns))

    def test_random_against_brute_force(self):
        rng = random.Random(45)
        for _ in range(300):
            rows, columns = rng.randint(1, 14), rng.randint(1, 14)
            self.check([[rng.randint(-5, 5) for _ in range(columns)] for _ in range(rows)])

    def test_unequal_rows_raise(self):
        for matrix in ([[1, 2], [3]], [[1], [2, 3]], [[], [1]], [[1], []]):
            for reader, _ in READERS:
                with self.subTest(reader=reader.__name__, matrix=matrix):
                    with self.assertRaises(ValueError):
                        reader(matrix)

    def test_input_is_unchanged_and_may_be_read_only(self):
        for rows, columns in [(1, 6), (6, 1), (4, 5), (5, 5)]:
            matrix = grid(rows, columns)
            before = copy.deepcopy(matrix)
            self.check(matrix)
            self.assertEqual(matrix, before)
            # Tuples reject every write, even one that is undone later.
            self.check(tuple(tuple(row) for row in matrix))

    def test_values_that_look_like_markers(self):
        # A solution that marks cells, or compares values, breaks on these.
        nan = float("nan")
        matrix = [[None, nan, ""], [False, 0, None], [nan, "", -1]]
        for reader, brute in READERS:
            with self.subTest(reader=reader.__name__):
                result, expected = reader(matrix), brute(matrix)
                self.assertEqual(len(result), 9)
                for value, wanted in zip(result, expected):
                    self.assertIs(value, wanted)

    def test_two_wide_matrices(self):
        # No block is left after one lap, so a late or missing check repeats values.
        size = 5000
        wide = [list(range(size)), list(range(size, 2 * size))]
        self.assertEqual(spiral_order(wide), wide[0] + wide[1][::-1])
        self.assertEqual(
            spiral_order_counterclockwise(wide), [0] + wide[1] + wide[0][:0:-1])
        tall = transpose(wide)
        self.assertEqual(
            spiral_order(tall), [0] + wide[1] + wide[0][:0:-1])
        self.assertEqual(spiral_order_counterclockwise(tall), wide[0] + wide[1][::-1])

    def test_large_rectangles_read_each_cell_once(self):
        for rows, columns in [(101, 300), (300, 101)]:
            matrix = grid(rows, columns)
            for reader, _ in READERS:
                with self.subTest(reader=reader.__name__, rows=rows):
                    self.assertEqual(sorted(reader(matrix)), list(range(rows * columns)))

    def test_long_lines(self):
        numbers = list(range(20000))
        for reader in (spiral_order, spiral_order_counterclockwise):
            self.assertEqual(reader([numbers]), numbers)
            self.assertEqual(reader([[v] for v in numbers]), numbers)

    def test_constant_extra_space(self):
        side = 300
        matrix = [[0] * side for _ in range(side)]
        for reader in (spiral_order, spiral_order_counterclockwise):
            tracemalloc.start()
            try:
                result = reader(matrix)
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            with self.subTest(reader=reader.__name__):
                self.assertEqual(len(result), side * side)
                # One byte per cell would already exceed this limit.
                self.assertLess(peak - sys.getsizeof(result), 32_000)


class FillTests(unittest.TestCase):
    def test_known_squares(self):
        self.assertEqual(spiral_fill(0), [])
        self.assertEqual(spiral_fill(1), [[1]])
        self.assertEqual(spiral_fill(2), [[1, 2], [4, 3]])
        self.assertEqual(spiral_fill(3), [[1, 2, 3], [8, 9, 4], [7, 6, 5]])
        self.assertEqual(
            spiral_fill(4),
            [[1, 2, 3, 4], [12, 13, 14, 5], [11, 16, 15, 6], [10, 9, 8, 7]])

    def test_reading_the_fill_counts_up(self):
        for n in range(1, 25):
            with self.subTest(n=n):
                matrix = spiral_fill(n)
                self.assertEqual([len(row) for row in matrix], [n] * n)
                self.assertEqual(peel(matrix), list(range(1, n * n + 1)))

    def test_negative_size_raises(self):
        for n in (-1, -5):
            with self.assertRaises(ValueError):
                spiral_fill(n)

    def test_rows_are_separate_lists(self):
        matrix = spiral_fill(3)
        matrix[0][0] = 99
        self.assertEqual(matrix[1:], [[8, 9, 4], [7, 6, 5]])


class PositionTests(unittest.TestCase):
    def test_positions_match_brute_force(self):
        for rows in range(1, 9):
            for columns in range(1, 9):
                with self.subTest(rows=rows, columns=columns):
                    expected = [divmod(v, columns) for v in peel(grid(rows, columns))]
                    self.assertEqual(list(spiral_positions(rows, columns)), expected)

    def test_empty_dimensions(self):
        for rows, columns in [(0, 0), (0, 3), (3, 0)]:
            self.assertEqual(list(spiral_positions(rows, columns)), [])

    def test_positions_are_lazy(self):
        first = itertools.islice(spiral_positions(10**9, 3), 5)
        self.assertEqual(list(first), [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2)])

    def test_negative_dimensions_raise_at_the_call(self):
        for rows, columns in [(-1, 3), (3, -1), (-2, -2)]:
            with self.subTest(rows=rows, columns=columns):
                with self.assertRaises(ValueError):
                    spiral_positions(rows, columns)


class RebuildTests(unittest.TestCase):
    def test_known_rectangle(self):
        self.assertEqual(matrix_from_spiral([1, 2, 3, 4, 5, 6], 2, 3), [[1, 2, 3], [6, 5, 4]])

    def test_round_trip(self):
        for rows in range(1, 8):
            for columns in range(1, 8):
                with self.subTest(rows=rows, columns=columns):
                    matrix = grid(rows, columns)
                    self.assertEqual(matrix_from_spiral(peel(matrix), rows, columns), matrix)

    def test_empty_and_wrong_size(self):
        self.assertEqual(matrix_from_spiral([], 0, 0), [])
        self.assertEqual(matrix_from_spiral([], 0, 3), [])
        self.assertEqual(matrix_from_spiral([], 2, 0), [[], []])
        for values, rows, columns in [([1], 0, 0), ([1, 2, 3], 2, 2),
                                      ([1, 2, 3, 4, 5], 2, 2), ([1], -1, -1)]:
            with self.subTest(values=values, rows=rows, columns=columns):
                with self.assertRaises(ValueError):
                    matrix_from_spiral(values, rows, columns)


if __name__ == "__main__":
    unittest.main()

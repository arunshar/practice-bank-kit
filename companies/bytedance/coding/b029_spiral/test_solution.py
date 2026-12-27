"""Tests for b029. Run with: practicebank test b029 --target solution"""

import copy
import itertools
import random
import sys
import tracemalloc
import unittest

from solution import (
    matrix_from_spiral,
    spiral_index_of,
    spiral_order,
    spiral_order_counterclockwise,
    spiral_order_layers,
    spiral_order_visited,
    spiral_position_at,
    spiral_positions,
)

EXAMPLES = [
    ([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]],
     [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]),
    ([[1, 2, 3], [4, 5, 6], [7, 8, 9]], [1, 2, 3, 6, 9, 8, 7, 4, 5]),
    ([[5, 6, 7]], [5, 6, 7]),
    ([[5], [6], [7]], [5, 6, 7]),
    ([[42]], [42]),
    ([], []),
]

READERS = [spiral_order, spiral_order_layers, spiral_order_visited]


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


def peel_cells(rows, columns):
    return [divmod(value, columns) for value in peel(grid(rows, columns))]


class ReaderTests(unittest.TestCase):
    """The base problem. Every check runs on all three readers."""

    def check(self, matrix, expected):
        for reader in READERS:
            with self.subTest(reader=reader.__name__):
                self.assertEqual(reader(matrix), expected)

    def test_examples(self):
        for matrix, expected in EXAMPLES:
            self.check(matrix, expected)

    def test_rows_without_columns(self):
        self.check([[]], [])
        self.check([[], [], []], [])

    def test_two_by_two(self):
        self.check([[1, 2], [3, 4]], [1, 2, 4, 3])

    def test_last_ring_is_a_row(self):
        self.check([[1, 2, 3, 4, 5], [6, 7, 8, 9, 10], [11, 12, 13, 14, 15]],
                   [1, 2, 3, 4, 5, 10, 15, 14, 13, 12, 11, 6, 7, 8, 9])

    def test_last_ring_is_a_column(self):
        self.check([[1, 2, 3], [4, 5, 6], [7, 8, 9], [10, 11, 12], [13, 14, 15]],
                   [1, 2, 3, 6, 9, 12, 15, 14, 13, 10, 7, 4, 5, 8, 11])

    def test_repeated_and_non_integer_values(self):
        self.check([[0, 0], [0, 0]], [0, 0, 0, 0])
        self.check([[None, "a"], [-1, 2.5]], [None, "a", 2.5, -1])

    def test_unequal_rows_raise(self):
        for matrix in ([[1, 2], [3]], [[1], [2, 3]], [[], [1]], [[1], []]):
            for reader in READERS:
                with self.subTest(reader=reader.__name__, matrix=matrix):
                    with self.assertRaises(ValueError):
                        reader(matrix)

    def test_input_is_unchanged_and_may_be_read_only(self):
        for rows, columns in [(1, 6), (6, 1), (4, 5), (5, 5)]:
            matrix = grid(rows, columns)
            before = copy.deepcopy(matrix)
            expected = peel(matrix)
            self.check(matrix, expected)
            self.assertEqual(matrix, before)
            # Tuples reject every write, even one that is undone later.
            self.check(tuple(tuple(row) for row in matrix), expected)

    def test_long_lines_need_no_deep_recursion(self):
        self.check([list(range(20000))], list(range(20000)))
        self.check([[v] for v in range(20000)], list(range(20000)))

    def test_every_small_shape(self):
        for rows in range(1, 10):
            for columns in range(1, 10):
                matrix = grid(rows, columns)
                self.check(matrix, peel(matrix))

    def test_random_against_brute_force(self):
        rng = random.Random(29)
        for _ in range(300):
            rows, columns = rng.randint(1, 14), rng.randint(1, 14)
            matrix = [[rng.randint(-5, 5) for _ in range(columns)]
                      for _ in range(rows)]
            self.check(matrix, peel(matrix))


class AdversarialReaderTests(unittest.TestCase):
    def test_values_that_look_like_markers(self):
        # A solution that marks cells, or compares values, breaks on these.
        nan = float("nan")
        matrix = [[None, nan, ""], [False, 0, None], [nan, "", -1]]
        order = [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0), (1, 0), (1, 1)]
        for reader in READERS:
            with self.subTest(reader=reader.__name__):
                result = reader(matrix)
                self.assertEqual(len(result), 9)
                for value, (r, c) in zip(result, order):
                    self.assertIs(value, matrix[r][c])

    def test_thin_shapes(self):
        for rows, columns in [(2, 9), (9, 2), (3, 9), (9, 3), (1, 2), (2, 1), (3, 1)]:
            matrix = grid(rows, columns)
            for reader in READERS:
                with self.subTest(reader=reader.__name__, rows=rows, columns=columns):
                    self.assertEqual(reader(matrix), peel(matrix))

    def test_rows_can_be_strings(self):
        for reader in READERS:
            self.assertEqual("".join(reader(["abc", "hid", "gfe"])), "abcdefghi")

    def test_random_access_at_each_ring_border(self):
        # The binary search is most likely to fail on the first and last cell of a ring.
        for rows, columns in [(10**9, 10**9 - 1), (10**12, 1), (1, 10**12), (7, 10**9)]:
            rings = (min(rows, columns) + 1) // 2
            for ring in {0, 1, rings // 2, rings - 2, rings - 1}:
                if not 0 <= ring < rings:
                    continue
                start = spiral_index_of(rows, columns, ring, ring)
                with self.subTest(rows=rows, columns=columns, ring=ring):
                    self.assertEqual(spiral_position_at(rows, columns, start), (ring, ring))
                    if ring:
                        self.assertEqual(
                            spiral_position_at(rows, columns, start - 1), (ring, ring - 1))
            last = spiral_position_at(rows, columns, rows * columns - 1)
            self.assertEqual(spiral_index_of(rows, columns, *last), rows * columns - 1)


class ConstantSpaceTests(unittest.TestCase):
    def peak_bytes(self, action):
        tracemalloc.start()
        try:
            result = action()
            return tracemalloc.get_traced_memory()[1], result
        finally:
            tracemalloc.stop()

    def test_readers_use_no_visited_structure(self):
        side = 400
        matrix = [[0] * side for _ in range(side)]
        cells = side * side
        for reader in (spiral_order, spiral_order_layers):
            with self.subTest(reader=reader.__name__):
                peak, result = self.peak_bytes(lambda: reader(matrix))
                self.assertEqual(len(result), cells)
                # Subtract the output list, including the spare room it reserved.
                # Even one byte per cell would exceed this limit.
                self.assertLess(peak - sys.getsizeof(result), 32_000)

    def test_positions_use_constant_memory(self):
        peak, count = self.peak_bytes(
            lambda: sum(1 for _ in spiral_positions(300, 300)))
        self.assertEqual(count, 90000)
        self.assertLess(peak, 32_000)


class PositionTests(unittest.TestCase):
    def test_positions_match_brute_force(self):
        for rows in range(1, 9):
            for columns in range(1, 9):
                with self.subTest(rows=rows, columns=columns):
                    self.assertEqual(list(spiral_positions(rows, columns)),
                                     peel_cells(rows, columns))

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
                with self.assertRaises(ValueError):
                    spiral_position_at(rows, columns, 0)
                with self.assertRaises(ValueError):
                    spiral_index_of(rows, columns, 0, 0)

    def test_random_access_both_ways(self):
        for rows in range(1, 9):
            for columns in range(1, 9):
                for k, cell in enumerate(peel_cells(rows, columns)):
                    with self.subTest(rows=rows, columns=columns, k=k):
                        self.assertEqual(spiral_position_at(rows, columns, k), cell)
                        self.assertEqual(spiral_index_of(rows, columns, *cell), k)

    def test_random_access_on_huge_shapes(self):
        rng = random.Random(54)
        for _ in range(300):
            rows, columns = rng.randint(1, 10**9), rng.randint(1, 10**9)
            k = rng.randrange(rows * columns)
            row, column = spiral_position_at(rows, columns, k)
            self.assertEqual(spiral_index_of(rows, columns, row, column), k)

    def test_index_outside_the_matrix_raises(self):
        for rows, columns, k in [(3, 4, -1), (3, 4, 12), (0, 0, 0), (0, 5, 0)]:
            with self.subTest(rows=rows, columns=columns, k=k):
                with self.assertRaises(ValueError):
                    spiral_position_at(rows, columns, k)

    def test_cell_outside_the_matrix_raises(self):
        for row, column in [(-1, 0), (0, -1), (3, 0), (0, 4)]:
            with self.subTest(row=row, column=column):
                with self.assertRaises(ValueError):
                    spiral_index_of(3, 4, row, column)


class OtherWalkTests(unittest.TestCase):
    def test_counterclockwise(self):
        self.assertEqual(
            spiral_order_counterclockwise([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]),
            [1, 5, 9, 10, 11, 12, 8, 4, 3, 2, 6, 7])
        for matrix in ([], [[]], [[], []]):
            self.assertEqual(spiral_order_counterclockwise(matrix), [])
        with self.assertRaises(ValueError):
            spiral_order_counterclockwise([[1, 2], [3]])

    def test_counterclockwise_matches_transposed_brute_force(self):
        for rows in range(1, 7):
            for columns in range(1, 7):
                matrix = grid(rows, columns)
                self.assertEqual(spiral_order_counterclockwise(matrix),
                                 peel(list(zip(*matrix))))

    def test_rebuild_known_square(self):
        self.assertEqual(matrix_from_spiral(list(range(1, 10)), 3, 3),
                         [[1, 2, 3], [8, 9, 4], [7, 6, 5]])

    def test_rebuild_round_trip(self):
        for rows in range(1, 8):
            for columns in range(1, 8):
                matrix = grid(rows, columns)
                self.assertEqual(
                    matrix_from_spiral(peel(matrix), rows, columns), matrix)

    def test_rebuild_empty_and_wrong_size(self):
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

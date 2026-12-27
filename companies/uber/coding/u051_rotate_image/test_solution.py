import copy
import math
import random
import unittest

from solution import (
    rotate_by_angle,
    rotate_clockwise,
    rotate_clockwise_single_write,
    rotate_counterclockwise,
    rotate_in_pieces,
    rotated_rectangle,
)


def numbered(rows, cols):
    """A matrix with a different value in every cell."""
    return [[r * cols + c + 1 for c in range(cols)] for r in range(rows)]


def brute_clockwise(matrix):
    """Copy each cell (r, c) to (c, rows - 1 - r) in a second matrix."""
    rows, cols = len(matrix), len(matrix[0])
    out = [[None] * rows for _ in range(cols)]
    for r in range(rows):
        for c in range(cols):
            out[c][rows - 1 - r] = matrix[r][c]
    return out


def brute_counterclockwise(matrix):
    """Copy each cell (r, c) to (cols - 1 - c, r) in a second matrix."""
    rows, cols = len(matrix), len(matrix[0])
    out = [[None] * rows for _ in range(cols)]
    for r in range(rows):
        for c in range(cols):
            out[cols - 1 - c][r] = matrix[r][c]
    return out


def brute_angle(matrix, angle, background, out_size):
    """Weigh every source pixel for every output cell, with complex numbers."""
    n = len(matrix)
    back = complex(math.cos(angle), -math.sin(angle))
    out = []
    for r in range(out_size):
        row = []
        for c in range(out_size):
            offset = complex(c - (out_size - 1) / 2, r - (out_size - 1) / 2)
            point = offset * back + complex((n - 1) / 2, (n - 1) / 2)
            x, y = point.real, point.imag
            if min(x, y) < -1e-9 or max(x, y) > n - 1 + 1e-9:
                row.append(background)
                continue
            row.append(sum(
                matrix[i][j] * max(0, 1 - abs(x - j)) * max(0, 1 - abs(y - i))
                for i in range(n) for j in range(n)))
        out.append(row)
    return out


class CountingRow(list):
    """A row that records the position of every cell assignment."""

    def __init__(self, values, index, writes):
        super().__init__(values)
        self.index, self.writes = index, writes

    def __setitem__(self, key, value):
        columns = range(len(self))[key]
        for c in columns if isinstance(key, slice) else [columns]:
            self.writes.append((self.index, c))
        super().__setitem__(key, value)

    def reverse(self):
        self[:] = self[::-1]


CLOCKWISE = (rotate_clockwise, rotate_clockwise_single_write)


class InPlaceTests(unittest.TestCase):
    def check(self, function, before, after):
        matrix = copy.deepcopy(before)
        row_objects = list(matrix)
        self.assertIsNone(function(matrix))
        self.assertEqual(matrix, after)
        for row, original in zip(matrix, row_objects):
            self.assertIs(row, original)

    def test_example_clockwise(self):
        for function in CLOCKWISE:
            self.check(function, [[1, 2, 3], [4, 5, 6], [7, 8, 9]],
                       [[7, 4, 1], [8, 5, 2], [9, 6, 3]])

    def test_example_counterclockwise(self):
        self.check(rotate_counterclockwise, [[1, 2, 3], [4, 5, 6], [7, 8, 9]],
                   [[3, 6, 9], [2, 5, 8], [1, 4, 7]])

    def test_even_side(self):
        for function in CLOCKWISE:
            self.check(function, [[1, 2], [3, 4]], [[3, 1], [4, 2]])
        self.check(rotate_counterclockwise, [[1, 2], [3, 4]], [[2, 4], [1, 3]])

    def test_one_cell_and_empty(self):
        for function in (*CLOCKWISE, rotate_counterclockwise):
            self.check(function, [[5]], [[5]])
            self.check(function, [], [])

    def test_bad_shape_raises_and_changes_nothing(self):
        for function in (*CLOCKWISE, rotate_counterclockwise):
            for bad in ([[1, 2, 3], [4, 5, 6]], [[1], [2]], [[]],
                        [[1, 2], [3]], [[1, 2], [3, 4, 5]]):
                matrix = copy.deepcopy(bad)
                with self.assertRaises(ValueError):
                    function(matrix)
                self.assertEqual(matrix, bad)

    def test_random_against_brute_force(self):
        rng = random.Random(54)
        for n in list(range(1, 21)) * 5:
            matrix = [[rng.randint(-1000, 1000) for _ in range(n)]
                      for _ in range(n)]
            for function in CLOCKWISE:
                self.check(function, matrix, brute_clockwise(matrix))
            self.check(rotate_counterclockwise, matrix,
                       brute_counterclockwise(matrix))

    def test_every_element_appears_once(self):
        for function in CLOCKWISE:
            for n in range(1, 10):
                matrix = numbered(n, n)
                function(matrix)
                self.assertEqual(sorted(v for row in matrix for v in row),
                                 list(range(1, n * n + 1)))

    def test_single_write_assigns_each_cell_at_most_once(self):
        for n in range(1, 10):
            writes = []
            matrix = [CountingRow(row, r, writes)
                      for r, row in enumerate(numbered(n, n))]
            rotate_clockwise_single_write(matrix)
            self.assertEqual([list(row) for row in matrix],
                             brute_clockwise(numbered(n, n)))
            self.assertEqual(len(writes), len(set(writes)))

    def test_only_the_center_of_an_odd_side_stays(self):
        for function in (*CLOCKWISE, rotate_counterclockwise):
            for n in range(1, 10):
                before = numbered(n, n)
                after = copy.deepcopy(before)
                function(after)
                same = [(r, c) for r in range(n) for c in range(n)
                        if before[r][c] == after[r][c]]
                self.assertEqual(same, [(n // 2, n // 2)] if n % 2 else [])

    def test_cells_are_moved_and_never_compared(self):
        # NaN is not equal to itself, and None has no order, so check identity.
        cells = [math.nan, None, "x", (1,), -0.0, 0, False, [], math.nan]
        for function in CLOCKWISE:
            matrix = [cells[0:3], cells[3:6], cells[6:9]]
            function(matrix)
            for r in range(3):
                for c in range(3):
                    self.assertIs(matrix[c][2 - r], cells[3 * r + c])

    def test_four_turns_and_opposite_turns_restore(self):
        start = numbered(5, 5)
        matrix = copy.deepcopy(start)
        for _ in range(4):
            rotate_clockwise(matrix)
        self.assertEqual(matrix, start)
        rotate_clockwise(matrix)
        self.assertNotEqual(matrix, start)
        rotate_counterclockwise(matrix)
        self.assertEqual(matrix, start)


class RectangleTests(unittest.TestCase):
    def test_examples(self):
        matrix = [[1, 2, 3], [4, 5, 6]]
        self.assertEqual(rotated_rectangle(matrix), [[4, 1], [5, 2], [6, 3]])
        self.assertEqual(matrix, [[1, 2, 3], [4, 5, 6]])
        self.assertEqual(rotated_rectangle([[1, 2, 3]]), [[1], [2], [3]])
        self.assertEqual(rotated_rectangle([[1], [2], [3]]), [[3, 2, 1]])
        self.assertEqual(rotated_rectangle([]), [])

    def test_bad_shape(self):
        for bad in ([[]], [[], []], [[1, 2], [3]], [[1], [2, 3]]):
            with self.assertRaises(ValueError):
                rotated_rectangle(bad)

    def test_all_small_shapes(self):
        for rows in range(1, 8):
            for cols in range(1, 8):
                matrix = numbered(rows, cols)
                self.assertEqual(rotated_rectangle(matrix),
                                 brute_clockwise(matrix))


class AngleTests(unittest.TestCase):
    def assert_close(self, actual, expected):
        self.assertEqual([len(row) for row in actual],
                         [len(row) for row in expected])
        for row_a, row_e in zip(actual, expected):
            for a, e in zip(row_a, row_e):
                self.assertAlmostEqual(a, e, places=6)

    def test_example_45_degrees(self):
        cross = [[0, 0, 0], [0, 8, 0], [0, 0, 0]]
        side = 8 * (1 - math.sqrt(0.5)) ** 2
        self.assert_close(rotate_by_angle(cross, math.pi / 4, background=-1),
                          [[-1, side, -1], [side, 8, side], [-1, side, -1]])

    def test_quarter_turns_are_exact(self):
        # Sides 1 to 40 include sizes where rounding pushes edges outside.
        for n in range(1, 41):
            matrix = numbered(n, n)
            for expand in (False, True):
                for turns in range(-4, 5):
                    expected = matrix
                    for _ in range(turns % 4):
                        expected = brute_clockwise(expected)
                    self.assertEqual(
                        rotate_by_angle(matrix, turns * math.pi / 2,
                                        background=-7, expand=expand),
                        expected)

    def test_input_unchanged_and_result_is_new(self):
        matrix = numbered(4, 4)
        result = rotate_by_angle(matrix, 0.0)
        self.assertEqual(matrix, numbered(4, 4))
        result[0][0] = 99
        self.assertEqual(matrix[0][0], 1)

    def test_positive_angle_is_clockwise(self):
        # A bright cell just above the center moves toward the right.
        matrix = [[0] * 5 for _ in range(5)]
        matrix[1][2] = 100
        small_turn = rotate_by_angle(matrix, 0.5)
        self.assertGreater(small_turn[1][3], 0)
        self.assertEqual(small_turn[1][1], 0)

    def test_expanded_side(self):
        for n, angle, side in ((3, math.pi / 4, 5), (1, math.pi / 4, 2),
                               (10, math.pi / 6, 14), (4, 0.0, 4)):
            result = rotate_by_angle(numbered(n, n), angle, expand=True)
            self.assertEqual(len(result), side)
            self.assertTrue(all(len(row) == side for row in result))

    def test_random_against_brute_force(self):
        rng = random.Random(2026)
        for _ in range(150):
            n = rng.randint(1, 8)
            matrix = [[rng.randint(-1000, 1000) for _ in range(n)]
                      for _ in range(n)]
            angle = rng.uniform(-10, 10)
            same = rotate_by_angle(matrix, angle, background=5.0)
            self.assert_close(same, brute_angle(matrix, angle, 5.0, n))
            grown = rotate_by_angle(matrix, angle, background=5.0, expand=True)
            side = math.ceil(n * (abs(math.cos(angle)) + abs(math.sin(angle))))
            self.assert_close(grown, brute_angle(matrix, angle, 5.0, side))

    def test_points_near_the_border(self):
        # A tiny turn moves the corners outside by more than the rounding rule
        # allows. A smaller turn stays within it and changes nothing.
        matrix = numbered(3, 3)
        outside = rotate_by_angle(matrix, 1e-6, background=-7)
        self.assertEqual([outside[r][c] for r in (0, 2) for c in (0, 2)], [-7] * 4)
        self.assertEqual(rotate_by_angle(matrix, 1e-11, background=-7), matrix)

    def test_equal_and_negative_cells_keep_their_value(self):
        # Blending equal cells must give that value back wherever it is inside.
        flat = [[-1000] * 7 for _ in range(7)]
        for row in rotate_by_angle(flat, 0.7, background=3):
            for value in row:
                self.assertAlmostEqual(value, 3 if value > 0 else -1000)
        self.assertAlmostEqual(rotate_by_angle(flat, 0.7)[3][3], -1000)

    def test_one_cell_and_empty(self):
        self.assertEqual(rotate_by_angle([[9]], 1.234, background=-1), [[9]])
        for expand in (False, True):
            self.assertEqual(rotate_by_angle([], 1.0, expand=expand), [])

    def test_bad_values(self):
        for bad in (math.nan, math.inf, "1", None, True, 10 ** 400, -10 ** 400):
            with self.assertRaises(ValueError):
                rotate_by_angle([[1]], bad)
            with self.assertRaises(ValueError):
                rotate_by_angle([[1]], 0.0, background=bad)
            with self.assertRaises(ValueError):
                rotate_by_angle([[bad]], 0.0)
        for bad in ([[1, 2]], [[1, 2], [3]], [[]]):
            with self.assertRaises(ValueError):
                rotate_by_angle(bad, 0.0)


class PiecesTests(unittest.TestCase):
    def test_example(self):
        image = [[1, 2, 3], [4, 5, 6]]

        def read(top, left, height, width):
            return [row[left:left + width] for row in image[top:top + height]]

        pieces = sorted(rotate_in_pieces(read, 2, 3, 2))
        self.assertEqual(pieces, [(0, 0, [[4, 1], [5, 2]]), (2, 0, [[6, 3]])])

    def test_all_small_shapes(self):
        for rows in range(1, 8):
            for cols in range(1, 8):
                for size in range(1, 9):
                    self.check_shape(rows, cols, size)

    def check_shape(self, rows, cols, size):
        image = numbered(rows, cols)
        read_cells = []

        def read(top, left, height, width):
            self.assertTrue(1 <= height <= size and 1 <= width <= size)
            self.assertTrue(0 <= top and top + height <= rows)
            self.assertTrue(0 <= left and left + width <= cols)
            read_cells.extend((r, c) for r in range(top, top + height)
                              for c in range(left, left + width))
            return [row[left:left + width] for row in image[top:top + height]]

        out = [[None] * rows for _ in range(cols)]
        for top, left, piece in rotate_in_pieces(read, rows, cols, size):
            for r, row in enumerate(piece, top):
                for c, value in enumerate(row, left):
                    self.assertTrue(0 <= r < cols and 0 <= c < rows)
                    self.assertIsNone(out[r][c])
                    out[r][c] = value
        self.assertEqual(out, brute_clockwise(image))
        self.assertEqual(len(read_cells), rows * cols)
        self.assertEqual(len(set(read_cells)), rows * cols)

    def test_reads_only_on_demand(self):
        calls = []

        def read(top, left, height, width):
            calls.append((top, left))
            return [[0] * width for _ in range(height)]

        pieces = rotate_in_pieces(read, 100_000, 100_000, 10)
        self.assertEqual(calls, [])
        next(pieces)
        self.assertEqual(len(calls), 1)

    def test_bad_arguments(self):
        def read(top, left, height, width):
            return [[0] * width for _ in range(height)]

        for bad in (0, -1, 1.5, True, "2"):
            for sizes in ((bad, 2, 2), (2, bad, 2), (2, 2, bad)):
                with self.assertRaises(ValueError):
                    rotate_in_pieces(read, *sizes)
        for wrong in ([[0, 0]], [[0, 0], [0]], [[0, 0]] * 3):
            with self.assertRaises(ValueError):
                list(rotate_in_pieces(lambda *_: wrong, 2, 2, 2))


if __name__ == "__main__":
    unittest.main()

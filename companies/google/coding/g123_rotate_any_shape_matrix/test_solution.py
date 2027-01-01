import copy
import random
import unittest

from solution import (
    reflected,
    rotate_flat_fast,
    rotate_flat_in_place,
    rotate_square_in_place,
    rotate_window_in_place,
    rotated_clockwise,
    rotated_quarter_turns,
)

FLAT = (rotate_flat_in_place, rotate_flat_fast)


def numbered(rows, cols):
    """A matrix with a different value in every cell."""
    return [[r * cols + c + 1 for c in range(cols)] for r in range(rows)]


def moved(matrix, new_rows, new_cols, place):
    """Copy every cell (r, c) to place(r, c) in a second matrix."""
    out = [[None] * new_cols for _ in range(new_rows)]
    for r, row in enumerate(matrix):
        for c, value in enumerate(row):
            new_r, new_c = place(r, c)
            out[new_r][new_c] = value
    return out


def brute_clockwise(matrix):
    rows, cols = len(matrix), len(matrix[0])
    return moved(matrix, cols, rows, lambda r, c: (c, rows - 1 - r))


def shapes(largest):
    return [(r, c) for r in range(1, largest + 1) for c in range(1, largest + 1)]


class NewMatrixTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            rotated_clockwise([[1, 2, 3], [4, 5, 6]]), [[4, 1], [5, 2], [6, 3]]
        )

    def test_rows_columns_and_one_cell(self):
        self.assertEqual(rotated_clockwise([[1, 2, 3]]), [[1], [2], [3]])
        self.assertEqual(rotated_clockwise([[1], [2], [3]]), [[3, 2, 1]])
        self.assertEqual(rotated_clockwise([[5]]), [[5]])
        self.assertEqual(rotated_clockwise([]), [])

    def test_every_small_shape(self):
        for rows, cols in shapes(7):
            with self.subTest(rows=rows, cols=cols):
                matrix = numbered(rows, cols)
                self.assertEqual(rotated_clockwise(matrix), brute_clockwise(matrix))
                self.assertEqual(matrix, numbered(rows, cols))

    def test_bad_rows(self):
        for bad in ([[1, 2], [3]], [[1], [2, 3]], [[]], [[], []]):
            for function in (rotated_clockwise, rotate_square_in_place):
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(copy.deepcopy(bad))


class SquareTests(unittest.TestCase):
    def test_three_by_three(self):
        matrix = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        row_objects = list(matrix)
        self.assertIsNone(rotate_square_in_place(matrix))
        self.assertEqual(matrix, [[7, 4, 1], [8, 5, 2], [9, 6, 3]])
        for before, after in zip(row_objects, matrix):
            self.assertIs(before, after)

    def test_every_small_size(self):
        for size in range(1, 12):
            with self.subTest(size=size):
                matrix = numbered(size, size)
                expected = brute_clockwise(matrix)
                rotate_square_in_place(matrix)
                self.assertEqual(matrix, expected)

    def test_empty(self):
        matrix = []
        rotate_square_in_place(matrix)
        self.assertEqual(matrix, [])

    def test_rectangle_is_rejected_unchanged(self):
        matrix = numbered(2, 3)
        with self.assertRaises(ValueError):
            rotate_square_in_place(matrix)
        self.assertEqual(matrix, numbered(2, 3))


class WindowTests(unittest.TestCase):
    def test_example(self):
        matrix = numbered(3, 4)
        rotate_window_in_place(matrix, 1, 2, 2)
        self.assertEqual(matrix, [[1, 2, 3, 4], [5, 6, 11, 7], [9, 10, 12, 8]])

    def test_every_window_of_small_matrices(self):
        for rows, cols in shapes(5):
            for size in range(1, min(rows, cols) + 1):
                for top in range(rows - size + 1):
                    for left in range(cols - size + 1):
                        matrix = numbered(rows, cols)
                        window = [
                            row[left : left + size] for row in matrix[top : top + size]
                        ]
                        expected = numbered(rows, cols)
                        for r, row in enumerate(brute_clockwise(window)):
                            expected[top + r][left : left + size] = row
                        rotate_window_in_place(matrix, top, left, size)
                        self.assertEqual(matrix, expected)

    def test_windows_that_do_not_fit(self):
        for top, left, size in [
            (0, 0, 3), (1, 0, 2), (0, 2, 2), (-1, 0, 1), (0, -1, 1),
            (0, 0, 0), (2, 0, 1), (0, 0, True), (0.0, 0, 1),
        ]:
            with self.subTest(top=top, left=left, size=size):
                matrix = numbered(2, 3)
                with self.assertRaises(ValueError):
                    rotate_window_in_place(matrix, top, left, size)
                self.assertEqual(matrix, numbered(2, 3))


class FlatTests(unittest.TestCase):
    def test_source_example(self):
        for function in FLAT:
            cells = [1, 2, 3, 4, 5, 6]
            self.assertIsNone(function(cells, 2, 3))
            self.assertEqual(cells, [4, 1, 5, 2, 6, 3])

    def test_every_small_shape(self):
        for rows, cols in shapes(9):
            matrix = numbered(rows, cols)
            expected = [value for row in brute_clockwise(matrix) for value in row]
            for function in FLAT:
                with self.subTest(rows=rows, cols=cols, function=function.__name__):
                    cells = [value for row in matrix for value in row]
                    function(cells, rows, cols)
                    self.assertEqual(cells, expected)

    def test_thin_shapes_and_cells_that_look_empty(self):
        # The values must not be used as marks for cells that were moved.
        for rows, cols in [(1, 50), (50, 1), (2, 49), (49, 2), (3, 64)]:
            pool = [None, 0, False, "", -1]
            matrix = [[pool[(r + 2 * c) % 5] for c in range(cols)] for r in range(rows)]
            expected = [value for row in brute_clockwise(matrix) for value in row]
            for function in FLAT:
                with self.subTest(rows=rows, cols=cols, function=function.__name__):
                    cells = [value for row in matrix for value in row]
                    function(cells, rows, cols)
                    self.assertEqual([repr(v) for v in cells], [repr(v) for v in expected])

    def test_four_turns_restore_the_list(self):
        for rows, cols in [(7, 12), (13, 5), (8, 8)]:
            for function in FLAT:
                cells = list(range(rows * cols))
                for turn in range(4):
                    function(cells, *((rows, cols) if turn % 2 == 0 else (cols, rows)))
                    self.assertEqual(cells == list(range(rows * cols)), turn == 3)

    def test_larger_shape_with_repeated_values(self):
        rng = random.Random(123)
        matrix = [[rng.randint(0, 3) for _ in range(90)] for _ in range(61)]
        expected = [value for row in brute_clockwise(matrix) for value in row]
        for function in FLAT:
            cells = [value for row in matrix for value in row]
            function(cells, 61, 90)
            self.assertEqual(cells, expected)

    def test_bad_sizes(self):
        for rows, cols in [(2, 2), (0, 3), (3, 0), (-1, -3), (True, 3), (1.0, 3)]:
            for function in FLAT:
                with self.subTest(rows=rows, cols=cols, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([1, 2, 3], rows, cols)


class TurnTests(unittest.TestCase):
    def test_example(self):
        matrix = [[1, 2, 3], [4, 5, 6]]
        self.assertEqual(rotated_quarter_turns(matrix, 2), [[6, 5, 4], [3, 2, 1]])
        self.assertEqual(rotated_quarter_turns(matrix, -1), [[3, 6], [2, 5], [1, 4]])

    def test_same_as_repeated_single_turns(self):
        for rows, cols in shapes(5):
            expected = numbered(rows, cols)
            for turns in range(9):
                for same in (turns, turns - 12):
                    with self.subTest(rows=rows, cols=cols, turns=same):
                        self.assertEqual(
                            rotated_quarter_turns(numbered(rows, cols), same), expected
                        )
                expected = brute_clockwise(expected)

    def test_result_shares_no_row_with_the_input(self):
        matrix = numbered(2, 2)
        for turns in range(4):
            rotated_quarter_turns(matrix, turns)[0][0] = 99
        self.assertEqual(matrix, numbered(2, 2))

    def test_bad_turns_and_empty(self):
        for bad in (1.0, "1", True, None):
            with self.assertRaises(ValueError):
                rotated_quarter_turns([[1]], bad)
        self.assertEqual([rotated_quarter_turns([], k) for k in range(4)], [[]] * 4)


class ReflectionTests(unittest.TestCase):
    def test_examples(self):
        matrix = [[1, 2, 3], [4, 5, 6]]
        for axis, expected in {
            "vertical": [[3, 2, 1], [6, 5, 4]],
            "horizontal": [[4, 5, 6], [1, 2, 3]],
            "main diagonal": [[1, 4], [2, 5], [3, 6]],
            "anti-diagonal": [[6, 3], [5, 2], [4, 1]],
        }.items():
            with self.subTest(axis=axis):
                self.assertEqual(reflected(matrix, axis), expected)
                self.assertEqual(reflected([], axis), [])

    def test_every_small_shape(self):
        for m, n in shapes(6):
            matrix = numbered(m, n)
            for axis, expected in {
                "vertical": moved(matrix, m, n, lambda r, c: (r, n - 1 - c)),
                "horizontal": moved(matrix, m, n, lambda r, c: (m - 1 - r, c)),
                "main diagonal": moved(matrix, n, m, lambda r, c: (c, r)),
                "anti-diagonal": moved(
                    matrix, n, m, lambda r, c: (n - 1 - c, m - 1 - r)
                ),
            }.items():
                with self.subTest(rows=m, cols=n, axis=axis):
                    self.assertEqual(reflected(matrix, axis), expected)
                    self.assertEqual(matrix, numbered(m, n))

    def test_two_mirrors_make_a_turn(self):
        for rows, cols in shapes(4):
            matrix = numbered(rows, cols)
            self.assertEqual(
                reflected(reflected(matrix, "main diagonal"), "vertical"),
                brute_clockwise(matrix),
            )

    def test_unknown_axis(self):
        for bad in ("", "diagonal", "Vertical", None):
            with self.assertRaises(ValueError):
                reflected([[1]], bad)


if __name__ == "__main__":
    unittest.main()

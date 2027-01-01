"""Tests for w074. They import only public names from the solution module."""

import random
import tracemalloc
import unittest

from solution import (
    copy_block,
    copy_block_clipped,
    copy_block_flat,
    copy_range,
    move_block,
    move_block_keep_all,
)

MATRIX_FUNCS = (copy_block, copy_block_clipped, move_block, move_block_keep_all)


def grid():
    return [[1, 2, 3, 4, 5], [6, 7, 8, 9, 10], [11, 12, 13, 14, 15], [16, 17, 18, 19, 20]]


def brute(matrix, r0, c0, h, w, dr, dc, clear=False, fill=0):
    """Lift every source cell that exists into a dictionary, then put it down."""
    out = [row[:] for row in matrix]
    rows, cols = len(out), len(out[0])
    lifted = {
        (r, c): matrix[r][c]
        for r in range(max(r0, 0), min(r0 + h, rows))
        for c in range(max(c0, 0), min(c0 + w, cols))
    }
    if clear:
        for r, c in lifted:
            out[r][c] = fill
    for (r, c), value in lifted.items():
        i, j = r + dr - r0, c + dc - c0
        if 0 <= i < rows and 0 <= j < cols:
            out[i][j] = value
    return out


def brute_keep_all(matrix, r0, c0, h, w, dr, dc):
    out = brute(matrix, r0, c0, h, w, dr, dc)
    old = {(r, c) for r in range(r0, r0 + h) for c in range(c0, c0 + w)}
    new = {(r + dr - r0, c + dc - c0) for r, c in old}
    for r, c in old - new:
        i, j = r, c
        while (i, j) in old:
            i, j = i + dr - r0, j + dc - c0
        out[r][c] = matrix[i][j]
    return out


class RecordingRow(list):
    """A row that writes down every read and write of a single cell."""

    def __init__(self, values, number, log):
        super().__init__(values)
        self.number, self.log = number, log

    def __getitem__(self, column):
        self.log.append(("read", self.number, column))
        return super().__getitem__(column)

    def __setitem__(self, column, value):
        self.log.append(("write", self.number, column))
        super().__setitem__(column, value)


class ExampleTests(unittest.TestCase):
    def check(self, func, args, want):
        matrix = grid()
        self.assertIsNone(func(matrix, *args))
        self.assertEqual(matrix, want)

    def test_overlap_down_right(self):
        self.check(copy_block, (0, 0, 2, 3, 1, 1),
                   [[1, 2, 3, 4, 5], [6, 1, 2, 3, 10], [11, 6, 7, 8, 15], [16, 17, 18, 19, 20]])

    def test_overlap_up_right(self):
        self.check(copy_block, (1, 0, 2, 3, 0, 1),
                   [[1, 6, 7, 8, 5], [6, 11, 12, 13, 10], [11, 12, 13, 14, 15],
                    [16, 17, 18, 19, 20]])

    def test_apart(self):
        self.check(copy_block, (0, 0, 2, 2, 2, 3),
                   [[1, 2, 3, 4, 5], [6, 7, 8, 9, 10], [11, 12, 13, 1, 2], [16, 17, 18, 6, 7]])

    def test_within_one_row(self):
        self.check(copy_block, (1, 0, 1, 4, 1, 1),
                   [[1, 2, 3, 4, 5], [6, 6, 7, 8, 9], [11, 12, 13, 14, 15], [16, 17, 18, 19, 20]])

    def test_range(self):
        values = [1, 2, 3, 4, 5]
        self.assertIsNone(copy_range(values, 0, 4, 1))
        self.assertEqual(values, [1, 1, 2, 3, 4])
        values = [1, 2, 3, 4, 5]
        copy_range(values, 2, 3, 0)
        self.assertEqual(values, [3, 4, 5, 4, 5])

    def test_clipped(self):
        self.check(copy_block_clipped, (0, 0, 2, 3, -1, 3),
                   [[1, 2, 3, 6, 7], [6, 7, 8, 9, 10], [11, 12, 13, 14, 15], [16, 17, 18, 19, 20]])
        self.check(copy_block_clipped, (3, 4, 5, 5, 0, 0),
                   [[20, 2, 3, 4, 5], [6, 7, 8, 9, 10], [11, 12, 13, 14, 15],
                    [16, 17, 18, 19, 20]])

    def test_flat(self):
        cells = list(range(1, 21))
        self.assertIsNone(copy_block_flat(cells, 5, 0, 0, 2, 3, 1, 1))
        self.assertEqual(cells, [1, 2, 3, 4, 5, 6, 1, 2, 3, 10, 11, 6, 7, 8, 15, 16, 17, 18, 19, 20])

    def test_move(self):
        self.check(move_block, (0, 0, 2, 3, 1, 1),
                   [[0, 0, 0, 4, 5], [0, 1, 2, 3, 10], [11, 6, 7, 8, 15], [16, 17, 18, 19, 20]])

    def test_keep_all(self):
        self.check(move_block_keep_all, (0, 0, 1, 3, 0, 1),
                   [[4, 1, 2, 3, 5], [6, 7, 8, 9, 10], [11, 12, 13, 14, 15], [16, 17, 18, 19, 20]])


class OrderTests(unittest.TestCase):
    def test_every_source_cell_is_read_before_it_is_overwritten(self):
        for dr in range(4):
            for dc in range(4):
                log = []
                matrix = [RecordingRow(range(10 * r, 10 * r + 6), r, log) for r in range(6)]
                copy_block(matrix, 1, 1, 3, 3, dr, dc)
                written = set()
                for action, row, column in log:
                    if action == "write":
                        written.add((row, column))
                    elif 1 <= row < 4 and 1 <= column < 4:
                        self.assertNotIn((row, column), written, (dr, dc))


class EdgeTests(unittest.TestCase):
    def test_all_directions_with_overlap(self):
        for dr in range(3):
            for dc in range(4):
                with self.subTest(dr=dr, dc=dc):
                    args = (1, 1, 2, 2, dr, dc)
                    want = brute(grid(), *args)
                    for func in (copy_block, copy_block_clipped):
                        matrix = grid()
                        func(matrix, *args)
                        self.assertEqual(matrix, want)
                    cells = sum(grid(), [])
                    copy_block_flat(cells, 5, *args)
                    self.assertEqual(cells, sum(want, []))
                    matrix = grid()
                    move_block(matrix, *args, fill=-1)
                    self.assertEqual(matrix, brute(grid(), *args, clear=True, fill=-1))

    def test_same_position_changes_nothing(self):
        for func in MATRIX_FUNCS:
            matrix = grid()
            func(matrix, 1, 1, 2, 3, 1, 1)
            self.assertEqual(matrix, grid())

    def test_touching_blocks(self):
        matrix = [[1, 2, 3, 4]]
        copy_block(matrix, 0, 0, 1, 2, 0, 2)
        self.assertEqual(matrix, [[1, 2, 1, 2]])

    def test_zero_size_changes_nothing(self):
        for func in MATRIX_FUNCS:
            matrix = grid()
            func(matrix, 4, 5, 0, 0, 0, 0)
            func(matrix, 0, 0, 0, 3, 2, 1)
            func(matrix, 0, 0, 3, 0, 1, 5)
            self.assertEqual(matrix, grid())
            empty = []
            func(empty, 0, 0, 0, 0, 0, 0)
            self.assertEqual(empty, [])
        values = []
        copy_range(values, 0, 0, 0)
        copy_block_flat(values, 3, 0, 0, 0, 2, 0, 1)
        self.assertEqual(values, [])

    def test_clipped_fully_outside(self):
        for args in ((0, 0, 2, 2, -2, 0), (0, 0, 2, 2, 4, 0), (0, 0, 2, 2, 0, 5),
                     (-3, 0, 3, 2, 0, 0), (0, 5, 2, 2, 0, 0), (0, 0, 2, 2, -90, 90)):
            matrix = grid()
            copy_block_clipped(matrix, *args)
            self.assertEqual(matrix, grid())

    def test_keep_all_long_walks(self):
        matrix = [[7, 7, 1, 2, 7, 3, 4]]
        move_block_keep_all(matrix, 0, 0, 1, 5, 0, 2)
        self.assertEqual(matrix, [[4, 3, 7, 7, 1, 2, 7]])
        matrix = [[1], [2], [3], [4]]
        move_block_keep_all(matrix, 1, 0, 3, 1, 0, 0)
        self.assertEqual(matrix, [[2], [3], [4], [1]])

    def test_bad_blocks_raise_and_change_nothing(self):
        sizes = [(0, 0, -1, 1, 0, 0), (0, 0, 1, -1, 0, 0), (0, 0, 1.0, 1, 0, 0),
                 (0, 0, 1, 1, True, 0), ("0", 0, 1, 1, 0, 0)]
        places = [(-1, 0, 1, 1, 0, 0), (0, -1, 1, 1, 0, 0), (3, 0, 2, 1, 0, 0),
                  (0, 4, 1, 2, 0, 0), (0, 0, 1, 1, -1, 0), (0, 0, 1, 1, 0, -1),
                  (0, 0, 2, 1, 3, 0), (0, 0, 1, 2, 0, 4), (0, 0, 0, 0, 5, 0)]
        for func in MATRIX_FUNCS:
            cases = sizes if func is copy_block_clipped else sizes + places
            for args in cases:
                with self.subTest(func=func.__name__, args=args):
                    matrix = grid()
                    with self.assertRaises(ValueError):
                        func(matrix, *args)
                    self.assertEqual(matrix, grid())
        for args in sizes + places:
            cells = sum(grid(), [])
            with self.subTest(args=args), self.assertRaises(ValueError):
                copy_block_flat(cells, 5, *args)
            self.assertEqual(cells, sum(grid(), []))
        for args in ((-1, 1, 0), (0, -1, 0), (0, 2, 3), (3, 2, 0), (0, 1, -1), (0, 1.0, 0)):
            values = [1, 2, 3, 4]
            with self.subTest(args=args), self.assertRaises(ValueError):
                copy_range(values, *args)
            self.assertEqual(values, [1, 2, 3, 4])

    def test_bad_shapes(self):
        for func in MATRIX_FUNCS:
            matrix = [[1, 2], [3]]
            with self.assertRaises(ValueError):
                func(matrix, 0, 0, 1, 1, 1, 0)
            self.assertEqual(matrix, [[1, 2], [3]])
        for cols in (0, -1, 3, 2.0, True):
            with self.subTest(cols=cols), self.assertRaises(ValueError):
                copy_block_flat([1, 2, 3, 4], cols, 0, 0, 1, 1, 0, 0)

    def test_rows_stay_the_same_objects(self):
        for func in MATRIX_FUNCS:
            matrix = grid()
            before = list(matrix)
            func(matrix, 0, 0, 3, 3, 1, 1)
            self.assertTrue(all(a is b for a, b in zip(matrix, before)))

    def test_no_buffer_for_the_block_or_for_one_row(self):
        for height, width in ((120, 120), (1, 20000)):
            for func in MATRIX_FUNCS:
                matrix = [[0] * (width + 1) for _ in range(height + 1)]
                tracemalloc.start()
                func(matrix, 0, 0, height, width, 1, 1)
                peak = tracemalloc.get_traced_memory()[1]
                tracemalloc.stop()
                # One pointer per cell of the block needs more than 110 KB.
                self.assertLess(peak, 16 * 1024, (func.__name__, height, width))


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(74)
        for _ in range(4000):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            values = [[r * cols + c for c in range(cols)] for r in range(rows)]
            h, w = rng.randint(0, rows), rng.randint(0, cols)
            args = (rng.randint(0, rows - h), rng.randint(0, cols - w), h, w,
                    rng.randint(0, rows - h), rng.randint(0, cols - w))
            want = brute(values, *args)

            matrix = [row[:] for row in values]
            copy_block(matrix, *args)
            self.assertEqual(matrix, want, args)

            cells = sum(values, [])
            copy_block_flat(cells, cols, *args)
            self.assertEqual(cells, sum(want, []), args)

            matrix = [row[:] for row in values]
            move_block(matrix, *args, fill=-1)
            self.assertEqual(matrix, brute(values, *args, clear=True, fill=-1), args)

            matrix = [row[:] for row in values]
            move_block_keep_all(matrix, *args)
            self.assertEqual(matrix, brute_keep_all(values, *args), args)
            self.assertEqual(sorted(sum(matrix, [])), sorted(sum(values, [])))

            far = tuple(rng.randint(-8, 8) for _ in range(2)) + (rng.randint(0, 9), rng.randint(0, 9))
            far += tuple(rng.randint(-8, 8) for _ in range(2))
            matrix = [row[:] for row in values]
            copy_block_clipped(matrix, *far)
            self.assertEqual(matrix, brute(values, *far), far)

            line = values[0][:]
            start, target = args[1], args[5]
            copy_range(line, start, w, target)
            expected = values[0][:]
            expected[target:target + w] = values[0][start:start + w]
            self.assertEqual(line, expected)


class AdversarialTests(unittest.TestCase):
    def test_cells_keep_their_objects(self):
        # A cell may hold any object, and the copy must move the object itself.
        first, second, third = [1], {"a": 2}, None
        matrix = [[first, second, third]]
        copy_block(matrix, 0, 0, 1, 2, 0, 1)
        self.assertTrue(matrix[0][0] is first and matrix[0][1] is first and matrix[0][2] is second)
        matrix = [[first, second, third]]
        move_block(matrix, 0, 1, 1, 2, 0, 0, fill=third)
        self.assertTrue(matrix[0][0] is second and matrix[0][1] is None and matrix[0][2] is None)

    def test_almost_full_block_in_every_corner(self):
        size = 9
        values = [[size * r + c for c in range(size)] for r in range(size)]
        corners = [(r, c) for r in (0, 1) for c in (0, 1)]
        for r0, c0 in corners:
            for dr, dc in corners:
                args = (r0, c0, size - 1, size - 1, dr, dc)
                with self.subTest(args=args):
                    matrix = [row[:] for row in values]
                    copy_block(matrix, *args)
                    self.assertEqual(matrix, brute(values, *args))
                    matrix = [row[:] for row in values]
                    move_block_keep_all(matrix, *args)
                    self.assertEqual(matrix, brute_keep_all(values, *args))


if __name__ == "__main__":
    unittest.main()

import random
import tracemalloc
import unittest

from solution import (copy_block, move_block, move_block_clipped,
                      move_block_keep_all)


def grid():
    return [[1, 2, 3, 4, 5],
            [6, 7, 8, 9, 10],
            [11, 12, 13, 14, 15],
            [16, 17, 18, 19, 20]]


def brute(matrix, top, left, h, w, nt, nl, fill=0, clear=True):
    """Lift the block into a dictionary, clear it, then put it down."""
    out = [row[:] for row in matrix]
    lifted = {(r, c): matrix[r][c]
              for r in range(top, top + h) for c in range(left, left + w)}
    if clear:
        for r, c in lifted:
            out[r][c] = fill
    for (r, c), value in lifted.items():
        i, j = r + nt - top, c + nl - left
        if 0 <= i < len(out) and 0 <= j < len(out[0]):
            out[i][j] = value
    return out


def brute_keep_all(matrix, top, left, h, w, nt, nl):
    out = brute(matrix, top, left, h, w, nt, nl)
    old = {(r, c) for r in range(top, top + h) for c in range(left, left + w)}
    new = {(r + nt - top, c + nl - left) for r, c in old}
    for r, c in old - new:
        i, j = r, c
        while (i, j) in old:
            i, j = i + nt - top, j + nl - left
        out[r][c] = matrix[i][j]
    return out


class Examples(unittest.TestCase):
    def check(self, func, args, want):
        m = grid()
        self.assertIsNone(func(m, *args))
        self.assertEqual(m, want)

    def test_overlap_down_right(self):
        self.check(move_block, (0, 0, 2, 3, 1, 1),
                   [[0, 0, 0, 4, 5], [0, 1, 2, 3, 10],
                    [11, 6, 7, 8, 15], [16, 17, 18, 19, 20]])

    def test_disjoint(self):
        self.check(move_block, (0, 0, 2, 2, 2, 3),
                   [[0, 0, 3, 4, 5], [0, 0, 8, 9, 10],
                    [11, 12, 13, 1, 2], [16, 17, 18, 6, 7]])

    def test_same_row_left_with_fill(self):
        self.check(move_block, (1, 1, 1, 4, 1, 0, -1),
                   [[1, 2, 3, 4, 5], [7, 8, 9, 10, -1],
                    [11, 12, 13, 14, 15], [16, 17, 18, 19, 20]])

    def test_copy(self):
        self.check(copy_block, (0, 0, 2, 3, 1, 1),
                   [[1, 2, 3, 4, 5], [6, 1, 2, 3, 10],
                    [11, 6, 7, 8, 15], [16, 17, 18, 19, 20]])

    def test_clipped(self):
        self.check(move_block_clipped, (0, 0, 2, 3, -1, 3),
                   [[0, 0, 0, 6, 7], [0, 0, 0, 9, 10],
                    [11, 12, 13, 14, 15], [16, 17, 18, 19, 20]])

    def test_keep_all(self):
        self.check(move_block_keep_all, (0, 0, 1, 3, 0, 1),
                   [[4, 1, 2, 3, 5], [6, 7, 8, 9, 10],
                    [11, 12, 13, 14, 15], [16, 17, 18, 19, 20]])


class Edges(unittest.TestCase):
    def test_all_eight_directions_overlap(self):
        for nt in range(3):
            for nl in range(4):
                m = grid()
                move_block(m, 1, 1, 2, 2, nt, nl)
                self.assertEqual(m, brute(grid(), 1, 1, 2, 2, nt, nl))

    def test_same_position_changes_nothing(self):
        for func in (move_block, copy_block, move_block_clipped,
                     move_block_keep_all):
            m = grid()
            func(m, 1, 1, 2, 3, 1, 1)
            self.assertEqual(m, grid())

    def test_whole_matrix_can_only_stay(self):
        m = grid()
        move_block(m, 0, 0, 4, 5, 0, 0)
        self.assertEqual(m, grid())
        with self.assertRaises(ValueError):
            move_block(m, 0, 0, 4, 5, 0, 1)

    def test_one_cell_steps_on_a_nearly_full_block(self):
        # Only one row or one column is free, so almost every cell is read and written.
        for dr, dc in ((0, 1), (1, 0), (1, 1)):
            for back in (False, True):
                h, w = 4 - dr, 5 - dc
                old, new = ((dr, dc), (0, 0)) if back else ((0, 0), (dr, dc))
                m = grid()
                move_block(m, *old, h, w, *new, fill=-1)
                self.assertEqual(m, brute(grid(), *old, h, w, *new, fill=-1))

    def test_keep_all_long_chains_with_duplicates(self):
        m = [[7, 7, 1, 2, 7, 3, 4]]
        move_block_keep_all(m, 0, 0, 1, 5, 0, 2)
        self.assertEqual(m, [[4, 3, 7, 7, 1, 2, 7]])
        m = [[1], [2], [3], [4]]
        move_block_keep_all(m, 1, 0, 3, 1, 0, 0)
        self.assertEqual(m, [[2], [3], [4], [1]])

    def test_touching_blocks_do_not_overlap(self):
        m = [[1, 2, 3, 4]]
        move_block(m, 0, 0, 1, 2, 0, 2)
        self.assertEqual(m, [[0, 0, 1, 2]])

    def test_zero_size_is_a_no_op(self):
        for func in (move_block, copy_block, move_block_clipped,
                     move_block_keep_all):
            m = grid()
            func(m, 4, 5, 0, 0, 0, 0)
            func(m, 0, 0, 0, 3, 2, 1)
            func(m, 0, 0, 3, 0, 1, 5)
            self.assertEqual(m, grid())
            empty = []
            func(empty, 0, 0, 0, 0, 0, 0)
            self.assertEqual(empty, [])

    def test_bad_input_raises_and_leaves_the_matrix(self):
        bad = [(-1, 0, 1, 1, 0, 0), (0, -1, 1, 1, 0, 0),
               (3, 0, 2, 1, 0, 0), (0, 4, 1, 2, 0, 0),
               (0, 0, -1, 1, 0, 0), (0, 0, 1, -1, 0, 0)]
        bad_target = [(0, 0, 1, 1, -1, 0), (0, 0, 1, 1, 0, -1),
                      (0, 0, 2, 1, 3, 0), (0, 0, 1, 2, 0, 4)]
        for func in (move_block, copy_block, move_block_clipped,
                     move_block_keep_all):
            cases = bad if func is move_block_clipped else bad + bad_target
            for args in cases:
                m = grid()
                with self.assertRaises(ValueError):
                    func(m, *args)
                self.assertEqual(m, grid())

    def test_ragged_rows_raise(self):
        for func in (move_block, copy_block, move_block_clipped,
                     move_block_keep_all):
            m = [[1, 2], [3]]
            with self.assertRaises(ValueError):
                func(m, 0, 0, 1, 1, 1, 0)
            self.assertEqual(m, [[1, 2], [3]])

    def test_clipped_fully_outside(self):
        for target in ((-2, 0), (4, 0), (0, -2), (0, 5), (-90, 90)):
            m = grid()
            move_block_clipped(m, 0, 0, 2, 2, *target)
            self.assertEqual(m, [[0, 0, 3, 4, 5], [0, 0, 8, 9, 10],
                                 [11, 12, 13, 14, 15], [16, 17, 18, 19, 20]])

    def test_values_may_be_any_objects(self):
        m = [["a", None, "c"]]
        move_block(m, 0, 0, 1, 2, 0, 1, fill=None)
        self.assertEqual(m, [[None, "a", None]])

    def test_row_objects_are_kept(self):
        for func in (move_block, copy_block, move_block_clipped,
                     move_block_keep_all):
            m = grid()
            before = list(m)
            func(m, 0, 0, 3, 3, 1, 1)
            self.assertTrue(all(a is b for a, b in zip(m, before)))

    def test_extra_memory_does_not_grow_with_the_area(self):
        n = 200
        for func in (move_block, copy_block, move_block_clipped,
                     move_block_keep_all):
            m = [[0] * n for _ in range(n)]
            tracemalloc.start()
            func(m, 0, 0, n - 1, n - 1, 1, 1)
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            # One pointer per cell of the block would need over 300 KB.
            self.assertLess(peak, 64 * 1024)


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(52)
        for _ in range(6000):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            values = [[r * cols + c + 1 for c in range(cols)]
                      for r in range(rows)]
            h, w = rng.randint(0, rows), rng.randint(0, cols)
            top, left = rng.randint(0, rows - h), rng.randint(0, cols - w)
            nt, nl = rng.randint(0, rows - h), rng.randint(0, cols - w)
            args = (top, left, h, w, nt, nl)

            m = [row[:] for row in values]
            move_block(m, *args, fill=-1)
            self.assertEqual(m, brute(values, *args, fill=-1), args)

            m = [row[:] for row in values]
            copy_block(m, *args)
            self.assertEqual(m, brute(values, *args, clear=False), args)

            m = [row[:] for row in values]
            move_block_keep_all(m, *args)
            self.assertEqual(m, brute_keep_all(values, *args), args)
            self.assertEqual(sorted(sum(m, [])), sorted(sum(values, [])))

            far = (top, left, h, w, rng.randint(-8, 8), rng.randint(-8, 8))
            m = [row[:] for row in values]
            move_block_clipped(m, *far, fill=-1)
            self.assertEqual(m, brute(values, *far, fill=-1), far)


if __name__ == "__main__":
    unittest.main()

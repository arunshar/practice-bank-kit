"""Tests for w028. Run: practicebank test w028 --target solution"""
import random
import unittest

import numpy as np

from solution import (Matrix, Tensor, distributed_column_means, exact_cast, scaled_matrix,
                      split_rows)


def loop_row_sums(rows):
    out = []
    for row in rows:
        total = 0
        for value in row:
            total += value
        out.append(total)
    return out


def loop_centered(rows):
    return [[value - total / len(row) for value in row]
            for row, total in zip(rows, loop_row_sums(rows))]


def loop_column_means(rows):
    out = []
    for j in range(len(rows[0])):
        total = 0
        for row in rows:
            total += row[j]
        out.append(total / len(rows))
    return out


class SmokeTest(unittest.TestCase):
    """These checks pass even on the broken framework."""

    def test_square_whole_number_inputs(self):
        self.assertEqual(Matrix.zeros(2, 2).to_lists(), [[0, 0], [0, 0]])
        self.assertEqual(Matrix.from_ndarray(np.array([[1, 2], [3, 4]])).to_lists(), [[1, 2], [3, 4]])
        self.assertEqual(Tensor([[1, 2], [2, 1]]).row_sums().tolist(), [3, 3])
        self.assertEqual(Tensor([[1, 3], [3, 1]]).center_rows().values.tolist(), [[-1, 1], [1, -1]])
        m = Matrix([[1, 2], [3, 4], [5, 6], [7, 8]])
        self.assertEqual([b.to_lists() for b in split_rows(m, 2)], [[[1, 2], [3, 4]], [[5, 6], [7, 8]]])
        self.assertEqual(distributed_column_means(m, 2).tolist(), [4, 5])


class MatrixTest(unittest.TestCase):
    def test_example_1_one_write_changes_one_cell(self):
        m = Matrix.zeros(3, 2)
        m[0, 1] = 5
        self.assertEqual(m.to_lists(), [[0, 5], [0, 0], [0, 0]])
        self.assertEqual(m[0, 1], 5)

    def test_zeros_shape_and_type(self):
        m = Matrix.zeros(2, 3)
        self.assertEqual(m.shape, (2, 3))
        self.assertEqual(m.to_ndarray().dtype, np.float64)

    def test_example_2_matrix_and_caller_lists_are_separate(self):
        rows = [[1, 2], [3, 4]]
        m = Matrix(rows)
        rows[0][0] = 9
        self.assertEqual(m.to_lists(), [[1, 2], [3, 4]])
        m[1, 1] = 7
        self.assertEqual(rows, [[9, 2], [3, 4]])

    def test_repeated_row_object_is_copied(self):
        row = [1, 2]
        m = Matrix([row, row])
        m[0, 0] = 5
        self.assertEqual(m.to_lists(), [[5, 2], [1, 2]])

    def test_outputs_are_separate(self):
        m = Matrix([[1, 2]])
        m.to_lists()[0][0] = 9
        m.to_ndarray()[0, 0] = 9
        self.assertEqual(m.to_lists(), [[1, 2]])

    def test_example_3_fractions_survive(self):
        a = np.array([[0.5, -1.75, 2.0]])
        self.assertEqual(Matrix.from_ndarray(a).to_lists(), [[0.5, -1.75, 2.0]])

    def test_example_4_large_values_survive(self):
        for a in (np.array([[3_000_000_000, -7]], dtype=np.int64),
                  np.array([[2**53 + 1, -2**63]], dtype=np.int64),
                  np.array([[2**63 + 1]], dtype=np.uint64),
                  np.array([[1e300, 1e-300]])):
            self.assertEqual(Matrix.from_ndarray(a).to_lists(), a.tolist())

    def test_round_trip_types(self):
        whole = Matrix.from_ndarray(np.array([[1, 2**53 + 1]])).to_ndarray()
        self.assertEqual((whole.dtype, whole.tolist()), (np.dtype(np.int64), [[1, 2**53 + 1]]))
        mixed = Matrix([[1, 0.5]]).to_ndarray()
        self.assertEqual((mixed.dtype, mixed.tolist()), (np.dtype(np.float64), [[1.0, 0.5]]))

    def test_special_floats_survive(self):
        cells = Matrix.from_ndarray(np.array([[np.nan, np.inf, -np.inf]])).to_lists()[0]
        self.assertNotEqual(cells[0], cells[0])
        self.assertEqual(cells[1:], [float("inf"), float("-inf")])

    def test_bad_positions(self):
        m = Matrix.zeros(2, 3)
        for position in ((-1, 0), (0, -1), (2, 0), (0, 3)):
            with self.subTest(position=position):
                with self.assertRaises(ValueError):
                    m[position]
                with self.assertRaises(ValueError):
                    m[position] = 1
        m[1, 2] = 4
        self.assertEqual(m[1, 2], 4)

    def test_bad_shapes_and_types(self):
        for rows in ([], [[]], [[1, 2], [3]]):
            with self.assertRaises(ValueError):
                Matrix(rows)
        for shape in ((0, 2), (2, 0), (-1, 2), (2, -1)):
            with self.assertRaises(ValueError):
                Matrix.zeros(*shape)
        for a in (np.zeros(3), np.zeros((1, 2, 3)), np.zeros((0, 3)), np.zeros((3, 0)),
                  np.array([["a"]]), np.array([[True]]), np.array([[1j]])):
            with self.assertRaises(ValueError):
                Matrix.from_ndarray(a)

    def test_value_that_does_not_fit(self):
        with self.assertRaises(ValueError):
            Matrix([[2**63]]).to_ndarray()


class TensorTest(unittest.TestCase):
    def test_example_5_row_sums(self):
        self.assertEqual(Tensor([[1, 2, 3], [4, 5, 6]]).row_sums().tolist(), [6, 15])

    def test_square_input_that_is_not_symmetric(self):
        self.assertEqual(Tensor([[1, 2], [3, 4]]).row_sums().tolist(), [3, 7])
        self.assertEqual(Tensor([[1, 3], [10, 20]]).center_rows().values.tolist(), [[-1, 1], [-5, 5]])

    def test_example_6_center_rows(self):
        t = Tensor([[1, 2, 3], [10, 20, 30]])
        self.assertEqual(t.center_rows().values.tolist(), [[-1, 0, 1], [-10, 0, 10]])
        self.assertEqual(t.values.tolist(), [[1, 2, 3], [10, 20, 30]])

    def test_one_row_and_one_column(self):
        self.assertEqual(Tensor([[1, 2, 3]]).row_sums().tolist(), [6])
        self.assertEqual(Tensor([[1], [2]]).row_sums().tolist(), [1, 2])
        self.assertEqual(Tensor([[1], [2]]).center_rows().values.tolist(), [[0], [0]])

    def test_conversions_keep_values(self):
        self.assertEqual(Tensor([[0.5, 1.5]]).to_matrix().to_lists(), [[0.5, 1.5]])
        self.assertEqual(Tensor.from_matrix(Matrix([[0.5], [3]])).values.tolist(), [[0.5], [3.0]])

    def test_tensor_owns_its_values(self):
        a = np.array([[1, 2]])
        t = Tensor(a)
        a[0, 0] = 9
        self.assertEqual(t.values.tolist(), [[1, 2]])

    def test_bad_input(self):
        for values in ([1, 2], [[]], [[[1]]], [["a"]]):
            with self.assertRaises(ValueError):
                Tensor(values)


class SplitTest(unittest.TestCase):
    ROWS = [[1, 10], [2, 20], [3, 30], [4, 40], [10, 100]]

    def test_example_7_no_row_is_lost(self):
        blocks = split_rows(Matrix(self.ROWS), 2)
        self.assertEqual([b.to_lists() for b in blocks], [self.ROWS[:3], self.ROWS[3:]])

    def test_block_sizes(self):
        m = Matrix([[i] for i in range(11)])
        self.assertEqual([b.shape[0] for b in split_rows(m, 4)], [3, 3, 3, 2])

    def test_example_8_means(self):
        self.assertEqual(distributed_column_means(Matrix(self.ROWS), 2).tolist(), [4, 40])

    def test_one_worker_and_one_row_each(self):
        m = Matrix(self.ROWS)
        self.assertEqual([b.to_lists() for b in split_rows(m, 1)], [self.ROWS])
        self.assertEqual([b.to_lists() for b in split_rows(m, 5)], [[row] for row in self.ROWS])
        self.assertEqual(distributed_column_means(m, 5).tolist(), [4, 40])

    def test_bad_worker_counts(self):
        for workers in (0, -1, 6):
            with self.assertRaises(ValueError):
                split_rows(Matrix(self.ROWS), workers)
            with self.assertRaises(ValueError):
                distributed_column_means(Matrix(self.ROWS), workers)

    def test_blocks_are_separate_from_the_matrix(self):
        m = Matrix([[1], [2]])
        split_rows(m, 2)[0][0, 0] = 9
        self.assertEqual(m.to_lists(), [[1], [2]])

    def test_large_whole_numbers_do_not_wrap(self):
        self.assertEqual(distributed_column_means(Matrix([[2**62]] * 3), 1).tolist(), [2.0**62])


class ExactCastTest(unittest.TestCase):
    def test_values_that_fit(self):
        for values, source, target in (([[1.0, -2.0]], np.float64, np.int32),
                                       ([[2**31 - 1, -2**31]], np.int64, np.int32),
                                       ([[2**53]], np.int64, np.float64),
                                       ([[0.5]], np.float64, np.float32)):
            result = exact_cast(np.array(values, dtype=source), target)
            self.assertEqual(result.dtype, np.dtype(target))
            self.assertEqual(result.tolist(), values)

    def test_values_that_change(self):
        for values, source, target in (([[1.5]], np.float64, np.int64),
                                       ([[1.0, 2**31]], np.float64, np.int32),
                                       ([[2**31]], np.int64, np.int32),
                                       ([[2**53 + 1]], np.int64, np.float64),
                                       ([[2**63 - 1]], np.int64, np.float64),
                                       ([[2.0**63]], np.float64, np.int64),
                                       ([[-1]], np.int64, np.uint64),
                                       ([[0.1]], np.float64, np.float32),
                                       ([[1e300]], np.float64, np.float32),
                                       ([[np.nan]], np.float64, np.int64)):
            with self.subTest(values=values, target=target), self.assertRaises(ValueError):
                exact_cast(np.array(values, dtype=source), target)

    def test_nan_and_infinity_between_float_types(self):
        result = exact_cast(np.array([np.nan, np.inf]), np.float32)
        self.assertTrue(np.isnan(result[0]) and np.isinf(result[1]))

    def test_result_is_new_and_types_are_checked(self):
        a = np.array([1, 2])
        exact_cast(a, a.dtype)[0] = 9
        self.assertEqual(a.tolist(), [1, 2])
        for array, target in ((np.array(["a"]), np.int64), (a, np.bool_), (np.array([True]), np.int64)):
            with self.assertRaises(ValueError):
                exact_cast(array, target)


class ScaledMatrixTest(unittest.TestCase):
    def test_fractions_survive_the_division(self):
        result = scaled_matrix(np.array([[250, -7, 100]]), 100)
        self.assertEqual(result.to_lists(), [[2.5, -0.07, 1.0]])

    def test_even_division_still_gives_floats(self):
        result = scaled_matrix(np.array([[4, 6]]), 2)
        self.assertEqual(result.to_ndarray().dtype, np.float64)
        self.assertEqual(result.to_lists(), [[2.0, 3.0]])

    def test_divisor_kinds_and_small_float_arrays(self):
        self.assertEqual(scaled_matrix(np.array([[7]]), -2).to_lists(), [[-3.5]])
        self.assertEqual(scaled_matrix(np.array([[1]]), np.int64(4)).to_lists(), [[0.25]])
        self.assertEqual(scaled_matrix(np.array([[1]]), 0.5).to_lists(), [[2.0]])
        small = np.array([[1.0]], dtype=np.float32)
        self.assertEqual(scaled_matrix(small, 3).to_lists(), [[1 / 3]])

    def test_divisor_too_large_for_a_float(self):
        for divisor in (10**400, -(10**400)):
            with self.assertRaises(ValueError):
                scaled_matrix(np.array([[1]]), divisor)

    def test_input_is_not_changed(self):
        a = np.array([[2.0, 4.0]])
        scaled_matrix(a, 2)
        self.assertEqual(a.tolist(), [[2.0, 4.0]])

    def test_bad_input(self):
        good = np.array([[1, 2]])
        for divisor in (0, 0.0, float("nan"), float("inf"), float("-inf"), True, "2", None, 1j):
            with self.subTest(divisor=divisor), self.assertRaises(ValueError):
                scaled_matrix(good, divisor)
        for array in (np.array([1, 2]), np.array([["a"]]), np.array([[True]]), np.zeros((0, 2))):
            with self.subTest(array=array), self.assertRaises(ValueError):
                scaled_matrix(array, 2)

    def test_against_plain_loops(self):
        rng = random.Random(2028)
        for _ in range(200):
            height, width = rng.randint(1, 5), rng.randint(1, 5)
            rows = [[rng.randint(-1000, 1000) for _ in range(width)] for _ in range(height)]
            divisor = rng.choice([-100, -3, 1, 2, 7, 100, 0.25])
            self.assertEqual(scaled_matrix(np.array(rows), divisor).to_lists(),
                             [[value / divisor for value in row] for row in rows])


class AdversarialTest(unittest.TestCase):
    def test_every_split_of_every_small_height(self):
        for height in range(1, 10):
            rows = [[i, -i * i] for i in range(height)]
            m = Matrix(rows)
            for workers in range(1, height + 1):
                with self.subTest(height=height, workers=workers):
                    blocks = [b.to_lists() for b in split_rows(m, workers)]
                    self.assertEqual([row for block in blocks for row in block], rows)
                    sizes = [len(block) for block in blocks]
                    small = height // workers
                    larger = height - small * workers
                    self.assertEqual(sizes, [small + 1] * larger + [small] * (workers - larger))
                    np.testing.assert_allclose(distributed_column_means(m, workers),
                                               loop_column_means(rows), rtol=1e-12)

    def test_views_and_other_memory_orders(self):
        base = np.arange(12).reshape(3, 4) / 4
        for view in (base.T, base[::-1, ::2], np.asfortranarray(base)):
            expected = [[view[i, j] for j in range(view.shape[1])] for i in range(view.shape[0])]
            self.assertEqual(Matrix.from_ndarray(view).to_lists(), expected)
            self.assertEqual(exact_cast(view, np.float32).tolist(), expected)
            np.testing.assert_allclose(Tensor(view).row_sums(), loop_row_sums(expected))

    def test_exact_cast_finds_one_bad_cell_and_keeps_the_shape(self):
        good = np.zeros((3, 4))
        self.assertEqual(exact_cast(good, np.int8).shape, (3, 4))
        self.assertEqual(exact_cast(np.zeros((0, 3)), np.int8).shape, (0, 3))
        for position in ((0, 0), (1, 2), (2, 3)):
            bad = good.copy()
            bad[position] = 128
            with self.subTest(position=position), self.assertRaises(ValueError):
                exact_cast(bad, np.int8)


class MixedCellTest(unittest.TestCase):
    def test_huge_whole_number_next_to_a_fraction(self):
        with self.assertRaises(ValueError):
            Matrix([[10**400, 0.5]]).to_ndarray()


class RandomTest(unittest.TestCase):
    def test_against_plain_loops(self):
        rng = random.Random(28)
        for _ in range(400):
            height, width = rng.randint(1, 7), rng.randint(1, 7)
            whole = rng.random() < 0.5
            rows = [[rng.randint(-10**10, 10**10) if whole else rng.uniform(-50, 50)
                     for _ in range(width)] for _ in range(height)]
            m = Matrix.from_ndarray(np.array(rows))
            self.assertEqual(m.to_lists(), rows)
            t = Tensor(rows)
            sums, centered = t.row_sums(), t.center_rows().values
            self.assertEqual(sums.shape, (height,))
            self.assertEqual(centered.shape, (height, width))
            np.testing.assert_allclose(sums, loop_row_sums(rows), rtol=1e-9, atol=1e-9)
            np.testing.assert_allclose(centered, loop_centered(rows), rtol=1e-9, atol=1e-4 if whole else 1e-9)
            workers = rng.randint(1, height)
            blocks = [b.to_lists() for b in split_rows(m, workers)]
            self.assertEqual([row for block in blocks for row in block], rows)
            sizes = [len(block) for block in blocks]
            self.assertEqual(len(sizes), workers)
            self.assertLessEqual(max(sizes) - min(sizes), 1)
            self.assertEqual(sizes, sorted(sizes, reverse=True))
            means = distributed_column_means(m, workers)
            self.assertEqual(means.shape, (width,))
            np.testing.assert_allclose(means, loop_column_means(rows), rtol=1e-9,
                                       atol=1e-4 if whole else 1e-9)

    def test_random_writes(self):
        rng = random.Random(82)
        for _ in range(100):
            height, width = rng.randint(1, 5), rng.randint(1, 5)
            m, expected = Matrix.zeros(height, width), {}
            for _ in range(6):
                i, j, value = rng.randrange(height), rng.randrange(width), rng.random()
                m[i, j] = value
                expected[i, j] = value
            self.assertEqual(m.to_lists(), [[expected.get((i, j), 0.0) for j in range(width)]
                                            for i in range(height)])


if __name__ == "__main__":
    unittest.main()

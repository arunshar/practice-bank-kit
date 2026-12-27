"""Tests for p026. Run with: practicebank test p026 --target solution"""

import copy
import random
import unittest

from solution import SparseMatrix, multiply, multiply_entries

A1 = [[2, 0, 0, 1], [0, 0, 0, 0], [0, 3, 0, 0]]
B1 = [[0, 5], [4, 0], [6, 7], [1, 0]]
C1 = [[1, 10], [0, 0], [12, 0]]


def brute_force(a, b):
    """Visit every (i, t, j) triple."""
    out = [[0] * len(b[0]) for _ in a]
    for i in range(len(a)):
        for t in range(len(b)):
            for j in range(len(b[0])):
                out[i][j] += a[i][t] * b[t][j]
    return out


def to_entries(dense):
    return [
        (i, j, v) for i, row in enumerate(dense) for j, v in enumerate(row) if v != 0
    ]


def shape_of(dense):
    return (len(dense), len(dense[0]))


def random_dense(rng, rows, cols, density):
    return [
        [rng.choice([-2, -1, 1, 2]) if rng.random() < density else 0 for _ in range(cols)]
        for _ in range(rows)
    ]


class CountingInt(int):
    """An integer that counts the multiplications it takes part in."""

    calls = 0

    def __mul__(self, other):
        CountingInt.calls += 1
        return int(self) * int(other)

    __rmul__ = __mul__


def counting(dense):
    return [[CountingInt(v) for v in row] for row in dense]


def useful_pairs(a, b):
    """Count the triples in which both factors are nonzero."""
    return sum(
        1
        for row in a
        for t, left in enumerate(row)
        for right in b[t]
        if left != 0 and right != 0
    )


class MultiplyTest(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(multiply(A1, B1), C1)

    def test_example_2_terms_cancel(self):
        self.assertEqual(multiply([[1, 1]], [[4, 0], [-4, 9]]), [[0, 9]])

    def test_example_3_all_zero(self):
        self.assertEqual(multiply([[0, 0]], [[1], [2]]), [[0]])

    def test_one_cell(self):
        self.assertEqual(multiply([[-3]], [[7]]), [[-21]])

    def test_row_times_column_and_column_times_row(self):
        self.assertEqual(multiply([[1, 2, 3]], [[4], [0], [6]]), [[22]])
        self.assertEqual(multiply([[1], [0], [2]], [[3, 0, 4]]), [[3, 0, 4], [0, 0, 0], [6, 0, 8]])

    def test_identity_on_both_sides(self):
        eye3 = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
        m = [[0, 2, 0], [5, 0, 0], [0, 0, -1]]
        self.assertEqual(multiply(eye3, m), m)
        self.assertEqual(multiply(m, eye3), m)

    def test_order_matters(self):
        a, b = [[0, 1], [0, 0]], [[0, 0], [1, 0]]
        self.assertEqual(multiply(a, b), [[1, 0], [0, 0]])
        self.assertEqual(multiply(b, a), [[0, 0], [0, 1]])

    def test_large_values_stay_exact(self):
        self.assertEqual(multiply([[10**20, 1]], [[10**20], [1]]), [[10**40 + 1]])

    def test_inputs_unchanged_and_rows_are_separate(self):
        a, b = copy.deepcopy(A1), copy.deepcopy(B1)
        out = multiply(a, b)
        out[1][0] = 99
        self.assertEqual((a, b), (A1, B1))
        self.assertEqual(out, [[1, 10], [99, 0], [12, 0]])

    def test_no_multiplication_by_zero(self):
        rng = random.Random(1)
        for _ in range(20):
            a, b = random_dense(rng, 8, 9, 0.2), random_dense(rng, 9, 7, 0.2)
            CountingInt.calls = 0
            out = multiply(counting(a), counting(b))
            used = CountingInt.calls
            self.assertEqual(out, brute_force(a, b))
            self.assertLessEqual(used, useful_pairs(a, b))

    def test_bad_shapes(self):
        good = [[1, 2], [3, 4]]
        for bad in ([], [[]], [[], []], [[1, 2], [3]], [[1], [2, 3]]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    multiply(bad, good)
                with self.assertRaises(ValueError):
                    multiply(good, bad)

    def test_shapes_that_do_not_fit(self):
        with self.assertRaises(ValueError):
            multiply([[1, 2]], [[1, 2]])
        with self.assertRaises(ValueError):
            multiply([[1, 2]], [[1], [2], [3]])

    def test_values_must_be_integers(self):
        for bad in (1.5, "1", None, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                multiply([[bad]], [[1]])


class MultiplyEntriesTest(unittest.TestCase):
    def test_example_1_in_any_order(self):
        a, b = to_entries(A1)[::-1], to_entries(B1)[::-1]
        self.assertEqual(
            multiply_entries((3, 4), a, (4, 2), b), [(0, 0, 1), (0, 1, 10), (2, 0, 12)]
        )

    def test_example_2_cancelled_cell_is_left_out(self):
        self.assertEqual(
            multiply_entries((1, 2), [(0, 0, 1), (0, 1, 1)], (2, 2), [(0, 0, 4), (1, 0, -4), (1, 1, 9)]),
            [(0, 1, 9)],
        )

    def test_example_4_huge_dimensions(self):
        n = 10**12
        self.assertEqual(
            multiply_entries((n, n), [(5, 10**11, 2)], (n, n), [(10**11, 7, 3)]), [(5, 7, 6)]
        )

    def test_last_row_and_column_are_valid(self):
        self.assertEqual(multiply_entries((3, 2), [(2, 1, 4)], (2, 5), [(1, 4, 5)]), [(2, 4, 20)])

    def test_no_entries(self):
        self.assertEqual(multiply_entries((2, 3), [], (3, 4), [(0, 0, 1)]), [])
        self.assertEqual(multiply_entries((2, 3), [(0, 0, 1)], (3, 4), []), [])

    def test_zero_value_entries_are_ignored(self):
        self.assertEqual(multiply_entries((1, 1), [(0, 0, 0)], (1, 1), [(0, 0, 5)]), [])

    def test_accepts_generators(self):
        out = multiply_entries((3, 4), iter(to_entries(A1)), (4, 2), iter(to_entries(B1)))
        self.assertEqual(out, to_entries(C1))

    def test_bad_entries(self):
        bad_lists = [
            [(-1, 0, 1)],
            [(0, -1, 1)],
            [(2, 0, 1)],
            [(0, 2, 1)],
            [(0, 0, 1), (0, 0, 2)],
            [(0, 0, 0), (0, 0, 2)],
            [(0, 0, 2), (0, 0, 0)],
            [(0, 5, 0)],
            [(0.0, 0, 1)],
            [(0, True, 1)],
            [(0, 0, 1.5)],
        ]
        for bad in bad_lists:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    multiply_entries((2, 2), bad, (2, 2), [])
                with self.assertRaises(ValueError):
                    multiply_entries((2, 2), [], (2, 2), bad)
                with self.assertRaises(ValueError):
                    SparseMatrix(2, 2, bad)

    def test_bad_shapes(self):
        for a_shape, b_shape in [((0, 2), (2, 2)), ((2, 2), (2, 0)), ((2, -1), (-1, 2)),
                                 ((2, 3), (2, 3)), ((True, 1), (1, 1)), ((1.0, 1), (1, 1))]:
            with self.subTest(a=a_shape, b=b_shape), self.assertRaises(ValueError):
                multiply_entries(a_shape, [], b_shape, [])


class SparseMatrixTest(unittest.TestCase):
    def test_round_trip_and_shape(self):
        for dense in (A1, B1, [[0]], [[0, 0], [0, 0], [0, 8]], [[1, 2], [3, 4]]):
            with self.subTest(dense=dense):
                m = SparseMatrix.from_dense(dense)
                self.assertEqual(m.to_dense(), dense)
                self.assertEqual(m.shape, shape_of(dense))
                self.assertEqual(m.entries(), to_entries(dense))
                self.assertEqual(m.nonzero_count(), len(to_entries(dense)))

    def test_entries_come_back_sorted_without_zeros(self):
        m = SparseMatrix(3, 3, [(2, 1, 5), (0, 2, 7), (0, 0, 0), (0, 1, 6)])
        self.assertEqual(m.entries(), [(0, 1, 6), (0, 2, 7), (2, 1, 5)])
        self.assertEqual(m.nonzero_count(), 3)

    def test_get_every_cell(self):
        for dense in (A1, B1, C1):
            m = SparseMatrix.from_dense(dense)
            for i, row in enumerate(dense):
                for j, value in enumerate(row):
                    self.assertEqual(m.get(i, j), value)

    def test_get_outside(self):
        m = SparseMatrix.from_dense(A1)
        for cell in ((-1, 0), (0, -1), (3, 0), (0, 4), (True, 0), (0, 1.0)):
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                m.get(*cell)

    def test_product(self):
        out = SparseMatrix.from_dense(A1).multiply(SparseMatrix.from_dense(B1))
        self.assertEqual(out.to_dense(), C1)
        self.assertEqual(out.shape, (3, 2))

    def test_cancelled_cell_is_not_stored(self):
        out = SparseMatrix.from_dense([[1, 1]]).multiply(SparseMatrix.from_dense([[4, 0], [-4, 9]]))
        self.assertEqual(out.entries(), [(0, 1, 9)])
        self.assertEqual(out.nonzero_count(), 1)

    def test_product_can_be_multiplied_again(self):
        a, b = SparseMatrix.from_dense(A1), SparseMatrix.from_dense(B1)
        c = SparseMatrix.from_dense([[0, 1], [2, 0]])
        left, right = a.multiply(b).multiply(c), a.multiply(b.multiply(c))
        self.assertEqual(left.entries(), right.entries())
        self.assertEqual(left.to_dense(), brute_force(C1, [[0, 1], [2, 0]]))

    def test_bad_dimensions(self):
        for rows, cols in ((0, 1), (1, 0), (-1, 2), (True, 1), (1.0, 1)):
            with self.subTest(rows=rows, cols=cols), self.assertRaises(ValueError):
                SparseMatrix(rows, cols, [])
        for bad in ([], [[]], [[1], [1, 2]], [[1.5]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                SparseMatrix.from_dense(bad)
        with self.assertRaises(ValueError):
            SparseMatrix(2, 3, []).multiply(SparseMatrix(2, 3, []))


class RandomTest(unittest.TestCase):
    def test_all_forms_match_brute_force(self):
        rng = random.Random(26)
        for _ in range(600):
            m, k, n = (rng.randint(1, 7) for _ in range(3))
            density = rng.choice([0.0, 0.1, 0.3, 0.7, 1.0])
            a, b = random_dense(rng, m, k, density), random_dense(rng, k, n, density)
            expected = brute_force(a, b)
            self.assertEqual(multiply(a, b), expected)
            ea, eb = to_entries(a), to_entries(b)
            rng.shuffle(ea)
            rng.shuffle(eb)
            self.assertEqual(multiply_entries((m, k), ea, (k, n), eb), to_entries(expected))
            product = SparseMatrix(m, k, ea).multiply(SparseMatrix(k, n, eb))
            self.assertEqual(product.to_dense(), expected)
            self.assertEqual(product.entries(), to_entries(expected))


class AdversarialTest(unittest.TestCase):
    def test_every_form_forms_only_the_useful_products(self):
        rng = random.Random(260)
        for _ in range(20):
            a, b = random_dense(rng, 6, 7, 0.4), random_dense(rng, 7, 5, 0.4)
            ca, cb = counting(a), counting(b)
            calls = {
                "dense": lambda: multiply(ca, cb),
                "entries": lambda: multiply_entries((6, 7), to_entries(ca), (7, 5), to_entries(cb)),
                "type": lambda: SparseMatrix.from_dense(ca).multiply(SparseMatrix.from_dense(cb)),
            }
            for form, call in calls.items():
                with self.subTest(form=form):
                    CountingInt.calls = 0
                    call()
                    self.assertEqual(CountingInt.calls, useful_pairs(a, b))

    def test_large_negative_values_stay_exact(self):
        big = 10**30
        self.assertEqual(multiply([[-big, 1]], [[big], [1]]), [[1 - big * big]])
        self.assertEqual(
            multiply_entries((1, 2), [(0, 0, -big), (0, 1, 1)], (2, 1), [(0, 0, big), (1, 0, 1)]),
            [(0, 0, 1 - big * big)],
        )

    def test_entries_and_shapes_of_the_wrong_length(self):
        for bad in ([(0, 0)], [(0, 0, 1, 1)]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                multiply_entries((1, 1), bad, (1, 1), [])
        with self.assertRaises(ValueError):
            multiply_entries((1, 1, 1), [], (1, 1), [])

    def test_total_that_passes_through_zero_is_kept(self):
        # The running total of the only cell is 2, then 0, then 5.
        a, b = [[1, 1, 1]], [[2], [-2], [5]]
        self.assertEqual(multiply(a, b), [[5]])
        self.assertEqual(multiply_entries((1, 3), to_entries(a), (3, 1), to_entries(b)), [(0, 0, 5)])
        out = SparseMatrix.from_dense(a).multiply(SparseMatrix.from_dense(b))
        self.assertEqual(out.entries(), [(0, 0, 5)])

    def test_get_does_not_read_the_next_row(self):
        # Row 1 is empty, and row 2 starts with the column that is asked for.
        m = SparseMatrix(3, 3, [(0, 0, 4), (2, 1, 9)])
        self.assertEqual([m.get(0, 1), m.get(1, 1), m.get(2, 1)], [0, 0, 9])

    def test_square_of_one_object(self):
        m = SparseMatrix.from_dense([[0, 1], [-1, 0]])
        self.assertEqual(m.multiply(m).to_dense(), [[-1, 0], [0, -1]])
        self.assertEqual(m.to_dense(), [[0, 1], [-1, 0]])


if __name__ == "__main__":
    unittest.main()

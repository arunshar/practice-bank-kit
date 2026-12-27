"""Tests for i020. Run with: practicebank test i020 --target solution"""

import contextlib
import io
import random
import unittest

from solution import SparseMatrix, add_triples, multiply_triples

A = [[0, 3, 0], [4, 7, 0], [0, 0, 0]]
A_TRIPLES = [(0, 1, 3), (1, 0, 4), (1, 1, 7)]
B = [[0, -3, 0], [0, 1, 0], [2, 0, 0]]
C = [[7, 0], [-4, 1], [0, 0]]


def dense_add(a, b):
    return [[x + y for x, y in zip(r, s)] for r, s in zip(a, b)]


def dense_multiply(a, b):
    """Visit every (i, j, k) triple."""
    return [
        [sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
        for i in range(len(a))
    ]


def to_triples(grid):
    return [(i, j, v) for i, row in enumerate(grid) for j, v in enumerate(row) if v != 0]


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


class StoreAndPrintTest(unittest.TestCase):
    def test_example_1_both_ways(self):
        self.assertEqual(SparseMatrix.from_dense(A).triples(), A_TRIPLES)
        self.assertEqual(SparseMatrix(3, 3, A_TRIPLES).to_dense(), A)

    def test_example_2_print(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            print(SparseMatrix(3, 3, A_TRIPLES))
        self.assertEqual(out.getvalue(), "0 3 0\n4 7 0\n0 0 0\n")

    def test_print_wide_values_and_non_square(self):
        self.assertEqual(str(SparseMatrix(2, 3, [(1, 2, -10)])), "0 0 0\n0 0 -10")
        self.assertEqual(str(SparseMatrix(1, 1, [])), "0")

    def test_any_input_order_gives_sorted_output(self):
        self.assertEqual(SparseMatrix(3, 3, A_TRIPLES[::-1]).triples(), A_TRIPLES)

    def test_triples_may_be_an_iterator(self):
        self.assertEqual(SparseMatrix(3, 3, iter(A_TRIPLES)).triples(), A_TRIPLES)

    def test_shape_and_get(self):
        m = SparseMatrix(2, 3, [(1, 2, 5)])
        self.assertEqual(m.shape, (2, 3))
        self.assertEqual((m.get(1, 2), m.get(0, 0), m.get(1, 0)), (5, 0, 0))

    def test_get_rejects_cells_outside_the_shape(self):
        m = SparseMatrix(2, 3, [(1, 2, 5)])
        for row, col in ((-1, 0), (0, -1), (2, 0), (0, 3), (True, 0), (0, 1.0)):
            with self.subTest(row=row, col=col), self.assertRaises(ValueError):
                m.get(row, col)

    def test_zero_values_and_empty_matrix(self):
        self.assertEqual(SparseMatrix(2, 2, [(0, 0, 0), (1, 1, 4)]).triples(), [(1, 1, 4)])
        self.assertEqual(SparseMatrix(2, 2, []).triples(), [])
        self.assertEqual(SparseMatrix(2, 2, []).to_dense(), [[0, 0], [0, 0]])

    def test_dense_rows_are_separate_copies(self):
        m = SparseMatrix(2, 2, [])
        grid = m.to_dense()
        grid[0][0] = 9
        self.assertEqual(grid, [[9, 0], [0, 0]])
        self.assertEqual(m.triples(), [])

    def test_bad_triples(self):
        bad_lists = [
            [(-1, 0, 1)], [(0, -1, 1)], [(2, 0, 1)], [(0, 3, 1)],  # outside 2 x 3
            [(2, 0, 0)], [(-1, 0, 0)],  # outside, even with value zero
            [(0.0, 0, 1)], [(0, "1", 1)], [(True, 0, 1)],
            [(0, 0, 1.5)], [(0, 0, None)], [(0, 0, True)], [(0, 0, "3")],
            [(0, 0, 1), (0, 0, 2)], [(0, 0, 0), (0, 0, 2)], [(0, 0, 2), (0, 0, 0)],
            [(0, 0)], [(0, 0, 1, 1)], [5],
        ]
        for bad in bad_lists:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                SparseMatrix(2, 3, bad)

    def test_bad_dimensions(self):
        for rows, cols in ((0, 1), (1, 0), (-1, 2), (2, 1.0), (True, 1), (None, 1)):
            with self.subTest(rows=rows, cols=cols), self.assertRaises(ValueError):
                SparseMatrix(rows, cols, [])

    def test_bad_grids(self):
        for bad in ([], [[]], [[], []], [[1, 2], [3]], [[1], [2, 3]],
                    [[None]], [[False]], [[0.0]], [[""]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                SparseMatrix.from_dense(bad)


class AddTest(unittest.TestCase):
    def test_example_3(self):
        total = SparseMatrix.from_dense(A).add(SparseMatrix.from_dense(B))
        self.assertIsInstance(total, SparseMatrix)
        self.assertEqual(total.triples(), [(1, 0, 4), (1, 1, 8), (2, 0, 2)])

    def test_cancelled_cell_reads_as_zero_and_can_be_reused(self):
        a = SparseMatrix(1, 2, [(0, 0, 5)])
        total = a.add(SparseMatrix(1, 2, [(0, 0, -5)]))
        self.assertEqual((total.triples(), total.get(0, 0), total.shape), ([], 0, (1, 2)))
        self.assertEqual(total.add(a).triples(), [(0, 0, 5)])

    def test_add_to_itself_leaves_operands_unchanged(self):
        a = SparseMatrix(3, 3, A_TRIPLES)
        self.assertEqual(a.add(a).triples(), [(0, 1, 6), (1, 0, 8), (1, 1, 14)])
        b = SparseMatrix.from_dense(B)
        a.add(b)
        self.assertEqual((a.to_dense(), b.to_dense()), (A, B))

    def test_shapes_must_be_equal(self):
        a = SparseMatrix(2, 3, [])
        for shape in ((3, 2), (2, 4), (1, 3)):
            with self.subTest(shape=shape), self.assertRaises(ValueError):
                a.add(SparseMatrix(*shape, []))

    def test_other_type(self):
        with self.assertRaises(TypeError):
            SparseMatrix(3, 3, []).add(A)


class MultiplyTest(unittest.TestCase):
    def test_example_3(self):
        product = SparseMatrix.from_dense(A).multiply(SparseMatrix.from_dense(B))
        self.assertIsInstance(product, SparseMatrix)
        self.assertEqual(product.triples(), [(0, 1, 3), (1, 1, -5)])

    def test_example_4_shape_and_cancelled_cell(self):
        product = SparseMatrix.from_dense(A).multiply(SparseMatrix.from_dense(C))
        self.assertEqual(product.shape, (3, 2))
        self.assertEqual(product.triples(), [(0, 0, -12), (0, 1, 3), (1, 1, 7)])
        self.assertEqual(product.to_dense(), [[-12, 3], [0, 7], [0, 0]])

    def test_total_that_passes_through_zero(self):
        a = SparseMatrix(1, 3, [(0, 0, 1), (0, 1, 1), (0, 2, 1)])
        b = SparseMatrix(3, 1, [(0, 0, 2), (1, 0, -2), (2, 0, 5)])
        self.assertEqual(a.multiply(b).triples(), [(0, 0, 5)])

    def test_order_matters(self):
        a, b = SparseMatrix(2, 2, [(0, 1, 1)]), SparseMatrix(2, 2, [(1, 0, 1)])
        self.assertEqual(a.multiply(b).triples(), [(0, 0, 1)])
        self.assertEqual(b.multiply(a).triples(), [(1, 1, 1)])

    def test_operands_unchanged(self):
        a, b = SparseMatrix.from_dense(A), SparseMatrix.from_dense(B)
        a.multiply(b)
        self.assertEqual((a.to_dense(), b.to_dense()), (A, B))
        self.assertEqual(a.multiply(a).to_dense(), dense_multiply(A, A))

    def test_large_values_stay_exact(self):
        a = SparseMatrix(1, 2, [(0, 0, 10**20), (0, 1, 1)])
        b = SparseMatrix(2, 1, [(0, 0, 10**20), (1, 0, 1)])
        self.assertEqual(a.multiply(b).triples(), [(0, 0, 10**40 + 1)])

    def test_inner_sizes_must_match(self):
        a = SparseMatrix(2, 3, [])
        for shape in ((2, 3), (2, 2), (4, 1)):
            with self.subTest(shape=shape), self.assertRaises(ValueError):
                a.multiply(SparseMatrix(*shape, []))

    def test_other_type(self):
        with self.assertRaises(TypeError):
            SparseMatrix(3, 3, []).multiply(A)


class CostTest(unittest.TestCase):
    def test_example_5_huge_shape(self):
        n = 10**12
        a = SparseMatrix(n, n, [(5, 10**11, 2)])
        b = SparseMatrix(n, n, [(10**11, 7, 3)])
        self.assertEqual(a.multiply(b).triples(), [(5, 7, 6)])
        self.assertEqual(a.add(b).triples(), [(5, 10**11, 2), (10**11, 7, 3)])
        self.assertEqual(a.get(n - 1, n - 1), 0)

    def test_no_wasted_multiplication(self):
        rng = random.Random(1)
        for _ in range(20):
            a, b = random_dense(rng, 8, 9, 0.2), random_dense(rng, 9, 7, 0.2)
            useful = sum(
                1 for _, k, _ in to_triples(a) for value in b[k] if value != 0
            )
            left = SparseMatrix(8, 9, [(i, j, CountingInt(v)) for i, j, v in to_triples(a)])
            right = SparseMatrix(9, 7, [(i, j, CountingInt(v)) for i, j, v in to_triples(b)])
            CountingInt.calls = 0
            product = left.multiply(right)
            self.assertLessEqual(CountingInt.calls, useful)
            self.assertEqual(product.to_dense(), dense_multiply(a, b))

    def test_many_cells_that_rarely_meet(self):
        # Comparing every cell of a with every cell of b takes 2.5 billion steps.
        n = 50_000
        a = [(i, i, 2) for i in range(n)]
        b = [(i, n - 1 - i, 3) for i in range(n)]
        expected = [(i, n - 1 - i, 6) for i in range(n)]
        self.assertEqual(multiply_triples(a, b), expected)


class AdversarialTest(unittest.TestCase):
    def test_product_is_associative_on_scattered_indices(self):
        rng = random.Random(202)
        spots = [0, 1, 7, 10**9, 10**12 - 1]
        n = 10**12

        def scattered():
            cells = [(r, c) for r in spots for c in spots if rng.random() < 0.5]
            return SparseMatrix(n, n, [(r, c, rng.randint(-2, 2)) for r, c in cells])

        for _ in range(50):
            a, b, c = scattered(), scattered(), scattered()
            left = a.multiply(b).multiply(c)
            self.assertEqual(left.triples(), a.multiply(b.multiply(c)).triples())
            both = a.multiply(b).add(a.multiply(c))
            self.assertEqual(a.multiply(b.add(c)).triples(), both.triples())
            self.assertTrue(all(value != 0 for _, _, value in both.triples()))

    def test_whole_product_cancels(self):
        a = SparseMatrix(2, 2, [(0, 0, 1), (0, 1, 1), (1, 0, 1), (1, 1, 1)])
        b = SparseMatrix(2, 2, [(0, 0, 1), (0, 1, -1), (1, 0, -1), (1, 1, 1)])
        product = a.multiply(b)
        self.assertEqual((product.triples(), str(product)), ([], "0 0\n0 0"))

    def test_row_times_column_and_column_times_row(self):
        row = SparseMatrix(1, 3, [(0, 0, 2), (0, 2, 3)])
        column = SparseMatrix(3, 1, [(0, 0, 5), (2, 0, -1)])
        self.assertEqual(row.multiply(column).to_dense(), [[7]])
        self.assertEqual(column.multiply(row).to_dense(),
                         [[10, 0, 15], [0, 0, 0], [-2, 0, -3]])


class TripleListTest(unittest.TestCase):
    def test_examples(self):
        a, b, c = to_triples(A), to_triples(B), to_triples(C)
        self.assertEqual(add_triples(a, b), [(1, 0, 4), (1, 1, 8), (2, 0, 2)])
        self.assertEqual(multiply_triples(a, b), [(0, 1, 3), (1, 1, -5)])
        self.assertEqual(multiply_triples(a[::-1], c[::-1]), [(0, 0, -12), (0, 1, 3), (1, 1, 7)])

    def test_empty_lists_and_zero_values(self):
        self.assertEqual(add_triples([], []), [])
        self.assertEqual(add_triples([], A_TRIPLES), A_TRIPLES)
        self.assertEqual(add_triples(A_TRIPLES, [(0, 0, 0)]), A_TRIPLES)
        self.assertEqual(multiply_triples([], A_TRIPLES), [])
        self.assertEqual(multiply_triples(A_TRIPLES, []), [])

    def test_inputs_unchanged(self):
        a, b = to_triples(A), to_triples(B)
        add_triples(a, b)
        multiply_triples(a, b)
        self.assertEqual((a, b), (to_triples(A), to_triples(B)))

    def test_bad_triples_on_either_side(self):
        for function in (add_triples, multiply_triples):
            for bad in ([(-1, 0, 1)], [(0, -1, 1)], [(0, 0, 1), (0, 0, 1)],
                        [(0, 0, 1.0)], [(0, 0, True)], [(0, 0)]):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(bad, [])
                    with self.assertRaises(ValueError):
                        function([], bad)


class RandomTest(unittest.TestCase):
    def test_against_dense_arithmetic(self):
        rng = random.Random(20)
        for _ in range(500):
            m, k, n = (rng.randint(1, 6) for _ in range(3))
            density = rng.choice([0.0, 0.2, 0.5, 1.0])
            a, a2 = random_dense(rng, m, k, density), random_dense(rng, m, k, density)
            b = random_dense(rng, k, n, density)
            left, right = SparseMatrix.from_dense(a), SparseMatrix.from_dense(b)
            total, product = dense_add(a, a2), dense_multiply(a, b)

            sparse_total = left.add(SparseMatrix.from_dense(a2))
            sparse_product = left.multiply(right)
            self.assertEqual(sparse_total.to_dense(), total)
            self.assertEqual(sparse_total.triples(), to_triples(total))
            self.assertEqual(sparse_product.to_dense(), product)
            self.assertEqual(sparse_product.triples(), to_triples(product))

            ta, ta2, tb = to_triples(a), to_triples(a2), to_triples(b)
            for triples in (ta, ta2, tb):
                rng.shuffle(triples)
            self.assertEqual(add_triples(ta, ta2), to_triples(total))
            self.assertEqual(multiply_triples(ta, tb), to_triples(product))


if __name__ == "__main__":
    unittest.main()

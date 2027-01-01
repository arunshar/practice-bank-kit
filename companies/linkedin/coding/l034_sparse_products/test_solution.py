"""Tests for l034. They import only from the module solution."""

import gc
import random
import tracemalloc
import unittest

from solution import (
    CompressedMatrix,
    CompressedVector,
    SparseMatrix,
    SparseVector,
    dot_uneven,
    product_rows,
)


def dense_dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def dense_product(a, b, num_cols):
    return [
        [sum(row[k] * b[k][j] for k in range(len(b))) for j in range(num_cols)]
        for row in a
    ]


def triples(rows):
    return [
        (r, c, v) for r, row in enumerate(rows) for c, v in enumerate(row) if v != 0
    ]


def random_rows(rng, num_rows, num_cols, density):
    return [
        [rng.randint(-3, 3) if rng.random() < density else 0 for _ in range(num_cols)]
        for _ in range(num_rows)
    ]


def make_vector(values):
    vector = SparseVector(len(values))
    for i, value in enumerate(values):
        vector.set(i, value)
    return vector


def make_matrix(rows, num_cols):
    matrix = SparseMatrix(len(rows), num_cols)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            matrix.set(r, c, value)
    return matrix


class CountingInt(int):
    """An integer that counts the multiplications in which it is the left or the right side."""
    products = 0

    def __mul__(self, other):
        CountingInt.products += 1
        return int(self) * int(other)

    __rmul__ = __mul__


class VectorTests(unittest.TestCase):
    def test_example(self):
        u, v = SparseVector(6), SparseVector(6)
        u.set(1, 2)
        u.set(4, 5)
        for i, value in ((0, 3), (1, 4), (3, 1), (4, -1)):
            v.set(i, value)
        self.assertEqual((u.get(4), u.get(0)), (5, 0))
        self.assertEqual((u.dot(v), v.dot(u)), (3, 3))
        u.set(4, 1)  # An overwrite replaces the value and does not add to it.
        self.assertEqual(u.dot(v), 7)
        u.set(1, 0)  # A zero clears the cell.
        self.assertEqual(u.entries(), [(4, 1)])
        self.assertEqual(u.dot(v), -1)

    def test_starts_at_zero(self):
        v = SparseVector(3)
        self.assertEqual([v.get(i) for i in range(3)], [0, 0, 0])
        self.assertEqual((v.length, v.entries(), v.dot(SparseVector(3))), (3, [], 0))
        self.assertEqual(SparseVector(0).dot(SparseVector(0)), 0)

    def test_zero_on_an_empty_cell_stores_nothing(self):
        v = SparseVector(2)
        for zero in (0, 0.0, -0.0):
            v.set(1, zero)
        self.assertEqual((v.entries(), v.get(1)), ([], 0))

    def test_first_and_last_positions_count(self):
        n = 10**12
        a, b = SparseVector(n), SparseVector(n)
        for vector, first, last in ((a, 2, 3), (b, 5, 7)):
            vector.set(0, first)
            vector.set(n - 1, last)
        self.assertEqual(a.dot(b), 31)

    def test_dot_with_itself(self):
        v = make_vector([1, 0, -2])
        self.assertEqual(v.dot(v), 5)

    def test_bad_input(self):
        v = SparseVector(3)
        for length in (-1, 2.0, True, None):
            with self.subTest(length=length), self.assertRaises(ValueError):
                SparseVector(length)
        for idx in (-1, 3, 1.0, True, None):
            with self.subTest(idx=idx):
                with self.assertRaises(ValueError):
                    v.get(idx)
                with self.assertRaises(ValueError):
                    v.set(idx, 1)
                with self.assertRaises(ValueError):
                    v.set(idx, 0)
        for value in (float("nan"), float("inf"), True, "1", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                v.set(0, value)
        with self.assertRaises(ValueError):
            v.dot(SparseVector(4))
        self.assertEqual(v.entries(), [])

    def test_random_changes_against_a_dense_list(self):
        rng = random.Random(3411)
        for _ in range(150):
            n = rng.randint(1, 12)
            sparse, dense = [SparseVector(n), SparseVector(n)], [[0] * n, [0] * n]
            for _ in range(40):
                which, i, value = rng.randrange(2), rng.randrange(n), rng.randint(-2, 2)
                sparse[which].set(i, value)
                dense[which][i] = value
                self.assertEqual(sparse[0].dot(sparse[1]), dense_dot(*dense))
            for vector, values in zip(sparse, dense):
                self.assertEqual([vector.get(i) for i in range(n)], values)
                self.assertEqual(vector.entries(), [(i, v) for i, v in enumerate(values) if v])


class MatrixTests(unittest.TestCase):
    def test_example_with_cancellation(self):
        a = make_matrix([[2, 0, 0], [0, 1, 3]], 3)
        b = make_matrix([[0, 4], [6, 0], [-2, 0]], 2)
        product = a.matmul(b)
        self.assertIsInstance(product, SparseMatrix)
        self.assertEqual(product.shape, (2, 2))
        self.assertEqual(product.entries(), [(0, 1, 8)])
        self.assertEqual((product.get(0, 1), product.get(1, 0)), (8, 0))
        b.set(2, 0, 1)  # The two terms no longer cancel.
        self.assertEqual(a.matmul(b).entries(), [(0, 1, 8), (1, 0, 9)])
        self.assertEqual(product.entries(), [(0, 1, 8)])  # The old result is independent.

    def test_huge_example(self):
        n = 10**9
        p, q = SparseMatrix(n, n), SparseMatrix(n, n)
        p.set(5, 7, 2)
        p.set(n - 1, 0, 3)
        q.set(7, n - 1, 10)
        q.set(0, 0, 1)
        self.assertEqual(p.matmul(q).entries(), [(5, n - 1, 20), (n - 1, 0, 3)])

    def test_product_multiplies_only_pairs_that_can_meet(self):
        # Row k of b has k cells, so a cell of a in column k meets exactly k partners.
        n = 30
        a, b = SparseMatrix(n, n), SparseMatrix(n, n)
        for k in range(n):
            a.set(k, k, CountingInt(2))
            for c in range(k):
                b.set(k, c, CountingInt(3))
        CountingInt.products = 0
        product = a.matmul(b)
        self.assertLessEqual(CountingInt.products, n * (n - 1) // 2)
        self.assertEqual(product.entries(), [(k, c, 6) for k in range(n) for c in range(k)])

    def test_a_result_can_be_an_operand_again(self):
        # Powers of this matrix hold Fibonacci numbers, and the same object is used twice.
        m = make_matrix([[1, 1], [1, 0]], 2)
        for _ in range(4):
            m = m.matmul(m)
        self.assertEqual(m.entries(), [(0, 0, 1597), (0, 1, 987), (1, 0, 987), (1, 1, 610)])

    def test_overwrite_and_clear(self):
        m = SparseMatrix(2, 2)
        m.set(1, 0, 4)
        m.set(1, 0, 6)
        self.assertEqual((m.get(1, 0), m.entries()), (6, [(1, 0, 6)]))
        m.set(1, 0, 0)
        m.set(0, 1, -0.0)
        self.assertEqual((m.get(1, 0), m.entries()), (0, []))
        self.assertEqual(m.to_csr(), ([], [], [0, 0, 0]))

    def test_cleared_cells_and_rows_leave_nothing_behind(self):
        n = 20_000
        v, m = SparseVector(n), SparseMatrix(n, n)
        gc.collect()
        tracemalloc.start()
        try:
            before = tracemalloc.get_traced_memory()[0]
            for i in range(n):
                v.set(i, 1)
                v.set(i, 0)
                m.set(i, 3, 1)
                m.set(i, 3, 0)
            gc.collect()
            grown = tracemalloc.get_traced_memory()[0] - before
        finally:
            tracemalloc.stop()
        self.assertLess(grown, 50_000)

    def test_result_rows_that_cancel_leave_nothing_behind(self):
        n = 5_000
        a, b = SparseMatrix(n, 2), SparseMatrix(2, n)
        for i in range(n):
            a.set(i, 0, 1)
            a.set(i, 1, 1)
        b.set(0, 9, 4)
        b.set(1, 9, -4)
        gc.collect()
        tracemalloc.start()
        try:
            before = tracemalloc.get_traced_memory()[0]
            product = a.matmul(b)
            gc.collect()
            grown = tracemalloc.get_traced_memory()[0] - before
        finally:
            tracemalloc.stop()
        self.assertEqual(product.entries(), [])
        self.assertLess(grown, 50_000)

    def test_to_csr(self):
        m = SparseMatrix(4, 5)
        for r, c, v in ((3, 0, 9), (0, 4, 7), (0, 1, 5), (2, 2, 8)):
            m.set(r, c, v)
        self.assertEqual(m.to_csr(), ([5, 7, 8, 9], [1, 4, 2, 0], [0, 2, 2, 3, 4]))
        self.assertEqual(SparseMatrix(0, 3).to_csr(), ([], [], [0]))

    def test_matrix_times_itself_and_order(self):
        a = make_matrix([[0, 1], [0, 0]], 2)
        b = make_matrix([[0, 0], [1, 0]], 2)
        self.assertEqual(a.matmul(a).entries(), [])
        self.assertEqual(a.matmul(b).entries(), [(0, 0, 1)])
        self.assertEqual(b.matmul(a).entries(), [(1, 1, 1)])

    def test_bad_input(self):
        for shape in ((-1, 2), (2, -1), (2.0, 2), (True, 2)):
            with self.subTest(shape=shape), self.assertRaises(ValueError):
                SparseMatrix(*shape)
        m = SparseMatrix(2, 3)
        for r, c in ((-1, 0), (2, 0), (0, -1), (0, 3), (0, 1.0), (True, 0)):
            with self.subTest(r=r, c=c):
                with self.assertRaises(ValueError):
                    m.set(r, c, 0)
                with self.assertRaises(ValueError):
                    m.get(r, c)
        for value in (float("nan"), float("-inf"), True, "1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                m.set(0, 0, value)
        with self.assertRaises(ValueError):
            m.matmul(m)

    def test_zero_dimensions(self):
        product = SparseMatrix(2, 0).matmul(SparseMatrix(0, 3))
        self.assertEqual((product.shape, product.entries()), ((2, 3), []))

    def test_large_sparse_operands(self):
        # Pairing every row with every column would need 400 million steps.
        n = 20_000
        a, b = SparseMatrix(n, n), SparseMatrix(n, n)
        for i in range(n):
            a.set(i, (i * 7) % n, i + 1)
            b.set(i, (i * 3) % n, 2)
        self.assertEqual(
            a.matmul(b).entries(), [(i, (i * 21) % n, 2 * (i + 1)) for i in range(n)]
        )

    def test_random_against_brute_force(self):
        rng = random.Random(3412)
        for _ in range(400):
            m, k, n = (rng.randint(1, 7) for _ in range(3))
            density = rng.choice([0.1, 0.4, 1.0])
            a, b = random_rows(rng, m, k, density), random_rows(rng, k, n, density)
            left, right = make_matrix(a, k), make_matrix(b, n)
            for _ in range(4):
                r, c, value = rng.randrange(m), rng.randrange(k), rng.randint(-1, 1)
                left.set(r, c, value)
                a[r][c] = value
            expected = dense_product(a, b, n)
            product = left.matmul(right)
            self.assertEqual(product.entries(), triples(expected))
            self.assertEqual([[product.get(i, j) for j in range(n)] for i in range(m)], expected)
            compressed = CompressedMatrix.from_entries(m, k, left.entries())
            self.assertEqual(
                compressed.multiply(CompressedMatrix(b)).entries(), product.entries()
            )
            data, indices, indptr = product.to_csr()
            self.assertEqual(
                [(r, indices[p], data[p]) for r in range(m) for p in range(indptr[r], indptr[r + 1])],
                triples(expected),
            )


BOTH_DOTS = (("dot", lambda a, b: a.dot(b)), ("dot_uneven", dot_uneven))


class CompressedVectorTests(unittest.TestCase):
    def test_example(self):
        u = CompressedVector([0, 2, 0, 0, 5, 0])
        v = CompressedVector([3, 4, 0, 1, -1, 0])
        self.assertEqual(u.entries(), [(1, 2), (4, 5)])
        for name, dot in BOTH_DOTS:
            with self.subTest(name):
                self.assertEqual(dot(u, v), 3)
                self.assertEqual(dot(v, u), 3)

    def test_length_counts_zeros(self):
        self.assertEqual(CompressedVector([0, 1, 0, 0]).length, 4)
        self.assertEqual(CompressedVector.from_entries(9, [(2, 1)]).length, 9)

    def test_no_overlap_and_empty(self):
        cases = [([], []), ([0, 0], [0, 0]), ([1, 0], [0, 1]), ([0], [5])]
        for a, b in cases:
            for name, dot in BOTH_DOTS:
                with self.subTest(name, a=a, b=b):
                    self.assertEqual(dot(CompressedVector(a), CompressedVector(b)), 0)

    def test_first_and_last_positions_count(self):
        a = CompressedVector([2, 0, 0, 3])
        b = CompressedVector([5, 0, 0, 7])
        for name, dot in BOTH_DOTS:
            with self.subTest(name):
                self.assertEqual(dot(a, b), 31)

    def test_from_entries_sorts_and_drops_zeros(self):
        v = CompressedVector.from_entries(6, [(5, 1), (0, 4), (3, 0), (2, -0.0), (1, -2)])
        self.assertEqual(v.entries(), [(0, 4), (1, -2), (5, 1)])

    def test_huge_length(self):
        n = 10**12
        a = CompressedVector.from_entries(n, [(n - 1, 3), (0, 2)])
        b = CompressedVector.from_entries(n, [(n - 1, 5), (1, 9)])
        for name, dot in BOTH_DOTS:
            with self.subTest(name):
                self.assertEqual(dot(a, b), 15)

    def test_uneven_boundaries(self):
        n = 5000
        large = CompressedVector([i + 1 for i in range(n)] + [0])
        cases = [
            ([(0, 1)], 1),
            ([(n - 1, 1)], n),
            ([(n, 1)], 0),
            ([(0, 2), (1, 3), (n - 1, 1), (n, 8)], 2 + 6 + n),
        ]
        for entries, expected in cases:
            small = CompressedVector.from_entries(n + 1, entries)
            with self.subTest(entries=entries):
                self.assertEqual(dot_uneven(small, large), expected)
                self.assertEqual(dot_uneven(large, small), expected)

    def test_uneven_with_gaps(self):
        rng = random.Random(7)
        for _ in range(100):
            large = [rng.choice([0, 0, 1, -2]) for _ in range(600)]
            small = [0] * 600
            for i in rng.sample(range(600), 6):
                small[i] = rng.randint(1, 4)
            got = dot_uneven(CompressedVector(small), CompressedVector(large))
            self.assertEqual(got, dense_dot(small, large))

    def test_both_dots_agree_exactly_on_floats(self):
        rng = random.Random(8)
        large = CompressedVector([rng.uniform(-1, 1) for _ in range(3000)])
        for size in (1, 5, 50):
            places = rng.sample(range(3000), size)
            small = CompressedVector.from_entries(3000, [(i, rng.uniform(-1, 1)) for i in places])
            self.assertEqual(dot_uneven(small, large), small.dot(large))
            self.assertEqual(dot_uneven(large, small), small.dot(large))

    def test_length_mismatch(self):
        many = CompressedVector([1] * 500)
        few = CompressedVector.from_entries(501, [(3, 1)])
        for name, dot in BOTH_DOTS:
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    dot(CompressedVector([1]), CompressedVector([1, 0]))
                with self.assertRaises(ValueError):
                    dot(few, many)

    def test_bad_entries(self):
        bad = [
            (3, [(-1, 1)]),
            (3, [(3, 1)]),
            (3, [(1.0, 1)]),
            (3, [(True, 1)]),
            (3, [(-1, 0)]),
            (0, [(0, 1)]),
            (3, [(1, 2), (1, 3)]),
            (3, [(1, 0), (1, 3)]),
            (-1, []),
            (True, []),
            (2.0, []),
        ]
        for length, entries in bad:
            with self.subTest(length=length, entries=entries):
                with self.assertRaises(ValueError):
                    CompressedVector.from_entries(length, entries)

    def test_bad_values(self):
        for value in (float("nan"), float("inf"), True, "1", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    CompressedVector([value])
                with self.assertRaises(ValueError):
                    CompressedVector.from_entries(1, [(0, value)])

    def test_input_and_output_lists_are_independent(self):
        source = [1, 2]
        v = CompressedVector(source)
        source[0] = 100
        v.entries().clear()
        self.assertEqual(v.entries(), [(0, 1), (1, 2)])

    def test_random_against_brute_force(self):
        rng = random.Random(34)
        for _ in range(500):
            n = rng.randint(0, 25)
            a, b = random_rows(rng, 2, n, rng.choice([0.1, 0.5, 1.0]))
            x, y = CompressedVector(a), CompressedVector(b)
            for _, dot in BOTH_DOTS:
                self.assertEqual(dot(x, y), dense_dot(a, b))


class CompressedMatrixTests(unittest.TestCase):
    def test_example_with_cancellation(self):
        a = CompressedMatrix([[2, 0, 0], [0, 1, 3]])
        b = CompressedMatrix([[0, 4], [6, 0], [-2, 0]])
        product = a.multiply(b)
        self.assertIsInstance(product, CompressedMatrix)
        self.assertEqual(product.entries(), [(0, 1, 8)])
        self.assertEqual(product.shape, (2, 2))
        self.assertEqual(list(product_rows(a, b)), [(0, [(1, 8)])])

    def test_huge_example(self):
        n = 10**9
        p = CompressedMatrix.from_entries(n, n, [(5, 7, 2), (n - 1, 0, 3)])
        q = CompressedMatrix.from_entries(n, n, [(7, n - 1, 10), (0, 0, 1)])
        product = p.multiply(q)
        self.assertEqual(product.entries(), [(5, n - 1, 20), (n - 1, 0, 3)])
        self.assertEqual(product.shape, (n, n))
        v = CompressedVector.from_entries(n, [(0, 4), (8, 1)])
        self.assertEqual(p.multiply_vector(v).entries(), [(n - 1, 12)])

    def test_product_can_be_multiplied_again(self):
        a = CompressedMatrix([[0, 1], [0, 0], [1, 1]])
        b = CompressedMatrix([[1, 2], [0, 3]])
        c = CompressedMatrix([[1, 0], [1, 1]])
        left = a.multiply(b).multiply(c)
        right = a.multiply(b.multiply(c))
        self.assertEqual(left.entries(), [(0, 0, 3), (0, 1, 3), (2, 0, 6), (2, 1, 5)])
        self.assertEqual(right.entries(), left.entries())

    def test_order_of_operands_matters(self):
        a = CompressedMatrix([[0, 1], [0, 0]])
        b = CompressedMatrix([[0, 0], [1, 0]])
        self.assertEqual(a.multiply(b).entries(), [(0, 0, 1)])
        self.assertEqual(b.multiply(a).entries(), [(1, 1, 1)])

    def test_from_entries_sorts_and_drops_zeros(self):
        m = CompressedMatrix.from_entries(
            3, 4, [(2, 3, 1), (0, 2, 5), (1, 1, 0), (0, 0, 4), (2, 0, -0.0)]
        )
        self.assertEqual(m.entries(), [(0, 0, 4), (0, 2, 5), (2, 3, 1)])
        self.assertEqual(m.shape, (3, 4))

    def test_zero_dimensions(self):
        self.assertEqual(CompressedMatrix([]).shape, (0, 0))
        self.assertEqual(CompressedMatrix([[], []]).shape, (2, 0))
        wide = CompressedMatrix.from_entries(0, 3, [])
        product = CompressedMatrix([[], []]).multiply(wide)
        self.assertEqual(product.shape, (2, 3))
        self.assertEqual(product.entries(), [])
        self.assertEqual(CompressedMatrix([[], []]).multiply_vector(CompressedVector([])).length, 2)

    def test_shape_mismatch(self):
        a = CompressedMatrix([[1, 2]])
        with self.assertRaises(ValueError):
            a.multiply(a)
        with self.assertRaises(ValueError):
            a.multiply_vector(CompressedVector([1]))
        with self.assertRaises(ValueError):
            product_rows(a, a)  # The error must not wait for the first row.

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            CompressedMatrix([[1, 2], [3]])
        with self.assertRaises(ValueError):
            CompressedMatrix([[], [3]])
        with self.assertRaises(ValueError):
            CompressedMatrix([[float("nan")]])
        bad = [
            (2, 3, [(-1, 0, 1)]),
            (2, 3, [(0, -1, 1)]),
            (2, 3, [(2, 0, 1)]),
            (2, 3, [(0, 3, 1)]),
            (2, 3, [(0, True, 1)]),
            (2, 3, [(0, 0, float("inf"))]),
            (2, 3, [(1, 1, 1), (0, 0, 2), (1, 1, 1)]),
            (2, 3, [(1, 1, 1), (1, 1, 0)]),
            (-1, 3, []),
            (2, -3, []),
        ]
        for num_rows, num_cols, entries in bad:
            with self.subTest(entries=entries, shape=(num_rows, num_cols)):
                with self.assertRaises(ValueError):
                    CompressedMatrix.from_entries(num_rows, num_cols, entries)

    def test_product_rows_is_an_iterator(self):
        identity = CompressedMatrix([[1, 0], [0, 1]])
        rows = product_rows(identity, identity)
        self.assertEqual(next(rows), (0, [(0, 1)]))
        self.assertEqual(next(rows), (1, [(1, 1)]))
        with self.assertRaises(StopIteration):
            next(rows)

    def test_floats(self):
        a = CompressedMatrix([[0.5, 0.25]])
        b = CompressedMatrix([[2.0, 0], [4.0, 1]])
        self.assertEqual(a.multiply(b).entries(), [(0, 0, 2.0), (0, 1, 0.25)])

    def test_operands_do_not_change(self):
        rows = [[1, 0], [2, 3]]
        a = CompressedMatrix(rows)
        rows[0][0] = 50
        a.multiply(a)
        self.assertEqual(a.entries(), [(0, 0, 1), (1, 0, 2), (1, 1, 3)])

    def test_cells_come_back_after_partial_cancellation(self):
        # The running sum of the only cell is 1, then 0, then 5.
        a = CompressedMatrix([[1, 1, 1]])
        b = CompressedMatrix([[1], [-1], [5]])
        self.assertEqual(a.multiply(b).entries(), [(0, 0, 5)])
        self.assertEqual(a.multiply_vector(CompressedVector([1, -1, 5])).entries(), [(0, 5)])
        self.assertEqual(a.multiply_vector(CompressedVector([1, -1, 0])).entries(), [])

    def test_empty_rows_at_every_place(self):
        a = CompressedMatrix([[0, 0], [0, 7], [0, 0], [3, 0], [0, 0]])
        b = CompressedMatrix([[0, 0, 0], [0, 0, 2]])
        self.assertEqual(a.multiply(b).entries(), [(1, 2, 14)])
        self.assertEqual(b.multiply(CompressedMatrix([[1], [1], [0]])).entries(), [])

    def test_large_sparse_operands(self):
        # Pairing every row with every column would need 400 million steps.
        n = 20_000
        a = CompressedMatrix.from_entries(n, n, [(i, (i * 7) % n, i + 1) for i in range(n)])
        b = CompressedMatrix.from_entries(n, n, [(i, (i * 3) % n, 2) for i in range(n)])
        self.assertEqual(
            a.multiply(b).entries(), [(i, (i * 21) % n, 2 * (i + 1)) for i in range(n)]
        )

    def test_random_against_brute_force(self):
        rng = random.Random(311)
        for _ in range(500):
            m, k, n = (rng.randint(1, 8) for _ in range(3))
            density = rng.choice([0.1, 0.4, 1.0])
            a, b = random_rows(rng, m, k, density), random_rows(rng, k, n, density)
            v = random_rows(rng, 1, k, density)[0]
            shuffled = triples(b)
            rng.shuffle(shuffled)
            left, right = CompressedMatrix(a), CompressedMatrix.from_entries(k, n, shuffled)
            expected = triples(dense_product(a, b, n))
            product = left.multiply(right)
            self.assertEqual(product.entries(), expected)
            self.assertEqual(product.shape, (m, n))
            streamed = [
                (r, c, x) for r, cells in product_rows(left, right) for c, x in cells
            ]
            self.assertEqual(streamed, expected)
            got = left.multiply_vector(CompressedVector(v))
            want = [(i, dense_dot(row, v)) for i, row in enumerate(a)]
            self.assertEqual(got.entries(), [(i, x) for i, x in want if x != 0])
            self.assertEqual(got.length, m)


if __name__ == "__main__":
    unittest.main()

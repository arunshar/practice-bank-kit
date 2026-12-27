"""Tests for l034. They import only from the module solution."""

import random
import unittest

from solution import SparseMatrix, SparseVector, dot_uneven, product_rows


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


BOTH_DOTS = (("dot", lambda a, b: a.dot(b)), ("dot_uneven", dot_uneven))


class VectorTests(unittest.TestCase):
    def test_example(self):
        u = SparseVector([0, 2, 0, 0, 5, 0])
        v = SparseVector([3, 4, 0, 1, -1, 0])
        self.assertEqual(u.entries(), [(1, 2), (4, 5)])
        for name, dot in BOTH_DOTS:
            with self.subTest(name):
                self.assertEqual(dot(u, v), 3)
                self.assertEqual(dot(v, u), 3)

    def test_length_counts_zeros(self):
        self.assertEqual(SparseVector([0, 1, 0, 0]).length, 4)
        self.assertEqual(SparseVector.from_entries(9, [(2, 1)]).length, 9)

    def test_no_overlap_and_empty(self):
        cases = [([], []), ([0, 0], [0, 0]), ([1, 0], [0, 1]), ([0], [5])]
        for a, b in cases:
            for name, dot in BOTH_DOTS:
                with self.subTest(name, a=a, b=b):
                    self.assertEqual(dot(SparseVector(a), SparseVector(b)), 0)

    def test_first_and_last_positions_count(self):
        a = SparseVector([2, 0, 0, 3])
        b = SparseVector([5, 0, 0, 7])
        for name, dot in BOTH_DOTS:
            with self.subTest(name):
                self.assertEqual(dot(a, b), 31)

    def test_from_entries_sorts_and_drops_zeros(self):
        v = SparseVector.from_entries(6, [(5, 1), (0, 4), (3, 0), (2, -0.0), (1, -2)])
        self.assertEqual(v.entries(), [(0, 4), (1, -2), (5, 1)])

    def test_huge_length(self):
        n = 10**12
        a = SparseVector.from_entries(n, [(n - 1, 3), (0, 2)])
        b = SparseVector.from_entries(n, [(n - 1, 5), (1, 9)])
        for name, dot in BOTH_DOTS:
            with self.subTest(name):
                self.assertEqual(dot(a, b), 15)

    def test_uneven_boundaries(self):
        n = 5000
        large = SparseVector([i + 1 for i in range(n)] + [0])
        cases = [
            ([(0, 1)], 1),
            ([(n - 1, 1)], n),
            ([(n, 1)], 0),
            ([(0, 2), (1, 3), (n - 1, 1), (n, 8)], 2 + 6 + n),
        ]
        for entries, expected in cases:
            small = SparseVector.from_entries(n + 1, entries)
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
            got = dot_uneven(SparseVector(small), SparseVector(large))
            self.assertEqual(got, dense_dot(small, large))

    def test_both_dots_agree_exactly_on_floats(self):
        rng = random.Random(8)
        large = SparseVector([rng.uniform(-1, 1) for _ in range(3000)])
        for size in (1, 5, 50):
            places = rng.sample(range(3000), size)
            small = SparseVector.from_entries(3000, [(i, rng.uniform(-1, 1)) for i in places])
            self.assertEqual(dot_uneven(small, large), small.dot(large))
            self.assertEqual(dot_uneven(large, small), small.dot(large))

    def test_length_mismatch(self):
        many = SparseVector([1] * 500)
        few = SparseVector.from_entries(501, [(3, 1)])
        for name, dot in BOTH_DOTS:
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    dot(SparseVector([1]), SparseVector([1, 0]))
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
                    SparseVector.from_entries(length, entries)

    def test_bad_values(self):
        for value in (float("nan"), float("inf"), True, "1", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    SparseVector([value])
                with self.assertRaises(ValueError):
                    SparseVector.from_entries(1, [(0, value)])

    def test_input_and_output_lists_are_independent(self):
        source = [1, 2]
        v = SparseVector(source)
        source[0] = 100
        v.entries().clear()
        self.assertEqual(v.entries(), [(0, 1), (1, 2)])

    def test_random_against_brute_force(self):
        rng = random.Random(34)
        for _ in range(500):
            n = rng.randint(0, 25)
            a, b = random_rows(rng, 2, n, rng.choice([0.1, 0.5, 1.0]))
            x, y = SparseVector(a), SparseVector(b)
            for _, dot in BOTH_DOTS:
                self.assertEqual(dot(x, y), dense_dot(a, b))


class MatrixTests(unittest.TestCase):
    def test_example_with_cancellation(self):
        a = SparseMatrix([[2, 0, 0], [0, 1, 3]])
        b = SparseMatrix([[0, 4], [6, 0], [-2, 0]])
        product = a.multiply(b)
        self.assertIsInstance(product, SparseMatrix)
        self.assertEqual(product.entries(), [(0, 1, 8)])
        self.assertEqual(product.shape, (2, 2))
        self.assertEqual(list(product_rows(a, b)), [(0, [(1, 8)])])

    def test_huge_example(self):
        n = 10**9
        p = SparseMatrix.from_entries(n, n, [(5, 7, 2), (n - 1, 0, 3)])
        q = SparseMatrix.from_entries(n, n, [(7, n - 1, 10), (0, 0, 1)])
        product = p.multiply(q)
        self.assertEqual(product.entries(), [(5, n - 1, 20), (n - 1, 0, 3)])
        self.assertEqual(product.shape, (n, n))
        v = SparseVector.from_entries(n, [(0, 4), (8, 1)])
        self.assertEqual(p.multiply_vector(v).entries(), [(n - 1, 12)])

    def test_product_can_be_multiplied_again(self):
        a = SparseMatrix([[0, 1], [0, 0], [1, 1]])
        b = SparseMatrix([[1, 2], [0, 3]])
        c = SparseMatrix([[1, 0], [1, 1]])
        left = a.multiply(b).multiply(c)
        right = a.multiply(b.multiply(c))
        self.assertEqual(left.entries(), [(0, 0, 3), (0, 1, 3), (2, 0, 6), (2, 1, 5)])
        self.assertEqual(right.entries(), left.entries())

    def test_order_of_operands_matters(self):
        a = SparseMatrix([[0, 1], [0, 0]])
        b = SparseMatrix([[0, 0], [1, 0]])
        self.assertEqual(a.multiply(b).entries(), [(0, 0, 1)])
        self.assertEqual(b.multiply(a).entries(), [(1, 1, 1)])

    def test_from_entries_sorts_and_drops_zeros(self):
        m = SparseMatrix.from_entries(
            3, 4, [(2, 3, 1), (0, 2, 5), (1, 1, 0), (0, 0, 4), (2, 0, -0.0)]
        )
        self.assertEqual(m.entries(), [(0, 0, 4), (0, 2, 5), (2, 3, 1)])
        self.assertEqual(m.shape, (3, 4))

    def test_zero_dimensions(self):
        self.assertEqual(SparseMatrix([]).shape, (0, 0))
        self.assertEqual(SparseMatrix([[], []]).shape, (2, 0))
        wide = SparseMatrix.from_entries(0, 3, [])
        product = SparseMatrix([[], []]).multiply(wide)
        self.assertEqual(product.shape, (2, 3))
        self.assertEqual(product.entries(), [])
        self.assertEqual(SparseMatrix([[], []]).multiply_vector(SparseVector([])).length, 2)

    def test_shape_mismatch(self):
        a = SparseMatrix([[1, 2]])
        with self.assertRaises(ValueError):
            a.multiply(a)
        with self.assertRaises(ValueError):
            a.multiply_vector(SparseVector([1]))
        with self.assertRaises(ValueError):
            product_rows(a, a)  # The error must not wait for the first row.

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            SparseMatrix([[1, 2], [3]])
        with self.assertRaises(ValueError):
            SparseMatrix([[], [3]])
        with self.assertRaises(ValueError):
            SparseMatrix([[float("nan")]])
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
                    SparseMatrix.from_entries(num_rows, num_cols, entries)

    def test_product_rows_is_an_iterator(self):
        identity = SparseMatrix([[1, 0], [0, 1]])
        rows = product_rows(identity, identity)
        self.assertEqual(next(rows), (0, [(0, 1)]))
        self.assertEqual(next(rows), (1, [(1, 1)]))
        with self.assertRaises(StopIteration):
            next(rows)

    def test_floats(self):
        a = SparseMatrix([[0.5, 0.25]])
        b = SparseMatrix([[2.0, 0], [4.0, 1]])
        self.assertEqual(a.multiply(b).entries(), [(0, 0, 2.0), (0, 1, 0.25)])

    def test_operands_do_not_change(self):
        rows = [[1, 0], [2, 3]]
        a = SparseMatrix(rows)
        rows[0][0] = 50
        a.multiply(a)
        self.assertEqual(a.entries(), [(0, 0, 1), (1, 0, 2), (1, 1, 3)])

    def test_cells_come_back_after_partial_cancellation(self):
        # The running sum of the only cell is 1, then 0, then 5.
        a = SparseMatrix([[1, 1, 1]])
        b = SparseMatrix([[1], [-1], [5]])
        self.assertEqual(a.multiply(b).entries(), [(0, 0, 5)])
        self.assertEqual(a.multiply_vector(SparseVector([1, -1, 5])).entries(), [(0, 5)])
        self.assertEqual(a.multiply_vector(SparseVector([1, -1, 0])).entries(), [])

    def test_empty_rows_at_every_place(self):
        a = SparseMatrix([[0, 0], [0, 7], [0, 0], [3, 0], [0, 0]])
        b = SparseMatrix([[0, 0, 0], [0, 0, 2]])
        self.assertEqual(a.multiply(b).entries(), [(1, 2, 14)])
        self.assertEqual(b.multiply(SparseMatrix([[1], [1], [0]])).entries(), [])

    def test_large_sparse_operands(self):
        # Pairing every row with every column would need 400 million steps.
        n = 20_000
        a = SparseMatrix.from_entries(n, n, [(i, (i * 7) % n, i + 1) for i in range(n)])
        b = SparseMatrix.from_entries(n, n, [(i, (i * 3) % n, 2) for i in range(n)])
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
            left, right = SparseMatrix(a), SparseMatrix.from_entries(k, n, shuffled)
            expected = triples(dense_product(a, b, n))
            product = left.multiply(right)
            self.assertEqual(product.entries(), expected)
            self.assertEqual(product.shape, (m, n))
            streamed = [
                (r, c, x) for r, cells in product_rows(left, right) for c, x in cells
            ]
            self.assertEqual(streamed, expected)
            got = left.multiply_vector(SparseVector(v))
            want = [(i, dense_dot(row, v)) for i, row in enumerate(a)]
            self.assertEqual(got.entries(), [(i, x) for i, x in want if x != 0])
            self.assertEqual(got.length, m)


if __name__ == "__main__":
    unittest.main()

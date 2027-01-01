"""Tests for w076. They import only public names from the solution module."""

import random
import unittest

from solution import EditableSparseMatrix, SparseMatrix, TwoWaySparseMatrix

ROWS = [[2, 0, 0, 1], [0, 0, 0, 0], [0, 3, 0, -1]]
CLASSES = (SparseMatrix, TwoWaySparseMatrix)


def dense_right(rows, vector):
    return [sum(a * b for a, b in zip(row, vector)) for row in rows]


def dense_left(rows, vector, num_cols):
    return [sum(vector[r] * rows[r][c] for r in range(len(rows))) for c in range(num_cols)]


def triples(rows):
    return [(r, c, v) for r, row in enumerate(rows) for c, v in enumerate(row) if v != 0]


def editable(rows, num_cols):
    matrix = EditableSparseMatrix(len(rows), num_cols)
    for r, c, v in triples(rows):
        matrix.set(r, c, v)
    return matrix


def random_rows(rng, num_rows, num_cols, density):
    return [
        [rng.randint(-4, 4) if rng.random() < density else 0 for _ in range(num_cols)]
        for _ in range(num_rows)
    ]


class ExampleTests(unittest.TestCase):
    def test_both_directions(self):
        for matrix in [cls.from_rows(ROWS) for cls in CLASSES] + [editable(ROWS, 4)]:
            with self.subTest(version=type(matrix).__name__):
                self.assertEqual(matrix.right_multiply([1, 2, 3, 4]), [6, 0, 2])
                self.assertEqual(matrix.left_multiply([1, 5, 2]), [2, 6, 0, -1])

    def test_entries_and_shape(self):
        for cls in CLASSES:
            matrix = cls(3, 4, [(2, 3, -1), (0, 0, 2), (2, 1, 3), (1, 2, 0), (0, 3, 1)])
            self.assertEqual(matrix.shape, (3, 4))
            self.assertEqual(matrix.entries(), [(0, 0, 2), (0, 3, 1), (2, 1, 3), (2, 3, -1)])
            self.assertEqual(matrix.entries(), cls.from_rows(ROWS).entries())

    def test_transpose(self):
        flipped = SparseMatrix.from_rows(ROWS).transpose()
        self.assertEqual(flipped.shape, (4, 3))
        self.assertEqual(flipped.entries(), [(0, 0, 2), (1, 2, 3), (3, 0, 1), (3, 2, -1)])

    def test_product(self):
        left = SparseMatrix.from_rows([[2, 0, 0], [0, 1, 3]])
        right = SparseMatrix.from_rows([[0, 4], [6, 0], [-2, 0]])
        product = left.multiply(right)
        self.assertEqual(product.shape, (2, 2))
        self.assertEqual(product.entries(), [(0, 1, 8)])  # 1*6 + 3*(-2) is 0

    def test_edit(self):
        matrix = editable(ROWS, 4)
        self.assertEqual(matrix.stored_cells(), 4)
        matrix.set(1, 2, 5)
        matrix.set(0, 0, 0)
        self.assertEqual(matrix.stored_cells(), 4)
        self.assertEqual(matrix.right_multiply([1, 1, 1, 1]), [1, 5, 2])
        self.assertEqual(matrix.left_multiply([1, 1, 1]), [0, 3, 5, 0])


class EdgeTests(unittest.TestCase):
    def test_zero_sizes(self):
        for cls in CLASSES:
            self.assertEqual(cls.from_rows([]).shape, (0, 0))
            self.assertEqual(cls.from_rows([[], []]).shape, (2, 0))
            empty = cls(0, 3, [])
            self.assertEqual(empty.right_multiply([1, 2, 3]), [])
            self.assertEqual(empty.left_multiply([]), [0, 0, 0])
            tall = cls(2, 0, [])
            self.assertEqual(tall.right_multiply([]), [0, 0])
            self.assertEqual(tall.left_multiply([4, 5]), [])
        self.assertEqual(SparseMatrix(2, 0, []).transpose().shape, (0, 2))
        product = SparseMatrix(2, 0, []).multiply(SparseMatrix(0, 3, []))
        self.assertEqual((product.shape, product.entries()), ((2, 3), []))

    def test_vector_with_zeros(self):
        for cls in CLASSES:
            matrix = cls.from_rows(ROWS)
            self.assertEqual(matrix.left_multiply([0, 0, 0]), [0, 0, 0, 0])
            self.assertEqual(matrix.left_multiply([0, 7, 0]), [0, 0, 0, 0])
            self.assertEqual(matrix.left_multiply([0, 0, 1]), [0, 3, 0, -1])
            self.assertEqual(matrix.right_multiply([0, 0, 0, 5]), [5, 0, -5])

    def test_first_and_last_row_and_column(self):
        entries = [(0, 0, 1), (0, 4, 2), (3, 0, 3), (3, 4, 4)]
        for cls in CLASSES:
            matrix = cls(4, 5, entries)
            self.assertEqual(matrix.right_multiply([10, 1, 1, 1, 100]), [210, 0, 0, 430])
            self.assertEqual(matrix.left_multiply([10, 1, 1, 100]), [310, 0, 0, 0, 420])

    def test_large_numbers_stay_exact(self):
        big = 10**30
        matrix = SparseMatrix(1, 2, [(0, 0, big), (0, 1, 1)])
        self.assertEqual(matrix.right_multiply([big, 1]), [big * big + 1])

    def test_very_sparse_and_large(self):
        n = 50_000  # the dense form would have 2.5 billion cells
        entries = [(i, i * 7 % n, i) for i in range(0, n, 5)]
        ones = [1] * n
        for cls in CLASSES:
            matrix = cls(n, n, entries)
            by_row, by_column = matrix.right_multiply(ones), matrix.left_multiply(ones)
            self.assertEqual(by_row, [i if i % 5 == 0 else 0 for i in range(n)])
            self.assertEqual(sum(by_column), sum(by_row))
            self.assertEqual(by_column[5 * 7], 5)

    def test_wrong_vector(self):
        bad_right = [[1, 2, 3], [1, 2, 3, 4, 5], [], [1, 2, 3, None], [1, 2, 3, True],
                     [1, 2, float("inf"), 4], [float("nan"), 0, 0, 0]]
        bad_left = [[1, 2], [1, 2, 3, 4], [1, "2", 3]]
        for matrix in [cls.from_rows(ROWS) for cls in CLASSES] + [editable(ROWS, 4)]:
            for vector in bad_right:
                with self.subTest(vector=vector), self.assertRaises(ValueError):
                    matrix.right_multiply(vector)
            for vector in bad_left:
                with self.subTest(vector=vector), self.assertRaises(ValueError):
                    matrix.left_multiply(vector)

    def test_bad_matrices(self):
        bad = [
            (2, 3, [(-1, 0, 1)]), (2, 3, [(0, -1, 1)]), (2, 3, [(2, 0, 1)]),
            (2, 3, [(0, 3, 1)]), (2, 3, [(0, True, 1)]), (2, 3, [(0.0, 0, 1)]),
            (2, 3, [(0, 0, float("inf"))]), (2, 3, [(0, 0, "1")]), (2, 3, [(0, 0, False)]),
            (2, 3, [(1, 1, 1), (0, 0, 2), (1, 1, 1)]), (2, 3, [(1, 1, 1), (1, 1, 0)]),
            (-1, 3, []), (2, -3, []), (2.0, 3, []), (True, 3, []),
        ]
        for num_rows, num_cols, entries in bad:
            for cls in CLASSES:
                with self.subTest(entries=entries), self.assertRaises(ValueError):
                    cls(num_rows, num_cols, entries)
        for rows in ([[1, 2], [3]], [[], [3]], [[float("nan")]]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                SparseMatrix.from_rows(rows)
        with self.assertRaises(ValueError):
            SparseMatrix.from_rows(ROWS).multiply(SparseMatrix.from_rows(ROWS))
        with self.assertRaises(ValueError):
            EditableSparseMatrix(2, -1)
        matrix = editable(ROWS, 4)
        for args in ((3, 0, 1), (0, 4, 1), (-1, 0, 1), (0, 0, None), (0, 0, float("nan"))):
            with self.subTest(args=args), self.assertRaises(ValueError):
                matrix.set(*args)
        self.assertEqual(matrix.stored_cells(), 4)

    def test_clearing_an_empty_cell_stores_nothing(self):
        matrix = EditableSparseMatrix(2, 2)
        matrix.set(1, 1, 0)
        self.assertEqual(matrix.stored_cells(), 0)
        matrix.set(1, 1, 3)
        matrix.set(1, 0, 0)  # an empty cell in a row that has another cell
        self.assertEqual(matrix.stored_cells(), 1)
        matrix.set(1, 1, 0)
        self.assertEqual(matrix.stored_cells(), 0)
        self.assertEqual(matrix.right_multiply([1, 1]), [0, 0])

    def test_inputs_do_not_change(self):
        rows = [row[:] for row in ROWS]
        matrix = TwoWaySparseMatrix.from_rows(rows)
        vector = [1, 2, 3, 4]
        matrix.right_multiply(vector)
        matrix.left_multiply([1, 1, 1])
        self.assertEqual((rows, vector), (ROWS, [1, 2, 3, 4]))
        rows[0][0] = 99
        self.assertEqual(matrix.entries(), triples(ROWS))


class RandomTests(unittest.TestCase):
    def test_against_dense(self):
        rng = random.Random(76)
        for _ in range(500):
            m, k, n = rng.randint(1, 8), rng.randint(1, 8), rng.randint(1, 8)
            density = rng.choice([0.1, 0.4, 1.0])
            rows = random_rows(rng, m, k, density)
            other = random_rows(rng, k, n, density)
            right = [rng.randint(-3, 3) for _ in range(k)]
            left = [rng.randint(-3, 3) for _ in range(m)]
            shuffled = triples(rows)
            rng.shuffle(shuffled)
            for matrix in [cls(m, k, shuffled) for cls in CLASSES] + [editable(rows, k)]:
                for _ in range(2):  # a second call must give the same answer
                    self.assertEqual(matrix.right_multiply(right), dense_right(rows, right))
                    self.assertEqual(matrix.left_multiply(left), dense_left(rows, left, k))
            matrix = SparseMatrix(m, k, shuffled)
            flipped = matrix.transpose()
            self.assertEqual(flipped.entries(), triples([list(col) for col in zip(*rows)]))
            self.assertEqual(flipped.transpose().entries(), matrix.entries())
            product = matrix.multiply(SparseMatrix.from_rows(other))
            expected = [dense_left(other, row, n) for row in rows]
            self.assertEqual(product.entries(), triples(expected))
            self.assertEqual(product.shape, (m, n))

    def test_float_results_match_between_versions(self):
        rng = random.Random(7676)
        rows = [[rng.uniform(-1, 1) if rng.random() < 0.3 else 0 for _ in range(40)]
                for _ in range(30)]
        vector = [rng.choice([0, rng.uniform(-1, 1)]) for _ in range(30)]
        one, two = (cls.from_rows(rows).left_multiply(vector) for cls in CLASSES)
        self.assertEqual(one, two)  # both add the rows in the same order
        for got, want in zip(one, dense_left(rows, vector, 40)):
            self.assertAlmostEqual(got, want)


class AdversarialTests(unittest.TestCase):
    def test_one_full_row_and_one_full_column(self):
        # All other rows and columns are almost empty, and the triples arrive backward.
        m, n = 60, 40
        rows = [[(r + 2) * (c - 3) if r == 41 or c == 17 else 0 for c in range(n)] for r in range(m)]
        right, left = [c % 5 - 2 for c in range(n)], [r % 7 - 3 for r in range(m)]
        for matrix in [cls(m, n, reversed(triples(rows))) for cls in CLASSES] + [editable(rows, n)]:
            self.assertEqual(matrix.right_multiply(right), dense_right(rows, right))
            self.assertEqual(matrix.left_multiply(left), dense_left(rows, left, n))
        self.assertEqual(SparseMatrix(m, n, triples(rows)).entries(), triples(rows))

    def test_rules_of_products_and_transposes(self):
        rng = random.Random(767)
        for _ in range(100):
            m, k, n = rng.randint(0, 6), rng.randint(0, 6), rng.randint(0, 6)
            a = SparseMatrix(m, k, triples(random_rows(rng, m, k, 0.4)))
            b = SparseMatrix(k, n, triples(random_rows(rng, k, n, 0.4)))
            one = SparseMatrix(k, k, [(i, i, 1) for i in range(k)])
            product = a.multiply(b)
            self.assertEqual(a.multiply(one).entries(), a.entries())
            self.assertEqual(
                product.transpose().entries(), b.transpose().multiply(a.transpose()).entries()
            )
            vector = [rng.randint(-3, 3) for _ in range(n)]
            self.assertEqual(product.right_multiply(vector), a.right_multiply(b.right_multiply(vector)))


if __name__ == "__main__":
    unittest.main()

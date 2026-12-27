"""Tests for m069. They import only public names from solution."""

import copy
import random
import unittest

from solution import (
    SparseVector,
    compressed_rows_times_vector,
    multiply,
    multiply_entries,
)


def brute_product(a, b):
    """Textbook triple loop over every cell."""
    return [
        [sum(a[i][t] * b[t][j] for t in range(len(b))) for j in range(len(b[0]))]
        for i in range(len(a))
    ]


def random_matrix(rng, rows, cols, density):
    return [
        [rng.randint(-4, 4) if rng.random() < density else 0 for _ in range(cols)]
        for _ in range(rows)
    ]


def to_entries(matrix):
    return [(i, j, x) for i, row in enumerate(matrix) for j, x in enumerate(row) if x]


def to_compressed(matrix):
    starts, columns, values = [0], [], []
    for row in matrix:
        for j, x in enumerate(row):
            if x:
                columns.append(j)
                values.append(x)
        starts.append(len(values))
    return starts, columns, values


class MultiplyTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([[2, 0, 0], [0, 0, 3]], [[1, 0], [5, 6], [0, 4]], [[2, 0], [0, 12]]),
            ([[1, 2]], [[3], [4]], [[11]]),
            ([[1], [2]], [[3, 0, 4]], [[3, 0, 4], [6, 0, 8]]),
            ([[1, 1]], [[5], [-5]], [[0]]),
        ]
        for a, b, want in cases:
            with self.subTest(a=a, b=b):
                self.assertEqual(multiply(a, b), want)

    def test_single_cell_zero_and_identity(self):
        self.assertEqual(multiply([[3]], [[-7]]), [[-21]])
        self.assertEqual(multiply([[0, 0]], [[1, 2, 3], [4, 5, 6]]), [[0, 0, 0]])
        m = [[1, 0, 2], [0, 0, 0], [0, -3, 4]]
        eye = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
        self.assertEqual(multiply(m, eye), m)
        self.assertEqual(multiply(eye, m), m)

    def test_inputs_unchanged_and_rows_separate(self):
        a, b = [[0], [0]], [[1, 2]]
        before = copy.deepcopy((a, b))
        result = multiply(a, b)
        self.assertEqual((a, b), before)
        result[0][0] = 9
        self.assertEqual(result, [[9, 0], [0, 0]])

    def test_bad_shapes(self):
        good = [[1, 2], [3, 4]]
        for bad in ([], [[]], [[], []], [[1, 2], [3]], [[1], [2, 3]]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    multiply(bad, good)
                with self.assertRaises(ValueError):
                    multiply(good, bad)
        with self.assertRaises(ValueError):
            multiply([[1, 2, 3]], good)
        with self.assertRaises(ValueError):
            multiply([[1]], good)

    def test_random_against_brute_force(self):
        rng = random.Random(69)
        for _ in range(500):
            m, k, n = (rng.randint(1, 7) for _ in range(3))
            density = rng.choice([0.0, 0.1, 0.4, 1.0])
            a = random_matrix(rng, m, k, density)
            b = random_matrix(rng, k, n, density)
            self.assertEqual(multiply(a, b), brute_product(a, b))


class SparseVectorTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(SparseVector([1, 0, 0, 2, 3]).dot(SparseVector([0, 3, 0, 4, 0])), 8)
        self.assertEqual(SparseVector([0, 1]).dot(SparseVector([1, 0])), 0)
        self.assertEqual(SparseVector([0]).dot(SparseVector([0])), 0)
        self.assertEqual(SparseVector([1, 1]).dot(SparseVector([5, -5])), 0)

    def test_pairs_any_order_repeats_and_zeros(self):
        u = SparseVector.from_pairs(5, [(4, 2), (0, 1), (4, 3), (2, 0)])
        self.assertEqual(u.dot(SparseVector([10, 10, 10, 10, 100])), 510)
        cancelled = SparseVector.from_pairs(3, [(1, 5), (1, -5)])
        self.assertEqual(cancelled.dot(SparseVector([1, 1, 1])), 0)
        self.assertEqual(SparseVector.from_pairs(3, []).dot(SparseVector([1, 1, 1])), 0)

    def test_huge_length_and_uneven_counts(self):
        length = 10**12
        many = SparseVector.from_pairs(length, [(3 * i, i) for i in range(5000)])
        few = SparseVector.from_pairs(
            length, [(0, 7), (3, 2), (4, 100), (14997, 1), (length - 1, 9)]
        )
        self.assertEqual(few.dot(many), 2 + 4999)
        self.assertEqual(many.dot(few), 2 + 4999)
        self.assertEqual(few.dot(few), 49 + 4 + 10000 + 1 + 81)

    def test_errors(self):
        with self.assertRaises(ValueError):
            SparseVector([])
        with self.assertRaises(ValueError):
            SparseVector([1, 2]).dot(SparseVector([1, 2, 3]))
        for length in (0, -1, True, 2.0):
            with self.subTest(length=length), self.assertRaises(ValueError):
                SparseVector.from_pairs(length, [])
        for index in (-1, 3, True, 1.0):
            with self.subTest(index=index), self.assertRaises(ValueError):
                SparseVector.from_pairs(3, [(index, 1)])

    def test_random_against_brute_force(self):
        rng = random.Random(690)
        for _ in range(600):
            size = rng.randint(1, 60)
            u, v = (
                [rng.randint(-5, 5) if rng.random() < d else 0 for _ in range(size)]
                for d in (rng.choice([0.03, 0.5]), rng.choice([0.03, 1.0]))
            )
            pairs = [(i, x) for i, x in enumerate(v)]
            rng.shuffle(pairs)
            want = sum(x * y for x, y in zip(u, v))
            self.assertEqual(SparseVector(u).dot(SparseVector.from_pairs(size, pairs)), want)


class MultiplyEntriesTests(unittest.TestCase):
    def test_example(self):
        a = [(0, 0, 2), (1, 2, 3)]
        b = [(0, 0, 1), (1, 0, 5), (1, 1, 6), (2, 1, 4)]
        self.assertEqual(multiply_entries((2, 3), a, (3, 2), b), [(0, 0, 2), (1, 1, 12)])

    def test_cancel_repeat_zero_and_empty(self):
        self.assertEqual(
            multiply_entries((1, 2), [(0, 0, 1), (0, 1, 1)], (2, 1), [(0, 0, 5), (1, 0, -5)]), []
        )
        self.assertEqual(
            multiply_entries((1, 1), [(0, 0, 1), (0, 0, 2)], (1, 1), [(0, 0, 4), (0, 0, 0)]),
            [(0, 0, 12)],
        )
        self.assertEqual(multiply_entries((2, 2), [], (2, 2), [(0, 0, 1)]), [])

    def test_cancelled_input_positions_cause_no_products(self):
        products = []

        class Spy(int):
            def __add__(self, other):
                return Spy(int(self) + int(other))

            __radd__ = __add__

            def __mul__(self, other):
                products.append((int(self), int(other)))
                return int(self) * int(other)

            __rmul__ = __mul__

        size = 50
        a = [(i, 0, Spy(x)) for i in range(size) for x in (5, -5)] + [(0, 1, Spy(2))]
        b = [(0, j, Spy(x)) for j in range(size) for x in (3, -3)] + [(1, 7, Spy(4))]
        self.assertEqual(multiply_entries((size, 2), a, (2, size), b), [(0, 7, 8)])
        self.assertEqual(products, [(2, 4)])

    def test_products_cancel_in_one_cell_only(self):
        a = [(0, 0, 1), (0, 1, 1)]
        b = [(0, 0, 5), (1, 0, -5), (0, 1, 5), (1, 1, -4)]
        self.assertEqual(multiply_entries((1, 2), a, (2, 2), b), [(0, 1, 1)])

    def test_huge_dimensions(self):
        big = 10**9
        a = [(big - 1, 5, 2), (0, big - 1, 3)]
        b = [(big - 1, big - 1, 4), (5, 0, 6), (big - 1, 1, 1)]
        self.assertEqual(
            multiply_entries((big, big), a, (big, big), b),
            [(0, 1, 3), (0, big - 1, 12), (big - 1, 0, 12)],
        )

    def test_errors(self):
        with self.assertRaises(ValueError):
            multiply_entries((2, 3), [], (2, 3), [])
        for shape in ((0, 1), (1, 0), (-1, 1)):
            with self.subTest(shape=shape):
                with self.assertRaises(ValueError):
                    multiply_entries(shape, [], (shape[1], 1), [])
                with self.assertRaises(ValueError):
                    multiply_entries((1, shape[0]), [], shape, [])
        # Zero-valued entries still need a legal position.
        for bad in ((-1, 0, 1), (0, -1, 1), (2, 0, 1), (0, 3, 1), (True, 0, 1), (2, 0, 0)):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    multiply_entries((2, 3), [bad], (3, 1), [])
                with self.assertRaises(ValueError):
                    multiply_entries((1, 2), [], (2, 3), [bad])

    def test_random_against_brute_force(self):
        rng = random.Random(6900)
        for _ in range(500):
            m, k, n = (rng.randint(1, 7) for _ in range(3))
            a = random_matrix(rng, m, k, 0.4)
            b = random_matrix(rng, k, n, 0.4)
            a_entries, b_entries = to_entries(a), to_entries(b)
            rng.shuffle(a_entries)
            rng.shuffle(b_entries)
            self.assertEqual(
                multiply_entries((m, k), a_entries, (k, n), b_entries),
                to_entries(brute_product(a, b)),
            )


class CompressedRowsTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            compressed_rows_times_vector([0, 1, 1, 3], [1, 0, 2], [5, 2, 3], [1, 10, 100]),
            [50, 0, 302],
        )

    def test_empty_rows_and_repeated_columns(self):
        self.assertEqual(compressed_rows_times_vector([0, 0, 0], [], [], [7]), [0, 0])
        self.assertEqual(compressed_rows_times_vector([0, 3], [1, 0, 1], [2, 1, 3], [1, 10]), [51])

    def test_errors(self):
        bad_calls = [
            ([], [], [], [1]),
            ([0], [], [], [1]),
            ([0, 0], [], [], []),
            ([0, 1], [0], [], [1]),
            ([0, 1], [0], [1, 2], [1]),
            ([1, 1], [0], [1], [1]),
            ([0, 1], [0, 0], [1, 2], [1]),
            ([0, 2], [0], [1], [1]),
            ([0, 2, 1, 2], [0, 0], [1, 1], [1]),
            ([0, 1], [-1], [1], [1, 2]),
            ([0, 1], [2], [1], [1, 2]),
        ]
        for args in bad_calls:
            with self.subTest(args=args), self.assertRaises(ValueError):
                compressed_rows_times_vector(*args)

    def test_random_against_brute_force(self):
        rng = random.Random(69000)
        for _ in range(400):
            m, k = rng.randint(1, 8), rng.randint(1, 8)
            a = random_matrix(rng, m, k, 0.4)
            vector = [rng.randint(-9, 9) for _ in range(k)]
            want = [row[0] for row in brute_product(a, [[x] for x in vector])]
            self.assertEqual(compressed_rows_times_vector(*to_compressed(a), vector), want)


if __name__ == "__main__":
    unittest.main()

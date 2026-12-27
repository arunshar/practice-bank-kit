"""Tests for b044. Every import from the bank comes from the module solution."""

import copy
import random
import unittest

from solution import (
    CsrMatrix,
    count_multiplications,
    dense_to_csr,
    multiply,
    multiply_csr,
    multiply_triplets,
    multiply_vector,
    solve,
    sparse_dot,
)

SOURCE_A = [[1, 0, 0], [-1, 0, 3]]
SOURCE_B = [[7, 0, 0], [0, 0, 0], [0, 0, 1]]
SOURCE_C = [[7, 0, 0], [-7, 0, 3]]


def brute_multiply(a, b):
    """Apply the definition of the product, with no use of zeros."""
    return [
        [sum(a[i][t] * b[t][j] for t in range(len(b))) for j in range(len(b[0]))]
        for i in range(len(a))
    ]


def to_triplets(matrix):
    return [
        (i, j, value)
        for i, row in enumerate(matrix)
        for j, value in enumerate(row)
        if value
    ]


def to_csr(matrix):
    starts, columns, values = [0], [], []
    for row in matrix:
        columns += [j for j, value in enumerate(row) if value]
        values += [value for value in row if value]
        starts.append(len(columns))
    return CsrMatrix(len(matrix), len(matrix[0]), starts, columns, values)


def random_matrix(rng, rows, columns, density, limit=3):
    # Small values make cancellation to zero common.
    return [
        [
            rng.choice([-1, 1]) * rng.randint(1, limit)
            if rng.random() < density
            else 0
            for _ in range(columns)
        ]
        for _ in range(rows)
    ]


class CountingInt(int):
    """An int that counts the multiplications it takes part in."""

    count = 0

    def __mul__(self, other):
        CountingInt.count += 1
        return int(self) * int(other)

    __rmul__ = __mul__


class BaseExamples(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(multiply(SOURCE_A, SOURCE_B), SOURCE_C)

    def test_one_by_one(self):
        self.assertEqual(multiply([[-3]], [[4]]), [[-12]])

    def test_all_zero_matrix(self):
        self.assertEqual(multiply([[0, 0]], [[1, 2, 3], [4, 5, 6]]), [[0, 0, 0]])
        self.assertEqual(multiply([[1, 2]], [[0, 0, 0], [0, 0, 0]]), [[0, 0, 0]])

    def test_products_cancel_to_zero(self):
        self.assertEqual(multiply([[1, 1]], [[5], [-5]]), [[0]])

    def test_row_times_column_and_column_times_row(self):
        self.assertEqual(multiply([[1, 0, 2]], [[3], [9], [4]]), [[11]])
        self.assertEqual(
            multiply([[1], [0], [2]], [[3, 0, 4]]), [[3, 0, 4], [0, 0, 0], [6, 0, 8]]
        )

    def test_dense_input(self):
        self.assertEqual(multiply([[1, 2], [3, 4]], [[5, 6], [7, 8]]), [[19, 22], [43, 50]])

    def test_last_row_and_last_column_are_used(self):
        self.assertEqual(multiply([[0, 0], [0, 2]], [[0, 0], [0, 3]]), [[0, 0], [0, 6]])


class BaseRules(unittest.TestCase):
    def test_largest_values_at_the_size_limit(self):
        a = [[-10**4] * 200]
        b = [[10**4] for _ in range(200)]
        # The result does not fit in a signed 32-bit integer.
        self.assertEqual(multiply(a, b), [[-2 * 10**10]])

    def test_input_is_unchanged_and_output_rows_are_separate(self):
        a, b = copy.deepcopy(SOURCE_A), copy.deepcopy(SOURCE_B)
        product = multiply(a, b)
        self.assertEqual((a, b), (SOURCE_A, SOURCE_B))
        product[0][1] = 99
        self.assertEqual(product[1], [-7, 0, 3])
        self.assertEqual((a, b), (SOURCE_A, SOURCE_B))

    def test_inner_size_mismatch(self):
        for b in ([[1]], [[1], [2], [3]]):
            with self.assertRaises(ValueError):
                multiply([[1, 2]], b)

    def test_empty_matrix(self):
        for bad in ([], [[]], [[], []]):
            with self.assertRaises(ValueError):
                multiply(bad, [[1]])
            with self.assertRaises(ValueError):
                multiply([[1]], bad)

    def test_ragged_matrix(self):
        with self.assertRaises(ValueError):
            multiply([[1, 2], [3]], [[1], [2]])
        with self.assertRaises(ValueError):
            multiply([[1, 2]], [[1], [2, 3]])

    def test_entries_must_be_integers(self):
        for bad in (1.0, "1", None, True):
            with self.assertRaises(ValueError):
                multiply([[bad]], [[1]])
            with self.assertRaises(ValueError):
                multiply([[1]], [[bad]])

    def test_rows_must_be_lists(self):
        for bad in (5, None, [1, 2], [[1], 2]):
            with self.assertRaises(ValueError):
                multiply(bad, [[1]])

    def test_zeros_are_not_multiplied(self):
        # Column 0 of a has 2 nonzeros and row 0 of b has 1. Column 2 of a has
        # 1 nonzero and row 2 of b has 1. The work is 2 * 1 + 1 * 1 = 3.
        a = [[CountingInt(value) for value in row] for row in SOURCE_A]
        b = [[CountingInt(value) for value in row] for row in SOURCE_B]
        CountingInt.count = 0
        self.assertEqual(multiply(a, b), SOURCE_C)
        self.assertEqual(CountingInt.count, 3)

    def test_random_against_brute_force(self):
        rng = random.Random(44)
        for _ in range(1500):
            m, k, n = (rng.randint(1, 7) for _ in range(3))
            a = random_matrix(rng, m, k, rng.choice([0, 0.1, 0.3, 1]))
            b = random_matrix(rng, k, n, rng.choice([0, 0.1, 0.3, 1]))
            self.assertEqual(multiply(a, b), brute_multiply(a, b))

    def test_full_size_sparse_input(self):
        rng = random.Random(45)
        a = random_matrix(rng, 200, 200, 0.02, 10**4)
        b = random_matrix(rng, 200, 200, 0.02, 10**4)
        self.assertEqual(multiply(a, b), brute_multiply(a, b))


class TripletVariant(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            multiply_triplets(
                [(1, 2, 3), (0, 0, 1), (1, 0, -1)], [(2, 2, 1), (0, 0, 7)], (2, 3, 3)
            ),
            [(0, 0, 7), (1, 0, -7), (1, 2, 3)],
        )

    def test_repeated_cells_are_added(self):
        self.assertEqual(
            multiply_triplets([(0, 0, 2), (0, 0, 3)], [(0, 0, 4), (0, 0, -1)], (1, 1, 1)),
            [(0, 0, 15)],
        )
        # The two entries of a add up to zero, so nothing is left.
        self.assertEqual(
            multiply_triplets([(0, 0, 2), (0, 0, -2)], [(0, 0, 4)], (1, 1, 1)), []
        )

    def test_cancelled_and_stored_zeros_are_dropped(self):
        self.assertEqual(
            multiply_triplets([(0, 0, 1), (0, 1, 1)], [(0, 0, 5), (1, 0, -5)], (1, 2, 1)), []
        )
        self.assertEqual(multiply_triplets([(0, 0, 0)], [(0, 0, 5)], (1, 1, 1)), [])

    def test_split_cells_against_brute_force(self):
        # Each cell arrives as several shuffled parts, and some parts cancel.
        rng = random.Random(51)
        for _ in range(500):
            m, k, n = (rng.randint(1, 4) for _ in range(3))
            a = random_matrix(rng, m, k, 0.6)
            b = random_matrix(rng, k, n, 0.6)
            parts = []
            for matrix in (a, b):
                entries = []
                for i, row in enumerate(matrix):
                    for j, value in enumerate(row):
                        noise = rng.randint(-2, 2)
                        entries += [(i, j, noise), (i, j, value), (i, j, -noise)]
                rng.shuffle(entries)
                parts.append(entries)
            self.assertEqual(
                multiply_triplets(parts[0], parts[1], (m, k, n)),
                to_triplets(brute_multiply(a, b)),
            )

    def test_no_entries_and_zero_sizes(self):
        self.assertEqual(multiply_triplets([], [(0, 0, 1)], (2, 2, 2)), [])
        self.assertEqual(multiply_triplets([], [], (0, 0, 0)), [])

    def test_huge_shape_needs_no_dense_storage(self):
        size = 10**12
        last = size - 1
        self.assertEqual(
            multiply_triplets([(last, last, 2)], [(last, last, 3)], (size, size, size)),
            [(last, last, 6)],
        )

    def test_bad_indices(self):
        shape = (2, 3, 4)
        for bad in ((-1, 0, 1), (2, 0, 1), (0, -1, 1), (0, 3, 1), (True, 0, 1), (0.0, 0, 1)):
            with self.assertRaises(ValueError):
                multiply_triplets([bad], [], shape)
        for bad in ((-1, 0, 1), (3, 0, 1), (0, -1, 1), (0, 4, 1)):
            with self.assertRaises(ValueError):
                multiply_triplets([], [bad], shape)

    def test_bad_values_and_shapes(self):
        for bad in ((0, 0, 1.5), (0, 0), (0, 0, 1, 1)):
            with self.assertRaises(ValueError):
                multiply_triplets([bad], [], (1, 1, 1))
        for shape in ((-1, 1, 1), (1, -1, 1), (1, 1, -1), (1, 1), (1, 1, 1.0)):
            with self.assertRaises(ValueError):
                multiply_triplets([], [], shape)

    def test_random_against_brute_force(self):
        rng = random.Random(46)
        for _ in range(800):
            m, k, n = (rng.randint(1, 6) for _ in range(3))
            a = random_matrix(rng, m, k, rng.choice([0.1, 0.4, 1]))
            b = random_matrix(rng, k, n, rng.choice([0.1, 0.4, 1]))
            a_entries, b_entries = to_triplets(a), to_triplets(b)
            rng.shuffle(a_entries)
            rng.shuffle(b_entries)
            self.assertEqual(
                multiply_triplets(a_entries, b_entries, (m, k, n)),
                to_triplets(brute_multiply(a, b)),
            )


class CsrVariant(unittest.TestCase):
    def test_dense_to_csr(self):
        self.assertEqual(
            dense_to_csr([[0, 5, 0], [0, 0, 0], [-1, 0, 2]]),
            CsrMatrix(3, 3, [0, 1, 1, 3], [1, 0, 2], [5, -1, 2]),
        )
        with self.assertRaises(ValueError):
            dense_to_csr([[1, 2], [3]])

    def test_source_example(self):
        self.assertEqual(
            multiply_csr(to_csr(SOURCE_A), to_csr(SOURCE_B)),
            CsrMatrix(2, 3, [0, 1, 3], [0, 0, 2], [7, -7, 3]),
        )

    def test_cancelled_and_stored_zeros_are_dropped(self):
        a = CsrMatrix(1, 2, [0, 2], [0, 1], [1, 1])
        b = CsrMatrix(2, 2, [0, 2, 3], [0, 1, 0], [5, 0, -5])
        self.assertEqual(multiply_csr(a, b), CsrMatrix(1, 2, [0, 0], [], []))
        stored_zero = CsrMatrix(1, 2, [0, 1], [0], [0])
        self.assertEqual(multiply_csr(stored_zero, b), CsrMatrix(1, 2, [0, 0], [], []))

    def test_zero_sizes(self):
        a = CsrMatrix(2, 0, [0, 0, 0], [], [])
        b = CsrMatrix(0, 3, [0], [], [])
        self.assertEqual(multiply_csr(a, b), CsrMatrix(2, 3, [0, 0, 0], [], []))

    def test_inner_size_mismatch(self):
        with self.assertRaises(ValueError):
            multiply_csr(to_csr([[1, 2]]), to_csr([[1]]))

    def test_malformed_matrices(self):
        good = CsrMatrix(2, 2, [0, 1, 2], [0, 1], [1, 1])
        bad_matrices = [
            good._replace(columns=[-1, 1]),  # Negative column.
            good._replace(columns=[0, 2]),  # Column equal to the width.
            good._replace(values=[1]),  # Lengths differ.
            good._replace(values=[1, 1.5]),  # Value is not an integer.
            good._replace(row_starts=[0, 2]),  # One start is missing.
            good._replace(row_starts=[1, 1, 2]),  # First start is not 0.
            good._replace(row_starts=[0, 1, 1]),  # Last start is too small.
            good._replace(row_starts=[0, 3, 2]),  # Starts decrease.
            good._replace(row_starts=[0, -1, 2]),  # Negative start.
            good._replace(row_starts=[0, 0, 2], columns=[1, 0]),  # Unsorted.
            good._replace(row_starts=[0, 0, 2], columns=[1, 1]),  # Repeated.
            good._replace(row_count=-1),
            good._replace(column_count=-1),
        ]
        for bad in bad_matrices:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    multiply_csr(bad, good)
                with self.assertRaises(ValueError):
                    multiply_csr(good, bad)
                with self.assertRaises(ValueError):
                    multiply_vector(bad, [1, 1])

    def test_random_against_brute_force(self):
        rng = random.Random(47)
        for _ in range(800):
            m, k, n = (rng.randint(1, 6) for _ in range(3))
            a = random_matrix(rng, m, k, rng.choice([0.1, 0.4, 1]))
            b = random_matrix(rng, k, n, rng.choice([0.1, 0.4, 1]))
            self.assertEqual(dense_to_csr(a), to_csr(a))
            self.assertEqual(
                multiply_csr(to_csr(a), to_csr(b)), to_csr(brute_multiply(a, b))
            )


class DotVariant(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(sparse_dot([(0, 2), (3, 4)], [(1, 9), (3, -5)]), -20)
        self.assertEqual(sparse_dot([(0, 1), (5, 2)], [(0, 3), (5, 4)]), 11)

    def test_stored_zeros_are_accepted(self):
        self.assertEqual(sparse_dot([(0, 0), (2, 3)], [(0, 5), (2, 0)]), 0)
        self.assertEqual(sparse_dot([(0, 0), (2, 3)], [(0, 5), (2, 4)]), 12)

    def test_empty_and_disjoint(self):
        self.assertEqual(sparse_dot([], [(0, 1)]), 0)
        self.assertEqual(sparse_dot([(0, 1)], []), 0)
        self.assertEqual(sparse_dot([(0, 1), (2, 1)], [(1, 1), (3, 1)]), 0)

    def test_bad_vectors(self):
        for bad in ([(-1, 1)], [(1, 1), (1, 1)], [(2, 1), (1, 1)], [(0, 1.5)], [(0,)]):
            with self.assertRaises(ValueError):
                sparse_dot(bad, [(1, 1)])
            with self.assertRaises(ValueError):
                sparse_dot([(1, 1)], bad)

    def test_random_against_brute_force(self):
        rng = random.Random(48)
        for _ in range(1000):
            size = rng.randint(1, 12)
            u = random_matrix(rng, 1, size, rng.choice([0.2, 0.6, 1]))[0]
            v = random_matrix(rng, 1, size, rng.choice([0.2, 0.6, 1]))[0]
            self.assertEqual(
                sparse_dot(
                    [(i, x) for i, x in enumerate(u) if x],
                    [(i, x) for i, x in enumerate(v) if x],
                ),
                sum(x * y for x, y in zip(u, v)),
            )


class FollowUps(unittest.TestCase):
    def test_vector(self):
        self.assertEqual(multiply_vector(to_csr(SOURCE_A), [2, 5, 4]), [2, 10])
        self.assertEqual(multiply_vector(to_csr([[0, 0], [0, 3]]), [7, 1]), [0, 3])
        for bad in ([1], [1, 2, 3], [1, 2.5]):
            with self.assertRaises(ValueError):
                multiply_vector(to_csr([[1, 2]]), bad)

    def test_vector_random(self):
        rng = random.Random(49)
        for _ in range(500):
            m, k = rng.randint(1, 7), rng.randint(1, 7)
            a = random_matrix(rng, m, k, 0.4)
            vector = [rng.randint(-4, 4) for _ in range(k)]
            expected = [row[0] for row in brute_multiply(a, [[x] for x in vector])]
            self.assertEqual(multiply_vector(to_csr(a), vector), expected)

    def test_count_examples(self):
        self.assertEqual(count_multiplications(SOURCE_A, SOURCE_B), 3)
        self.assertEqual(count_multiplications([[1, 1]] * 3, [[1] * 4] * 2), 24)
        self.assertEqual(count_multiplications([[1, 0]], [[0, 0], [5, 5]]), 0)
        with self.assertRaises(ValueError):
            count_multiplications([[1, 2]], [[1]])

    def test_count_matches_the_real_work(self):
        rng = random.Random(50)
        for _ in range(200):
            m, k, n = (rng.randint(1, 6) for _ in range(3))
            a = random_matrix(rng, m, k, 0.4)
            b = random_matrix(rng, k, n, 0.4)
            CountingInt.count = 0
            multiply([[CountingInt(x) for x in row] for row in a], b)
            self.assertEqual(count_multiplications(a, b), CountingInt.count)


class JsonFormat(unittest.TestCase):
    def test_source_example(self):
        text = '{"A":[[1,0,0],[-1,0,3]],"B":[[7,0,0],[0,0,0],[0,0,1]]}'
        self.assertEqual(solve(text), "[[7,0,0],[-7,0,3]]")

    def test_bad_text(self):
        for bad in (
            '{"A":[[NaN]],"B":[[1]]}',
            '{"A":[[[1]]],"B":[[1]]}',
            "",
            "{",
            "[]",
            "3",
            '{"A":[[1]]}',
            '{"B":[[1]]}',
            '{"A":[[1.0]],"B":[[1]]}',
            '{"A":[[true]],"B":[[1]]}',
            '{"A":5,"B":[[1]]}',
            '{"A":[[1,2]],"B":[[1]]}',
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                solve(bad)

    def test_very_deep_nesting(self):
        # The JSON parser recurses, so it raises RecursionError on this text.
        for bad in ("[" * 200000, '{"A":' + "[" * 200000):
            with self.assertRaises(ValueError):
                solve(bad)


if __name__ == "__main__":
    unittest.main()

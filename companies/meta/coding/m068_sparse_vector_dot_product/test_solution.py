import random
import time
import unittest

from solution import SparseVector, TupleVector, multiply_matrices

# (nums1, nums2, expected). The first row comes from the source.
EXAMPLES = [
    ([1, 0, 0, 2, 3], [0, 3, 0, 4, 0], 8),
    ([0, 1, 0, 0], [5, 0, 0, 7], 0),
    ([-2, 0, 3], [4, 9, 5], 7),
    ([0, 0], [0, 0], 0),
    ([6], [-7], -42),
    ([], [], 0),
]


def brute_dot(a, b):
    total = 0
    for i in range(len(a)):
        total += a[i] * b[i]
    return total


def brute_matmul(a, b):
    return [
        [sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
        for i in range(len(a))
    ]


def random_vector(rng, length, density):
    return [
        rng.randint(-10_000, 10_000) if rng.random() < density else 0
        for _ in range(length)
    ]


class SparseVectorTest(unittest.TestCase):
    def test_examples_both_orders(self):
        for a, b, expected in EXAMPLES:
            with self.subTest(a=a, b=b):
                self.assertEqual(SparseVector(a).dot_product(SparseVector(b)), expected)
                self.assertEqual(SparseVector(b).dot_product(SparseVector(a)), expected)

    def test_dense_examples(self):
        for a, b, expected in EXAMPLES:
            with self.subTest(a=a, b=b):
                self.assertEqual(SparseVector(a).dot_product_dense(b), expected)
                self.assertEqual(SparseVector(b).dot_product_dense(a), expected)

    def test_length_mismatch(self):
        v = SparseVector([1, 0, 2])
        for other in ([1, 0], [1, 0, 2, 0], []):
            with self.subTest(other=other):
                with self.assertRaises(ValueError):
                    v.dot_product(SparseVector(other))
                with self.assertRaises(ValueError):
                    v.dot_product_dense(other)

    def test_dot_with_itself(self):
        v = SparseVector([3, 0, -4])
        self.assertEqual(v.dot_product(v), 25)

    def test_shared_positions_can_cancel(self):
        a, b = [2, 0, -3, 1], [3, 9, 2, 0]
        self.assertEqual(SparseVector(a).dot_product(SparseVector(b)), 0)
        self.assertEqual(SparseVector(a).dot_product_dense(b), 0)
        self.assertEqual(
            TupleVector.from_dense(a).dot_product(TupleVector.from_dense(b)), 0
        )

    def test_later_edits_do_not_matter(self):
        nums = [1, 0, 2]
        v = SparseVector(nums)
        nums[0] = 100
        nums.append(5)
        self.assertEqual(v.dot_product(SparseVector([1, 1, 1])), 3)

    def test_largest_values(self):
        n = 100_000
        v = SparseVector([10_000] * n)
        w = SparseVector([-10_000] * n)
        self.assertEqual(v.dot_product(w), -(10**13))

    def test_random_against_brute_force(self):
        rng = random.Random(68)
        for _ in range(1500):
            n = rng.randint(1, 40)
            a = random_vector(rng, n, rng.choice([0.0, 0.1, 0.5, 1.0]))
            b = random_vector(rng, n, rng.choice([0.0, 0.1, 0.5, 1.0]))
            expected = brute_dot(a, b)
            self.assertEqual(SparseVector(a).dot_product(SparseVector(b)), expected)
            self.assertEqual(SparseVector(a).dot_product_dense(b), expected)

    def test_few_nonzeros_are_fast(self):
        n = 100_000
        few = SparseVector([0] * (n - 1) + [2])
        dense = list(range(n))
        full = SparseVector(dense)
        start = time.perf_counter()
        for _ in range(500):
            self.assertEqual(few.dot_product(full), 2 * (n - 1))
            self.assertEqual(full.dot_product(few), 2 * (n - 1))
            self.assertEqual(few.dot_product_dense(dense), 2 * (n - 1))
        self.assertLess(time.perf_counter() - start, 1.0)


class TupleVectorTest(unittest.TestCase):
    def test_examples_both_orders(self):
        for a, b, expected in EXAMPLES:
            with self.subTest(a=a, b=b):
                v, w = TupleVector.from_dense(a), TupleVector.from_dense(b)
                self.assertEqual(v.dot_product(w), expected)
                self.assertEqual(w.dot_product(v), expected)

    def test_pairs_are_sorted_and_zeros_dropped(self):
        v = TupleVector(6, [(5, 1), (0, -2), (3, 0), (2, 7)])
        self.assertEqual(v.pairs, ((0, -2), (2, 7), (5, 1)))
        self.assertEqual(TupleVector.from_dense([-2, 0, 7, 0, 0, 1]).pairs, v.pairs)

    def test_unsorted_pairs_give_right_answer(self):
        v = TupleVector(5, [(4, 3), (0, 1), (3, 2)])
        w = TupleVector(5, [(3, 4), (1, 3)])
        self.assertEqual(v.dot_product(w), 8)

    def test_bad_indices(self):
        for pairs in (
            [(-1, 5)],
            [(3, 5)],
            [(1, 5), (1, 6)],
            [(1, 5), (0, 2), (1, 0)],
            [(-1, 0)],
            [(True, 5)],
            [(1.0, 5)],
            [("1", 5)],
        ):
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                TupleVector(3, pairs)

    def test_bad_lengths(self):
        for length in (-1, 2.0, True, None):
            with self.subTest(length=length), self.assertRaises(ValueError):
                TupleVector(length, [])

    def test_length_mismatch(self):
        with self.assertRaises(ValueError):
            TupleVector(3, [(0, 1)]).dot_product(TupleVector(4, [(0, 1)]))

    def test_one_nonzero_at_every_position(self):
        # The long vector holds the odd positions, so hits and misses alternate.
        n = 65
        long = TupleVector(n, [(i, i + 1) for i in range(1, n, 2)])
        for i in range(n):
            with self.subTest(i=i):
                one = TupleVector(n, [(i, 3)])
                expected = 3 * (i + 1) if i % 2 else 0
                self.assertEqual(one.dot_product(long), expected)
                self.assertEqual(long.dot_product(one), expected)

    def test_neighboring_and_last_matches(self):
        long = TupleVector(200, [(i, 1) for i in range(200)])
        short = TupleVector(200, [(0, 1), (1, 10), (2, 100), (198, 1000), (199, 10_000)])
        self.assertEqual(short.dot_product(long), 11_111)

    def test_short_list_outside_the_range_of_the_long_list(self):
        long = TupleVector(1000, [(i, 1) for i in range(400, 600)])
        for pairs, expected in (
            ([(0, 5), (399, 5)], 0),
            ([(600, 5), (999, 5)], 0),
            ([(399, 5), (400, 7), (599, 11), (600, 5)], 18),
        ):
            with self.subTest(pairs=pairs):
                short = TupleVector(1000, pairs)
                self.assertEqual(short.dot_product(long), expected)
                self.assertEqual(long.dot_product(short), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(1570)
        for _ in range(1500):
            n = rng.randint(1, 120)
            a = random_vector(rng, n, rng.choice([0.0, 0.03, 0.3, 1.0]))
            b = random_vector(rng, n, rng.choice([0.0, 0.03, 0.3, 1.0]))
            v, w = TupleVector.from_dense(a), TupleVector.from_dense(b)
            self.assertEqual(v.dot_product(w), brute_dot(a, b))

    def test_few_nonzeros_are_fast(self):
        n = 100_000
        full = TupleVector.from_dense([1] * n)
        few = TupleVector(n, [(n - 1, 2)])
        start = time.perf_counter()
        for _ in range(500):
            self.assertEqual(few.dot_product(full), 2)
            self.assertEqual(full.dot_product(few), 2)
        self.assertLess(time.perf_counter() - start, 1.0)


class MultiplyMatricesTest(unittest.TestCase):
    def test_example(self):
        a = [[1, 0, 0], [-1, 0, 3]]
        b = [[7, 0, 0], [0, 0, 0], [0, 0, 1]]
        self.assertEqual(multiply_matrices(a, b), [[7, 0, 0], [-7, 0, 3]])

    def test_vector_shapes(self):
        row, column = [[1, 0, 2]], [[3], [4], [5]]
        self.assertEqual(multiply_matrices(row, column), [[13]])
        self.assertEqual(
            multiply_matrices(column, row), [[3, 0, 6], [4, 0, 8], [5, 0, 10]]
        )

    def test_result_rows_are_separate_lists(self):
        result = multiply_matrices([[0], [0]], [[0, 0]])
        self.assertEqual(result, [[0, 0], [0, 0]])
        result[0][0] = 9
        self.assertEqual(result[1], [0, 0])

    def test_bad_shapes(self):
        good = [[1, 2], [3, 4]]
        for a, b in (
            ([], good),
            (good, []),
            ([[]], good),
            (good, [[], []]),
            ([[1, 2], [3]], good),
            (good, [[1, 2], [3]]),
            ([[1, 2, 3]], good),
            ([[1]], good),
        ):
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                multiply_matrices(a, b)

    def test_random_against_brute_force(self):
        rng = random.Random(311)
        for _ in range(300):
            m, k, n = (rng.randint(1, 7) for _ in range(3))
            a = [random_vector(rng, k, 0.3) for _ in range(m)]
            b = [random_vector(rng, n, 0.3) for _ in range(k)]
            self.assertEqual(multiply_matrices(a, b), brute_matmul(a, b))


if __name__ == "__main__":
    unittest.main()

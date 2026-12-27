"""Tests for m070: dot product of run-length encoded vectors."""
import random
import time
import unittest

from solution import (
    RunLengthVector,
    dot_product_runs,
    dot_product_with_list,
    elementwise_product_runs,
)

A_LIST, A_RUNS = [1, 1, 1, 2, 2, 3], [(3, 1), (2, 2), (1, 3)]
B_LIST, B_RUNS = [4, 4, 5, 5, 5, 0], [(2, 4), (3, 5), (1, 0)]
TRILLION = 10**12

BAD_RUNS = [
    [(0, 1)],
    [(-1, 1)],
    [(2, 1), (0, 5)],
    [(3, 1), (-1, 5)],  # the counts still add up to 2
    [(1.0, 1)],
    [(True, 1)],
    [("1", 1)],
    [(1, 1.5)],
    [(1, None)],
    [(1, False)],
    [(1,)],
    [(1, 2, 3)],
    [5],
]


def expand(runs):
    return [value for count, value in runs for _ in range(count)]


def compress(values):
    """Encode by scanning ahead, separately from the code under test."""
    runs, i = [], 0
    while i < len(values):
        j = i
        while j < len(values) and values[j] == values[i]:
            j += 1
        runs.append((j - i, values[i]))
        i = j
    return runs


def brute_dot(x, y):
    assert len(x) == len(y)
    return sum(a * b for a, b in zip(x, y))


def random_runs(rng, length):
    """Random runs of a given total length. Equal neighbors are possible."""
    runs = []
    while length:
        count = rng.randint(1, min(length, 6))
        runs.append((count, rng.randint(-3, 3)))
        length -= count
    return runs


class DotProductRunsTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(dot_product_runs(A_RUNS, B_RUNS), 33)
        self.assertEqual(dot_product_runs([(2, 0), (3, 7)], [(4, 1), (1, -1)]), 7)
        self.assertEqual(dot_product_runs([(2, 3), (2, 3)], [(4, 5)]), 60)
        self.assertEqual(dot_product_runs([], []), 0)

    def test_huge_counts(self):
        got = dot_product_runs([(TRILLION, 2)], [(TRILLION - 1, 3), (1, -5)])
        self.assertEqual(got, 5999999999984)

    def test_single_entry_and_aligned_runs(self):
        self.assertEqual(dot_product_runs([(1, -4)], [(1, 6)]), -24)
        self.assertEqual(dot_product_runs([(2, 1), (3, 2)], [(2, 10), (3, 100)]), 620)

    def test_last_entry_counts(self):
        self.assertEqual(dot_product_runs([(5, 0), (1, 9)], [(5, 8), (1, 7)]), 63)

    def test_different_lengths(self):
        for x, y in [([(3, 1)], [(2, 1)]), ([], [(1, 0)]), ([(2, 1), (1, 1)], [(2, 1)])]:
            with self.subTest(x=x, y=y):
                self.assertRaises(ValueError, dot_product_runs, x, y)
                self.assertRaises(ValueError, dot_product_runs, y, x)

    def test_bad_runs(self):
        for bad in BAD_RUNS:
            with self.subTest(bad=bad):
                self.assertRaises(ValueError, dot_product_runs, bad, [(1, 1)])
                self.assertRaises(ValueError, dot_product_runs, [(2, 1)], bad)
                self.assertRaises(ValueError, dot_product_runs, bad, bad)

    def test_generators_are_rejected(self):
        # The code reads the runs twice, so a generator could give a silent 0.
        vector = RunLengthVector(A_LIST)
        for call in (
            lambda: dot_product_runs(iter(A_RUNS), B_RUNS),
            lambda: dot_product_runs(A_RUNS, iter(B_RUNS)),
            lambda: elementwise_product_runs(iter(A_RUNS), B_RUNS),
            lambda: dot_product_with_list(iter(A_RUNS), B_LIST),
            lambda: RunLengthVector.from_runs(iter(A_RUNS)),
            lambda: vector.dot_with_few_runs(iter(B_RUNS)),
        ):
            self.assertRaises(ValueError, call)

    def test_runs_that_end_together_in_the_middle(self):
        x = [(2, 1), (1, 2), (3, -1), (1, 4)]
        y = [(1, 5), (1, 6), (4, 2), (1, -3)]
        self.assertEqual(dot_product_runs(x, y), 5 + 6 + 4 - 6 - 12)
        self.assertEqual(dot_product_runs(y, x), 5 + 6 + 4 - 6 - 12)

    def test_inputs_are_not_changed(self):
        x, y = list(A_RUNS), list(B_RUNS)
        dot_product_runs(x, y)
        elementwise_product_runs(x, y)
        self.assertEqual((x, y), (A_RUNS, B_RUNS))

    def test_many_runs(self):
        n = 100_000
        x = [(2, 1)] * n
        y = [(1, 1)] + [(2, 3)] * (n - 1) + [(1, 1)]
        self.assertEqual(dot_product_runs(x, y), 2 + 6 * (n - 1))


class VariantTests(unittest.TestCase):
    def test_plain_list(self):
        self.assertEqual(dot_product_with_list(A_RUNS, B_LIST), 33)
        self.assertEqual(dot_product_with_list(B_RUNS, A_LIST), 33)
        self.assertEqual(dot_product_with_list([], []), 0)

    def test_plain_list_errors(self):
        for runs, values in [([(3, 1)], [1, 1]), ([(1, 1)], [1, 1]), ([(1, 1)], [1.5]),
                             ([(1, 0)], [None]), ([(1, 1)], [True])]:
            with self.subTest(runs=runs, values=values):
                self.assertRaises(ValueError, dot_product_with_list, runs, values)
        for bad in BAD_RUNS:
            with self.subTest(bad=bad):
                self.assertRaises(ValueError, dot_product_with_list, bad, [1, 1])

    def test_elementwise(self):
        self.assertEqual(elementwise_product_runs(A_RUNS, B_RUNS),
                         [(2, 4), (1, 5), (2, 10), (1, 0)])
        self.assertEqual(elementwise_product_runs([], []), [])

    def test_elementwise_merges_equal_products(self):
        self.assertEqual(elementwise_product_runs([(1, 2), (1, 3)], [(1, 3), (1, 2)]), [(2, 6)])
        self.assertEqual(elementwise_product_runs([(2, 0), (2, 5)], [(3, 9), (1, 0)]),
                         [(2, 0), (1, 45), (1, 0)])

    def test_elementwise_errors(self):
        self.assertRaises(ValueError, elementwise_product_runs, [(3, 1)], [(2, 1)])
        for bad in BAD_RUNS:
            with self.subTest(bad=bad):
                self.assertRaises(ValueError, elementwise_product_runs, bad, bad)


class RunLengthVectorTests(unittest.TestCase):
    def test_encoding(self):
        vector = RunLengthVector(A_LIST)
        self.assertEqual(vector.runs(), A_RUNS)
        self.assertEqual(vector.length(), 6)
        self.assertEqual(vector.dot(RunLengthVector(B_LIST)), 33)

    def test_empty(self):
        empty = RunLengthVector([])
        self.assertEqual((empty.runs(), empty.length()), ([], 0))
        self.assertEqual(empty.dot(RunLengthVector.from_runs([])), 0)
        self.assertEqual(empty.range_sum(0, 0), 0)
        self.assertEqual(empty.dot_with_few_runs([]), 0)

    def test_from_runs_merges_equal_neighbors(self):
        vector = RunLengthVector.from_runs([(2, 3), (4, 3), (1, 0)])
        self.assertEqual(vector.runs(), [(6, 3), (1, 0)])

    def test_runs_returns_a_copy(self):
        vector = RunLengthVector(A_LIST)
        vector.runs().clear()
        self.assertEqual(vector.runs(), A_RUNS)

    def test_source_runs_can_change_later(self):
        source = [(2, 5)]
        vector = RunLengthVector.from_runs(source)
        source.append((1, 1))
        self.assertEqual((vector.length(), vector.runs()), (2, [(2, 5)]))

    def test_errors(self):
        for bad in BAD_RUNS:
            with self.subTest(bad=bad):
                self.assertRaises(ValueError, RunLengthVector.from_runs, bad)
                self.assertRaises(ValueError, RunLengthVector([1, 1]).dot_with_few_runs, bad)
        for values in ([1.0], ["1"], [None], [1, True]):
            with self.subTest(values=values):
                self.assertRaises(ValueError, RunLengthVector, values)
        vector = RunLengthVector(A_LIST)
        self.assertRaises(ValueError, vector.dot, RunLengthVector([1]))
        self.assertRaises(ValueError, vector.dot, A_RUNS)
        self.assertRaises(ValueError, vector.dot_with_few_runs, [(5, 1)])
        self.assertRaises(ValueError, vector.dot_with_few_runs, [(7, 0)])

    def test_every_range(self):
        vector = RunLengthVector(A_LIST)
        self.assertEqual(vector.range_sum(1, 5), 6)
        for start in range(7):
            for stop in range(start, 7):
                self.assertEqual(vector.range_sum(start, stop), sum(A_LIST[start:stop]))

    def test_bad_ranges(self):
        vector = RunLengthVector(A_LIST)
        for start, stop in [(-1, 2), (-2, -1), (0, 7), (7, 7), (3, 2), (0, 1.0), (False, 1), (0, True)]:
            with self.subTest(start=start, stop=stop):
                self.assertRaises(ValueError, vector.range_sum, start, stop)

    def test_many_small_queries_are_cheap(self):
        # Reading all 100,000 runs for each query would take minutes.
        n = 100_000
        vector = RunLengthVector([k % 7 for k in range(n)])
        began = time.perf_counter()
        for k in range(1, 5001):
            query = [(k, 0), (1, 2), (n - k - 1, 0)]
            self.assertEqual(vector.dot_with_few_runs(query), 2 * (k % 7))
        self.assertLess(time.perf_counter() - began, 5)

    def test_huge_counts(self):
        vector = RunLengthVector.from_runs([(TRILLION, 2), (TRILLION, -1)])
        self.assertEqual(vector.length(), 2 * TRILLION)
        self.assertEqual(vector.range_sum(TRILLION - 1, TRILLION + 1), 1)
        self.assertEqual(vector.dot_with_few_runs([(2 * TRILLION, 3)]), 3 * TRILLION)


class RandomizedTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(70)
        for _ in range(3000):
            length = rng.randint(0, 25)
            x, y = random_runs(rng, length), random_runs(rng, length)
            full_x, full_y = expand(x), expand(y)
            want = brute_dot(full_x, full_y)
            self.assertEqual(dot_product_runs(x, y), want)
            self.assertEqual(dot_product_with_list(x, full_y), want)
            self.assertEqual(elementwise_product_runs(x, y),
                             compress([a * b for a, b in zip(full_x, full_y)]))
            vector = RunLengthVector.from_runs(x)
            self.assertEqual(vector.runs(), compress(full_x))
            self.assertEqual(RunLengthVector(full_x).runs(), compress(full_x))
            self.assertEqual(vector.dot(RunLengthVector(full_y)), want)
            self.assertEqual(vector.dot_with_few_runs(y), want)
            start = rng.randint(0, length)
            stop = rng.randint(start, length)
            self.assertEqual(vector.range_sum(start, stop), sum(full_x[start:stop]))


if __name__ == "__main__":
    unittest.main()

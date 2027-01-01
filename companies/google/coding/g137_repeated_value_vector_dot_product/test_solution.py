"""Tests for g137. They import only public names from the module solution."""

import random
import time
import unittest

from solution import (DefaultVector, RunLengthVector, dot_product, dot_product_sparse,
                      encode_runs, encode_sparse)

A_LIST, A_RUNS = [3, 3, 3, 0, 0, 0, 4, 4], [(3, 3), (0, 3), (4, 2)]
B_LIST, B_RUNS = [1, 1, 1, 1, 2, 2, 2, 2], [(1, 4), (2, 4)]
TRILLION = 10**12

BAD_RUNS = [
    [(1, 0)], [(1, -1)], [(1, 2), (5, 0)],
    [(1, 3), (5, -1)],  # the run lengths still add up to 2
    [(1, 2.0)], [(1, True)], [(1, "2")], [(1.5, 2)], [(None, 2)], [(False, 2)],
    [(1,)], [(1, 2, 3)], [5],
]


def expand(runs):
    return [value for value, count in runs for _ in range(count)]


def slow_encode(values):
    """Encode by looking ahead, separately from the code under test."""
    runs, i = [], 0
    while i < len(values):
        j = i
        while j < len(values) and values[j] == values[i]:
            j += 1
        runs.append((values[i], j - i))
        i = j
    return runs


def slow_dot(x, y):
    assert len(x) == len(y)
    return sum(a * b for a, b in zip(x, y))


def random_runs(rng, length):
    """Random runs with a given total length. Equal neighbors are possible."""
    runs = []
    while length:
        count = rng.randint(1, min(length, 6))
        runs.append((rng.choice((-2, -1, 0, 0, 1, 3)), count))
        length -= count
    return runs


class EncodeTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(encode_runs([7, 7, 7, 0, 0, 0, 0, 5, 5]), [(7, 3), (0, 4), (5, 2)])
        self.assertEqual(encode_runs(A_LIST), A_RUNS)
        self.assertEqual(encode_runs(B_LIST), B_RUNS)

    def test_edges(self):
        self.assertEqual(encode_runs([]), [])
        self.assertEqual(encode_runs([-4]), [(-4, 1)])
        self.assertEqual(encode_runs([1, 2, 1]), [(1, 1), (2, 1), (1, 1)])
        self.assertEqual(encode_runs(iter([0, 0])), [(0, 2)])

    def test_bad_entries(self):
        for entry in (1.0, "1", None, True):
            with self.subTest(entry=entry):
                for make in (encode_runs, RunLengthVector, encode_sparse, DefaultVector):
                    with self.assertRaises(ValueError):
                        make([1, entry])


class DotProductTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(dot_product(A_RUNS, B_RUNS), 25)
        self.assertEqual(dot_product([(7, 3), (0, 4), (5, 2)], [(1, 9)]), 31)
        self.assertEqual(dot_product([(3, 2), (3, 2)], [(5, 4)]), 60)
        self.assertEqual(dot_product([], []), 0)
        self.assertEqual(dot_product([(2, TRILLION)], [(3, TRILLION - 1), (-5, 1)]),
                         5_999_999_999_984)

    def test_value_comes_first(self):
        # Read with the length first, these runs would have lengths 5 and 2.
        self.assertEqual(dot_product([(5, 2)], [(1, 2)]), 10)

    def test_runs_that_end_together_in_the_middle(self):
        x = [(1, 2), (2, 1), (-1, 3), (4, 1)]
        y = [(5, 1), (6, 1), (2, 4), (-3, 1)]
        self.assertEqual(dot_product(x, y), 5 + 6 + 4 - 6 - 12)
        self.assertEqual(dot_product(y, x), 5 + 6 + 4 - 6 - 12)

    def test_last_entry_counts(self):
        self.assertEqual(dot_product([(0, 5), (9, 1)], [(8, 5), (7, 1)]), 63)

    def test_values_above_64_bits(self):
        big = 2**63
        self.assertEqual(dot_product([(big, 3), (-big, 2)], [(big, 5)]), big * big)
        vector = RunLengthVector.from_runs([(big, 3), (-big, 2)])
        self.assertEqual(vector.dot_with_few_runs([(1, 2), (big, 3)]), 2 * big - big * big)

    def test_different_lengths(self):
        for x, y in (([(1, 3)], [(1, 2)]), ([], [(0, 1)]), ([(1, 2), (1, 1)], [(1, 2)])):
            with self.subTest(x=x, y=y):
                for a, b in ((x, y), (y, x)):
                    with self.assertRaises(ValueError):
                        dot_product(a, b)
                    with self.assertRaises(ValueError):
                        RunLengthVector.from_runs(a).dot(RunLengthVector.from_runs(b))
                    with self.assertRaises(ValueError):
                        DefaultVector(expand(a)).dot(DefaultVector(expand(b)))

    def test_bad_runs(self):
        vector = RunLengthVector([1, 1])
        for bad in BAD_RUNS + [iter([(1, 2)])]:
            with self.subTest(bad=bad):
                for call in (lambda: dot_product(bad, [(1, 2)]), lambda: dot_product([(1, 2)], bad),
                             lambda: RunLengthVector.from_runs(bad),
                             lambda: vector.dot_with_few_runs(bad)):
                    self.assertRaises(ValueError, call)

    def test_inputs_are_not_changed(self):
        x, y = list(A_RUNS), list(B_RUNS)
        dot_product(x, y)
        self.assertEqual((x, y), (A_RUNS, B_RUNS))

    def test_many_runs(self):
        n = 100_000
        x = [(1 + k % 2, 2) for k in range(n)]
        y = [(1, 1)] + [(3, 2)] * (n - 1) + [(1, 1)]
        # Inside, each entry of x meets a 3. The first and the last one meet a 1.
        self.assertEqual(dot_product(x, y), 3 * 3 * n - 2 * 1 - 2 * 2)


class VectorClassTests(unittest.TestCase):
    def test_example(self):
        a, b = RunLengthVector(A_LIST), RunLengthVector(B_LIST)
        self.assertEqual((a.runs(), a.length()), (A_RUNS, 8))
        self.assertEqual((a.dot(b), b.dot(a)), (25, 25))

    def test_empty(self):
        empty = RunLengthVector()
        self.assertEqual((empty.runs(), empty.length()), ([], 0))
        self.assertEqual(empty.dot(RunLengthVector.from_runs([])), 0)
        self.assertEqual(empty.dot_with_few_runs([]), 0)

    def test_equal_neighbors_are_joined(self):
        vector = RunLengthVector.from_runs([(3, 2), (3, 4), (0, 1)])
        self.assertEqual(vector.runs(), [(3, 6), (0, 1)])

    def test_later_changes_outside_do_not_matter(self):
        source = [(5, 2)]
        vector = RunLengthVector.from_runs(source)
        source.append((1, 1))
        vector.runs().clear()
        self.assertEqual((vector.runs(), vector.length()), ([(5, 2)], 2))

    def test_wrong_type(self):
        with self.assertRaises(ValueError):
            RunLengthVector(A_LIST).dot(B_RUNS)
        with self.assertRaises(ValueError):
            DefaultVector(A_LIST).dot(B_LIST)

    def test_few_runs(self):
        vector = RunLengthVector(A_LIST)
        self.assertEqual(vector.dot_with_few_runs(B_RUNS), 25)
        self.assertEqual(vector.dot_with_few_runs([(1, 8)]), 17)
        for runs in ([(1, 7)], [(1, 9)], []):
            with self.subTest(runs=runs), self.assertRaises(ValueError):
                vector.dot_with_few_runs(runs)

    def test_queries_that_end_on_and_beside_run_borders(self):
        values = [3, 3, 3, 0, 0, 0, 4, 4, -5]
        vector = RunLengthVector(values)
        for i in range(1, 8):
            for j in range(i + 1, 9):
                query = [(2, i), (-7, j - i), (11, 9 - j)]
                self.assertEqual(vector.dot_with_few_runs(query), slow_dot(values, expand(query)), query)

    def test_many_small_queries_are_cheap(self):
        # Reading all 100,000 runs for each query would take minutes.
        n = 100_000
        vector = RunLengthVector([k % 7 for k in range(n)])
        began = time.perf_counter()
        for k in range(1, 5001):
            self.assertEqual(vector.dot_with_few_runs([(0, k), (2, 1), (0, n - k - 1)]), 2 * (k % 7))
        self.assertLess(time.perf_counter() - began, 3)

    def test_huge_lengths(self):
        vector = RunLengthVector.from_runs([(2, TRILLION), (-1, TRILLION)])
        self.assertEqual(vector.length(), 2 * TRILLION)
        self.assertEqual(vector.dot_with_few_runs([(3, 2 * TRILLION)]), 3 * TRILLION)


class OtherFormatTests(unittest.TestCase):
    def test_sparse_example(self):
        self.assertEqual(encode_sparse([0, 0, 5, 0, -1]), {2: 5, 4: -1})
        self.assertEqual(dot_product_sparse({2: 5, 4: -1}, {0: 9, 4: 7}), -7)
        self.assertEqual(dot_product_sparse({}, {0: 9}), 0)

    def test_default_example(self):
        vector = DefaultVector([7, 7, 1, 7, 9])
        self.assertEqual((vector.length(), vector.default, vector.changes), (5, 7, {2: -6, 4: 2}))
        self.assertEqual(vector.dot(DefaultVector([2, 2, 2, 2, 3])), 14 + 14 + 2 + 14 + 27)

    def test_default_ties_and_empty(self):
        self.assertEqual(DefaultVector([4, 6, 6, 4]).default, 4)
        self.assertEqual(DefaultVector([]).dot(DefaultVector([])), 0)


class RandomizedTests(unittest.TestCase):
    def test_all_formats_agree(self):
        rng = random.Random(137)
        for _ in range(3000):
            length = rng.randint(0, 25)
            x, y = random_runs(rng, length), random_runs(rng, length)
            full_x, full_y = expand(x), expand(y)
            want = slow_dot(full_x, full_y)
            self.assertEqual(encode_runs(full_x), slow_encode(full_x))
            self.assertEqual(dot_product(x, y), want)
            vector = RunLengthVector.from_runs(x)
            self.assertEqual(vector.runs(), slow_encode(full_x))
            self.assertEqual(vector.dot(RunLengthVector(full_y)), want)
            self.assertEqual(vector.dot_with_few_runs(y), want)
            self.assertEqual(dot_product_sparse(encode_sparse(full_x), encode_sparse(full_y)), want)
            self.assertEqual(DefaultVector(full_x).dot(DefaultVector(full_y)), want)


if __name__ == "__main__":
    unittest.main()

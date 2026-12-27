import random
import unittest
from itertools import combinations

from solution import (
    kth_missing_after_first,
    kth_missing_many,
    kth_missing_positive,
    kth_missing_unsorted,
)


def brute_force(values, k, start=1):
    """Count upward from start and stop at the k-th integer not in values."""
    present = set(values)
    candidate = start - 1
    while k > 0:
        candidate += 1
        if candidate not in present:
            k -= 1
    return candidate


class CountingList:
    """A read-only list that counts how many elements are read."""

    def __init__(self, items):
        self.items = items
        self.reads = 0

    def __len__(self):
        return len(self.items)

    def __getitem__(self, index):
        if not isinstance(index, int) or not 0 <= index < len(self.items):
            raise IndexError(index)
        self.reads += 1
        return self.items[index]


class BaseProblemTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([2, 3, 5, 9], 1, 1),
            ([2, 3, 5, 9], 4, 7),
            ([2, 3, 5, 9], 6, 10),
            ([1, 2, 3], 2, 5),
            ([10], 9, 9),
            ([10], 10, 11),
            ([], 5, 5),
        ]
        for numbers, k, expected in cases:
            with self.subTest(numbers=numbers, k=k):
                self.assertEqual(kth_missing_positive(numbers, k), expected)

    def test_every_small_input(self):
        for size in range(8):
            for numbers in combinations(range(1, 8), size):
                for k in range(1, 10):
                    with self.subTest(numbers=numbers, k=k):
                        self.assertEqual(
                            kth_missing_positive(numbers, k), brute_force(numbers, k)
                        )

    def test_random_against_brute_force(self):
        rng = random.Random(96)
        for _ in range(1500):
            top = rng.randint(1, 120)
            numbers = sorted(rng.sample(range(1, top + 1), rng.randint(0, top)))
            k = rng.randint(1, 140)
            self.assertEqual(
                kth_missing_positive(numbers, k), brute_force(numbers, k), (numbers, k)
            )

    def test_huge_k(self):
        self.assertEqual(kth_missing_positive([1, 2, 10**18], 10**18), 10**18 + 3)
        self.assertEqual(kth_missing_positive([1, 2, 10**18], 10**18 - 3), 10**18 - 1)

    def test_reads_few_elements(self):
        size = 1_000_000
        for k in (1, 2, size, 10**12):
            numbers = CountingList(range(2, 2 * size + 1, 2))
            expected = 2 * k - 1 if k <= size else k + size
            self.assertEqual(kth_missing_positive(numbers, k), expected)
            # 20 = ceil(log2(size + 1)), and two spare reads allow input checks.
            self.assertLessEqual(numbers.reads, 22)

    def test_bad_input(self):
        for k in (0, -1):
            with self.assertRaises(ValueError):
                kth_missing_positive([2, 3], k)
        for numbers in ([0, 1], [-4, 2]):
            with self.assertRaises(ValueError):
                kth_missing_positive(numbers, 1)

    def test_input_is_unchanged(self):
        numbers = [2, 3, 5, 9]
        kth_missing_positive(numbers, 3)
        self.assertEqual(numbers, [2, 3, 5, 9])


class AfterFirstTests(unittest.TestCase):
    def test_examples(self):
        answers = [kth_missing_after_first([4, 7, 9, 10], k) for k in range(1, 6)]
        self.assertEqual(answers, [5, 6, 8, 11, 12])

    def test_single_and_negative(self):
        self.assertEqual(kth_missing_after_first([10], 1), 11)
        self.assertEqual(kth_missing_after_first([-3, 0, 1], 1), -2)
        self.assertEqual(kth_missing_after_first([-3, 0, 1], 3), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(960)
        for _ in range(1000):
            numbers = sorted(rng.sample(range(-40, 40), rng.randint(1, 60)))
            k = rng.randint(1, 60)
            self.assertEqual(
                kth_missing_after_first(numbers, k),
                brute_force(numbers, k, start=numbers[0]),
                (numbers, k),
            )

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            kth_missing_after_first([], 1)
        with self.assertRaises(ValueError):
            kth_missing_after_first([1, 4], 0)


class UnsortedTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(kth_missing_unsorted([5, 3, -1, 3, 2, 9], 4), 7)
        self.assertEqual(kth_missing_unsorted([], 5), 5)
        self.assertEqual(kth_missing_unsorted([0, -2, 1, 1], 1), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(961)
        for _ in range(1000):
            values = [rng.randint(-10, 50) for _ in range(rng.randint(0, 60))]
            k = rng.randint(1, 60)
            before = list(values)
            self.assertEqual(
                kth_missing_unsorted(values, k), brute_force(values, k), (values, k)
            )
            self.assertEqual(values, before)

    def test_huge_k(self):
        self.assertEqual(kth_missing_unsorted([10**18, 2, 1], 10**18), 10**18 + 3)

    def test_bad_k(self):
        with self.assertRaises(ValueError):
            kth_missing_unsorted([3, 1], 0)


class ManyQueriesTests(unittest.TestCase):
    def test_example_keeps_query_order(self):
        self.assertEqual(kth_missing_many([2, 3, 5, 9], [6, 1, 4]), [10, 1, 7])

    def test_empty_and_repeated_queries(self):
        self.assertEqual(kth_missing_many([2, 3], []), [])
        self.assertEqual(kth_missing_many([], [3, 3, 1]), [3, 3, 1])

    def test_bad_input(self):
        for numbers in ([0, 1], [-1], [1, 1], [1, 5, 4]):
            with self.assertRaises(ValueError):
                kth_missing_many(numbers, [1])
        with self.assertRaises(ValueError):
            kth_missing_many([1, 2], [1, 0])


class BoundaryTests(unittest.TestCase):
    def test_answer_right_before_and_after_a_long_run(self):
        # 1 to 99 are missing, then 100 to 199 are present.
        run = list(range(100, 200))
        for solve in (kth_missing_positive, kth_missing_unsorted):
            with self.subTest(solve=solve.__name__):
                self.assertEqual(solve(run, 99), 99)
                self.assertEqual(solve(run, 100), 200)
        self.assertEqual(kth_missing_many(run, iter([100, 99])), [200, 99])

    def test_after_first_ignores_the_gap_before_a_far_first_element(self):
        for first in (-(10**18), 0, 1, 10**18):
            numbers = [first, first + 1, first + 3]
            answers = [kth_missing_after_first(numbers, k) for k in (1, 2)]
            self.assertEqual(answers, [first + 2, first + 4])

    def test_unsorted_values_that_all_equal_k(self):
        self.assertEqual(kth_missing_unsorted([7] * 50, 7), 8)
        self.assertEqual(kth_missing_unsorted([7] * 50, 6), 6)


if __name__ == "__main__":
    unittest.main()

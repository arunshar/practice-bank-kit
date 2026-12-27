"""Tests for c045. The brute force lists every schedule and checks each one."""

import random
import unittest
from itertools import groupby, product

from solution import (
    MODULUS,
    count_allocations,
    count_circular_allocations,
    count_with_reserved,
    count_with_run_limit,
)


def neighbors_differ(schedule):
    return all(a != b for a, b in zip(schedule, schedule[1:]))


def brute(n_processes, n_intervals, is_valid):
    labels = range(1, n_processes + 1)
    return sum(1 for s in product(labels, repeat=n_intervals) if is_valid(s))


def cycle_is_valid(schedule):
    if len(schedule) < 2:
        return True
    return neighbors_differ(schedule) and schedule[0] != schedule[-1]


def longest_run(schedule):
    return max((len(list(group)) for _, group in groupby(schedule)), default=0)


class BaseTests(unittest.TestCase):
    def test_examples(self):
        cases = [(3, 2, 6), (3, 3, 12), (2, 5, 2), (4, 1, 4), (1, 1, 1),
                 (1, 2, 0), (5, 1_000_000, 640307626)]
        for k, n, expected in cases:
            with self.subTest(k=k, n=n):
                self.assertEqual(count_allocations(k, n), expected)

    def test_zero_values(self):
        self.assertEqual(count_allocations(4, 0), 1)
        self.assertEqual(count_allocations(0, 0), 1)
        self.assertEqual(count_allocations(1, 0), 1)
        self.assertEqual(count_allocations(0, 1), 0)
        self.assertEqual(count_allocations(0, 2), 0)

    def test_all_small_inputs(self):
        for k in range(5):
            for n in range(7):
                with self.subTest(k=k, n=n):
                    self.assertEqual(
                        count_allocations(k, n), brute(k, n, neighbors_differ))

    def test_random_against_exact_product(self):
        rng = random.Random(45)
        for _ in range(200):
            k = rng.randint(1, 10**18)
            n = rng.randint(1, 60)
            exact = k
            for _ in range(n - 1):
                exact *= k - 1
            self.assertEqual(count_allocations(k, n), exact % MODULUS)

    def test_process_count_near_modulus(self):
        self.assertEqual(MODULUS, 10**9 + 7)
        self.assertEqual(count_allocations(MODULUS, 1), 0)
        self.assertEqual(count_allocations(MODULUS, 5), 0)
        self.assertEqual(count_allocations(MODULUS + 1, 1), 1)
        self.assertEqual(count_allocations(MODULUS + 1, 2), 0)
        self.assertEqual(count_allocations(MODULUS + 2, 9), 2)

    def test_huge_slot_count(self):
        # Two processes can only alternate, so the answer stays 2.
        self.assertEqual(count_allocations(2, 10**18), 2)
        # One more slot multiplies the count by n_processes - 1.
        n = 10**18
        self.assertEqual(count_allocations(7, n),
                         count_allocations(7, n - 1) * 6 % MODULUS)

    def test_negative_input(self):
        for k, n in [(-1, 3), (3, -1), (-1, 0), (0, -1)]:
            with self.subTest(k=k, n=n), self.assertRaises(ValueError):
                count_allocations(k, n)


    def test_input_that_is_not_an_integer(self):
        for bad in (2.0, True, "3", "\u0663", None):  # \u0663 is a non-ASCII digit
            calls = (
                lambda: count_allocations(bad, 0),
                lambda: count_allocations(3, bad),
                lambda: count_circular_allocations(bad, 1),
                lambda: count_circular_allocations(3, bad),
                lambda: count_with_run_limit(bad, 0, 1),
                lambda: count_with_run_limit(3, bad, 1),
                lambda: count_with_run_limit(3, 2, bad),
                lambda: count_with_reserved(bad, []),
            )
            for number, call in enumerate(calls):
                with self.subTest(bad=bad, call=number), self.assertRaises(ValueError):
                    call()
        for label in (1.5, 2.0, True, "1"):
            with self.subTest(label=label), self.assertRaises(ValueError):
                count_with_reserved(3, [None, label])


class CircularTests(unittest.TestCase):
    def test_examples(self):
        for k, n, expected in [(3, 3, 6), (2, 3, 0), (2, 4, 2), (3, 2, 6),
                               (4, 1, 4), (4, 0, 1)]:
            with self.subTest(k=k, n=n):
                self.assertEqual(count_circular_allocations(k, n), expected)

    def test_all_small_inputs(self):
        for k in range(5):
            for n in range(7):
                with self.subTest(k=k, n=n):
                    self.assertEqual(count_circular_allocations(k, n),
                                     brute(k, n, cycle_is_valid))

    def test_cycle_and_line_agree(self):
        # A valid line either closes into a cycle, or its two ends match and
        # merging them gives a cycle that is one slot shorter.
        rng = random.Random(451)
        for _ in range(100):
            k, n = rng.randint(2, 10**18), rng.randint(3, 10**18)
            total = (count_circular_allocations(k, n)
                     + count_circular_allocations(k, n - 1)) % MODULUS
            self.assertEqual(total, count_allocations(k, n))

    def test_one_slot_is_reduced(self):
        self.assertEqual(count_circular_allocations(MODULUS + 3, 1), 3)

    def test_negative_input(self):
        for k, n in [(-1, 3), (3, -1), (-1, 0)]:
            with self.subTest(k=k, n=n), self.assertRaises(ValueError):
                count_circular_allocations(k, n)


class RunLimitTests(unittest.TestCase):
    def test_examples(self):
        for k, n, m, expected in [(2, 3, 2, 6), (3, 3, 1, 12), (2, 3, 3, 8),
                                  (1, 3, 2, 0), (1, 3, 3, 1)]:
            with self.subTest(k=k, n=n, m=m):
                self.assertEqual(count_with_run_limit(k, n, m), expected)

    def test_all_small_inputs(self):
        for k in range(4):
            for n in range(7):
                for m in range(1, 8):
                    with self.subTest(k=k, n=n, m=m):
                        self.assertEqual(
                            count_with_run_limit(k, n, m),
                            brute(k, n, lambda s: longest_run(s) <= m))

    def test_limit_of_one_matches_base(self):
        rng = random.Random(452)
        for _ in range(50):
            k, n = rng.randint(0, 10**12), rng.randint(0, 2000)
            self.assertEqual(count_with_run_limit(k, n, 1),
                             count_allocations(k, n))

    def test_long_input_against_run_length_table(self):
        k, n, m = 1_000_000, 400, 7
        by_run = [k] + [0] * (m - 1)  # by_run[i]: the final run has i + 1 slots
        for _ in range(n - 1):
            by_run = [(k - 1) * sum(by_run) % MODULUS] + by_run[:-1]
        self.assertEqual(count_with_run_limit(k, n, m), sum(by_run) % MODULUS)

    def test_limit_far_above_slot_count(self):
        self.assertEqual(count_with_run_limit(3, 4, 10**18), 81)

    def test_bad_input(self):
        for args in [(-1, 3, 1), (3, -1, 1), (3, 3, 0), (3, 3, -1), (3, 0, 0)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                count_with_run_limit(*args)


class ReservedTests(unittest.TestCase):
    def test_examples(self):
        cases = [(3, [1, None, 1], 2), (3, [1, None, 2], 1),
                 (3, [None, 2, None], 4), (3, [2, 2], 0), (3, [], 1),
                 (2, [1, None, 2], 0)]
        for k, reserved, expected in cases:
            with self.subTest(k=k, reserved=reserved):
                self.assertEqual(count_with_reserved(k, reserved), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(453)
        for _ in range(500):
            k, n = rng.randint(1, 4), rng.randint(0, 6)
            reserved = [rng.randint(1, k) if rng.random() < 0.35 else None
                        for _ in range(n)]
            expected = brute(k, n, lambda s: neighbors_differ(s) and all(
                r is None or r == x for r, x in zip(reserved, s)))
            with self.subTest(k=k, reserved=reserved):
                self.assertEqual(count_with_reserved(k, reserved), expected)

    def test_process_count_near_modulus(self):
        # Two equal reservations with one open slot between them leave k - 1 choices.
        for k, expected in ((MODULUS, MODULUS - 1), (MODULUS + 1, 0), (MODULUS + 2, 1)):
            with self.subTest(k=k):
                self.assertEqual(count_with_reserved(k, [k, None, k]), expected)

    def test_all_open_matches_base(self):
        for k in [0, 1, 2, 3, 10**12]:
            for n in [0, 1, 2, 3, 5000]:
                with self.subTest(k=k, n=n):
                    self.assertEqual(count_with_reserved(k, [None] * n),
                                     count_allocations(k, n))

    def test_input_is_not_changed(self):
        reserved = [None, 2, None]
        count_with_reserved(3, reserved)
        self.assertEqual(reserved, [None, 2, None])

    def test_bad_input(self):
        cases = [(3, [0]), (3, [-1]), (3, [4]), (3, [None, 4]), (0, [1]),
                 (3, [1, 1, 9]), (-1, []), (-1, [None])]
        for k, reserved in cases:
            with self.subTest(k=k, reserved=reserved):
                with self.assertRaises(ValueError):
                    count_with_reserved(k, reserved)


if __name__ == "__main__":
    unittest.main()

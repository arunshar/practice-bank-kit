import random
import unittest
from math import factorial

from solution import (
    count_ordered_pairs,
    count_ordered_pairs_factorial,
    count_ordered_pairs_many,
    count_unordered_pairs,
    list_ordered_pairs,
)


def brute_pairs(n):
    """Try every x that can work, straight from the equation."""
    pairs = []
    for x in range(n + 1, n * n + n + 1):
        if (n * x) % (x - n) == 0:
            pairs.append((x, n * x // (x - n)))
    return pairs


BAD_INTEGERS = (0, -1, -6, True, 2.0, "6", None)


class CountOrderedTests(unittest.TestCase):
    def test_examples(self):
        for n, expected in ((1, 1), (2, 3), (6, 9), (12, 15)):
            with self.subTest(n=n):
                self.assertEqual(count_ordered_pairs(n), expected)

    def test_prime_and_prime_square(self):
        self.assertEqual(count_ordered_pairs(999_983), 3)
        self.assertEqual(count_ordered_pairs(9), 5)
        self.assertEqual(count_ordered_pairs(997 * 997), 5)

    def test_upper_limit(self):
        self.assertEqual(count_ordered_pairs(1_000_000), 169)

    def test_prime_powers_and_close_primes(self):
        self.assertEqual(count_ordered_pairs(2**19), 39)
        self.assertEqual(count_ordered_pairs(3**12), 25)
        self.assertEqual(count_ordered_pairs(2 * 499_979), 9)
        # 881 and 883 are neighbors, so the loop must run up to the square root.
        self.assertEqual(count_ordered_pairs(881 * 883), 9)

    def test_two_large_primes(self):
        self.assertEqual(count_ordered_pairs(991 * 997), 9)

    def test_matches_brute_force_small(self):
        for n in range(1, 81):
            with self.subTest(n=n):
                self.assertEqual(count_ordered_pairs(n), len(brute_pairs(n)))

    def test_matches_brute_force_random(self):
        rng = random.Random(16)
        for n in rng.sample(range(81, 700), 12):
            with self.subTest(n=n):
                self.assertEqual(count_ordered_pairs(n), len(brute_pairs(n)))

    def test_rejects_bad_input(self):
        for bad in BAD_INTEGERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_ordered_pairs(bad)


class UnorderedTests(unittest.TestCase):
    def test_examples(self):
        for n, expected in ((1, 1), (2, 2), (6, 5), (12, 8)):
            with self.subTest(n=n):
                self.assertEqual(count_unordered_pairs(n), expected)

    def test_matches_brute_force(self):
        for n in range(1, 61):
            expected = sum(1 for x, y in brute_pairs(n) if x <= y)
            with self.subTest(n=n):
                self.assertEqual(count_unordered_pairs(n), expected)

    def test_rejects_bad_input(self):
        for bad in BAD_INTEGERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_unordered_pairs(bad)


class ListPairsTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(list_ordered_pairs(1), [(2, 2)])
        self.assertEqual(list_ordered_pairs(2), [(3, 6), (4, 4), (6, 3)])

    def test_matches_brute_force(self):
        for n in range(1, 61):
            with self.subTest(n=n):
                self.assertEqual(list_ordered_pairs(n), brute_pairs(n))

    def test_large_value_satisfies_equation(self):
        n = 720_720
        pairs = list_ordered_pairs(n)
        self.assertEqual(len(pairs), count_ordered_pairs(n))
        self.assertEqual(len(set(pairs)), len(pairs))
        self.assertTrue(all(n * (x + y) == x * y for x, y in pairs))

    def test_rejects_bad_input(self):
        for bad in BAD_INTEGERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                list_ordered_pairs(bad)


class ManyValuesTests(unittest.TestCase):
    def test_order_and_repeats(self):
        self.assertEqual(count_ordered_pairs_many([12, 1, 6, 12, 2]), [15, 1, 9, 15, 3])

    def test_empty(self):
        self.assertEqual(count_ordered_pairs_many([]), [])

    def test_only_one(self):
        self.assertEqual(count_ordered_pairs_many([1]), [1])

    def test_largest_count_up_to_the_limit(self):
        self.assertEqual(count_ordered_pairs_many([720_720, 720_720, 1]), [3645, 3645, 1])

    def test_maximum_is_a_prime_square(self):
        self.assertEqual(count_ordered_pairs_many([49]), [5])

    def test_range_matches_brute_force(self):
        values = list(range(1, 61))
        self.assertEqual(
            count_ordered_pairs_many(values), [len(brute_pairs(n)) for n in values]
        )

    def test_upper_limit_and_random_values(self):
        rng = random.Random(61)
        values = [1_000_000, 999_983] + [rng.randint(1, 1_000_000) for _ in range(300)]
        self.assertEqual(
            count_ordered_pairs_many(values), [count_ordered_pairs(n) for n in values]
        )

    def test_rejects_bad_input(self):
        for bad in BAD_INTEGERS + (1_000_001,):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_ordered_pairs_many([3, bad])


class FactorialTests(unittest.TestCase):
    def test_examples(self):
        for n, expected in ((1, 1), (2, 3), (3, 9), (4, 21), (5, 63)):
            with self.subTest(n=n):
                self.assertEqual(count_ordered_pairs_factorial(n), expected)

    def test_brute_force(self):
        for n in range(1, 7):
            with self.subTest(n=n):
                self.assertEqual(
                    count_ordered_pairs_factorial(n), len(brute_pairs(factorial(n)))
                )

    def test_matches_direct_count(self):
        for n in range(1, 26):
            exact = count_ordered_pairs(factorial(n))
            for modulus in (1, 7, 1_000_007, 10**30):
                with self.subTest(n=n, modulus=modulus):
                    self.assertEqual(
                        count_ordered_pairs_factorial(n, modulus), exact % modulus
                    )

    def test_large_input_finishes(self):
        self.assertIn(count_ordered_pairs_factorial(1_000_000), range(1_000_007))

    def test_rejects_bad_input(self):
        for bad in BAD_INTEGERS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    count_ordered_pairs_factorial(bad)
                with self.assertRaises(ValueError):
                    count_ordered_pairs_factorial(5, bad)


if __name__ == "__main__":
    unittest.main()

import random
import unittest

from solution import (
    count_super_primes,
    format_check,
    format_super_primes,
    is_super_prime,
    list_super_primes,
)

SIEVE_TOP = 200_000
UP_TO_100 = [2, 3, 5, 7, 23, 29, 31, 37, 53, 59, 71, 73, 79]


def brute_list(top):
    """Apply the definition to every integer up to top, using a sieve."""
    prime = [False, False] + [True] * (top - 1)
    for i in range(2, top + 1):
        if prime[i]:
            for j in range(i * i, top + 1, i):
                prime[j] = False
    good = [False] * (top + 1)
    for n in range(2, top + 1):
        good[n] = prime[n] and (n < 10 or good[n // 10])
    return [n for n in range(top + 1) if good[n]]


def slow_prime(n):
    return n >= 2 and all(n % d for d in range(2, int(n**0.5) + 1))


class SourceExamples(unittest.TestCase):
    def test_definition(self):
        self.assertTrue(is_super_prime(23))
        self.assertFalse(is_super_prime(13))

    def test_count(self):
        self.assertEqual(count_super_primes(10), 4)
        self.assertEqual(count_super_primes(100), 13)

    def test_list(self):
        self.assertEqual(format_super_primes(10), "2 3 5 7")
        self.assertEqual(format_super_primes(30), "2 3 5 7 23 29")
        self.assertEqual(format_super_primes(100), " ".join(map(str, UP_TO_100)))
        self.assertEqual(list_super_primes(100), UP_TO_100)

    def test_check(self):
        self.assertEqual(format_check(7393), "true")
        self.assertEqual(format_check(89), "false")
        self.assertEqual(format_check(29), "true")


class Edges(unittest.TestCase):
    def test_smallest_inputs(self):
        self.assertEqual(count_super_primes(1), 0)
        self.assertEqual(count_super_primes(2), 1)
        self.assertEqual(list_super_primes(0), [])
        self.assertEqual(list_super_primes(1), [])
        self.assertEqual(format_super_primes(1), "")
        self.assertEqual(list_super_primes(2), [2])
        self.assertFalse(is_super_prime(1))
        self.assertTrue(is_super_prime(2))
        self.assertFalse(is_super_prime(4))
        self.assertTrue(is_super_prime(7))
        self.assertFalse(is_super_prime(9))

    def test_upper_end_is_inclusive(self):
        self.assertEqual(count_super_primes(22), 4)
        self.assertEqual(count_super_primes(23), 5)
        self.assertEqual(list_super_primes(29)[-1], 29)
        self.assertEqual(list_super_primes(28)[-1], 23)
        self.assertEqual(count_super_primes(73939132), 82)
        self.assertEqual(count_super_primes(73939133), 83)
        self.assertTrue(is_super_prime(233))

    def test_every_value_up_to_a_huge_limit(self):
        # Independent completeness check that tries all ten digits.
        level, expected = [2, 3, 5, 7], []
        while level:
            expected += level
            level = [p * 10 + d for p in level for d in range(10) if slow_prime(p * 10 + d)]
        self.assertEqual(len(expected), 83)
        self.assertEqual(max(expected), 73939133)
        self.assertEqual(list_super_primes(10**18), expected)
        self.assertEqual(count_super_primes(10**9), 83)
        self.assertTrue(all(is_super_prime(p) for p in expected))

    def test_long_inputs(self):
        self.assertTrue(is_super_prime(73939133))
        for digit in range(10):
            self.assertFalse(is_super_prime(739391330 + digit))
        self.assertFalse(is_super_prime(10**100))
        self.assertFalse(is_super_prime(int("73939133" + "1" * 60)))

    def test_prime_with_bad_prefix(self):
        self.assertFalse(is_super_prime(11))
        self.assertFalse(is_super_prime(113))
        self.assertFalse(is_super_prime(101))

    def test_invalid_inputs(self):
        for bad in (0, -1, -23, True, 2.0, "23", None):
            for function in (is_super_prime, count_super_primes, format_check):
                with self.assertRaises(ValueError, msg=f"{function.__name__}({bad!r})"):
                    function(bad)
        for bad in (-1, -100, False, True, 30.0, "30", None):
            for function in (list_super_primes, format_super_primes):
                with self.assertRaises(ValueError, msg=f"{function.__name__}({bad!r})"):
                    function(bad)


class RandomizedAgainstBruteForce(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.truth = brute_list(SIEVE_TOP)

    def test_random_limits(self):
        rng = random.Random(104)
        limits = [rng.randrange(1, SIEVE_TOP + 1) for _ in range(200)]
        limits += [rng.randrange(1, 500) for _ in range(200)]
        limits += [p + delta for p in self.truth for delta in (-1, 0, 1)]
        for limit in limits:
            if not 1 <= limit <= SIEVE_TOP:
                continue
            expected = [p for p in self.truth if p <= limit]
            self.assertEqual(list_super_primes(limit), expected, limit)
            self.assertEqual(count_super_primes(limit), len(expected), limit)

    def test_check_small_numbers_and_random_numbers(self):
        members = set(self.truth)
        rng = random.Random(2026)
        numbers = list(range(1, 10_001))
        numbers += [rng.randrange(1, SIEVE_TOP + 1) for _ in range(3000)]
        for n in numbers:
            self.assertEqual(is_super_prime(n), n in members, n)

class Adversarial(unittest.TestCase):
    def test_squares_and_semiprimes_are_rejected(self):
        for n in (25, 49, 2 * 3 * 5 * 7, 7919 * 7919, 31607 * 31607):
            self.assertFalse(is_super_prime(n), n)

    def test_astronomically_large_inputs(self):
        self.assertEqual(len(list_super_primes(10**2000)), 83)
        self.assertFalse(is_super_prime(10**3000 + 7))
        self.assertFalse(is_super_prime(int("2" + "3" * 2000)))


if __name__ == "__main__":
    unittest.main()

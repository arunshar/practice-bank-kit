"""Tests for s026. They import only from the module `solution`."""

import math
import random
import unittest

from solution import (
    MAX_LARGE_VALUE,
    MAX_VALUE,
    countSpecialSubarrays,
    count_power_subarrays,
    count_special_subarrays_large,
    longest_special_subarray,
)

EXAMPLES = [
    ([4, 3, 12], 3),  # reported
    ([9, 9, 9], 6),  # reported
    ([2, 2], 1),
    ([1, 4, 9], 6),
    ([2, 8, 3, 12], 3),
    ([2, 3, 6], 1),
    ([7], 0),
    ([6, 6, 6, 6], 4),
]


def products(arr):
    """Yield (length, exact product) for every nonempty subarray."""
    for start in range(len(arr)):
        product = 1
        for stop in range(start, len(arr)):
            product *= arr[stop]
            yield stop - start + 1, product


def is_square(number):
    return math.isqrt(number) ** 2 == number


def divisor_count(number):
    return sum(1 for d in range(1, number + 1) if number % d == 0)


def is_power(number, power):
    """Exact integer binary search for a power-th root."""
    low, high = 1, number
    while low < high:
        middle = (low + high) // 2
        if middle**power >= number:
            high = middle
        else:
            low = middle + 1
    return low**power == number


class BaseTask(unittest.TestCase):
    def test_examples(self):
        for arr, expected in EXAMPLES:
            with self.subTest(arr=arr):
                self.assertEqual(countSpecialSubarrays(arr), expected)

    def test_divisor_counts_in_the_source_examples(self):
        for arr, expected in (([4, 3, 12], [3, 9, 15]), ([9, 9, 9], [3, 3, 3, 5, 5, 7])):
            with self.subTest(arr=arr):
                counts = [divisor_count(p) for _, p in products(arr)]
                odd = sorted(c for c in counts if c % 2 == 1)
                self.assertEqual(odd, expected)
                self.assertEqual(countSpecialSubarrays(arr), len(odd))

    def test_ones_create_separate_subarrays(self):
        cases = [([1], 1), ([1, 1, 1], 6), ([2, 1, 2], 2), ([1, 2, 1], 2), ([4, 1], 3)]
        for arr, expected in cases:
            with self.subTest(arr=arr):
                self.assertEqual(countSpecialSubarrays(arr), expected)

    def test_empty_and_single_values(self):
        self.assertEqual(countSpecialSubarrays([]), 0)
        for value in range(1, MAX_VALUE + 1):
            with self.subTest(value=value):
                expected = divisor_count(value) % 2
                self.assertEqual(countSpecialSubarrays([value]), expected)

    def test_every_pair_of_values(self):
        # Two values must match exactly when their product is a square.
        for a in range(1, MAX_VALUE + 1):
            for b in range(a, MAX_VALUE + 1, 7):
                expected = is_square(a) + is_square(b) + is_square(a * b)
                self.assertEqual(countSpecialSubarrays([a, b]), expected, (a, b))

    def test_matches_divisor_definition(self):
        rng = random.Random(26)
        for _ in range(150):
            arr = [rng.randint(1, 12) for _ in range(rng.randint(0, 4))]
            expected = sum(divisor_count(p) % 2 for _, p in products(arr))
            self.assertEqual(countSpecialSubarrays(arr), expected, arr)

    def test_random_against_brute_force(self):
        rng = random.Random(2026)
        for _ in range(400):
            top = rng.choice([4, 10, 50, MAX_VALUE])
            arr = [rng.randint(1, top) for _ in range(rng.randint(0, 25))]
            expected = sum(is_square(p) for _, p in products(arr))
            self.assertEqual(countSpecialSubarrays(arr), expected, arr)

    def test_largest_answer_needs_64_bits(self):
        n = 200_000
        answer = countSpecialSubarrays([1] * n)
        self.assertEqual(answer, n * (n + 1) // 2)
        self.assertGreater(answer, 2**31 - 1)

    def test_large_mixed_input(self):
        # Repeating [2, 3] makes the prefix state repeat with period 4.
        n = 200_000
        prefixes = [(n + 1 + 3 - r) // 4 for r in range(4)]
        expected = sum(c * (c - 1) // 2 for c in prefixes)
        self.assertEqual(countSpecialSubarrays([2, 3] * (n // 2)), expected)

    def test_random_values_at_the_length_limit(self):
        # Independent count: reduce each prefix product by dividing out squares.
        rng = random.Random(200)
        arr = [rng.randint(1, MAX_VALUE) for _ in range(200_000)]
        arr[1000:150_000] = [rng.choice([1, 2, 4, 50, 98]) for _ in range(149_000)]
        square_free = {}
        for value in range(1, MAX_VALUE + 1):
            square = max(d * d for d in range(1, 15) if value % (d * d) == 0)
            square_free[value] = value // square
        prefix, seen, expected = 1, {1: 1}, 0
        for value in arr:
            factor = square_free[value]
            prefix = prefix * factor // math.gcd(prefix, factor) ** 2
            expected += seen.get(prefix, 0)
            seen[prefix] = seen.get(prefix, 0) + 1
        self.assertGreater(expected, 2**32)
        self.assertEqual(countSpecialSubarrays(arr), expected)
        self.assertEqual(count_special_subarrays_large(arr), expected)

    def test_odd_powers_differ_from_prime_support(self):
        # Squares here: 4, 8 * 2 and 4 * 8 * 2. Prime support alone says 6.
        self.assertEqual(countSpecialSubarrays([4, 8, 2]), 3)
        self.assertEqual(countSpecialSubarrays([8, 27, 125, 128]), 0)

    def test_all_46_primes_stay_distinct(self):
        primes = [p for p in range(2, MAX_VALUE + 1) if divisor_count(p) == 2]
        self.assertEqual(len(primes), 46)
        self.assertEqual(countSpecialSubarrays(primes), 0)
        # Only the whole array pairs every prime with its second copy.
        self.assertEqual(countSpecialSubarrays(primes * 2), 1)
        self.assertEqual(longest_special_subarray(primes * 2), 92)
        self.assertEqual(count_power_subarrays(primes * 3, 3), 1)
        self.assertEqual(count_special_subarrays_large(primes * 2), 1)

    def test_invalid_values(self):
        for bad in ([0], [-4], [MAX_VALUE + 1], [4, 2.0], ["4"], [True], [None]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    countSpecialSubarrays(bad)

    def test_input_is_not_changed(self):
        arr = [2, 8, 3, 12]
        countSpecialSubarrays(arr)
        self.assertEqual(arr, [2, 8, 3, 12])


class LongestVariant(unittest.TestCase):
    def test_long_block_of_squares_between_two_primes(self):
        # The same prefix state repeats at every step of the block.
        n = 200_000
        self.assertEqual(longest_special_subarray([2] + [1] * (n - 2) + [3]), n - 2)
        self.assertEqual(longest_special_subarray([2] + [1] * (n - 2) + [2]), n)

    def test_examples_and_edges(self):
        cases = [([7, 2, 8, 3, 12], 4), ([], 0), ([7], 0), ([1], 1), ([2, 2, 2], 2),
                 ([2, 3, 5], 0), ([3, 2, 2, 2, 2], 4)]
        for arr, expected in cases:
            with self.subTest(arr=arr):
                self.assertEqual(longest_special_subarray(arr), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(300):
            top = rng.choice([4, 10, MAX_VALUE])
            arr = [rng.randint(1, top) for _ in range(rng.randint(0, 20))]
            expected = max((k for k, p in products(arr) if is_square(p)), default=0)
            self.assertEqual(longest_special_subarray(arr), expected, arr)

    def test_invalid_values(self):
        for bad in ([0], [MAX_VALUE + 1], [True]):
            with self.assertRaises(ValueError):
                longest_special_subarray(bad)


class PowerVariant(unittest.TestCase):
    def test_example(self):
        self.assertEqual(count_power_subarrays([2, 4, 2, 3, 9], 3), 4)

    def test_power_one_counts_every_subarray(self):
        self.assertEqual(count_power_subarrays([5, 6, 7], 1), 6)

    def test_power_two_is_the_base_task(self):
        for arr, expected in EXAMPLES:
            self.assertEqual(count_power_subarrays(arr, 2), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(250):
            power = rng.randint(1, 5)
            top = rng.choice([4, 9, 30])
            arr = [rng.randint(1, top) for _ in range(rng.randint(0, 10))]
            expected = sum(is_power(p, power) for _, p in products(arr))
            self.assertEqual(count_power_subarrays(arr, power), expected, (arr, power))

    def test_invalid_input(self):
        for power in (0, -1, 2.0, True, None):
            with self.subTest(power=power):
                with self.assertRaises(ValueError):
                    count_power_subarrays([4], power)
        for bad in ([0], [MAX_VALUE + 1]):
            with self.assertRaises(ValueError):
                count_power_subarrays(bad, 2)


class LargeValueVariant(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = EXAMPLES + [([999983, 4, 999983], 2), ([], 0), ([1], 1),
                            ([MAX_LARGE_VALUE], 1), ([999983], 0)]
        for arr, expected in cases:
            with self.subTest(arr=arr):
                self.assertEqual(count_special_subarrays_large(arr), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(150):
            pool = [rng.randint(1, 3000) for _ in range(4)]
            pool.append(pool[0] * pool[1] if pool[0] * pool[1] <= MAX_LARGE_VALUE else 1)
            arr = [rng.choice(pool) for _ in range(rng.randint(0, 15))]
            expected = sum(is_square(p) for _, p in products(arr))
            self.assertEqual(count_special_subarrays_large(arr), expected, arr)

    def test_invalid_values(self):
        for bad in ([0], [-1], [MAX_LARGE_VALUE + 1], [2.0], [True]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    count_special_subarrays_large(bad)


if __name__ == "__main__":
    unittest.main()

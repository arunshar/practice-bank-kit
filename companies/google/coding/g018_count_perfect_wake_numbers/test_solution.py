"""Tests for g018. Run: practicebank test g018 --target solution"""

import random
import unittest

from solution import (
    RULE_NO_VALLEY,
    RULE_PEAKS_ONLY,
    TOTAL_NO_VALLEY,
    count_exactly_k_digits,
    count_exactly_k_digits_closed,
    count_perfect_wake,
    count_perfect_wake_range,
    generate_perfect_wake,
    is_perfect_wake,
)


def brute_is(n: int, rule: str = RULE_NO_VALLEY) -> bool:
    s = str(n)
    if n <= 0 or "0" in s or len(set(s)) != len(s):
        return False
    for i in range(1, len(s) - 1):
        a, b, c = int(s[i - 1]), int(s[i]), int(s[i + 1])
        if rule == RULE_NO_VALLEY and b < a and b < c:
            return False
        if rule == RULE_PEAKS_ONLY and not (b > a and b > c):
            return False
    return True


# Prefix counts by brute force up to 30000, built once.
BRUTE_LIMIT = 30000
PREFIX = {}
for _rule in (RULE_NO_VALLEY, RULE_PEAKS_ONLY):
    acc, arr = 0, [0]
    for _x in range(1, BRUTE_LIMIT + 1):
        acc += brute_is(_x, _rule)
        arr.append(acc)
    PREFIX[_rule] = arr


class TestChecker(unittest.TestCase):
    def test_record_examples(self):
        self.assertTrue(is_perfect_wake(196))
        self.assertTrue(is_perfect_wake(23))
        self.assertTrue(is_perfect_wake(12463))
        self.assertFalse(is_perfect_wake(1546))
        self.assertFalse(is_perfect_wake(320))
        self.assertFalse(is_perfect_wake(34321))
        self.assertTrue(is_perfect_wake(123))

    def test_minority_rule(self):
        self.assertFalse(is_perfect_wake(123, RULE_PEAKS_ONLY))
        self.assertTrue(is_perfect_wake(196, RULE_PEAKS_ONLY))
        self.assertTrue(is_perfect_wake(23, RULE_PEAKS_ONLY))
        self.assertFalse(is_perfect_wake(12463, RULE_PEAKS_ONLY))

    def test_edges(self):
        self.assertFalse(is_perfect_wake(0))
        self.assertFalse(is_perfect_wake(-5))
        self.assertTrue(is_perfect_wake(7))
        self.assertFalse(is_perfect_wake(11))
        self.assertTrue(is_perfect_wake(123498765))
        self.assertFalse(is_perfect_wake(1234567891))  # ten digits must repeat

    def test_bad_rule(self):
        with self.assertRaises(ValueError):
            is_perfect_wake(12, "nope")


class TestCount(unittest.TestCase):
    def test_small(self):
        self.assertEqual(count_perfect_wake(0), 0)
        self.assertEqual(count_perfect_wake(-3), 0)
        self.assertEqual(count_perfect_wake(1), 1)
        self.assertEqual(count_perfect_wake(9), 9)
        self.assertEqual(count_perfect_wake(10), 9)
        self.assertEqual(count_perfect_wake(99), 9 + 72)

    def test_9999(self):
        expected = sum(count_exactly_k_digits_closed(k) for k in range(1, 5))
        self.assertEqual(count_perfect_wake(9999), expected)
        self.assertEqual(count_perfect_wake(9999), PREFIX[RULE_NO_VALLEY][9999])

    def test_large_values_saturate(self):
        self.assertEqual(TOTAL_NO_VALLEY, 9841)
        self.assertEqual(count_perfect_wake(987654321), 9841)
        self.assertEqual(count_perfect_wake(10**18), 9841)
        self.assertEqual(len(generate_perfect_wake(10**9)), 9841)

    def test_exhaustive_against_brute(self):
        for rule in (RULE_NO_VALLEY, RULE_PEAKS_ONLY):
            for n in list(range(1, 400)) + [999, 1000, 4321, 9876, 12463, 29999, 30000]:
                self.assertEqual(count_perfect_wake(n, rule), PREFIX[rule][n], (rule, n))

    def test_randomized(self):
        rng = random.Random(18)
        for _ in range(300):
            rule = rng.choice((RULE_NO_VALLEY, RULE_PEAKS_ONLY))
            n = rng.randint(1, BRUTE_LIMIT)
            self.assertEqual(count_perfect_wake(n, rule), PREFIX[rule][n], (rule, n))
            lo = rng.randint(1, n)
            self.assertEqual(
                count_perfect_wake_range(lo, n, rule),
                PREFIX[rule][n] - PREFIX[rule][lo - 1],
            )

    def test_generator_matches_dp(self):
        rng = random.Random(7)
        for _ in range(20):
            n = rng.randint(1, 10**7)
            self.assertEqual(len(generate_perfect_wake(n)), count_perfect_wake(n))
        self.assertEqual(
            generate_perfect_wake(5000), [x for x in range(1, 5001) if brute_is(x)]
        )


class TestAdversarial(unittest.TestCase):
    def test_tight_boundaries(self):
        # n just below and at perfect numbers, where the tight flag matters.
        for n in (987654320, 987654321, 987654322, 123456789, 123456788, 98765, 98764):
            self.assertEqual(count_perfect_wake(n), len(generate_perfect_wake(n)), n)

    def test_end_digit_creates_valley_at_neighbor(self):
        # The last digit 5 makes 1 a valley in 315, and the first digit 9 does in 914.
        self.assertFalse(is_perfect_wake(315))
        self.assertFalse(is_perfect_wake(914))
        self.assertTrue(is_perfect_wake(135))
        self.assertTrue(is_perfect_wake(531))

    def test_huge_n_and_powers_of_ten(self):
        for k in range(1, 20):
            want = sum(count_exactly_k_digits_closed(j) for j in range(1, min(k, 9) + 1))
            self.assertEqual(count_perfect_wake(10**k - 1), want, k)
            self.assertEqual(count_perfect_wake(10**k), want, k)


class TestVariants(unittest.TestCase):
    def test_exactly_k(self):
        for k in range(0, 11):
            self.assertEqual(count_exactly_k_digits(k), count_exactly_k_digits_closed(k))
        self.assertEqual(count_exactly_k_digits(1), 9)
        self.assertEqual(count_exactly_k_digits(2), 72)
        self.assertEqual(count_exactly_k_digits(9), 256)

    def test_exactly_k_minority(self):
        # Only lengths up to 3 can satisfy the peaks-only rule.
        self.assertEqual(count_exactly_k_digits(4, RULE_PEAKS_ONLY), 0)
        self.assertEqual(count_exactly_k_digits(2, RULE_PEAKS_ONLY), 72)
        # Length 3: pick 3 digits, the largest sits in the middle, 2 orders.
        self.assertEqual(count_exactly_k_digits(3, RULE_PEAKS_ONLY), 84 * 2)

    def test_range_edges(self):
        self.assertEqual(count_perfect_wake_range(10, 5), 0)
        self.assertEqual(count_perfect_wake_range(0, 9), 9)
        self.assertEqual(count_perfect_wake_range(196, 196), 1)
        self.assertEqual(count_perfect_wake_range(1546, 1546), 0)


if __name__ == "__main__":
    unittest.main()

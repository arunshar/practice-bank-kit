"""Tests for b068. Run with: practicebank test b068 --target solution"""

import random
import unittest
from collections import Counter
from itertools import combinations

from solution import (
    count_below,
    largest_at_most,
    largest_below,
    largest_below_limited,
    largest_below_signed,
    largest_below_text,
    smallest_above,
)

ALL_SETS = [
    list(chosen) for size in range(11) for chosen in combinations(range(10), size)
]


def is_valid(number, digits):
    """Tell whether a non-negative number uses only the given digits."""
    return all(int(char) in digits for char in str(number))


def fits_pool(number, pool):
    """Tell whether the pool has enough copies of every digit of number."""
    need = Counter(int(char) for char in str(number))
    have = Counter(pool)
    return all(have[digit] >= count for digit, count in need.items())


def brute_below(n, digits):
    for number in range(n - 1, -1, -1):
        if is_valid(number, digits):
            return number
    return -1


def random_case(rng, limit):
    """Pick a digit set, and an n that often uses mostly allowed digits."""
    digits = rng.sample(range(10), rng.randint(1, 5))
    if rng.random() < 0.5:
        return rng.randrange(limit), digits
    chars = [str(rng.choice(digits)) for _ in range(rng.randint(1, len(str(limit)) - 1))]
    if rng.random() < 0.5:
        chars[rng.randrange(len(chars))] = str(rng.randrange(10))
    return int("".join(chars)), digits


class BaseProblem(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(largest_below(23415, [2, 4, 9]), 22999)

    def test_bank_examples(self):
        cases = [
            (2212, [2, 4, 9], 999),
            (4429, [2, 4, 9], 4424),
            (4422, [2, 4, 9], 4299),
            (999, [9], 99),
            (100, [0, 1], 11),
            (1000, [0], 0),
            (7, [7], -1),
            (3, [5, 8], -1),
        ]
        for n, digits, expected in cases:
            with self.subTest(n=n, digits=digits):
                self.assertEqual(largest_below(n, digits), expected)

    def test_zero_bound_has_no_answer(self):
        self.assertEqual(largest_below(0, [0, 1, 2]), -1)

    def test_zero_is_an_answer_only_when_allowed(self):
        self.assertEqual(largest_below(1, [0]), 0)
        self.assertEqual(largest_below(1, [1]), -1)

    def test_no_leading_zero(self):
        self.assertEqual(largest_below(10, [0, 5]), 5)
        self.assertEqual(largest_below(200, [0, 2]), 22)

    def test_empty_digit_set(self):
        self.assertEqual(largest_below(50, []), -1)

    def test_order_and_repeats_do_not_matter(self):
        self.assertEqual(largest_below(23415, [9, 2, 4, 2, 9]), 22999)
        self.assertEqual(largest_below(23415, {9, 4, 2}), 22999)

    def test_all_digits_gives_n_minus_one(self):
        for n in (1, 10, 100, 1001, 98760):
            self.assertEqual(largest_below(n, range(10)), n - 1)

    def test_drop_position_with_zero_and_ties(self):
        cases = [
            (4022, [2, 4], 2444),  # The 0 is not allowed and has nothing below it.
            (2000, [0, 2], 222),  # The only smaller first digit would be a leading zero.
            (2001, [0, 2], 2000),
            (10**12, [0, 9], 10**12 - 1),
            (5050, [0, 5], 5005),
        ]
        for n, digits, expected in cases:
            with self.subTest(n=n, digits=digits):
                self.assertEqual(largest_below(n, digits), expected)

    def test_bad_digits(self):
        for bad in (-1, 10, "2", 2.0, True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                largest_below(100, [1, bad])

    def test_bad_bound(self):
        for bad in (-1, "12", 1.5, True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                largest_below(bad, [1])

    def test_every_digit_set_on_small_bounds(self):
        for digits in ALL_SETS:
            allowed = set(digits)
            expected = -1  # The largest valid number seen below n.
            for n in range(125):
                self.assertEqual(largest_below(n, digits), expected, (n, digits))
                if is_valid(n, allowed):
                    expected = n

    def test_random_against_brute_force(self):
        rng = random.Random(68)
        for _ in range(1500):
            n, digits = random_case(rng, 10000)
            self.assertEqual(largest_below(n, digits), brute_below(n, digits), (n, digits))


class DigitString(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(largest_below_text("23415", [2, 4, 9]), "22999")
        self.assertEqual(largest_below_text("1000", [0]), "0")
        self.assertIsNone(largest_below_text("7", [7]))
        self.assertIsNone(largest_below_text("0", [0]))
        self.assertIsNone(largest_below_text("12", []))

    def test_long_inputs(self):
        size = 200_000
        self.assertEqual(largest_below_text("9" * size, [9]), "9" * (size - 1))
        self.assertEqual(
            largest_below_text("2" * size, [1, 2]), "2" * (size - 1) + "1"
        )
        self.assertEqual(
            largest_below_text("3" + "2" * (size - 1) + "1", [2, 3, 8]),
            "2" + "8" * size,
        )

    def test_bad_text(self):
        for bad in ("", "-5", "1 2", "007", "00", "\u0663", "1\uff12", "\u00b2", "1.5", "7\n"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                largest_below_text(bad, [1])


class AtMost(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(largest_at_most(2249, [2, 4, 9]), 2249)
        self.assertEqual(largest_at_most(23415, [2, 4, 9]), 22999)
        self.assertEqual(largest_at_most(0, [0]), 0)
        self.assertEqual(largest_at_most(0, [1]), -1)

    def test_random(self):
        rng = random.Random(681)
        for _ in range(600):
            n, digits = random_case(rng, 10000)
            self.assertEqual(largest_at_most(n, digits), brute_below(n + 1, digits))

    def test_errors(self):
        with self.assertRaises(ValueError):
            largest_at_most(-1, [1])
        with self.assertRaises(ValueError):
            largest_at_most(5, [-5])


class SmallestAbove(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(smallest_above(23415, [2, 4, 9]), 24222)
        self.assertEqual(smallest_above(999, [2, 4, 9]), 2222)
        self.assertEqual(smallest_above(99, [0, 5]), 500)
        self.assertEqual(smallest_above(0, [0, 3]), 3)
        self.assertEqual(smallest_above(5, [0]), -1)
        self.assertEqual(smallest_above(5, []), -1)

    def test_every_digit_set_on_small_bounds(self):
        # Any nonzero digit d gives the valid number ddd, which is above 105.
        for digits in ALL_SETS:
            if not any(digits):
                continue
            allowed = set(digits)
            valid = [m for m in range(1000) if is_valid(m, allowed)]
            position = 0
            for n in range(105):
                while valid[position] <= n:
                    position += 1
                self.assertEqual(smallest_above(n, digits), valid[position], (n, digits))

    def test_errors(self):
        with self.assertRaises(ValueError):
            smallest_above(-1, [1])
        with self.assertRaises(ValueError):
            smallest_above(1, [10])


class LimitedDigits(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(largest_below_limited(23415, [2, 4, 9]), 942)
        self.assertEqual(largest_below_limited(23415, [9, 9, 4, 2, 2]), 22994)
        self.assertEqual(largest_below_limited(222, [2, 2, 1, 0]), 221)
        self.assertEqual(largest_below_limited(221, [2, 2, 1, 0]), 220)
        self.assertEqual(largest_below_limited(220, [2, 2, 1, 0]), 212)

    def test_edges(self):
        self.assertEqual(largest_below_limited(5, []), -1)
        self.assertEqual(largest_below_limited(0, [0, 1]), -1)
        self.assertEqual(largest_below_limited(5, [7]), -1)
        self.assertEqual(largest_below_limited(50, [0]), 0)
        self.assertEqual(largest_below_limited(100, [0, 0, 0]), 0)

    def test_random(self):
        rng = random.Random(682)
        for _ in range(1000):
            pool = [rng.randrange(10) for _ in range(rng.randint(0, 6))]
            n = rng.randrange(3000)
            if pool and rng.random() < 0.5:
                n = int("".join(map(str, rng.sample(pool, min(len(pool), 4)))))
            expected = next(
                (m for m in range(n - 1, -1, -1) if fits_pool(m, pool)), -1
            )
            self.assertEqual(largest_below_limited(n, pool), expected, (n, pool))

    def test_errors(self):
        with self.assertRaises(ValueError):
            largest_below_limited(-1, [1])
        with self.assertRaises(ValueError):
            largest_below_limited(3, [-1])


class Signed(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(largest_below_signed(23415, [2, 4, 9]), 22999)
        self.assertEqual(largest_below_signed(-23415, [2, 4, 9]), -24222)
        self.assertEqual(largest_below_signed(2, [2, 4, 9]), -2)
        self.assertEqual(largest_below_signed(1, [1]), -1)
        self.assertEqual(largest_below_signed(0, [0, 6]), -6)
        self.assertEqual(largest_below_signed(1, [0, 6]), 0)
        self.assertIsNone(largest_below_signed(0, [0]))
        self.assertIsNone(largest_below_signed(9, []))

    def test_random(self):
        rng = random.Random(683)
        for _ in range(500):
            digits = rng.sample(range(10), rng.randint(1, 4))
            n = rng.randint(-300, 300)
            # Any nonzero digit d gives -dddd, so the scan can stop at -10000.
            expected = next(
                (m for m in range(n - 1, -10000, -1) if is_valid(abs(m), digits)),
                None,
            )
            self.assertEqual(largest_below_signed(n, digits), expected, (n, digits))

    def test_errors(self):
        with self.assertRaises(ValueError):
            largest_below_signed("5", [1])
        with self.assertRaises(ValueError):
            largest_below_signed(-5, [11])


class CountBelow(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_below(100, [2, 4, 9]), 12)
        self.assertEqual(count_below(10, [0, 1]), 2)
        self.assertEqual(count_below(0, [0, 1]), 0)
        self.assertEqual(count_below(500, []), 0)
        self.assertEqual(count_below(12345, range(10)), 12345)
        self.assertEqual(count_below(1000, [0]), 1)
        self.assertEqual(count_below(1112, [1]), 4)

    def test_long_bound(self):
        # Digits 0 and 1 write the binary numbers, so the count is the binary value.
        text = "1101" * 1000
        self.assertEqual(count_below(int(text), [0, 1]), int(text, 2))

    def test_every_digit_set_on_small_bounds(self):
        for digits in ALL_SETS:
            allowed = set(digits)
            seen = 0
            for n in range(125):
                self.assertEqual(count_below(n, digits), seen, (n, digits))
                seen += is_valid(n, allowed)

    def test_random(self):
        rng = random.Random(684)
        for _ in range(150):
            n, digits = random_case(rng, 10000)
            expected = sum(is_valid(m, digits) for m in range(n))
            self.assertEqual(count_below(n, digits), expected, (n, digits))

    def test_errors(self):
        with self.assertRaises(ValueError):
            count_below(-1, [1])
        with self.assertRaises(ValueError):
            count_below(1, [-1])


if __name__ == "__main__":
    unittest.main()

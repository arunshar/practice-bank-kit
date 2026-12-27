import random
import unittest

from solution import (
    digit_square_sum,
    is_happy,
    is_happy_decimal,
    is_happy_fixed_memory,
)

MAX_INT = 2**31 - 1
HAPPY_TO_100 = [1, 7, 10, 13, 19, 23, 28, 31, 32, 44,
                49, 68, 70, 79, 82, 86, 91, 94, 97, 100]
UNHAPPY_LOOP = [4, 16, 37, 58, 89, 145, 42, 20]
BAD_INTEGERS = [0, -1, -19, True, False, 1.0, 19.0, "19", None]
# Values on each side of the places where the size of a value matters.
EDGES = [1, 2, 4, 7, 9, 10, 99, 100, 243, 244, 730, 810, 999, 1000,
         10**9, 1_999_999_999, MAX_INT - 1, MAX_INT, MAX_INT + 1,
         10**18 - 1, 10**18, 2**63 - 1]


def brute_step(n):
    return sum(int(character) ** 2 for character in str(n))


def brute_happy(n):
    """Take 400 steps blindly. That is more than any path without a repeat."""
    for _ in range(400):
        n = brute_step(n)
    return n == 1


class DigitSquareSumTest(unittest.TestCase):
    def test_source_chain(self):
        chain = [19, 82, 68, 100, 1, 1]
        for current, following in zip(chain, chain[1:]):
            self.assertEqual(digit_square_sum(current), following)

    def test_unhappy_loop(self):
        for current, following in zip(UNHAPPY_LOOP, UNHAPPY_LOOP[1:] + [4]):
            self.assertEqual(digit_square_sum(current), following)

    def test_large_sums(self):
        self.assertEqual(digit_square_sum(999), 243)
        self.assertEqual(digit_square_sum(1_999_999_999), 730)
        self.assertEqual(digit_square_sum(9_999_999_999), 810)
        self.assertEqual(digit_square_sum(MAX_INT), 260)

    def test_bad_input(self):
        for bad in BAD_INTEGERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                digit_square_sum(bad)


class HappyTest(unittest.TestCase):
    checks = [staticmethod(is_happy), staticmethod(is_happy_fixed_memory)]

    def run_checks(self, n, expected):
        for check in self.checks:
            with self.subTest(n=n, check=check):
                self.assertIs(check(n), expected)

    def test_source_examples(self):
        self.run_checks(19, True)
        self.run_checks(2, False)

    def test_my_examples(self):
        self.run_checks(1, True)
        self.run_checks(7, True)
        self.run_checks(4, False)
        self.run_checks(MAX_INT, False)

    def test_first_hundred(self):
        for check in self.checks:
            self.assertEqual([n for n in range(1, 101) if check(n)], HAPPY_TO_100)

    def test_every_value_to_2000(self):
        expected = [brute_happy(n) for n in range(1, 2001)]
        for check in self.checks:
            self.assertEqual([check(n) for n in range(1, 2001)], expected)

    def test_edges(self):
        for n in EDGES:
            self.run_checks(n, brute_happy(n))

    def test_random_against_brute_force(self):
        rng = random.Random(34)
        for _ in range(1500):
            n = rng.randint(1, min(MAX_INT, 10 ** rng.randint(1, 10)))
            expected = brute_happy(n)
            for check in self.checks:
                self.assertIs(check(n), expected, n)

    def test_random_values_above_the_limit(self):
        rng = random.Random(340)
        for _ in range(500):
            n = rng.randrange(MAX_INT, 10**30)
            expected = brute_happy(n)
            for check in self.checks:
                self.assertIs(check(n), expected, n)

    def test_digit_order_and_zeros_do_not_matter(self):
        rng = random.Random(341)
        for _ in range(300):
            digits = list(str(rng.randint(1, MAX_INT)))
            expected = brute_happy(int("".join(digits)))
            digits.append("0")
            rng.shuffle(digits)
            for check in self.checks:
                self.assertIs(check(int("".join(digits))), expected)

    def test_every_loop_member_is_unhappy(self):
        for n in UNHAPPY_LOOP:
            self.run_checks(n, False)

    def test_bad_input(self):
        for check in self.checks:
            for bad in BAD_INTEGERS:
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    check(bad)


class DecimalTextTest(unittest.TestCase):
    def test_examples(self):
        self.assertIs(is_happy_decimal("19"), True)
        self.assertIs(is_happy_decimal("2"), False)
        self.assertIs(is_happy_decimal("0019"), True)
        self.assertIs(is_happy_decimal("1"), True)

    def test_very_long_text(self):
        # A 1 and many zeros sum to 1. A thousand 1s sum to 1000, then to 1.
        self.assertIs(is_happy_decimal("1" + "0" * 1_000_000), True)
        self.assertIs(is_happy_decimal("1" * 1000), True)
        self.assertIs(is_happy_decimal("1" * 20_000), False)

    def test_random_against_brute_force(self):
        rng = random.Random(3400)
        for _ in range(500):
            n = rng.randrange(1, 10 ** rng.randint(1, 60))
            text = "0" * rng.randint(0, 3) + str(n)
            self.assertIs(is_happy_decimal(text), brute_happy(n), text)

    def test_bad_text(self):
        bad_texts = ["", "0", "000", "-19", "+19", " 19", "19\n", "1_9", "1.9",
                     "x", "\u0661\u0669", "\uff11\uff19", "1\u0669", "\u00b2", "1\x00", 19, None, b"19"]
        for bad in bad_texts:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                is_happy_decimal(bad)


if __name__ == "__main__":
    unittest.main()

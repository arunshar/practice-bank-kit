"""Tests for u039. The brute force counts up or down one number at a time."""
import random
import unittest

from solution import (
    closest_palindrome,
    next_palindrome,
    next_palindrome_within,
    previous_palindrome,
    smallest_palindrome_at_least,
)


def is_palindrome(value):
    text = str(value)
    return text == text[::-1]


def brute_at_least(value):
    while not is_palindrome(value):
        value += 1
    return value


def brute_below(value):
    value -= 1
    while value >= 0 and not is_palindrome(value):
        value -= 1
    return value if value >= 0 else None


def brute_closest(value):
    distance = 1
    while True:
        if value - distance >= 0 and is_palindrome(value - distance):
            return value - distance
        if is_palindrome(value + distance):
            return value + distance
        distance += 1


BAD_NUMBERS = ["", "012", "00", "-1", "+1", " 1", "1 ", "1.0", "12a", "1_0", "\u0661", "\u00b2", None, 12]


class BaseProblem(unittest.TestCase):
    def test_source_examples(self):
        for n, want in [("123", "131"), ("12932", "13031"), ("808", "808")]:
            self.assertEqual(smallest_palindrome_at_least(n), want, n)

    def test_bank_examples(self):
        cases = [("0", "0"), ("10", "11"), ("1000", "1001"), ("1992", "2002"), ("999", "999")]
        for n, want in cases:
            self.assertEqual(smallest_palindrome_at_least(n), want, n)

    def test_single_digits(self):
        for digit in "0123456789":
            self.assertEqual(smallest_palindrome_at_least(digit), digit)

    def test_carry_inside_the_number(self):
        cases = [("1999", "2002"), ("19992", "20002"), ("8998", "8998"), ("8999", "9009"), ("98", "99"),
                 ("9998", "9999"), ("12999", "13031")]
        for n, want in cases:
            self.assertEqual(smallest_palindrome_at_least(n), want, n)

    def test_eighteen_digits(self):
        cases = [
            ("999999999999999998", "999999999999999999"),
            ("100000000000000000", "100000000000000001"),
            ("123456789987654322", "123456790097654321"),
            ("199999999999999999", "200000000000000002"),
        ]
        for n, want in cases:
            self.assertEqual(smallest_palindrome_at_least(n), want, n)

    def test_every_small_number(self):
        for value in range(20001):
            self.assertEqual(smallest_palindrome_at_least(str(value)), str(brute_at_least(value)), value)

    def test_random_numbers(self):
        rng = random.Random(39)
        for _ in range(400):
            value = rng.randrange(10 ** rng.randint(5, 7))
            self.assertEqual(smallest_palindrome_at_least(str(value)), str(brute_at_least(value)), value)

    def test_very_long_number(self):
        n = "1" + "0" * 9998 + "2"
        self.assertEqual(smallest_palindrome_at_least(n), "1" + "0" * 4998 + "11" + "0" * 4998 + "1")

    def test_bad_input(self):
        for bad in BAD_NUMBERS:
            with self.assertRaises(ValueError, msg=repr(bad)):
                smallest_palindrome_at_least(bad)


class Variants(unittest.TestCase):
    def test_next_examples(self):
        cases = [("808", "818"), ("999", "1001"), ("0", "1"), ("8", "9"), ("9", "11"), ("99", "101"),
                 ("123", "131"), ("1991", "2002")]
        for n, want in cases:
            self.assertEqual(next_palindrome(n), want, n)

    def test_previous_examples(self):
        cases = [("1000", "999"), ("0", None), ("1", "0"), ("10", "9"), ("11", "9"), ("101", "99"),
                 ("1001", "999"), ("2002", "1991"), ("131", "121"), ("100", "99")]
        for n, want in cases:
            self.assertEqual(previous_palindrome(n), want, n)

    def test_closest_examples(self):
        cases = [("123", "121"), ("1", "0"), ("0", "1"), ("10", "9"), ("11", "9"), ("99", "101"),
                 ("1000", "999"), ("999", "1001"), ("12932", "12921")]
        for n, want in cases:
            self.assertEqual(closest_palindrome(n), want, n)

    def test_every_small_number(self):
        for value in range(20001):
            n = str(value)
            below = brute_below(value)
            self.assertEqual(next_palindrome(n), str(brute_at_least(value + 1)), n)
            self.assertEqual(previous_palindrome(n), None if below is None else str(below), n)
            self.assertEqual(closest_palindrome(n), str(brute_closest(value)), n)

    def test_random_numbers(self):
        rng = random.Random(564)
        for _ in range(300):
            value = rng.randrange(1, 10 ** rng.randint(5, 7))
            n = str(value)
            self.assertEqual(next_palindrome(n), str(brute_at_least(value + 1)), n)
            self.assertEqual(previous_palindrome(n), str(brute_below(value)), n)
            self.assertEqual(closest_palindrome(n), str(brute_closest(value)), n)

    def test_within_limit(self):
        cases = [("123", "130", "123"), ("123", "131", "131"), ("808", "808", "808"), ("808", "817", "808"),
                 ("808", "818", "818"), ("999", "1000", "999"), ("999", "1001", "1001"), ("50", "7", "50"),
                 ("99", "1000", "101"), ("0", "0", "0")]
        for n, limit, want in cases:
            self.assertEqual(next_palindrome_within(n, limit), want, (n, limit))

    def test_very_long_numbers(self):
        nines = "9" * 9999
        self.assertEqual(next_palindrome(nines), "1" + "0" * 9998 + "1")
        self.assertEqual(previous_palindrome("1" + "0" * 9999), nines)
        self.assertEqual(closest_palindrome("1" + "0" * 9999), nines)

    def test_bad_input(self):
        for bad in BAD_NUMBERS:
            for function in (next_palindrome, previous_palindrome, closest_palindrome):
                with self.assertRaises(ValueError, msg=repr(bad)):
                    function(bad)
            with self.assertRaises(ValueError, msg=repr(bad)):
                next_palindrome_within(bad, "5")
            with self.assertRaises(ValueError, msg=repr(bad)):
                next_palindrome_within("5", bad)


class Adversarial(unittest.TestCase):
    @staticmethod
    def nearby_palindromes(value):
        """Integer-based candidates that must contain both neighbors of value."""
        text = str(value)
        length = len(text)
        half = int(text[: (length + 1) // 2])
        found = {0, 10 ** (length - 1) - 1, 10 ** length + 1}
        for left in (half - 1, half, half + 1):
            if left >= 0:
                part = str(left)
                found.add(int(part + (part[:-1] if length % 2 else part)[::-1]))
        return {number for number in found if is_palindrome(number)}

    def test_long_numbers_around_palindromes(self):
        rng = random.Random(3939)
        for _ in range(4000):
            base = rng.randrange(10 ** rng.randint(1, 18))
            base = rng.choice(sorted(self.nearby_palindromes(base)))
            value = max(0, base + rng.randint(-2, 2))
            near = self.nearby_palindromes(value)
            n = str(value)
            above = min(p for p in near if p > value)
            below = max((p for p in near if p < value), default=None)
            self.assertEqual(smallest_palindrome_at_least(n), n if value in near else str(above), n)
            self.assertEqual(next_palindrome(n), str(above), n)
            self.assertEqual(previous_palindrome(n), None if below is None else str(below), n)

    def test_powers_of_ten_and_their_neighbors(self):
        for zeros in range(1, 18):
            power = 10 ** zeros
            self.assertEqual(smallest_palindrome_at_least(str(power - 1)), str(power - 1))
            self.assertEqual(smallest_palindrome_at_least(str(power)), str(power + 1))
            self.assertEqual(next_palindrome(str(power - 1)), str(power + 1))
            self.assertEqual(previous_palindrome(str(power + 1)), str(power - 1))
            self.assertEqual(closest_palindrome(str(power)), str(power - 1))


if __name__ == "__main__":
    unittest.main()

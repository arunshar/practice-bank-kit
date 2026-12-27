"""Tests for q024. The brute force moves away from the number one step at a time."""
import random
import unittest

from solution import (
    closest_palindrome,
    closest_palindromes,
    next_palindrome,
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
    """Every palindrome at the smallest distance from value, smaller first."""
    distance = 1
    while True:
        found = [v for v in (value - distance, value + distance) if v >= 0 and is_palindrome(v)]
        if found:
            return found
        distance += 1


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


BAD_NUMBERS = ["", "012", "00", "-1", "+1", " 1", "1 ", "1.0", "12a", "1_0", "\u0661", "\u00b2", "\uff11", "1\u0662", "12\n", b"12", None, 12]


class ClosestPalindrome(unittest.TestCase):
    def test_question_examples(self):
        cases = [("123", "121"), ("1", "0"), ("128", "131"), ("33", "22"), ("1000", "999"),
                 ("999", "1001"), ("1992", "1991"), ("0", "1")]
        for n, want in cases:
            self.assertEqual(closest_palindrome(n), want, n)

    def test_single_digits(self):
        for value in range(1, 10):
            self.assertEqual(closest_palindrome(str(value)), str(value - 1))

    def test_length_changes(self):
        cases = [("10", "9"), ("11", "9"), ("12", "11"), ("99", "101"), ("100", "99"), ("101", "99"),
                 ("102", "101"), ("1001", "999"), ("1002", "1001"), ("998", "999"), ("9999", "10001")]
        for n, want in cases:
            self.assertEqual(closest_palindrome(n), want, n)

    def test_powers_of_ten_and_their_neighbors(self):
        for zeros in range(1, 19):
            power = 10 ** zeros
            self.assertEqual(closest_palindrome(str(power)), str(power - 1))
            self.assertEqual(closest_palindrome(str(power + 1)), str(power - 1))
            if zeros > 1:
                self.assertEqual(closest_palindrome(str(power - 1)), str(power + 1))

    def test_eighteen_digits(self):
        cases = [
            ("999999999999999999", "1000000000000000001"),
            ("999999999999999998", "999999999999999999"),
            ("100000000000000000", "99999999999999999"),
            ("199999999999999999", "200000000000000002"),
            ("123456789987654322", "123456789987654321"),
        ]
        for n, want in cases:
            self.assertEqual(closest_palindrome(n), want, n)

    def test_every_small_number(self):
        for value in range(20001):
            want = [str(v) for v in brute_closest(value)]
            self.assertEqual(closest_palindrome(str(value)), want[0], value)
            self.assertEqual(closest_palindromes(str(value)), want, value)

    def test_random_numbers(self):
        rng = random.Random(564)
        for _ in range(400):
            value = rng.randrange(10 ** rng.randint(5, 7))
            want = [str(v) for v in brute_closest(value)]
            self.assertEqual(closest_palindrome(str(value)), want[0], value)
            self.assertEqual(closest_palindromes(str(value)), want, value)

    def test_very_long_numbers(self):
        nines = "9" * 9999
        self.assertEqual(closest_palindrome("1" + "0" * 9999), nines)
        self.assertEqual(closest_palindrome(nines), "1" + "0" * 9998 + "1")
        self.assertEqual(closest_palindrome("1" + "0" * 9998 + "2"), "1" + "0" * 9998 + "1")

    def test_carry_and_borrow_through_the_middle(self):
        cases = [("1999", "2002"), ("19991", "20002"), ("20002", "19991"),
                 ("29992", "30003"), ("2001", "2002"), ("2002", "1991"), ("10901", "10801"),
                 ("11011", "11111"), ("109901", "110011"), ("110011", "109901")]
        for n, want in cases:
            value = int(n)
            self.assertEqual(want, str(brute_closest(value)[0]), n)
            self.assertEqual(closest_palindrome(n), want, n)

    def test_random_long_numbers_against_integers(self):
        rng = random.Random(24)
        for _ in range(500):
            digits = rng.randint(19, 60)
            kept = rng.randint(1, digits)
            text = rng.choice("123456789") + "".join(rng.choice("0189") for _ in range(kept - 1))
            value = int(text + rng.choice("09") * (digits - kept))
            near = nearby_palindromes(value) - {value}
            gap = min(abs(p - value) for p in near)
            want = [str(p) for p in sorted(near) if abs(p - value) == gap]
            self.assertEqual(closest_palindromes(str(value)), want, value)

    def test_bad_input(self):
        for bad in BAD_NUMBERS:
            with self.assertRaises(ValueError, msg=repr(bad)):
                closest_palindrome(bad)


class Variants(unittest.TestCase):
    def test_next(self):
        cases = [("808", "818"), ("999", "1001"), ("0", "1"), ("8", "9"), ("9", "11"), ("99", "101"),
                 ("123", "131"), ("1991", "2002")]
        for n, want in cases:
            self.assertEqual(next_palindrome(n), want, n)

    def test_previous(self):
        cases = [("1000", "999"), ("0", None), ("1", "0"), ("10", "9"), ("11", "9"), ("101", "99"),
                 ("1001", "999"), ("2002", "1991"), ("131", "121"), ("100", "99")]
        for n, want in cases:
            self.assertEqual(previous_palindrome(n), want, n)

    def test_at_least(self):
        cases = [("808", "808"), ("123", "131"), ("0", "0"), ("10", "11"), ("1000", "1001"),
                 ("1992", "2002"), ("999", "999"), ("12932", "13031"), ("12999", "13031")]
        for n, want in cases:
            self.assertEqual(smallest_palindrome_at_least(n), want, n)

    def test_ties(self):
        cases = [("10", ["9", "11"]), ("123", ["121"]), ("128", ["131"]), ("33", ["22", "44"]),
                 ("1", ["0", "2"]), ("9", ["8"]), ("0", ["1"]), ("1000", ["999", "1001"])]
        for n, want in cases:
            self.assertEqual(closest_palindromes(n), want, n)

    def test_every_small_number(self):
        for value in range(20001):
            n = str(value)
            below = brute_below(value)
            self.assertEqual(next_palindrome(n), str(brute_at_least(value + 1)), n)
            self.assertEqual(previous_palindrome(n), None if below is None else str(below), n)
            self.assertEqual(smallest_palindrome_at_least(n), str(brute_at_least(value)), n)

    def test_long_numbers_around_palindromes(self):
        rng = random.Random(3939)
        for _ in range(4000):
            base = rng.randrange(10 ** rng.randint(1, 18))
            base = rng.choice(sorted(nearby_palindromes(base)))
            value = max(0, base + rng.randint(-2, 2))
            near = nearby_palindromes(value) - {value}
            n = str(value)
            above = min(p for p in near if p > value)
            below = max((p for p in near if p < value), default=None)
            gap = min(abs(p - value) for p in near)
            nearest = [str(p) for p in sorted(near) if abs(p - value) == gap]
            self.assertEqual(next_palindrome(n), str(above), n)
            self.assertEqual(previous_palindrome(n), None if below is None else str(below), n)
            self.assertEqual(smallest_palindrome_at_least(n), n if is_palindrome(value) else str(above), n)
            self.assertEqual(closest_palindromes(n), nearest, n)
            self.assertEqual(closest_palindrome(n), nearest[0], n)

    def test_bad_input(self):
        for bad in BAD_NUMBERS:
            for function in (closest_palindromes, next_palindrome, previous_palindrome,
                             smallest_palindrome_at_least):
                with self.assertRaises(ValueError, msg=repr(bad)):
                    function(bad)


if __name__ == "__main__":
    unittest.main()

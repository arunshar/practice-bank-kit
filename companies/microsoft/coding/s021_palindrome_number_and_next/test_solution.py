"""Tests for s021. The brute force reverses strings and walks one number at a time."""
import random
import unittest

from solution import (
    is_palindrome_number,
    next_greater_palindrome,
    next_greater_palindrome_digits,
    previous_smaller_palindrome,
)


def brute_is_palindrome(value):
    text = str(value)
    return text == text[::-1]


def brute_next(value):
    value += 1
    while not brute_is_palindrome(value):
        value += 1
    return value


def brute_previous(value):
    value -= 1
    while value >= 0 and not brute_is_palindrome(value):
        value -= 1
    return value if value >= 0 else None


class NoText(int):
    """An integer that refuses to become text."""

    def _refuse(self, *args):
        raise AssertionError("part 1 must not convert the number to a string")

    __str__ = __repr__ = __format__ = _refuse


EXAMPLES = [
    (0, True, 1), (9, True, 11), (10, False, 11), (121, True, 131), (123, False, 131),
    (1000, False, 1001), (1221, True, 1331), (1992, False, 2002), (999, True, 1001),
    (-121, False, 0),
]


class PartOne(unittest.TestCase):
    def test_examples(self):
        for x, want, _ in EXAMPLES:
            self.assertIs(is_palindrome_number(x), want, x)

    def test_edges(self):
        cases = [(-1, False), (-11, False), (11, True), (12, False), (100, False), (101, True),
                 (110, False), (1001, True), (1010, False), (12321, True), (12331, False),
                 (123321, True), (1234321, True), (2147483647, False), (2147447412, True),
                 (9223372036854775807, False), (9223372036302733229, True)]
        for x, want in cases:
            self.assertIs(is_palindrome_number(x), want, x)

    def test_every_small_number(self):
        for x in range(-1000, 110000):
            self.assertIs(is_palindrome_number(x), brute_is_palindrome(x), x)

    def test_random_large_numbers(self):
        rng = random.Random(21)
        for _ in range(2000):
            left = str(rng.randrange(1, 10 ** rng.randint(1, 9)))
            text = left + rng.choice(["", rng.choice("0123456789")]) + left[::-1]
            x = int(text)
            self.assertTrue(is_palindrome_number(x), x)
            other = x + 10 ** rng.randrange(len(text))
            self.assertIs(is_palindrome_number(other), brute_is_palindrome(other), other)

    def test_no_string_conversion(self):
        self.assertTrue(is_palindrome_number(NoText(12321)))
        self.assertFalse(is_palindrome_number(NoText(12345)))

    def test_bad_type(self):
        for bad in ("121", 121.0, None, True):
            with self.assertRaises(TypeError, msg=repr(bad)):
                is_palindrome_number(bad)


class PartTwo(unittest.TestCase):
    def test_examples(self):
        for x, _, want in EXAMPLES:
            self.assertEqual(next_greater_palindrome(x), want, x)

    def test_edges(self):
        cases = [(-1, 0), (-10 ** 18, 0), (1, 2), (8, 9), (11, 22), (98, 99), (99, 101), (100, 101),
                 (101, 111), (191, 202), (1001, 1111), (1991, 2002), (9998, 9999), (9999, 10001),
                 (12932, 13031), (19991, 20002), (99899, 99999)]
        for x, want in cases:
            self.assertEqual(next_greater_palindrome(x), want, x)

    def test_machine_integer_limits(self):
        cases = [(2147447412, 2147557412), (2147483647, 2147557412),
                 (9223372036302733229, 9223372037302733229),
                 (9223372036854775807, 9223372037302733229),
                 (999999999999999999, 1000000000000000001)]
        for x, want in cases:
            self.assertEqual(next_greater_palindrome(x), want, x)

    def test_every_small_number(self):
        for x in range(-50, 20001):
            self.assertEqual(next_greater_palindrome(x), brute_next(x) if x >= 0 else 0, x)

    def test_random_numbers(self):
        rng = random.Random(2021)
        for _ in range(400):
            x = rng.randrange(10 ** rng.randint(5, 8))
            self.assertEqual(next_greater_palindrome(x), brute_next(x), x)

    def test_bad_type(self):
        for bad in ("121", 121.0, None, False):
            with self.assertRaises(TypeError, msg=repr(bad)):
                next_greater_palindrome(bad)


class BeyondMachineSize(unittest.TestCase):
    def test_around_every_power_of_ten(self):
        for k in range(1, 60):
            power = 10 ** k
            self.assertEqual(next_greater_palindrome(power - 1), power + 1, k)
            self.assertEqual(next_greater_palindrome(power), power + 1, k)
            self.assertEqual(previous_smaller_palindrome(power + 1), power - 1, k)
            self.assertEqual(previous_smaller_palindrome(power), power - 1, k)
            self.assertIs(is_palindrome_number(power - 1), True)
            self.assertIs(is_palindrome_number(power), False)
            self.assertIs(is_palindrome_number(power + 1), True)

    def test_next_and_previous_undo_each_other(self):
        rng = random.Random(77)
        for _ in range(1000):
            x = rng.randrange(1, 10 ** rng.randint(1, 40))
            above, below = next_greater_palindrome(x), previous_smaller_palindrome(x)
            self.assertTrue(below < x < above, x)
            self.assertTrue(brute_is_palindrome(above) and brute_is_palindrome(below), x)
            # Nothing lies between them except x itself, when x is a palindrome.
            middle = x if brute_is_palindrome(x) else above
            self.assertEqual(next_greater_palindrome(below), middle, x)
            self.assertEqual(next_greater_palindrome_digits(str(x)), str(above), x)

    def test_part_two_makes_no_text_either(self):
        self.assertEqual(next_greater_palindrome(NoText(1992)), 2002)
        self.assertEqual(next_greater_palindrome(NoText(999)), 1001)
        self.assertEqual(previous_smaller_palindrome(NoText(1000)), 999)


class DigitStrings(unittest.TestCase):
    def test_same_answers_as_integers(self):
        for x in range(20001):
            self.assertEqual(next_greater_palindrome_digits(str(x)), str(brute_next(x)), x)

    def test_very_long(self):
        self.assertEqual(next_greater_palindrome_digits("9" * 9999), "1" + "0" * 9998 + "1")
        self.assertEqual(next_greater_palindrome_digits("1" + "0" * 9998 + "2"),
                         "1" + "0" * 4998 + "11" + "0" * 4998 + "1")

    def test_bad_strings(self):
        for bad in ("", "012", "00", "-1", "+1", " 1", "1 ", "1.0", "12a", "1_0", "\u0661", "\u00b2"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                next_greater_palindrome_digits(bad)
        for bad in (12, None, b"12"):
            with self.assertRaises(TypeError, msg=repr(bad)):
                next_greater_palindrome_digits(bad)


class Previous(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [(1000, 999), (121, 111), (0, None), (-5, None), (1, 0), (9, 8), (10, 9), (11, 9),
                 (100, 99), (101, 99), (111, 101), (1001, 999), (2002, 1991), (20002, 19991),
                 (9223372036854775807, 9223372036302733229)]
        for x, want in cases:
            self.assertEqual(previous_smaller_palindrome(x), want, x)

    def test_every_small_number(self):
        for x in range(20001):
            self.assertEqual(previous_smaller_palindrome(x), brute_previous(x), x)

    def test_random_numbers(self):
        rng = random.Random(12)
        for _ in range(400):
            x = rng.randrange(10 ** rng.randint(5, 8))
            self.assertEqual(previous_smaller_palindrome(x), brute_previous(x), x)

    def test_bad_type(self):
        for bad in ("121", 121.0, None, True):
            with self.assertRaises(TypeError, msg=repr(bad)):
                previous_smaller_palindrome(bad)


if __name__ == "__main__":
    unittest.main()

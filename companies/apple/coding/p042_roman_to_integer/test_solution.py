import random
import unittest
from itertools import product

from solution import (
    int_to_roman,
    parse_strict_roman,
    roman_stream_to_int,
    roman_to_int,
)

VALUE = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}

ONES = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"]
TENS = ["", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC"]
HUNDREDS = ["", "C", "CC", "CCC", "CD", "D", "DC", "DCC", "DCCC", "CM"]
THOUSANDS = ["", "M", "MM", "MMM"]


def spell(n):
    """Write n digit by digit from the four literal tables."""
    return (
        THOUSANDS[n // 1000]
        + HUNDREDS[n // 100 % 10]
        + TENS[n // 10 % 10]
        + ONES[n % 10]
    )


STANDARD = {spell(n): n for n in range(1, 4000)}


def literal_rule(text):
    """Add everything, then take back twice each symbol before a larger one."""
    total = sum(VALUE[c] for c in text)
    for left, right in zip(text, text[1:]):
        if VALUE[left] < VALUE[right]:
            total -= 2 * VALUE[left]
    return total


BAD_TEXT = ["", " ", "iv", "Iv", "IV ", " IV", "I V", "A", "XIIA", "4", "\u2163", "-I", "I\n"]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        cases = {"III": 3, "LVIII": 58, "MCMXCIV": 1994, "XLIX": 49, "XVII": 17}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(roman_to_int(text), expected)

    def test_single_symbols(self):
        for text, expected in VALUE.items():
            self.assertEqual(roman_to_int(text), expected)

    def test_six_subtractive_pairs(self):
        cases = {"IV": 4, "IX": 9, "XL": 40, "XC": 90, "CD": 400, "CM": 900}
        for text, expected in cases.items():
            self.assertEqual(roman_to_int(text), expected)

    def test_range_ends_and_longest(self):
        self.assertEqual(roman_to_int("I"), 1)
        self.assertEqual(roman_to_int("MMMCMXCIX"), 3999)
        self.assertEqual(roman_to_int("MMMDCCCLXXXVIII"), 3888)

    def test_every_standard_numeral(self):
        self.assertEqual(len(STANDARD), 3999)
        for text, expected in STANDARD.items():
            self.assertEqual(roman_to_int(text), expected)

    def test_nonstandard_order_uses_the_literal_rule(self):
        cases = {"IIII": 4, "IC": 99, "IIX": 10, "VV": 10, "MMMM": 4000, "IVX": 4}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(roman_to_int(text), expected)

    def test_random_strings_against_brute_force(self):
        rng = random.Random(42)
        for _ in range(5000):
            text = "".join(rng.choices("IVXLCDM", k=rng.randint(1, 20)))
            self.assertEqual(roman_to_int(text), literal_rule(text), text)

    def test_long_input(self):
        self.assertEqual(roman_to_int("M" * 100_000), 100_000_000)

    def test_bad_text(self):
        for text in BAD_TEXT:
            with self.subTest(text=text), self.assertRaises(ValueError):
                roman_to_int(text)


class StrictTests(unittest.TestCase):
    def test_accepts_every_standard_numeral(self):
        for text, expected in STANDARD.items():
            self.assertEqual(parse_strict_roman(text), expected)

    def test_rejects_listed_cases(self):
        for text in ["IIII", "VV", "IC", "IIX", "IXI", "MMMM", "VX", "IVI", "XCX", "CMC"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_strict_roman(text)

    def test_rejects_bad_text(self):
        for text in BAD_TEXT:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_strict_roman(text)

    def test_every_string_up_to_five_symbols(self):
        for length in range(1, 6):
            for letters in product("IVXLCDM", repeat=length):
                text = "".join(letters)
                try:
                    actual = parse_strict_roman(text)
                except ValueError:
                    actual = None
                self.assertEqual(actual, STANDARD.get(text), text)


    def test_long_and_barely_too_large(self):
        for text in ["I" * 50_000, "M" * 50_000, "MMMCMXCIXI", "MMMM", "MMMIM"]:
            with self.subTest(text=text[:12]), self.assertRaises(ValueError):
                parse_strict_roman(text)


class IntToRomanTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(int_to_roman(1994), "MCMXCIV")

    def test_every_value(self):
        for n in range(1, 4000):
            self.assertEqual(int_to_roman(n), spell(n))

    def test_out_of_range(self):
        for number in [0, -1, -5, 4000, 10**9]:
            with self.subTest(number=number), self.assertRaises(ValueError):
                int_to_roman(number)

    def test_wrong_type(self):
        for number in [True, False, 5.0, "5", None]:
            with self.subTest(number=number), self.assertRaises(ValueError):
                int_to_roman(number)


class StreamTests(unittest.TestCase):
    def test_one_pass_iterator(self):
        self.assertEqual(roman_stream_to_int(iter("MCMXCIV")), 1994)
        self.assertEqual(roman_stream_to_int(c for c in "LVIII"), 58)

    def test_every_standard_numeral(self):
        for text, expected in STANDARD.items():
            self.assertEqual(roman_stream_to_int(iter(text)), expected)

    def test_random_strings_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(5000):
            text = "".join(rng.choices("IVXLCDM", k=rng.randint(1, 20)))
            self.assertEqual(roman_stream_to_int(iter(text)), literal_rule(text), text)

    def test_long_stream_and_late_error(self):
        # "IV" repeated: each I is subtracted and each V is added.
        self.assertEqual(roman_stream_to_int(c for _ in range(50_000) for c in "IV"), 200_000)
        with self.assertRaises(ValueError):
            roman_stream_to_int(iter("M" * 1000 + "\u216f"))

    def test_bad_streams(self):
        for items in [[], ["IV"], ["X", ""], ["X", "i"], ["X", "I", "?"],
                      [["I"]], [None], [5], ["X", True]]:
            with self.subTest(items=items), self.assertRaises(ValueError):
                roman_stream_to_int(iter(items))


if __name__ == "__main__":
    unittest.main()

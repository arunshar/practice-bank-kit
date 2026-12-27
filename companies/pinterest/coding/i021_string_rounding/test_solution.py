"""Tests for i021. They import only from the module `solution`."""

import random
import unittest
from fractions import Fraction

from solution import (HALF_EVEN, HALF_UP, MAX_DIGITS, round_last_digit,
                      round_string, round_to)

MODES = (HALF_EVEN, HALF_UP)
BAD_NUMBERS = ["", " ", ".", "+", "-", "-.", "e3", ".e3", "1e", "1e+", "1e1.5",
               "1.2.3", "--1", "+-1", "1-", " 1", "1 ", "1\n", "1,000", "1_000",
               "abc", "0x1", "inf", "nan", "\u0663", "1.\u0665", "1e\u0662", "\u00b2"]


def reference(value, place, mode):
    """Round an exact Fraction to a multiple of 10**place with integer math."""
    unit = Fraction(10) ** place
    size = abs(value) / unit
    count = size.numerator // size.denominator
    rest = size - count
    half = Fraction(1, 2)
    if rest > half or (rest == half and (mode == HALF_UP or count % 2 == 1)):
        count += 1
    if place >= 0:
        text = str(count * 10 ** place)
    else:
        text = str(count).zfill(1 - place)
        text = text[:place] + "." + text[place:]
    return "-" + text if value < 0 and count else text


def random_number(rng, signed=True, scientific=True):
    """Return (string, exact value). The digits favor ties and carries."""
    pool = rng.choice(["0123456789", "0459", "09", "05", "95"])
    whole = "".join(rng.choice(pool) for _ in range(rng.randint(0, 6)))
    fraction = "".join(rng.choice(pool) for _ in range(rng.randint(0, 6)))
    if not whole and not fraction:
        whole = "5"
    text = whole
    if fraction or rng.random() < 0.3:
        text += "." + fraction
    value = Fraction(int(whole + fraction), 10 ** len(fraction))
    if scientific and rng.random() < 0.4:
        shift = rng.randint(-9, 9)
        text += rng.choice("eE")
        text += rng.choice(["", "+"]) if shift >= 0 else "-"
        text += rng.choice(["", "0"]) + str(abs(shift))
        value *= Fraction(10) ** shift
    if signed:
        sign = rng.choice(["", "+", "-"])
        text = sign + text
        value = -value if sign == "-" else value
    return text, value


def power_text(k):
    return "1" + "0" * k if k >= 0 else "0." + "0" * (-k - 1) + "1"


class RoundStringTests(unittest.TestCase):
    def check(self, rows):
        for text, even, up in rows:
            with self.subTest(text=text):
                self.assertEqual(round_string(text, HALF_EVEN), even)
                self.assertEqual(round_string(text, HALF_UP), up)

    def test_source_examples(self):
        self.check([("2.5", "2", "3"), ("-.2", "0", "0"), ("2.", "2", "2"),
                    ("1e300", "1" + "0" * 300, "1" + "0" * 300),
                    ("1e3", "1000", "1000"), ("999.5", "1000", "1000")])

    def test_default_mode_is_half_even(self):
        self.assertEqual(round_string("2.5"), "2")
        self.assertEqual(round_to("250", "100"), "200")
        self.assertEqual(round_last_digit("1.25"), "1.2")

    def test_ties_on_both_sides_of_zero(self):
        self.check([("0.5", "0", "1"), ("1.5", "2", "2"), ("3.5", "4", "4"),
                    ("-0.5", "0", "-1"), ("-1.5", "-2", "-2"),
                    ("-2.5", "-2", "-3"), ("8.5", "8", "9"), ("10.5", "10", "11")])

    def test_later_digits_break_a_tie(self):
        self.check([("2.50000", "2", "3"), ("2.50001", "3", "3"),
                    ("2.49999", "2", "2"), ("0.5000000001", "1", "1"),
                    ("0.05", "0", "0"), ("0.09", "0", "0")])

    def test_carries(self):
        self.check([("9", "9", "9"), ("9.5", "10", "10"), ("99.9", "100", "100"),
                    ("9999.5", "10000", "10000"), ("-999.6", "-1000", "-1000"),
                    ("1999.7", "2000", "2000"), ("0.9", "1", "1")])

    def test_signs_and_zeros(self):
        self.check([("+7.2", "7", "7"), ("-0", "0", "0"), ("-0.0", "0", "0"),
                    ("000", "0", "0"), ("007.8", "8", "8"), ("-7", "-7", "-7"),
                    (".7", "1", "1"), ("0.", "0", "0")])

    def test_scientific_notation(self):
        self.check([("1.25e1", "12", "13"), ("1234E-2", "12", "12"),
                    ("5e-1", "0", "1"), ("5e-2", "0", "0"), ("15e-1", "2", "2"),
                    ("2.5e+003", "2500", "2500"), ("-0e5", "0", "0")])

    def test_huge_exponents(self):
        self.assertEqual(round_string("1e-999999999999"), "0")
        self.assertEqual(round_string("0e999999999999"), "0")
        self.assertEqual(round_string("1e" + "0" * 50 + "2"), "100")
        for text in ("1e999999999999", "1e" + "9" * 5000):
            with self.assertRaises(ValueError):
                round_string(text)

    def test_exponent_length_limit(self):
        # 18 digits after the leading zeros are fine, and 19 are not.
        self.assertEqual(round_string("1e-" + "9" * 18), "0")
        self.assertEqual(round_string("0e" + "0" * 30 + "9" * 18), "0")
        for text in ("1e-1" + "0" * 18, "0e1" + "0" * 18, "1e+1" + "0" * 18):
            with self.subTest(text=text), self.assertRaises(ValueError):
                round_string(text)

    def test_point_moves_far_past_the_digits(self):
        digits = "4" + "9" * 5000
        self.assertEqual(round_string(digits + "e-5001"), "0")
        self.assertEqual(round_string("0." + "0" * 5000 + "25e5001", HALF_EVEN), "2")
        self.assertEqual(round_string("0." + "0" * 5000 + "25e5001", HALF_UP), "3")
        self.assertEqual(round_string("-" + "9" * 5000 + "5e-1"), "-1" + "0" * 5000)

    def test_result_size_limit(self):
        self.assertEqual(len(round_string("1e%d" % (MAX_DIGITS - 1))), MAX_DIGITS)
        with self.assertRaises(ValueError):
            round_string("1e%d" % MAX_DIGITS)
        with self.assertRaises(ValueError):
            round_string("9" * MAX_DIGITS + ".5")

    def test_long_inputs(self):
        self.assertEqual(round_string("9" * 100_000 + ".5"), "1" + "0" * 100_000)
        zeros = "0" * 100_000
        self.assertEqual(round_string("2.5" + zeros), "2")
        self.assertEqual(round_string("2.5" + zeros + "1"), "3")

    def test_invalid_numbers(self):
        for text in BAD_NUMBERS + [None, 2.5]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                round_string(text)

    def test_invalid_mode(self):
        for call in (lambda: round_string("1", "up"),
                     lambda: round_to("1", "1", ""),
                     lambda: round_last_digit("1", "HALF")):
            with self.assertRaises(ValueError):
                call()

    def test_random_against_reference(self):
        rng = random.Random(21)
        for _ in range(8000):
            text, value = random_number(rng)
            for mode in MODES:
                self.assertEqual(round_string(text, mode),
                                 reference(value, 0, mode), (text, mode))


class RoundToTests(unittest.TestCase):
    def check(self, rows):
        for text, p, even, up in rows:
            with self.subTest(text=text, p=p):
                self.assertEqual(round_to(text, p, HALF_EVEN), even)
                self.assertEqual(round_to(text, p, HALF_UP), up)

    def test_source_examples(self):
        self.check([("12567", "100", "12600", "12600"),
                    ("1234.678", "0.1", "1234.7", "1234.7")])

    def test_precision_larger_than_input(self):
        self.check([("12", "100", "0", "0"), ("50", "100", "0", "100"),
                    ("51", "100", "100", "100"), ("-49", "100", "0", "0"),
                    ("99", "1000", "0", "0"), ("500", "1000", "0", "1000"),
                    ("0", "100", "0", "0")])

    def test_fixed_decimals(self):
        self.check([("2", "0.1", "2.0", "2.0"), ("9.96", "0.1", "10.0", "10.0"),
                    ("0.004", "0.01", "0.00", "0.00"),
                    ("0.005", "0.01", "0.00", "0.01"),
                    ("-0.04", "0.1", "0.0", "0.0"),
                    ("2.675", "0.01", "2.68", "2.68"),
                    ("0", "0.001", "0.000", "0.000"),
                    ("-.96", "0.1", "-1.0", "-1.0")])

    def test_forms_of_p(self):
        for p in ("0.1", ".1", "0.10", "1e-1", "+0.1", "10e-2"):
            self.assertEqual(round_to("3.14", p), "3.1")
        for p in ("1", "1.", "1.0", "01", "1e0"):
            self.assertEqual(round_to("3.14", p), "3")

    def test_invalid_p(self):
        for p in ["0", "-1", "-0.1", "2", "50", "0.5", "11", "101", "1.1", "0.0"] + BAD_NUMBERS:
            with self.subTest(p=p), self.assertRaises(ValueError):
                round_to("5", p)

    def test_invalid_s(self):
        with self.assertRaises(ValueError):
            round_to("", "10")

    def test_size_limit(self):
        self.assertEqual(round_to("5", "1e999999999"), "0")
        self.assertEqual(len(round_to("5", "1e-%d" % (MAX_DIGITS - 1))), MAX_DIGITS + 1)
        for text, p in (("5", "1e-%d" % MAX_DIGITS), ("0", "1e-%d" % MAX_DIGITS),
                        ("0", "1e-999999999"),
                        ("9e999999", "1e1000000")):
            with self.assertRaises(ValueError):
                round_to(text, p)

    def test_random_against_reference(self):
        rng = random.Random(121)
        for _ in range(8000):
            text, value = random_number(rng)
            k = rng.randint(-7, 7)
            for mode in MODES:
                self.assertEqual(round_to(text, power_text(k), mode),
                                 reference(value, k, mode), (text, k, mode))


class RoundLastDigitTests(unittest.TestCase):
    def test_examples(self):
        for text, even, up in [("1.26", "1.3", "1.3"), ("1.25", "1.2", "1.3"),
                               ("1.6", "2", "2"), ("127", "130", "130"),
                               ("125", "120", "130"), ("2.50", "2.5", "2.5"),
                               ("9.95", "10.0", "10.0"), ("99.5", "100", "100"),
                               ("999", "1000", "1000"), ("5", "0", "10"),
                               ("4", "0", "0"), ("6", "10", "10"),
                               ("7.", "10", "10"), (".5", "0", "1"),
                               ("0", "0", "0"), ("0.00", "0.0", "0.0")]:
            with self.subTest(text=text):
                self.assertEqual(round_last_digit(text, HALF_EVEN), even)
                self.assertEqual(round_last_digit(text, HALF_UP), up)

    def test_rejects_sign_exponent_and_bad_text(self):
        for text in ["+1", "-1", "-0", "1e3", "1E-3"] + BAD_NUMBERS:
            with self.subTest(text=text), self.assertRaises(ValueError):
                round_last_digit(text)

    def test_random_against_reference(self):
        rng = random.Random(221)
        for _ in range(4000):
            text, value = random_number(rng, signed=False, scientific=False)
            decimals = len(text) - text.index(".") - 1 if "." in text else 0
            for mode in MODES:
                self.assertEqual(round_last_digit(text, mode),
                                 reference(value, 1 - decimals, mode), (text, mode))


if __name__ == "__main__":
    unittest.main()

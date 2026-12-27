"""Tests for s065. They import only public names from solution."""
import random
import unittest

from solution import INT_MAX, INT_MIN, parse_int, parse_int_chunks, parse_int_strict

SYMBOLS = "0123456789abcdefghijklmnopqrstuvwxyz"
SPACES = " \t\n\r\f\v"
UPPER = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"))


def brute_force(text, base):
    """Cut out the digit run, add up the powers exactly, then clamp."""
    rest = text
    while rest and rest[0] in SPACES:
        rest = rest[1:]
    sign = 1
    if rest and rest[0] in "+-":
        sign = -1 if rest[0] == "-" else 1
        rest = rest[1:]
    values = []
    for character in rest:
        place = SYMBOLS[:base].find(UPPER.get(character, character))
        if place < 0:
            break
        values.append(place)
    total = sign * sum(v * base**p for p, v in enumerate(reversed(values)))
    return min(max(total, -(2**31)), 2**31 - 1)


def write_in_base(number, base):
    """Write a non-negative integer in the given base."""
    out = ""
    while True:
        number, digit = divmod(number, base)
        out = SYMBOLS[digit] + out
        if number == 0:
            return out


class ParseIntTest(unittest.TestCase):
    def check(self, cases):
        for text, base, expected in cases:
            with self.subTest(text=text, base=base):
                self.assertEqual(parse_int(text, base), expected)

    def test_constants(self):
        self.assertEqual((INT_MIN, INT_MAX), (-2147483648, 2147483647))

    def test_source_examples(self):
        self.check([("  -1A", 16, -26), ("101101", 2, 45), ("7Z", 10, 7), ("ZZ", 36, 1295)])

    def test_own_examples(self):
        self.check([
            ("", 10, 0), ("+-5", 10, 0), ("- 5", 10, 0), ("129", 2, 1),
            ("0x1A", 16, 0), ("2147483648", 10, INT_MAX), ("-80000000", 16, INT_MIN),
        ])

    def test_no_digits(self):
        self.check([("   ", 10, 0), ("+", 10, 0), ("-", 10, 0), (" -", 10, 0),
                    ("--5", 10, 0), ("++5", 10, 0), ("-+5", 10, 0), ("abc", 10, 0), ("2", 2, 0)])

    def test_signs_zero_and_stops(self):
        self.check([("+42", 10, 42), ("-42", 10, -42), ("-0", 10, 0), ("0000012", 10, 12),
                    ("12 34", 10, 12), ("12-3", 10, 12), ("3.9", 10, 3), ("1_000", 10, 1)])

    def test_each_whitespace_character(self):
        for space in SPACES:
            self.check([(space + "7", 10, 7), (SPACES + space + "-7", 10, -7)])

    def test_every_digit_in_every_base(self):
        for base in range(2, 37):
            for value, symbol in enumerate(SYMBOLS):
                expected = value if value < base else 0
                self.assertEqual(parse_int(symbol, base), expected)
                self.assertEqual(parse_int(symbol.upper(), base), expected)

    def test_ascii_neighbours_of_digits_and_letters(self):
        for symbol in "/:@[`{":
            self.check([("1" + symbol + "1", 36, 1), (symbol, 36, 0)])

    def test_non_ascii_is_not_a_digit_or_space(self):
        # Arabic-Indic five, superscript two, fullwidth one, fullwidth A,
        # the Kelvin sign (its lowercase form is k), non-breaking space.
        for symbol in "\u0665\u00b2\uff11\uff21\u212a\u00a0":
            self.check([(symbol + "1", 36, 0), ("1" + symbol + "1", 36, 1)])

    def test_around_both_bounds_in_every_base(self):
        for base in range(2, 37):
            for offset in range(-40, 41):
                size = 2**31 + offset
                digits = write_in_base(size, base)
                self.assertEqual(parse_int(digits, base), min(size, INT_MAX))
                self.assertEqual(parse_int("-" + digits, base), max(-size, INT_MIN))

    def test_far_outside_and_trailing_text(self):
        self.check([("99999999999abc", 10, INT_MAX), ("-99999999999abc", 10, INT_MIN),
                    ("21474836470", 10, INT_MAX), ("-21474836480", 10, INT_MIN),
                    ("2147483647x9", 10, INT_MAX), ("2147483640x", 10, 2147483640),
                    ("z" * 100_000, 36, INT_MAX), ("-" + "1" * 99_999, 2, INT_MIN)])

    def test_long_prefixes(self):
        self.check([("0" * 99_999 + "7", 10, 7), (" " * 99_998 + "-7", 10, -7)])

    def test_bad_arguments(self):
        for base in (-10, -1, 0, 1, 37, 10.0, "10", None, True):
            with self.subTest(base=base):
                with self.assertRaises(ValueError):
                    parse_int("1", base)
        for text in (None, 12, b"12", ["1"]):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_int(text, 10)

    def test_random_against_brute_force(self):
        rng = random.Random(65)
        for _ in range(20_000):
            base = rng.randint(2, 36)
            alphabet = SYMBOLS[:base] + SYMBOLS[:base].upper()
            text = "".join(rng.choices(SPACES, k=rng.randint(0, 2)))
            text += rng.choice(["", "", "+", "-", "-", "+-"])
            text += "".join(rng.choices(alphabet, k=rng.randint(0, 34 if base < 5 else 13)))
            text += rng.choice(["", "", " 1", "-", "z", "Z9", "!"])
            expected = brute_force(text, base)
            self.assertEqual(parse_int(text, base), expected, (text, base))
            cut = rng.randint(0, len(text))
            self.assertEqual(parse_int_chunks([text[:cut], "", text[cut:]], base), expected)


class StrictTest(unittest.TestCase):
    def test_valid(self):
        for text, base, expected in [("42", 10, 42), (" \t-1a\n", 16, -26), ("+0", 2, 0),
                                     ("2147483647", 10, INT_MAX), ("-2147483648", 10, INT_MIN)]:
            with self.subTest(text=text):
                self.assertEqual(parse_int_strict(text, base), expected)

    def test_malformed(self):
        for text in ("", "  ", "+", "-", "7Z", "1 2", "- 5", "+-5", "1_0", "\u0665",
                     "\u00a05", "99999999999x"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_int_strict(text, 10)

    def test_out_of_range(self):
        for text in ("2147483648", "-2147483649", "9" * 1000):
            with self.subTest(text=text[:12]):
                with self.assertRaises(OverflowError):
                    parse_int_strict(text, 10)

    def test_bad_arguments(self):
        for text, base in ((None, 10), (b"1", 10), ("1", 1), ("1", 37), ("1", True)):
            with self.subTest(text=text, base=base):
                with self.assertRaises(ValueError):
                    parse_int_strict(text, base)


class ChunksTest(unittest.TestCase):
    def test_splits(self):
        for chunks, base, expected in [([], 10, 0), (["", ""], 10, 0), ([" ", " -", "1", "A"], 16, -26),
                                       (["-", "", "5"], 10, -5), (["12", " 3"], 10, 12),
                                       (["214748364", "8"], 10, INT_MAX)]:
            with self.subTest(chunks=chunks):
                self.assertEqual(parse_int_chunks(chunks, base), expected)

    def test_stops_asking_once_the_answer_is_fixed(self):
        def source(*chunks):
            yield from chunks
            raise AssertionError("asked for a chunk that cannot matter")

        self.assertEqual(parse_int_chunks(source("12", "x"), 10), 12)
        self.assertEqual(parse_int_chunks(source("-9999999", "9999"), 10), INT_MIN)
        self.assertEqual(parse_int_chunks(source("+", "-"), 10), 0)

    def test_stops_asking_at_an_exact_bound(self):
        def source(chunk):
            yield chunk
            raise AssertionError("asked for a chunk that cannot matter")

        for base in range(2, 37):
            top = write_in_base(2**31 - 1, base)
            bottom = "-" + write_in_base(2**31, base)
            self.assertEqual(parse_int_chunks(source(top), base), INT_MAX)
            self.assertEqual(parse_int_chunks(source(bottom), base), INT_MIN)

    def test_keeps_asking_one_below_a_bound(self):
        self.assertEqual(parse_int_chunks(["-2147483647", "x"], 10), -2147483647)
        self.assertEqual(parse_int_chunks(["-2147483647", "0"], 10), INT_MIN)
        self.assertEqual(parse_int_chunks(["-", "0", "0", "8"], 10), -8)

    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            parse_int_chunks(["1"], 37)
        with self.assertRaises(ValueError):
            parse_int_chunks(["1", None], 10)


if __name__ == "__main__":
    unittest.main()

"""Tests for m040. Run with: practicebank test m040 --target solution"""

import itertools
import random
import re
import unittest
from fractions import Fraction

from solution import (
    is_valid_number,
    is_valid_number_chunks,
    is_valid_padded_number,
    parse_number,
)

SOURCE_INPUTS = {
    ".": False,
    ".1": True,
    "1.": True,
    "1e": False,
    "+.8": True,
    "4e+": False,
    " 3 ": False,
}

OWN_EXAMPLES = {
    "0": True,
    "-007": True,
    "-1.5E+10": True,
    "1.e5": True,
    ".e1": False,
    "1e2.5": False,
    "1e2e3": False,
    "1.2.3": False,
    "+-3": False,
    "3-": False,
    "": False,
    "inf": False,
}

DIGITS = "0123456789"


# Brute force: apply the written rules directly by trying every split point.
def all_digits(text):
    return len(text) > 0 and all(char in DIGITS for char in text)


def drop_sign(text):
    return text[1:] if text[:1] in ("+", "-") else text


def brute_mantissa(text):
    body = drop_sign(text)
    if all_digits(body):
        return True
    for i, char in enumerate(body):
        if char == ".":
            left, right = body[:i], body[i + 1:]
            if (left or right) and all(c in DIGITS for c in left + right):
                return True
    return False


def brute_valid(text):
    if brute_mantissa(text):
        return True
    return any(
        char in "eE"
        and brute_mantissa(text[:i])
        and all_digits(drop_sign(text[i + 1:]))
        for i, char in enumerate(text)
    )


def random_digits(rng, low, high):
    return "".join(rng.choice(DIGITS) for _ in range(rng.randint(low, high)))


def random_valid(rng):
    """Build a valid number and its exact value from known parts."""
    sign = rng.choice(["", "+", "-"])
    whole = random_digits(rng, 0, 5)
    fraction = random_digits(rng, 0 if whole else 1, 5)
    point = "." if fraction or rng.random() < 0.3 else ""
    text = sign + whole + point + fraction
    value = Fraction(int(whole + fraction), 10 ** len(fraction))
    if sign == "-":
        value = -value
    if rng.random() < 0.6:
        exp_sign = rng.choice(["", "+", "-"])
        exp_digits = random_digits(rng, 1, 2)
        text += rng.choice("eE") + exp_sign + exp_digits
        power = int(exp_digits)
        value *= Fraction(10) ** (-power if exp_sign == "-" else power)
    return text, value


class ValidNumberTest(unittest.TestCase):
    def check(self, cases):
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertIs(is_valid_number(text), expected)

    def test_source_inputs(self):
        self.check(SOURCE_INPUTS)

    def test_own_examples(self):
        self.check(OWN_EXAMPLES)

    def test_every_digit_and_both_letters(self):
        self.check({digit: True for digit in DIGITS})
        self.check({"1e" + digit: True for digit in DIGITS})
        self.check({"2e3": True, "2E3": True})

    def test_signs_alone_and_misplaced(self):
        self.check({"+": False, "-": False, "+.": False, "-e1": False,
                    "1+2": False, "1.+2": False, "1e+-2": False,
                    "1e2+": False, "--1": False})

    def test_leading_zeros_and_huge_values(self):
        self.check({"00": True, "1e00": True, "1e999999": True,
                    "-0.000": True})

    def test_spellings_that_the_float_builtin_accepts(self):
        self.check({"nan": False, "infinity": False, "1_000": False,
                    "1\n": False, "\t1": False, "1 ": False, " 1": False})

    def test_other_formats(self):
        self.check({"0x1F": False, "1f": False, "1,000": False, "e": False,
                    "e5": False, "1 e5": False, "..": False, "1..": False})

    def test_non_ascii_characters(self):
        # Arabic-Indic one, superscript two, full-width three, Unicode minus.
        self.check({"\u0661": False, "\u00b2": False, "\uff13": False,
                    "1e\u0662": False, "\u22121": False})

    def test_all_short_strings_against_brute_force(self):
        accepted = 0
        for length in range(6):
            for chars in itertools.product("07+-.eE ", repeat=length):
                text = "".join(chars)
                expected = brute_valid(text)
                accepted += expected
                if is_valid_number(text) is not expected:
                    self.fail(f"{text!r} should give {expected}")
        self.assertGreater(accepted, 100)

    def test_random_against_brute_force(self):
        rng = random.Random(40)
        seen = {True: 0, False: 0}
        for _ in range(8000):
            text, _ = random_valid(rng)
            self.assertTrue(is_valid_number(text), text)
            # Damage the text with up to two random edits.
            chars = list(text)
            for _ in range(rng.randint(1, 2)):
                spot = rng.randint(0, len(chars))
                if rng.random() < 0.5:
                    chars.insert(spot, rng.choice("5+-.eE x"))
                else:
                    del chars[spot:spot + 1]
            damaged = "".join(chars)
            expected = brute_valid(damaged)
            seen[expected] += 1
            self.assertIs(is_valid_number(damaged), expected, damaged)
        self.assertGreater(min(seen.values()), 500)

    def test_long_string(self):
        body = "9" * 200_000
        self.assertTrue(is_valid_number(f"-{body}.{body}e-{body}"))
        self.assertFalse(is_valid_number(f"-{body}.{body}e-{body}."))


class AdversarialTest(unittest.TestCase):
    # This is the pattern from follow-up 5 in solution.md.
    PATTERN = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?")

    def test_pattern_agrees_on_all_short_strings(self):
        for length in range(7):
            for chars in itertools.product("1+.e ", repeat=length):
                text = "".join(chars)
                if is_valid_number(text) is not (self.PATTERN.fullmatch(text) is not None):
                    self.fail(repr(text))

    def test_long_digits_with_a_bad_end(self):
        text = "9" * 200_000 + "x"
        self.assertFalse(is_valid_number(text))
        self.assertIsNone(self.PATTERN.fullmatch(text))

    def test_lookalikes_next_to_valid_text(self):
        # Zero-width space, NUL, combining accent, Arabic decimal mark, full-width e.
        for mark in ("\u200b", "\x00", "\u0301", "\u066b", "\uff45"):
            for text in (mark + "12", "1" + mark + "2", "12" + mark):
                with self.subTest(text=text):
                    self.assertIs(is_valid_number(text), False)


class ChunksTest(unittest.TestCase):
    def test_every_border_position(self):
        for text, expected in {**SOURCE_INPUTS, **OWN_EXAMPLES}.items():
            for i in range(len(text) + 1):
                with self.subTest(text=text, border=i):
                    self.assertIs(
                        is_valid_number_chunks([text[:i], text[i:]]), expected)
            self.assertIs(is_valid_number_chunks(list(text)), expected)

    def test_empty_chunks(self):
        self.assertIs(is_valid_number_chunks([]), False)
        self.assertIs(is_valid_number_chunks(["", ""]), False)
        self.assertIs(is_valid_number_chunks(["", "1", "", "e", "5", ""]), True)

    def test_valid_chunks_can_join_into_an_invalid_text(self):
        self.assertIs(is_valid_number_chunks(["1.5", "2.5"]), False)
        self.assertIs(is_valid_number_chunks(["1", "-2"]), False)

    def test_long_generated_input(self):
        def pieces(last):
            yield "-"
            for _ in range(500):
                yield "1234567890" * 200
            yield last

        self.assertIs(is_valid_number_chunks(pieces(".5e-3")), True)
        self.assertIs(is_valid_number_chunks(pieces("e")), False)

    def test_no_request_after_a_bad_character(self):
        requested = []

        def pieces():
            for piece in ["12", "3x", "45"]:
                requested.append(piece)
                yield piece

        self.assertIs(is_valid_number_chunks(pieces()), False)
        self.assertEqual(requested, ["12", "3x"])


class PaddedTest(unittest.TestCase):
    def test_padding(self):
        cases = {" 3 ": True, "3": True, "   -1.5e3": True, ".1  ": True,
                 "1 2": False, "- 1": False, "1 e5": False, "": False,
                 "   ": False, "\t3": False, "3\n": False, "\u00a03": False,
                 " . ": False}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertIs(is_valid_padded_number(text), expected)


class ParseTest(unittest.TestCase):
    def test_known_pairs(self):
        cases = {"-1.50e3": (-150, 1), "1.50": (150, -2), "-0": (0, 0),
                 "42": (42, 0), "+.8": (8, -1), "1.": (1, 0),
                 "007": (7, 0), "2E-3": (2, -3), "-1.25e-2": (-125, -4),
                 "1e+999999": (1, 999999)}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse_number(text), expected)

    def test_invalid_gives_none(self):
        for text in ["", ".", "1e", "4e+", " 3 ", "+-3", "1_0", "\u0661"]:
            with self.subTest(text=text):
                self.assertIsNone(parse_number(text))

    def test_random_values_are_exact(self):
        rng = random.Random(65)
        for _ in range(3000):
            text, value = random_valid(rng)
            coefficient, power = parse_number(text)
            self.assertEqual(coefficient * Fraction(10) ** power, value, text)

    def test_more_digits_than_int_accepts(self):
        self.assertEqual(parse_number("9" * 10_001), (10 ** 10_001 - 1, 0))
        self.assertEqual(parse_number("1" + "0" * 9_999), (10 ** 9_999, 0))


if __name__ == "__main__":
    unittest.main()

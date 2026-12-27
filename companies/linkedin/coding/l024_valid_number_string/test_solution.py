"""Tests for l024. Run with: practicebank test l024 --target solution"""

import itertools
import random
import unittest

from solution import is_number, is_number_in_chunks, is_number_relaxed

REPORTED_CASES = {
    "234": True,
    "-455": True,
    "1e2": False,
    "12^2": False,
    "23.23": True,
    "2.2.4": False,
}
STRUCTURED_CASES = {".5": False, "5.": False}
MY_CASES = {
    "": False,
    "-": False,
    "-0.0": True,
    "007": True,
    "--1": False,
    "1-": False,
    " 1": False,
    "+1": False,
    "-.5": False,
}
MORE_CASES = {
    "0": True,
    "9": True,
    "-7": True,
    "0.0": True,
    ".": False,
    "-.": False,
    "-5.": False,
    "1.-5": False,
    "1..5": False,
    "1.5.": False,
    "1 ": False,
    "1 2": False,
    "1\n": False,
    "1.5\n": False,
    "\t1": False,
    "1.5x": False,
    "1E2": False,
    "0x10": False,
    "1_000": False,
    "1,000": False,
    "nan": False,
    "inf": False,
    "-Infinity": False,
}
STRICT_CASES = {**REPORTED_CASES, **STRUCTURED_CASES, **MY_CASES, **MORE_CASES}

# Superscript two, Arabic-Indic three, fullwidth five, Devanagari one,
# one half, and the typographic minus sign.
NON_ASCII = ["\u00b2", "\u0663", "\uff15", "\u0967", "\u00bd", "\u22121", "1\u00b2", "1.\u0663"]


def all_digits(text):
    return text != "" and all(char in "0123456789" for char in text)


def brute_strict(text):
    """Cut the text into parts and check each part on its own."""
    if text.startswith("-"):
        text = text[1:]
    parts = text.split(".")
    return len(parts) <= 2 and all(all_digits(part) for part in parts)


def brute_relaxed(text):
    """Try the text without an exponent, then every place for the letter."""

    def unsigned(part):
        return part[1:] if part[:1] in ("+", "-") else part

    def mantissa(part):
        parts = unsigned(part).split(".")
        return len(parts) <= 2 and all_digits("".join(parts))

    if mantissa(text):
        return True
    return any(
        text[i] in "eE" and mantissa(text[:i]) and all_digits(unsigned(text[i + 1:]))
        for i in range(len(text))
    )


def random_cut(rng, text):
    """Cut the text at random places. Some pieces may be empty."""
    cuts = sorted(rng.randint(0, len(text)) for _ in range(rng.randint(0, 5)))
    return [text[a:b] for a, b in zip([0] + cuts, cuts + [len(text)])]


class StrictTests(unittest.TestCase):
    def check(self, cases):
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertIs(is_number(text), expected)

    def test_reported_examples(self):
        self.check(REPORTED_CASES)

    def test_structured_examples(self):
        self.check(STRUCTURED_CASES)

    def test_my_examples(self):
        self.check(MY_CASES)

    def test_more_edge_cases(self):
        self.check(MORE_CASES)

    def test_non_ascii_characters_are_rejected(self):
        self.check({text: False for text in NON_ASCII})

    def test_every_single_character(self):
        for code in range(256):
            self.assertIs(is_number(chr(code)), chr(code) in "0123456789")

    def test_invisible_and_control_characters(self):
        for extra in ("\0", "\u200b", "\ufeff", "\u00a0", "\r", "\ud800"):
            for text in (extra + "12", "12" + extra, "1" + extra + "2", "1." + extra + "2"):
                with self.subTest(text=text):
                    self.assertIs(is_number(text), False)
                    self.assertIs(is_number_in_chunks(text), False)
                    self.assertIs(is_number_relaxed(text), False)

    def test_other_dots_commas_and_dashes(self):
        for text in ("1\u06605", "1\uff0e5", "1,5", "\u20131", "\uff0d1", "1.5-", "-1-"):
            with self.subTest(text=text):
                self.assertIs(is_number(text), False)

    def test_longest_inputs(self):
        self.check({
            "7" * 100_000: True,
            "-" + "1" * 50_000 + "." + "2" * 49_998: True,
            "7" * 99_999 + "x": False,
            "7" * 99_999 + ".": False,
            "." * 100_000: False,
        })

    def test_non_string_raises(self):
        for value in (None, 12, 1.5, b"12", ["1"]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                is_number(value)


class RelaxedTests(unittest.TestCase):
    def test_cases(self):
        cases = {
            "234": True, "-455": True, "+1": True, "23.23": True,
            ".5": True, "5.": True, "-.5": True, "+5.": True,
            "1e2": True, "1E2": True, "1e+2": True, "1.5e-10": True,
            "5.e3": True, ".5e3": True, "007e007": True,
            "": False, "+": False, ".": False, "-.": False, "+-1": False,
            "e": False, "e5": False, ".e5": False, "1e": False, "1e-": False,
            "1e2.5": False, "1e2e3": False, "1e+-2": False,
            "12^2": False, "2.2.4": False, " 1": False, "1 ": False, "1\n": False,
            "1e2 ": False, "nan": False, "inf": False,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertIs(is_number_relaxed(text), expected)

    def test_non_ascii_characters_are_rejected(self):
        for text in NON_ASCII + ["1e\u00b2"]:
            with self.subTest(text=text):
                self.assertIs(is_number_relaxed(text), False)

    def test_non_string_raises(self):
        for value in (None, 12, b"12"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                is_number_relaxed(value)


class ChunkTests(unittest.TestCase):
    def test_every_cut_into_two_pieces(self):
        for text, expected in STRICT_CASES.items():
            for i in range(len(text) + 1):
                with self.subTest(text=text, i=i):
                    self.assertIs(is_number_in_chunks([text[:i], text[i:]]), expected)

    def test_empty_pieces(self):
        self.assertIs(is_number_in_chunks([]), False)
        self.assertIs(is_number_in_chunks(["", ""]), False)
        self.assertIs(is_number_in_chunks(["", "-", "", "1", "", ".", "", "5", ""]), True)

    def test_each_piece_valid_but_whole_invalid(self):
        self.assertIs(is_number_in_chunks(["1.5", "2.5"]), False)
        self.assertIs(is_number_in_chunks(["1", "-2"]), False)

    def test_reads_a_one_shot_iterator(self):
        self.assertIs(is_number_in_chunks(iter(["12", ".", "5"])), True)

    def test_non_ascii_characters_are_rejected(self):
        for text in NON_ASCII:
            with self.subTest(text=text):
                self.assertIs(is_number_in_chunks([text]), False)

    def test_non_string_piece_raises(self):
        for piece in (None, 1, b"2"):
            with self.subTest(piece=piece), self.assertRaises(ValueError):
                is_number_in_chunks(["1", piece])


class BruteForceTests(unittest.TestCase):
    def compare(self, text, pieces):
        strict = brute_strict(text)
        self.assertIs(is_number(text), strict, repr(text))
        self.assertIs(is_number_in_chunks(pieces), strict, repr(pieces))
        self.assertIs(is_number_relaxed(text), brute_relaxed(text), repr(text))

    def test_all_short_strings(self):
        for length in range(6):
            for chars in itertools.product("07.-+e ", repeat=length):
                self.compare("".join(chars), chars)

    def test_random_strings(self):
        rng = random.Random(24)
        valid = 0
        for _ in range(20_000):
            text = "".join(
                rng.choices("0123456789", k=rng.randint(0, 6)))
            text = rng.choice(["", "", "-", "+"]) + text
            if rng.random() < 0.6:
                text += "." + "".join(rng.choices("0123456789", k=rng.randint(0, 4)))
            if rng.random() < 0.3:
                text += rng.choice(["e", "E-", "e+"]) + str(rng.randint(0, 99))
            if rng.random() < 0.3:  # Damage one place.
                i = rng.randint(0, len(text))
                text = text[:i] + rng.choice("-+.eE^ x\n\u00b2") + text[i:]
            valid += brute_strict(text)
            self.compare(text, random_cut(rng, text))
        # Both answers must be common, or the comparison says little.
        self.assertGreater(valid, 2_000)
        self.assertLess(valid, 18_000)


if __name__ == "__main__":
    unittest.main()

"""Tests for a124. Run with: practicebank test a124 --target solution"""

import itertools
import random
import unittest

from solution import (
    is_palindrome,
    is_palindrome_unicode,
    is_palindrome_with_one_removal,
)

COUNTED = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"


def cleaned(text):
    return [ch.lower() for ch in text if ch in COUNTED]


def brute_base(text):
    kept = cleaned(text)
    return kept == kept[::-1]


def brute_one_removal(text):
    kept = cleaned(text)
    candidates = [kept] + [kept[:i] + kept[i + 1:] for i in range(len(kept))]
    return any(item == item[::-1] for item in candidates)


class BaseTests(unittest.TestCase):
    def test_examples(self):
        cases = {
            "Was it a car or a cat I saw?": True,
            "Pack my bag": False,
            "1a2, A1": True,
            "0P": False,
            " .,!": True,
            "": True,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertIs(is_palindrome(text), expected)

    def test_one_and_two_characters(self):
        cases = {"a": True, "7": True, "?": True, "aA": True, "ab": False, "a?": True, "?a": True}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertIs(is_palindrome(text), expected)

    def test_innermost_pair_and_outermost_pair(self):
        self.assertFalse(is_palindrome("abca"))
        self.assertFalse(is_palindrome("xaab"))
        self.assertTrue(is_palindrome("abxba"))

    def test_uneven_punctuation(self):
        self.assertTrue(is_palindrome("...a,,b!!!!A"))
        self.assertFalse(is_palindrome("...a,,b!!!!c"))
        self.assertTrue(is_palindrome("a______"))
        self.assertFalse(is_palindrome("_a_b"))

    def test_every_ascii_character_is_classified(self):
        # "x" + ch + "xx" is a palindrome only when ch is skipped or is an x.
        for code in range(128):
            ch = chr(code)
            with self.subTest(code=code):
                expected = ch not in COUNTED or ch in "xX"
                self.assertIs(is_palindrome("x" + ch + "xx"), expected)

    def test_non_ascii_is_skipped(self):
        # e-acute, Arabic digit one, superscript two, Kelvin sign
        for ch in ("\u00e9", "\u0661", "\u00b2", "\u212a"):
            with self.subTest(ch=ch):
                self.assertTrue(is_palindrome("x" + ch + "xx"))
        self.assertTrue(is_palindrome("xk\u212ax"))

    def test_long_input(self):
        half = "ab1 " * 25_000
        self.assertTrue(is_palindrome(half + half[::-1]))
        self.assertFalse(is_palindrome(half + "xy" + half[::-1]))

    def test_random_against_brute_force(self):
        rng = random.Random(124)
        seen = set()
        for _ in range(8_000):
            text = "".join(rng.choice("aAbB0P ,") for _ in range(rng.randrange(10)))
            expected = brute_base(text)
            seen.add(expected)
            self.assertIs(is_palindrome(text), expected, repr(text))
        self.assertEqual(seen, {True, False})


class OneRemovalTests(unittest.TestCase):
    def test_examples(self):
        self.assertIs(is_palindrome_with_one_removal("Abc, a"), True)
        self.assertIs(is_palindrome_with_one_removal("abcd"), False)

    def test_edges(self):
        cases = {
            "": True, "?!": True, "a": True, "ab": True, "abc": False,
            "abba": True, "aab": True, "baa": True, "a-b-b": True,
            "abab": True, "aabb": False,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertIs(is_palindrome_with_one_removal(text), expected)

    def test_only_one_side_works(self):
        # The first text needs the right removal and the second needs the left.
        # In both, the other choice matches one more pair before it fails.
        self.assertTrue(is_palindrome_with_one_removal("cuucu"))
        self.assertTrue(is_palindrome_with_one_removal("ucuuc"))
        self.assertTrue(is_palindrome_with_one_removal("xabcba"))
        self.assertTrue(is_palindrome_with_one_removal("abcbax"))

    def test_every_short_text(self):
        for size in range(8):
            for letters in itertools.product("aB,1", repeat=size):
                text = "".join(letters)
                self.assertIs(is_palindrome_with_one_removal(text), brute_one_removal(text), text)
                self.assertIs(is_palindrome(text), brute_base(text), text)

    def test_skipped_characters_around_the_mismatch(self):
        self.assertTrue(is_palindrome_with_one_removal("a,\u0661,b,,A"))
        self.assertTrue(is_palindrome_with_one_removal("--a\u00e9--"))
        self.assertFalse(is_palindrome_with_one_removal("a,,b--c,,d"))

    def test_long_input(self):
        half = "ab1 " * 25_000
        self.assertTrue(is_palindrome_with_one_removal("z" + half + half[::-1]))
        self.assertTrue(is_palindrome_with_one_removal(half + half[::-1] + "z"))
        self.assertFalse(is_palindrome_with_one_removal("zz" + half + half[::-1]))

    def test_random_against_brute_force(self):
        rng = random.Random(1240)
        seen = set()
        for _ in range(8_000):
            text = "".join(rng.choice("aAbBc ,") for _ in range(rng.randrange(12)))
            expected = brute_one_removal(text)
            seen.add(expected)
            self.assertIs(is_palindrome_with_one_removal(text), expected, repr(text))
        self.assertEqual(seen, {True, False})


class UnicodeTests(unittest.TestCase):
    def test_examples(self):
        self.assertIs(is_palindrome_unicode("А роза упала на лапу Азора"), True)
        self.assertIs(is_palindrome_unicode("\u00e9t\u00e9"), True)
        self.assertIs(is_palindrome_unicode("e\u0301te\u0301"), True)
        self.assertIs(is_palindrome_unicode("\u00e9te\u0301"), True)

    def test_accents_matter(self):
        self.assertFalse(is_palindrome_unicode("\u00e9te"))
        self.assertFalse(is_palindrome_unicode("e\u0301te"))

    def test_full_case_folding(self):
        self.assertTrue(is_palindrome_unicode("s\u00dfs"))  # folds to ssss
        self.assertTrue(is_palindrome_unicode("\u00dfaSS"))  # folds to ssass
        self.assertFalse(is_palindrome_unicode("\u00dfas"))  # folds to ssas
        # Greek capital, normal and final sigma are one letter.
        self.assertTrue(is_palindrome_unicode("\u03a3\u03b1\u03c2"))

    def test_digits_of_other_scripts_count_by_code_point(self):
        self.assertTrue(is_palindrome_unicode("\u0661\u0662\u0661"))
        self.assertFalse(is_palindrome_unicode("\u0661\u0662"))
        self.assertFalse(is_palindrome_unicode("1\u0661"))  # both mean one

    def test_folding_that_splits_a_letter(self):
        # U+0390 folds to three code points and must become one letter again.
        self.assertFalse(is_palindrome_unicode("\u0390\u03b1\u03b9"))
        self.assertTrue(is_palindrome_unicode("\u0390\u03b1\u0390"))

    def test_marks_in_either_order(self):
        # U+1FB4 is alpha with two marks, and the marks may be typed in any order.
        # All spellings fold to an accented alpha (U+03AC) and then an iota.
        for spelling in ("\u1fb4", "\u03b1\u0301\u0345", "\u03b1\u0345\u0301"):
            with self.subTest(spelling=ascii(spelling)):
                self.assertTrue(is_palindrome_unicode(spelling + "\u03ac"))

    def test_edges(self):
        cases = {"": True, "?!": True, "\u00e9": True, "\u00e9a": False, "0P": False, "a\u0661a": True}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertIs(is_palindrome_unicode(text), expected)

    def test_matches_brute_force_on_ascii(self):
        rng = random.Random(12400)
        for _ in range(4_000):
            text = "".join(rng.choice("aAbB0P ,") for _ in range(rng.randrange(10)))
            self.assertIs(is_palindrome_unicode(text), brute_base(text), repr(text))


class TypeTests(unittest.TestCase):
    def test_non_strings_are_rejected(self):
        for function in (is_palindrome, is_palindrome_with_one_removal, is_palindrome_unicode):
            for value in (None, 121, b"aba", ["a"]):
                with self.subTest(function=function.__name__, value=value):
                    with self.assertRaises(TypeError):
                        function(value)


if __name__ == "__main__":
    unittest.main()

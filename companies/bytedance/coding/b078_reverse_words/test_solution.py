"""Tests for b078. The brute force splits the text into words and gaps with re."""

import itertools
import random
import re
import tracemalloc
import unittest

from solution import (
    keep_gaps_in_place,
    keep_gaps_in_place_linear,
    mirror_gaps_in_place,
    reverse_words,
    reverse_words_in_place,
    reverse_words_keep_gaps,
    reverse_words_mirror_gaps,
)

SEED = 78

# text, base result, gaps stay in place, gaps mirrored
CASES = [
    ("  hi   big world ", "world big hi", "  world   big hi ", " world big   hi  "),
    ("a  bb ccc", "ccc bb a", "ccc  bb a", "ccc bb  a"),
    ("one two", "two one", "two one", "two one"),
    ("solo", "solo", "solo", "solo"),
    ("   solo ", "solo", "   solo ", " solo   "),
    ("", "", "", ""),
    ("   ", "", "   ", "   "),
    ("ab  cd", "cd ab", "cd  ab", "cd  ab"),
    # Edge cases that the question page does not list.
    (" ", "", " ", " "),
    ("a", "a", "a", "a"),
    ("a b", "b a", "b a", "b a"),
    (" a b", "b a", " b a", "b a "),
    ("a b ", "b a", "b a ", " b a"),
    ("a   bcd e", "e bcd a", "e   bcd a", "e bcd   a"),
    ("x  yy yy    x", "x yy yy x", "x  yy yy    x", "x    yy yy  x"),
    ("Hi, you!  OK?", "OK? you! Hi,", "OK? you!  Hi,", "OK?  you! Hi,"),
    # Only the ASCII space separates words.
    ("a\tb c\nd", "c\nd a\tb", "c\nd a\tb", "c\nd a\tb"),
    ("\ta b", "b \ta", "b \ta", "b \ta"),
    ("a  \n b", "b \n a", "b  \n a", "b \n  a"),
    ("a\u00a0b  c", "c a\u00a0b", "c  a\u00a0b", "c  a\u00a0b"),
    # An ideographic space, a zero-width space and non-ASCII digits are word characters.
    ("\u3000 a  \u200b", "\u200b a \u3000", "\u200b a  \u3000", "\u200b  a \u3000"),
    ("\u0663\u0664  5", "5 \u0663\u0664", "5  \u0663\u0664", "5  \u0663\u0664"),
    ("\u5317\u4eac  e\u0301t  \U0001f600", "\U0001f600 e\u0301t \u5317\u4eac",
     "\U0001f600  e\u0301t  \u5317\u4eac", "\U0001f600  e\u0301t  \u5317\u4eac"),
]


def brute_all(text):
    """Return the three expected results from an explicit token list."""
    words = re.findall(r"[^ ]+", text)
    base = " ".join(words[::-1])
    if not words:
        return base, text, text
    gaps = re.split(r"[^ ]+", text)          # one more gap than words
    keep = gaps[0]
    for word, gap in zip(words[::-1], gaps[1:]):
        keep += word + gap
    mirror = "".join(re.findall(r"[^ ]+| +", text)[::-1])
    return base, keep, mirror


def run_in_place(function, text):
    """Run an in-place function and return the changed list as text."""
    chars = list(text)
    result = function(chars)
    if result is not None:
        raise AssertionError("an in-place function must return None")
    return "".join(chars)


def random_text(rng, max_words):
    parts = [" " * rng.choice([0, 0, 1, 3])]
    count = rng.randint(0, max_words)
    for index in range(count):
        parts.append("".join(rng.choice("abcXY1,") for _ in range(rng.randint(1, 6))))
        if index < count - 1:
            parts.append(" " * rng.randint(1, 4))
    parts.append(" " * rng.choice([0, 0, 1, 3]))
    return "".join(parts)


class CheckAll(unittest.TestCase):
    def check(self, text, base, keep, mirror):
        self.assertEqual(reverse_words(text), base)
        self.assertEqual(run_in_place(reverse_words_in_place, text), base)
        self.assertEqual(reverse_words_keep_gaps(text), keep)
        self.assertEqual(run_in_place(keep_gaps_in_place, text), keep)
        self.assertEqual(run_in_place(keep_gaps_in_place_linear, text), keep)
        self.assertEqual(reverse_words_mirror_gaps(text), mirror)
        self.assertEqual(run_in_place(mirror_gaps_in_place, text), mirror)


class FixedCases(CheckAll):
    def test_examples_and_edges(self):
        for text, base, keep, mirror in CASES:
            with self.subTest(text=text):
                self.check(text, base, keep, mirror)

    def test_brute_force_agrees_with_the_hand_written_answers(self):
        for text, base, keep, mirror in CASES:
            with self.subTest(text=text):
                self.assertEqual(brute_all(text), (base, keep, mirror))


class AgainstBruteForce(CheckAll):
    def test_every_short_text(self):
        for length in range(9):
            for letters in itertools.product("ab ", repeat=length):
                text = "".join(letters)
                self.check(text, *brute_all(text))

    def test_random_texts(self):
        rng = random.Random(SEED)
        for _ in range(3000):
            text = random_text(rng, 12)
            with self.subTest(text=text):
                self.check(text, *brute_all(text))


class Properties(unittest.TestCase):
    def test_twice_restores_the_text(self):
        rng = random.Random(SEED + 1)
        for _ in range(500):
            text = random_text(rng, 10)
            self.assertEqual(reverse_words_keep_gaps(reverse_words_keep_gaps(text)), text)
            self.assertEqual(reverse_words_mirror_gaps(reverse_words_mirror_gaps(text)), text)


class Validation(unittest.TestCase):
    IN_PLACE = [
        reverse_words_in_place, mirror_gaps_in_place,
        keep_gaps_in_place, keep_gaps_in_place_linear,
    ]

    def test_elements_must_be_single_characters(self):
        for function in self.IN_PLACE:
            for bad in (["a", " ", "bc"], ["a", " ", ""], ["a", " ", 7], ["a", " ", None]):
                with self.subTest(function=function.__name__, bad=bad):
                    before = list(bad)
                    with self.assertRaises(ValueError):
                        function(bad)
                    self.assertEqual(bad, before, "a rejected list must not change")


class Adversarial(CheckAll):
    def test_other_whitespace_and_lone_surrogates_are_word_characters(self):
        # str.split() would cut at most of these, and this task must not.
        for mark in ("\x0b", "\x0c", "\r\n", "\x1c", "\x85", "\u2028", "\ud800"):
            left, right = "a" + mark + "b", mark + "cc"
            text = " " + left + "   " + right + "  "
            with self.subTest(mark=mark):
                self.check(text, right + " " + left, " " + right + "   " + left + "  ",
                           "  " + right + "   " + left + " ")

    def test_every_mix_of_word_lengths(self):
        # Distinct letters expose a word that lands in the wrong slot.
        for count in range(1, 7):
            for lengths in itertools.product((1, 2, 5), repeat=count):
                text = "  ".join(letter * size for letter, size in zip("abcdef", lengths))
                with self.subTest(text=text):
                    self.check(text, *brute_all(text))


class Scale(CheckAll):
    def test_long_inputs(self):
        many_short = "a " * 50_000
        self.assertEqual(reverse_words(many_short), ("a " * 50_000)[:-1])
        self.assertEqual(reverse_words_keep_gaps(many_short), many_short)
        one_long = "  " + "x" * 100_000 + " y"
        self.check(one_long, *brute_all(one_long))

    def test_linear_version_on_unequal_words(self):
        text = "a  " * 20_000 + "bb " * 20_000
        expected = brute_all(text)[1]
        self.assertEqual(run_in_place(keep_gaps_in_place_linear, text), expected)

    def test_constant_extra_space(self):
        texts = {
            "long words": "ab  " + "c" * 20_000 + " " + "d" * 20_000 + "   efg",
            "one huge gap": "ab" + " " * 40_000 + "cde",
            "spaces at the ends": " " * 20_000 + "ab cde" + " " * 20_000,
        }
        for name, text in texts.items():
            for function in (reverse_words_in_place, mirror_gaps_in_place, keep_gaps_in_place):
                tracemalloc.start()
                try:
                    # The list is traced too, so its own storage is not counted as extra.
                    chars = list(text)
                    before = tracemalloc.get_traced_memory()[0]
                    tracemalloc.reset_peak()
                    function(chars)
                    peak = tracemalloc.get_traced_memory()[1] - before
                finally:
                    tracemalloc.stop()
                # A second list of this length needs more than 300,000 bytes.
                with self.subTest(text=name, function=function.__name__):
                    self.assertLess(peak, 20_000)


if __name__ == "__main__":
    unittest.main()

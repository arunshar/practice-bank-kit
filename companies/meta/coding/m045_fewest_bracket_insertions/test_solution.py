"""Tests for m045. They import only from the module named solution."""

import random
import unittest
from functools import lru_cache
from itertools import product

from solution import (
    min_insertions,
    min_insertions_double_close,
    min_insertions_multi,
    repair,
)


@lru_cache(maxsize=None)
def valid_strings(pairs, forms):
    """Return all valid strings with this many openers, from the grammar.

    A valid string is empty, or it is opener + valid + closer + valid.
    """
    if pairs == 0:
        return ("",)
    return tuple(
        opener + inside + closer + after
        for size in range(pairs)
        for inside in valid_strings(size, forms)
        for after in valid_strings(pairs - 1 - size, forms)
        for opener, closer in forms
    )


ROUND = (("(", ")"),)
DOUBLE = (("(", "))"),)
MULTI = (("(", ")"), ("[", "]"), ("{", "}"))


def is_subsequence(small, big):
    rest = iter(big)
    return all(ch in rest for ch in small)


def brute(text, forms):
    """Find the shortest valid string that contains text as a subsequence."""
    # Giving every character its own pair works, so len(text) pairs suffice.
    for pairs in range(len(text) + 1):
        for candidate in valid_strings(pairs, forms):
            if is_subsequence(text, candidate):
                return len(candidate) - len(text)
    raise AssertionError("no valid string found")


def is_valid_round(text):
    while "()" in text:
        text = text.replace("()", "")
    return text == ""


def all_strings(alphabet, longest):
    for size in range(longest + 1):
        for chars in product(alphabet, repeat=size):
            yield "".join(chars)


class BaseTests(unittest.TestCase):
    def test_question_examples(self):
        cases = {"())": 1, "(((": 3, ")(": 2, "()))((": 4, "(()())": 0, "": 0}
        for text, want in cases.items():
            with self.subTest(text=text):
                self.assertEqual(min_insertions(text), want)

    def test_single_characters_and_touching_pairs(self):
        self.assertEqual(min_insertions("("), 1)
        self.assertEqual(min_insertions(")"), 1)
        self.assertEqual(min_insertions("()()"), 0)

    def test_exhaustive_short_strings(self):
        for text in all_strings("()", 6):
            with self.subTest(text=text):
                self.assertEqual(min_insertions(text), brute(text, ROUND))

    def test_random_against_brute_force(self):
        rng = random.Random(45)
        for _ in range(150):
            text = "".join(rng.choice("()") for _ in range(rng.randint(7, 9)))
            with self.subTest(text=text):
                self.assertEqual(min_insertions(text), brute(text, ROUND))

    def test_long_and_deep(self):
        n = 200_000
        self.assertEqual(min_insertions("(" * n + ")" * n), 0)
        self.assertEqual(min_insertions(")" * n + "(" * n), 2 * n)

    def test_rejects_other_characters(self):
        for text in ("a", "()x", " ()", "[]", "\uff08)", "(1)"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                min_insertions(text)


class RepairTests(unittest.TestCase):
    def check(self, text):
        fixed = repair(text)
        self.assertTrue(is_valid_round(fixed), fixed)
        self.assertTrue(is_subsequence(text, fixed), fixed)
        return len(fixed) - len(text)

    def test_example_and_valid_inputs(self):
        self.assertIn(repair("())"), ("(())", "()()"))
        for text in ("", "()", "(()())"):
            self.assertEqual(repair(text), text)

    def test_exhaustive_short_strings(self):
        for text in all_strings("()", 6):
            with self.subTest(text=text):
                self.assertEqual(self.check(text), brute(text, ROUND))

    def test_long_and_deep(self):
        n = 100_000
        self.assertEqual(repair("(" * n), "(" * n + ")" * n)

    def test_rejects_other_characters(self):
        for text in ("a", "()x", "[]", "(\uff09"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                repair(text)


class DoubleCloseTests(unittest.TestCase):
    def test_examples(self):
        cases = {
            "": 0, "(": 2, ")": 2, "))": 1, "())": 0, "(())))": 0,
            "()())": 1, ")))": 3, "(()": 3, "((": 4,
        }
        for text, want in cases.items():
            with self.subTest(text=text):
                self.assertEqual(min_insertions_double_close(text), want)

    def test_split_pair_while_several_closers_are_owed(self):
        # The second "(" owes one more ")" when the third "(" arrives, and the
        # first "(" still waits. Later closers cannot repair that split.
        text = "(()(" + ")" * 5
        self.assertEqual(brute(text, DOUBLE), 3)
        self.assertEqual(min_insertions_double_close(text), 3)

    def test_exhaustive_short_strings(self):
        for text in all_strings("()", 6):
            with self.subTest(text=text):
                self.assertEqual(
                    min_insertions_double_close(text), brute(text, DOUBLE)
                )

    def test_random_against_brute_force(self):
        rng = random.Random(451)
        for _ in range(100):
            text = "".join(rng.choice("()))") for _ in range(rng.randint(7, 9)))
            with self.subTest(text=text):
                self.assertEqual(
                    min_insertions_double_close(text), brute(text, DOUBLE)
                )

    def test_rejects_other_characters(self):
        for text in ("a", "())x", "[]]"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                min_insertions_double_close(text)


class AdversarialTests(unittest.TestCase):
    def test_equal_counts_can_still_be_invalid(self):
        self.assertEqual(min_insertions("())(()"), 2)
        self.assertEqual(min_insertions(")))((("), 6)

    def test_double_close_on_long_runs(self):
        n = 100_000
        self.assertEqual(min_insertions_double_close("(" * n), 2 * n)
        self.assertEqual(min_insertions_double_close(")" * (2 * n)), n)
        # The last ")" needs its own "(" and one more ")".
        self.assertEqual(min_insertions_double_close(")" * (2 * n + 1)), n + 2)
        self.assertEqual(min_insertions_double_close("()" * n), n)

    def test_multi_partner_at_the_last_position(self):
        self.assertEqual(min_insertions_multi("([{}])"), 0)
        self.assertEqual(min_insertions_multi("(]])"), 2)
        self.assertEqual(min_insertions_multi("(" * 200), 200)


class MultiTests(unittest.TestCase):
    def test_examples(self):
        cases = {
            "": 0, "([)": 1, "([)]": 2, "{[()]}": 0, "()[]{}": 0,
            "]": 1, "{": 1, "(]": 2, "((([)))": 1,
        }
        for text, want in cases.items():
            with self.subTest(text=text):
                self.assertEqual(min_insertions_multi(text), want)

    def test_exhaustive_very_short_strings(self):
        for text in all_strings("()[]{}", 3):
            with self.subTest(text=text):
                self.assertEqual(min_insertions_multi(text), brute(text, MULTI))

    def test_random_against_brute_force(self):
        rng = random.Random(452)
        for _ in range(150):
            text = "".join(rng.choice("()[]{}") for _ in range(rng.randint(4, 5)))
            with self.subTest(text=text):
                self.assertEqual(min_insertions_multi(text), brute(text, MULTI))

    def test_agrees_with_base_on_round_brackets(self):
        rng = random.Random(453)
        for _ in range(40):
            text = "".join(rng.choice("()") for _ in range(rng.randint(10, 40)))
            with self.subTest(text=text):
                self.assertEqual(min_insertions_multi(text), min_insertions(text))

    def test_two_hundred_characters(self):
        # Every () pair crosses every [] pair here, so only one type can match.
        crossing = "(" * 50 + "[" * 50 + ")" * 50 + "]" * 50
        self.assertEqual(min_insertions_multi(crossing), 100)
        # The closers are shifted by one place, so one extra pair is enough.
        self.assertEqual(min_insertions_multi("([" * 50 + ")]" * 50), 2)
        self.assertEqual(min_insertions_multi("([{}])" * 33), 0)

    def test_rejects_other_characters(self):
        for text in ("a", "()x", "<>", "[\uff3d"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                min_insertions_multi(text)


if __name__ == "__main__":
    unittest.main()

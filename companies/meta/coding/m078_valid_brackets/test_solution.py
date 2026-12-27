"""Tests for m078. The brute force deletes adjacent matching pairs."""

import itertools
import random
import unittest

from solution import (
    BracketChecker,
    first_break_index,
    is_balanced,
    is_round_balanced,
    is_text_balanced,
)

BRACKETS = "()[]{}"


def reduce_pairs(s):
    """Delete adjacent matching pairs until none is left."""
    while True:
        shorter = s.replace("()", "").replace("[]", "").replace("{}", "")
        if shorter == s:
            return s
        s = shorter


def brute_balanced(s):
    return reduce_pairs(s) == ""


def brute_break_index(s):
    for i in range(len(s)):
        # A prefix can be completed when only opening brackets remain.
        if any(char in ")]}" for char in reduce_pairs(s[: i + 1])):
            return i
    return None if brute_balanced(s) else len(s)


def random_brackets(rng, max_pairs):
    """Build a balanced string, then sometimes change one character."""
    s = ""
    for _ in range(rng.randint(0, max_pairs)):
        cut = rng.randint(0, len(s))
        s = s[:cut] + rng.choice(["()", "[]", "{}"]) + s[cut:]
    if s and rng.random() < 0.6:
        cut = rng.randrange(len(s))
        s = s[:cut] + rng.choice(["", *BRACKETS]) + s[cut + 1:]
    return s


class BaseTests(unittest.TestCase):
    def test_question_examples(self):
        cases = {
            "()": True,
            "{[]}()": True,
            "(]": False,
            "([)]": False,
            "((": False,
            ")(": False,
            "": True,
        }
        for s, expected in cases.items():
            with self.subTest(s=s):
                self.assertIs(is_balanced(s), expected)

    def test_single_characters(self):
        for char in BRACKETS:
            with self.subTest(char=char):
                self.assertIs(is_balanced(char), False)

    def test_touching_and_any_nesting_order(self):
        for s in ("()[]{}", "([])", "[()]", "{()[]}", "({[]})"):
            with self.subTest(s=s):
                self.assertIs(is_balanced(s), True)

    def test_equal_counts_are_not_enough(self):
        for s in ("[(])", "}{", "{(})", "())(()"):
            with self.subTest(s=s):
                self.assertIs(is_balanced(s), False)

    def test_invalid_characters(self):
        # The last two inputs break before the invalid character appears.
        for s in ("a", "( )", "(1)", "\uff08\uff09", "<>", ")x", "(]x"):
            with self.subTest(s=s):
                with self.assertRaises(ValueError):
                    is_balanced(s)

    def test_deep_and_long(self):
        n = 100_000
        self.assertIs(is_balanced("(" * n + ")" * n), True)
        self.assertIs(is_balanced("(" * n + ")" * (n - 1)), False)
        self.assertIs(is_balanced("(" * n + ")" * (n - 1) + "]"), False)
        self.assertIs(is_balanced("[]" * n), True)

    def test_every_short_string(self):
        for length in range(7):
            for chars in itertools.product(BRACKETS, repeat=length):
                s = "".join(chars)
                if is_balanced(s) is not brute_balanced(s):
                    self.fail(f"wrong answer for {s!r}")

    def test_random(self):
        rng = random.Random(78)
        for _ in range(3000):
            s = random_brackets(rng, 15)
            self.assertIs(is_balanced(s), brute_balanced(s), s)


class BreakIndexTests(unittest.TestCase):
    def test_examples(self):
        cases = {
            "([])": None,
            "([)]": 2,
            "())(": 2,
            "((": 2,
            "": None,
            ")": 0,
            "(": 1,
            "()]": 2,
        }
        for s, expected in cases.items():
            with self.subTest(s=s):
                self.assertEqual(first_break_index(s), expected)

    def test_invalid_characters(self):
        for s in ("x", ")x"):
            with self.subTest(s=s):
                with self.assertRaises(ValueError):
                    first_break_index(s)

    def test_random(self):
        rng = random.Random(781)
        for _ in range(2000):
            s = random_brackets(rng, 10)
            self.assertEqual(first_break_index(s), brute_break_index(s), s)


class TextTests(unittest.TestCase):
    def test_examples(self):
        self.assertIs(
            is_text_balanced("f(a[0]) > 1", {"(": ")", "[": "]"}), True
        )
        self.assertIs(
            is_text_balanced("<a(b>)", {"<": ">", "(": ")"}), False
        )

    def test_only_listed_pairs_count(self):
        self.assertIs(is_text_balanced("(]", {"{": "}"}), True)
        self.assertIs(is_text_balanced("(]", {"(": ")"}), False)
        self.assertIs(is_text_balanced("a)", {"(": ")"}), False)
        self.assertIs(is_text_balanced("anything )(", {}), True)
        self.assertIs(is_text_balanced("", {"(": ")"}), True)

    def test_letters_can_be_brackets(self):
        self.assertIs(is_text_balanced("b-b-e-e", {"b": "e"}), True)
        self.assertIs(is_text_balanced("b-e-e", {"b": "e"}), False)

    def test_usual_roles_can_be_swapped(self):
        self.assertIs(is_text_balanced(")(", {")": "("}), True)
        self.assertIs(is_text_balanced("()", {")": "("}), False)

    def test_deep_text(self):
        n = 100_000
        pairs = {"(": ")", "[": "]"}
        self.assertIs(is_text_balanced("(" * n + "x" + ")" * n, pairs), True)
        self.assertIs(is_text_balanced("(" * n + "x" + "]" * n, pairs), False)

    def test_bad_pairs(self):
        bad = (
            {"": ")"},
            {"(": ""},
            {"((": ")"},
            {"(": "))"},
            {"|": "|"},
            {"(": ")", "[": ")"},
            {"(": ")", ")": "("},
            {1: 2},
            {("(",): ")"},
            {"(": [")"]},
            {"(": None},
        )
        for pairs in bad:
            with self.subTest(pairs=pairs):
                with self.assertRaises(ValueError):
                    is_text_balanced("", pairs)

    def test_random_with_noise(self):
        rng = random.Random(782)
        pairs = {"(": ")", "[": "]", "{": "}"}
        for _ in range(1000):
            s = random_brackets(rng, 10)
            noisy = "".join(rng.choice(["", "a", " ", "<"]) + c for c in s)
            self.assertIs(is_text_balanced(noisy, pairs), brute_balanced(s), s)


class RoundTests(unittest.TestCase):
    def test_every_short_string(self):
        for length in range(11):
            for chars in itertools.product("()", repeat=length):
                s = "".join(chars)
                self.assertIs(is_round_balanced(s), brute_balanced(s), s)

    def test_invalid_characters(self):
        for s in ("[]", "( )", ")x"):
            with self.subTest(s=s):
                with self.assertRaises(ValueError):
                    is_round_balanced(s)


class CheckerTests(unittest.TestCase):
    def test_example(self):
        checker = BracketChecker()
        self.assertIs(checker.is_balanced(), True)
        self.assertIs(checker.feed("(["), True)
        self.assertIs(checker.is_balanced(), False)
        self.assertIs(checker.feed("])"), True)
        self.assertIs(checker.is_balanced(), True)

    def test_broken_text_stays_broken(self):
        checker = BracketChecker()
        self.assertIs(checker.feed("(]"), False)
        self.assertIs(checker.is_balanced(), False)
        for chunk in (")", "()", ""):
            self.assertIs(checker.feed(chunk), False)
            self.assertIs(checker.is_balanced(), False)
        with self.assertRaises(ValueError):
            checker.feed("x")

    def test_empty_chunk(self):
        checker = BracketChecker()
        self.assertIs(checker.feed(""), True)
        self.assertIs(checker.is_balanced(), True)
        checker.feed("(")
        self.assertIs(checker.feed(""), True)
        self.assertIs(checker.is_balanced(), False)

    def test_invalid_chunk_changes_nothing(self):
        checker = BracketChecker()
        checker.feed("(")
        for chunk in (")x", "]x", "[x"):
            with self.assertRaises(ValueError):
                checker.feed(chunk)
        self.assertIs(checker.feed(")"), True)
        self.assertIs(checker.is_balanced(), True)

    def test_checkers_are_independent(self):
        first, second = BracketChecker(), BracketChecker()
        first.feed("(")
        self.assertIs(second.is_balanced(), True)

    def test_random_chunks(self):
        rng = random.Random(783)
        for _ in range(1000):
            s = random_brackets(rng, 10)
            checker = BracketChecker()
            start = 0
            while start < len(s):
                end = min(len(s), start + rng.randint(1, 4))
                can_finish = checker.feed(s[start:end])
                rest = reduce_pairs(s[:end])
                self.assertIs(can_finish, not any(c in ")]}" for c in rest), s)
                self.assertIs(checker.is_balanced(), rest == "", s)
                start = end


if __name__ == "__main__":
    unittest.main()

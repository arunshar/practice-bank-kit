"""Tests for m012. They import only from the module named solution."""

import random
import unittest
from itertools import combinations

from solution import (
    count_min_removals,
    min_remove,
    min_remove_multi,
    remove_by_reported_rule,
)

ROUND = "()"
ALL = "()[]{}"


def is_valid(text, brackets):
    """Check validity by erasing touching pairs until nothing changes."""
    left = "".join(ch for ch in text if ch in brackets)
    pairs = [brackets[i:i + 2] for i in range(0, len(brackets), 2)]
    while True:
        shorter = left
        for pair in pairs:
            shorter = shorter.replace(pair, "")
        if shorter == left:
            return not left
        left = shorter


def is_subsequence(small, big):
    rest = iter(big)
    return all(ch in rest for ch in small)


def brute_answers(text, brackets):
    """Return (fewest deletions, set of all results that reach it)."""
    spots = [i for i, ch in enumerate(text) if ch in brackets]
    for size in range(len(spots) + 1):
        found = set()
        for gone in combinations(spots, size):
            result = "".join(ch for i, ch in enumerate(text) if i not in gone)
            if is_valid(result, brackets):
                found.add(result)
        if found:
            return size, found
    raise AssertionError("deleting every bracket is valid")


class Checks(unittest.TestCase):
    def check(self, result, text, brackets, deletions):
        self.assertEqual(len(text) - len(result), deletions, (text, result))
        self.assertTrue(is_valid(result, brackets), (text, result))
        self.assertTrue(is_subsequence(result, text), (text, result))
        self.assertEqual(
            [ch for ch in result if ch not in brackets],
            [ch for ch in text if ch not in brackets],
        )


class BaseTests(Checks):
    CASES = [
        ("a(b)c)", 1), ("))((", 4), ("(()", 1), (")x(y)z(", 2),
        ("plain", 0), ("", 0), ("(", 1), (")", 1), ("()", 0), ("()()", 0),
        (")(", 2), ("(a(b)c", 1), ("([)]", 0), ("a]b", 0),
    ]

    def test_examples_and_edges(self):
        for text, deletions in self.CASES:
            with self.subTest(text=text):
                self.check(min_remove(text), text, ROUND, deletions)
                self.assertEqual(count_min_removals(text), deletions)

    def test_unique_answers(self):
        self.assertEqual(min_remove("))(("), "")
        self.assertEqual(min_remove(")x(y)z("), "x(y)z")
        self.assertEqual(min_remove("([)]"), "([)]")

    def test_tie_example_accepts_both(self):
        self.assertEqual(brute_answers("a(b)c)", ROUND), (1, {"a(b)c", "a(bc)"}))
        self.assertIn(min_remove("a(b)c)"), {"a(b)c", "a(bc)"})

    def test_full_width_brackets_are_ordinary(self):
        text = "\uff08a\uff09\uff09"
        self.assertEqual(min_remove(text), text)
        self.assertEqual(min_remove_multi(text), text)
        self.assertEqual(count_min_removals(text), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(1200):
            text = "".join(rng.choice("(()))a[") for _ in range(rng.randint(0, 9)))
            fewest, answers = brute_answers(text, ROUND)
            self.assertIn(min_remove(text), answers, text)
            self.assertEqual(count_min_removals(text), fewest, text)

    def test_long_and_deep(self):
        n = 50_000
        deep = "(" * n + ")" * n
        self.assertEqual(min_remove(deep), deep)
        self.assertEqual(min_remove(")" * n + "(" * n), "")
        self.assertEqual(count_min_removals("(" * n + ")"), n - 1)


class SeveralTypesTests(Checks):
    CASES = [
        ("{[()]}", 0), ("([)]", 2), ("a]b", 1), ("", 0), ("xyz", 0),
        ("([)", 1), ("(]", 2), ("[({})", 1), ("{(})", 2), ("][", 2),
        ("(((([))))", 1), ("()[]{}", 0), ("(a[b)c]d", 2), ("[(])[]", 2),
    ]

    def test_examples_and_edges(self):
        for text, deletions in self.CASES:
            with self.subTest(text=text):
                self.check(min_remove_multi(text), text, ALL, deletions)

    def test_random_against_brute_force(self):
        rng = random.Random(1249)
        for _ in range(1500):
            alphabet = rng.choice(["()[]", "()[]{}", "([)]x"])
            text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 9)))
            _, answers = brute_answers(text, ALL)
            self.assertIn(min_remove_multi(text), answers, text)

    def test_one_type_agrees_with_base(self):
        rng = random.Random(7)
        for _ in range(200):
            text = "".join(rng.choice("()a") for _ in range(30))
            self.check(min_remove_multi(text), text, ALL, count_min_removals(text))

    def test_long_valid_and_medium_crossing(self):
        deep = "([{" * 20_000 + "}])" * 20_000
        self.assertEqual(min_remove_multi(deep), deep)
        # Every ")" comes after every "[", so only one type can survive.
        crossing = "(" * 30 + "[" * 25 + ")" * 30 + "]" * 25
        self.check(min_remove_multi(crossing), crossing, ALL, 50)

    def test_brackets_without_any_partner(self):
        n = 50_000
        for text, kept in (
            ("(" * n, ""), (")" * n + "(" * n, ""), ("[" * n + "(x)" + "}" * n, "(x)"),
            ("a" + "([" * n, "a"),
        ):
            with self.subTest(start=text[:6]):
                self.assertEqual(min_remove_multi(text), kept)

    def test_second_cleaning_round(self):
        # The "(" lose their only possible partner after "[" is gone.
        self.assertEqual(min_remove_multi("(" * 50_000 + "[)"), "()")

    def test_removing_one_bracket_creates_new_neighbors(self):
        # "[" has no partner, and "(" meets ")" only after "[" is gone.
        self.assertEqual(min_remove_multi("{([)}"), "{()}")
        self.assertEqual(min_remove_multi("(" * 40_000 + "[" + ")" * 40_000),
                         "(" * 40_000 + ")" * 40_000)


class ReportedRuleTests(Checks):
    def test_exact_outputs(self):
        cases = {
            "": "", "{[()]}": "{[()]}", "a]b": "ab", "([)]": "[]",
            "([)": "", "(((([))))": "", "[({})": "({})", "(a": "a",
            "(x]y)": "(xy)",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(remove_by_reported_rule(text), expected)

    def test_valid_but_sometimes_more_deletions(self):
        rng = random.Random(99)
        worse = 0
        for _ in range(500):
            text = "".join(rng.choice(ALL) for _ in range(rng.randint(0, 9)))
            result = remove_by_reported_rule(text)
            fewest, _ = brute_answers(text, ALL)
            self.assertTrue(is_valid(result, ALL), text)
            self.assertTrue(is_subsequence(result, text), text)
            self.assertGreaterEqual(len(text) - len(result), fewest)
            worse += len(text) - len(result) > fewest
        self.assertGreater(worse, 0)


if __name__ == "__main__":
    unittest.main()

"""Tests for b067. The brute force below tries every string in alphabet order."""
import random
import time
import unittest
from itertools import product

from solution import (
    follows_pattern,
    smallest_string,
    smallest_string_linear,
    smallest_string_wildcard,
)

BASE_SOLVERS = (smallest_string, smallest_string_linear, smallest_string_wildcard)

# (pattern, word, answer), the examples of question.md in order.
EXAMPLES = [
    ("TF", "aa", "aab"),
    ("FT", "ab", "aab"),
    ("FFT", "aaa", "abaaa"),
    ("TFFT", "aba", "abaaba"),
    ("TT", "ab", ""),
    ("TFT", "aa", ""),
    ("F", "a", "b"),
    ("FF", "c", "aa"),
]


def is_valid(pattern, word, text):
    """Direct check of the statement. '?' accepts any window."""
    size = len(word)
    for start, mark in enumerate(pattern):
        same = text[start:start + size] == word
        if (mark == "T" and not same) or (mark == "F" and same):
            return False
    return True


def brute(pattern, word, alphabet):
    """product() yields strings from smallest to largest in alphabet order."""
    for letters in product(alphabet, repeat=len(pattern) + len(word) - 1):
        text = "".join(letters)
        if is_valid(pattern, word, text):
            return text
    return ""


def strings(alphabet, longest):
    for size in range(1, longest + 1):
        for letters in product(alphabet, repeat=size):
            yield "".join(letters)


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        for pattern, word, answer in EXAMPLES:
            for solver in BASE_SOLVERS:
                with self.subTest(solver=solver.__name__, pattern=pattern, word=word):
                    self.assertEqual(solver(pattern, word), answer)

    def test_examples_match_brute_force(self):
        for pattern, word, answer in EXAMPLES:
            self.assertEqual(brute(pattern, word, "abc"), answer)

    def test_wildcard_examples(self):
        self.assertEqual(smallest_string_wildcard("?", "aa"), "aa")
        self.assertEqual(smallest_string_wildcard("T?T", "aa"), "aaaa")
        self.assertEqual(smallest_string_wildcard("F?F", "aa"), "abab")


class EdgeTests(unittest.TestCase):
    def check(self, pattern, word, answer, alphabet="abcdefghijklmnopqrstuvwxyz"):
        for solver in BASE_SOLVERS:
            with self.subTest(solver=solver.__name__):
                self.assertEqual(solver(pattern, word, alphabet), answer)

    def test_touching_true_windows_share_no_cell(self):
        self.check("TFT", "ab", "abab")

    def test_overlap_of_one_cell(self):
        self.check("TFT", "aba", "ababa")
        self.check("TFT", "abb", "")

    def test_all_true(self):
        self.check("TTTT", "zz", "zzzzz")

    def test_single_letter_word(self):
        self.check("TFTF", "a", "abab")
        self.check("TFTF", "z", "zaza")

    def test_first_cell_is_the_only_free_cell(self):
        self.check("FT", "aa", "baa")

    def test_last_cell_is_the_only_free_cell(self):
        self.check("TF", "aaa", "aaab")

    def test_one_letter_alphabet(self):
        self.check("TT", "aa", "aaa", "a")
        self.check("TF", "aa", "", "a")
        self.check("F", "a", "", "a")

    def test_alphabet_order_decides_smallest(self):
        self.check("F", "z", "y", "zyx")
        self.check("TF", "aa", "aaz", "zyxa")
        self.check("FF", "10", "000", "01")

    def test_reversed_alphabet_gives_largest(self):
        for pattern, word in (("FTF", "ab"), ("FF", "cc"), ("TFF", "bc")):
            valid = [
                "".join(t)
                for t in product("abc", repeat=len(pattern) + len(word) - 1)
                if is_valid(pattern, word, "".join(t))
            ]
            self.check(pattern, word, max(valid), "cba")

    def test_non_ascii_letters(self):
        self.check("TF", "éé", "ééa", "aé")

    def test_bad_input(self):
        bad = [
            ("", "a", "ab"),
            ("T", "", "ab"),
            ("t", "a", "ab"),
            ("TX", "a", "ab"),
            ("T F", "a", "ab"),
            ("T", "c", "ab"),
            ("T", "A", "ab"),
            ("F", "a", "aba"),
            ("F", "a", ""),
        ]
        for pattern, word, alphabet in bad:
            for solver in BASE_SOLVERS:
                with self.subTest(solver=solver.__name__, pattern=pattern, word=word):
                    with self.assertRaises(ValueError):
                        solver(pattern, word, alphabet)

    def test_default_alphabet_is_lowercase(self):
        for solver in BASE_SOLVERS:
            with self.assertRaises(ValueError):
                solver("T", "A")

    def test_wildcard_is_rejected_by_the_base_solvers(self):
        for solver in (smallest_string, smallest_string_linear):
            with self.assertRaises(ValueError):
                solver("T?", "a")


class CheckerTests(unittest.TestCase):
    def test_checker(self):
        self.assertTrue(follows_pattern("TF", "aa", "aab"))
        self.assertTrue(follows_pattern("TF", "aa", "aaz"))
        self.assertFalse(follows_pattern("TF", "aa", "aaa"))
        self.assertFalse(follows_pattern("TF", "aa", "aba"))
        self.assertFalse(follows_pattern("TF", "aa", "aabb"))
        self.assertFalse(follows_pattern("TF", "aa", ""))

    def test_checker_rejects_letters_outside_the_alphabet(self):
        for text in ("aaA", "aa?", "aa1", "aa\u00e9"):
            self.assertFalse(follows_pattern("TF", "aa", text))
        self.assertTrue(follows_pattern("TF", "00", "001", "01"))
        self.assertFalse(follows_pattern("TF", "00", "002", "01"))

    def test_checker_matches_the_definition(self):
        for pattern in strings("TF", 3):
            for word in strings("ab", 3):
                for letters in product("ab", repeat=len(pattern) + len(word) - 1):
                    text = "".join(letters)
                    self.assertEqual(
                        follows_pattern(pattern, word, text),
                        is_valid(pattern, word, text),
                    )

    def test_checker_bad_input(self):
        for pattern, word in (("", "a"), ("T", ""), ("T?", "a")):
            with self.assertRaises(ValueError):
                follows_pattern(pattern, word, "aa")


class BruteForceTests(unittest.TestCase):
    def test_every_small_case_with_two_letters(self):
        for pattern in strings("TF", 5):
            for word in strings("ab", 4):
                expected = brute(pattern, word, "ab")
                for solver in BASE_SOLVERS:
                    self.assertEqual(
                        solver(pattern, word, "ab"), expected, (pattern, word)
                    )

    def test_every_small_wildcard_case(self):
        for pattern in strings("TF?", 4):
            for word in strings("ab", 3):
                self.assertEqual(
                    smallest_string_wildcard(pattern, word, "ab"),
                    brute(pattern, word, "ab"),
                    (pattern, word),
                )

    def test_solvers_agree_on_every_medium_case(self):
        for pattern in strings("TF", 7):
            for word in strings("ab", 6):
                self.assertEqual(
                    smallest_string_linear(pattern, word, "ab"),
                    smallest_string(pattern, word, "ab"),
                    (pattern, word),
                )

    def test_random_three_letters(self):
        rng = random.Random(67)
        for _ in range(500):
            pattern = "".join(rng.choices("TF", (1, 2), k=rng.randint(1, 5)))
            word = "".join(rng.choices("abc", (4, 2, 1), k=rng.randint(1, 4)))
            expected = brute(pattern, word, "abc")
            for solver in BASE_SOLVERS:
                self.assertEqual(solver(pattern, word, "abc"), expected, (pattern, word))

    def test_random_solvable_long_cases(self):
        # Reading the pattern off a random text makes sure that an answer exists.
        rng = random.Random(3474)
        for _ in range(1500):
            word = "".join(rng.choices("ab", (3, 1), k=rng.randint(1, 8)))
            text = ""
            while len(text) < 40:
                text += word if rng.random() < 0.4 else rng.choice("ab")
            marks = [
                "T" if text[i:i + len(word)] == word else "F"
                for i in range(len(text) - len(word) + 1)
            ]
            pattern = "".join(marks)
            answer = smallest_string(pattern, word)
            self.assertTrue(is_valid(pattern, word, answer), (pattern, word))
            self.assertLessEqual(answer, text)
            self.assertEqual(smallest_string_linear(pattern, word), answer)


    def test_words_with_many_borders(self):
        # Periodic words and a Fibonacci word give many windows that end at one free cell.
        fibonacci = ["b", "a"]
        while len(fibonacci[-1]) < 34:
            fibonacci.append(fibonacci[-1] + fibonacci[-2])
        words = [fibonacci[-1], "aab" * 7 + "aa", "a" * 20, "a" * 19 + "b", "b" + "a" * 19]
        rng = random.Random(670)
        solved = 0
        for word in words:
            m = len(word)
            steps = [k for k in range(1, m) if word[k:] == word[:m - k]]
            steps += [m, m + 1, m + 2, m + 5]
            for _ in range(200):
                pattern = "F" * rng.randint(0, m + 3)
                for _ in range(rng.randint(1, 4)):
                    pattern += "T" + "F" * (rng.choice(steps) - 1)
                for alphabet in ("ab", "ba", "cab"):
                    answer = smallest_string(pattern, word, alphabet)
                    self.assertEqual(smallest_string_linear(pattern, word, alphabet), answer)
                    if answer:
                        solved += 1
                        self.assertTrue(is_valid(pattern, word, answer), (pattern, word))
        self.assertGreater(solved, 500)


class SpeedTests(unittest.TestCase):
    def test_standard_limits(self):
        word = "a" * 500
        began = time.perf_counter()
        answer = smallest_string("F" * 10_000, word)
        self.assertLess(time.perf_counter() - began, 5)
        self.assertEqual(answer, smallest_string_linear("F" * 10_000, word))
        self.assertTrue(follows_pattern("F" * 10_000, word, answer))

    def test_linear_version_on_long_word(self):
        size = 100_000
        word = "a" * size
        began = time.perf_counter()
        answer = smallest_string_linear("F" * size + "T", word)
        self.assertLess(time.perf_counter() - began, 5)
        self.assertEqual(answer, "a" * (size - 1) + "b" + word)


if __name__ == "__main__":
    unittest.main()

import random
import unittest
from collections import Counter
from itertools import combinations

from solution import (
    largest_distinct_subsequence,
    remove_duplicate_letters,
    smallest_distinct_subsequence,
    smallest_with_limit,
)


def all_valid(text, limit=1):
    """Every subsequence with min(limit, count) copies of each character."""
    need = {c: min(limit, n) for c, n in Counter(text).items()}
    size = sum(need.values())
    return {
        "".join(pick) for pick in combinations(text, size) if Counter(pick) == need
    }


class BaseProblem(unittest.TestCase):
    def test_examples(self):
        cases = {
            "bcabc": "abc",
            "cbacdcbc": "acdb",
            "abacb": "abc",
            "ba": "ba",
            "aaaa": "a",
            "": "",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(remove_duplicate_letters(text), expected)

    def test_small_shapes(self):
        cases = {
            "z": "z",
            "bab": "ab",
            "bba": "ba",
            "bbcaac": "bac",
            "abcabc": "abc",
            "cba": "cba",
            "cbacba": "acb",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertIn(expected, all_valid(text))
                self.assertEqual(remove_duplicate_letters(text), expected)

    def test_rejects_other_characters(self):
        for text in ("A", "aB", "a b", "a1", "\u00e9", "a-"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    remove_duplicate_letters(text)

    def test_rejects_look_alikes_of_plain_letters(self):
        # Full-width a, dotless i, Cyrillic a, an Arabic digit and a line break.
        for text in ("\uff41", "\u0131", "\u0430b", "a\u0663", "ab\n"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    remove_duplicate_letters(text)

    def test_second_run_changes_nothing(self):
        rng = random.Random(1262)
        for _ in range(200):
            text = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(300))
            result = remove_duplicate_letters(text)
            letters = iter(text)
            self.assertTrue(all(char in letters for char in result))
            self.assertEqual(sorted(result), sorted(set(text)))
            self.assertEqual(remove_duplicate_letters(result), result)

    def test_random_against_brute_force(self):
        rng = random.Random(126)
        for _ in range(1500):
            text = "".join(rng.choice("abcde") for _ in range(rng.randint(0, 11)))
            with self.subTest(text=text):
                self.assertEqual(remove_duplicate_letters(text), min(all_valid(text)))

    def test_large_inputs(self):
        alphabet = "abcdefghijklmnopqrstuvwxyz"
        falling = alphabet[::-1]
        self.assertEqual(remove_duplicate_letters(falling * 2), "a" + falling[:-1])
        self.assertEqual(remove_duplicate_letters(falling * 3800), alphabet)
        self.assertEqual(remove_duplicate_letters(alphabet * 3800), alphabet)


class Variants(unittest.TestCase):
    def test_any_characters(self):
        cases = {
            "bAbA": "Ab",
            "2121": "12",
            "\u00e9z\u00e9": "z\u00e9",
            "b a b": " ab",
            "": "",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(smallest_distinct_subsequence(text), expected)

    def test_more_than_1000_distinct_characters(self):
        rising = "".join(chr(0x4E00 + i) for i in range(5000))
        self.assertEqual(smallest_distinct_subsequence(rising[::-1] + rising), rising)

    def test_largest(self):
        cases = {"abcab": "cab", "ab": "ab", "aba": "ba", "bbb": "b", "": ""}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(largest_distinct_subsequence(text), expected)

    def test_any_and_largest_random(self):
        rng = random.Random(1081)
        for _ in range(1000):
            text = "".join(rng.choice("aZ3\u00e9") for _ in range(rng.randint(0, 11)))
            valid = all_valid(text)
            with self.subTest(text=text):
                self.assertEqual(smallest_distinct_subsequence(text), min(valid))
                self.assertEqual(largest_distinct_subsequence(text), max(valid))

    def test_limit_examples(self):
        cases = [
            ("bbaab", 2, "baab"),
            ("bbaabb", 2, "aabb"),
            ("cbacdcbc", 1, "acdb"),
            ("banana", 100, "banana"),
            ("", 3, ""),
        ]
        for text, limit, expected in cases:
            with self.subTest(text=text, limit=limit):
                self.assertEqual(smallest_with_limit(text, limit), expected)

    def test_limit_random(self):
        rng = random.Random(316)
        for _ in range(1500):
            text = "".join(rng.choice("abcd") for _ in range(rng.randint(0, 11)))
            limit = rng.randint(1, 4)
            with self.subTest(text=text, limit=limit):
                self.assertEqual(
                    smallest_with_limit(text, limit), min(all_valid(text, limit))
                )

    def test_limit_drops_many_copies_only_while_enough_remain(self):
        size = 50_000
        # All early b copies can go, because exactly enough copies follow.
        self.assertEqual(
            smallest_with_limit("b" * size + "a" + "b" * size, size), "a" + "b" * size
        )
        # One copy too few follows, so one early b has to stay in front.
        self.assertEqual(
            smallest_with_limit("b" * size + "a" + "b" * (size - 1), size),
            "ba" + "b" * (size - 1),
        )

    def test_limit_validation(self):
        for limit in (0, -1, True, 1.0, "2", None):
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    smallest_with_limit("ab", limit)


if __name__ == "__main__":
    unittest.main()

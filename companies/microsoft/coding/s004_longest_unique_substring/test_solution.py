"""Tests for s004: longest substring without repeating characters, returned as text."""
import itertools
import random
import unittest
from collections import Counter

from solution import (
    DistinctStream,
    longest_distinct_in_blocks,
    longest_distinct_length,
    longest_distinct_substring,
    longest_distinct_substring_first_version,
    longest_with_limit,
)

SUBSTRING_VERSIONS = (
    longest_distinct_substring,
    longest_distinct_substring_first_version,
)

# text, length, first longest piece
CASES = [
    ("abcabcbb", 3, "abc"),
    ("bbbbb", 1, "b"),
    ("pwwkew", 3, "wke"),
    ("abba", 2, "ab"),
    ("tmmzuxt", 5, "mzuxt"),
    ("", 0, ""),
    ("a", 1, "a"),
    ("aa", 1, "a"),
    ("abcdef", 6, "abcdef"),
    ("aabcd", 4, "abcd"),
    ("abcad", 4, "bcad"),
    ("abcddcba", 4, "abcd"),
    ("dvdf", 3, "vdf"),
    ("aA a", 3, "aA "),
    ("\u00e9\u4e2d\U0001f600\u4e2d", 3, "\u00e9\u4e2d\U0001f600"),
]


def brute_substring(text, limit=1):
    """Check every piece. Keep the first one of the greatest length."""
    best = ""
    for start in range(len(text)):
        for end in range(start + 1, len(text) + 1):
            piece = text[start:end]
            if max(Counter(piece).values()) <= limit and len(piece) > len(best):
                best = piece
    return best


def stream_answers(text):
    stream = DistinctStream()
    answers = []
    for character in text:
        stream.add(character)
        answers.append(stream.best())
    return answers


class BaseTests(unittest.TestCase):
    def test_length_cases(self):
        for text, length, _ in CASES:
            with self.subTest(text=text):
                self.assertEqual(longest_distinct_length(text), length)

    def test_substring_cases_and_first_on_tie(self):
        for text, _, piece in CASES:
            with self.subTest(text=text):
                for solve in SUBSTRING_VERSIONS:
                    self.assertEqual(solve(text), piece, (solve.__name__, text))

    def test_all_short_strings(self):
        for size in range(8):
            for letters in itertools.product("abc", repeat=size):
                text = "".join(letters)
                expected = brute_substring(text)
                self.assertEqual(longest_distinct_length(text), len(expected), text)
                for solve in SUBSTRING_VERSIONS:
                    self.assertEqual(solve(text), expected, (solve.__name__, text))

    def test_code_points_are_compared_without_normalization(self):
        # An ASCII 1, an Arabic-Indic 1 and a fullwidth 1 are three characters.
        self.assertEqual(longest_distinct_length("1\u0661\uff111"), 3)
        # One composed letter, and the same letter as two code points.
        self.assertEqual(longest_distinct_length("\u00e9e\u0301"), 3)
        self.assertEqual(longest_distinct_length("e\u0301e\u0301"), 2)

    def test_zero_character_and_a_copy_far_outside_the_window(self):
        for solve in SUBSTRING_VERSIONS:
            self.assertEqual(solve("\0a\0"), "\0a")
            # The old x is long gone, so it must not move the window.
            self.assertEqual(solve("x" + "yy" * 50 + "abcx"), "yabcx")

    def test_random_against_brute_force(self):
        rng = random.Random(51)
        for _ in range(400):
            alphabet = "abcdefgh 1"[: rng.randint(1, 10)]
            text = "".join(rng.choices(alphabet, k=rng.randint(0, 25)))
            expected = brute_substring(text)
            self.assertEqual(longest_distinct_length(text), len(expected), text)
            for solve in SUBSTRING_VERSIONS:
                self.assertEqual(solve(text), expected, (solve.__name__, text))

    def test_large_inputs(self):
        self.assertEqual(longest_distinct_length("ab" * 100_000), 2)
        distinct = "".join(chr(code) for code in range(0x4E00, 0x4E00 + 20_000))
        self.assertEqual(longest_distinct_length(distinct * 5), 20_000)
        for solve in SUBSTRING_VERSIONS:
            self.assertEqual(solve("ab" * 100_000), "ab")
            self.assertEqual(solve(distinct * 5), distinct)

    def test_rejects_non_strings(self):
        for bad in (None, b"abc", 12, ["a", "b"]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    longest_distinct_length(bad)
                for solve in SUBSTRING_VERSIONS:
                    with self.assertRaises(ValueError):
                        solve(bad)


class LimitTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(longest_with_limit("", 2), 0)
        self.assertEqual(longest_with_limit("aaaa", 2), 2)
        self.assertEqual(longest_with_limit("aaaa", 4), 4)
        self.assertEqual(longest_with_limit("aaaa", 9), 4)
        self.assertEqual(longest_with_limit("aabbaab", 2), 4)

    def test_random_against_brute_force(self):
        rng = random.Random(52)
        for _ in range(400):
            text = "".join(rng.choices("abcd", k=rng.randint(0, 20)))
            limit = rng.randint(1, 5)
            expected = len(brute_substring(text, limit))
            self.assertEqual(longest_with_limit(text, limit), expected, (text, limit))

    def test_all_short_strings(self):
        for size in range(7):
            for letters in itertools.product("abc", repeat=size):
                text = "".join(letters)
                for limit in (1, 2, 3):
                    expected = len(brute_substring(text, limit))
                    self.assertEqual(
                        longest_with_limit(text, limit), expected, (text, limit)
                    )

    def test_rejects_bad_arguments(self):
        for bad in (0, -1, True, 1.0, "1", None):
            with self.subTest(limit=bad):
                with self.assertRaises(ValueError):
                    longest_with_limit("abc", bad)
        with self.assertRaises(ValueError):
            longest_with_limit(None, 1)


class StreamTests(unittest.TestCase):
    def test_empty_stream(self):
        self.assertEqual(DistinctStream().best(), 0)

    def test_every_prefix(self):
        self.assertEqual(stream_answers("abbacd"), [1, 2, 2, 2, 3, 4])
        rng = random.Random(53)
        for _ in range(150):
            text = "".join(rng.choices("abcdef", k=rng.randint(1, 18)))
            expected = [
                len(brute_substring(text[:end])) for end in range(1, len(text) + 1)
            ]
            self.assertEqual(stream_answers(text), expected, text)

    def test_bad_character_changes_nothing(self):
        stream = DistinctStream()
        stream.add("a")
        for bad in ("", "bc", None, 5, b"a"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    stream.add(bad)
        self.assertEqual(stream.best(), 1)
        stream.add("b")
        self.assertEqual(stream.best(), 2)


class BlockTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(longest_distinct_in_blocks([]), 0)
        self.assertEqual(longest_distinct_in_blocks(["", ""]), 0)
        self.assertEqual(longest_distinct_in_blocks(["ab", "", "cd"]), 4)
        self.assertEqual(longest_distinct_in_blocks(["a", "b", "c", "a", "d"]), 4)
        self.assertEqual(longest_distinct_in_blocks(["aab", "cdd"]), 4)

    def test_generator_and_a_piece_that_spans_every_block(self):
        self.assertEqual(longest_distinct_in_blocks(c for c in "abcdefg"), 7)
        self.assertEqual(longest_distinct_in_blocks(["xa", "b", "", "c", "dx"]), 5)

    def test_random_cuts(self):
        rng = random.Random(54)
        for _ in range(1500):
            blocks = [
                "".join(rng.choices("abcdefg", k=rng.randint(0, 5)))
                for _ in range(rng.randint(0, 9))
            ]
            expected = len(brute_substring("".join(blocks)))
            self.assertEqual(longest_distinct_in_blocks(blocks), expected, blocks)

    def test_every_way_to_cut_a_text(self):
        for text in ("abcabc", "abba", "aabcdd", "abcdef", "dvdfda"):
            for cuts in itertools.product((False, True), repeat=len(text) - 1):
                blocks = [text[0]]
                for cut, character in zip(cuts, text[1:]):
                    if cut:
                        blocks.append(character)
                    else:
                        blocks[-1] += character
                expected = len(brute_substring(text))
                self.assertEqual(longest_distinct_in_blocks(blocks), expected, blocks)

    def test_rejects_bad_block(self):
        with self.assertRaises(ValueError):
            longest_distinct_in_blocks(["ab", None])


if __name__ == "__main__":
    unittest.main()

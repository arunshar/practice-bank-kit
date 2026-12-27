"""Tests for i027: Longest run of one repeated character."""

import random
import unittest

from solution import (
    longest_circular_run,
    longest_run_in_pieces,
    longest_run_per_character,
    longest_run_span,
    max_power,
)

NOT_STRINGS = [None, 7, 1.5, True, b"aab", ["a", "a"], ("a",)]


def brute_span(s):
    """Check every block, longest first, and return the earliest best one."""
    n = len(s)
    for length in range(n, 0, -1):
        for start in range(n - length + 1):
            if len(set(s[start:start + length])) == 1:
                return start, start + length
    return 0, 0


def brute_circular(s):
    """Check every start and every length up to len(s) with wrapped indices."""
    n = len(s)
    best = 0
    for start in range(n):
        for length in range(1, n + 1):
            if len({s[(start + j) % n] for j in range(length)}) == 1:
                best = max(best, length)
    return best


def brute_per_character(s):
    """For each character, grow a block of it until s no longer contains it."""
    result = {}
    for char in set(s):
        length = 1
        while char * (length + 1) in s:
            length += 1
        result[char] = length
    return result


class MaxPowerTest(unittest.TestCase):
    def test_examples(self):
        cases = [
            ("pinnnterest", 3),
            ("aabbbaa", 3),
            ("xyyzzzz", 4),
            ("abcd", 1),
            ("q", 1),
            ("aaAA", 2),
            ("", 0),
        ]
        for s, expected in cases:
            with self.subTest(s=s):
                self.assertEqual(max_power(s), expected)

    def test_run_position(self):
        self.assertEqual(max_power("aaab"), 3)
        self.assertEqual(max_power("baaab"), 3)
        self.assertEqual(max_power("baaa"), 3)
        self.assertEqual(max_power("aaaa"), 4)

    def test_equal_characters_that_are_not_neighbors(self):
        self.assertEqual(max_power("ababab"), 1)

    def test_any_character_counts(self):
        self.assertEqual(max_power("a   b"), 3)
        self.assertEqual(max_power("a\n\nb"), 2)
        self.assertEqual(max_power("1100011"), 3)
        self.assertEqual(max_power("\u00e9\u00e9e"), 2)
        self.assertEqual(max_power("\0\0\0a"), 3)

    def test_long_input(self):
        self.assertEqual(max_power("a" * 1_000_000), 1_000_000)
        self.assertEqual(max_power("ab" * 500_000), 1)

    def test_invalid_input(self):
        for bad in NOT_STRINGS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                max_power(bad)


class SpanTest(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [
            ("abbcc", (1, 3)),
            ("", (0, 0)),
            ("q", (0, 1)),
            ("abcd", (0, 1)),
            ("aaaa", (0, 4)),
            ("xyyzzzz", (3, 7)),
            ("aabbbaa", (2, 5)),
        ]
        for s, expected in cases:
            with self.subTest(s=s):
                self.assertEqual(longest_run_span(s), expected)

    def test_invalid_input(self):
        for bad in NOT_STRINGS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_run_span(bad)


class PerCharacterTest(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [
            ("aabaaa", {"a": 3, "b": 1}),
            ("aaabaa", {"a": 3, "b": 1}),
            ("aaAA", {"a": 2, "A": 2}),
            ("q", {"q": 1}),
            ("", {}),
        ]
        for s, expected in cases:
            with self.subTest(s=s):
                self.assertEqual(longest_run_per_character(s), expected)

    def test_invalid_input(self):
        for bad in NOT_STRINGS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_run_per_character(bad)


class CircularTest(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [
            ("aabcaaa", 5),
            ("aaa", 3),
            ("a", 1),
            ("", 0),
            ("ab", 1),
            ("aba", 2),
            ("abbba", 3),  # the wrapped run is shorter than the middle run
            ("aabb", 2),  # the ends touch but differ
        ]
        for s, expected in cases:
            with self.subTest(s=s):
                self.assertEqual(longest_circular_run(s), expected)

    def test_invalid_input(self):
        for bad in NOT_STRINGS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_circular_run(bad)


class PiecesTest(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [
            (["ab", "bb", "", "bc"], 4),
            ([], 0),
            (["", ""], 0),
            (["a"], 1),
            (["a", "", "a"], 2),
            (["aa", "bb"], 2),
            (["aaa", "b"], 3),
        ]
        for pieces, expected in cases:
            with self.subTest(pieces=pieces):
                self.assertEqual(longest_run_in_pieces(pieces), expected)

    def test_generator_and_plain_string(self):
        self.assertEqual(longest_run_in_pieces(p for p in ["xa", "aa"]), 3)
        self.assertEqual(longest_run_in_pieces("abbb"), 3)

    def test_invalid_input(self):
        for bad in (None, 7, ["a", None], ["a", 1], [b"aa"], [["a"]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_run_in_pieces(bad)


class RandomizedTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(1446)
        for _ in range(3000):
            alphabet = "abc"[: rng.randint(1, 3)]
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 12)))
            with self.subTest(s=s):
                start, end = brute_span(s)
                self.assertEqual(longest_run_span(s), (start, end))
                self.assertEqual(max_power(s), end - start)
                self.assertEqual(longest_circular_run(s), brute_circular(s))
                self.assertEqual(
                    longest_run_per_character(s), brute_per_character(s)
                )
                cuts = sorted(rng.randint(0, len(s)) for _ in range(3))
                edges = [0] + cuts + [len(s)]
                pieces = [s[a:b] for a, b in zip(edges, edges[1:])]
                self.assertEqual(longest_run_in_pieces(pieces), end - start)


class AdversarialTest(unittest.TestCase):
    def test_characters_that_only_look_equal(self):
        self.assertEqual(max_power("1\u0661\uff11"), 1)  # three different "1" digits
        self.assertEqual(max_power("e\u0301e\u0301"), 1)  # accents are separate
        self.assertEqual(max_power("\U0001f4cc" * 3 + "a"), 3)

    def test_circular_run_of_all_but_one_position(self):
        for n in range(2, 9):
            for i in range(n):
                s = "a" * i + "b" + "a" * (n - 1 - i)
                self.assertEqual(longest_circular_run(s), n - 1, s)

    def test_bad_piece_after_a_long_run_still_raises(self):
        with self.assertRaises(ValueError):
            longest_run_in_pieces(iter(["aaaa", "", None]))

    def test_run_across_many_one_character_pieces(self):
        self.assertEqual(longest_run_in_pieces(["b", *["", "a"] * 1000, "b"]), 1000)


if __name__ == "__main__":
    unittest.main()

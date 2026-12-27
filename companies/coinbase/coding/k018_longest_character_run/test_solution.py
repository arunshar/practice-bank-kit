"""Tests for k018: Longest run of one character."""

import random
import unittest

from solution import (
    longest_circular_run,
    longest_run_character,
    longest_run_in_pieces,
    longest_run_per_character,
    longest_run_span,
)

NOT_STRINGS = [None, 7, 1.5, True, b"aab", ["a", "a"], ("a",)]


def brute_span(s):
    """Check every block, longest first and from the right, and return the
    first block that holds one repeated character."""
    n = len(s)
    for length in range(n, 0, -1):
        for start in range(n - length, -1, -1):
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


class CharacterTest(unittest.TestCase):
    def check(self, cases):
        for s, expected in cases:
            with self.subTest(s=s):
                self.assertEqual(longest_run_character(s), expected)

    def test_examples(self):
        self.check([
            ("aabbbcc", "b"),
            ("aabbcc", "c"),
            ("bbabaa", "a"),
            ("aabaa", "a"),
            ("ababbba", "b"),
            ("abcd", "d"),
            ("q", "q"),
            ("aaAAb", "A"),
            ("", ""),
        ])

    def test_tie_uses_position_and_not_character_order(self):
        self.check([("aabb", "b"), ("bbaa", "a"), ("ab", "b"), ("ba", "a"),
                    ("ccaabb", "b"), ("bbccaad", "a")])

    def test_run_position(self):
        self.check([("aaab", "a"), ("baaab", "a"), ("baaa", "a"), ("aaaa", "a")])

    def test_total_count_does_not_matter(self):
        self.check([("aabbbaa", "b"), ("acacabbc", "b")])

    def test_ends_are_not_neighbors(self):
        self.check([("abba", "b"), ("abbaa", "a"), ("aabbba", "b")])

    def test_any_character_counts(self):
        self.check([
            ("a   b", " "),
            ("a\n\nb", "\n"),
            ("1100011", "0"),
            ("\u00e9\u00e9e", "\u00e9"),
            ("\0\0\0a", "\0"),
            ("1\u0661\uff11", "\uff11"),  # three different "1" digits
            ("a\U0001f4cc\U0001f4ccb", "\U0001f4cc"),
        ])

    def test_long_input(self):
        self.assertEqual(longest_run_character("a" * 1_000_000), "a")
        self.assertEqual(longest_run_character("ab" * 500_000), "b")

    def test_invalid_input(self):
        for bad in NOT_STRINGS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_run_character(bad)


class SpanTest(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [
            ("aabaa", (3, 5)),
            ("abbcc", (3, 5)),
            ("", (0, 0)),
            ("q", (0, 1)),
            ("abcd", (3, 4)),
            ("aaaa", (0, 4)),
            ("xyyzzzz", (3, 7)),
            ("aabbbaa", (2, 5)),
            ("aaabb", (0, 3)),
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

    def test_run_of_all_but_one_position(self):
        for n in range(2, 9):
            for i in range(n):
                s = "a" * i + "b" + "a" * (n - 1 - i)
                self.assertEqual(longest_circular_run(s), n - 1, s)


class PiecesTest(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = [
            (["ab", "bb", "", "bc"], ("b", 4)),
            ([], ("", 0)),
            (["", ""], ("", 0)),
            (["a"], ("a", 1)),
            (["a", "", "a"], ("a", 2)),
            (["aa", "bb"], ("b", 2)),
            (["bb", "aa"], ("a", 2)),
            (["aaa", "b"], ("a", 3)),
        ]
        for pieces, expected in cases:
            with self.subTest(pieces=pieces):
                self.assertEqual(longest_run_in_pieces(pieces), expected)

    def test_generator_and_plain_string(self):
        self.assertEqual(longest_run_in_pieces(p for p in ["xa", "aa"]), ("a", 3))
        self.assertEqual(longest_run_in_pieces("abbb"), ("b", 3))

    def test_run_across_many_one_character_pieces(self):
        pieces = ["b", *["", "a"] * 1000, "b"]
        self.assertEqual(longest_run_in_pieces(pieces), ("a", 1000))

    def test_invalid_input(self):
        for bad in (None, 7, ["a", None], ["a", 1], [b"aa"], [["a"]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_run_in_pieces(bad)
        with self.assertRaises(ValueError):
            longest_run_in_pieces(iter(["aaaa", "", None]))


class RandomizedTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(18)
        for _ in range(3000):
            alphabet = "cab"[: rng.randint(1, 3)]
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 12)))
            with self.subTest(s=s):
                start, end = brute_span(s)
                char = s[start:start + 1]
                self.assertEqual(longest_run_character(s), char)
                self.assertEqual(longest_run_span(s), (start, end))
                self.assertEqual(longest_circular_run(s), brute_circular(s))
                self.assertEqual(
                    longest_run_per_character(s), brute_per_character(s)
                )
                cuts = sorted(rng.randint(0, len(s)) for _ in range(3))
                edges = [0] + cuts + [len(s)]
                pieces = [s[a:b] for a, b in zip(edges, edges[1:])]
                self.assertEqual(longest_run_in_pieces(pieces), (char, end - start))


class AdversarialTest(unittest.TestCase):
    def test_combining_marks_are_separate_characters(self):
        # Each accented letter below is stored as a letter and a mark.
        self.assertEqual(longest_run_character("e\u0301e\u0301"), "\u0301")
        self.assertEqual(longest_run_character("ee\u0301"), "e")
        self.assertEqual(longest_run_character("\u00e9e\u0301"), "\u0301")

    def test_earlier_run_must_not_win_after_a_shorter_run(self):
        # The same character returns, and its two runs must not be added up.
        self.assertEqual(longest_run_span("aabaab"), (3, 5))
        self.assertEqual(longest_run_character("aabaabbb"), "b")
        self.assertEqual(longest_run_per_character("abaaba"), {"a": 2, "b": 1})

    def test_wrapped_run_ties_with_an_inner_run(self):
        self.assertEqual(longest_circular_run("abba"), 2)
        self.assertEqual(longest_circular_run("aabbbbaa"), 4)
        self.assertEqual(longest_circular_run("aabbba"), 3)

    def test_piece_boundary_exactly_at_a_run_change(self):
        self.assertEqual(longest_run_in_pieces(["aab", "baa"]), ("a", 2))
        self.assertEqual(longest_run_in_pieces(["aa", "", "baa"]), ("a", 2))
        self.assertEqual(longest_run_in_pieces(["aa", "", "bb", "b"]), ("b", 3))


if __name__ == "__main__":
    unittest.main()

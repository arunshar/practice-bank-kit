"""Tests for s010. The brute force below tries every allowed length directly."""
import random
import time
import unittest

from solution import (
    longest_most_frequent_substring,
    max_disjoint_occurrences,
    max_freq,
    max_occurrences,
    max_occurrences_exact_unique,
    max_occurrences_large_lengths,
    most_frequent_substring,
)

ALL_LIMIT_FUNCTIONS = (
    max_occurrences,
    most_frequent_substring,
    longest_most_frequent_substring,
    max_disjoint_occurrences,
    max_occurrences_exact_unique,
    max_occurrences_large_lengths,
)


def brute_starts(s, low, high, accepts):
    """Map every piece that qualifies to the list of its start indices."""
    starts = {}
    for i in range(len(s)):
        for length in range(low, high + 1):
            if i + length <= len(s):
                piece = s[i : i + length]
                if accepts(len(set(piece))):
                    starts.setdefault(piece, []).append(i)
    return starts


def random_cases(seed, rounds):
    rng = random.Random(seed)
    for _ in range(rounds):
        alphabet = "abcd"[: rng.randint(1, 4)]
        s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 14)))
        low = rng.randint(1, 6)
        yield s, low, rng.randint(low, 8), rng.randint(0, 5)


class ExampleTests(unittest.TestCase):
    CASES = [
        ("abcde", 2, 4, 4, 1),  # the source example
        ("abcabxab", 2, 3, 2, 3),
        ("abababa", 3, 3, 2, 3),
        ("aaaa", 1, 3, 1, 4),
        ("xyzxyz", 3, 3, 2, 0),
        ("abc", 4, 6, 3, 0),
    ]

    def test_examples(self):
        for s, low, high, unique, expected in self.CASES:
            with self.subTest(s=s, low=low, high=high, unique=unique):
                self.assertEqual(max_occurrences(s, low, high, unique), expected)
                self.assertEqual(max_occurrences_large_lengths(s, low, high, unique), expected)
                self.assertEqual(max_freq(s, unique, low, high), expected)

    def test_unrestricted_limit_is_any_large_number(self):
        for unique in (4, 5, 26, 1000):
            self.assertEqual(max_occurrences("abcde", 2, 4, unique), 1)

    def test_overlap_statement(self):
        self.assertEqual(max_occurrences("ababa", 3, 3, 2), 2)


class EdgeTests(unittest.TestCase):
    def test_empty_string(self):
        self.assertEqual(max_occurrences("", 1, 1, 1), 0)
        self.assertEqual(most_frequent_substring("", 1, 1, 1), ("", 0))
        self.assertEqual(longest_most_frequent_substring("", 1, 1, 1), "")
        self.assertEqual(max_disjoint_occurrences("", 1, 1, 1), 0)
        self.assertEqual(max_occurrences_exact_unique("", 1, 1, 1), 0)
        self.assertEqual(max_occurrences_large_lengths("", 1, 1, 1), 0)

    def test_zero_different_characters(self):
        self.assertEqual(max_occurrences("aaa", 1, 2, 0), 0)
        self.assertEqual(max_occurrences_exact_unique("aaa", 1, 2, 0), 0)
        self.assertEqual(max_occurrences_large_lengths("aaa", 1, 2, 0), 0)

    def test_whole_string_is_the_only_window(self):
        self.assertEqual(max_occurrences("abc", 3, 3, 3), 1)
        self.assertEqual(max_occurrences("abc", 3, 3, 2), 0)
        self.assertEqual(max_occurrences_large_lengths("abc", 3, 3, 3), 1)

    def test_last_window_counts(self):
        self.assertEqual(max_occurrences("abxab", 2, 2, 2), 2)

    def test_max_length_beyond_string(self):
        self.assertEqual(max_occurrences("aab", 1, 99, 1), 2)
        self.assertEqual(longest_most_frequent_substring("ab", 1, 99, 2), "ab")
        self.assertEqual(max_occurrences_exact_unique("aab", 1, 99, 2), 1)

    def test_any_character_and_case(self):
        self.assertEqual(max_occurrences("aA", 1, 1, 1), 1)
        self.assertEqual(max_occurrences("é \u0663é \u0663", 3, 3, 3), 2)

    def test_invalid_limits(self):
        bad = [(0, 1, 1), (-1, 2, 1), (0, 0, 1), (3, 2, 1), (1, 1, -1)]
        for function in ALL_LIMIT_FUNCTIONS:
            for s in ("", "abc"):
                for limits in bad:
                    with self.subTest(function=function.__name__, s=s, limits=limits):
                        with self.assertRaises(ValueError):
                            function(s, *limits)
        with self.assertRaises(ValueError):
            max_freq("abc", -1, 1, 1)
        with self.assertRaises(ValueError):
            max_freq("abc", 1, 2, 1)


class VariantTests(unittest.TestCase):
    def test_piece_ties(self):
        self.assertEqual(most_frequent_substring("abcabxab", 2, 3, 2), ("ab", 3))
        self.assertEqual(most_frequent_substring("ba", 1, 2, 2), ("b", 1))
        self.assertEqual(most_frequent_substring("xyz", 2, 2, 1), ("", 0))

    def test_longest_piece(self):
        self.assertEqual(longest_most_frequent_substring("xabcyabc", 2, 4, 4), "abc")
        self.assertEqual(longest_most_frequent_substring("xabcyabc", 2, 4, 2), "ab")
        self.assertEqual(longest_most_frequent_substring("xyz", 2, 2, 1), "")

    def test_disjoint(self):
        self.assertEqual(max_disjoint_occurrences("abababa", 3, 3, 2), 2)
        self.assertEqual(max_disjoint_occurrences("abab", 2, 2, 2), 2)
        self.assertEqual(max_disjoint_occurrences("aaaaa", 2, 4, 1), 2)

    def test_exact_unique_needs_longer_pieces(self):
        self.assertEqual(max_occurrences_exact_unique("aabaab", 1, 3, 2), 2)
        self.assertEqual(max_occurrences_exact_unique("ab", 1, 2, 2), 1)
        self.assertEqual(max_occurrences_exact_unique("ab", 1, 1, 2), 0)


class RandomTests(unittest.TestCase):
    def test_at_most_rules(self):
        for s, low, high, unique in random_cases(1297, 4000):
            starts = brute_starts(s, low, high, lambda k: k <= unique)
            best = max(map(len, starts.values()), default=0)
            winners = [p for p in starts if len(starts[p]) == best]
            with self.subTest(s=s, low=low, high=high, unique=unique):
                self.assertEqual(max_occurrences(s, low, high, unique), best)
                self.assertEqual(max_occurrences_large_lengths(s, low, high, unique), best)
                self.assertEqual(max_freq(s, unique, low, high), best)
                short = min(winners, key=lambda p: (len(p), starts[p][0]), default="")
                long = min(winners, key=lambda p: (-len(p), starts[p][0]), default="")
                self.assertEqual(most_frequent_substring(s, low, high, unique), (short, best))
                self.assertEqual(longest_most_frequent_substring(s, low, high, unique), long)
                # str.count scans from the left and counts copies that do not overlap.
                self.assertEqual(
                    max_disjoint_occurrences(s, low, high, unique),
                    max(map(s.count, starts), default=0),
                )

    def test_exact_rule(self):
        for s, low, high, unique in random_cases(42, 3000):
            starts = brute_starts(s, low, high, lambda k: k == unique)
            with self.subTest(s=s, low=low, high=high, unique=unique):
                self.assertEqual(
                    max_occurrences_exact_unique(s, low, high, unique),
                    max(map(len, starts.values()), default=0),
                )


class SizeTests(unittest.TestCase):
    def test_source_limits(self):
        rng = random.Random(7)
        s = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(100_000))
        began = time.perf_counter()
        self.assertEqual(max_occurrences(s, 26, 26, 26), 1)
        self.assertEqual(max_occurrences("ab" * 50_000, 26, 26, 2), 49_988)
        self.assertLess(time.perf_counter() - began, 5)

    def test_very_long_pieces(self):
        # There are 10_001 windows, and they cycle through three different pieces.
        s = "abc" * 10_000
        self.assertEqual(max_occurrences_large_lengths(s, 20_000, 30_000, 3), 3_334)
        self.assertEqual(max_occurrences_large_lengths(s, 20_000, 30_000, 2), 0)


class AdversarialTests(unittest.TestCase):
    def test_limit_is_met_exactly_and_missed_by_one(self):
        self.assertEqual(max_occurrences("abcabc", 3, 3, 3), 2)
        self.assertEqual(max_occurrences("abcabc", 3, 3, 2), 0)
        self.assertEqual(max_occurrences("aabbaabb", 4, 5, 2), 2)

    def test_digits_that_look_alike_and_astral_characters(self):
        # ASCII 1, Arabic-Indic 1 and superscript 1 are three characters.
        s = "1\u0661\u00b9" * 2
        self.assertEqual(max_occurrences(s, 1, 1, 1), 2)
        self.assertEqual(max_occurrences(s, 3, 3, 2), 0)
        faces = "\U0001f600\U0001f601" * 3
        self.assertEqual(max_occurrences(faces, 2, 2, 2), 3)
        self.assertEqual(max_occurrences_large_lengths(faces, 2, 2, 2), 3)

    def test_long_runs_agree_across_methods(self):
        s = "a" * 3000 + "b" + "a" * 3000
        for length in (1, 2, 3, 1023, 1024, 1025, 3000):
            expected = 2 * (3000 - length + 1)
            self.assertEqual(max_occurrences(s, length, length, 1), expected)
            self.assertEqual(max_occurrences_large_lengths(s, length, length, 1), expected)
        self.assertEqual(max_occurrences(s, 3001, 3001, 1), 0)


if __name__ == "__main__":
    unittest.main()

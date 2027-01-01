"""Tests for g149. Run: practicebank test g149 --target solution"""

import random
import unittest
from collections import Counter

from solution import (
    count_matching_splits,
    count_matching_splits_with_counts,
    longest_matching_split,
)


def brute_triplets(s, view=set):
    """Compare the two substrings of every triplet."""
    n = len(s)
    return [
        (i, j, k)
        for i in range(n)
        for j in range(i, n - 1)
        for k in range(j + 1, n)
        if view(s[i : j + 1]) == view(s[j + 1 : k + 1])
    ]


def count_with_maps(s):
    """A second check for longer strings: count the letter sets on each side of each split."""
    total = 0
    for j in range(len(s) - 1):
        left, right = Counter(), Counter()
        seen = frozenset()
        for i in range(j, -1, -1):
            seen |= {s[i]}
            left[seen] += 1
        seen = frozenset()
        for k in range(j + 1, len(s)):
            seen |= {s[k]}
            right[seen] += 1
        total += sum(count * right[letters] for letters, count in left.items())
    return total


def random_string(rng, longest, letters):
    return "".join(rng.choice(letters) for _ in range(rng.randint(0, longest)))


class CountTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(count_matching_splits("abab"), 1)
        self.assertEqual(count_matching_splits("aaa"), 4)

    def test_small_strings(self):
        for s, expected in (
            ("", 0),
            ("a", 0),
            ("aa", 1),
            ("ab", 0),
            ("abba", 2),
            ("aabb", 2),
            ("abcde", 0),
            ("abcabc", 1),
        ):
            with self.subTest(s=s):
                self.assertEqual(count_matching_splits(s), expected)
                self.assertEqual(len(brute_triplets(s)), expected)

    def test_bad_characters(self):
        for s in ("aB", "a b", "a1", "\u00e9a", "`", "{"):
            for function in (
                count_matching_splits,
                longest_matching_split,
                count_matching_splits_with_counts,
            ):
                with self.subTest(s=s), self.assertRaises(ValueError):
                    function(s)

    def test_all_letters(self):
        alphabet = "abcdefghijklmnopqrstuvwxyz"
        self.assertEqual(count_matching_splits(alphabet * 2), 1)
        self.assertEqual(count_matching_splits(alphabet + alphabet[::-1]), 26)
        self.assertEqual(longest_matching_split(alphabet * 2), (0, 25, 51))

    def test_random_against_brute_force(self):
        rng = random.Random(149)
        for _ in range(500):
            s = random_string(rng, 13, "abcd"[: rng.randint(1, 4)])
            self.assertEqual(count_matching_splits(s), len(brute_triplets(s)), s)

    def test_longer_strings_with_many_letters(self):
        rng = random.Random(2)
        for letters in ("ab", "abcdef", "abcdefghijklmnopqrstuvwxyz", "aaaaaaaz"):
            for _ in range(12):
                s = random_string(rng, 90, letters)
                self.assertEqual(count_matching_splits(s), count_with_maps(s), s)

    def test_large_inputs(self):
        n = 50_000
        self.assertEqual(count_matching_splits("a" * n), (n - 1) * n * (n + 1) // 6)
        alphabet = "abcdefghijklmnopqrstuvwxyz"
        self.assertEqual(count_matching_splits(alphabet[:1] * 9 + alphabet[1:]), 120)


class AdversarialTests(unittest.TestCase):
    def test_the_alphabet_many_times(self):
        # Both sides need at least 26 letters, and then every choice matches.
        copies = 200
        m = 26 * copies - 50
        s = "abcdefghijklmnopqrstuvwxyz" * copies
        self.assertEqual(count_matching_splits(s), (m - 1) * m * (m + 1) // 6)

    def test_a_letter_that_never_returns(self):
        # Every pair that covers the single z fails, so the two halves count alone.
        n = 300
        half = (n - 1) * n * (n + 1) // 6
        s = "a" * n + "z" + "a" * n
        self.assertEqual(count_matching_splits(s), 2 * half)
        self.assertEqual(longest_matching_split(s), (0, 0, n - 1))


class LongestTests(unittest.TestCase):
    def test_small_strings(self):
        self.assertEqual(longest_matching_split("abab"), (0, 1, 3))
        self.assertEqual(longest_matching_split("aaa"), (0, 0, 2))
        self.assertEqual(longest_matching_split("aabb"), (0, 0, 1))
        self.assertIsNone(longest_matching_split("abc"))
        self.assertIsNone(longest_matching_split(""))

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(500):
            s = random_string(rng, 12, "abcd"[: rng.randint(1, 4)])
            expected = min(
                brute_triplets(s), key=lambda t: (t[0] - t[2], t[0], t[1]), default=None
            )
            self.assertEqual(longest_matching_split(s), expected, s)


class EqualCountsTests(unittest.TestCase):
    def test_small_strings(self):
        self.assertEqual(count_matching_splits_with_counts("abab"), 1)
        self.assertEqual(count_matching_splits_with_counts("aaa"), 2)
        self.assertEqual(count_matching_splits_with_counts("aabab"), 2)
        self.assertEqual(count_matching_splits_with_counts(""), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(400):
            s = random_string(rng, 13, "abc"[: rng.randint(1, 3)])
            expected = len(brute_triplets(s, Counter))
            self.assertEqual(count_matching_splits_with_counts(s), expected, s)


if __name__ == "__main__":
    unittest.main()

import itertools
import random
import unittest

from solution import (
    can_be_palindrome_with_exactly_k_deletions,
    can_be_palindrome_with_k_deletions,
    can_be_palindrome_with_one_deletion,
    min_deletions_to_palindrome,
)


def brute_lengths(s):
    """Return every length of a palindrome that deletions can leave."""
    lengths = set()
    for mask in range(1 << len(s)):
        kept = [c for i, c in enumerate(s) if mask >> i & 1]
        if kept == kept[::-1]:
            lengths.add(len(kept))
    return lengths


def table_min_deletions(s):
    """Return the fewest deletions from a full table over all ranges."""
    n = len(s)
    cost = [[0] * (n + 1) for _ in range(n + 1)]  # cost[i][j] covers s[i:j]
    for size in range(2, n + 1):
        for i in range(n - size + 1):
            j = i + size
            if s[i] == s[j - 1]:
                cost[i][j] = cost[i + 1][j - 1]
            else:
                cost[i][j] = 1 + min(cost[i + 1][j], cost[i][j - 1])
    return cost[0][n]


class OneDeletionTest(unittest.TestCase):
    def check(self, s, expected):
        self.assertIs(can_be_palindrome_with_one_deletion(s), expected, s)

    def test_source_examples(self):
        self.check("aba", True)
        self.check("abca", True)
        self.check("abc", False)
        self.check("abcdef", False)

    def test_short_strings(self):
        for s in ("", "a", "ab", "aa"):
            self.check(s, True)

    def test_only_one_side_works(self):
        self.check("cuppucu", True)  # only the right end can go
        self.check("ucuppuc", True)  # only the left end can go
        self.check("xaba", True)
        self.check("abax", True)

    def test_two_deletions_needed(self):
        self.check("racxecyar", False)
        self.check("aabbcc", False)

    def test_characters_compared_exactly(self):
        self.check("Aa", True)
        self.check("AbBa", False)
        self.check("a b,a", False)
        self.check("\u00e9x\u00e9", True)

    def test_long_strings(self):
        half = "ab" * 25_000
        self.check(half + half[::-1], True)
        self.check(half + "x" + half[::-1] + "y", True)
        self.check("x" + half + half[::-1] + "yz", False)


class KDeletionsTest(unittest.TestCase):
    def check(self, s, k, expected):
        self.assertIs(can_be_palindrome_with_k_deletions(s, k), expected, (s, k))

    def test_examples(self):
        self.check("racxecyar", 2, True)
        self.check("racxecyar", 1, False)
        self.check("abcdef", 5, True)
        self.check("abcdef", 4, False)

    def test_zero_k(self):
        self.check("ab", 0, False)
        self.check("aba", 0, True)
        self.check("abba", 0, True)
        self.check("a", 0, True)
        self.check("", 0, True)

    def test_large_k(self):
        self.check("abc", 3, True)
        self.check("abc", 100, True)
        self.check("", 5, True)

    def test_negative_k(self):
        for s in ("", "a", "abc"):
            with self.assertRaises(ValueError):
                can_be_palindrome_with_k_deletions(s, -1)

    def test_all_different_at_size_limit(self):
        s = "".join(chr(1000 + i) for i in range(500))
        self.check(s, 499, True)
        self.check(s, 498, False)

    def test_long_string_with_small_k(self):
        half = "abcde" * 4_000
        s = "12" + half + "3" + half[::-1] + "45"
        self.check(s, 4, True)
        self.check(s, 3, False)


class MinDeletionsTest(unittest.TestCase):
    def test_examples(self):
        cases = {"": 0, "a": 0, "ab": 1, "aba": 0, "abca": 1,
                 "racxecyar": 2, "abcdef": 5}
        for s, expected in cases.items():
            self.assertEqual(min_deletions_to_palindrome(s), expected, s)


class ExactlyKDeletionsTest(unittest.TestCase):
    def check(self, s, k, expected):
        actual = can_be_palindrome_with_exactly_k_deletions(s, k)
        self.assertIs(actual, expected, (s, k))

    def test_examples(self):
        self.check("aba", 1, True)
        self.check("abba", 1, True)
        self.check("abc", 1, False)
        self.check("abc", 2, True)

    def test_k_near_length(self):
        self.check("abc", 3, True)
        self.check("abc", 4, False)
        self.check("", 0, True)
        self.check("", 1, False)

    def test_negative_k(self):
        for s in ("", "abc"):
            with self.assertRaises(ValueError):
                can_be_palindrome_with_exactly_k_deletions(s, -1)


class RandomTest(unittest.TestCase):
    def test_small_against_all_subsets(self):
        rng = random.Random(7)
        for _ in range(500):
            n = rng.randint(0, 9)
            s = "".join(rng.choice("abcd"[: rng.randint(1, 4)]) for _ in range(n))
            lengths = brute_lengths(s)
            fewest = n - max(lengths)
            self.assertEqual(min_deletions_to_palindrome(s), fewest, s)
            self.assertIs(can_be_palindrome_with_one_deletion(s), fewest <= 1, s)
            for k in range(n + 2):
                self.assertIs(
                    can_be_palindrome_with_k_deletions(s, k), fewest <= k, (s, k))
                self.assertIs(
                    can_be_palindrome_with_exactly_k_deletions(s, k),
                    n - k in lengths, (s, k))

    def test_medium_against_table(self):
        rng = random.Random(8)
        for _ in range(150):
            n = rng.randint(10, 45)
            s = "".join(rng.choice("abc") for _ in range(n))
            fewest = table_min_deletions(s)
            self.assertEqual(min_deletions_to_palindrome(s), fewest, s)
            self.assertIs(can_be_palindrome_with_k_deletions(s, fewest), True, s)
            if fewest:
                self.assertIs(
                    can_be_palindrome_with_k_deletions(s, fewest - 1), False, s)

    def test_every_short_string(self):
        for n in range(8):
            for letters in itertools.product("abc", repeat=n):
                s = "".join(letters)
                fewest = table_min_deletions(s)
                self.assertEqual(min_deletions_to_palindrome(s), fewest, s)
                self.assertIs(can_be_palindrome_with_one_deletion(s), fewest <= 1, s)

    def test_mismatch_only_at_the_center(self):
        side = "ab" * 20_000
        self.assertIs(can_be_palindrome_with_one_deletion(side + "xy" + side[::-1]), True)
        self.assertIs(can_be_palindrome_with_one_deletion(side + "xyz" + side[::-1]), False)
        self.assertIs(can_be_palindrome_with_k_deletions(side + "xyz" + side[::-1], 2), True)

    def test_near_palindromes(self):
        rng = random.Random(9)
        for _ in range(300):
            half = [rng.choice("ab") for _ in range(rng.randint(3, 12))]
            chars = half + half[::-1]
            for _ in range(rng.randint(1, 2)):
                chars.insert(rng.randint(0, len(chars)), rng.choice("ab"))
            s = "".join(chars)
            self.assertIs(can_be_palindrome_with_one_deletion(s),
                          table_min_deletions(s) <= 1, s)


if __name__ == "__main__":
    unittest.main()

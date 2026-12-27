"""Tests for s073. They import only from the module `solution`."""

import random
import unittest

from solution import (
    RepeatWatcher,
    contains_repeated_pattern,
    first_repeated_pattern,
    has_frequent_block,
    max_repeat_count,
    shortest_repeated_length,
)

EXAMPLES = [
    ("xyaaaa", 1, 3, True),
    ("zababq", 2, 2, True),
    ("ababac", 2, 3, False),
    ("abxab", 2, 2, False),
    ("aaa", 2, 2, False),
]


def brute_first(s, m, k):
    for start in range(len(s) - m * k + 1):
        if s[start:start + m * k] == s[start:start + m] * k:
            return start
    return -1


def brute_max(s, m):
    best = 0
    while brute_first(s, m, best + 1) != -1:
        best += 1
    return best


def brute_shortest(s, k):
    for m in range(1, len(s) + 1):
        if brute_first(s, m, k) != -1:
            return m
    return 0


def brute_frequent(s, m, k):
    starts = range(len(s) - m + 1)
    return any(sum(s[i:i + m] == s[j:j + m] for j in starts) >= k for i in starts)


class ContainsTests(unittest.TestCase):
    def test_examples(self):
        for s, m, k, expected in EXAMPLES:
            with self.subTest(s=s, m=m, k=k):
                self.assertIs(contains_repeated_pattern(s, m, k), expected)

    def test_whole_string_and_one_short(self):
        self.assertTrue(contains_repeated_pattern("abcabcabc", 3, 3))
        self.assertFalse(contains_repeated_pattern("abcabcab", 3, 3))

    def test_repeat_at_the_very_end(self):
        self.assertTrue(contains_repeated_pattern("qzabab", 2, 2))

    def test_broken_repeat_does_not_add_up(self):
        self.assertFalse(contains_repeated_pattern("aabaab", 1, 3))

    def test_k_equal_to_one(self):
        self.assertTrue(contains_repeated_pattern("abc", 3, 1))
        self.assertFalse(contains_repeated_pattern("abc", 4, 1))

    def test_empty_string(self):
        self.assertFalse(contains_repeated_pattern("", 1, 1))
        self.assertFalse(contains_repeated_pattern("", 2, 3))

    def test_exact_matching_of_characters(self):
        self.assertFalse(contains_repeated_pattern("aA", 1, 2))
        self.assertTrue(contains_repeated_pattern("a é é", 2, 2))

    def test_list_input(self):
        self.assertTrue(contains_repeated_pattern([7, 1, 2, 1, 2], 2, 2))
        self.assertFalse(contains_repeated_pattern([1, 2, 1, 3], 2, 2))

    def test_invalid_arguments(self):
        for m, k in [(0, 2), (-1, 2), (2, 0), (2, -1)]:
            with self.subTest(m=m, k=k):
                with self.assertRaises(ValueError):
                    contains_repeated_pattern("abab", m, k)

    def test_large_input(self):
        s = "a" * 49_999 + "b" + "a" * 50_000
        self.assertFalse(contains_repeated_pattern(s, 25_000, 3))
        self.assertTrue(contains_repeated_pattern(s, 25_000, 2))


class VariantTests(unittest.TestCase):
    def test_first_index(self):
        self.assertEqual(first_repeated_pattern("zababq", 2, 2), 1)
        self.assertEqual(first_repeated_pattern("aabb", 1, 2), 0)
        self.assertEqual(first_repeated_pattern("abab", 2, 3), -1)
        self.assertEqual(first_repeated_pattern("abc", 2, 1), 0)
        self.assertEqual(first_repeated_pattern("", 1, 1), -1)

    def test_max_count(self):
        self.assertEqual(max_repeat_count("xyaaaa", 1), 4)
        self.assertEqual(max_repeat_count("ababa", 2), 2)
        self.assertEqual(max_repeat_count("abc", 3), 1)
        self.assertEqual(max_repeat_count("abc", 4), 0)
        self.assertEqual(max_repeat_count("", 1), 0)

    def test_shortest_length(self):
        self.assertEqual(shortest_repeated_length("zababq", 2), 2)
        self.assertEqual(shortest_repeated_length("aaaa", 2), 1)
        self.assertEqual(shortest_repeated_length("abcabc", 2), 3)
        self.assertEqual(shortest_repeated_length("abc", 2), 0)
        self.assertEqual(shortest_repeated_length("", 1), 0)

    def test_frequent_block(self):
        self.assertTrue(has_frequent_block("abxab", 2, 2))
        self.assertTrue(has_frequent_block("aaa", 2, 2))
        self.assertFalse(has_frequent_block("aaa", 2, 3))
        self.assertFalse(has_frequent_block("ab", 3, 1))

    def test_frequent_block_at_full_size(self):
        n, m = 100_000, 50_000
        self.assertTrue(has_frequent_block("a" * n, m, n - m + 1))
        self.assertFalse(has_frequent_block("a" * n, m, n - m + 2))
        # Every block holds the single b at a different place, or not at all.
        s = "a" * m + "b" + "a" * (n - m - 1)
        self.assertFalse(has_frequent_block(s, m, 2))

    def test_frequent_block_for_every_length(self):
        # Two equal halves with a unique middle, so each inner block starts twice.
        half = "abcdefghijklmnopq"
        for m in range(1, len(half) + 1):
            with self.subTest(m=m):
                self.assertTrue(has_frequent_block(half + "#" + half, m, 2))
                self.assertFalse(has_frequent_block(half + "#" + half, m, 3))
        self.assertFalse(has_frequent_block(half + "#" + half, len(half) + 1, 2))

    def test_repeat_one_match_short(self):
        # The last character of the last copy is wrong, at every block length.
        for m in range(1, 9):
            block = "abcdefgh"[:m]
            good = "#" + block * 3
            self.assertEqual(first_repeated_pattern(good, m, 3), 1)
            self.assertEqual(first_repeated_pattern(good[:-1] + "!", m, 3), -1)
            self.assertEqual(max_repeat_count(good[:-1] + "!", m), 2)

    def test_variant_invalid_arguments(self):
        calls = [
            lambda: first_repeated_pattern("a", 0, 1),
            lambda: first_repeated_pattern("a", 1, 0),
            lambda: max_repeat_count("a", 0),
            lambda: shortest_repeated_length("a", 0),
            lambda: has_frequent_block("a", 0, 1),
            lambda: has_frequent_block("a", 1, 0),
            lambda: RepeatWatcher(0, 1),
            lambda: RepeatWatcher(1, 0),
        ]
        for number, call in enumerate(calls):
            with self.subTest(call=number):
                with self.assertRaises(ValueError):
                    call()


class WatcherTests(unittest.TestCase):
    def test_answers_after_each_character(self):
        watcher = RepeatWatcher(2, 2)
        self.assertEqual([watcher.push(c) for c in "zababq"],
                         [False, False, False, False, True, True])

    def test_k_equal_to_one(self):
        watcher = RepeatWatcher(2, 1)
        self.assertEqual([watcher.push(c) for c in "abc"], [False, True, True])

    def test_bad_push_changes_nothing(self):
        watcher = RepeatWatcher(1, 2)
        self.assertFalse(watcher.push("a"))
        for bad in ("", "ab", None, 5):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    watcher.push(bad)
        self.assertTrue(watcher.push("a"))


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(1566)
        for _ in range(4000):
            s = "".join(rng.choice("ab" if rng.random() < 0.8 else "abc")
                        for _ in range(rng.randint(0, 14)))
            m, k = rng.randint(1, 5), rng.randint(1, 5)
            with self.subTest(s=s, m=m, k=k):
                start = brute_first(s, m, k)
                self.assertEqual(first_repeated_pattern(s, m, k), start)
                self.assertIs(contains_repeated_pattern(s, m, k), start != -1)
                self.assertEqual(max_repeat_count(s, m), brute_max(s, m))
                self.assertEqual(shortest_repeated_length(s, k), brute_shortest(s, k))
                self.assertIs(has_frequent_block(s, m, k), brute_frequent(s, m, k))
                watcher = RepeatWatcher(m, k)
                for end in range(1, len(s) + 1):
                    self.assertIs(watcher.push(s[end - 1]),
                                  brute_first(s[:end], m, k) != -1)


if __name__ == "__main__":
    unittest.main()

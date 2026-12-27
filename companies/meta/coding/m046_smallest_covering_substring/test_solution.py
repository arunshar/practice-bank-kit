"""Tests for m046. They import only from the module named solution."""

import random
import time
import tracemalloc
import unittest
from collections import Counter

from solution import (
    all_smallest_cover_starts,
    smallest_cover,
    smallest_cover_distinct,
    smallest_cover_in_order,
    smallest_cover_span_from_stream,
)


def covers(piece, t):
    have = Counter(piece)
    return all(have[ch] >= k for ch, k in Counter(t).items())


def covers_distinct(piece, t):
    return set(t) <= set(piece)


def covers_in_order(piece, t):
    rest = iter(piece)
    return all(ch in rest for ch in t)


def brute_starts(s, t, accept):
    """Return (length, starts) of all shortest accepted pieces, or None."""
    for length in range(len(s) + 1):
        starts = [
            i for i in range(len(s) - length + 1) if accept(s[i:i + length], t)
        ]
        if starts:
            return length, starts
    return None


def brute_piece(s, t, accept):
    found = brute_starts(s, t, accept)
    if found is None:
        return ""
    length, starts = found
    return s[starts[0]:starts[0] + length]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for s, t, expected in [
            ("xaybzcab", "abc", "cab"),
            ("abcaab", "aab", "aab"),
            ("ab", "aab", ""),
            ("abba", "ab", "ab"),
            ("q", "q", "q"),
            ("abc", "", ""),
        ]:
            with self.subTest(s=s, t=t):
                self.assertEqual(smallest_cover(s, t), expected)

    def test_empty_inputs(self):
        self.assertEqual(smallest_cover("", ""), "")
        self.assertEqual(smallest_cover("", "a"), "")

    def test_whole_string_and_both_ends(self):
        self.assertEqual(smallest_cover("axxb", "ba"), "axxb")
        self.assertEqual(smallest_cover("abxxaxb", "ab"), "ab")
        self.assertEqual(smallest_cover("axbxxba", "ab"), "ba")

    def test_missing_character(self):
        self.assertEqual(smallest_cover("aaaa", "ab"), "")

    def test_tie_returns_leftmost(self):
        self.assertEqual(smallest_cover("axb--bya", "ab"), "axb")

    def test_case_and_unicode(self):
        self.assertEqual(smallest_cover("aA", "A"), "A")
        self.assertEqual(smallest_cover("1é \U0001F600é", "é\U0001F600"),
                         "\U0001F600é")

    def test_combining_mark_is_its_own_character(self):
        # "e" plus a combining accent is two code points, unlike "\u00e9".
        self.assertEqual(smallest_cover("\u00e9", "e\u0301"), "")
        self.assertEqual(smallest_cover("xe\u0301", "\u0301e"), "e\u0301")

    def test_every_later_window_is_one_shorter(self):
        # Copies of "a" are spread out first and packed together later.
        k = 200
        s = "ax" * k + "a" * k
        self.assertEqual(smallest_cover(s, "a" * k), "a" * k)
        self.assertEqual(all_smallest_cover_starts(s, "a" * k), [2 * k])

    def test_large_inputs_are_fast(self):
        n = 100_000
        began = time.perf_counter()
        self.assertEqual(smallest_cover("a" * n + "b", "ab"), "ab")
        self.assertEqual(smallest_cover("b" + "a" * n, "ab"), "ba")
        self.assertEqual(smallest_cover("ab" * (n // 2), "ab" * (n // 4)),
                         "ab" * (n // 4))
        self.assertLess(time.perf_counter() - began, 3.0)


class VariantTests(unittest.TestCase):
    def test_distinct(self):
        self.assertEqual(smallest_cover_distinct("abcaab", "aab"), "ab")
        self.assertEqual(smallest_cover_distinct("ab", "aaabbb"), "ab")
        self.assertEqual(smallest_cover_distinct("ab", "abc"), "")
        self.assertEqual(smallest_cover_distinct("ab", ""), "")

    def test_all_starts(self):
        self.assertEqual(all_smallest_cover_starts("abba", "ab"), [0, 2])
        self.assertEqual(all_smallest_cover_starts("aaa", "aa"), [0, 1])
        self.assertEqual(all_smallest_cover_starts("a", "b"), [])
        self.assertEqual(all_smallest_cover_starts("ab", ""), [0, 1, 2])
        self.assertEqual(all_smallest_cover_starts("", ""), [0])

    def test_stream(self):
        call = smallest_cover_span_from_stream
        self.assertEqual(call(iter("xaybzcab"), "abc"), (5, 8))
        self.assertEqual(call(iter("abba"), "ab"), (0, 2))
        self.assertEqual(call(iter("aa"), "aaa"), None)
        self.assertEqual(call(iter(""), "a"), None)

    def test_stream_with_uneven_counts(self):
        # The oldest kept position belongs to the character with one copy.
        call = smallest_cover_span_from_stream
        self.assertEqual(call(iter("baaaab"), "aaab"), (0, 4))
        self.assertEqual(call(iter("bxaaab"), "aaab"), (2, 6))

    def test_stream_empty_target_reads_nothing(self):
        stream = iter("ab")
        self.assertEqual(smallest_cover_span_from_stream(stream, ""), (0, 0))
        self.assertEqual(next(stream), "a")

    def test_stream_rejects_bad_items(self):
        for bad in ("", "ab"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                smallest_cover_span_from_stream(iter(["x", bad]), "a")

    def test_stream_state_does_not_grow_with_the_stream(self):
        n = 100_000
        stream = ("a" if i < n else "b" for i in range(n + 1))
        tracemalloc.start()
        try:
            span = smallest_cover_span_from_stream(stream, "ab")
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(span, (n - 1, n + 1))
        self.assertLess(peak, 500_000)

    def test_in_order(self):
        for s, t, expected in [
            ("xaybzcab", "abc", "aybzc"),
            ("ba", "ab", ""),
            ("a", "aa", ""),
            ("aba", "aa", "aba"),
            ("axbab", "ab", "ab"),
            ("axb-ayb", "ab", "axb"),
            ("abc", "", ""),
            ("", "a", ""),
        ]:
            with self.subTest(s=s, t=t):
                self.assertEqual(smallest_cover_in_order(s, t), expected)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(46)
        for _ in range(4000):
            letters = "abcd"[:rng.randint(1, 4)]
            s = "".join(rng.choice(letters) for _ in range(rng.randint(0, 12)))
            t = "".join(rng.choice(letters) for _ in range(rng.randint(0, 5)))
            with self.subTest(s=s, t=t):
                self.assertEqual(smallest_cover(s, t),
                                 brute_piece(s, t, covers))
                self.assertEqual(smallest_cover_distinct(s, t),
                                 brute_piece(s, t, covers_distinct))
                self.assertEqual(smallest_cover_in_order(s, t),
                                 brute_piece(s, t, covers_in_order))
                found = brute_starts(s, t, covers)
                self.assertEqual(all_smallest_cover_starts(s, t),
                                 found[1] if found else [])
                span = None
                if found:
                    span = (found[1][0], found[1][0] + found[0])
                self.assertEqual(
                    smallest_cover_span_from_stream(iter(s), t), span)


if __name__ == "__main__":
    unittest.main()

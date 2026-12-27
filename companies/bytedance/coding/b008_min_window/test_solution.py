"""Tests for b008. A span is (start, end) with both ends inclusive."""
import random
import unittest
from collections import Counter

from solution import (
    all_min_windows,
    min_window,
    min_window_ascii,
    min_window_span,
    min_windows_each_k,
    min_windows_scaled_k,
)


def brute_spans(s, need):
    """Check every substring against a plain dict of needed counts."""
    if not need:
        return []
    valid = []
    for start in range(len(s)):
        for end in range(start, len(s)):
            piece = s[start : end + 1]
            if all(piece.count(c) >= n for c, n in need.items()):
                valid.append((start, end))
    if not valid:
        return []
    shortest = min(end - start for start, end in valid)
    return [(a, b) for a, b in valid if b - a == shortest]


class Examples(unittest.TestCase):
    """The examples of question.md, in order."""

    def test_1_repeat_needed_and_tie(self):
        self.assertEqual(min_window("bxaacbyab", "aab"), "bxaa")
        self.assertEqual(min_window_span("bxaacbyab", "aab"), (0, 3))
        self.assertEqual(all_min_windows("bxaacbyab", "aab"), [(0, 3), (2, 5)])

    def test_2_not_enough_copies(self):
        self.assertEqual(min_window("aab", "bb"), "")
        self.assertIsNone(min_window_span("aab", "bb"))
        self.assertEqual(all_min_windows("aab", "bb"), [])

    def test_3_mixed_case(self):
        self.assertEqual(min_window("aAbB", "AB"), "AbB")

    def test_4_k_readings_differ(self):
        self.assertEqual(
            min_windows_each_k("abbaab", "aab", 2), [(0, 3), (1, 4), (2, 5)]
        )
        self.assertEqual(min_windows_scaled_k("abbaab", "aab", 2), [])


class BaseEdges(unittest.TestCase):
    solvers = (min_window, min_window_ascii)

    def check(self, s, t, expected):
        for solver in self.solvers:
            with self.subTest(solver=solver.__name__, s=s, t=t):
                self.assertEqual(solver(s, t), expected)

    def test_empty_inputs(self):
        self.check("", "", "")
        self.check("abc", "", "")
        self.check("", "a", "")
        self.assertIsNone(min_window_span("abc", ""))
        self.assertIsNone(min_window_span("", "a"))
        self.assertEqual(all_min_windows("abc", ""), [])
        self.assertEqual(all_min_windows("", "a"), [])

    def test_single_character(self):
        self.check("a", "a", "a")
        self.check("a", "b", "")
        self.assertEqual(min_window_span("a", "a"), (0, 0))

    def test_target_longer_than_source(self):
        self.check("a", "aa", "")

    def test_whole_string_is_the_answer(self):
        self.check("abc", "cba", "abc")
        self.assertEqual(all_min_windows("abc", "cba"), [(0, 2)])

    def test_window_at_each_end(self):
        self.check("abxxaxxb", "ab", "ab")
        self.check("axxbxxab", "ab", "ab")

    def test_tie_returns_leftmost(self):
        self.check("abxba", "ab", "ab")
        self.assertEqual(min_window_span("abxba", "ab"), (0, 1))

    def test_later_shorter_window_wins(self):
        self.check("axxbxab", "ab", "ab")

    def test_extra_copies_do_not_count_as_coverage(self):
        # Many copies of 'a' must not stand in for the missing 'b'.
        self.check("aaaa", "ab", "")
        self.check("aaaab", "ab", "ab")

    def test_overlapping_shrink(self):
        self.check("abab", "aabb", "abab")

    def test_symbols_and_spaces(self):
        self.check("a 1\x00! 1", "1 ", " 1")

    def test_non_ascii_in_hash_version(self):
        self.assertEqual(min_window("xéz日é本", "日é"), "日é")

    def test_long_input_stays_fast(self):
        # A method that rescans each window needs billions of steps here.
        n = 150_000
        s = "a" * n + "b" * n
        self.check(s, "ab", "ab")
        self.assertEqual(all_min_windows(s, "ab"), [(n - 1, n)])


class AllTies(unittest.TestCase):
    def test_equal_text_is_reported_at_each_position(self):
        self.assertEqual(all_min_windows("abab", "ab"), [(0, 1), (1, 2), (2, 3)])
        self.assertEqual(all_min_windows("abxab", "ab"), [(0, 1), (3, 4)])

    def test_every_position_ties(self):
        self.assertEqual(all_min_windows("aaa", "a"), [(0, 0), (1, 1), (2, 2)])
        self.assertEqual(all_min_windows("aaa", "aa"), [(0, 1), (1, 2)])

    def test_shorter_window_clears_older_ties(self):
        self.assertEqual(all_min_windows("axbxaxab", "ab"), [(6, 7)])


class KVariants(unittest.TestCase):
    def test_k_one_each_ignores_repeats_in_target(self):
        self.assertEqual(min_windows_each_k("aab", "aab", 1), [(1, 2)])
        self.assertEqual(min_windows_scaled_k("aab", "aab", 1), [(0, 2)])

    def test_exactly_k_copies_is_enough(self):
        self.assertEqual(min_windows_each_k("aaa", "a", 3), [(0, 2)])
        self.assertEqual(min_windows_each_k("aaa", "a", 4), [])

    def test_scaled_multiplies_counts(self):
        self.assertEqual(min_windows_scaled_k("xaabaabx", "aab", 2), [(1, 6)])

    def test_empty_target(self):
        self.assertEqual(min_windows_each_k("abc", "", 2), [])
        self.assertEqual(min_windows_scaled_k("abc", "", 2), [])

    def test_k_below_one_is_rejected(self):
        for solver in (min_windows_each_k, min_windows_scaled_k):
            for k in (0, -1):
                with self.subTest(solver=solver.__name__, k=k):
                    with self.assertRaises(ValueError):
                        solver("abc", "a", k)


class AsciiArray(unittest.TestCase):
    def test_boundary_codes(self):
        self.assertEqual(min_window_ascii("\x00a\x7f", "\x7f\x00"), "\x00a\x7f")

    def test_non_ascii_is_rejected(self):
        for s, t in (("a\x80", "a"), ("a", "\x80"), ("日", ""), ("", "é")):
            with self.subTest(s=s, t=t):
                with self.assertRaises(ValueError):
                    min_window_ascii(s, t)


class RandomAgainstBruteForce(unittest.TestCase):
    def test_random(self):
        rng = random.Random(8)
        found = 0
        for _ in range(4000):
            letters = rng.choice(("ab", "abA", "abcd"))
            s = "".join(rng.choices(letters, k=rng.randint(0, 11)))
            t = "".join(rng.choices(letters, k=rng.randint(0, 4)))
            k = rng.randint(1, 3)
            need = Counter(t)
            expected = brute_spans(s, need)
            first = expected[0] if expected else None
            text = s[first[0] : first[1] + 1] if first else ""
            found += bool(expected)
            with self.subTest(s=s, t=t, k=k):
                self.assertEqual(all_min_windows(s, t), expected)
                self.assertEqual(min_window_span(s, t), first)
                self.assertEqual(min_window(s, t), text)
                self.assertEqual(min_window_ascii(s, t), text)
                self.assertEqual(
                    min_windows_each_k(s, t, k),
                    brute_spans(s, {c: k for c in need}),
                )
                self.assertEqual(
                    min_windows_scaled_k(s, t, k),
                    brute_spans(s, {c: n * k for c, n in need.items()}),
                )
        # The random inputs must hit both outcomes often.
        self.assertGreater(found, 1000)
        self.assertLess(found, 3500)


class Adversarial(unittest.TestCase):
    """Cases added in the adversarial review."""

    def test_characters_that_only_look_equal(self):
        # One code point for e-acute against "e" plus a combining accent.
        self.assertEqual(min_window("e\u0301", "\u00e9"), "")
        self.assertEqual(min_window("x\u00e9y", "\u00e9"), "\u00e9")
        # A full-width digit one is not the ASCII digit.
        self.assertEqual(min_window("\uff11", "1"), "")
        self.assertEqual(min_window("a\U0001f600b", "b\U0001f600"), "\U0001f600b")

    def test_spare_copies_leave_without_breaking_the_window(self):
        for solver in (min_window, min_window_ascii):
            self.assertEqual(solver("aaaabaaaa", "aab"), "aab")
            self.assertEqual(solver("aaabbbccc", "abbbc"), "abbbc")
        self.assertEqual(all_min_windows("aaaabaaaa", "aab"), [(2, 4), (3, 5), (4, 6)])

    def test_many_ties_on_a_long_input(self):
        n = 100_000
        spans = all_min_windows("ab" * (n // 2), "ba")
        self.assertEqual(spans, [(i, i + 1) for i in range(n - 1)])

    def test_left_edge_moves_at_most_n_times(self):
        # Indexing happens only when the left edge moves, so this counts the inner-loop steps.
        class CountingText(str):
            reads = 0

            def __getitem__(self, index):
                CountingText.reads += 1
                return str.__getitem__(self, index)

        n = 5000
        for text in ("a" * n + "b" * n, "ab" * n, "a" * n + "b" + "a" * n):
            CountingText.reads = 0
            min_window_span(CountingText(text), "ab")
            self.assertLessEqual(CountingText.reads, len(text))

    def test_large_k(self):
        s = "ab" * 500
        self.assertEqual(min_windows_each_k(s, "ab", 500), [(0, 999)])
        self.assertEqual(min_windows_each_k(s, "ab", 501), [])
        self.assertEqual(min_windows_scaled_k(s, "aabb", 250), [(0, 999)])


if __name__ == "__main__":
    unittest.main()

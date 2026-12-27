"""Tests for m081: longest substring with exactly n distinct characters."""
import random
import unittest

from solution import (
    all_longest_starts,
    count_substrings_exactly,
    longest_length_from_stream,
    longest_substring_at_most,
    longest_substring_exactly,
)

TEXT_FUNCTIONS = (
    longest_substring_exactly,
    longest_substring_at_most,
    all_longest_starts,
    count_substrings_exactly,
)


def brute_spans(text, accept):
    """Return every non-empty (start, end) whose distinct count is accepted."""
    size = len(text)
    return [
        (start, end)
        for start in range(size)
        for end in range(start + 1, size + 1)
        if accept(len(set(text[start:end])))
    ]


def brute_longest(text, accept):
    """Return (best length, starts of the longest accepted substrings)."""
    spans = brute_spans(text, accept)
    if not spans:
        return None, []
    best = max(end - start for start, end in spans)
    return best, [start for start, end in spans if end - start == best]


class TestExactly(unittest.TestCase):
    def test_question_examples(self):
        cases = [
            ("eceba", 2, "ece"),
            ("aabbcc", 2, "aabb"),
            ("aabbcc", 3, "aabbcc"),
            ("aabbcc", 4, None),
            ("abaccc", 1, "ccc"),
            ("abc", 0, ""),
            ("", 1, None),
        ]
        for text, n, expected in cases:
            with self.subTest(text=text, n=n):
                self.assertEqual(longest_substring_exactly(text, n), expected)

    def test_empty_text_and_zero(self):
        self.assertEqual(longest_substring_exactly("", 0), "")

    def test_single_character(self):
        self.assertEqual(longest_substring_exactly("x", 1), "x")
        self.assertIsNone(longest_substring_exactly("x", 2))

    def test_no_match_is_none_and_not_a_shorter_answer(self):
        self.assertIsNone(longest_substring_exactly("aaaa", 2))

    def test_n_far_above_length(self):
        self.assertIsNone(longest_substring_exactly("abc", 10**9))

    def test_first_substring_wins_a_tie(self):
        self.assertEqual(longest_substring_exactly("abc", 1), "a")
        self.assertEqual(longest_substring_exactly("xxyyzz", 2), "xxyy")

    def test_best_at_the_end(self):
        self.assertEqual(longest_substring_exactly("abcdddd", 2), "cdddd")

    def test_character_that_returns_after_a_gap(self):
        self.assertEqual(longest_substring_exactly("abacadd", 2), "aba")
        self.assertEqual(longest_substring_exactly("abcbbbaa", 2), "bcbbb")

    def test_case_space_and_non_ascii(self):
        self.assertEqual(longest_substring_exactly("aAaB", 2), "aAa")
        self.assertEqual(longest_substring_exactly("a a b", 2), "a a ")
        self.assertEqual(longest_substring_exactly("\u00e9\u00e9\u4e2d1", 2), "\u00e9\u00e9\u4e2d")


    def test_code_points_that_look_alike_are_distinct(self):
        # U+0663 is a non-ASCII digit three, and "e\u0301" is two code points.
        self.assertEqual(longest_substring_exactly("3\u06633\u066333x", 1), "33")
        self.assertEqual(longest_substring_exactly("e\u0301e\u0301z", 2), "e\u0301e\u0301")
        self.assertEqual(longest_substring_exactly("\x00\x00 \n", 1), "\x00\x00")


class TestAtMost(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(longest_substring_at_most("aabbcc", 4), "aabbcc")
        self.assertEqual(longest_substring_at_most("eceba", 2), "ece")
        self.assertEqual(longest_substring_at_most("aabbcc", 2), "aabb")

    def test_zero_and_empty(self):
        self.assertEqual(longest_substring_at_most("abc", 0), "")
        self.assertEqual(longest_substring_at_most("", 3), "")


class TestAllStarts(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(all_longest_starts("aabbcc", 2), [0, 2])
        self.assertEqual(all_longest_starts("abc", 1), [0, 1, 2])
        self.assertEqual(all_longest_starts("abaccc", 1), [3])

    def test_no_match(self):
        self.assertEqual(all_longest_starts("aab", 3), [])
        self.assertEqual(all_longest_starts("", 1), [])

    def test_zero_lists_every_position(self):
        self.assertEqual(all_longest_starts("abc", 0), [0, 1, 2, 3])
        self.assertEqual(all_longest_starts("", 0), [0])


class TestCount(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_substrings_exactly("abcab", 2), 4)
        self.assertEqual(count_substrings_exactly("aaa", 1), 6)
        self.assertEqual(count_substrings_exactly("aba", 2), 3)

    def test_zero_and_no_match(self):
        self.assertEqual(count_substrings_exactly("abc", 0), 0)
        self.assertEqual(count_substrings_exactly("abc", 4), 0)
        self.assertEqual(count_substrings_exactly("", 1), 0)


class TestStream(unittest.TestCase):
    def test_reads_an_iterator_once(self):
        self.assertEqual(longest_length_from_stream(iter("eceba"), 2), 3)
        self.assertEqual(longest_length_from_stream((c for c in "aabbcc"), 3), 6)

    def test_no_match_and_zero(self):
        self.assertIsNone(longest_length_from_stream(iter("aab"), 3))
        self.assertIsNone(longest_length_from_stream(iter(""), 1))
        self.assertEqual(longest_length_from_stream(iter("abc"), 0), 0)
        self.assertEqual(longest_length_from_stream(iter(""), 0), 0)

    def test_repeat_refreshes_a_character(self):
        self.assertEqual(longest_length_from_stream(iter("abac"), 2), 3)
        self.assertEqual(longest_length_from_stream(iter("abaccaa"), 2), 5)

    def test_drop_skips_past_a_long_run(self):
        # The left edge must jump to just after the last "a", not the first one.
        self.assertEqual(longest_length_from_stream(iter("aaaabcb"), 2), 5)
        self.assertEqual(longest_length_from_stream(iter("baaaacccc"), 2), 8)
        self.assertEqual(longest_length_from_stream(iter("abaaacb"), 2), 5)

    def test_bad_items(self):
        for items in (["a", "bc"], ["a", ""], ["a", 7], [None]):
            with self.subTest(items=items):
                with self.assertRaises(ValueError):
                    longest_length_from_stream(iter(items), 1)


class TestValidation(unittest.TestCase):
    def test_bad_n(self):
        for bad in (-1, -5, True, False, 1.0, "2", None):
            for function in TEXT_FUNCTIONS + (longest_length_from_stream,):
                with self.subTest(function=function.__name__, n=bad):
                    with self.assertRaises(ValueError):
                        function("abc", bad)

    def test_bad_text(self):
        for bad in (None, 12, ["a", "b"], b"ab"):
            for function in TEXT_FUNCTIONS:
                for n in (0, 1):
                    with self.subTest(function=function.__name__, text=bad, n=n):
                        with self.assertRaises(ValueError):
                            function(bad, n)


class TestAgainstBruteForce(unittest.TestCase):
    def test_random_texts(self):
        rng = random.Random(81)
        for _ in range(1500):
            alphabet = "abcdeF 9"[: rng.randint(1, 8)]
            text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 14)))
            n = rng.randint(1, 7)
            with self.subTest(text=text, n=n):
                length, starts = brute_longest(text, lambda d: d == n)
                expected = None if length is None else text[starts[0]:starts[0] + length]
                self.assertEqual(longest_substring_exactly(text, n), expected)
                self.assertEqual(all_longest_starts(text, n), starts)
                self.assertEqual(longest_length_from_stream(iter(text), n), length)
                self.assertEqual(
                    count_substrings_exactly(text, n),
                    len(brute_spans(text, lambda d: d == n)),
                )
                length, starts = brute_longest(text, lambda d: d <= n)
                expected = "" if length is None else text[starts[0]:starts[0] + length]
                self.assertEqual(longest_substring_at_most(text, n), expected)

    def test_exactly_matches_at_most_when_enough_characters_exist(self):
        rng = random.Random(810)
        for _ in range(500):
            text = "".join(rng.choice("abcde") for _ in range(rng.randint(0, 30)))
            for n in range(7):
                with self.subTest(text=text, n=n):
                    exact = longest_substring_exactly(text, n)
                    if len(set(text)) >= n:
                        self.assertEqual(exact, longest_substring_at_most(text, n))
                    else:
                        self.assertIsNone(exact)


class TestLargeInput(unittest.TestCase):
    def test_two_hundred_thousand_characters(self):
        half = 100_000
        text = "ab" * (half // 2) + "cd" * (half // 2)
        self.assertEqual(longest_substring_exactly(text, 2), "ab" * (half // 2))
        self.assertEqual(all_longest_starts(text, 2), [0, half])
        self.assertEqual(longest_substring_at_most(text, 3), text[: half + 1])
        self.assertEqual(longest_length_from_stream(iter(text), 4), 2 * half)
        self.assertEqual(count_substrings_exactly("a" * (2 * half), 1), half * (2 * half + 1))


if __name__ == "__main__":
    unittest.main()

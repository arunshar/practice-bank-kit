"""Tests for a090. Run with: practicebank test a090 --target solution"""

import random
import unittest

from solution import (
    all_splits,
    count_splits,
    fewest_words_split,
    split_into_words,
    split_or_none,
)


def helper(*words):
    """Build an is_word function that also rejects an empty piece loudly."""
    accepted = set(words)

    def is_word(piece):
        if piece == "":
            raise AssertionError("is_word received an empty string")
        return piece in accepted

    return is_word


class CountingHelper:
    """An is_word object that records every call."""

    def __init__(self, rule):
        self.rule = rule
        self.calls = 0

    def __call__(self, piece):
        self.calls += 1
        return self.rule(piece)


def brute_force(text, words):
    """Try all 2^(n-1) sets of cut positions and keep the valid ones."""
    if not text:
        return [[]]
    found = []
    for mask in range(1 << (len(text) - 1)):
        pieces = [text[0]]
        for i in range(1, len(text)):
            if mask >> (i - 1) & 1:
                pieces.append(text[i])
            else:
                pieces[-1] += text[i]
        if all(piece in words for piece in pieces):
            found.append(pieces)
    return sorted(found, key=lambda split: [len(p) for p in split])


class SplitIntoWordsTest(unittest.TestCase):
    def test_package_example(self):
        result = split_into_words(
            "packagearrived", helper("package", "arrived", "pack", "age")
        )
        self.assertIn(result, [["package", "arrived"], ["pack", "age", "arrived"]])

    def test_longest_first_word_is_a_trap(self):
        self.assertEqual(
            split_into_words("abcd", helper("ab", "abc", "cd")), ["ab", "cd"]
        )

    def test_shortest_first_word_is_a_trap(self):
        self.assertEqual(
            split_into_words("abcd", helper("a", "ab", "cd")), ["ab", "cd"]
        )

    def test_repeated_word_example(self):
        result = split_into_words("aaa", helper("a", "aa"))
        self.assertIn(result, [["a", "a", "a"], ["a", "aa"], ["aa", "a"]])

    def test_whole_text_and_single_letter(self):
        self.assertEqual(split_into_words("box", helper("box")), ["box"])
        self.assertEqual(split_into_words("a", helper("a")), ["a"])

    def test_empty_text(self):
        self.assertEqual(split_into_words("", helper("a")), [])

    def test_broken_guarantee_raises(self):
        for text in ("b", "ab", "ba"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                split_into_words(text, helper("a"))

    def test_helper_decides_about_other_characters(self):
        self.assertEqual(
            split_into_words("caféÉté", helper("café", "Été")), ["café", "Été"]
        )

    def test_long_text(self):
        self.assertEqual(split_into_words("a" * 5000, helper("a")), ["a"] * 5000)

    def test_number_of_helper_calls(self):
        # Only the whole text is a word that contains the middle letter.
        half = 60
        text = "a" * half + "c" + "b" * half
        n = len(text)
        counter = CountingHelper(
            lambda p: p == text or set(p) == {"a"} or set(p) == {"b"}
        )
        self.assertEqual(split_into_words(text, counter), [text])
        self.assertLessEqual(counter.calls, n * (n + 1) // 2)


class SplitOrNoneTest(unittest.TestCase):
    def test_no_split(self):
        self.assertIsNone(split_or_none("abcd", helper("ab", "abc", "bcd")))
        self.assertIsNone(split_or_none("a", helper()))

    def test_split_and_empty_text(self):
        self.assertEqual(split_or_none("abcd", helper("ab", "cd")), ["ab", "cd"])
        self.assertEqual(split_or_none("", helper()), [])

    def test_long_text_with_no_split(self):
        self.assertIsNone(split_or_none("a" * 300 + "b", helper("a", "aa", "aaa")))


class MaxWordLengthTest(unittest.TestCase):
    def test_word_of_exactly_the_limit(self):
        words = helper("abc", "de")
        self.assertEqual(split_into_words("abcde", words, max_word_length=3), ["abc", "de"])
        self.assertIsNone(split_or_none("abcde", words, max_word_length=2))

    def test_limit_of_one_and_limit_above_the_text(self):
        self.assertEqual(split_into_words("ab", helper("a", "b", "ab"), max_word_length=1), ["a", "b"])
        self.assertEqual(split_into_words("ab", helper("ab"), max_word_length=99), ["ab"])

    def test_base_function_raises_when_the_limit_blocks_every_split(self):
        with self.assertRaises(ValueError):
            split_into_words("abc", helper("abc"), max_word_length=2)

    def test_bad_limit(self):
        for limit in (0, -1):
            for function in (split_into_words, split_or_none):
                for text in ("", "a"):
                    with self.subTest(limit=limit, text=text):
                        with self.assertRaises(ValueError):
                            function(text, helper("a"), max_word_length=limit)

    def test_limit_saves_calls_on_a_long_text(self):
        counter = CountingHelper(lambda p: p in ("abcde", "a"))
        result = split_into_words("abcde" * 4000, counter, max_word_length=5)
        self.assertEqual(result, ["abcde"] * 4000)
        self.assertLessEqual(counter.calls, 5 * 20000)


class FewestWordsTest(unittest.TestCase):
    def test_prefers_fewer_words(self):
        self.assertEqual(
            fewest_words_split("packagearrived", helper("package", "arrived", "pack", "age")),
            ["package", "arrived"],
        )

    def test_longest_word_is_not_always_used(self):
        # Taking "abcd" first forces three words, but two are enough.
        self.assertEqual(
            fewest_words_split("abcdef", helper("abcd", "e", "f", "abc", "def")),
            ["abc", "def"],
        )

    def test_none_and_empty(self):
        self.assertIsNone(fewest_words_split("ab", helper("a")))
        self.assertIsNone(fewest_words_split("a", helper()))
        self.assertEqual(fewest_words_split("", helper()), [])

    def test_every_letter_is_its_own_word(self):
        self.assertEqual(fewest_words_split("abc", helper("a", "b", "c")), ["a", "b", "c"])


class CountAndListTest(unittest.TestCase):
    def test_small_text(self):
        words = helper("a", "aa")
        self.assertEqual(count_splits("aaa", words), 3)
        self.assertEqual(all_splits("aaa", words), [["a", "a", "a"], ["a", "aa"], ["aa", "a"]])

    def test_empty_and_impossible_text(self):
        self.assertEqual(count_splits("", helper()), 1)
        self.assertEqual(all_splits("", helper()), [[]])
        self.assertEqual(count_splits("ab", helper("a")), 0)
        self.assertEqual(all_splits("ab", helper("a")), [])

    def test_count_when_listing_is_out_of_reach(self):
        # Every set of cuts is valid, so there are 2^(n-1) of them.
        self.assertEqual(count_splits("a" * 200, lambda p: True), 2**199)

    def test_dead_ends_do_not_slow_the_listing(self):
        self.assertEqual(all_splits("a" * 200 + "b", helper("a", "aa")), [])

    def test_listing_a_deep_split(self):
        self.assertEqual(all_splits("ab" * 750, helper("a", "b")), [["a", "b"] * 750])


class RandomizedTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(90)
        solvable = 0
        for _ in range(1500):
            text = "".join(rng.choice("ab") for _ in range(rng.randint(0, 9)))
            words = {
                "".join(rng.choice("ab") for _ in range(rng.randint(1, 4)))
                for _ in range(rng.randint(0, 6))
            }
            limit = rng.randint(1, 5)
            is_word = helper(*words)
            expected = brute_force(text, words)
            limited = [s for s in expected if all(len(p) <= limit for p in s)]
            with self.subTest(text=text, words=sorted(words), limit=limit):
                self.assertEqual(all_splits(text, is_word), expected)
                self.assertEqual(count_splits(text, is_word), len(expected))
                got_limited = split_or_none(text, is_word, max_word_length=limit)
                if limited:
                    self.assertIn(got_limited, limited)
                else:
                    self.assertIsNone(got_limited)
                if expected:
                    solvable += 1
                    self.assertIn(split_into_words(text, is_word), expected)
                    self.assertIn(split_or_none(text, is_word), expected)
                    fewest = fewest_words_split(text, is_word)
                    self.assertIn(fewest, expected)
                    self.assertEqual(len(fewest), min(map(len, expected)))
                else:
                    self.assertIsNone(split_or_none(text, is_word))
                    self.assertIsNone(fewest_words_split(text, is_word))
                    with self.assertRaises(ValueError):
                        split_into_words(text, is_word)
        self.assertGreater(solvable, 200)


class AdversarialTest(unittest.TestCase):
    def test_exact_call_counts_quoted_in_the_solution(self):
        for m, calls in ((10, 21), (20, 41), (25, 51)):
            text = "a" * m + "b"
            counter = CountingHelper(lambda p, t=text: p in ("a", "aa", t))
            with self.subTest(m=m):
                self.assertEqual(split_into_words(text, counter), [text])
                self.assertEqual(counter.calls, calls)

    def test_helper_is_not_called_after_an_unsolved_prefix(self):
        # Nothing but the whole text is a word, so only prefixes may be tried.
        for function in (split_or_none, fewest_words_split, count_splits):
            asked = []
            function("abcdef", lambda p: asked.append(p) or p == "abcdef")
            with self.subTest(function=function.__name__):
                self.assertEqual(asked, ["abcdef"[:i] for i in range(1, 7)])

    def test_helper_may_return_any_true_or_false_value(self):
        def is_word(piece):
            return 1 if piece in ("ab", "cd") else None

        self.assertEqual(split_into_words("abcd", is_word), ["ab", "cd"])
        self.assertEqual(fewest_words_split("abcd", is_word), ["ab", "cd"])
        self.assertEqual(count_splits("abcd", is_word), 1)
        self.assertEqual(all_splits("abcd", is_word), [["ab", "cd"]])

    def test_fewest_words_skips_starts_that_only_tie(self):
        # "a" + "ab" already gives two words, so "aa" + "b" is never tried.
        counter = CountingHelper(lambda p: p in ("a", "aa", "ab", "b"))
        self.assertEqual(fewest_words_split("aab", counter), ["a", "ab"])
        self.assertEqual(counter.calls, 4)

    def test_only_the_last_letter_fails(self):
        text = "a" * 200 + "b"
        words = helper("a", "aa", "aaa")
        self.assertIsNone(fewest_words_split(text, words))
        self.assertEqual(count_splits(text, words), 0)
        with self.assertRaises(ValueError):
            split_into_words(text, words)


if __name__ == "__main__":
    unittest.main()

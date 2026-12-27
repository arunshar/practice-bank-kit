"""Tests for h046. The brute force below shares no code with the solution."""

import random
import unittest

from solution import (
    WordCollection,
    shortest_rare_substrings,
    shortest_uncommon_between,
    shortest_uncommon_substrings,
    shortest_uncommon_substrings_long,
)

BOTH = (shortest_uncommon_substrings, shortest_uncommon_substrings_long)


def brute_force(words, max_others=0):
    """Check every substring against every other word with the `in` operator."""
    result = []
    for i, word in enumerate(words):
        found = ""
        for length in range(1, len(word) + 1):
            options = []
            for start in range(len(word) - length + 1):
                text = word[start:start + length]
                others = sum(text in w for j, w in enumerate(words) if j != i)
                if others <= max_others:
                    options.append(text)
            if options:
                found = sorted(options)[0]
                break
        result.append(found)
    return result


def random_words(rng, alphabet, most_words, most_letters):
    return [
        "".join(rng.choice(alphabet) for _ in range(rng.randint(0, most_letters)))
        for _ in range(rng.randint(0, most_words))
    ]


class BaseProblem(unittest.TestCase):
    def check(self, words, expected):
        for function in BOTH:
            with self.subTest(function=function.__name__, words=words):
                self.assertEqual(function(words), expected)

    def test_standard_examples(self):
        self.check(["cab", "ad", "bad", "c"], ["ab", "", "ba", ""])
        self.check(["abc", "bcd", "abcd"], ["", "", "abcd"])

    def test_repeat_inside_own_word_is_allowed(self):
        self.check(["abab", "ba"], ["ab", ""])
        self.check(["aa", "b"], ["a", "b"])

    def test_tie_takes_smallest_not_first(self):
        self.check(["xzxa", "x"], ["a", ""])

    def test_short_beats_lexicographically_small(self):
        self.check(["aabz", "aab"], ["z", ""])

    def test_equal_words_block_each_other(self):
        self.check(["ab", "ab"], ["", ""])
        self.check(["ab", "ab", "abc"], ["", "", "c"])

    def test_no_words_one_word_and_empty_words(self):
        self.check([], [])
        self.check(["ba"], ["a"])
        self.check([""], [""])
        self.check(["", "a", ""], ["", "a", ""])

    def test_match_does_not_cross_word_borders(self):
        self.check(["a", "b", "ab"], ["", "", "ab"])

    def test_whole_word_can_be_the_answer(self):
        self.check(["aaa", "aa"], ["aaa", ""])

    def test_case_spaces_and_other_alphabets(self):
        self.check(["Aa", "a"], ["A", ""])
        self.check(["a b", "ab"], [" ", "ab"])
        self.check(["\u00e9\U0001f600", "\u00e9"], ["\U0001f600", ""])
        self.check(["\x00\x01", "\x01"], ["\x00", ""])

    def test_tuple_input_and_input_unchanged(self):
        self.check(("ab", "b"), ["a", ""])
        words = ["cab", "ad"]
        for function in BOTH:
            function(words)
        self.assertEqual(words, ["cab", "ad"])

    def test_bad_input(self):
        for function in BOTH:
            for bad in ("abc", None, 5, ["a", None], ["a", 3], [b"a"]):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(46)
        for _ in range(1500):
            alphabet = rng.choice(["a", "ab", "abc", "zyxab"])
            words = random_words(rng, alphabet, 6, 8)
            self.check(words, brute_force(words))

    def test_best_substring_is_the_last_letter(self):
        self.check(["aab", "aa"], ["b", ""])
        self.check(["ba", "b", "bb"], ["a", "", "bb"])

    def test_shared_length_carries_over_equal_words(self):
        # Two copies of one word sit next to each other in any sorted order,
        # and the nearest different word is further away.
        self.check(["abca", "abca", "abcb"], ["", "", "cb"])
        self.check(["aaab", "aab", "aaab"], ["", "", ""])

    def test_digits_that_are_not_ascii(self):
        self.check(["1\u0661", "1"], ["\u0661", ""])

    def test_standard_limits(self):
        rng = random.Random(3076)
        words = ["".join(rng.choice("ab") for _ in range(20)) for _ in range(100)]
        self.check(words, brute_force(words))


class LongWords(unittest.TestCase):
    def test_one_repeated_letter(self):
        words = ["a" * 5000, "a" * 4999]
        self.assertEqual(
            shortest_uncommon_substrings_long(words), ["a" * 5000, ""]
        )

    def test_one_changed_letter(self):
        words = ["ab" * 4000 + "c" + "ab" * 4000, "ab" * 8000]
        # Each side of "c" holds 8000 letters and starts with "a". So the longest
        # run in it that starts with "b" has 7999 letters.
        self.assertEqual(
            shortest_uncommon_substrings_long(words), ["c", "ba" * 4000]
        )


class RareSubstrings(unittest.TestCase):
    def test_examples(self):
        words = ["cab", "ad", "bad", "c"]
        self.assertEqual(shortest_rare_substrings(words, 0), ["ab", "", "ba", ""])
        self.assertEqual(shortest_rare_substrings(words, 1), ["b", "d", "b", "c"])
        self.assertEqual(shortest_rare_substrings(words, 3), ["a", "a", "a", "c"])

    def test_repeats_in_one_word_count_once(self):
        self.assertEqual(shortest_rare_substrings(["aaa", "b"], 0), ["a", "b"])

    def test_limit_above_word_count(self):
        self.assertEqual(shortest_rare_substrings(["ba", ""], 99), ["a", ""])

    def test_bad_limit(self):
        for bad in (-1, True, 1.0, "1", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                shortest_rare_substrings(["a"], bad)
        with self.assertRaises(ValueError):
            shortest_rare_substrings("ab", 0)

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(500):
            words = random_words(rng, "abc", 6, 7)
            limit = rng.randint(0, 4)
            with self.subTest(words=words, limit=limit):
                self.assertEqual(
                    shortest_rare_substrings(words, limit), brute_force(words, limit)
                )


class BetweenTwo(unittest.TestCase):
    def test_examples(self):
        cases = [
            ("abc", "abd", "c"),
            ("abd", "abc", "c"),
            ("ab", "abc", "c"),
            ("ab", "ba", "ab"),
            ("aa", "aaa", "aaa"),
            ("ab", "ab", ""),
            ("", "", ""),
            ("", "b", "b"),
        ]
        for first, second, expected in cases:
            with self.subTest(first=first, second=second):
                self.assertEqual(shortest_uncommon_between(first, second), expected)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            shortest_uncommon_between("a", None)


class Collection(unittest.TestCase):
    def test_add_and_remove(self):
        box = WordCollection()
        self.assertEqual([box.add("cab"), box.add("ad"), box.add("bad")], [0, 1, 2])
        self.assertEqual(box.shortest_uncommon(0), "c")
        self.assertEqual(box.shortest_uncommon(1), "")
        self.assertEqual(box.add("c"), 3)
        self.assertEqual(box.shortest_uncommon(0), "ab")
        box.remove(2)
        self.assertEqual(box.shortest_uncommon(1), "d")
        self.assertEqual(box.shortest_uncommon(0), "b")
        self.assertEqual(box.add("x"), 4)

    def test_equal_words_are_separate(self):
        box = WordCollection()
        first, second = box.add("aa"), box.add("aa")
        self.assertEqual(box.shortest_uncommon(first), "")
        box.remove(second)
        self.assertEqual(box.shortest_uncommon(first), "a")

    def test_bad_ids_and_words(self):
        box = WordCollection()
        box.add("a")
        box.add("b")
        box.remove(0)
        for bad in (0, 2, -1, True, 1.0, "1", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    box.shortest_uncommon(bad)
                with self.assertRaises(ValueError):
                    box.remove(bad)
        with self.assertRaises(ValueError):
            box.add(None)
        self.assertEqual(box.shortest_uncommon(1), "b")

    def test_random_changes_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(60):
            box, model = WordCollection(), {}
            for _ in range(15):
                if model and rng.random() < 0.4:
                    gone = rng.choice(sorted(model))
                    box.remove(gone)
                    del model[gone]
                else:
                    word = "".join(rng.choice("ab") for _ in range(rng.randint(0, 6)))
                    model[box.add(word)] = word
                expected = brute_force(list(model.values()))
                actual = [box.shortest_uncommon(key) for key in model]
                self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()

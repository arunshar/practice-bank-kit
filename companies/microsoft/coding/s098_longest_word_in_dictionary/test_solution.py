"""Tests for s098. They import only from the module solution."""

import random
import unittest
from itertools import combinations

from solution import (
    BuildableWordTracker,
    longest_buildable_word,
    longest_word_by_deleting,
)


def pick(candidates):
    """Return the longest candidate, then the smallest, or an empty string."""
    if not candidates:
        return ""
    longest = max(len(word) for word in candidates)
    return sorted(word for word in candidates if len(word) == longest)[0]


def brute_buildable(words):
    """Check every prefix of every word with a plain list scan."""
    good = []
    for word in words:
        if word and all(word[:i] in words for i in range(1, len(word) + 1)):
            good.append(word)
    return pick(good)


def brute_deleting(source, words):
    """List every string that deletions can leave, then pick from words."""
    left = set()
    for size in range(len(source) + 1):
        for kept in combinations(source, size):
            left.add("".join(kept))
    return pick([word for word in words if word in left])


def tracked(words):
    """Add all words to a new tracker and return its answer."""
    tracker = BuildableWordTracker()
    for word in words:
        tracker.add(word)
    return tracker.best()


EXAMPLES = [
    (["s", "st", "sta", "star", "stars"], "stars"),
    (["b", "be", "bed", "bee", "beds", "bees", "cable"], "beds"),
    (["t", "to", "tone", "i", "in"], "in"),
    (["ab", "abc"], ""),
    ([], ""),
]


class BuildableWordTest(unittest.TestCase):
    def test_examples(self):
        for words, expected in EXAMPLES:
            with self.subTest(words=words):
                self.assertEqual(longest_buildable_word(words), expected)

    def test_single_character_words(self):
        self.assertEqual(longest_buildable_word(["q"]), "q")
        self.assertEqual(longest_buildable_word(["z", "c", "m"]), "c")

    def test_order_and_duplicates_do_not_matter(self):
        words = ["abc", "ab", "a", "abc", "a"]
        self.assertEqual(longest_buildable_word(words), "abc")
        self.assertEqual(longest_buildable_word(words[::-1]), "abc")

    def test_gap_in_the_middle_blocks_longer_words(self):
        words = ["a", "ab", "abcd", "abcde", "x"]
        self.assertEqual(longest_buildable_word(words), "ab")

    def test_missing_first_step_blocks_a_long_run(self):
        self.assertEqual(longest_buildable_word(["ab", "abc", "abcd", "z"]), "z")

    def test_length_beats_string_order(self):
        self.assertEqual(longest_buildable_word(["a", "z", "zz"]), "zz")

    def test_characters_join_only_at_the_right_end(self):
        self.assertEqual(longest_buildable_word(["a", "ba", "cba"]), "a")

    def test_empty_strings_change_nothing(self):
        self.assertEqual(longest_buildable_word([""]), "")
        self.assertEqual(longest_buildable_word(["", "ab"]), "")
        self.assertEqual(longest_buildable_word(["", "a"]), "a")

    def test_case_and_other_characters(self):
        self.assertEqual(longest_buildable_word(["a", "B"]), "B")
        self.assertEqual(longest_buildable_word(["A", "ab"]), "A")
        self.assertEqual(longest_buildable_word(["é", "é-", "é-9"]), "é-9")

    def test_input_is_not_changed(self):
        words = ["ab", "a", "a"]
        longest_buildable_word(words)
        self.assertEqual(words, ["ab", "a", "a"])

    def test_bad_input(self):
        for bad in ("abc", "", ["a", 1], [None], [b"a"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_buildable_word(bad)

    def test_long_chain_and_many_words(self):
        chain = ["a" * size for size in range(1500, 0, -1)]
        self.assertEqual(longest_buildable_word(chain), "a" * 1500)
        many = [str(number) for number in range(200000)]
        # Every prefix of a number is a number, so all of them are buildable.
        self.assertEqual(longest_buildable_word(many), "100000")

    def test_random_against_brute_force(self):
        rng = random.Random(98)
        for _ in range(3000):
            words = [
                "".join(rng.choice("ab") for _ in range(rng.randint(0, 5)))
                for _ in range(rng.randint(0, 22))
            ]
            expected = brute_buildable(words)
            self.assertEqual(longest_buildable_word(words), expected, words)


class DeletingTest(unittest.TestCase):
    def test_example(self):
        words = ["plan", "plane", "plant", "planets"]
        self.assertEqual(longest_word_by_deleting("xplaneyt", words), "plane")

    def test_edges(self):
        self.assertEqual(longest_word_by_deleting("", ["a"]), "")
        self.assertEqual(longest_word_by_deleting("abc", []), "")
        self.assertEqual(longest_word_by_deleting("abc", ["", "d"]), "")
        self.assertEqual(longest_word_by_deleting("abc", ["abc", "ab"]), "abc")
        self.assertEqual(longest_word_by_deleting("abc", ["abcc", "cb"]), "")

    def test_repeated_characters_need_repeated_matches(self):
        self.assertEqual(longest_word_by_deleting("abca", ["aaa", "aa"]), "aa")

    def test_tie_goes_to_the_smaller_word(self):
        for words in (["c", "b", "a"], ["a", "b", "c"]):
            self.assertEqual(longest_word_by_deleting("cba", words), "a")

    def test_bad_input(self):
        for source, words in ((None, ["a"]), ("a", "a"), ("a", [1])):
            with self.subTest(source=source), self.assertRaises(ValueError):
                longest_word_by_deleting(source, words)

    def test_random_against_brute_force(self):
        rng = random.Random(981)
        for _ in range(800):
            source = "".join(rng.choice("abc") for _ in range(rng.randint(0, 8)))
            words = [
                "".join(rng.choice("abc") for _ in range(rng.randint(0, 6)))
                for _ in range(rng.randint(0, 8))
            ]
            expected = brute_deleting(source, words)
            self.assertEqual(
                longest_word_by_deleting(source, words), expected, (source, words)
            )


class TrackerTest(unittest.TestCase):
    def test_examples(self):
        for words, expected in EXAMPLES:
            with self.subTest(words=words):
                self.assertEqual(tracked(words), expected)

    def test_late_word_completes_waiting_words(self):
        tracker = BuildableWordTracker()
        self.assertEqual(tracker.best(), "")
        for word in ("abc", "ab", "abd"):
            tracker.add(word)
            self.assertEqual(tracker.best(), "")
        tracker.add("a")
        self.assertEqual(tracker.best(), "abc")

    def test_long_chain_in_reverse(self):
        chain = ["a" * size for size in range(1500, 0, -1)]
        self.assertEqual(tracked(chain), "a" * 1500)

    def test_empty_and_bad_words(self):
        tracker = BuildableWordTracker()
        tracker.add("")
        self.assertEqual(tracker.best(), "")
        with self.assertRaises(ValueError):
            tracker.add(3)

    def test_random_after_every_add(self):
        rng = random.Random(982)
        for _ in range(400):
            tracker = BuildableWordTracker()
            words = []
            for _ in range(rng.randint(1, 20)):
                size = rng.randint(0, 5)
                word = "".join(rng.choice("ab") for _ in range(size))
                words.append(word)
                tracker.add(word)
                self.assertEqual(tracker.best(), brute_buildable(words), words)


class AdversarialTest(unittest.TestCase):
    def test_a_combining_mark_is_its_own_character(self):
        # The second word shows one letter on screen but holds two code points.
        for solve in (longest_buildable_word, tracked):
            self.assertEqual(solve(["e", "e\u0301"]), "e\u0301")
            self.assertEqual(solve(["e\u0301"]), "")
            self.assertEqual(solve(["1", "1\u0662"]), "1\u0662")

    def test_longest_chain_ends_where_a_longer_word_has_a_gap(self):
        words = ["b", "ba", "a", "ab", "abc", "bacd", "abcde"]
        for solve in (longest_buildable_word, tracked):
            self.assertEqual(solve(words), "abc")

    def test_tracker_replaces_the_best_word_when_a_tie_arrives_later(self):
        tracker = BuildableWordTracker()
        for word, expected in (("b", "b"), ("bz", "bz"), ("ba", "ba"), ("bb", "ba"),
                               ("ab", "ba"), ("a", "ab"), ("a", "ab")):
            tracker.add(word)
            self.assertEqual(tracker.best(), expected)


if __name__ == "__main__":
    unittest.main()

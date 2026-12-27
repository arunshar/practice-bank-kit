"""Tests for l009. Run with: practicebank test l009 --target solution"""

import itertools
import random
import time
import unittest

from solution import (
    SkewedWordDistance,
    WordDistance,
    shortest_distance_allow_same,
    shortest_distance_once,
)

SOURCE_WORDS = ["practice", "makes", "perfect", "coding", "makes"]


def brute_force(words, word1, word2):
    """Try every pair of different positions. Return None if there is none."""
    gaps = [
        abs(i - j)
        for i, left in enumerate(words)
        for j, right in enumerate(words)
        if i != j and left == word1 and right == word2
    ]
    return min(gaps) if gaps else None


def ask_class(cls):
    return lambda words, word1, word2: cls(words).shortest(word1, word2)


# Every interface that answers a query about two different words.
DIFFERENT_WORD_SOLVERS = {
    "WordDistance": ask_class(WordDistance),
    "SkewedWordDistance": ask_class(SkewedWordDistance),
    "once": shortest_distance_once,
    "allow_same": shortest_distance_allow_same,
}


class DifferentWordsTest(unittest.TestCase):
    def check(self, words, word1, word2, expected):
        for name, solve in DIFFERENT_WORD_SOLVERS.items():
            with self.subTest(solver=name, order="given"):
                self.assertEqual(solve(words, word1, word2), expected)
            with self.subTest(solver=name, order="swapped"):
                self.assertEqual(solve(words, word2, word1), expected)

    def test_source_example_coding_practice(self):
        self.check(SOURCE_WORDS, "coding", "practice", 3)

    def test_source_example_makes_coding(self):
        self.check(SOURCE_WORDS, "makes", "coding", 1)

    def test_best_pair_uses_a_later_copy(self):
        self.check(["a", "x", "x", "b", "x", "a"], "a", "b", 2)

    def test_two_words(self):
        self.check(["a", "b"], "a", "b", 1)

    def test_largest_possible_distance(self):
        self.check(["a", "x", "x", "x", "b"], "a", "b", 4)

    def test_best_pair_at_the_very_end(self):
        self.check(["a", "x", "x", "b", "x", "x", "a", "b"], "a", "b", 1)

    def test_all_copies_of_one_word_come_first(self):
        self.check(["a", "a", "a", "x", "b", "b"], "a", "b", 2)

    def test_rare_word_before_between_and_after_a_common_word(self):
        self.check(["r", "x", "x"] + ["c"] * 40, "r", "c", 3)
        self.check(["c"] * 40 + ["x", "x", "r"], "r", "c", 3)
        self.check(["c"] * 40 + ["x", "r", "x", "x"] + ["c"] * 40, "r", "c", 2)
        self.check(["c"] * 40 + ["x", "x", "r", "x"] + ["c"] * 40, "r", "c", 2)

    def test_match_is_exact(self):
        self.check(["Go", "go", "x", " go", ""], "Go", " go", 3)
        self.check(["Go", "go", "x", " go", ""], "go", "", 3)

    def test_randomized_against_brute_force(self):
        rng = random.Random(9)
        for _ in range(600):
            letters = "abcde"[: rng.randint(2, 5)]
            weights = [rng.choice([1, 1, 5, 40]) for _ in letters]
            words = rng.choices(letters, weights, k=rng.randint(2, 45))
            indexed = WordDistance(words)
            skewed = SkewedWordDistance(words)
            present = sorted(set(words))
            for word1 in present:
                for word2 in present:
                    if word1 == word2:
                        continue
                    expected = brute_force(words, word1, word2)
                    self.assertEqual(indexed.shortest(word1, word2), expected)
                    self.assertEqual(skewed.shortest(word1, word2), expected)
                    self.assertEqual(
                        shortest_distance_once(words, word1, word2), expected
                    )
                    self.assertEqual(
                        shortest_distance_allow_same(words, word1, word2), expected
                    )


class AllowSameTest(unittest.TestCase):
    def test_equal_words(self):
        self.assertEqual(shortest_distance_allow_same(SOURCE_WORDS, "makes", "makes"), 3)
        self.assertEqual(shortest_distance_allow_same(["a", "a"], "a", "a"), 1)
        words = ["a", "x", "x", "a", "x", "a"]
        self.assertEqual(shortest_distance_allow_same(words, "a", "a"), 2)

    def test_one_copy_is_not_enough(self):
        with self.assertRaises(ValueError):
            shortest_distance_allow_same(["a", "b"], "a", "a")

    def test_randomized_equal_words(self):
        rng = random.Random(245)
        for _ in range(500):
            words = [rng.choice("abcdef") for _ in range(rng.randint(1, 20))]
            word = rng.choice(words)
            expected = brute_force(words, word, word)
            if expected is None:
                with self.assertRaises(ValueError):
                    shortest_distance_allow_same(words, word, word)
            else:
                self.assertEqual(
                    shortest_distance_allow_same(words, word, word), expected
                )


class ValidationTest(unittest.TestCase):
    def test_missing_word(self):
        for name, solve in DIFFERENT_WORD_SOLVERS.items():
            for pair in (("a", "zzz"), ("zzz", "a"), ("yyy", "zzz")):
                with self.subTest(solver=name, pair=pair):
                    with self.assertRaises(ValueError):
                        solve(["a", "b"], *pair)

    def test_failed_query_leaves_the_object_unchanged(self):
        for cls in (WordDistance, SkewedWordDistance):
            with self.subTest(cls=cls.__name__):
                finder = cls(["a", "b"])
                for _ in range(2):
                    with self.assertRaises(ValueError):
                        finder.shortest("a", "zzz")
                self.assertEqual(finder.shortest("a", "b"), 1)

    def test_equal_words_are_rejected(self):
        for name in ("WordDistance", "SkewedWordDistance", "once"):
            with self.subTest(solver=name):
                with self.assertRaises(ValueError):
                    DIFFERENT_WORD_SOLVERS[name](["a", "b", "a"], "a", "a")

    def test_bad_word_lists(self):
        for name, solve in DIFFERENT_WORD_SOLVERS.items():
            for words in ([], "ab", ["a", "b", 3], ["a", None, "b"]):
                with self.subTest(solver=name, words=words):
                    with self.assertRaises(ValueError):
                        solve(words, "a", "b")

    def test_constructor_rejects_an_empty_list(self):
        for cls in (WordDistance, SkewedWordDistance):
            with self.subTest(cls=cls.__name__):
                with self.assertRaises(ValueError):
                    cls([])


class BehaviorTest(unittest.TestCase):
    def test_later_edits_to_the_list_do_not_matter(self):
        for cls in (WordDistance, SkewedWordDistance):
            with self.subTest(cls=cls.__name__):
                words = ["a", "x", "x", "b"]
                finder = cls(words)
                words[1] = "b"
                words.append("a")
                self.assertEqual(finder.shortest("a", "b"), 3)

    def test_single_query_reads_a_one_time_stream(self):
        self.assertEqual(
            shortest_distance_once((w for w in SOURCE_WORDS), "coding", "practice"), 3
        )

    def test_many_queries_on_a_long_list(self):
        # 100,000 entries, 1,000 distinct words, each present 100 times.
        words = [f"w{i % 1000}" for i in range(100_000)]
        finder = WordDistance(words)
        started = time.perf_counter()
        for step in range(5_000):
            gap = step % 999 + 1
            self.assertEqual(finder.shortest("w0", f"w{gap}"), min(gap, 1000 - gap))
            self.assertLess(time.perf_counter() - started, 5, "queries are too slow")


class SkewedInputTest(unittest.TestCase):
    def run_queries(self, words, queries):
        """Ask every (word1, word2, expected) query within a generous time limit."""
        finder = SkewedWordDistance(words)
        started = time.perf_counter()
        for word1, word2, expected in queries:
            self.assertEqual(finder.shortest(word1, word2), expected)
            self.assertLess(time.perf_counter() - started, 4, "queries are too slow")

    def test_one_common_word_against_many_rare_words(self):
        # 50,000 copies of "c", followed by 50,000 words that appear once.
        words = ["c"] * 50_000 + [f"r{i}" for i in range(50_000)]
        self.run_queries(words, ((f"r{i}", "c", i + 1) for i in range(50_000)))

    def test_same_common_pair_asked_again_in_both_orders(self):
        words = ["a", "x", "b", "x", "x"] * 20_000
        queries = (("a", "b", 2) if i % 2 else ("b", "a", 2) for i in range(100_000))
        self.run_queries(words, queries)


class AdversarialTest(unittest.TestCase):
    def test_query_words_that_are_not_strings(self):
        for name, solve in DIFFERENT_WORD_SOLVERS.items():
            for pair in ((3, "a"), ("a", None), (None, 3)):
                with self.subTest(solver=name, pair=pair):
                    with self.assertRaises(ValueError):
                        solve(["a", "b"], *pair)

    def test_unicode_words_that_look_alike(self):
        # Composed and decomposed accents differ, and so do the two digits.
        words = ["caf\u00e9", "x", "cafe\u0301", "1", "x", "x", "\uff11"]
        for name, solve in DIFFERENT_WORD_SOLVERS.items():
            with self.subTest(solver=name):
                self.assertEqual(solve(words, "caf\u00e9", "cafe\u0301"), 2)
                self.assertEqual(solve(words, "\uff11", "1"), 3)

    def test_every_short_list(self):
        for size in range(2, 8):
            for words in itertools.product("abx", repeat=size):
                if "a" in words and "b" in words:
                    expected = brute_force(words, "a", "b")
                    for name, solve in DIFFERENT_WORD_SOLVERS.items():
                        self.assertEqual(solve(words, "a", "b"), expected, (name, words))


if __name__ == "__main__":
    unittest.main()

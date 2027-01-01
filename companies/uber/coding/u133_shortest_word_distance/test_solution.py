import random
import unittest

from solution import WordDistance, shortest_distance, shortest_distance_any

DOC = ["practice", "makes", "perfect", "coding", "makes"]


def brute(words, word1, word2):
    """Try every pair of different positions. Return -1 when none is valid."""
    gaps = [
        abs(i - j)
        for i, a in enumerate(words)
        for j, b in enumerate(words)
        if i != j and a == word1 and b == word2
    ]
    return min(gaps, default=-1)


def class_answer(words, word1, word2):
    return WordDistance(words).shortest(word1, word2)


STRICT = (shortest_distance, class_answer)
ALL = STRICT + (shortest_distance_any,)


class DistanceTests(unittest.TestCase):
    def check(self, words, word1, word2, expected):
        for function in ALL:
            with self.subTest(function=function.__name__, words=words[:10]):
                self.assertEqual(function(words, word1, word2), expected)
                self.assertEqual(function(words, word2, word1), expected)

    def test_source_examples(self):
        self.check(DOC, "coding", "practice", 3)
        self.check(DOC, "makes", "coding", 1)

    def test_own_examples(self):
        self.check(["a", "b"], "b", "a", 1)
        self.check(["a", "x", "x", "b", "b", "b", "x", "a"], "a", "b", 2)

    def test_neighbors(self):
        self.check(["x", "a", "b", "x"], "a", "b", 1)
        self.check(["x", "b", "a", "x"], "a", "b", 1)

    def test_one_word_many_times_between_two_of_the_other(self):
        self.check(["a", "x", "x", "x"] + ["b"] * 5 + ["x", "a"], "a", "b", 2)
        self.check(["a", "x"] + ["b"] * 5 + ["x", "x", "x", "a"], "a", "b", 2)

    def test_repeats_before_the_other_word_appears(self):
        self.check(["a", "a", "a", "x", "b"], "a", "b", 2)
        self.check(["b", "x", "a", "a", "a"], "a", "b", 2)

    def test_only_the_last_pair_is_close(self):
        self.check(["a", "x", "x", "b", "x", "x", "a", "b"], "a", "b", 1)

    def test_words_that_contain_each_other(self):
        words = ["aa", "a", "x", "aaa", "ab", "x", "x", "aa"]
        self.check(words, "a", "aa", 1)
        self.check(words, "aaa", "aa", 3)
        self.check(words, "ab", "a", 3)

    def test_best_pair_sits_between_two_uneven_groups(self):
        # Word a is at 0, 9 and 10, and word b is at 4, 12, 13 and 14.
        words = ["x"] * 15
        for i in (0, 9, 10):
            words[i] = "a"
        for i in (4, 12, 13, 14):
            words[i] = "b"
        self.check(words, "a", "b", 2)
        self.check(words[::-1], "a", "b", 2)

    def test_case_matters(self):
        self.check(["Makes", "x", "makes"], "Makes", "makes", 2)

    def test_both_ends_of_the_largest_list(self):
        words = ["a"] + ["x"] * 29_998 + ["b"]
        self.check(words, "a", "b", 29_999)

    def test_random_against_all_pairs(self):
        rng = random.Random(133)
        for _ in range(1500):
            words = [rng.choice("aabbcx") for _ in range(rng.randint(2, 14))]
            index = WordDistance(words)
            for word1, word2 in (("a", "b"), ("c", "a"), ("b", "c")):
                expected = brute(words, word1, word2)
                with self.subTest(words=words, word1=word1, word2=word2):
                    self.assertEqual(
                        shortest_distance_any(words, word1, word2), expected
                    )
                    if expected < 0:
                        with self.assertRaises(ValueError):
                            shortest_distance(words, word1, word2)
                        with self.assertRaises(ValueError):
                            index.shortest(word1, word2)
                    else:
                        self.assertEqual(
                            shortest_distance(words, word1, word2), expected
                        )
                        self.assertEqual(index.shortest(word1, word2), expected)


class InvalidInputTests(unittest.TestCase):
    def test_equal_or_missing_words(self):
        cases = [
            (DOC, "makes", "makes"),
            (DOC, "makes", "zebra"),
            (DOC, "zebra", "makes"),
            (DOC, "zebra", "yak"),
            ([], "a", "b"),
            (["a"], "a", "b"),
        ]
        for function in STRICT:
            for words, word1, word2 in cases:
                with self.subTest(function=function.__name__, pair=(word1, word2)):
                    with self.assertRaises(ValueError):
                        function(words, word1, word2)


class ClassTests(unittest.TestCase):
    def test_appended_words_count(self):
        index = WordDistance(["a", "x", "x", "b"])
        self.assertEqual(index.shortest("a", "b"), 3)
        index.add("a")
        self.assertEqual(index.shortest("a", "b"), 1)
        index.add("new")
        self.assertEqual(index.shortest("x", "new"), 3)

    def test_failed_query_leaves_the_word_missing(self):
        index = WordDistance(["a"])
        for _ in range(2):
            with self.assertRaises(ValueError):
                index.shortest("a", "b")
        index.add("b")
        self.assertEqual(index.shortest("a", "b"), 1)

    def test_starts_empty(self):
        index = WordDistance([])
        for word in ("b", "x", "a"):
            index.add(word)
        self.assertEqual(index.shortest("a", "b"), 2)

    def test_later_changes_to_the_input_are_not_seen(self):
        words = ["a", "x", "x", "b"]
        index = WordDistance(words)
        words[1] = "b"
        self.assertEqual(index.shortest("a", "b"), 3)

    def test_many_queries(self):
        rng = random.Random(7)
        words = [rng.choice(["a", "b", "c", "d"]) for _ in range(300)]
        words += ["x"] * 29_000 + ["end"]
        index = WordDistance(words)
        for word in "abcd":
            expected = len(words) - 1 - max(
                i for i, w in enumerate(words) if w == word
            )
            for _ in range(500):
                self.assertEqual(index.shortest(word, "end"), expected)


class AnyWordsTests(unittest.TestCase):
    def test_equal_words(self):
        self.assertEqual(shortest_distance_any(["a", "a", "b", "a"], "a", "a"), 1)
        self.assertEqual(shortest_distance_any(DOC, "makes", "makes"), 3)
        words = ["a", "x", "x", "a", "x", "a", "x", "x", "x", "a"]
        self.assertEqual(shortest_distance_any(words, "a", "a"), 2)

    def test_no_valid_pair(self):
        for words, word1, word2 in (
            ([], "a", "b"),
            ([], "a", "a"),
            (["a"], "a", "a"),
            (["a", "a"], "a", "b"),
            (["x", "y"], "a", "b"),
        ):
            with self.subTest(words=words, pair=(word1, word2)):
                self.assertEqual(shortest_distance_any(words, word1, word2), -1)

    def test_random_equal_words(self):
        rng = random.Random(245)
        for _ in range(800):
            words = [rng.choice("abx") for _ in range(rng.randint(0, 12))]
            with self.subTest(words=words):
                self.assertEqual(
                    shortest_distance_any(words, "a", "a"), brute(words, "a", "a")
                )


if __name__ == "__main__":
    unittest.main()

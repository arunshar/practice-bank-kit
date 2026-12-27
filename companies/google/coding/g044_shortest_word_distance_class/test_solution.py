import random
import unittest
from collections import Counter

from solution import (
    WordDistance,
    WordUtility,
    is_anagram,
    merge_min_gap,
    shortest_distance,
)

DOC = ["practice", "makes", "perfect", "coding", "makes"]


def brute(words, w1, w2):
    best = -1
    for i, a in enumerate(words):
        for j, b in enumerate(words):
            if i != j and a == w1 and b == w2:
                d = abs(i - j)
                if best == -1 or d < best:
                    best = d
    return best


class TestExamples(unittest.TestCase):
    def test_record_examples(self):
        self.assertEqual(shortest_distance(DOC, "coding", "practice"), 3)
        self.assertEqual(shortest_distance(DOC, "makes", "coding"), 1)

    def test_added_examples(self):
        self.assertEqual(shortest_distance(["a", "b"], "a", "b"), 1)
        self.assertEqual(shortest_distance(["a", "c", "b", "a"], "a", "b"), 1)
        self.assertEqual(shortest_distance(["a", "a", "b", "a"], "a", "a"), 1)

    def test_class_examples(self):
        wd = WordDistance(DOC)
        self.assertEqual(wd.shortest("coding", "practice"), 3)
        self.assertEqual(wd.shortest("practice", "coding"), 3)
        self.assertEqual(wd.shortest("makes", "coding"), 1)
        self.assertEqual(wd.shortest("makes", "makes"), 3)


class TestEdges(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(shortest_distance([], "a", "b"), -1)
        self.assertEqual(WordDistance([]).shortest("a", "b"), -1)
        self.assertEqual(merge_min_gap([], [1]), -1)

    def test_single(self):
        self.assertEqual(shortest_distance(["a"], "a", "b"), -1)
        self.assertEqual(shortest_distance(["a"], "a", "a"), -1)
        self.assertEqual(WordDistance(["a"]).shortest("a", "a"), -1)

    def test_missing(self):
        self.assertEqual(shortest_distance(DOC, "makes", "zebra"), -1)

    def test_ties(self):
        words = ["a", "b", "a", "b", "a"]
        self.assertEqual(shortest_distance(words, "a", "b"), 1)

    def test_large(self):
        words = ["x"] * 100000
        words[0] = "a"
        words[-1] = "b"
        self.assertEqual(shortest_distance(words, "a", "b"), 99999)
        self.assertEqual(WordDistance(words).shortest("b", "a"), 99999)

    def test_add_updates(self):
        wd = WordDistance(["a", "x", "x", "b"])
        self.assertEqual(wd.shortest("a", "b"), 3)
        wd.add("a")
        self.assertEqual(wd.shortest("a", "b"), 1)

    def test_case_sensitive(self):
        self.assertEqual(shortest_distance(["Makes", "makes"], "makes", "Makes"), 1)
        self.assertFalse(is_anagram("Ab", "ab"))


class TestUtility(unittest.TestCase):
    def test_is_anagram(self):
        self.assertTrue(is_anagram("listen", "silent"))
        self.assertTrue(is_anagram("", ""))
        self.assertFalse(is_anagram("rat", "car"))
        self.assertFalse(is_anagram("aab", "abb"))
        self.assertTrue(WordUtility.is_anagram("evil", "vile"))

    def test_frequency_and_groups(self):
        u = WordUtility(["eat", "tea", "tan", "ate", "nat", "bat", "eat"])
        self.assertEqual(u.frequency("eat"), 2)
        self.assertEqual(u.frequency("zzz"), 0)
        self.assertEqual(
            u.anagram_groups(), [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]
        )
        self.assertEqual(u.shortest_distance("eat", "bat"), 1)


class TestRandomized(unittest.TestCase):
    def test_against_brute(self):
        rng = random.Random(44)
        vocab = ["a", "b", "c", "d"]
        for _ in range(400):
            words = [rng.choice(vocab) for _ in range(rng.randint(0, 25))]
            wd = WordDistance(words)
            for _ in range(5):
                w1, w2 = rng.choice(vocab), rng.choice(vocab + ["z"])
                exp = brute(words, w1, w2)
                self.assertEqual(shortest_distance(words, w1, w2), exp)
                self.assertEqual(wd.shortest(w1, w2), exp)

    def test_anagram_random(self):
        rng = random.Random(7)
        for _ in range(300):
            a = "".join(rng.choice("abc") for _ in range(rng.randint(0, 6)))
            b = "".join(rng.choice("abc") for _ in range(rng.randint(0, 6)))
            self.assertEqual(is_anagram(a, b), sorted(a) == sorted(b))
            self.assertTrue(is_anagram(a, "".join(rng.sample(a, len(a)))))
            self.assertEqual(is_anagram(a, b), Counter(a) == Counter(b))


class TestAdversarialReview(unittest.TestCase):
    def test_cache_symmetry_and_invalidation(self):
        wu = WordUtility(["x", "q", "q", "q", "y"])
        self.assertEqual(wu.shortest_distance("x", "y"), 4)
        self.assertEqual(wu.shortest_distance("y", "x"), 4)
        wu.add("x")
        self.assertEqual(wu.shortest_distance("y", "x"), 1)
        self.assertEqual(wu.shortest_distance("x", "x"), 5)
        self.assertEqual(wu.frequency("x"), 2)

    def test_same_word_single_occurrence_and_far_partner(self):
        self.assertEqual(shortest_distance(["a", "b", "c"], "a", "a"), -1)
        words = ["a"] + ["z"] * 99998 + ["b"]
        self.assertEqual(shortest_distance(words, "a", "b"), 99999)
        self.assertEqual(WordDistance(words).shortest("b", "a"), 99999)

    def test_merge_skewed_lists(self):
        big = list(range(0, 200000, 2))
        self.assertEqual(merge_min_gap(big, [99999]), 1)
        self.assertEqual(merge_min_gap([], [1]), -1)


if __name__ == "__main__":
    unittest.main()

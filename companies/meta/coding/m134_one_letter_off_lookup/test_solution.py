"""Tests for m134: fuzzy word lookup with exactly one wrong character."""

import random
import unittest

from solution import (CompactFuzzyDictionary, ExactDistanceDictionary,
                      FuzzyDictionary, answer_queries, one_off_simple,
                      run_lookup)

SOURCE_INPUT = "2\nhello leetcode\n4\nhhllo\nhell\nleetcoded\nhello\n"


def differing(a, b):
    """Positions that differ, or None when the lengths differ."""
    if len(a) != len(b):
        return None
    return sum(x != y for x, y in zip(a, b))


def edit_distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        previous, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            previous, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1,
                                           previous + (x != y))
    return row[-1]


def every_answer(words, query):
    """The base answer from each implementation."""
    return [one_off_simple(words, query),
            FuzzyDictionary(words).has_one_off(query),
            CompactFuzzyDictionary(words).has_one_off(query),
            ExactDistanceDictionary(words).has_exactly(query, 1),
            answer_queries(words, [query])[0]]


class BaseTests(unittest.TestCase):
    def check(self, words, query, expected):
        self.assertEqual(every_answer(words, query), [expected] * 5,
                         (words, query))

    def test_source_example(self):
        self.assertEqual(run_lookup(SOURCE_INPUT), "true\nfalse\nfalse\nfalse")
        self.assertEqual(
            answer_queries(["hello", "leetcode"],
                           ["hhllo", "hell", "leetcoded", "hello"]),
            [True, False, False, False])

    def test_bank_examples(self):
        self.check(["hello", "hallo"], "hello", True)
        self.check(["hello", "hello"], "hello", False)
        self.check(["abc"], "xyc", False)
        self.check(["abc"], "bca", False)
        self.check(["a"], "b", True)
        self.check(["Cat"], "cat", True)

    def test_first_and_last_position(self):
        self.check(["abcd"], "xbcd", True)
        self.check(["abcd"], "abcx", True)
        self.check(["abcd"], "xbcx", False)

    def test_lengths_must_match(self):
        self.check(["abc"], "ab", False)
        self.check(["abc"], "abcd", False)
        self.check(["ab", "abcd"], "abc", False)

    def test_empty_dictionary_and_query(self):
        self.check([], "a", False)
        self.check(["a"], "", False)

    def test_other_characters(self):
        self.check(["na\u00efve"], "naive", True)
        self.check(["a.b"], "a*b", True)
        self.check(["ab"], "AB", False)

    def test_long_words(self):
        word = "ab" * 2000
        self.check([word], word[:1999] + "z" + word[2000:], True)
        self.check([word], word, False)

    def test_bad_input(self):
        for words in ("abc", [""], [1], [None]):
            for build in (FuzzyDictionary, CompactFuzzyDictionary,
                          ExactDistanceDictionary):
                with self.assertRaises(ValueError):
                    build(words)
            with self.assertRaises(ValueError):
                one_off_simple(words, "a")
        for ask in (FuzzyDictionary(["a"]).has_one_off,
                    FuzzyDictionary(["a"]).matches,
                    FuzzyDictionary(["a"]).has_one_edit,
                    CompactFuzzyDictionary(["a"]).has_one_off):
            with self.assertRaises(ValueError):
                ask(None)


class TextFormatTests(unittest.TestCase):
    def test_edge_counts(self):
        self.assertEqual(run_lookup("0\n\n1\nab\n"), "false")
        self.assertEqual(run_lookup("1\nab\n0\n"), "")
        self.assertEqual(run_lookup("1\nab\n1\nac"), "true")

    def test_empty_query_line_and_windows_line_ends(self):
        self.assertEqual(run_lookup("1\na\n2\n\nb\n"), "false\ntrue")
        self.assertEqual(run_lookup("1\r\nab\r\n1\r\nac\r\n"), "true")

    def test_bad_text(self):
        for text in ("", "1\nab", "2\nab\n1\nac", "1\nab\n2\nac",
                     "1\nab\n1\nac\nad", "x\nab\n0\n", "-1\nab\n0\n",
                     "\u0661\nab\n0\n", "1\nab\n\u00b9\nac"):
            with self.assertRaises(ValueError, msg=repr(text)):
                run_lookup(text)


class AdversarialTests(unittest.TestCase):
    def test_missing_query_line_is_not_an_empty_query(self):
        for text in ("1\nab\n2\nac\n", "1\nab\n1\n", "1\nab\n2\nac\r\n"):
            with self.assertRaises(ValueError, msg=repr(text)):
                run_lookup(text)
        self.assertEqual(run_lookup("1\nab\n1\n\n"), "false")
        self.assertEqual(run_lookup("1\nab\n2\nac\n\n"), "true\nfalse")
        self.assertEqual(run_lookup("1\nab\n1\nac\n\n\n"), "true")

    def test_marker_like_characters_do_not_collide(self):
        for build in (FuzzyDictionary, CompactFuzzyDictionary):
            self.assertFalse(build(["*ab"]).has_one_off("a*b"))
            self.assertFalse(build(["ab*"]).has_one_off("*ab"))

    def test_remove_keeps_a_neighbor_that_shares_a_gap(self):
        d = FuzzyDictionary(["cat", "cot", "cut"])
        d.remove("cot")
        self.assertEqual(d.matches("cot"), ["cat", "cut"])
        self.assertEqual(d.matches("cat"), ["cut"])


class VariantTests(unittest.TestCase):
    def test_matches(self):
        d = FuzzyDictionary(["hallo", "hello", "jello", "help", "hxllo"])
        self.assertEqual(d.matches("hello"), ["hallo", "hxllo", "jello"])
        self.assertEqual(d.matches("zzzzz"), [])

    def test_add_and_remove(self):
        d = FuzzyDictionary(["cat"])
        self.assertFalse(d.add("cat"))
        self.assertTrue(d.add("cot"))
        self.assertTrue(d.has_one_off("cat"))
        self.assertTrue(d.remove("cot"))
        self.assertFalse(d.remove("cot"))
        self.assertFalse(d.has_one_off("cat"))
        self.assertTrue(d.has_one_off("cut"))
        self.assertTrue(d.remove("cat"))
        self.assertFalse(d.has_one_off("cut"))
        self.assertFalse(d.has_one_edit("ca"))
        with self.assertRaises(ValueError):
            d.add("")
        with self.assertRaises(ValueError):
            d.remove("")

    def test_one_edit(self):
        d = FuzzyDictionary(["cart"])
        for query in ("card", "car", "art", "crt", "carts", "scart", "caart"):
            self.assertTrue(d.has_one_edit(query), query)
        for query in ("cart", "ca", "cartss", "crad", ""):
            self.assertFalse(d.has_one_edit(query), query)
        self.assertTrue(FuzzyDictionary(["a"]).has_one_edit(""))

    def test_exactly_k(self):
        d = ExactDistanceDictionary(["abc", "xy"])
        self.assertTrue(d.has_exactly("abc", 0))
        self.assertFalse(d.has_exactly("abd", 0))
        self.assertTrue(d.has_exactly("axx", 2))
        self.assertTrue(d.has_exactly("zzz", 3))
        self.assertFalse(d.has_exactly("zzz", 2))
        self.assertFalse(d.has_exactly("abc", 4))
        self.assertFalse(d.has_exactly("", 0))
        for k in (-1, 1.0, True):
            with self.assertRaises(ValueError):
                d.has_exactly("abc", k)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(134)

        def word(low):
            return "".join(rng.choice("abC") for _ in range(rng.randint(low, 5)))

        for _ in range(250):
            stored = {word(1) for _ in range(rng.randint(0, 10))}
            fuzzy = FuzzyDictionary(sorted(stored))
            for _ in range(6):
                change = word(1)
                if change in stored and rng.random() < 0.7:
                    stored.remove(change)
                    self.assertTrue(fuzzy.remove(change))
                else:
                    self.assertEqual(fuzzy.add(change), change not in stored)
                    stored.add(change)
            words = sorted(stored)
            compact = CompactFuzzyDictionary(words)
            exact = ExactDistanceDictionary(words)
            for _ in range(12):
                q = word(0)
                near = sorted(w for w in words if differing(w, q) == 1)
                context = (words, q)
                self.assertEqual(fuzzy.matches(q), near, context)
                self.assertEqual(fuzzy.has_one_off(q), bool(near), context)
                self.assertEqual(compact.has_one_off(q), bool(near), context)
                self.assertEqual(one_off_simple(words, q), bool(near), context)
                self.assertEqual(
                    fuzzy.has_one_edit(q),
                    any(edit_distance(q, w) == 1 for w in words), context)
                for k in range(5):
                    self.assertEqual(
                        exact.has_exactly(q, k),
                        any(differing(w, q) == k for w in words), (words, q, k))


if __name__ == "__main__":
    unittest.main()

"""Tests for w078. They import only public names from the solution module."""

import random
import unittest

from solution import LowercasePrefixIndex, PrefixIndex, ScoredPrefixIndex, find_in_sorted

WORDS = ["cart", "car", "dog", "carbon", "cat", "card"]


def random_word(rng, low=1, high=6, letters="abc"):
    return "".join(rng.choices(letters, k=rng.randint(low, high)))


def brute(words, prefix):
    return sorted({word for word in words if word[: len(prefix)] == prefix})


def answers(words, prefix):
    """The answer of each version that handles words of a to z."""
    return {
        "PrefixIndex": PrefixIndex(words).find_all_by_prefix(prefix),
        "LowercasePrefixIndex": LowercasePrefixIndex(words).find_all_by_prefix(prefix),
        "find_in_sorted": find_in_sorted(sorted(set(words)), prefix),
    }


class PrefixTests(unittest.TestCase):
    def check(self, words, prefix, expected):
        for name, got in answers(words, prefix).items():
            with self.subTest(version=name, prefix=prefix):
                self.assertEqual(got, expected)

    def test_examples(self):
        self.check(WORDS, "car", ["car", "carbon", "card", "cart"])
        self.check(WORDS, "cart", ["cart"])
        self.check(WORDS, "carts", [])
        self.check(WORDS, "a", [])
        self.check(WORDS, "", ["car", "carbon", "card", "cart", "cat", "dog"])

    def test_empty_list_and_repeats(self):
        self.check([], "", [])
        self.check([], "a", [])
        self.check(["a", "a", "ab", "a"], "a", ["a", "ab"])

    def test_prefix_outside_the_letters(self):
        for prefix in ("Car", "car ", "ca-", "{", "`", "é"):
            self.check(WORDS, prefix, [])

    def test_first_and_last_letter(self):
        self.check(["az", "za", "zz", "aa", "z"], "z", ["z", "za", "zz"])
        self.check(["az", "za", "zz", "aa", "z"], "a", ["aa", "az"])

    def test_any_characters_and_case(self):
        words = ["é", "Zoo", "zoo", "a-b", "ab", "a b", "中文", "中"]
        index = PrefixIndex(words)
        self.assertEqual(index.find_all_by_prefix(""), sorted(words))
        self.assertEqual(index.find_all_by_prefix("z"), ["zoo"])
        self.assertEqual(index.find_all_by_prefix("中"), ["中", "中文"])

    def test_very_long_word(self):
        word = "a" * 20000
        for cls in (PrefixIndex, LowercasePrefixIndex):
            self.assertEqual(cls([word, "a"]).find_all_by_prefix("a"), ["a", word])
        index = PrefixIndex([word, "a"])
        self.assertTrue(index.remove(word))
        self.assertEqual(index.prefix_count(), 1)

    def test_sorted_list_keeps_repeats(self):
        self.assertEqual(find_in_sorted(["a", "ab", "ab", "b"], "ab"), ["ab", "ab"])
        self.assertEqual(find_in_sorted(("a", "ab"), "a"), ["a", "ab"])

    def test_invalid_input(self):
        for bad in ("", None, 3, b"a"):
            for make in (lambda: PrefixIndex([bad]), lambda: LowercasePrefixIndex(["a", bad]),
                         lambda: PrefixIndex().remove(bad)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    make()
        for bad in ("Car", "a1", "é", "a b"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                LowercasePrefixIndex([bad])
        for bad in (None, 3, b"a"):
            for find in (PrefixIndex(WORDS).find_all_by_prefix,
                         LowercasePrefixIndex(WORDS).find_all_by_prefix,
                         lambda prefix: find_in_sorted(WORDS, prefix)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    find(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(78)
        for _ in range(600):
            words = [random_word(rng) for _ in range(rng.randint(0, 25))]
            prefix = random_word(rng, low=0, high=4)
            self.check(words, prefix, brute(words, prefix))


class RemoveTests(unittest.TestCase):
    def test_shared_beginnings_survive(self):
        index = PrefixIndex(["car", "cart"])
        self.assertTrue(index.remove("car"))
        self.assertEqual(index.find_all_by_prefix("c"), ["cart"])
        index.add("car")
        self.assertTrue(index.remove("cart"))
        self.assertEqual(index.find_all_by_prefix("c"), ["car"])
        self.assertEqual(index.prefix_count(), 3)

    def test_absent_words(self):
        index = PrefixIndex(["cart"])
        for word in ("car", "carts", "x"):
            self.assertFalse(index.remove(word))
        self.assertTrue(index.remove("cart"))
        self.assertFalse(index.remove("cart"))
        self.assertEqual(index.prefix_count(), 0)

    def test_random_operations(self):
        rng = random.Random(787)
        for _ in range(60):
            index, model = PrefixIndex(), set()
            for _ in range(80):
                word = random_word(rng, high=4)
                if rng.random() < 0.5:
                    index.add(word)
                    model.add(word)
                else:
                    self.assertEqual(index.remove(word), word in model)
                    model.discard(word)
                prefix = random_word(rng, low=0, high=4)
                self.assertEqual(index.find_all_by_prefix(prefix), brute(model, prefix))
            prefixes = {word[:i] for word in model for i in range(1, len(word) + 1)}
            self.assertEqual(index.prefix_count(), len(prefixes))


class ScoreTests(unittest.TestCase):
    def build(self, limit=3):
        index = ScoredPrefixIndex(limit)
        for word, score in (("car", 5), ("cart", 9), ("card", 5), ("cat", 1), ("dog", 7)):
            index.set_score(word, score)
        return index

    def test_example(self):
        index = self.build()
        self.assertEqual(index.top_k("car", 2), ["cart", "car"])
        self.assertEqual(index.top_k("ca", 3), ["cart", "car", "card"])
        self.assertEqual(index.top_k("", 2), ["cart", "dog"])
        self.assertEqual(index.top_k("x", 1), [])
        index.set_score("cart", 0)
        self.assertEqual(index.top_k("ca", 3), ["car", "card", "cat"])

    def test_a_word_outside_the_list_comes_back(self):
        index = self.build(limit=1)
        self.assertEqual(index.top_k("ca", 1), ["cart"])
        self.assertTrue(index.remove("cart"))
        self.assertEqual(index.top_k("ca", 1), ["car"])
        self.assertFalse(index.remove("cart"))
        self.assertEqual(index.top_k("cart", 1), [])

    def test_returned_list_is_a_copy(self):
        index = self.build()
        index.top_k("ca", 3).clear()
        self.assertEqual(index.top_k("ca", 3), ["cart", "car", "card"])

    def test_invalid_input(self):
        for limit in (0, -1, 1.0, True):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                ScoredPrefixIndex(limit)
        index = self.build(limit=2)
        for call in (
            lambda: index.top_k("c", 0), lambda: index.top_k("c", 3),
            lambda: index.top_k("c", True), lambda: index.top_k(None, 1),
            lambda: index.set_score("", 1), lambda: index.set_score("a", "1"),
            lambda: index.set_score("a", float("nan")), lambda: index.set_score("a", True),
            lambda: index.remove(""),
        ):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual(index.top_k("a", 1), [])

    def test_random_operations(self):
        rng = random.Random(7878)
        for _ in range(80):
            limit = rng.randint(1, 4)
            index, model = ScoredPrefixIndex(limit), {}
            for _ in range(80):
                word = random_word(rng, high=4)
                if rng.random() < 0.65:
                    model[word] = rng.randint(-3, 3)
                    index.set_score(word, model[word])
                else:
                    self.assertEqual(index.remove(word), word in model)
                    model.pop(word, None)
                prefix = random_word(rng, low=0, high=3)
                k = rng.randint(1, limit)
                expected = sorted(brute(model, prefix), key=lambda w: (-model[w], w))[:k]
                self.assertEqual(index.top_k(prefix, k), expected)


class AdversarialTests(unittest.TestCase):
    def test_characters_at_the_end_of_unicode(self):
        # No character is larger than the last one, so "prefix plus one" cannot be formed.
        last, face = chr(0x10FFFF), chr(0x1F600)
        words = [last, last + "a", last * 2, "\uffff", face, face + last, "z"]
        for prefix in ("", last, last * 2, last * 3, face, "\uffff"):
            want = brute(words, prefix)
            self.assertEqual(PrefixIndex(words).find_all_by_prefix(prefix), want)
            self.assertEqual(find_in_sorted(sorted(words), prefix), want)

    def test_words_that_are_all_prefixes_of_each_other(self):
        words = ["a" * n for n in range(1, 301)]
        index, scored = PrefixIndex(reversed(words)), ScoredPrefixIndex(2)
        for word in words:
            scored.set_score(word, len(word) % 7)
        self.assertEqual(index.find_all_by_prefix("a" * 290), words[289:])
        self.assertEqual(scored.top_k("a" * 290, 2), ["a" * 293, "a" * 300])
        for word in words[1:]:
            self.assertTrue(index.remove(word))
            self.assertTrue(scored.remove(word))
        self.assertEqual((index.find_all_by_prefix(""), index.prefix_count()), (["a"], 1))
        self.assertEqual((scored.top_k("", 2), scored.top_k("aa", 1)), (["a"], []))


if __name__ == "__main__":
    unittest.main()

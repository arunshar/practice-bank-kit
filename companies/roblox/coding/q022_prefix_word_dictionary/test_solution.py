"""Tests for q022. They import only the public names of the module solution."""

import random
import unittest

from solution import ANY_CHARACTER, CountedWords, WordDictionary

WORDS = ["car", "card", "care", "cat", "dog", "do"]


def brute_match(word, pattern):
    return len(word) == len(pattern) and all(
        p in (ANY_CHARACTER, w) for w, p in zip(word, pattern)
    )


class DictionaryExamples(unittest.TestCase):
    def test_example_lookups(self):
        d = WordDictionary(WORDS)
        expected = {
            "car": (True, True), "ca": (False, True), "cards": (False, False),
            "do": (True, True), "Dog": (False, False), "": (False, True),
        }
        for text, (whole, prefix) in expected.items():
            with self.subTest(text=text):
                self.assertIs(d.search(text), whole)
                self.assertIs(d.starts_with(text), prefix)

    def test_empty_dictionary(self):
        d = WordDictionary()
        self.assertEqual(len(d), 0)
        self.assertIs(d.search(""), False)
        self.assertIs(d.starts_with(""), False)
        self.assertIs(d.matches(""), False)
        self.assertEqual(d.words_with_prefix(""), [])
        self.assertIsNone(d.longest_word_starting("abc"))

    def test_example_sequence(self):
        d = WordDictionary()
        self.assertIsNone(d.insert("robux"))
        self.assertIs(d.search("robux"), True)
        self.assertIs(d.search("rob"), False)
        self.assertIs(d.starts_with("rob"), True)
        d.insert("rob")
        self.assertIs(d.search("rob"), True)
        self.assertIs(d.search("robux"), True)
        self.assertIs(d.starts_with("robuxx"), False)
        self.assertIs(d.starts_with("obu"), False)

    def test_repeated_insert_changes_nothing(self):
        d = WordDictionary(["card", "card"])
        d.insert("card")
        self.assertEqual(len(d), 1)
        self.assertIs(d.search("car"), False)
        self.assertEqual(d.words_with_prefix(""), ["card"])

    def test_one_letter_word(self):
        d = WordDictionary(["a"])
        self.assertIs(d.search("a"), True)
        self.assertIs(d.starts_with("a"), True)
        self.assertIs(d.search("aa"), False)
        self.assertIs(d.starts_with("aa"), False)

    def test_any_characters(self):
        d = WordDictionary(["naïve", "東京", "東京都", "a b", "x-1", "🙂"])
        for word in ["naïve", "東京", "東京都", "a b", "x-1", "🙂"]:
            self.assertIs(d.search(word), True)
        self.assertIs(d.search("naive"), False)
        self.assertEqual(d.words_with_prefix("東"), ["東京", "東京都"])

    def test_bad_input(self):
        d = WordDictionary(["a"])
        for bad in ["", None, 3, ["a"]]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                d.insert(bad)
        with self.assertRaises(ValueError):
            WordDictionary("abc")
        with self.assertRaises(ValueError):
            WordDictionary(["ok", ""])
        for method in (d.search, d.starts_with, d.remove, d.words_with_prefix,
                       d.matches, d.longest_word_starting):
            with self.subTest(method=method.__name__), self.assertRaises(ValueError):
                method(None)
        self.assertEqual(len(d), 1)


class DictionaryVariants(unittest.TestCase):
    def test_remove(self):
        d = WordDictionary(WORDS)
        self.assertIs(d.remove("car"), True)
        self.assertIs(d.remove("car"), False)
        self.assertIs(d.search("car"), False)
        self.assertIs(d.search("card"), True)
        self.assertIs(d.starts_with("car"), True)
        self.assertIs(d.remove("card"), True)
        self.assertIs(d.starts_with("card"), False)
        self.assertIs(d.search("care"), True)
        self.assertIs(d.remove("dog"), True)
        self.assertIs(d.search("do"), True)
        self.assertIs(d.starts_with("dog"), False)
        for absent in ["", "ca", "zebra", "cater"]:
            self.assertIs(d.remove(absent), False)
        self.assertEqual(len(d), 3)

    def test_remove_last_word(self):
        d = WordDictionary(["abc"])
        self.assertIs(d.remove("abc"), True)
        self.assertIs(d.starts_with(""), False)
        self.assertIs(d.starts_with("a"), False)
        self.assertEqual(len(d), 0)

    def test_words_with_prefix(self):
        d = WordDictionary(WORDS)
        self.assertEqual(d.words_with_prefix("car"), ["car", "card", "care"])
        self.assertEqual(d.words_with_prefix("ca", 2), ["car", "card"])
        self.assertEqual(d.words_with_prefix("ca", 0), [])
        self.assertEqual(d.words_with_prefix("ca", 99), ["car", "card", "care", "cat"])
        self.assertEqual(d.words_with_prefix("x"), [])
        self.assertEqual(d.words_with_prefix(""), sorted(WORDS))
        for bad in [-1, 1.5, "2", True]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                d.words_with_prefix("ca", bad)

    def test_matches(self):
        d = WordDictionary(WORDS)
        expected = {"c.r": True, "..": True, ".": False, "...": True, "d..": True,
                    "....": True, ".....": False, "car.": True, "cat.": False,
                    "": False, "dog": True, "ca": False}
        for pattern, answer in expected.items():
            with self.subTest(pattern=pattern):
                self.assertIs(d.matches(pattern), answer)

    def test_only_the_dot_is_special(self):
        d = WordDictionary(["a.c", "a*c", "é"])
        expected = {"a*c": True, "a?c": False, "*": False, "[é]": False, "a.c": True,
                    ".": True, "..": False}
        for pattern, answer in expected.items():
            with self.subTest(pattern=pattern):
                self.assertIs(d.matches(pattern), answer)
        self.assertIs(d.search("abc"), False)
        # The letter e with a separate accent has two code points.
        self.assertIs(d.search("e\u0301"), False)

    def test_longest_word_starting(self):
        d = WordDictionary(WORDS)
        expected = {"cards": "card", "carton": "car", "do": "do", "doing": "do",
                    "ca": None, "xcar": None, "": None}
        for text, answer in expected.items():
            with self.subTest(text=text):
                self.assertEqual(d.longest_word_starting(text), answer)

    def test_very_long_word(self):
        word = "ab" * 5000
        d = WordDictionary([word])
        self.assertIs(d.search(word), True)
        self.assertIs(d.search(word[:-1]), False)
        self.assertIs(d.matches("." * len(word)), True)
        self.assertEqual(d.words_with_prefix("a"), [word])
        self.assertIs(d.remove(word), True)
        self.assertIs(d.starts_with("a"), False)

    def test_failed_lookups_leave_no_trace(self):
        d = WordDictionary(["ab"])
        for call in (d.search, d.starts_with, d.matches, d.longest_word_starting,
                     d.remove, d.words_with_prefix):
            call("abxy")
            call("zq")
        for ghost in ["abx", "abxy", "z", "zq"]:
            self.assertIs(d.starts_with(ghost), False)
        self.assertEqual(d.words_with_prefix(""), ["ab"])
        self.assertEqual(len(d), 1)

    def test_two_dictionaries_share_nothing(self):
        first, second = WordDictionary(["ab"]), WordDictionary()
        self.assertIs(second.starts_with("a"), False)
        second.insert("ac")
        self.assertIs(first.search("ac"), False)

    def test_digits_from_other_scripts_and_control_characters(self):
        d = WordDictionary(["1", "\u0661", "a\x00", "a"])
        self.assertIs(d.search("\u0661"), True)
        self.assertIs(d.remove("1"), True)
        self.assertIs(d.search("\u0661"), True)
        self.assertEqual(d.words_with_prefix("a"), ["a", "a\x00"])
        self.assertIs(d.matches("a."), True)

    def test_random_against_a_plain_set(self):
        rng = random.Random(37)

        def text(low, letters="abc"):
            return "".join(rng.choice(letters) for _ in range(rng.randint(low, 5)))

        for _ in range(60):
            d, model = WordDictionary(), set()
            for _ in range(80):
                word = text(1)
                if rng.random() < 0.6:
                    d.insert(word)
                    model.add(word)
                else:
                    self.assertIs(d.remove(word), word in model)
                    model.discard(word)
                self.assertEqual(len(d), len(model))
                probe, pattern = text(0), text(0, "ab" + ANY_CHARACTER)
                begins = sorted(w for w in model if w.startswith(probe))
                self.assertIs(d.search(probe), probe in model)
                self.assertIs(d.starts_with(probe), bool(begins))
                self.assertEqual(d.words_with_prefix(probe), begins)
                self.assertEqual(d.words_with_prefix(probe, 3), begins[:3])
                self.assertIs(d.matches(pattern),
                              any(brute_match(w, pattern) for w in model))
                heads = [w for w in model if probe.startswith(w)]
                self.assertEqual(d.longest_word_starting(probe),
                                 max(heads, key=len, default=None))


class CountedWordsTests(unittest.TestCase):
    def test_example(self):
        c = CountedWords()
        for word in ["sword", "sword", "swordfish", "shield"]:
            self.assertIsNone(c.insert(word))
        self.assertEqual(c.count_word("sword"), 2)
        self.assertEqual(c.count_prefix("sword"), 3)
        self.assertEqual(c.count_prefix("s"), 4)
        self.assertEqual(c.count_prefix(""), 4)
        self.assertEqual(c.count_word("sw"), 0)
        self.assertEqual(c.count_word(""), 0)
        self.assertIs(c.erase("sword"), True)
        self.assertEqual(c.count_word("sword"), 1)
        self.assertEqual(c.count_prefix("sword"), 2)

    def test_failed_erase_changes_nothing(self):
        c = CountedWords()
        c.insert("abc")
        for absent in ["", "ab", "abcd", "x"]:
            self.assertIs(c.erase(absent), False)
        self.assertEqual([c.count_prefix(p) for p in ["", "a", "ab", "abc"]], [1] * 4)

    def test_empty_and_bad_input(self):
        c = CountedWords()
        self.assertEqual(c.count_prefix(""), 0)
        with self.assertRaises(ValueError):
            c.insert("")
        for method in (c.insert, c.count_word, c.count_prefix, c.erase):
            with self.subTest(method=method.__name__), self.assertRaises(ValueError):
                method(None)
        self.assertEqual(c.count_prefix(""), 0)

    def test_very_long_word(self):
        word = "ab" * 5000
        c = CountedWords()
        c.insert(word)
        self.assertEqual(c.count_word(word), 1)
        self.assertIs(c.erase(word), True)
        self.assertEqual(c.count_prefix("a"), 0)

    def test_random_against_a_plain_list(self):
        rng = random.Random(1804)
        for _ in range(60):
            c, model = CountedWords(), []
            for _ in range(80):
                word = "".join(rng.choice("ab") for _ in range(rng.randint(1, 4)))
                if rng.random() < 0.6:
                    c.insert(word)
                    model.append(word)
                else:
                    self.assertIs(c.erase(word), word in model)
                    if word in model:
                        model.remove(word)
                probe = "".join(rng.choice("ab") for _ in range(rng.randint(0, 4)))
                self.assertEqual(c.count_word(probe), model.count(probe))
                self.assertEqual(c.count_prefix(probe),
                                 sum(w.startswith(probe) for w in model))


if __name__ == "__main__":
    unittest.main()

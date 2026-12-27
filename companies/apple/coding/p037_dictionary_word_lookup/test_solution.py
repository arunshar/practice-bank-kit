"""Tests for p037. They import only the public names of the module solution."""

import copy
import random
import unittest

from solution import ANY_CHARACTER, WordDictionary, find_words_in_grid, word_in_grid

WORDS = ["car", "card", "care", "cat", "dog", "do"]
GRID = ["cats", "xroe", "dogm"]


def brute_word(grid, word, diagonal):
    """Try every start cell and every step for one word."""
    rows, columns = len(grid), len(grid[0]) if grid else 0

    def go(row, column, index, used):
        if grid[row][column] != word[index]:
            return False
        if index == len(word) - 1:
            return True
        used = used | {(row, column)}
        for r in range(rows):
            for c in range(columns):
                gap = (abs(r - row), abs(c - column))
                near = max(gap) == 1 if diagonal else sum(gap) == 1
                if near and (r, c) not in used and go(r, c, index + 1, used):
                    return True
        return False

    return any(go(r, c, 0, frozenset()) for r in range(rows) for c in range(columns))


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
                self.assertIs(d.contains(text), whole)
                self.assertIs(d.has_prefix(text), prefix)

    def test_empty_dictionary(self):
        d = WordDictionary()
        self.assertEqual(len(d), 0)
        self.assertIs(d.contains(""), False)
        self.assertIs(d.has_prefix(""), False)
        self.assertIs(d.matches(""), False)
        self.assertEqual(d.words_with_prefix(""), [])
        self.assertIsNone(d.longest_word_starting("abc"))

    def test_add_reports_new_words(self):
        d = WordDictionary()
        self.assertIs(d.add("card"), True)
        self.assertIs(d.add("card"), False)
        self.assertIs(d.contains("car"), False)
        self.assertIs(d.add("car"), True)
        self.assertEqual(len(d), 2)

    def test_any_characters(self):
        d = WordDictionary(["naïve", "東京", "東京都", "a b", "x-1", "🙂"])
        for word in ["naïve", "東京", "東京都", "a b", "x-1", "🙂"]:
            self.assertIs(d.contains(word), True)
        self.assertIs(d.contains("naive"), False)
        self.assertEqual(d.words_with_prefix("東"), ["東京", "東京都"])

    def test_bad_input(self):
        d = WordDictionary(["a"])
        for bad in ["", None, 3, ["a"]]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                d.add(bad)
        with self.assertRaises(ValueError):
            WordDictionary("abc")
        with self.assertRaises(ValueError):
            WordDictionary(["ok", ""])
        for method in (d.contains, d.has_prefix, d.remove, d.words_with_prefix,
                       d.matches, d.longest_word_starting):
            with self.subTest(method=method.__name__), self.assertRaises(ValueError):
                method(None)
        self.assertEqual(len(d), 1)


class DictionaryVariants(unittest.TestCase):
    def test_remove(self):
        d = WordDictionary(WORDS)
        self.assertIs(d.remove("car"), True)
        self.assertIs(d.remove("car"), False)
        self.assertIs(d.contains("car"), False)
        self.assertIs(d.contains("card"), True)
        self.assertIs(d.has_prefix("car"), True)
        self.assertIs(d.remove("card"), True)
        self.assertIs(d.has_prefix("card"), False)
        self.assertIs(d.contains("care"), True)
        self.assertIs(d.remove("dog"), True)
        self.assertIs(d.contains("do"), True)
        self.assertIs(d.has_prefix("dog"), False)
        for absent in ["", "ca", "zebra", "cater"]:
            self.assertIs(d.remove(absent), False)
        self.assertEqual(len(d), 3)

    def test_remove_last_word(self):
        d = WordDictionary(["abc"])
        self.assertIs(d.remove("abc"), True)
        self.assertIs(d.has_prefix(""), False)
        self.assertIs(d.has_prefix("a"), False)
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
        self.assertIs(d.contains("abc"), False)
        # The letter e with a separate accent has two code points.
        self.assertIs(d.contains("e\u0301"), False)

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
        self.assertIs(d.contains(word), True)
        self.assertIs(d.contains(word[:-1]), False)
        self.assertIs(d.matches("." * len(word)), True)
        self.assertEqual(d.words_with_prefix("a"), [word])
        self.assertIs(d.remove(word), True)
        self.assertIs(d.has_prefix("a"), False)

    def test_random_against_a_plain_set(self):
        rng = random.Random(37)

        def text(low, letters="abc"):
            return "".join(rng.choice(letters) for _ in range(rng.randint(low, 5)))

        for _ in range(60):
            d, model = WordDictionary(), set()
            for _ in range(80):
                word = text(1)
                if rng.random() < 0.6:
                    self.assertIs(d.add(word), word not in model)
                    model.add(word)
                else:
                    self.assertIs(d.remove(word), word in model)
                    model.discard(word)
                self.assertEqual(len(d), len(model))
                probe, pattern = text(0), text(0, "ab" + ANY_CHARACTER)
                begins = sorted(w for w in model if w.startswith(probe))
                self.assertIs(d.contains(probe), probe in model)
                self.assertIs(d.has_prefix(probe), bool(begins))
                self.assertEqual(d.words_with_prefix(probe), begins)
                self.assertEqual(d.words_with_prefix(probe, 3), begins[:3])
                self.assertIs(d.matches(pattern),
                              any(brute_match(w, pattern) for w in model))
                heads = [w for w in model if probe.startswith(w)]
                self.assertEqual(d.longest_word_starting(probe),
                                 max(heads, key=len, default=None))


class GridTests(unittest.TestCase):
    def test_example_grid(self):
        self.assertEqual(find_words_in_grid(GRID, ["goes", "cart", "cats", "dog", "toot"]),
                         ["goes", "cats", "dog"])

    def test_small_examples(self):
        self.assertEqual(find_words_in_grid(["ab", "cd"], ["abdc", "abcd", "acdb"]),
                         ["abdc", "acdb"])
        self.assertEqual(find_words_in_grid(["ab", "cd"], ["aba"]), [])

    def test_cell_is_used_once(self):
        self.assertIs(word_in_grid(["aa"], "aa"), True)
        self.assertIs(word_in_grid(["aa"], "aaa"), False)
        # The letters are all there, but the path would need the one b twice.
        self.assertIs(word_in_grid(["abaxb"], "abab"), False)

    def test_no_wrap_around_the_edges(self):
        self.assertIs(word_in_grid(["axb"], "ab"), False)
        self.assertIs(word_in_grid(["axb"], "ba"), False)
        self.assertIs(word_in_grid(["a", "x", "b"], "ab"), False)
        self.assertIs(word_in_grid(["a", "x", "b"], "ba"), False)

    def test_one_word_inside_another(self):
        self.assertEqual(find_words_in_grid(["cards"], ["cards", "car", "card", "ar"]),
                         ["cards", "car", "card", "ar"])

    def test_same_prefix_from_two_starts(self):
        # Each start cell completes a different word with the same first letters.
        self.assertEqual(find_words_in_grid(["abcxabd"], ["abd", "abc"]), ["abd", "abc"])

    def test_order_and_repeats(self):
        self.assertEqual(find_words_in_grid(["ab"], ["b", "ab", "b", "a", "ab"]),
                         ["b", "ab", "a"])

    def test_diagonal(self):
        self.assertIs(word_in_grid(["ab", "cd"], "ad"), False)
        self.assertIs(word_in_grid(["ab", "cd"], "ad", diagonal=True), True)
        self.assertIs(word_in_grid(["ab", "cd"], "cb", diagonal=True), True)
        self.assertIs(word_in_grid(["axb", "xxx", "cxd"], "ad", diagonal=True), False)

    def test_empty_grids_and_lists(self):
        for grid in ([], [[]], [[], []], [""]):
            with self.subTest(grid=grid):
                self.assertEqual(find_words_in_grid(grid, ["a"]), [])
        self.assertEqual(find_words_in_grid(["ab"], []), [])
        self.assertEqual(find_words_in_grid(["a"], ["a", "A"]), ["a"])

    def test_inputs_do_not_change(self):
        grid, words = [list("oatn"), list("etae")], ["oat", "tea", "zzz"]
        before = copy.deepcopy((grid, words))
        first = find_words_in_grid(grid, words)
        self.assertEqual((grid, words), before)
        self.assertEqual(find_words_in_grid(grid, words), first)

    def test_bad_input(self):
        for grid in (["ab", "c"], [["a", "bc"]], [["a", ""]], [["a", 1]], "ab"):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                find_words_in_grid(grid, ["a"])
        for words in ("ab", ["a", ""], ["a", None]):
            with self.subTest(words=words), self.assertRaises(ValueError):
                find_words_in_grid(["ab"], words)

    def test_dot_in_a_grid_is_an_ordinary_character(self):
        self.assertEqual(find_words_in_grid(["a.c"], ["a.c", "abc", "."]), ["a.c", "."])
        self.assertEqual(find_words_in_grid(["abc"], ["a.c"]), [])

    def test_longer_word_is_found_after_its_beginning_was_reported(self):
        # The first start finds only "ab". Only the last "ab" is followed by c.
        grid = ["abxabxabc"]
        self.assertEqual(find_words_in_grid(grid, ["abc", "ab", "abcx"]), ["abc", "ab"])

    def test_word_that_uses_every_cell(self):
        spiral = "abcfihgde"
        self.assertIs(word_in_grid(["abc", "def", "ghi"], spiral), True)
        self.assertIs(word_in_grid(["abc", "def", "ghi"], spiral[::-1]), True)
        self.assertIs(word_in_grid(["abc", "def", "ghi"], spiral + "a"), False)

    def test_very_long_path(self):
        self.assertIs(word_in_grid(["ab" * 2500], "ab" * 2500), True)

    def test_many_words_share_a_beginning(self):
        rng = random.Random(5)
        grid = ["".join(rng.choice("abcd") for _ in range(12)) for _ in range(12)]
        words = {"".join(rng.choice("abcd") for _ in range(7)) for _ in range(5000)}
        words = sorted(words)
        found = find_words_in_grid(grid, words)
        self.assertGreater(len(found), 0)
        self.assertLess(len(found), len(words))
        for word in rng.sample(words, 60):
            self.assertIs(word in found, brute_word(grid, word, False))

    def test_random_against_brute_force(self):
        rng = random.Random(212)
        for _ in range(500):
            rows, columns = rng.randint(1, 4), rng.randint(1, 4)
            grid = ["".join(rng.choice("abc") for _ in range(columns)) for _ in range(rows)]
            words = ["".join(rng.choice("abc") for _ in range(rng.randint(1, 6)))
                     for _ in range(12)]
            for diagonal in (False, True):
                expected = [w for w in dict.fromkeys(words) if brute_word(grid, w, diagonal)]
                self.assertEqual(find_words_in_grid(grid, words, diagonal), expected)


if __name__ == "__main__":
    unittest.main()

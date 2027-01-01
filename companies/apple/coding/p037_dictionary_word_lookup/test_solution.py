"""Tests for p037. They import only the public names of the module solution."""

import copy
import random
import unittest
from itertools import product

from solution import (
    ANY_CHARACTER,
    PrefixTree,
    WordDictionary,
    find_words_in_grid,
    word_in_grid,
)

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


class PrefixTreeTests(unittest.TestCase):
    def test_source_example(self):
        # The source gives one flat list of names and arguments, and these results.
        calls = ["insert", "dog", "search", "dog", "search", "do", "startsWith", "do",
                 "insert", "do", "search", "do"]
        tree = PrefixTree()
        results = [getattr(tree, name)(text) for name, text in zip(calls[::2], calls[1::2])]
        self.assertEqual(results, [None, True, False, True, None, True])
        for result in (results[1], results[2], results[3], results[5]):
            self.assertIsInstance(result, bool)

    def test_new_tree_is_empty(self):
        tree = PrefixTree()
        for text in ("", "a", "dog"):
            with self.subTest(text=text):
                self.assertIs(tree.search(text), False)
                self.assertIs(tree.startsWith(text), False)

    def test_word_is_its_own_prefix_and_longer_text_is_not(self):
        tree = PrefixTree()
        tree.insert("dog")
        for text, whole, begins in [("dog", True, True), ("dogs", False, False),
                                    ("d", False, True), ("og", False, False),
                                    ("g", False, False), ("", False, True)]:
            with self.subTest(text=text):
                self.assertIs(tree.search(text), whole)
                self.assertIs(tree.startsWith(text), begins)

    def test_second_insert_changes_nothing(self):
        tree = PrefixTree()
        self.assertIsNone(tree.insert("do"))
        self.assertIsNone(tree.insert("dog"))
        self.assertIsNone(tree.insert("do"))
        self.assertIs(tree.search("do"), True)
        self.assertIs(tree.search("dog"), True)
        self.assertIs(tree.search("d"), False)

    def test_trees_are_independent(self):
        first, second = PrefixTree(), PrefixTree()
        first.insert("dog")
        self.assertIs(second.search("dog"), False)
        self.assertIs(second.startsWith("d"), False)

    def test_source_length_limit_and_beyond(self):
        for length in (1, 1000, 10_000):
            with self.subTest(length=length):
                word = "ab" * (length // 2) or "a"
                tree = PrefixTree()
                tree.insert(word)
                self.assertIs(tree.search(word), True)
                self.assertIs(tree.startsWith(word), True)
                self.assertIs(tree.search(word[:-1]), False)
                self.assertIs(tree.startsWith(word[:-1]), True)
                self.assertIs(tree.startsWith(word + "a"), False)

    def test_every_insert_order_gives_the_same_answers(self):
        texts = ["".join(t) for n in range(4) for t in product("ab", repeat=n)]
        for words in product(["a", "b", "ab", "ba", "aba", "abb"], repeat=3):
            tree = PrefixTree()
            for word in words:
                tree.insert(word)
            with self.subTest(words=words):
                self.assertEqual([tree.search(t) for t in texts], [t in words for t in texts])
                self.assertEqual([tree.startsWith(t) for t in texts],
                                 [any(w.startswith(t) for w in words) for t in texts])

    def test_other_characters_are_accepted(self):
        tree = PrefixTree()
        tree.insert("Naïve 1")
        self.assertIs(tree.search("Naïve 1"), True)
        self.assertIs(tree.search("naïve 1"), False)
        self.assertIs(tree.startsWith("Naï"), True)

    def test_bad_input(self):
        tree = PrefixTree()
        for bad in ("", None, 3, ["a"], b"a"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tree.insert(bad)
        self.assertIs(tree.startsWith(""), False)
        for method in (tree.search, tree.startsWith):
            with self.subTest(method=method.__name__), self.assertRaises(ValueError):
                method(None)

    def test_random_against_a_plain_set(self):
        rng = random.Random(208)
        for _ in range(80):
            tree, model = PrefixTree(), set()
            for _ in range(60):
                text = "".join(rng.choice("abc") for _ in range(rng.randint(0, 5)))
                if text and rng.random() < 0.3:
                    tree.insert(text)
                    model.add(text)
                self.assertIs(tree.search(text), text in model)
                self.assertIs(tree.startsWith(text), any(w.startswith(text) for w in model))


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

    def test_letter_counts_at_the_limit(self):
        # Four equal letters fit in four equal cells, and five do not.
        self.assertEqual(find_words_in_grid(["aa", "aa"], ["aaaaa", "aaaa"]), ["aaaa"])
        # The counts allow the first word, but its letters are in the wrong places.
        self.assertEqual(find_words_in_grid(["aab"], ["aba", "aab", "abb"]), ["aab"])

    def test_every_small_grid_with_every_short_word(self):
        words = ["".join(t) for n in range(1, 5) for t in product("ab", repeat=n)]
        for cells in product("ab", repeat=6):
            text = "".join(cells)
            for grid in ([text[:3], text[3:]], [text[:2], text[2:4], text[4:]]):
                for diagonal in (False, True):
                    expected = [w for w in words if brute_word(grid, w, diagonal)]
                    with self.subTest(grid=grid, diagonal=diagonal):
                        self.assertEqual(find_words_in_grid(grid, words, diagonal), expected)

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

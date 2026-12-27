"""Tests for i012: prefix search and autocomplete."""
import random
import unittest

from solution import (
    AutocompleteSystem,
    FirstIndexLookup,
    TopSuggester,
    WordSuggester,
    first_indices_with_prefix,
)

PIN_WORDS = ["pin", "pinboard", "pine", "board"]
SENTENCES = ["red shoes", "red sofa", "recipes", "rug"]
TIMES = [5, 3, 5, 2]


def random_word(rng, alphabet="ab", longest=5):
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(1, longest)))


def brute_ranked(totals, prefix, limit):
    """Filter and sort every stored word again."""
    pool = [w for w in totals if w[: len(prefix)] == prefix]
    return sorted(pool, key=lambda w: (-totals[w], w))[:limit]


def type_text(system, text):
    return [system.input(char) for char in text]


def lookup_all(words, prefixes):
    lookup = FirstIndexLookup(words)
    return [lookup.first_index(prefix) for prefix in prefixes]


FIRST_INDEX_SOLVERS = [first_indices_with_prefix, lookup_all]


class WordSuggesterTests(unittest.TestCase):
    def test_examples(self):
        words = WordSuggester(PIN_WORDS)
        self.assertEqual(words.suggest("pin"), ["pin", "pinboard", "pine"])
        self.assertEqual(words.suggest("bo"), ["board"])
        self.assertEqual(words.suggest("pint"), [])

    def test_search_needs_a_full_word(self):
        words = WordSuggester(PIN_WORDS)
        self.assertTrue(words.search("pin"))
        self.assertTrue(words.search("pinboard"))
        self.assertFalse(words.search("pinb"))
        self.assertFalse(words.search("pins"))
        self.assertFalse(words.search(""))

    def test_starts_with(self):
        words = WordSuggester(PIN_WORDS)
        for prefix in ["p", "pinb", "pine", ""]:
            self.assertTrue(words.starts_with(prefix), prefix)
        for prefix in ["x", "in", "pines"]:
            self.assertFalse(words.starts_with(prefix), prefix)

    def test_empty_dictionary(self):
        words = WordSuggester()
        self.assertEqual(words.suggest(""), [])
        self.assertEqual(words.suggest("a"), [])
        self.assertFalse(words.starts_with(""))
        self.assertFalse(words.search("a"))

    def test_empty_prefix_returns_all_words(self):
        self.assertEqual(
            WordSuggester(PIN_WORDS).suggest(""), ["board", "pin", "pinboard", "pine"]
        )

    def test_two_dictionaries_share_nothing(self):
        first, second = WordSuggester(["a"]), WordSuggester(["b"])
        self.assertEqual(first.suggest(""), ["a"])
        self.assertEqual(second.suggest(""), ["b"])

    def test_repeated_word_is_kept_once(self):
        words = WordSuggester(["a", "a"])
        words.insert("a")
        self.assertEqual(words.suggest("a"), ["a"])

    def test_insert_after_a_query(self):
        words = WordSuggester(["ab"])
        self.assertEqual(words.suggest("a"), ["ab"])
        words.insert("a")
        self.assertEqual(words.suggest("a"), ["a", "ab"])

    def test_other_characters_use_character_code_order(self):
        self.assertEqual(
            WordSuggester(["a\u00e9", "ab", "aB", "a b", "a1"]).suggest("a"),
            ["a b", "a1", "aB", "ab", "a\u00e9"],
        )

    def test_very_long_word(self):
        long_word = "x" * 5000
        words = WordSuggester([long_word, "x"])
        self.assertEqual(words.suggest("x"), ["x", long_word])

    def test_result_is_a_new_list(self):
        words = WordSuggester(["a"])
        words.suggest("a").append("junk")
        self.assertEqual(words.suggest("a"), ["a"])

    def test_empty_word_is_rejected(self):
        with self.assertRaises(ValueError):
            WordSuggester(["a", ""])
        with self.assertRaises(ValueError):
            WordSuggester([["a", "b"]])
        words = WordSuggester()
        with self.assertRaises(ValueError):
            words.insert("")
        self.assertEqual(words.suggest(""), [])

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(300):
            pool = [random_word(rng, "abc") for _ in range(rng.randint(0, 15))]
            words = WordSuggester(pool)
            for prefix in ["", "a", "b", "ca"] + [random_word(rng, "abc") for _ in range(5)]:
                want = sorted({w for w in pool if w[: len(prefix)] == prefix})
                self.assertEqual(words.suggest(prefix), want)
                self.assertEqual(words.starts_with(prefix), bool(want))
                self.assertEqual(words.search(prefix), prefix in pool)


class FirstIndexTests(unittest.TestCase):
    def check(self, words, prefixes, expected):
        for solver in FIRST_INDEX_SOLVERS:
            with self.subTest(solver=solver.__name__):
                self.assertEqual(solver(words, prefixes), expected)

    def test_source_example(self):
        self.check(["a", "apple", "appz", "b"], ["ap"], [1])

    def test_added_example(self):
        self.check(["b", "apple", "ape", "apple"], ["ap", "ape", "c", "b"], [1, 2, -1, 0])

    def test_list_order_wins_over_alphabetical_order(self):
        self.check(["zb", "az", "ab", "za"], ["a", "z", "ab"], [1, 0, 2])

    def test_prefix_longer_than_the_word(self):
        self.check(["ap"], ["app", "ap"], [-1, 0])

    def test_text_in_the_middle_is_not_a_prefix(self):
        self.check(["xap", "ap"], ["ap"], [1])

    def test_empty_prefix_and_empty_lists(self):
        self.check(["q", "a"], [""], [0])
        self.check([], ["", "a"], [-1, -1])
        self.check(["a"], [], [])

    def test_repeated_prefix_gets_an_answer_each_time(self):
        self.check(["b", "a"], ["a", "a"], [1, 1])

    def test_empty_word_is_rejected(self):
        for solver in FIRST_INDEX_SOLVERS:
            with self.subTest(solver=solver.__name__), self.assertRaises(ValueError):
                solver(["a", ""], ["a"])

    def test_random_against_brute_force(self):
        rng = random.Random(34)
        for _ in range(300):
            words = [random_word(rng) for _ in range(rng.randint(0, 12))]
            prefixes = [""] + [random_word(rng) for _ in range(8)]
            want = []
            for prefix in prefixes:
                hits = [i for i, w in enumerate(words) if w[: len(prefix)] == prefix]
                want.append(min(hits) if hits else -1)
            self.check(words, prefixes, want)


class TopSuggesterTests(unittest.TestCase):
    def test_ranking_and_ties(self):
        top = TopSuggester()
        for word, frequency in [("ad", 1), ("ac", 2), ("ab", 2), ("aa", 1), ("b", 9)]:
            top.insert(word, frequency)
        self.assertEqual(top.suggest("a"), ["ab", "ac", "aa"])
        self.assertEqual(top.suggest(""), ["b", "ab", "ac"])
        self.assertEqual(top.suggest("ad"), ["ad"])
        self.assertEqual(top.suggest("ax"), [])
        self.assertEqual(top.suggest("add"), [])

    def test_insert_adds_to_the_total(self):
        top = TopSuggester(1)
        top.insert("ab", 3)
        top.insert("ac", 2)
        self.assertEqual(top.suggest("a"), ["ab"])
        top.insert("ac")  # 3 against 3, so alphabetical order decides.
        self.assertEqual(top.suggest("a"), ["ab"])
        top.insert("ac")
        self.assertEqual(top.suggest("a"), ["ac"])
        top.insert("ab", 1)
        self.assertEqual(top.suggest("a"), ["ab"])

    def test_word_is_listed_once(self):
        top = TopSuggester()
        top.insert("a")
        top.insert("a")
        self.assertEqual(top.suggest("a"), ["a"])

    def test_result_is_a_copy(self):
        top = TopSuggester()
        top.insert("a")
        top.suggest("a").clear()
        self.assertEqual(top.suggest("a"), ["a"])

    def test_empty_store(self):
        self.assertEqual(TopSuggester().suggest(""), [])

    def test_bad_input_changes_nothing(self):
        for limit in (0, -1, 1.5, True, None):
            with self.assertRaises(ValueError):
                TopSuggester(limit)
        top = TopSuggester()
        top.insert("a", 1)
        top.insert("ab", 1)
        for word, frequency in [("", 1), ("ab", 0), ("ab", -5), ("ab", 1.5), ("ab", True), (5, 1), (["z"], 1)]:
            with self.assertRaises(ValueError):
                top.insert(word, frequency)
        self.assertEqual(top.suggest(""), ["a", "ab"])

    def test_random_against_brute_force(self):
        rng = random.Random(56)
        for _ in range(150):
            limit = rng.randint(1, 4)
            top, totals = TopSuggester(limit), {}
            for _ in range(25):
                word, frequency = random_word(rng, longest=4), rng.randint(1, 3)
                top.insert(word, frequency)
                totals[word] = totals.get(word, 0) + frequency
                for prefix in ["", word[:1], word, random_word(rng, longest=4)]:
                    self.assertEqual(top.suggest(prefix), brute_ranked(totals, prefix, limit))


class AutocompleteSystemTests(unittest.TestCase):
    def test_example(self):
        system = AutocompleteSystem(SENTENCES, TIMES)
        self.assertEqual(
            type_text(system, "red#"),
            [
                ["recipes", "red shoes", "red sofa"],
                ["recipes", "red shoes", "red sofa"],
                ["red shoes", "red sofa"],
                [],
            ],
        )
        self.assertEqual(type_text(system, "red")[-1], ["red shoes", "red sofa", "red"])

    def test_commit_changes_the_ranking(self):
        system = AutocompleteSystem(["ab", "ac"], [2, 1])
        self.assertEqual(system.input("a"), ["ab", "ac"])
        type_text(system, "c#")
        self.assertEqual(system.input("a"), ["ab", "ac"])  # A tie at 2.
        type_text(system, "c#")
        self.assertEqual(system.input("a"), ["ac", "ab"])

    def test_new_sentence_pushes_out_the_last_one(self):
        system = AutocompleteSystem(["ab", "ac", "ad"], [1, 1, 1])
        type_text(system, "aa#")
        self.assertEqual(system.input("a"), ["aa", "ab", "ac"])

    def test_pair_order_has_no_effect(self):
        rng = random.Random(78)
        pairs = [("aa", 2), ("ab", 2), ("ac", 2), ("ad", 2), ("a", 1), ("b", 7), ("aa", 1)]
        want = None
        for _ in range(30):
            rng.shuffle(pairs)
            system = AutocompleteSystem([p[0] for p in pairs], [p[1] for p in pairs])
            got = type_text(system, "ac#a#b")
            want = got if want is None else want
            self.assertEqual(got, want)
        self.assertEqual(want[0], ["aa", "ab", "ac"])

    def test_repeated_sentences_add_their_times(self):
        system = AutocompleteSystem(["ab", "ac", "ab"], [2, 3, 2])
        self.assertEqual(system.input("a"), ["ab", "ac"])

    def test_miss_stays_empty_and_is_still_saved(self):
        system = AutocompleteSystem(["ab", "b"], [1, 1])
        self.assertEqual(type_text(system, "axb#"), [["ab"], [], [], []])
        self.assertEqual(type_text(system, "axb"), [["ab", "axb"], ["axb"], ["axb"]])

    def test_empty_commit_saves_nothing(self):
        system = AutocompleteSystem([], [])
        self.assertEqual(type_text(system, "##a#a"), [[], [], [], [], ["a"]])

    def test_word_pushed_out_can_come_back(self):
        system = AutocompleteSystem(["aa", "ab", "ac", "ad"], [2, 2, 2, 1])
        self.assertEqual(system.input("a"), ["aa", "ab", "ac"])
        self.assertEqual(type_text(system, "d#a")[-1], ["aa", "ab", "ac"])  # All tie at 2.
        self.assertEqual(type_text(system, "d#a")[-1], ["ad", "aa", "ab"])

    def test_very_long_sentence(self):
        system = AutocompleteSystem([], [])
        type_text(system, "x" * 3000 + "#")
        self.assertEqual(system.input("x"), ["x" * 3000])

    def test_unfinished_text_is_not_saved(self):
        system = AutocompleteSystem(["abc"], [1])
        self.assertEqual(type_text(system, "ab"), [["abc"], ["abc"]])

    def test_other_terminator_and_limit(self):
        system = AutocompleteSystem(["a#", "ab"], [1, 2], limit=1, terminator="\n")
        self.assertEqual(type_text(system, "a#\n"), [["ab"], ["a#"], []])

    def test_result_is_a_copy(self):
        system = AutocompleteSystem(["ab"], [1])
        system.input("a").clear()
        type_text(system, "#")
        self.assertEqual(system.input("a"), ["a", "ab"])

    def test_bad_arguments(self):
        bad = [
            (["a"], [], {}),
            (["a"], [1, 2], {}),
            ([""], [1], {}),
            (["a"], [0], {}),
            (["a"], [-1], {}),
            (["a#b"], [1], {}),
            (["a"], [True], {}),
            ([5], [1], {}),
            (["a"], [1], {"limit": 0}),
            (["a"], [1], {"limit": 2.0}),
            (["a"], [1], {"terminator": None}),
            (["a"], [1], {"terminator": ""}),
            (["a"], [1], {"terminator": "##"}),
        ]
        for sentences, times, options in bad:
            with self.subTest(sentences=sentences, times=times, options=options):
                with self.assertRaises(ValueError):
                    AutocompleteSystem(sentences, times, **options)

    def test_bad_character_changes_nothing(self):
        system = AutocompleteSystem(["ab"], [1])
        system.input("a")
        for char in ("", "bc", None, 7, ["b"]):
            with self.assertRaises(ValueError):
                system.input(char)
        self.assertEqual(system.input("b"), ["ab"])

    def test_random_against_brute_force(self):
        rng = random.Random(90)
        for _ in range(150):
            sentences = [random_word(rng, "ab ") for _ in range(rng.randint(0, 8))]
            times = [rng.randint(1, 3) for _ in sentences]
            limit = rng.randint(1, 4)
            system = AutocompleteSystem(sentences, times, limit)
            totals, typed = {}, ""
            for sentence, count in zip(sentences, times):
                totals[sentence] = totals.get(sentence, 0) + count
            for _ in range(60):
                char = rng.choice("aab ##")
                got = system.input(char)
                if char == "#":
                    if typed:
                        totals[typed] = totals.get(typed, 0) + 1
                    typed = ""
                    self.assertEqual(got, [])
                else:
                    typed += char
                    self.assertEqual(got, brute_ranked(totals, typed, limit))


if __name__ == "__main__":
    unittest.main()

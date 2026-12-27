"""Tests for x013. Run with: practicebank test x013 --target solution"""

import random
import unittest
from collections import Counter

from solution import DocumentSearch, search_documents

FOX = "the quick brown fox"
COW = "the slow brown cow"
BE = "to be or not to be that is the question"
BAR = "bar foo bar barfoo"
DOCS = [FOX, COW, BE, BAR]


def slow_starts(document, phrase):
    """Compare the phrase with every window of the document."""
    words = document.lower().split()
    target = phrase.lower().split()
    return [
        i for i in range(len(words) - len(target) + 1)
        if words[i:i + len(target)] == target
    ]


def slow_in_order(document, phrase):
    """Longest-common-subsequence table, with no greedy choice."""
    a, b = document.lower().split(), phrase.lower().split()
    row = [0] * (len(b) + 1)
    for x in a:
        new = [0]
        for j, y in enumerate(b):
            new.append(row[j] + 1 if x == y else max(row[j + 1], new[j]))
        row = new
    return row[-1] == len(b)


def slow_all_words(document, phrase):
    return not (Counter(phrase.lower().split()) - Counter(document.lower().split()))


class SourceExamples(unittest.TestCase):
    def test_one_word(self):
        self.assertEqual(search_documents(DOCS, "brown"), [FOX, COW])

    def test_two_words(self):
        self.assertEqual(search_documents(DOCS, "slow brown"), [COW])

    def test_disputed_examples_under_the_written_rule(self):
        self.assertEqual(search_documents(DOCS, "the cow"), [])
        self.assertEqual(search_documents(DOCS, "bar bar"), [])

    def test_printed_outputs_under_both_looser_rules(self):
        engine = DocumentSearch(DOCS)
        for rule in (engine.search_in_order, engine.search_all_words):
            with self.subTest(rule=rule.__name__):
                self.assertEqual(rule("brown"), [FOX, COW])
                self.assertEqual(rule("slow brown"), [COW])
                self.assertEqual(rule("the cow"), [COW])
                self.assertEqual(rule("bar bar"), [BAR])


class PhraseRules(unittest.TestCase):
    def test_own_examples(self):
        self.assertEqual(search_documents(DOCS, "To BE"), [BE])
        self.assertEqual(search_documents(DOCS, "brown slow"), [])
        self.assertEqual(search_documents(DOCS, "foo"), [BAR])
        self.assertEqual(search_documents(DOCS, "zebra"), [])

    def test_original_text_is_returned_unchanged(self):
        text = "  The\tQuick \n Brown "
        self.assertEqual(search_documents([text], "quick BROWN"), [text])

    def test_phrase_spacing_is_ignored(self):
        self.assertEqual(search_documents(DOCS, "  slow   brown "), [COW])

    def test_whole_words_only(self):
        self.assertEqual(search_documents(["barfoo", "bar-foo"], "bar"), [])

    def test_punctuation_is_part_of_the_word(self):
        self.assertEqual(search_documents(["stop, now"], "stop now"), [])
        self.assertEqual(search_documents(["stop, now"], "stop, now"), ["stop, now"])

    def test_match_at_both_ends_and_whole_document(self):
        for phrase in ("a b", "c d", "a b c d", "a", "d"):
            with self.subTest(phrase=phrase):
                self.assertEqual(search_documents(["a b c d"], phrase), ["a b c d"])

    def test_phrase_longer_than_document(self):
        self.assertEqual(search_documents(["a b", "a"], "a b a"), [])
        self.assertEqual(search_documents(["a"], "a a"), [])

    def test_phrase_does_not_cross_documents(self):
        self.assertEqual(search_documents(["a b", "c d"], "b c"), [])

    def test_phrase_does_not_wrap_around(self):
        self.assertEqual(search_documents(["b c a"], "a b"), [])

    def test_repeated_words(self):
        self.assertEqual(search_documents(["a b a a b"], "a a b"), ["a b a a b"])
        self.assertEqual(search_documents(["a b a b"], "a a b"), [])

    def test_equal_documents_are_all_returned(self):
        self.assertEqual(search_documents(["x y", "z", "x y"], "x"), ["x y", "x y"])

    def test_empty_inputs(self):
        self.assertEqual(search_documents([], "a"), [])
        self.assertEqual(search_documents(["", "  "], "a"), [])

    def test_non_ascii_words(self):
        self.assertEqual(search_documents(["Ünder Straße"], "ünder STRASSE"),
                         ["Ünder Straße"])

    def test_bad_inputs(self):
        for phrase in ("", " \t\n", None, 7, ["a"]):
            with self.subTest(phrase=phrase), self.assertRaises(ValueError):
                search_documents(DOCS, phrase)
        with self.assertRaises(ValueError):
            search_documents([], "")
        with self.assertRaises(ValueError):
            search_documents("one string", "one")
        with self.assertRaises(ValueError):
            search_documents(["a", None], "a")


class Adversarial(unittest.TestCase):
    def test_rare_word_too_close_to_the_start(self):
        # The rare word sits before the place where the phrase would need it.
        for text in ("r a a a", "a r a a", "a a r x a a a"):
            with self.subTest(text=text):
                self.assertEqual(search_documents([text], "a a a r"), [])
        self.assertEqual(search_documents(["r a a a r"], "a a a r"), ["r a a a r"])

    def test_same_word_twice_with_tied_counts(self):
        engine = DocumentSearch(["a b a", "b a b", "a b", "a b a b a"])
        self.assertEqual(engine.find_phrase("a b a"), {0: [0], 3: [0, 2]})
        self.assertEqual(engine.find_phrase("b a b"), {1: [0], 3: [1]})

    def test_words_that_look_like_numbers_or_patterns(self):
        docs = ["0 -1 .* x", "00 -1", "0 - 1"]
        self.assertEqual(search_documents(docs, "0 -1"), [docs[0]])
        self.assertEqual(search_documents(docs, ".*"), [docs[0]])

    def test_longest_repeated_document(self):
        text = "a " * 999 + "b"
        engine = DocumentSearch([text, "a " * 1000])
        self.assertEqual(engine.find_phrase("a " * 19 + "b"), {0: [980]})
        self.assertEqual(len(engine.find_phrase("a " * 20)[1]), 981)


class EngineRules(unittest.TestCase):
    def test_find_phrase_positions(self):
        engine = DocumentSearch(DOCS)
        self.assertEqual(engine.find_phrase("to be"), {2: [0, 4]})
        self.assertEqual(engine.find_phrase("the"), {0: [0], 1: [0], 2: [8]})
        self.assertEqual(engine.find_phrase("the cow"), {})

    def test_find_phrase_overlapping(self):
        self.assertEqual(DocumentSearch(["a A a a"]).find_phrase("a a"), {0: [0, 1, 2]})

    def test_in_order_needs_separate_occurrences(self):
        engine = DocumentSearch(["a b", "a b a", "b a"])
        self.assertEqual(engine.search_in_order("a a"), ["a b a"])
        self.assertEqual(engine.search_in_order("a b"), ["a b", "a b a"])

    def test_all_words_counts_repeats(self):
        engine = DocumentSearch(["a b", "b a a", "b"])
        self.assertEqual(engine.search_all_words("a b"), ["a b", "b a a"])
        self.assertEqual(engine.search_all_words("a b a"), ["b a a"])

    def test_every_search_rejects_an_empty_phrase(self):
        engine = DocumentSearch(DOCS)
        for method in (engine.search, engine.find_phrase,
                       engine.search_in_order, engine.search_all_words):
            with self.subTest(method=method.__name__), self.assertRaises(ValueError):
                method(" ")

    def test_failed_search_leaves_no_trace(self):
        engine = DocumentSearch(["a"])
        self.assertEqual(engine.search("z"), [])
        self.assertEqual(engine.search("z a"), [])
        self.assertEqual(engine.add("z a"), 1)
        self.assertEqual(engine.search("z a"), ["z a"])

    def test_add_and_remove(self):
        engine = DocumentSearch()
        self.assertEqual(engine.add("a b"), 0)
        self.assertEqual(engine.add("b a b"), 1)
        engine.remove(0)
        self.assertEqual(engine.search("a b"), ["b a b"])
        self.assertEqual(engine.add("a b"), 2)
        self.assertEqual(engine.find_phrase("a b"), {1: [1], 2: [0]})
        engine.remove(1)
        engine.remove(2)
        self.assertEqual(engine.search("a"), [])

    def test_remove_rejects_bad_ids(self):
        engine = DocumentSearch(["a", "b"])
        for bad in (-1, 2, True, "0", None, 0.0):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                engine.remove(bad)
        engine.remove(0)
        with self.assertRaises(ValueError):
            engine.remove(0)
        self.assertEqual(engine.search("b"), ["b"])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(1500):
            letters = "aAbBc"[: rng.randint(2, 5)]
            docs = [
                " ".join(rng.choice(letters) for _ in range(rng.randint(0, 9)))
                for _ in range(rng.randint(0, 6))
            ]
            phrase = " ".join(rng.choice(letters) for _ in range(rng.randint(1, 4)))
            engine = DocumentSearch(docs)
            alive = dict(enumerate(docs))
            for doc_id in list(alive):
                if rng.random() < 0.2:
                    engine.remove(doc_id)
                    del alive[doc_id]
            starts = {d: slow_starts(t, phrase) for d, t in alive.items()}
            with self.subTest(docs=docs, phrase=phrase, alive=list(alive)):
                self.assertEqual(engine.search(phrase),
                                 [t for d, t in alive.items() if starts[d]])
                self.assertEqual(engine.find_phrase(phrase),
                                 {d: s for d, s in starts.items() if s})
                self.assertEqual(engine.search_in_order(phrase),
                                 [t for t in alive.values() if slow_in_order(t, phrase)])
                self.assertEqual(engine.search_all_words(phrase),
                                 [t for t in alive.values() if slow_all_words(t, phrase)])
                self.assertEqual(search_documents(docs, phrase),
                                 [t for t in docs if slow_starts(t, phrase)])

    def test_larger_input(self):
        rng = random.Random(31)
        docs = [
            " ".join(f"w{rng.randrange(300)}" for _ in range(100)) for _ in range(2000)
        ]
        engine = DocumentSearch(docs)
        for doc_id in rng.sample(range(2000), 20):
            words = docs[doc_id].split()
            start = rng.randrange(98)
            phrase = " ".join(words[start:start + 3])
            self.assertEqual(engine.search(phrase),
                             [d for d in docs if slow_starts(d, phrase)])


if __name__ == "__main__":
    unittest.main()

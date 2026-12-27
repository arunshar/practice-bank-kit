"""Tests for f059. Every input here is ours, because the source shows none."""
import random
import re
import unittest
from collections import Counter

from solution import (
    DocumentSearcher,
    all_shortest_spans,
    analyze_document,
    count_targets,
    covers_targets,
    fewest_words_span,
    shortest_excerpt_span,
    split_words,
)

CATS = "The cat saw a dog. The dog, the CAT: friends!"


def text_of(document, span):
    return None if span is None else document[span[0]:span[1]]


def brute_windows(document, targets):
    """List (start, end, words inside) of every covering word range (ASCII)."""
    found = [
        (m.group().lower(), m.start(), m.end())
        for m in re.finditer(r"[A-Za-z0-9]+(?:['-][A-Za-z0-9]+)*", document)
    ]
    need = Counter(t.lower() for t in targets)
    result = []
    for i in range(len(found)):
        for j in range(i, len(found)):
            inside = Counter(word for word, _, _ in found[i:j + 1])
            if all(inside[w] >= n for w, n in need.items()):
                result.append((found[i][1], found[j][2], j - i + 1))
    return result


class Examples(unittest.TestCase):
    def test_example_1_multiplicity(self):
        report = analyze_document(CATS, ["the", "cat", "the"])
        self.assertTrue(report.covered)
        self.assertEqual(report.counts, {"the": 3, "cat": 2})
        self.assertEqual(report.excerpt, "The dog, the CAT")
        self.assertEqual(
            shortest_excerpt_span(CATS, ["the", "cat", "the"]), (19, 35))

    def test_example_2_not_covered(self):
        report = analyze_document("One fish, two fish.", ["fish"] * 3)
        self.assertEqual(report, (False, {"fish": 2}, None))
        self.assertIsNone(
            shortest_excerpt_span("One fish, two fish.", ["fish"] * 3))

    def test_example_3_joined_words(self):
        document = "I don't know a well-known way; you don't, well, know?"
        report = analyze_document(document, ["know", "DON'T"])
        self.assertEqual(report.counts, {"know": 2, "don't": 2})
        self.assertEqual(report.excerpt, "don't know")

    def test_example_4_words_against_characters(self):
        document = "red extraordinarily blue; red a b blue"
        targets = ["red", "blue"]
        self.assertEqual(
            text_of(document, shortest_excerpt_span(document, targets)),
            "blue; red")
        document = "red extraordinarily blue . . . . . . . . . . . . red a b blue"
        self.assertEqual(
            text_of(document, shortest_excerpt_span(document, targets)),
            "red a b blue")
        self.assertEqual(
            text_of(document, fewest_words_span(document, targets)),
            "blue . . . . . . . . . . . . red")

    def test_example_5_all_ties(self):
        self.assertEqual(all_shortest_spans("a b a", ["a", "b"]),
                         [(0, 3), (2, 5)])


class Normalization(unittest.TestCase):
    def test_offsets_and_index(self):
        self.assertEqual(
            [tuple(w) for w in split_words("  Hi, (you)!")],
            [("hi", 2, 4, 0), ("you", 7, 10, 1)])

    def words(self, document):
        return [w.text for w in split_words(document)]

    def test_joiners(self):
        self.assertEqual(self.words("'tis well- known rock'n'roll"),
                         ["tis", "well", "known", "rock'n'roll"])
        self.assertEqual(self.words("a--b c-'d dogs' -"),
                         ["a", "b", "c", "d", "dogs"])
        self.assertEqual(self.words("don\u2019t well\u2011known"),
                         ["don't", "well-known"])

    def test_other_punctuation_splits(self):
        self.assertEqual(self.words("end.Start 3.14 a_b x\u2014y 1\u20132"),
                         ["end", "start", "3", "14", "a", "b", "x", "y",
                          "1", "2"])

    def test_accents_and_case(self):
        # The same accented word, stored with one or with two code points.
        document = "CAFE\u0301s, caf\u00e9s"
        self.assertEqual(count_targets(document, ["caf\u00e9s"]),
                         {"caf\u00e9s": 2})
        self.assertEqual(split_words(document)[0].end, 6)
        # Case folding changes the length, but offsets stay original.
        document = "x Stra\u00dfe y"
        self.assertEqual(shortest_excerpt_span(document, ["STRASSE"]), (2, 8))

    def test_equal_words_with_different_code_points(self):
        # One small Greek letter with two accents, and its capital form, which
        # needs two code points. Case folding alone leaves them different.
        self.assertEqual(count_targets("\u0390 \u03aa\u0301", ["\u0390"]),
                         {"\u0390": 2})

    def test_accent_without_a_letter_before_it(self):
        self.assertEqual([tuple(w) for w in split_words("\u0301a \u0301")],
                         [("a", 1, 2, 0)])

    def test_digits_of_other_scripts(self):
        # These are word characters, but they do not equal the ASCII digits.
        self.assertEqual(count_targets("\u0661\u0662 12", ["12", "\u0661\u0662"]),
                         {"12": 1, "\u0661\u0662": 1})

    def test_part_of_a_word_is_no_match(self):
        self.assertFalse(covers_targets("concatenate cat's", ["cat"]))


class EdgeCases(unittest.TestCase):
    def test_no_targets(self):
        for document in ("", "some text"):
            self.assertEqual(analyze_document(document, []), (True, {}, ""))
            self.assertEqual(shortest_excerpt_span(document, []), (0, 0))
            self.assertEqual(fewest_words_span(document, []), (0, 0))
            self.assertEqual(all_shortest_spans(document, []), [(0, 0)])

    def test_no_words(self):
        for document in ("", "?! ..."):
            self.assertEqual(analyze_document(document, ["a"]),
                             (False, {"a": 0}, None))
            self.assertEqual(all_shortest_spans(document, ["a"]), [])
            self.assertIsNone(fewest_words_span(document, ["a"]))

    def test_exact_multiplicity_is_enough(self):
        self.assertTrue(covers_targets("a, a", ["a", "A"]))
        self.assertFalse(covers_targets("a, a", ["a", "A", "a."]))
        self.assertEqual(shortest_excerpt_span("a, a", ["a", "A"]), (0, 4))

    def test_single_word(self):
        self.assertEqual(shortest_excerpt_span("(Hello!)", ["hello"]), (1, 6))

    def test_targets_are_normalized_and_ordered(self):
        self.assertEqual(
            list(count_targets("b a", ["Zed!", "'b'", "a", "B"]).items()),
            [("zed", 0), ("b", 1), ("a", 1)])

    def test_leftmost_tie(self):
        self.assertEqual(shortest_excerpt_span("a b a b", ["a", "b"]), (0, 3))
        self.assertEqual(fewest_words_span("a xx b b a", ["a", "b"]), (7, 10))
        self.assertEqual(fewest_words_span("a ... b a", ["a", "b"]), (0, 7))

    def test_bad_targets(self):
        calls = (count_targets, covers_targets, shortest_excerpt_span,
                 analyze_document, fewest_words_span, all_shortest_spans,
                 lambda d, t: DocumentSearcher(d).analyze(t))
        for bad in (["a", ""], ["?!"], ["new york"], ["3.14"], "a",
                    [None], [5], [b"a"], [["a"]], b"a"):
            for call in calls:
                with self.assertRaises(ValueError):
                    call("a b", bad)

    def test_inputs_are_not_changed(self):
        targets = ["B", "a"]
        analyze_document("a b", targets)
        self.assertEqual(targets, ["B", "a"])


class Searcher(unittest.TestCase):
    def test_queries_are_independent(self):
        searcher = DocumentSearcher(CATS)
        for targets in (["the", "cat"], ["dog"] * 2, ["dog"] * 3, [],
                        ["bird"], ["the", "cat"]):
            self.assertEqual(searcher.analyze(targets),
                             analyze_document(CATS, targets))


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(59)
        vocabulary = ["a", "A", "bb", "Bb", "it's", "x-y", "long", "z"]
        gaps = [" ", ", ", ". ", "; ", " - ", "...", " '", "' "]
        covered = 0
        for _ in range(3000):
            document = rng.choice(["", "(", " "])
            for _ in range(rng.randint(0, 11)):
                document += rng.choice(vocabulary) + rng.choice(gaps)
            targets = [rng.choice(vocabulary)
                       for _ in range(rng.randint(1, 4))]
            windows = brute_windows(document, targets)
            with self.subTest(document=document, targets=targets):
                report = analyze_document(document, targets)
                self.assertEqual(report.covered, bool(windows))
                self.assertEqual(covers_targets(document, targets),
                                 bool(windows))
                self.assertEqual(
                    DocumentSearcher(document).analyze(targets), report)
                if not windows:
                    self.assertIsNone(report.excerpt)
                    self.assertIsNone(fewest_words_span(document, targets))
                    self.assertEqual(all_shortest_spans(document, targets), [])
                    continue
                covered += 1
                size = min(end - start for start, end, _ in windows)
                ties = sorted((start, end) for start, end, _ in windows
                              if end - start == size)
                self.assertEqual(all_shortest_spans(document, targets), ties)
                self.assertEqual(shortest_excerpt_span(document, targets),
                                 ties[0])
                self.assertEqual(report.excerpt, text_of(document, ties[0]))
                fewest = min(words for _, _, words in windows)
                self.assertEqual(
                    fewest_words_span(document, targets),
                    min((s, e) for s, e, w in windows if w == fewest))
        self.assertGreater(covered, 500)

    def test_large_input(self):
        document = "a, " * 60000 + "b"
        self.assertEqual(shortest_excerpt_span(document, ["b", "a", "a"]),
                         (len(document) - 7, len(document)))


if __name__ == "__main__":
    unittest.main()

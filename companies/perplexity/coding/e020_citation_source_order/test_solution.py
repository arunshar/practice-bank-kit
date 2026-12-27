"""Tests for e020. The brute force below reads the text one character at a time."""
import random
import unittest

from solution import extract_citations, renumber_citations, reorder_sources

PARAGRAPHS = ["A[2] B[1]", "C[2] D[3]"]
SOURCES = ["src1", "src2", "src2", "src3"]
DIGITS = "0123456789"


def brute_tokens(text):
    """Split text into plain characters (str) and citation numbers (int)."""
    out, i = [], 0
    while i < len(text):
        if text[i] == "[":
            j = i + 1
            while j < len(text) and text[j] in DIGITS:
                j += 1
            if j > i + 1 and j < len(text) and text[j] == "]":
                out.append(int(text[i + 1:j]))
                i = j + 1
                continue
        out.append(text[i])
        i += 1
    return out


def brute(paragraphs, sources, base):
    numbers = [t for p in paragraphs for t in brute_tokens(p) if isinstance(t, int)]
    if any(n - base < 0 or n - base >= len(sources) for n in numbers):
        return numbers, None
    new_sources = []
    for n in numbers:
        if sources[n - base] not in new_sources:
            new_sources.append(sources[n - base])
    mapping = {n: new_sources.index(sources[n - base]) + base for n in numbers}
    texts = ["".join(f"[{mapping[t]}]" if isinstance(t, int) else t for t in brute_tokens(p))
             for p in paragraphs]
    return numbers, (texts, new_sources, mapping)


class SourceExamples(unittest.TestCase):
    def test_all_appearances(self):
        self.assertEqual(extract_citations(PARAGRAPHS), [2, 1, 2, 3])

    def test_unique_keeps_first_appearance(self):
        self.assertEqual(extract_citations(PARAGRAPHS, unique=True), [2, 1, 3])

    def test_sources_one_based_by_default(self):
        self.assertEqual(reorder_sources(PARAGRAPHS, SOURCES), ["src2", "src1"])

    def test_sources_zero_based(self):
        self.assertEqual(reorder_sources(PARAGRAPHS, SOURCES, base=0), ["src2", "src3"])

    def test_empty(self):
        self.assertEqual(extract_citations([]), [])
        self.assertEqual(reorder_sources([], []), [])
        self.assertEqual(renumber_citations([], []), ([], [], {}))


class Rules(unittest.TestCase):
    def test_renumber_example(self):
        self.assertEqual(
            renumber_citations(PARAGRAPHS, SOURCES),
            (["A[1] B[2]", "C[1] D[1]"], ["src2", "src1"], {2: 1, 1: 2, 3: 1}))

    def test_renumber_zero_based(self):
        self.assertEqual(
            renumber_citations(PARAGRAPHS, SOURCES, base=0),
            (["A[0] B[0]", "C[0] D[1]"], ["src2", "src3"], {2: 0, 1: 0, 3: 1}))

    def test_swap_is_not_applied_twice(self):
        self.assertEqual(renumber_citations(["[2][1][2]"], ["a", "b"])[0], ["[1][2][1]"])

    def test_look_alikes(self):
        text = "x[a] y[] z[ 1] w[-1] v[1, 2] [[3]][4][05] [6 ] [7"
        self.assertEqual(extract_citations([text]), [3, 4, 5])

    def test_non_ascii_digits_are_text(self):
        text = "[\u0661] [\uff12] [\u00b3]"
        self.assertEqual(extract_citations([text]), [])
        self.assertEqual(renumber_citations([text], [])[0], [text])

    def test_marker_does_not_cross_paragraphs(self):
        self.assertEqual(extract_citations(["x[", "1]", "[1", "]"]), [])

    def test_multi_digit_and_leading_zero(self):
        sources = [f"s{i}" for i in range(1, 13)]
        texts, new_sources, mapping = renumber_citations(["[12] [012] [1]"], sources)
        self.assertEqual(texts, ["[1] [1] [2]"])
        self.assertEqual(new_sources, ["s12", "s1"])
        self.assertEqual(mapping, {12: 1, 1: 2})

    def test_equality_is_exact(self):
        self.assertEqual(reorder_sources(["[1][2][3]"], ["a", "A", "a "]), ["a", "A", "a "])

    def test_uncited_sources_are_dropped(self):
        self.assertEqual(reorder_sources(["no marks"], ["a", "b"]), [])
        self.assertEqual(reorder_sources(["[2]"], ["a", "b", "c"]), ["b"])

    def test_edges_of_the_range(self):
        self.assertEqual(reorder_sources(["[2][1]"], ["a", "b"]), ["b", "a"])
        self.assertEqual(reorder_sources(["[1][0]"], ["a", "b"], base=0), ["b", "a"])

    def test_bad_numbers_raise(self):
        cases = [("[0]", 1), ("[3]", 1), ("[2]", 0), ("[99]", 0)]
        for text, base in cases:
            for function in (reorder_sources, renumber_citations):
                with self.subTest(text=text, base=base, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([text], ["a", "b"], base=base)

    def test_extract_reports_any_number(self):
        self.assertEqual(extract_citations(["[0] [99]"]), [0, 99])

    def test_bad_base_raises(self):
        for base in (-1, 2, 0.0, 1.0, "1", None):
            for function in (reorder_sources, renumber_citations):
                with self.assertRaises(ValueError):
                    function([], [], base=base)

    def test_new_number_can_be_longer_than_the_old_one(self):
        text = "".join(f"[{n}]" for n in (2, 3, 4, 5, 6, 7, 8, 9, 10, 1))
        texts, new_sources, mapping = renumber_citations([text], list("abcdefghij"))
        self.assertEqual(mapping[1], 10)
        self.assertTrue(texts[0].endswith("[9][10]"))
        self.assertEqual(new_sources, list("bcdefghija"))

    def test_huge_digit_run(self):
        run = "1" * 5000
        self.assertEqual(extract_citations(["[" + run, "[" * 5000]), [])
        with self.assertRaises(ValueError):
            extract_citations(["[" + run + "]"])
        self.assertEqual(extract_citations(["[" + "0" * 4000 + "1]"]), [1])

    def test_inputs_are_not_changed(self):
        paragraphs, sources = list(PARAGRAPHS), list(SOURCES)
        renumber_citations(paragraphs, sources)
        self.assertEqual((paragraphs, sources), (PARAGRAPHS, SOURCES))


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(20)
        pieces = ["[", "]", "a", " ", ",", "-", "0", "1", "2", "3", "\u0661",
                  "[0]", "[1]", "[2]", "[3]", "[4]", "[02]"]
        answered = rejected = 0
        for _ in range(3000):
            paragraphs = ["".join(rng.choices(pieces, k=rng.randint(0, 8)))
                          for _ in range(rng.randint(0, 3))]
            sources = [rng.choice(["a", "b", "c"]) for _ in range(rng.randint(0, 6))]
            base = rng.randint(0, 1)
            numbers, expected = brute(paragraphs, sources, base)
            self.assertEqual(extract_citations(paragraphs), numbers)
            self.assertEqual(extract_citations(paragraphs, unique=True),
                             [n for i, n in enumerate(numbers) if n not in numbers[:i]])
            if expected is None:
                rejected += 1
                with self.assertRaises(ValueError):
                    reorder_sources(paragraphs, sources, base)
                with self.assertRaises(ValueError):
                    renumber_citations(paragraphs, sources, base)
            else:
                answered += 1
                self.assertEqual(reorder_sources(paragraphs, sources, base), expected[1])
                self.assertEqual(renumber_citations(paragraphs, sources, base), expected)
        self.assertGreater(answered, 500)
        self.assertGreater(rejected, 500)


if __name__ == "__main__":
    unittest.main()

"""Tests for t012. Every import comes from the module solution."""

import random
import unittest

from solution import (
    anagram_index,
    anagram_index_ignore_case,
    anagram_index_in_chunks,
    anagram_index_letters_only,
    anagram_index_visible_chars,
    anagram_indices_for_queries,
    find_all_anagram_indices,
    longest_section,
    longest_section_with_reuse,
)


def slow_all(text, query):
    """Sort every window. Works for an empty query too."""
    m, goal = len(query), sorted(query)
    return [i for i in range(len(text) - m + 1) if sorted(text[i:i + m]) == goal]


def slow_first(text, query):
    return next(iter(slow_all(text, query)), -1)


def slow_section(text, query, reuse):
    """Try every section from the longest to the shortest, left to right."""
    for size in range(len(text), 0, -1):
        for start in range(len(text) - size + 1):
            part = text[start:start + size]
            if all(c in query and (reuse or part.count(c) <= query.count(c)) for c in part):
                return (start, start + size)
    return (0, 0)


def random_text(rng, letters, longest):
    return "".join(rng.choice(letters) for _ in range(rng.randint(0, longest)))


class BaseProblem(unittest.TestCase):
    def check(self, cases):
        for text, query, expected in cases:
            with self.subTest(text=text, query=query):
                self.assertEqual(anagram_index(text, query), expected)

    def test_source_examples(self):
        self.check([
            ("databricks", "tad", 0), ("databricks", "atd", 0), ("databricks", "dat", 0),
            ("databricks", "ribkc", 4), ("databricks", "sk", 8),
            ("databricks", "abc", -1), ("databricks", "xyz", -1),
            ("data", "databricks", -1),
            ("databricks", "", 0), ("", "query", -1), ("", "", 0),
            ("a", "a", 0), ("a", "b", -1), ("abc", "c", 2),
            ("abc", "bca", 0), ("abc", "cab", 0),
            ("abcabc", "abc", 0), ("xyzabc", "bca", 3),
        ])

    def test_source_assertions_that_contradict_the_definition(self):
        # The source expects 0 here, but no window of length 3 has a, b and c.
        for text, query in [("aabbcc", "abc"), ("aabbcc", "bca"), ("aaabbbccc", "abc")]:
            with self.subTest(text=text, query=query):
                self.assertEqual(slow_first(text, query), -1)
                self.assertEqual(anagram_index(text, query), -1)

    def test_counts_matter_and_not_only_the_set_of_letters(self):
        self.check([("abbaab", "aab", 2), ("aab", "abb", -1), ("aaab", "aab", 1)])

    def test_exact_characters(self):
        self.check([("Tad", "tad", -1), ("d ta", "tad", -1), ("a b!", "!b", 2), ("007", "70", 1)])

    def test_window_that_fills_the_text_or_misses_by_one(self):
        self.check([("ab", "ba", 0), ("ab", "bab", -1), ("cab", "ba", 1)])

    def test_unicode_code_points(self):
        self.check([("na\u00efve", "\u00efa", 1), ("x\U0001f600y", "y\U0001f600", 1)])

    def test_digits_of_other_scripts_are_plain_characters(self):
        self.check([("x\u0661\u0662", "\u0662\u0661", 1), ("12", "\u0661\u0662", -1)])
        # They are not letters, so the letters-only form skips them.
        self.assertEqual(anagram_index_letters_only("1\u0661a\u0662b", "ba"), 2)

    def test_same_sum_and_same_length_is_not_enough(self):
        # "ad" and "bc" have equal sums of character codes.
        self.check([("bcad", "da", 2), ("bc", "ad", -1), ("a\0b", "b\0", 1)])

    def test_byte_counts_would_give_a_false_match(self):
        text, query = "\u00c0\u0129", "\u00e9\u0100"
        self.assertEqual(sorted(text.encode("utf-8")), sorted(query.encode("utf-8")))
        self.assertEqual(anagram_index(text, query), -1)

    def test_invalid_input(self):
        for text, query in [(None, "a"), ("a", None), (b"abc", "a"), ("abc", b"a"),
                            (["a"], "a"), ("a", 1), (None, "")]:
            with self.subTest(text=text, query=query):
                with self.assertRaises(ValueError):
                    anagram_index(text, query)

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(4000):
            text = random_text(rng, "abc", 14)
            query = random_text(rng, "abcd" if rng.random() < 0.2 else "abc", 6)
            self.assertEqual(anagram_index(text, query), slow_first(text, query), (text, query))

    def test_large_input(self):
        half = 60_000
        # The only match is the last window.
        text = "a" * (2 * half) + "b"
        self.assertEqual(anagram_index(text, "b" + "a" * half), half)


class AllMatches(unittest.TestCase):
    def test_examples(self):
        for text, query, expected in [
            ("abcabc", "abc", [0, 1, 2, 3]), ("databricks", "a", [1, 3]),
            ("aaaa", "aa", [0, 1, 2]), ("aabbcc", "abc", []),
            ("ab", "abc", []), ("ab", "", [0, 1, 2]), ("", "", [0]), ("", "a", []),
        ]:
            with self.subTest(text=text, query=query):
                self.assertEqual(find_all_anagram_indices(text, query), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(438)
        for _ in range(2000):
            text, query = random_text(rng, "abc", 14), random_text(rng, "abc", 5)
            self.assertEqual(find_all_anagram_indices(text, query), slow_all(text, query))

    def test_invalid_input(self):
        for args in [(None, "a"), ("a", None), (None, "")]:
            with self.assertRaises(ValueError):
                find_all_anagram_indices(*args)


class IgnoreCase(unittest.TestCase):
    def test_examples(self):
        for text, query, expected in [
            ("DataBricks", "KCIrb", 4), ("DATA", "tad", 0), ("abc", "D", -1),
            ("AbC", "", 0), ("", "", 0), ("", "A", -1), ("a", "AA", -1),
        ]:
            with self.subTest(text=text, query=query):
                self.assertEqual(anagram_index_ignore_case(text, query), expected)

    def test_index_refers_to_the_original_text(self):
        # Lowercasing U+0130 gives two code points.
        self.assertEqual(len("\u0130".lower()), 2)
        self.assertEqual(anagram_index_ignore_case("\u0130ab", "BA"), 1)
        self.assertEqual(anagram_index_ignore_case("x\u0130", "\u0130"), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(1000):
            text, query = random_text(rng, "aAbB", 12), random_text(rng, "aAbB", 4)
            self.assertEqual(anagram_index_ignore_case(text, query),
                             slow_first(text.lower(), query.lower()))

    def test_invalid_input(self):
        for args in [(None, "a"), ("a", 5)]:
            with self.assertRaises(ValueError):
                anagram_index_ignore_case(*args)


class LettersOnly(unittest.TestCase):
    def test_examples(self):
        for text, query, expected in [
            ("data bricks!", "tad", 0), ("d-a-t-a", "aat", 2), ("...ab", "b a", 3),
            ("a1b2", "ba", 0), ("12", "1", 0), ("12", "a", -1), ("", "", 0),
            ("", "a", -1), ("Ab", "ab", -1), ("!!!", "?", 0),
        ]:
            with self.subTest(text=text, query=query):
                self.assertEqual(anagram_index_letters_only(text, query), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(1500):
            text, query = random_text(rng, "ab c!7", 14), random_text(rng, "abc !", 5)
            kept = [i for i, c in enumerate(text) if c in "abc"]
            wanted = "".join(c for c in query if c in "abc")
            first = slow_first("".join(text[i] for i in kept), wanted)
            expected = 0 if not wanted else -1 if first == -1 else kept[first]
            self.assertEqual(anagram_index_letters_only(text, query), expected, (text, query))

    def test_invalid_input(self):
        for args in [(None, "a"), ("a", None), (None, "!")]:
            with self.assertRaises(ValueError):
                anagram_index_letters_only(*args)


class ManyQueries(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            anagram_indices_for_queries("databricks", ["tad", "sk", "abc", "", "ks", "databricksx"]),
            [0, 8, -1, 0, 8, -1])
        self.assertEqual(anagram_indices_for_queries("databricks", []), [])
        self.assertEqual(anagram_indices_for_queries("", ["", "a"]), [0, -1])
        self.assertEqual(anagram_indices_for_queries("ab", ("ba", "zz")), [0, -1])

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(1000):
            text = random_text(rng, "abc", 20)
            queries = [random_text(rng, "abcd", 6) for _ in range(rng.randint(0, 8))]
            self.assertEqual(anagram_indices_for_queries(text, queries),
                             [slow_first(text, q) for q in queries])

    def test_many_queries_of_one_length(self):
        rng = random.Random(5)
        text = "".join(rng.choice("abcdefgh") for _ in range(20_000))
        starts = [rng.randrange(len(text) - 11) for _ in range(3000)]
        queries = ["".join(rng.sample(text[s:s + 12], 12)) for s in starts]
        results = anagram_indices_for_queries(text, queries)
        for start, query, got in zip(starts, queries, results):
            self.assertTrue(0 <= got <= start)
            self.assertEqual(sorted(text[got:got + 12]), sorted(query))

    def test_invalid_input(self):
        for args in [(None, ["a"]), ("a", "a"), ("a", ["a", None]), ("a", [b"a"]),
                     ("a", None), ("a", 5), ("a", b"a")]:
            with self.assertRaises(ValueError):
                anagram_indices_for_queries(*args)


class LongestSection(unittest.TestCase):
    def test_limited_use(self):
        for text, query, expected in [
            ("databricks", "abdt", (0, 3)), ("databricks", "aabdt", (0, 5)),
            ("aabbcc", "abc", (1, 3)), ("xxabxba", "ab", (2, 4)),
            ("aaa", "a", (0, 1)), ("xyz", "ab", (0, 0)), ("", "ab", (0, 0)),
            ("ab", "", (0, 0)), ("", "", (0, 0)), ("baxabcab", "abc", (3, 6)),
        ]:
            with self.subTest(text=text, query=query):
                self.assertEqual(longest_section(text, query), expected)

    def test_unlimited_use(self):
        for text, query, expected in [
            ("databricks", "abdt", (0, 5)), ("aabbcc", "abc", (0, 6)),
            ("abxba", "ab", (0, 2)), ("xyz", "ab", (0, 0)), ("ab", "", (0, 0)), ("", "a", (0, 0)),
        ]:
            with self.subTest(text=text, query=query):
                self.assertEqual(longest_section_with_reuse(text, query), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(6)
        for _ in range(1500):
            text, query = random_text(rng, "abcd", 12), random_text(rng, "abc", 6)
            section = longest_section(text, query)
            self.assertEqual(section, slow_section(text, query, False), (text, query))
            self.assertEqual(longest_section_with_reuse(text, query),
                             slow_section(text, query, True), (text, query))
            # A section that uses the whole query is exactly an anagram of it.
            full = section[1] - section[0] == len(query)
            self.assertEqual(slow_first(text, query), section[0] if full else -1)

    def test_invalid_input(self):
        for function in (longest_section, longest_section_with_reuse):
            for args in [(None, "a"), ("a", None)]:
                with self.assertRaises(ValueError):
                    function(*args)


class VisibleCharacters(unittest.TestCase):
    def test_two_spellings_of_one_character(self):
        text = "cafe\u0301s"  # e followed by a combining acute accent
        self.assertEqual(anagram_index(text, "\u00e9"), -1)
        self.assertEqual(anagram_index_visible_chars(text, "\u00e9"), 3)
        self.assertEqual(anagram_index_visible_chars(text, "s\u00e9"), 3)
        self.assertEqual(anagram_index_visible_chars(text, "s"), 5)
        self.assertEqual(anagram_index_visible_chars("\u00e9", "e\u0301"), 0)

    def test_a_mark_stays_with_its_base(self):
        self.assertEqual(anagram_index("e\u0301", "e"), 0)
        self.assertEqual(anagram_index_visible_chars("e\u0301", "e"), -1)
        self.assertEqual(anagram_index_visible_chars("ae\u0301", "a\u0301e"), -1)

    def test_edges(self):
        for text, query, expected in [
            ("", "", 0), ("", "a", -1), ("ab", "", 0), ("databricks", "ribkc", 4),
            ("\u0301a", "a", 1), ("a", "ab", -1),
        ]:
            with self.subTest(text=text, query=query):
                self.assertEqual(anagram_index_visible_chars(text, query), expected)

    def test_invalid_input(self):
        for args in [(None, "a"), ("a", None)]:
            with self.assertRaises(ValueError):
                anagram_index_visible_chars(*args)


class Chunks(unittest.TestCase):
    def test_match_across_borders(self):
        self.assertEqual(anagram_index_in_chunks(["data", "", "br", "icks"], "ribkc"), 4)
        self.assertEqual(anagram_index_in_chunks([], "a"), -1)
        self.assertEqual(anagram_index_in_chunks([], ""), 0)
        self.assertEqual(anagram_index_in_chunks([""], "a"), -1)

    def test_stops_reading_after_the_first_match(self):
        read = []

        def source():
            for chunk in ["xa", "b", "never"]:
                read.append(chunk)
                yield chunk

        self.assertEqual(anagram_index_in_chunks(source(), "ba"), 1)
        self.assertEqual(read, ["xa", "b"])
        read.clear()
        self.assertEqual(anagram_index_in_chunks(source(), ""), 0)
        self.assertEqual(read, [])

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(1500):
            chunks = [random_text(rng, "abc", 4) for _ in range(rng.randint(0, 5))]
            query = random_text(rng, "abc", 5)
            self.assertEqual(anagram_index_in_chunks(chunks, query),
                             slow_first("".join(chunks), query), (chunks, query))

    def test_invalid_input(self):
        for args in [(["a"], None), (["x", None], "a"), ([b"a"], "a"), (None, "a"),
                     (5, "a"), (5, ""), (b"a", "a")]:
            with self.assertRaises(ValueError):
                anagram_index_in_chunks(*args)


if __name__ == "__main__":
    unittest.main()

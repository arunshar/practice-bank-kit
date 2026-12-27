"""Tests for w009. They import only the public names of the module solution."""
import itertools
import random
import time
import unittest

from solution import (
    StretchLookup,
    collapse_runs,
    is_stretched,
    matching_words,
    solve,
    stretched_words,
)

SOURCE_WORDS = ["help", "hello", "heellp", "heap", "held"]


def brute_collapse(text):
    """Delete one letter of an equal neighboring pair until no such pair is left."""
    changed = True
    while changed:
        changed = False
        for i in range(len(text) - 1):
            if text[i] == text[i + 1]:
                text = text[:i] + text[i + 1:]
                changed = True
                break
    return text


def brute_expansions(word, max_length):
    """Return every string up to max_length made by writing each letter 1+ times."""
    results = {""}
    for char in word:
        results = {
            prefix + char * copies
            for prefix in results
            for copies in range(1, max_length - len(prefix) + 1)
        }
    return results


class CollapseTests(unittest.TestCase):
    def test_source_examples(self):
        for text, expected in [("heellp", "help"), ("aaabcc", "abc"), ("book", "bok")]:
            with self.subTest(text=text):
                self.assertEqual(collapse_runs(text), expected)

    def test_edges(self):
        for text, expected in [
            ("", ""), ("a", "a"), ("aaaa", "a"), ("abba", "aba"),
            ("abab", "abab"), ("abcc", "abc"), ("aAa", "aAa"), ("\u00e9\u00e9z", "\u00e9z"),
        ]:
            with self.subTest(text=text):
                self.assertEqual(collapse_runs(text), expected)

    def test_rejects_non_string(self):
        for bad in (None, 5, ["a"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                collapse_runs(bad)


class MatchingWordsTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(matching_words("heellp", ["help"]), ["help"])
        self.assertEqual(matching_words("heellp", SOURCE_WORDS), ["help"])

    def test_word_with_its_own_double_letter_does_not_match(self):
        self.assertEqual(matching_words("book", ["book", "bok", "bk"]), ["bok"])

    def test_separated_letters_stay_and_duplicates_are_kept(self):
        self.assertEqual(matching_words("abba", ["aba", "ab", "aba"]), ["aba", "aba"])

    def test_no_match_and_empty_inputs(self):
        self.assertEqual(matching_words("cat", ["dog"]), [])
        self.assertEqual(matching_words("cat", []), [])
        self.assertEqual(matching_words("", ["", "a"]), [""])
        self.assertEqual(matching_words("a", ["", "a"]), ["a"])

    def test_prefix_and_longer_word_do_not_match(self):
        self.assertEqual(matching_words("caat", ["ca", "cats", "at", "cat"]), ["cat"])


class SolveTests(unittest.TestCase):
    def test_source_example(self):
        data = "heellp\n5\nhelp\nhello\nheellp\nheap\nheld"
        self.assertEqual(solve(data), "help\n")
        self.assertEqual(solve(data + "\n\n"), "help\n")
        self.assertEqual(solve(data.replace("\n", "\r\n")), "help\n")

    def test_several_matches_and_no_match(self):
        self.assertEqual(solve("abba\n3\naba\nab\naba\n"), "aba\naba\n")
        self.assertEqual(solve("cat\n1\ndog\n"), "\n")

    def test_malformed_input(self):
        for data in [
            "", "cat", "\n1\ncat", "cat\n0", "cat\n-1\ncat", "cat\nx\ncat",
            "cat\n\u0661\ncat", "cat\n1.0\ncat", "cat\n2\ncat", "cat\n1\ncat\ndog",
            "cat\n2\n\ncat", "cat\n\ncat",
        ]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                solve(data)


class StretchedTests(unittest.TestCase):
    CASES = [
        # text, word, expected
        ("heellp", "help", True),
        ("heellp", "heellp", True),
        ("heellp", "hello", False),
        ("helo", "hello", False),      # too few copies
        ("hello", "hello", True),      # equal group lengths
        ("helllo", "hello", True),
        ("heellpp", "hel", False),     # extra letters at the end of the text
        ("hel", "help", False),        # extra letters at the end of the word
        ("hhee", "eh", False),         # wrong order
        ("abba", "ab", False),
        ("abba", "aba", True),
        ("aab", "abb", False),         # a long group does not pay for a short one
        ("", "", True),
        ("a", "", False),
        ("", "a", False),
        ("aaa", "aaaa", False),
        ("aA", "aa", False),
    ]

    def test_cases_in_every_form(self):
        for text, word, expected in self.CASES:
            with self.subTest(text=text, word=word):
                self.assertIs(is_stretched(text, word), expected)
                wanted = [word] if expected else []
                self.assertEqual(stretched_words(text, [word]), wanted)
                self.assertEqual(StretchLookup([word]).matches(text), wanted)

    def test_same_letter_in_two_separate_groups(self):
        # Each group must be checked by itself, because the totals agree here.
        for text, word, expected in [
            ("aaba", "abaa", False), ("aabaa", "abaa", True), ("abaa", "aaba", False),
            ("aabbaa", "aba", True), ("aba", "abab", False), ("abab", "aba", False),
        ]:
            with self.subTest(text=text, word=word):
                self.assertIs(is_stretched(text, word), expected)
                wanted = [word] if expected else []
                self.assertEqual(stretched_words(text, [word]), wanted)
                self.assertEqual(StretchLookup([word]).matches(text), wanted)

    def test_empty_words_between_real_words(self):
        words = ["", "a", "", "aa"]
        self.assertEqual(stretched_words("", words), ["", ""])
        self.assertEqual(StretchLookup(words).matches(""), ["", ""])
        self.assertEqual(stretched_words("a", words), ["a"])
        self.assertEqual(StretchLookup(words).matches("a"), ["a"])

    def test_dictionary_may_be_a_one_pass_iterator(self):
        self.assertEqual(matching_words("book", iter(["bok", "book"])), ["bok"])
        self.assertEqual(stretched_words("book", iter(["bok", "book"])), ["bok", "book"])
        self.assertEqual(StretchLookup(iter(["bok", "book"])).matches("book"), ["bok", "book"])

    def test_dictionary_examples(self):
        for text, words, expected in [
            ("heellp", SOURCE_WORDS, ["help", "heellp"]),
            ("boook", ["bok", "book", "boook", "booook"], ["bok", "book", "boook"]),
            ("helo", ["hello", "helo"], ["helo"]),
            ("boook", ["book", "cat", "bok", "book"], ["book", "bok", "book"]),
            ("boook", [], []),
        ]:
            with self.subTest(text=text):
                self.assertEqual(stretched_words(text, words), expected)
                self.assertEqual(StretchLookup(words).matches(text), expected)

    def test_lookup_can_be_reused_and_keeps_its_own_copy(self):
        words = ["bok", "book"]
        lookup = StretchLookup(words)
        words.append("boook")
        self.assertEqual(lookup.matches("boook"), ["bok", "book"])
        self.assertEqual(lookup.matches("bok"), ["bok"])
        self.assertEqual(lookup.matches("zzz"), [])
        self.assertEqual(lookup.matches("boook"), ["bok", "book"])

    def test_long_group_with_many_short_words(self):
        text = "a" * 20_000
        words = ["a"] * 5_000
        started = time.perf_counter()
        self.assertEqual(len(stretched_words(text, words)), 5_000)
        self.assertLess(time.perf_counter() - started, 2.0)


class ArgumentTests(unittest.TestCase):
    def test_bad_dictionaries(self):
        for bad in ("help", ["help", None], [3]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    matching_words("help", bad)
                with self.assertRaises(ValueError):
                    stretched_words("help", bad)
                with self.assertRaises(ValueError):
                    StretchLookup(bad)

    def test_bad_strings(self):
        for call in (
            lambda: matching_words(None, ["a"]),
            lambda: stretched_words(None, ["a"]),
            lambda: is_stretched(None, "a"),
            lambda: is_stretched("a", None),
            lambda: StretchLookup(["a"]).matches(None),
            lambda: solve(None),
        ):
            with self.assertRaises(ValueError):
                call()


class RandomizedTests(unittest.TestCase):
    def test_all_short_pairs_against_expansion(self):
        strings = [
            "".join(letters)
            for size in range(6)
            for letters in itertools.product("ab", repeat=size)
        ]
        expansions = {word: brute_expansions(word, 5) for word in strings}
        lookup = StretchLookup(strings)
        for text in strings:
            expected = [word for word in strings if text in expansions[word]]
            self.assertEqual([w for w in strings if is_stretched(text, w)], expected)
            self.assertEqual(stretched_words(text, strings), expected)
            self.assertEqual(lookup.matches(text), expected)

    def test_random_dictionaries(self):
        rng = random.Random(9)

        def random_string(longest):
            return "".join(rng.choice("abc") for _ in range(rng.randint(0, longest)))

        for _ in range(400):
            words = [random_string(5) for _ in range(rng.randint(0, 12))]
            if words and rng.random() < 0.7:  # Stretch a real word to get matches.
                text = "".join(c * rng.randint(1, 2) for c in rng.choice(words))
            else:
                text = random_string(8)
            with self.subTest(text=text, words=words):
                target = brute_collapse(text)
                self.assertEqual(collapse_runs(text), target)
                self.assertEqual(
                    matching_words(text, words), [w for w in words if w == target]
                )
                expected = [w for w in words if text in brute_expansions(w, len(text))]
                self.assertEqual(stretched_words(text, words), expected)
                self.assertEqual(StretchLookup(words).matches(text), expected)


if __name__ == "__main__":
    unittest.main()

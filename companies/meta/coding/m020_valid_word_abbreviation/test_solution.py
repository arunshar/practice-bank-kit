"""Tests for m020. They import only from the module named solution."""

import itertools
import json
import random
import re
import unittest

from solution import (
    all_abbreviations,
    solve_json,
    valid_word_abbreviation,
    words_matching,
)


def brute_forms(word):
    """Build the set of short forms by choosing the first replaced piece."""
    forms = {word}
    for start in range(len(word)):
        for end in range(start + 1, len(word) + 1):
            head = word[:start] + str(end - start)
            if end == len(word):
                forms.add(head)
            else:
                # The next letter must stay, or two numbers would touch.
                for tail in brute_forms(word[end + 1:]):
                    forms.add(head + word[end] + tail)
    return forms


def regex_match(word, abbr):
    """Turn each number into a pattern that skips that many letters."""
    if re.search(r"(?<![0-9])0", abbr):
        return False
    pattern = re.sub(r"[0-9]+", lambda m: ".{" + m.group() + "}", abbr)
    return re.fullmatch(pattern, word) is not None


class BaseTests(unittest.TestCase):
    def check(self, word, abbr, expected):
        with self.subTest(word=word, abbr=abbr):
            self.assertIs(valid_word_abbreviation(word, abbr), expected)

    def test_source_examples(self):
        self.check("internationalization", "i12iz4n", True)
        self.check("apple", "a2e", False)
        self.check("apple", "5", True)

    def test_my_examples(self):
        self.check("planet", "p4t", True)
        self.check("apple", "a04", False)
        self.check("apple", "a3", False)
        self.check("apple", "a5", False)
        self.check("apple", "apple", True)

    def test_zero_rules(self):
        self.check("a", "0", False)
        self.check("a", "a0", False)
        self.check("a", "0a", False)
        self.check("a", "01", False)
        self.check("apple", "a0pple", False)
        self.check("abcdefghij", "10", True)
        self.check("abcdefghijk", "10k", True)
        self.check("abcdefghijk", "a10", True)

    def test_end_of_word(self):
        self.check("apple", "4", False)
        self.check("apple", "6", False)
        self.check("apple", "4e", True)
        self.check("apple", "5e", False)
        self.check("apple", "applee", False)
        self.check("apple", "appl", False)
        self.check("apple", "appl1", True)
        self.check("apple", "apple1", False)

    def test_digits_join_into_one_number(self):
        self.check("ab", "11", False)
        self.check("abcdefghijk", "11", True)
        self.check("abc", "12", False)

    def test_single_letter(self):
        self.check("a", "a", True)
        self.check("a", "1", True)
        self.check("a", "b", False)
        self.check("a", "2", False)

    def test_empty_strings(self):
        self.check("", "", True)
        self.check("a", "", False)
        self.check("", "a", False)
        self.check("", "1", False)
        self.check("", "0", False)

    def test_only_ascii_digits_are_numbers(self):
        self.check("ab", "\u00b2", False)  # superscript two
        self.check("ab", "\u0662", False)  # Arabic-Indic two
        self.check("a\u00b2", "a\u00b2", True)  # compared as it is

    def test_case_and_digits_in_word(self):
        self.check("Apple", "apple", False)
        self.check("Apple", "A4", True)
        self.check("a1", "a1", True)  # 1 covers one character
        self.check("a2", "a2", False)  # 2 never matches a literal 2

    def test_very_long_inputs(self):
        self.check("abc", "9" * 100_000, False)
        self.check("abc", "a" + "1" * 100_000, False)
        word = "x" * 100_000
        self.check(word, "100000", True)
        self.check(word, "99999", False)
        self.check(word, "100001", False)
        self.check(word, word, True)

    def test_more_non_ascii_digits_and_signs(self):
        self.check("abcde", "\uff15", False)  # full-width five
        self.check("abcde", "\u0967" + "4", False)  # Devanagari one, then 4
        self.check("abcde", "+5", False)
        self.check("abcde", "-5", False)
        self.check("abcde", "5 ", False)

    def test_number_after_a_number_was_closed(self):
        # Each later number starts from the letters that are already covered.
        self.check("abcdef", "2c3", True)
        self.check("abcdef", "2c4", False)
        self.check("abcdef", "2c03", False)
        self.check("abcdef", "2c2", False)

    def test_exhaustive_small(self):
        abbrs = ["".join(t) for size in range(6)
                 for t in itertools.product("ab012", repeat=size)]
        for size in range(5):
            for letters in itertools.product("ab", repeat=size):
                word = "".join(letters)
                forms = brute_forms(word)
                for abbr in abbrs:
                    if valid_word_abbreviation(word, abbr) is not (abbr in forms):
                        self.fail((word, abbr))

    def test_random_against_regex(self):
        rng = random.Random(20)
        seen = {True: 0, False: 0}
        for _ in range(20_000):
            word = "".join(rng.choice("abc") for _ in range(rng.randint(1, 20)))
            # Make a correct short form, then sometimes damage one character.
            parts, i = [], 0
            while i < len(word):
                if rng.random() < 0.4 and not (parts and parts[-1].isdigit()):
                    step = rng.randint(1, len(word) - i)
                    parts.append(str(step))
                    i += step
                else:
                    parts.append(word[i])
                    i += 1
            abbr = "".join(parts)
            if rng.random() < 0.6:
                at = rng.randrange(len(abbr) + 1)
                cut = at + rng.randint(0, 1)
                abbr = abbr[:at] + rng.choice(["", "0", "1", "2", "a"]) + abbr[cut:]
            want = regex_match(word, abbr)
            seen[want] += 1
            if valid_word_abbreviation(word, abbr) is not want:
                self.fail((word, abbr, want))
        self.assertGreater(min(seen.values()), 2_000)


class JsonTests(unittest.TestCase):
    def test_format(self):
        self.assertEqual(solve_json('{"word":"apple","abbr":"5"}').strip(), "true")
        self.assertEqual(solve_json('{"word":"apple","abbr":"a2e"}\n').strip(), "false")
        self.assertEqual(
            solve_json('{"abbr": "1", "extra": 3, "word": "a"}').strip(), "true")

    def test_bad_input(self):
        bad = ["", "not json", "[]", "null", '"apple"', '{"word":"apple"}',
               '{"abbr":"5"}', '{"word":"apple","abbr":5}',
               '{"word":null,"abbr":"5"}']
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_json(text)

    def test_deeply_nested_input(self):
        deep = "[" * 200_000 + "]" * 200_000
        for text in (deep, '{"word":"a","abbr":"1","extra":' + deep + "}"):
            with self.assertRaises(ValueError):
                solve_json(text)

    def test_round_trip(self):
        for word, abbr in [("planet", "p4t"), ("planet", "p5t")]:
            text = json.dumps({"word": word, "abbr": abbr})
            self.assertIs(json.loads(solve_json(text)),
                          valid_word_abbreviation(word, abbr))


class AllAbbreviationsTests(unittest.TestCase):
    def test_small(self):
        self.assertEqual(all_abbreviations("ab"), ["1b", "2", "a1", "ab"])
        self.assertEqual(all_abbreviations("a"), ["1", "a"])
        self.assertEqual(all_abbreviations(""), [""])

    def test_against_brute(self):
        for word in ["abc", "aaaa", "abab", "planet", "abcdefghijk"]:
            with self.subTest(word=word):
                got = all_abbreviations(word)
                self.assertEqual(got, sorted(brute_forms(word)))
                self.assertEqual(len(got), 2 ** len(word))
                self.assertTrue(all(valid_word_abbreviation(word, a) for a in got))

    def test_digit_in_word(self):
        for word in ["1", "a1", "0b"]:
            with self.subTest(word=word), self.assertRaises(ValueError):
                all_abbreviations(word)


class WordsMatchingTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            words_matching(["apple", "ample", "maple", "angle"], "a3e"),
            ["apple", "ample", "angle"])

    def test_edges(self):
        self.assertEqual(words_matching([], "a"), [])
        self.assertEqual(words_matching([], ""), [])
        self.assertEqual(words_matching(["", "a"], ""), [""])
        self.assertEqual(words_matching(["ab", "abc", "ab"], "2"), ["ab", "ab"])
        self.assertEqual(words_matching(["ab", "abc"], "02"), [])
        self.assertEqual(words_matching(["ab"], "\u00b2"), [])
        self.assertEqual(words_matching(["ab", "abc"], "9" * 100_000), [])

    def test_random(self):
        rng = random.Random(408)
        hits = 0
        for _ in range(3_000):
            words = ["".join(rng.choice("ab") for _ in range(rng.randint(0, 5)))
                     for _ in range(rng.randint(0, 8))]
            abbr = "".join(rng.choice("ab0123") for _ in range(rng.randint(0, 4)))
            want = [w for w in words if abbr in brute_forms(w)]
            hits += bool(want)
            self.assertEqual(words_matching(words, abbr), want, (words, abbr))
        self.assertGreater(hits, 200)


if __name__ == "__main__":
    unittest.main()

"""Tests for u116. They import only public names from the module `solution`."""
import itertools
import random
import unittest
from itertools import islice

from solution import (
    iter_letter_combinations,
    letter_combinations,
    letter_combinations_without_recursion,
    words_for_number,
)

# The tests keep their own table, so a typo in the solution's keypad cannot hide.
KEYS = {"2": "abc", "3": "def", "4": "ghi", "5": "jkl",
        "6": "mno", "7": "pqrs", "8": "tuv", "9": "wxyz"}
BAD_DIGITS = ["0", "1", "203", "231", "2-3", "2 3", "23\n", "a", "*", "-2",
              "\u00b2", "\u0662", "\uff12", 23, None, ["2"], b"23"]


def brute_combinations(digits):
    """Try every string over the letters that appear on the pressed keys."""
    if not digits:
        return []
    alphabet = sorted({letter for d in digits for letter in KEYS[d]})
    return ["".join(s) for s in itertools.product(alphabet, repeat=len(digits))
            if all(letter in KEYS[d] for letter, d in zip(s, digits))]


def type_word(word):
    """Return the digits that type a word, or None when a character has no key."""
    typed = ""
    for letter in word:
        keys = [d for d in KEYS if letter in KEYS[d]]
        if not keys:
            return None
        typed += keys[0]
    return typed


LIST_FORMS = (letter_combinations, letter_combinations_without_recursion)
ALL_FORMS = LIST_FORMS + (lambda digits: list(iter_letter_combinations(digits)),)


class TestCombinations(unittest.TestCase):
    """The order is free, so these tests compare sorted lists."""

    def test_source_examples(self):
        cases = [
            ("23", ["ad", "ae", "af", "bd", "be", "bf", "cd", "ce", "cf"]),
            ("", []),
            ("7", ["p", "q", "r", "s"]),
        ]
        for solve in ALL_FORMS:
            for digits, want in cases:
                with self.subTest(digits=digits):
                    self.assertEqual(sorted(solve(digits)), want)

    def test_list_forms_return_an_empty_list(self):
        for solve in LIST_FORMS:
            self.assertEqual(solve(""), [])

    def test_every_key_alone(self):
        for solve in ALL_FORMS:
            for digit, letters in KEYS.items():
                self.assertEqual(sorted(solve(digit)), list(letters))

    def test_repeated_key(self):
        want = ["aa", "ab", "ac", "ba", "bb", "bc", "ca", "cb", "cc"]
        for solve in ALL_FORMS:
            self.assertEqual(sorted(solve("22")), want)

    def test_largest_source_input(self):
        for solve in ALL_FORMS:
            got = solve("7979")
            self.assertEqual(len(got), 256)
            self.assertEqual(len(set(got)), 256)

    def test_longer_than_the_source_limit(self):
        for solve in ALL_FORMS:
            got = solve("23456789")
            self.assertEqual(len(got), 3 ** 6 * 4 ** 2)
            self.assertEqual(len(set(got)), len(got))

    def test_bad_digits(self):
        for solve in LIST_FORMS:
            for digits in BAD_DIGITS:
                with self.subTest(digits=digits), self.assertRaises(ValueError):
                    solve(digits)

    def test_two_calls_do_not_share_state(self):
        for solve in LIST_FORMS:
            solve("7").append("junk")
            self.assertEqual(sorted(solve("7")), ["p", "q", "r", "s"])

    def test_long_mix_of_three_and_four_letter_keys(self):
        for digits in ("72937", "279279"):
            want = ["".join(s) for s in itertools.product(*(KEYS[d] for d in digits))]
            for solve in ALL_FORMS:
                with self.subTest(digits=digits):
                    self.assertEqual(sorted(solve(digits)), want)

    def test_random_against_brute_force(self):
        rng = random.Random(116)
        for _ in range(120):
            digits = "".join(rng.choice("23456789") for _ in range(rng.randint(0, 3)))
            want = brute_combinations(digits)
            for solve in ALL_FORMS:
                with self.subTest(digits=digits):
                    self.assertEqual(sorted(solve(digits)), want)


class TestIterator(unittest.TestCase):
    def test_bad_digits_fail_at_the_call(self):
        for digits in BAD_DIGITS:
            with self.subTest(digits=digits), self.assertRaises(ValueError):
                iter_letter_combinations(digits)

    def test_long_number_gives_its_first_strings(self):
        # The full answer has 3^40 strings, so a version that builds a list cannot finish.
        first = list(islice(iter_letter_combinations("2" * 40), 1000))
        self.assertEqual(len(set(first)), 1000)
        for text in first:
            self.assertEqual(len(text), 40)
            self.assertLessEqual(set(text), set("abc"))

    def test_iterator_ends(self):
        strings = iter_letter_combinations("7")
        self.assertEqual(sorted(strings), ["p", "q", "r", "s"])
        self.assertEqual(list(strings), [])


    def test_two_iterators_do_not_disturb_each_other(self):
        want = sorted(letter_combinations("729"))
        first, second = iter_letter_combinations("729"), iter_letter_combinations("729")
        got_first, got_second = [next(first), next(first)], []
        for text in second:
            got_second.append(text)
            got_first.extend(islice(first, 1))
        self.assertEqual(sorted(got_first), want)
        self.assertEqual(sorted(got_second), want)


class TestKnownWords(unittest.TestCase):
    def test_examples(self):
        words = ["cat", "bat", "act", "cab"]
        self.assertEqual(words_for_number("228", words), ["cat", "bat", "act"])

    def test_whole_number_only(self):
        self.assertEqual(words_for_number("2273377", ["careers", "career", "car"]), ["careers"])
        self.assertEqual(words_for_number("22", ["cat"]), [])

    def test_repeats_and_order(self):
        words = ["act", "dog", "cat", "act"]
        self.assertEqual(words_for_number("228", words), ["act", "cat"])

    def test_characters_without_a_key(self):
        self.assertEqual(words_for_number("228", ["CAT", "c-t", "ca1"]), [])

    def test_empty_inputs(self):
        self.assertEqual(words_for_number("", ["cat"]), [])
        self.assertEqual(words_for_number("228", []), [])

    def test_any_iterable_is_accepted(self):
        self.assertEqual(words_for_number("228", iter(["cat", "dog"])), ["cat"])

    def test_bad_input(self):
        for digits in BAD_DIGITS:
            with self.subTest(digits=digits), self.assertRaises(ValueError):
                words_for_number(digits, ["cat"])
        for words in ("cat", [""], ["cat", None], [228]):
            with self.subTest(words=words), self.assertRaises(ValueError):
                words_for_number("228", words)

    def test_random_against_the_digits_of_each_word(self):
        rng = random.Random(1160)
        for _ in range(200):
            words = ["".join(rng.choice("abcpqsz-") for _ in range(rng.randint(1, 3)))
                     for _ in range(rng.randint(0, 12))]
            digits = "".join(rng.choice("279") for _ in range(rng.randint(1, 3)))
            want = []
            for word in words:
                if type_word(word) == digits and word not in want:
                    want.append(word)
            self.assertEqual(words_for_number(digits, words), want)


if __name__ == "__main__":
    unittest.main()

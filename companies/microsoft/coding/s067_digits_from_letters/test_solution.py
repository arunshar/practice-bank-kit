import random
import time
import unittest
from itertools import combinations_with_replacement

from solution import all_decodings, decode_with_words, digits_from_letters, find_conflict

NAMES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
ENGLISH = {name: digit for digit, name in enumerate(NAMES)}


def spell(digits, words):
    by_digit = {digit: word for word, digit in words.items()}
    return "".join(by_digit[int(d)] for d in digits)


def shuffled(rng, text):
    letters = list(text)
    rng.shuffle(letters)
    return "".join(letters)


def brute(letters, words):
    """Try every multiset of words that is no longer than the input."""
    target = sorted(letters)
    symbols = "".join(sorted(str(d) for d in words.values()))
    longest = len(letters) // min(len(w) for w in words)
    return sorted(
        "".join(pick)
        for size in range(longest + 1)
        for pick in combinations_with_replacement(symbols, size)
        if sorted(spell(pick, words)) == target
    )


class BaseTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(digits_from_letters("owoztneoer"), "012")
        self.assertEqual(digits_from_letters("fviefuro"), "45")
        self.assertEqual(digits_from_letters("zerozero"), "00")

    def test_bank_examples(self):
        self.assertEqual(digits_from_letters("nnei"), "9")
        self.assertEqual(digits_from_letters("ninesevenone"), "179")
        self.assertEqual(digits_from_letters("".join(NAMES)), "0123456789")

    def test_each_word_alone_and_repeated(self):
        for digit, name in enumerate(NAMES):
            self.assertEqual(digits_from_letters(name), str(digit))
            self.assertEqual(digits_from_letters(name[::-1] * 3), str(digit) * 3)

    def test_empty(self):
        self.assertEqual(digits_from_letters(""), "")

    def test_every_small_multiset(self):
        for size in range(1, 5):
            for pick in combinations_with_replacement("0123456789", size):
                text = "".join(sorted(spell(pick, ENGLISH)))
                self.assertEqual(digits_from_letters(text), "".join(pick))

    def test_random_round_trip(self):
        rng = random.Random(67)
        for _ in range(300):
            digits = "".join(rng.choice("0123456789") for _ in range(rng.randint(1, 60)))
            text = shuffled(rng, spell(digits, ENGLISH))
            self.assertEqual(digits_from_letters(text), "".join(sorted(digits)))

    def test_large_input(self):
        rng = random.Random(1)
        digits = "".join(rng.choice("0123456789") for _ in range(25000))
        text = shuffled(rng, spell(digits, ENGLISH))
        self.assertGreater(len(text), 90000)
        self.assertEqual(digits_from_letters(text), "".join(sorted(digits)))

    def test_rejects_bad_letters(self):
        for text in ["a", "z", "zer", "zeroo", "onee", "ZERO", "one two", "one1", "neves!", "i"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                digits_from_letters(text)

    def test_rejects_a_mix_that_needs_a_negative_count(self):
        # These are the letters of four + seven + nine with one five removed.
        with self.assertRaises(ValueError):
            digits_from_letters("ournnnsee")
        # And of two + three + nine with one "one" removed.
        with self.assertRaises(ValueError):
            digits_from_letters("twthreeni")

    def test_random_strings_match_brute_force(self):
        rng = random.Random(5)
        for _ in range(150):
            base = spell("".join(rng.choice("0123456789") for _ in range(2)), ENGLISH)
            letters = list(base)
            if rng.random() < 0.6:
                letters[rng.randrange(len(letters))] = rng.choice("efghinorstuvwxz")
            text = "".join(letters)
            expected = brute(text, ENGLISH)
            if expected:
                self.assertEqual([digits_from_letters(text)], expected)
            else:
                with self.assertRaises(ValueError):
                    digits_from_letters(text)


class ClientWordTests(unittest.TestCase):
    TRIANGLE = {"ab": 1, "bc": 2, "ca": 3}  # every letter is in two words

    def check_conflict(self, words):
        pair = find_conflict(words)
        self.assertIsNotNone(pair)
        first, second = pair
        self.assertLess(first, second)
        for text in pair:
            self.assertEqual(text, "".join(sorted(text)))
        self.assertEqual(sorted(spell(first, words)), sorted(spell(second, words)))

    def test_english_words(self):
        self.assertIsNone(find_conflict(ENGLISH))
        self.assertEqual(decode_with_words("owoztneoer", ENGLISH), "012")
        self.assertEqual(decode_with_words("", ENGLISH), "")

    def test_no_letter_belongs_to_one_word(self):
        self.assertIsNone(find_conflict(self.TRIANGLE))
        self.assertEqual(decode_with_words("aabbcc", self.TRIANGLE), "123")
        self.assertEqual(decode_with_words("cbabba", self.TRIANGLE), "112")

    def test_fractional_and_negative_counts_are_rejected(self):
        for text in ["abc", "aa", "a", "abcabcabc"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                decode_with_words(text, self.TRIANGLE)

    def test_inconsistent_and_unknown_letters(self):
        for text in ["xxy", "xyz", "x"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                decode_with_words(text, {"xy": 0})

    def test_order_follows_digits_not_the_mapping(self):
        self.assertEqual(decode_with_words("dogcat", {"cat": 9, "dog": 2}), "29")

    def test_case_and_any_characters(self):
        words = {"Ab": 0, "ab": 1, "é-": 2}
        self.assertEqual(decode_with_words("bA-ébaab", words), "0112")

    def test_conflicts(self):
        self.check_conflict({"on": 1, "no": 2})
        self.check_conflict({"a": 1, "aa": 2})
        self.check_conflict({"ab": 1, "cd": 2, "ac": 3, "bd": 4})
        self.check_conflict({"aab": 0, "abb": 1, "ab": 2})
        self.check_conflict({"aaa": 4, "aa": 7})
        self.assertEqual(find_conflict({"on": 1, "no": 2}), ("1", "2"))

    def test_ambiguous_vocabulary_is_refused(self):
        with self.assertRaises(ValueError):
            decode_with_words("z", {"on": 1, "no": 2, "z": 3})

    def test_all_decodings(self):
        self.assertEqual(all_decodings("aaa", {"a": 1, "aa": 2}), ["111", "12"])
        self.assertEqual(all_decodings("noz", {"on": 1, "no": 2, "z": 3}), ["13", "23"])
        self.assertEqual(all_decodings("abcd", {"ab": 1, "cd": 2, "ac": 3, "bd": 4}), ["12", "34"])
        self.assertEqual(all_decodings("q", {"a": 1}), [])
        self.assertEqual(all_decodings("", {"a": 1}), [""])

    def test_bad_vocabularies(self):
        bad = [{}, {"": 1}, {"a": -1}, {"a": 10}, {"a": 1, "b": 1}, {"a": True}, {"a": "1"},
               {3: 1}, {chr(97 + i): i for i in range(11)}]
        for words in bad:
            for call in (lambda: find_conflict(words), lambda: decode_with_words("a", words),
                         lambda: all_decodings("a", words)):
                with self.subTest(words=words), self.assertRaises(ValueError):
                    call()

    def test_random_vocabularies_match_brute_force(self):
        rng = random.Random(2026)
        clean = conflicted = 0
        for _ in range(1000):
            count = rng.randint(1, 4)
            words = {}
            digits = rng.sample(range(10), count)
            while len(words) < count:
                word = "".join(rng.choice("abcd") for _ in range(rng.randint(1, 4)))
                if word not in words:
                    words[word] = digits[len(words)]
            if rng.random() < 0.7:
                picks = [rng.choice(digits) for _ in range(rng.randint(0, 3))]
                text = shuffled(rng, spell("".join(map(str, picks)), words))
            else:
                text = "".join(rng.choice("abcd") for _ in range(rng.randint(1, 6)))
            expected = brute(text, words)
            self.assertEqual(all_decodings(text, words), expected)
            if find_conflict(words) is None:
                clean += 1
                self.assertLessEqual(len(expected), 1)
                if expected:
                    self.assertEqual(decode_with_words(text, words), expected[0])
                else:
                    with self.assertRaises(ValueError):
                        decode_with_words(text, words)
            else:
                conflicted += 1
                self.check_conflict(words)
        self.assertGreater(clean, 50)
        self.assertGreater(conflicted, 50)

    def test_large_alphabet(self):
        # 40,000 different letters. A scan of a list per letter would take many seconds.
        letters = [chr(0x4E00 + i) for i in range(20000)] + [chr(0x10000 + i) for i in range(20000)]
        words = {"".join(letters[:20000]): 3, "".join(letters[20000:]): 0}
        text = "".join(reversed(letters)) + "".join(letters[:20000])
        started = time.process_time()
        self.assertEqual(decode_with_words(text, words), "033")
        self.assertLess(time.process_time() - started, 5)

    def test_rounding_would_accept_a_wrong_input(self):
        # The counts are close to whole numbers but are not whole.
        words = {"a" * 1000 + "b": 1, "b" * 1000 + "a": 2}
        with self.assertRaises(ValueError):
            decode_with_words("a" * 1001 + "b" * 1000, words)
        self.assertEqual(decode_with_words("a" * 1001 + "b" * 1001, words), "12")

    def test_large_client_input(self):
        text = "ab" * 20000 + "bc" * 10000 + "ca" * 5000
        self.assertEqual(decode_with_words(text, self.TRIANGLE), "1" * 20000 + "2" * 10000 + "3" * 5000)


if __name__ == "__main__":
    unittest.main()

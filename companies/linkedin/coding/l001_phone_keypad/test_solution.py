"""Tests for l001. They import only from the module `solution`."""
import itertools
import json
import random
import sys
import threading
import unittest

from solution import (
    KEYPAD,
    KeypadDirectory,
    SharedKeypadDirectory,
    TypeaheadDirectory,
    answer_request,
    letter_combinations,
    words_for_number,
)

SMALL_KEYPAD = {2: "abc", 8: "tuv"}
GREEK_KEYPAD = {2: "αβγ", 3: "δεζ", 4: "ηθι"}
BAD_NUMBERS = ["2-2", "2 2", "2\n", "-2", "+1", "a", "\u00b2", "\u0662", "\uff12", 228, None, ["2"]]
BAD_WORD_LISTS = [["cat", ""], ["cat", None], [228], "cat"]
BAD_KEYPADS = [
    {-1: "abc"}, {10: "abc"}, {"2": "abc"}, {True: "abc"}, {2: 5},
    {2: "abc", 3: "cde"}, {2: "aa"},
]


def brute_combinations(digits, keypad):
    if not digits:
        return []
    return ["".join(p) for p in itertools.product(*(keypad[int(d)] for d in digits))]


def brute_type(word, keypad):
    """The digits of a word, found by looking at every key. None when a letter has no key."""
    out = ""
    for ch in word:
        keys = [k for k in keypad if ch in keypad[k]]
        if not keys:
            return None
        out += str(keys[0])
    return out


def brute_match(number, words, keypad, whole=True):
    out = []
    for w in words:
        typed = brute_type(w, keypad)
        if typed is None or w in out:
            continue
        if typed == number or (not whole and typed[:len(number)] == number):
            out.append(w)
    return out


class LetterCombinations(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(letter_combinations("23"),
                         ["ad", "ae", "af", "bd", "be", "bf", "cd", "ce", "cf"])

    def test_empty_and_single(self):
        self.assertEqual(letter_combinations(""), [])
        self.assertEqual(letter_combinations("7"), ["p", "q", "r", "s"])
        self.assertEqual(letter_combinations("9"), ["w", "x", "y", "z"])

    def test_repeated_digit(self):
        self.assertEqual(letter_combinations("22"),
                         ["aa", "ab", "ac", "ba", "bb", "bc", "ca", "cb", "cc"])

    def test_every_key(self):
        out = letter_combinations("23456789")
        self.assertEqual(len(out), 3 ** 6 * 4 ** 2)
        self.assertEqual(len(set(out)), len(out))
        self.assertEqual((out[0], out[-1]), ("adgjmptw", "cfilosvz"))

    def test_against_brute_force(self):
        rng = random.Random(1)
        for _ in range(200):
            digits = "".join(rng.choice("23456789") for _ in range(rng.randint(0, 5)))
            self.assertEqual(letter_combinations(digits), brute_combinations(digits, KEYPAD))

    def test_digit_without_letters(self):
        for digits in ("0", "1", "203", "231"):
            with self.subTest(digits=digits), self.assertRaises(ValueError):
                letter_combinations(digits)
        with self.assertRaises(ValueError):
            letter_combinations("3", SMALL_KEYPAD)
        with self.assertRaises(ValueError):
            letter_combinations("21", {1: "", 2: "abc"})

    def test_bad_input(self):
        for digits in BAD_NUMBERS:
            with self.subTest(digits=digits), self.assertRaises(ValueError):
                letter_combinations(digits)
        for keypad in BAD_KEYPADS:
            with self.subTest(keypad=keypad), self.assertRaises(ValueError):
                letter_combinations("2", keypad)

    def test_other_keypad(self):
        self.assertEqual(letter_combinations("23", GREEK_KEYPAD),
                         ["αδ", "αε", "αζ", "βδ", "βε", "βζ", "γδ", "γε", "γζ"])
        self.assertEqual(letter_combinations("01", {0: "x", 1: "yz"}), ["xy", "xz"])

    def test_keys_with_different_letter_counts(self):
        keypad = {2: "ab", 3: "c", 4: "def"}
        for digits in ("234", "323", "42", "33", "4334"):
            with self.subTest(digits=digits):
                self.assertEqual(letter_combinations(digits, keypad),
                                 brute_combinations(digits, keypad))

    def test_long_number_with_one_letter_per_key(self):
        self.assertEqual(letter_combinations("2" * 5000, {2: "a"}), ["a" * 5000])


class WordMatchCases:
    """Shared cases. Each subclass says how to answer one whole-number query."""

    def match(self, number, words, keypad=KEYPAD):
        raise NotImplementedError

    def test_source_examples(self):
        self.assertEqual(self.match("228", ["cat", "bat", "act", "cab"], SMALL_KEYPAD),
                         ["cat", "bat", "act"])
        self.assertEqual(self.match("2273377", ["careers", "career", "car"]), ["careers"])
        self.assertEqual(self.match("54653346", ["linkedin", "linkedgo", "careers"]),
                         ["linkedin", "linkedgo"])

    def test_length_must_be_equal(self):
        self.assertEqual(self.match("22", ["cat", "c", "ca"]), ["ca"])
        self.assertEqual(self.match("2288", ["cat", "act"]), [])

    def test_first_seen_order_and_repeats(self):
        self.assertEqual(self.match("228", ["cat", "act", "cat", "bat", "act"]), ["cat", "act", "bat"])

    def test_empty_inputs(self):
        self.assertEqual(self.match("228", []), [])
        self.assertEqual(self.match("", ["cat"]), [])
        self.assertEqual(self.match("", []), [])

    def test_zero_and_one_match_nothing(self):
        for number in ("0", "1", "1228", "2280", "2208"):
            with self.subTest(number=number):
                self.assertEqual(self.match(number, ["cat", "act", "a"]), [])

    def test_characters_without_a_key(self):
        words = ["Cat", "c-t", "ca1", "228", "caf\u00e9", "cat"]
        self.assertEqual(self.match("228", words), ["cat"])
        self.assertEqual(self.match("2233", words), [])

    def test_other_keypad(self):
        self.assertEqual(self.match("23", ["αδ", "γε", "δα", "ad"], GREEK_KEYPAD), ["αδ", "γε"])
        self.assertEqual(self.match("0", ["x"], {0: "x"}), ["x"])

    def test_bad_input(self):
        for number in BAD_NUMBERS:
            with self.subTest(number=number), self.assertRaises(ValueError):
                self.match(number, ["cat"])
        for words in BAD_WORD_LISTS:
            with self.subTest(words=words), self.assertRaises(ValueError):
                self.match("228", words)
        for keypad in BAD_KEYPADS:
            with self.subTest(keypad=keypad), self.assertRaises(ValueError):
                self.match("2", ["a"], keypad)

    def test_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(400):
            words = ["".join(rng.choice("abcdpsz-") for _ in range(rng.randint(1, 4)))
                     for _ in range(rng.randint(0, 25))]
            number = "".join(rng.choice("2223791") for _ in range(rng.randint(0, 4)))
            self.assertEqual(self.match(number, words), brute_match(number, words, KEYPAD))

    def test_agrees_with_letter_combinations(self):
        rng = random.Random(3)
        words = ["".join(rng.choice("abcdef") for _ in range(3)) for _ in range(150)]
        for number in ("222", "232", "333"):
            spelled = set(letter_combinations(number))
            expected = list(dict.fromkeys(w for w in words if w in spelled))
            self.assertEqual(self.match(number, words), expected)

    def test_largest_sizes(self):
        words = ["".join(p) for p in itertools.product("abcdefghij", repeat=5)]
        self.assertEqual(len(words), 100_000)
        self.assertEqual(len(self.match("23452", words)), 3 * 3 * 3 * 1 * 3)
        long_word = "ab" * 50_000
        self.assertEqual(self.match("2" * 100_000, ["a", long_word, "b"]), [long_word])


class WordsForNumber(WordMatchCases, unittest.TestCase):
    def match(self, number, words, keypad=KEYPAD):
        return words_for_number(number, words, keypad)


class DirectoryLookup(WordMatchCases, unittest.TestCase):
    def match(self, number, words, keypad=KEYPAD):
        return KeypadDirectory(words, keypad).lookup(number)

    def test_many_queries_and_no_shared_result(self):
        directory = KeypadDirectory(["cat", "careers", "act"])
        first = directory.lookup("228")
        first.append("junk")
        self.assertEqual(directory.lookup("228"), ["cat", "act"])
        self.assertEqual(directory.lookup("2273377"), ["careers"])
        self.assertEqual(directory.lookup("999"), [])


class SharedLookup(WordMatchCases, unittest.TestCase):
    def match(self, number, words, keypad=KEYPAD):
        return SharedKeypadDirectory(words, keypad).lookup(number)


class AnswerRequest(unittest.TestCase):
    def parse(self, reply):
        return json.loads(reply)

    def ask(self, number, words):
        return self.parse(answer_request(json.dumps({"phoneNumber": number, "knownWords": words})))

    def test_source_examples(self):
        self.assertEqual(self.ask("2273377", ["careers", "career", "car"]), ["careers"])
        self.assertEqual(self.ask("54653346", ["linkedin", "linkedgo", "careers"]),
                         ["linkedin", "linkedgo"])
        self.assertEqual(self.ask("228", []), [])

    def test_bad_requests(self):
        for text in ("not json", "[]", "{}", '{"phoneNumber": "2"}', '{"knownWords": []}',
                     '{"phoneNumber": 2, "knownWords": []}',
                     '{"phoneNumber": "2", "knownWords": "a"}',
                     '{"phoneNumber": "2", "knownWords": {"a": 1}}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                answer_request(text)

    def test_deeply_nested_request(self):
        for text in ("[" * 200_000, '{"phoneNumber":' * 200_000):
            with self.assertRaises(ValueError):
                answer_request(text)


class Typeahead(unittest.TestCase):
    WORDS = ["careers", "cat", "car", "bat", "cat", "dog", "c-t"]

    def test_suggestions(self):
        directory = TypeaheadDirectory(self.WORDS)
        self.assertEqual(directory.suggest("22"), ["careers", "cat", "car", "bat"])
        self.assertEqual(directory.suggest("227"), ["careers", "car"])
        self.assertEqual(directory.suggest("2273377"), ["careers"])
        self.assertEqual(directory.suggest("22733777"), [])
        self.assertEqual(directory.suggest("1"), [])

    def test_no_digits_yet(self):
        directory = TypeaheadDirectory(self.WORDS)
        self.assertEqual(directory.suggest(""), ["careers", "cat", "car", "bat", "dog"])
        self.assertEqual(TypeaheadDirectory([]).suggest(""), [])

    def test_limit(self):
        directory = TypeaheadDirectory(self.WORDS)
        self.assertEqual(directory.suggest("22", 0), [])
        self.assertEqual(directory.suggest("22", 2), ["careers", "cat"])
        self.assertEqual(directory.suggest("22", 99), ["careers", "cat", "car", "bat"])
        for limit in (-1, True, 1.0, "2"):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                directory.suggest("22", limit)

    def test_result_is_a_copy(self):
        directory = TypeaheadDirectory(["cat"])
        directory.suggest("2").append("junk")
        self.assertEqual(directory.suggest("2"), ["cat"])

    def test_bad_input(self):
        for number in BAD_NUMBERS:
            with self.subTest(number=number), self.assertRaises(ValueError):
                TypeaheadDirectory(["cat"]).suggest(number)
        for words in BAD_WORD_LISTS:
            with self.subTest(words=words), self.assertRaises(ValueError):
                TypeaheadDirectory(words)

    def test_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(200):
            words = ["".join(rng.choice("abdp-") for _ in range(rng.randint(1, 5)))
                     for _ in range(rng.randint(0, 25))]
            directory = TypeaheadDirectory(words)
            for _ in range(5):
                digits = "".join(rng.choice("237") for _ in range(rng.randint(0, 4)))
                limit = rng.randint(0, 6)
                self.assertEqual(directory.suggest(digits, limit),
                                 brute_match(digits, words, KEYPAD, whole=False)[:limit])

    def test_long_word(self):
        word = "a" * 20_000
        self.assertEqual(TypeaheadDirectory([word]).suggest("2" * 20_000), [word])


class SharedUpdates(unittest.TestCase):
    def setUp(self):
        # Switch threads far more often than normal, so a race has a real chance to show up.
        self.addCleanup(sys.setswitchinterval, sys.getswitchinterval())
        sys.setswitchinterval(1e-6)

    def run_threads(self, jobs):
        errors = []

        def guarded(job):
            try:
                job()
            except BaseException as error:  # a failure in a thread must fail the test
                errors.append(error)

        threads = [threading.Thread(target=guarded, args=(job,)) for job in jobs]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        if errors:
            raise errors[0]

    def test_add_and_replace(self):
        directory = SharedKeypadDirectory(["cat"])
        self.assertEqual(directory.version, 0)
        self.assertEqual(directory.add_words(["act", "cat"]), 1)
        self.assertEqual(directory.lookup("228"), ["cat", "act"])
        self.assertEqual(directory.replace_words(["bat"]), 2)
        self.assertEqual(directory.lookup("228"), ["bat"])
        self.assertEqual(directory.lookup_many(["228", "999"]), (2, [["bat"], []]))
        self.assertEqual(directory.version, 2)

    def test_bad_update_changes_nothing(self):
        directory = SharedKeypadDirectory(["cat"])
        for words in BAD_WORD_LISTS:
            with self.subTest(words=words):
                with self.assertRaises(ValueError):
                    directory.add_words(words)
                with self.assertRaises(ValueError):
                    directory.replace_words(words)
        self.assertEqual((directory.version, directory.lookup("228")), (0, ["cat"]))

    def test_later_keypad_change_has_no_effect(self):
        keypad = {2: "abc", 8: "tuv"}
        directory = SharedKeypadDirectory(["cat"], keypad)
        keypad[2] = "xyz"
        directory.add_words(["act"])
        self.assertEqual(directory.lookup("228"), ["cat", "act"])

    def test_no_update_is_lost(self):
        directory = SharedKeypadDirectory()
        start = threading.Barrier(8)
        words = ["".join(p) for p in itertools.product("abc", repeat=5)][:200]

        def add(part):
            start.wait()
            for word in part:
                directory.add_words([word])

        self.run_threads([lambda k=k: add(words[k::8]) for k in range(8)])
        self.assertEqual(sorted(directory.lookup("22222")), sorted(words))
        self.assertEqual(directory.version, len(words))

    def test_one_call_sees_one_version(self):
        even, odd = ["cat", "act"], ["bat"]
        directory = SharedKeypadDirectory(even)
        done = threading.Event()

        def write():
            try:
                for i in range(1, 1501):
                    directory.replace_words(odd if i % 2 else even)
            finally:
                done.set()

        def read():
            last = 0
            while not done.is_set():
                version, answers = directory.lookup_many(["228"] * 20)
                self.assertGreaterEqual(version, last)
                self.assertEqual(answers, [odd if version % 2 else even] * 20)
                last = version

        self.run_threads([write, read, read, read])


if __name__ == "__main__":
    unittest.main()

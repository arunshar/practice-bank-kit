import random
import time
import unittest

from solution import (
    redact,
    redact_in_sequence,
    redact_many_keys,
    redact_with_options,
)

BASE = (redact, redact_many_keys, redact_with_options)
ALL = BASE + (redact_in_sequence,)


def brute_force(document, replacements, whole_words=False, ignore_case=False):
    """Try every key at every start. Only used with ASCII text."""

    def same(a, b):
        return a.lower() == b.lower() if ignore_case else a == b

    def cuts_word(i):
        if not whole_words or i == 0 or i == len(document):
            return False
        a, b = document[i - 1], document[i]
        return (a.isalnum() or a == "_") and (b.isalnum() or b == "_")

    out = ""
    i = 0
    while i < len(document):
        hits = [
            key
            for key in replacements
            if same(document[i:i + len(key)], key)
            and not cuts_word(i)
            and not cuts_word(i + len(key))
        ]
        if hits:
            key = max(hits, key=len)
            out += replacements[key]
            i += len(key)
        else:
            out += document[i]
            i += 1
    return out


class Shared(unittest.TestCase):
    def check(self, document, replacements, expected, functions=BASE):
        for fn in functions:
            with self.subTest(fn=fn.__name__):
                self.assertEqual(fn(document, replacements), expected)


class ExampleTests(Shared):
    def test_source_pair(self):
        self.check("John Smith", {"John Smith": "name"}, "name", ALL)

    def test_example_1_repeated_name(self):
        self.check(
            "John Smith booked a room. Please call John Smith.",
            {"John Smith": "name"},
            "name booked a room. Please call name.",
            ALL,
        )

    def test_example_2_longest_key_in_either_order(self):
        for keys in (["John", "John Smith"], ["John Smith", "John"]):
            values = {"John": "first", "John Smith": "name"}
            self.check("John Smith met John.", {k: values[k] for k in keys},
                       "name met first.")

    def test_example_3_replacement_is_a_key(self):
        self.check("cat dog", {"cat": "dog", "dog": "cat"}, "dog cat")

    def test_example_4_earlier_start_wins(self):
        self.check("Mary Ann Lee", {"Mary Ann": "A", "Ann Lee": "B"}, "A Lee")
        self.check("abcdef", {"ab": "1", "bcdef": "2"}, "1cdef")

    def test_example_5_inside_a_word(self):
        self.check("John Smithson", {"John Smith": "name"}, "nameson", ALL)


class EdgeTests(Shared):
    def test_empty_inputs(self):
        self.check("", {"a": "x"}, "", ALL)
        self.check("", {}, "", ALL)
        self.check("some text", {}, "some text", ALL)

    def test_no_match(self):
        self.check("Jane Doe", {"John Smith": "name"}, "Jane Doe", ALL)
        self.check("john smith", {"John Smith": "name"}, "john smith", ALL)
        self.check("John  Smith", {"John Smith": "name"}, "John  Smith", ALL)

    def test_partial_key_at_the_end(self):
        self.check("I met John Smi", {"John Smith": "name"}, "I met John Smi", ALL)

    def test_empty_replacement_deletes(self):
        self.check("a secret b", {"secret": ""}, "a  b", ALL)
        self.check("secret", {"secret": ""}, "", ALL)
        # The text that closes up around a deletion is not searched again.
        self.check("aabb", {"ab": ""}, "ab", ALL)

    def test_empty_replacement_of_the_longest_key(self):
        self.check("abc", {"ab": "x", "abc": ""}, "")

    def test_touching_and_leftover(self):
        self.check("aaaa", {"aa": "x"}, "xx", ALL)
        self.check("aaa", {"aa": "x"}, "xa", ALL)

    def test_failed_long_key_falls_back(self):
        self.check("abcx", {"ab": "1", "abcd": "2"}, "1cx")

    def test_short_key_found_after_failed_long_key(self):
        self.check("abcx", {"abcd": "1", "bc": "2"}, "a2x")

    def test_inserted_text_does_not_join_with_the_rest(self):
        self.check("xb", {"x": "a", "ab": "!"}, "ab")

    def test_special_characters_are_literal(self):
        self.check("a.b axb $1 \\1", {"a.b": "\\1", "$1": "a.b"}, "\\1 axb a.b \\1")
        self.check("Zo\u00eb \u5317\u4eac", {"Zo\u00eb": "N", "\u5317\u4eac": "C"},
                   "N C", ALL)
        self.check("John\nSmith", {"John\nSmith": "name"}, "name", ALL)

    def test_input_is_not_changed(self):
        replacements = {"a": "b", "A": "b"}
        for fn in ALL:
            fn("a A", replacements)
        redact_with_options("a A", replacements, ignore_case=True)
        self.assertEqual(list(replacements.items()), [("a", "b"), ("A", "b")])


class SequenceTests(unittest.TestCase):
    def test_inserted_text_is_replaced_again(self):
        self.assertEqual(
            redact_in_sequence("cat dog", {"cat": "dog", "dog": "cat"}), "cat cat")

    def test_order_matters(self):
        document = "John Smith"
        self.assertEqual(
            redact_in_sequence(document, {"John": "first", "John Smith": "name"}),
            "first Smith")
        self.assertEqual(
            redact_in_sequence(document, {"John Smith": "name", "John": "first"}),
            "name")


class OptionTests(unittest.TestCase):
    def test_whole_words(self):
        replacements = {"John Smith": "name", "Ann": "A"}
        cases = {
            "John Smithson": "John Smithson",
            "John Smith's bag": "name's bag",
            "(John Smith)": "(name)",
            "Ann Annie JoAnn Ann_1 Ann2 Ann": "A Annie JoAnn Ann_1 Ann2 A",
        }
        for document, expected in cases.items():
            with self.subTest(document=document):
                self.assertEqual(
                    redact_with_options(document, replacements, whole_words=True),
                    expected)

    def test_shorter_key_when_the_longer_one_cuts_a_word(self):
        self.assertEqual(
            redact_with_options("John Smithson", {"John": "J", "John Smith": "N"},
                                whole_words=True),
            "J Smithson")

    def test_key_that_ends_in_punctuation(self):
        self.assertEqual(
            redact_with_options("C++11", {"C++": "lang"}, whole_words=True), "lang11")

    def test_ignore_case(self):
        self.assertEqual(
            redact_with_options("JOHN SMITH and John smith, Bob",
                                {"John Smith": "Name"}, ignore_case=True),
            "Name and Name, Bob")

    def test_both_options(self):
        self.assertEqual(
            redact_with_options("ANN annie", {"Ann": "x"}, whole_words=True,
                                ignore_case=True),
            "x annie")

    def test_characters_that_change_length_when_folded(self):
        self.assertEqual(
            redact_with_options("\u0130\u0130 ANN \u00df ss", {"ann": "x", "SS": "y"},
                                ignore_case=True),
            "\u0130\u0130 x \u00df y")

    def test_keys_that_become_equal(self):
        self.assertEqual(
            redact_with_options("ANN", {"Ann": "x", "ann": "x"}, ignore_case=True), "x")
        with self.assertRaises(ValueError):
            redact_with_options("ANN", {"Ann": "x", "ann": "y"}, ignore_case=True)
        self.assertEqual(redact_with_options("Ann ann", {"Ann": "x", "ann": "y"}), "x y")


class UnicodeTests(unittest.TestCase):
    def test_whole_words_keep_a_letter_with_its_accent(self):
        # "Jose" plus a combining accent is one word, so "Jose" must not match.
        document = "Jose\u0301 Jose"
        self.assertEqual(redact(document, {"Jose": "N"}), "N\u0301 N")
        self.assertEqual(
            redact_with_options(document, {"Jose": "N"}, whole_words=True),
            "Jose\u0301 N")

    def test_whole_words_with_letters_outside_ascii(self):
        self.assertEqual(
            redact_with_options("Ann\u00e9 \u0661Ann Ann", {"Ann": "x"}, whole_words=True),
            "Ann\u00e9 \u0661Ann x")

    def test_ignore_case_keeps_the_casing_of_unmatched_text(self):
        self.assertEqual(
            redact_with_options("\u00c9VA \u1e9e Bob", {"\u00e9va": "N", "\u00df": "S"},
                                ignore_case=True),
            "N S Bob")


class ValidationTests(unittest.TestCase):
    def test_bad_input(self):
        bad = [
            ("a", {"": "x"}),
            ("", {"": "x"}),
            ("a", {"a": "x", "": ""}),
            ("a", {3: "x"}),
            ("a", {"a": None}),
            (None, {"a": "x"}),
            (b"a", {"a": "x"}),
        ]
        for fn in ALL:
            for document, replacements in bad:
                with self.subTest(fn=fn.__name__, args=(document, replacements)):
                    with self.assertRaises(ValueError):
                        fn(document, replacements)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(35)
        for _ in range(4000):
            letters = rng.choice(["ab", "ab ", "abAB ", "a_b."])
            document = "".join(
                rng.choice(letters) for _ in range(rng.randint(0, 18)))
            replacements = {}
            for _ in range(rng.randint(0, 6)):
                key = "".join(rng.choice(letters) for _ in range(rng.randint(1, 5)))
                # The value depends only on the caseless key, so none clash.
                replacements[key] = "" if len(key) == 4 else "<" + key.lower() + ">"
            with self.subTest(document=document, replacements=replacements):
                expected = brute_force(document, replacements)
                self.assertEqual(redact(document, replacements), expected)
                self.assertEqual(redact_many_keys(document, replacements), expected)
                for words in (False, True):
                    for case in (False, True):
                        self.assertEqual(
                            redact_with_options(document, replacements, words, case),
                            brute_force(document, replacements, words, case))


class ScaleTests(unittest.TestCase):
    def test_many_keys(self):
        rng = random.Random(350)
        replacements = {}
        while len(replacements) < 20000:
            key = "".join(rng.choice("abcdefgh") for _ in range(rng.randint(4, 9)))
            replacements[key] = str(len(replacements))
        document = " ".join(rng.sample(sorted(replacements), 3000))
        expected = " ".join(replacements[w] for w in document.split())
        self.assertEqual(redact(document, replacements), expected)
        self.assertEqual(redact_many_keys(document, replacements), expected)

    def test_long_keys_that_almost_match(self):
        # Checking every start separately needs about 450 million steps here.
        document = "a" * 150000
        replacements = {"a" * 3000 + "b": "x", "b" + "a" * 3000: "y"}
        start = time.perf_counter()
        self.assertEqual(redact_many_keys(document, replacements), document)
        self.assertLess(time.perf_counter() - start, 5.0)

    def test_very_long_key(self):
        text = "ab" * 5000
        for fn in ALL:
            self.assertEqual(fn("-" + text + "-", {text: "x"}), "-x-")


if __name__ == "__main__":
    unittest.main()

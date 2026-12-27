"""Tests for p011. They import only public names from the module solution."""

import itertools
import json
import random
import re
import unittest

from solution import (
    MAX_DECODED_LENGTH,
    MAX_PIECE_LENGTH,
    decode_json,
    decode_run_length,
    decode_stream,
    encode_run_length,
)

# The last two are an Arabic-Indic 3 and a superscript 2. str.isdigit accepts both.
MALFORMED = ["3", "3a", "0a", " a", "a 2", "a-2", "a+2", "a2.5", "a_2", "a2\n",
             "é2", "[", "`", "@", "{", "a/", "a:", "a\u0663", "a\u00b2"]


def brute_decode(s):
    """Expand one copy at a time from a regular-expression split."""
    out = ""
    for letter, digits in re.findall(r"([A-Za-z])([0-9]*)", s):
        copies = 1 if digits == "" else int(digits)
        for _ in range(copies):
            out += letter
    return out


def brute_encode(text):
    """Encode with groupby, a different route from an index scan."""
    out = ""
    for letter, group in itertools.groupby(text):
        size = len(list(group))
        out += letter + (str(size) if size > 1 else "")
    return out


def random_encoded(rng):
    counts = ["", "", "0", "1", "2", "9", "10", "11", "03", "00", "25"]
    size = rng.randrange(0, 9)
    return "".join(rng.choice("abzAZ") + rng.choice(counts) for _ in range(size))


def random_chunks(rng, s):
    cuts = sorted(rng.randrange(0, len(s) + 1) for _ in range(rng.randrange(0, 5)))
    edges = [0] + cuts + [len(s)]
    return [s[a:b] for a, b in zip(edges, edges[1:])]


class DecodeTests(unittest.TestCase):
    def test_examples(self):
        cases = {
            "a5b3c": "aaaaabbbc",  # from the source
            "a12b": "aaaaaaaaaaaab",  # from the source
            "": "",
            "abc": "abc",
            "a0b2": "bb",
            "a2a3": "aaaaa",
            "a03": "aaa",
        }
        for s, expected in cases.items():
            with self.subTest(s=s):
                self.assertEqual(decode_run_length(s), expected)

    def test_missing_count_at_each_position(self):
        self.assertEqual(decode_run_length("c"), "c")
        self.assertEqual(decode_run_length("ca2"), "caa")
        self.assertEqual(decode_run_length("a2cb2"), "aacbb")
        self.assertEqual(decode_run_length("a2c"), "aac")

    def test_zero_counts(self):
        self.assertEqual(decode_run_length("a0"), "")
        self.assertEqual(decode_run_length("a00b0"), "")
        self.assertEqual(decode_run_length("ab0c"), "ac")

    def test_explicit_one_and_long_counts(self):
        self.assertEqual(decode_run_length("a1b1"), "ab")
        self.assertEqual(decode_run_length("a10"), "a" * 10)
        self.assertEqual(decode_run_length("x1234y"), "x" * 1234 + "y")

    def test_alphabet_ends_and_case(self):
        self.assertEqual(decode_run_length("a2A2z2Z2"), "aaAAzzZZ")

    def test_malformed_input(self):
        for s in MALFORMED:
            with self.subTest(s=s), self.assertRaises(ValueError):
                decode_run_length(s)

    def test_length_limit_is_inclusive(self):
        limit = MAX_DECODED_LENGTH
        self.assertEqual(decode_run_length(f"a{limit}"), "a" * limit)
        self.assertEqual(decode_run_length(f"a{limit - 1}b"), "a" * (limit - 1) + "b")
        for s in (f"a{limit + 1}", f"a{limit}b", f"a{limit - 1}b2"):
            with self.subTest(s=s), self.assertRaises(ValueError):
                decode_run_length(s)

    def test_huge_counts_are_refused(self):
        for s in ("a999999999999", "a" + "9" * 99_999):
            with self.subTest(size=len(s)), self.assertRaises(ValueError):
                decode_run_length(s)

    def test_largest_inputs(self):
        self.assertEqual(decode_run_length("ab" * 50_000), "ab" * 50_000)
        self.assertEqual(decode_run_length("a0" * 50_000), "")
        self.assertEqual(decode_run_length("a" + "0" * 99_998 + "7"), "a" * 7)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(3000):
            s = random_encoded(rng)
            self.assertEqual(decode_run_length(s), brute_decode(s), s)


class JsonTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(decode_json('{"s": "a5b3c"}'), '"aaaaabbbc"')
        self.assertEqual(decode_json('{"s": "a12b"}'), '"aaaaaaaaaaaab"')

    def test_empty_and_extra_key(self):
        self.assertEqual(json.loads(decode_json('{"s": ""}')), "")
        self.assertEqual(json.loads(decode_json('{"s": "b2", "t": 1}')), "bb")

    def test_bad_input(self):
        bad = ["", "a5", "[]", '"a5"', "null", "{}", '{"s": 5}', '{"s": null}',
               '{"s": ["a"]}', '{"s": "5a"}']
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                decode_json(text)

    def test_very_deep_json_is_a_value_error(self):
        with self.assertRaises(ValueError):
            decode_json("[" * 200_000)

    def test_huge_number_under_an_extra_key_is_ignored(self):
        text = '{"s": "b2", "t": ' + "9" * 5000 + "}"
        self.assertEqual(decode_json(text), '"bb"')


class EncodeTests(unittest.TestCase):
    def test_fixed_cases(self):
        cases = {"": "", "a": "a", "aa": "a2", "aaaaabbbc": "a5b3c", "abc": "abc",
                 "aAa": "aAa", "aba": "aba", "a" * 9: "a9", "a" * 10 + "b": "a10b"}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(encode_run_length(text), expected)

    def test_bad_characters(self):
        for text in ("1", "a1", "a b", "é", "aa\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                encode_run_length(text)

    def test_random_round_trip_and_size(self):
        rng = random.Random(12)
        for _ in range(2000):
            text = "".join(rng.choice("abZ") * rng.randrange(1, 13)
                           for _ in range(rng.randrange(0, 7)))
            encoded = encode_run_length(text)
            self.assertEqual(encoded, brute_encode(text))
            self.assertEqual(decode_run_length(encoded), text)
            self.assertLessEqual(len(encoded), len(text))


class StreamTests(unittest.TestCase):
    def test_every_split_of_one_string(self):
        s = "a12b0c"
        for i in range(len(s) + 1):
            for j in range(i, len(s) + 1):
                chunks = [s[:i], s[i:j], s[j:]]
                with self.subTest(chunks=chunks):
                    self.assertEqual("".join(decode_stream(chunks)), "a" * 12 + "c")

    def test_empty_inputs(self):
        for chunks in ([], [""], ["", ""], ["a0"]):
            with self.subTest(chunks=chunks):
                self.assertEqual(list(decode_stream(chunks)), [])

    def test_piece_sizes(self):
        for count in (MAX_PIECE_LENGTH - 1, MAX_PIECE_LENGTH,
                      MAX_PIECE_LENGTH + 1, 3 * MAX_PIECE_LENGTH):
            with self.subTest(count=count):
                pieces = list(decode_stream([f"a{count}", "b0c"]))
                self.assertEqual("".join(pieces), "a" * count + "c")
                self.assertTrue(all(0 < len(p) <= MAX_PIECE_LENGTH for p in pieces))

    def test_output_beyond_the_decode_limit(self):
        first = list(itertools.islice(decode_stream(["a999999", "999999"]), 3))
        self.assertEqual(len(first), 3)
        self.assertEqual(set("".join(first)), {"a"})

    def test_malformed_input(self):
        for s in MALFORMED:
            with self.subTest(s=s), self.assertRaises(ValueError):
                list(decode_stream(list(s)))

    def test_good_text_comes_before_the_error(self):
        stream = decode_stream(["a2b", "3?"])
        self.assertEqual(next(stream), "aa")
        with self.assertRaises(ValueError):
            list(stream)

    def test_random_chunks(self):
        rng = random.Random(13)
        for _ in range(2000):
            s = random_encoded(rng)
            chunks = random_chunks(rng, s)
            self.assertEqual("".join(decode_stream(chunks)), brute_decode(s), chunks)


if __name__ == "__main__":
    unittest.main()

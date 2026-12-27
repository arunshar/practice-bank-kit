"""Tests for h045. They import only public names from the module solution."""

import itertools
import random
import re
import unittest

from solution import (
    MAX_DECODED_LENGTH,
    MAX_PIECE_LENGTH,
    decode,
    decode_any,
    decode_short,
    decode_stream,
    decode_symbol_first,
    encode,
    encode_any,
    encode_short,
    encode_stream,
    encode_symbol_first,
)

# A superscript 2 and an Arabic-Indic 3. str.isdigit accepts both.
ODD_DIGITS = "\u00b2\u0663"


def brute_runs(text):
    """List (length, character) with groupby, a different route from an index scan."""
    return [(len(list(group)), ch) for ch, group in itertools.groupby(text)]


def brute_decode(encoded):
    """Expand one copy at a time from a regular-expression split."""
    out = ""
    for digits, ch in re.findall(r"([0-9]+)([^0-9])", encoded, flags=re.DOTALL):
        for _ in range(int(digits)):
            out += ch
    return out


def random_text(rng, alphabet):
    return "".join(rng.choice(alphabet) * rng.choice([1, 1, 2, 3, 9, 10, 11, 25])
                   for _ in range(rng.randrange(0, 8)))


def random_chunks(rng, s):
    cuts = sorted(rng.randrange(0, len(s) + 1) for _ in range(rng.randrange(0, 5)))
    edges = [0] + cuts + [len(s)]
    return [s[a:b] for a, b in zip(edges, edges[1:])]


class EncodeTests(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = {"aaaaabbbc": "5a3b1c", "abc": "1a1b1c", "aabaa": "2a1b2a", "": "",
                 "z": "1z", "a" * 9: "9a", "a" * 10 + "b": "10a1b", "aAa": "1a1A1a",
                 "  \n\n\n": "2 3\n", "::/": "2:1/"}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(encode(text), expected)

    def test_ascii_digits_are_refused(self):
        for text in ["a1", "0", "9", "5a", "aa7bb"]:
            for function in (encode, encode_short, encode_symbol_first):
                with self.subTest(text=text, f=function.__name__):
                    with self.assertRaises(ValueError):
                        function(text)

    def test_other_digits_are_ordinary_characters(self):
        text = ODD_DIGITS[0] * 2 + ODD_DIGITS[1]
        self.assertEqual(encode(text), "2" + ODD_DIGITS[0] + "1" + ODD_DIGITS[1])
        self.assertEqual(decode(encode(text)), text)

    def test_counts_that_gain_a_digit(self):
        for n in (9, 10, 99, 100, 999, 1000):
            with self.subTest(n=n):
                self.assertEqual(encode("a" * n + "b" * n), f"{n}a{n}b")
                self.assertEqual("".join(encode_stream(["a" * n, "b" * n])), f"{n}a{n}b")

    def test_code_points_are_not_merged(self):
        # An accent as its own code point, an emoji, a full-width 1 and a null character.
        text = "e\u0301e\u0301\U0001f3e0\U0001f3e0\uff11\x00\x00"
        encoded = "1e1\u03011e1\u03012\U0001f3e01\uff112\x00"
        self.assertEqual(encode(text), encoded)
        self.assertEqual(decode(encoded), text)
        self.assertEqual("".join(decode_stream(list(encoded))), text)

    def test_random_against_brute_force(self):
        rng = random.Random(45)
        for _ in range(2000):
            text = random_text(rng, "abZ :\n" + ODD_DIGITS)
            expected = "".join(f"{n}{ch}" for n, ch in brute_runs(text))
            self.assertEqual(encode(text), expected)
            self.assertEqual(decode(expected), text)
            self.assertLessEqual(len(expected), 2 * len(text))


class DecodeTests(unittest.TestCase):
    def test_examples_and_edges(self):
        cases = {"5a3b1c": "aaaaabbbc", "12a1b": "a" * 12 + "b", "2a3a": "aaaaa",
                 "": "", "03a": "aaa", "10a": "a" * 10, "2 1\n": "  \n",
                 "1234x1y": "x" * 1234 + "y"}
        for encoded, expected in cases.items():
            with self.subTest(encoded=encoded):
                self.assertEqual(decode(encoded), expected)

    def test_malformed_input(self):
        for encoded in ["3", "a", "a3", "2a3", "2ab", "0a", "00a", "2a0b", "-2a",
                        ODD_DIGITS[0] + "a"]:
            with self.subTest(encoded=encoded), self.assertRaises(ValueError):
                decode(encoded)

    def test_large_inputs(self):
        self.assertEqual(decode("1a1b" * 25_000), "ab" * 25_000)
        self.assertEqual(decode("0" * 99_998 + "7a"), "a" * 7)
        self.assertEqual(encode("ab" * 50_000), "1a1b" * 50_000)

    def test_random_against_brute_force(self):
        rng = random.Random(46)
        counts = ["1", "2", "9", "10", "11", "03", "25"]
        for _ in range(2000):
            encoded = "".join(rng.choice(counts) + rng.choice("ab:\n")
                              for _ in range(rng.randrange(0, 9)))
            self.assertEqual(decode(encoded), brute_decode(encoded))


class LimitTests(unittest.TestCase):
    def test_limit_is_inclusive_for_every_decoder(self):
        n = MAX_DECODED_LENGTH
        forms = {
            decode: "{}{}".format,
            decode_short: "{}{}".format,
            decode_symbol_first: lambda count, ch: f"{ch}{count}",
            decode_any: "{}:{}".format,
        }
        for function, form in forms.items():
            with self.subTest(f=function.__name__):
                self.assertEqual(function(form(n, "a")), "a" * n)
                self.assertEqual(function(form(n - 1, "a") + form(1, "b")),
                                 "a" * (n - 1) + "b")
                for bad in (form(n + 1, "a"), form(n, "a") + form(1, "b"),
                            form("9" * 50_000, "a")):
                    with self.assertRaises(ValueError):
                        function(bad)


class ShortTests(unittest.TestCase):
    def test_fixed_cases(self):
        for text, encoded in {"": "", "aaaaabbbc": "5a3bc", "abc": "abc",
                              "aab": "2ab", "a" * 10: "10a"}.items():
            with self.subTest(text=text):
                self.assertEqual(encode_short(text), encoded)
                self.assertEqual(decode_short(encoded), text)
        self.assertEqual(decode_short("1a2a"), "aaa")

    def test_malformed_input(self):
        for encoded in ["3", "a3", "0a", "ab00c"]:
            with self.subTest(encoded=encoded), self.assertRaises(ValueError):
                decode_short(encoded)


class SymbolFirstTests(unittest.TestCase):
    def test_fixed_cases(self):
        for text, encoded in {"": "", "aaaaabbbc": "a5b3c", "abc": "abc",
                              "abb": "ab2", "a" * 12 + "b": "a12b"}.items():
            with self.subTest(text=text):
                self.assertEqual(encode_symbol_first(text), encoded)
                self.assertEqual(decode_symbol_first(encoded), text)
        self.assertEqual(decode_symbol_first("a2a03"), "aaaaa")

    def test_malformed_input(self):
        for encoded in ["3", "3a", "a0", "ab00c"]:
            with self.subTest(encoded=encoded), self.assertRaises(ValueError):
                decode_symbol_first(encoded)


class OptionalCountTests(unittest.TestCase):
    def test_random_round_trip_and_size(self):
        rng = random.Random(47)
        for _ in range(2000):
            text = random_text(rng, "abZ :\n" + ODD_DIGITS)
            runs = brute_runs(text)
            short = "".join((str(n) if n > 1 else "") + ch for n, ch in runs)
            after = "".join(ch + (str(n) if n > 1 else "") for n, ch in runs)
            self.assertEqual(encode_short(text), short)
            self.assertEqual(encode_symbol_first(text), after)
            self.assertEqual(decode_short(short), text)
            self.assertEqual(decode_symbol_first(after), text)
            self.assertLessEqual(len(short), len(text))


class AnyTextTests(unittest.TestCase):
    def test_fixed_cases(self):
        for text, encoded in {"": "", "aaa77": "3:a2:7", ":::": "3::", "1:1": "1:11::1:1",
                              "0" * 11: "11:0"}.items():
            with self.subTest(text=text):
                self.assertEqual(encode_any(text), encoded)
                self.assertEqual(decode_any(encoded), text)

    def test_malformed_input(self):
        for encoded in ["3", "3:", "3a", ":a", "a", "0:a", "2:ab", "2:a3", "2:a3:"]:
            with self.subTest(encoded=encoded), self.assertRaises(ValueError):
                decode_any(encoded)

    def test_random_round_trip(self):
        rng = random.Random(48)
        for _ in range(2000):
            text = random_text(rng, "a019:\n" + ODD_DIGITS)
            expected = "".join(f"{n}:{ch}" for n, ch in brute_runs(text))
            self.assertEqual(encode_any(text), expected)
            self.assertEqual(decode_any(expected), text)


class StreamTests(unittest.TestCase):
    def test_every_split_of_one_string(self):
        text, encoded = "aaaabcc", "4a1b2c"
        for i in range(len(text) + 1):
            for j in range(i, len(text) + 1):
                chunks = [text[:i], text[i:j], text[j:]]
                self.assertEqual(list(encode_stream(chunks)), ["4a", "1b", "2c"], chunks)
        encoded = "12a10b3c"
        for i in range(len(encoded) + 1):
            for j in range(i, len(encoded) + 1):
                chunks = [encoded[:i], encoded[i:j], encoded[j:]]
                self.assertEqual("".join(decode_stream(chunks)),
                                 "a" * 12 + "b" * 10 + "ccc", chunks)

    def test_empty_inputs(self):
        for chunks in ([], [""], ["", ""]):
            self.assertEqual(list(encode_stream(chunks)), [])
            self.assertEqual(list(decode_stream(chunks)), [])

    def test_piece_sizes(self):
        for count in (MAX_PIECE_LENGTH - 1, MAX_PIECE_LENGTH,
                      MAX_PIECE_LENGTH + 1, 3 * MAX_PIECE_LENGTH):
            with self.subTest(count=count):
                pieces = list(decode_stream([f"{count}a", "1c"]))
                self.assertEqual("".join(pieces), "a" * count + "c")
                self.assertTrue(all(0 < len(p) <= MAX_PIECE_LENGTH for p in pieces))

    def test_output_beyond_the_string_limit(self):
        first = list(itertools.islice(decode_stream(["999999", "999999a"]), 3))
        self.assertEqual(len(first), 3)
        self.assertEqual(set("".join(first)), {"a"})

    def test_malformed_input(self):
        for encoded in ["3", "a", "2a3", "2ab", "0a", "2a0b", ODD_DIGITS[0] + "a"]:
            with self.subTest(encoded=encoded), self.assertRaises(ValueError):
                list(decode_stream(list(encoded)))
        for text in ["1", "a0", "ab9"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                list(encode_stream(list(text)))

    def test_good_output_comes_before_the_error(self):
        decoded = decode_stream(["2a", "b"])
        self.assertEqual(next(decoded), "aa")
        with self.assertRaises(ValueError):
            next(decoded)
        runs = encode_stream(["aab", "7"])
        self.assertEqual(next(runs), "2a")
        with self.assertRaises(ValueError):
            next(runs)

    def test_random_chunks(self):
        rng = random.Random(49)
        for _ in range(2000):
            text = random_text(rng, "ab:")
            encoded = "".join(f"{n}{ch}" for n, ch in brute_runs(text))
            self.assertEqual("".join(encode_stream(random_chunks(rng, text))), encoded)
            self.assertEqual("".join(decode_stream(random_chunks(rng, encoded))), text)


if __name__ == "__main__":
    unittest.main()

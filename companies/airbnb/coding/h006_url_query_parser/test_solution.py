"""Tests for h006. They import only from the module solution."""
import random
import time
import unittest
import urllib.parse

from solution import parse_query, parse_typed_query, unquote


def brute_force(url, missing=True):
    """Rescan the whole query once per parameter. The decoder is the library's."""
    start = -1
    end = len(url)
    for i, char in enumerate(url):
        if char == "#":
            end = i
            break
        if char == "?" and start < 0:
            start = i + 1
    if start < 0:
        return {}
    pairs = []
    for piece in url[start:end].split("&"):
        if piece == "":
            continue
        if "=" in piece:
            cut = piece.index("=")
            value = urllib.parse.unquote(piece[cut + 1:])
            pairs.append((urllib.parse.unquote(piece[:cut]), value))
        else:
            pairs.append((urllib.parse.unquote(piece), missing))
    result = {}
    for key, _ in pairs:
        values = [v for k, v in pairs if k == key]
        result[key] = values[0] if len(values) == 1 else values
    return result


class SourceExamples(unittest.TestCase):
    def test_simple_pairs(self):
        self.assertEqual(parse_query("?a=b&c=d"), {"a": "b", "c": "d"})

    def test_bare_key(self):
        self.assertIs(parse_query("?sd")["sd"], True)

    def test_repeated_key(self):
        self.assertEqual(parse_query("?a=b&a=c&a=d"), {"a": ["b", "c", "d"]})

    def test_encoded_value(self):
        self.assertEqual(parse_query("?key=hello%20world"), {"key": "hello world"})

    def test_typed_example(self):
        self.assertEqual(
            parse_typed_query('?key1=1&key1="abc"&key2=value1&!isBooleanField'),
            {"key1": ["1", "abc"], "key2": "value1", "isBooleanField": "true"},
        )


class ParseQuery(unittest.TestCase):
    def test_no_query(self):
        for url in ("", "?", "https://example.com/rooms", "a=b&c=d", "?&&&"):
            self.assertEqual(parse_query(url), {}, url)

    def test_encoded_delimiters_are_data(self):
        self.assertEqual(
            parse_query("https://example.com/s?q=salt%26pepper&eq=a%3Db"),
            {"q": "salt&pepper", "eq": "a=b"},
        )
        self.assertEqual(parse_query("?a%3Db=c&d%26e"), {"a=b": "c", "d&e": True})
        self.assertEqual(parse_query("?a=1%232%3F"), {"a": "1#2?"})

    def test_empty_pieces(self):
        self.assertEqual(parse_query("?&&a=1&"), {"a": "1"})

    def test_empty_value_and_first_equals(self):
        self.assertEqual(parse_query("?a=&b=x=y"), {"a": "", "b": "x=y"})
        self.assertEqual(parse_query("?a==", missing=None), {"a": "="})

    def test_empty_key_is_kept(self):
        self.assertEqual(parse_query("?=v&="), {"": ["v", ""]})

    def test_only_first_question_mark(self):
        self.assertEqual(parse_query("/p?a=b?c=d&?e=1"), {"a": "b?c=d", "?e": "1"})

    def test_two_occurrences_and_equal_values(self):
        self.assertEqual(parse_query("?a=1&a=1"), {"a": ["1", "1"]})
        self.assertEqual(parse_query("?a&a=1"), {"a": [True, "1"]})

    def test_repeat_after_falsy_first_value(self):
        self.assertEqual(parse_query("?a=&a=1"), {"a": ["", "1"]})
        self.assertEqual(parse_query("?a&a=1&a", missing=None), {"a": [None, "1", None]})

    def test_keys_equal_after_decoding(self):
        self.assertEqual(parse_query("?ab=1&a%62=2"), {"ab": ["1", "2"]})

    def test_key_order(self):
        self.assertEqual(list(parse_query("?z=1&a=2&z=3&m=4")), ["z", "a", "m"])

    def test_key_that_is_a_dictionary_method_name(self):
        self.assertEqual(
            parse_query("?items=1&get&items=2"), {"items": ["1", "2"], "get": True})

    def test_encoded_brackets_and_list_like_values_stay_text(self):
        self.assertEqual(
            parse_query("?a=%5B1%5D&a=[]&a=%5B%5D"), {"a": ["[1]", "[]", "[]"]})

    def test_escape_cut_by_a_delimiter(self):
        # The "%2" must not borrow a digit from the next parameter.
        self.assertEqual(parse_query("?a=%2&6=%3#D"), {"a": "%2", "6": "%3"})

    def test_fragment(self):
        self.assertEqual(parse_query("/p?a=1&b=2#section"), {"a": "1", "b": "2"})
        self.assertEqual(parse_query("/p?a=1#x&b=2#y"), {"a": "1"})
        self.assertEqual(parse_query("/p#x?a=1"), {})
        self.assertEqual(parse_query("/p?#x"), {})

    def test_missing_choices(self):
        self.assertEqual(parse_query("?a&b=", missing=""), {"a": "", "b": ""})
        self.assertEqual(parse_query("?a&b=", missing=None), {"a": None, "b": ""})

    def test_missing_rejects_other_values(self):
        for bad in (False, 1, 0, "true", [], {}):
            with self.assertRaises(ValueError, msg=repr(bad)):
                parse_query("?a=1", missing=bad)

    def test_plus(self):
        self.assertEqual(parse_query("?q=a+b"), {"q": "a+b"})
        self.assertEqual(
            parse_query("?q=a+b%2Bc&x+y", plus_as_space=True),
            {"q": "a b+c", "x y": True},
        )


class Unquote(unittest.TestCase):
    def test_plain_and_ascii_escapes(self):
        self.assertEqual(unquote(""), "")
        self.assertEqual(unquote("abc+"), "abc+")
        self.assertEqual(unquote("%26%3D%3d%20"), "&== ")
        self.assertEqual(unquote("x%41"), "xA")

    def test_multi_byte_characters(self):
        self.assertEqual(unquote("caf%C3%A9"), "caf\u00e9")
        self.assertEqual(unquote("%E4%BD%A0%F0%9F%8F%A0!"), "\u4f60\U0001f3e0!")
        self.assertEqual(unquote("\u00e9%C3%A9"), "\u00e9\u00e9")

    def test_malformed_escapes_stay(self):
        for text in ("%", "%2", "a%", "100%", "%GG", "%2G", "%G2", "%+1", "% 1",
                     "%1_", "%\u0661\u0662", "%\uff11\uff12"):
            self.assertEqual(unquote(text), text)
        self.assertEqual(unquote("%%41"), "%A")
        self.assertEqual(unquote("%4%41"), "%4A")

    def test_decodes_once(self):
        self.assertEqual(unquote("%2526"), "%26")

    def test_invalid_utf8(self):
        self.assertEqual(unquote("%FFa"), "\ufffda")
        self.assertEqual(unquote("%C3x%A9"), "\ufffdx\ufffd")


class TypedQuery(unittest.TestCase):
    def test_convert_source_url(self):
        got = parse_typed_query(
            '?key1=1&key1="abc"&key2=value1&!isBooleanField', convert=True)
        self.assertEqual(
            got, {"key1": [1, "abc"], "key2": "value1", "isBooleanField": True})
        self.assertIs(type(got["key1"][0]), int)
        self.assertIs(got["isBooleanField"], True)

    def test_bare_key_with_and_without_mark(self):
        self.assertEqual(parse_typed_query("?a&!b"), {"a": "true", "b": "true"})
        self.assertEqual(parse_typed_query("?a&!a", convert=True), {"a": [True, True]})

    def test_mark_edge_cases(self):
        self.assertEqual(parse_typed_query("?!"), {})
        self.assertEqual(parse_typed_query("?!!a"), {"!a": "true"})
        self.assertEqual(parse_typed_query("?!x=1"), {"!x": "1"})
        self.assertEqual(parse_typed_query("?%21x"), {"!x": "true"})

    def test_quotes(self):
        self.assertEqual(
            parse_typed_query('?a=""&b="&c="x&d=%22y%22&e=""z""'),
            {"a": "", "b": '"', "c": '"x', "d": "y", "e": '"z"'},
        )

    def test_quoted_values_stay_strings(self):
        self.assertEqual(
            parse_typed_query('?a="1"&b="true"', convert=True),
            {"a": "1", "b": "true"},
        )

    def test_conversion_rules(self):
        cases = {
            "0": 0, "7": 7, "-12": -12, "%31": 1, "9" * 18: int("9" * 18),
            "true": True, "false": False,
            "9" * 19: "9" * 19, "9" * 5000: "9" * 5000,
            "007": "007", "+5": "+5", "-0": "-0", "1.5": "1.5", "": "",
            "-": "-", "True": "True", "%0A": "\n", "1%0A": "1\n",
            "\u0661": "\u0661", "1_0": "1_0",
        }
        for raw, expected in cases.items():
            got = parse_typed_query("?k=" + raw, convert=True)["k"]
            self.assertEqual(got, expected, raw[:20])
            self.assertIs(type(got), type(expected), raw[:20])

    def test_shared_rules(self):
        self.assertEqual(
            parse_typed_query("/p?a=1%262&&b=x=y&#z"), {"a": "1&2", "b": "x=y"})
        self.assertEqual(parse_typed_query("/p"), {})


class RandomizedAndLarge(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(6)
        tokens = ["a", "b", "=", "=", "&", "&", "?", "#", "%", "%26", "%3D",
                  "%61", "%C3", "%A9", "2", "+", "!", "\u00e9"]
        for _ in range(20000):
            body = "".join(rng.choices(tokens, k=rng.randint(0, 14)))
            url = rng.choice(["?", "", "/p?"]) + body
            missing = rng.choice([True, "", None])
            self.assertEqual(
                parse_query(url, missing=missing), brute_force(url, missing), url)

    def test_unquote_against_library(self):
        rng = random.Random(7)
        tokens = ["%", "%E4", "%BD", "%A0", "%F0", "%9F", "%41", "4", "G", "\u4f60"]
        for _ in range(20000):
            text = "".join(rng.choices(tokens, k=rng.randint(0, 10)))
            self.assertEqual(unquote(text), urllib.parse.unquote(text), text)

    def test_large_inputs(self):
        started = time.perf_counter()
        count = 200000
        self.assertEqual(parse_query("?" + "a=1&" * count), {"a": ["1"] * count})
        self.assertEqual(len(parse_query(
            "?" + "&".join(f"k{i}={i}" for i in range(100000)))), 100000)
        self.assertEqual(unquote("%41" * 300000), "A" * 300000)
        self.assertLess(time.perf_counter() - started, 5)


if __name__ == "__main__":
    unittest.main()

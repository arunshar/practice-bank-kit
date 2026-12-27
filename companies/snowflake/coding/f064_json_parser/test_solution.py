import itertools
import math
import random
import re
import unittest

from solution import (
    JSONParseError,
    MAX_INTEGER_DIGITS,
    MAX_SUPPORTED_DEPTH,
    parse_json,
    parse_json_any_depth,
    to_json,
)

BOTH = (parse_json, parse_json_any_depth)

# ---------------------------------------------------------------- brute force
# Turn the text into tokens, then replace one innermost container at a time.

TOKEN = re.compile(
    r'(?P<space>[ \t\n\r]+)'
    r'|(?P<mark>[\[\]{},:])'
    r'|(?P<string>"(?:[^"\\\x00-\x1f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*")'
    r'|(?P<number>-?(?:0|[1-9][0-9]*)(?P<rest>(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?))'
    r'|(?P<word>true|false|null)'
)
INNERMOST = re.compile(
    r'\[(?:[sv](?:,[sv])*)?\]|\{(?:s:[sv](?:,s:[sv])*)?\}'
)
SHORT = {"b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}


def brute_string(raw):
    def decode(match):
        body = match.group(1)
        return chr(int(body[1:], 16)) if len(body) == 5 else SHORT.get(body, body)

    units = re.sub(r"\\(u[0-9a-fA-F]{4}|.)", decode, raw[1:-1])
    # A round trip through UTF-16 joins pairs and rejects lone surrogates.
    return units.encode("utf-16-le", "surrogatepass").decode("utf-16-le")


def brute_parse(text):
    """Return (True, value), or (False, None) for malformed text."""
    shape, values, i = "", [], 0
    while i < len(text):
        match = TOKEN.match(text, i)
        if not match:
            return False, None
        i = match.end()
        raw = match.group()
        if match.group("space"):
            continue
        if match.group("mark"):
            shape, value = shape + raw, None
        elif match.group("string"):
            try:
                shape, value = shape + "s", brute_string(raw)
            except UnicodeDecodeError:
                return False, None
        elif match.group("number"):
            value = float(raw) if match.group("rest") else int(raw)
            if isinstance(value, float) and math.isinf(value):
                return False, None
            shape += "v"
        else:
            shape += "v"
            value = {"true": True, "false": False, "null": None}[raw]
        values.append(value)
    while True:
        match = INNERMOST.search(shape)
        if not match:
            break
        a, b = match.span()
        inner = values[a + 1:b - 1]
        if shape[a] == "[":
            made = inner[::2]
        else:
            made = {}
            for key, value in zip(inner[::4], inner[2::4]):
                made[key] = value
        shape = shape[:a] + "v" + shape[b:]
        values[a:b] = [made]
    return (True, values[0]) if shape in ("s", "v") else (False, None)


def outcome(parser, text):
    """repr separates 1, 1.0 and True, and also 0.0 and -0.0."""
    try:
        return True, repr(parser(text))
    except JSONParseError as error:
        return False, error.position


# ------------------------------------------------------------ random documents


def random_space(rng):
    return "".join(rng.choice(" \t\n\r") for _ in range(rng.choice([0, 0, 0, 1, 2])))


def random_string(rng):
    parts = ["a", "b", "\u00e9", "\U0001f600", "\\n", '\\"', "\\\\", "\\/", "\\t",
             "\\u0041", "\\ud83d\\ude00", "\\u00E9", "[", "}", ",", ":", " "]
    return '"' + "".join(rng.choice(parts) for _ in range(rng.randint(0, 3))) + '"'


def random_document(rng, depth):
    kind = rng.randint(0, 5 if depth else 3)
    if kind == 0:
        core = random_string(rng)
    elif kind in (1, 2):
        core = rng.choice(["0", "-0", "7", "-12", "305", "0.5", "-0.0", "1e3",
                           "2E-2", "10.25e+1", "123456789012345678901"])
    elif kind == 3:
        core = rng.choice(["true", "false", "null"])
    elif kind == 4:
        items = [random_document(rng, depth - 1) for _ in range(rng.randint(0, 3))]
        core = "[" + (",".join(items) or random_space(rng)) + "]"
    else:
        items = [random_space(rng) + random_string(rng) + random_space(rng) + ":"
                 + random_document(rng, depth - 1) for _ in range(rng.randint(0, 3))]
        core = "{" + (",".join(items) or random_space(rng)) + "}"
    return random_space(rng) + core + random_space(rng)


class Checks(unittest.TestCase):
    def good(self, text, expected):
        for parser in BOTH:
            with self.subTest(parser=parser.__name__, text=text[:60]):
                self.assertEqual(repr(parser(text)), repr(expected))

    def bad(self, text, position, **options):
        for parser in BOTH:
            with self.subTest(parser=parser.__name__, text=text[:60]):
                with self.assertRaises(JSONParseError) as caught:
                    parser(text, **options)
                self.assertEqual(caught.exception.position, position)


class ExampleTests(Checks):
    def test_accepted_examples(self):
        self.good('{"a": [1, 2.5, -3e2], "b": {"c": null}}',
                  {"a": [1, 2.5, -300.0], "b": {"c": None}})
        self.good(' [true, false, "x\\ny"] ', [True, False, "x\ny"])
        self.good('"\\u0041\\ud83d\\ude00"', "A\U0001f600")
        self.good("{}", {})
        self.good("7", 7)

    def test_rejected_examples(self):
        self.bad("[1, 2,]", 6)
        self.bad('{"a" 1}', 5)
        self.bad("01", 1)
        self.bad("[1, 2", 5)


class GrammarTests(Checks):
    def test_scalars_and_space(self):
        self.good("null", None)
        self.good("\t\r\n true \n", True)
        self.good('""', "")
        self.good("[ ]", [])
        self.good("{ \n }", {})
        self.good('{ "a" : 1 , "b" : [ ] }', {"a": 1, "b": []})

    def test_empty_and_extra(self):
        self.bad("", 0)
        self.bad("  ", 2)
        self.bad("1 2", 2)
        self.bad("[] ]", 3)
        self.bad("nullx", 4)

    def test_words(self):
        for text in ("tru", "True", "nul", "NaN", "Infinity", "undefined", "x"):
            self.bad(text, 0)
        self.bad("-Infinity", 1)

    def test_containers(self):
        self.bad("[", 1)
        self.bad("{", 1)
        self.bad("]", 0)
        self.bad("[,1]", 1)
        self.bad("[1 2]", 3)
        self.bad("[1,,2]", 3)
        self.bad("[1}", 2)
        self.bad('{"a":1]', 6)
        self.bad('{"a":1,}', 7)
        self.bad("{,}", 1)
        self.bad("{1:2}", 1)
        self.bad('{"a"}', 4)
        self.bad('{"a":}', 5)
        self.bad('{"a":1 "b":2}', 7)
        self.bad('{"a":1', 6)

    def test_other_spaces_are_errors(self):
        self.bad("\ufeff1", 0)
        self.bad("\u00a01", 0)
        self.bad("1\f", 1)

    def test_string_literals(self):
        self.good('"\\"\\\\\\/\\b\\f\\n\\r\\t"', '"\\/\b\f\n\r\t')
        self.good('"\u00e9\u007f \U0001f600"', "\u00e9\u007f \U0001f600")
        self.good('"\\u0000\\uFFFF\\ud7ff\\ue000"', "\x00\uffff\ud7ff\ue000")
        self.good('"a\\\\"', "a\\")
        self.bad('"abc', 4)
        self.bad('"a\\"', 4)
        self.bad("'a'", 0)

    def test_control_characters(self):
        self.bad('"a\nb"', 2)
        self.bad('"\x1f"', 1)
        self.good('" "', " ")

    def test_bad_escapes(self):
        self.bad('"ab\\x"', 3)
        self.bad('"\\', 1)
        self.bad('"\\u12"', 1)
        self.bad('"\\u12', 1)
        self.bad('"\\u', 1)
        self.bad('"\\u12g4"', 1)
        self.bad('"\\u 123"', 1)
        self.bad('"\\u+123"', 1)
        self.bad('"\\U0041"', 1)
        self.bad('"\\u\uff11\uff11\uff11\uff11"', 1)  # full-width digits

    def test_surrogates(self):
        self.good('"\\uD800\\uDC00\\udbff\\udfff"', "\U00010000\U0010ffff")
        self.bad('"\\ud800"', 1)
        self.bad('"\\udc00"', 1)
        self.bad('"x\\ud800\\ud800\\udc00"', 2)
        self.bad('"\\ud800\\u0041"', 1)
        self.bad('"\\ud800 \\udc00"', 1)
        self.bad('"\\ud800\\u00"', 7)
        self.bad('"\ud800"', 1)
        self.bad('"\udfff"', 1)

    def test_numbers(self):
        self.good("0", 0)
        self.good("-0", 0)
        self.good("-0.0", -0.0)
        self.good("10", 10)
        self.good("1E+2", 100.0)
        self.good("0e0", 0.0)
        self.good("1.0", 1.0)
        self.good("9007199254740993", 9007199254740993)
        self.good("1e-999", 0.0)
        self.bad("-", 1)
        self.bad("+1", 0)
        self.bad(".5", 0)
        self.bad("1.", 2)
        self.bad("1.e2", 2)
        self.bad("1e", 2)
        self.bad("1e+", 3)
        self.bad("-01", 2)
        self.bad("0x10", 1)
        self.bad("1_000", 1)
        self.bad("--1", 1)

    def test_number_limits(self):
        self.bad("[1e999]", 1)
        self.bad("[-1e999]", 1)
        digits = "9" * MAX_INTEGER_DIGITS
        for parser in BOTH:
            self.assertEqual(parser(digits), 10 ** MAX_INTEGER_DIGITS - 1)
            self.assertEqual(parser("-" + digits), 1 - 10 ** MAX_INTEGER_DIGITS)
        self.bad(digits + "9", 0)

    def test_non_ascii_digits(self):
        self.bad("\u0661", 0)
        self.bad("1\u0662", 1)
        self.bad("1.\u0663", 2)
        self.bad("\u00b2", 0)

    def test_input_type(self):
        for parser in BOTH:
            for wrong in (b"1", None, 1, ["1"]):
                with self.assertRaises(TypeError):
                    parser(wrong)


class OptionTests(Checks):
    def test_last_duplicate_wins(self):
        self.good('{"a":1,"a":2}', {"a": 2})
        self.good('{"a":1,"\\u0061":2}', {"a": 2})

    def test_strict_keys(self):
        self.bad('{"a":1, "a":2}', 8, duplicate_keys="error")
        self.bad('{"a":1,"\\u0061":2}', 7, duplicate_keys="error")
        self.bad('{"b":{"c":1},"b":2}', 13, duplicate_keys="error")
        text = '{"a":{"a":1},"b":[{"a":2},{"a":3}]}'
        for parser in BOTH:
            self.assertEqual(parser(text, duplicate_keys="error"),
                             {"a": {"a": 1}, "b": [{"a": 2}, {"a": 3}]})

    def test_bad_options(self):
        for parser in BOTH:
            with self.assertRaises(ValueError):
                parser("1", duplicate_keys="first")
        for depth in (-1, MAX_SUPPORTED_DEPTH + 1, True, 2.0, None):
            with self.assertRaises(ValueError) as caught:
                parse_json("1", max_depth=depth)
            self.assertNotIsInstance(caught.exception, JSONParseError)

    def test_depth_limit(self):
        self.assertEqual(parse_json("1", max_depth=0), 1)
        self.assertEqual(parse_json("[]", max_depth=1), [])
        self.assertEqual(parse_json('[{"a":1},[2]]', max_depth=2), [{"a": 1}, [2]])
        for text, limit, position in (
            ("[]", 0, 0), ("{}", 0, 0), ("[1,[]]", 1, 3), ('{"a": {}}', 1, 6),
            ("[" * 201 + "]" * 201, 200, 200),
        ):
            with self.assertRaises(JSONParseError) as caught:
                parse_json(text, max_depth=limit)
            self.assertEqual(caught.exception.position, position)
        parse_json("[" * 200 + "]" * 200)

    def test_depth_goes_down_after_a_container_closes(self):
        text = "[" + ",".join(["[[]]", '{"a":[]}'] * 50) + "]"
        self.assertEqual(len(parse_json(text, max_depth=3)), 100)
        with self.assertRaises(JSONParseError) as caught:
            parse_json(text, max_depth=2)
        self.assertEqual(caught.exception.position, 2)

    def test_largest_supported_depth(self):
        n = MAX_SUPPORTED_DEPTH
        parse_json("[" * n + "]" * n, max_depth=n)
        parse_json('{"a":' * n + "1" + "}" * n, max_depth=n)


class AnyDepthTests(unittest.TestCase):
    def test_deep_arrays_and_objects(self):
        n = 100_000
        text = '[{"k":' * n + "5" + "}]" * n
        node = value = parse_json_any_depth(text)
        for _ in range(n):
            self.assertEqual(len(node), 1)
            node = node[0]["k"]
        self.assertEqual(node, 5)
        self.assertTrue(to_json(value) == text)

    def test_deep_malformed(self):
        n = 100_000
        with self.assertRaises(JSONParseError) as caught:
            parse_json_any_depth("[" * n + "]" * (n - 1))
        self.assertEqual(caught.exception.position, 2 * n - 1)
        with self.assertRaises(JSONParseError) as caught:
            parse_json_any_depth("[" * n + "]" * (n + 1))
        self.assertEqual(caught.exception.position, 2 * n)


class WriterTests(unittest.TestCase):
    def test_exact_text(self):
        self.assertEqual(
            to_json({"b": [1, 2.5, True, None], "a": {}, "c": [[], False]}),
            '{"b":[1,2.5,true,null],"a":{},"c":[[],false]}')
        self.assertEqual(to_json('q"\\/\n\x1f \u00e9'),
                         '"q\\"\\\\/\\u000a\\u001f \u00e9"')
        self.assertEqual(to_json({'"': 1}), '{"\\"":1}')

    def test_rejected_values(self):
        for wrong in (math.inf, -math.inf, math.nan, {1: 2}, (1,), {1}, b"x",
                      "\ud800", {"\udfff": 1}, [object()]):
            with self.assertRaises(ValueError):
                to_json(wrong)

    def test_integer_digit_limit(self):
        largest = 10 ** MAX_INTEGER_DIGITS - 1
        for value in (largest, -largest):
            self.assertEqual(parse_json(to_json(value)), value)
        for value in (largest + 1, -largest - 1):
            with self.assertRaisesRegex(ValueError, "too many digits"):
                to_json([value])

    def test_number_subclasses_write_plain_numbers(self):
        class LoudInt(int):
            __str__ = __repr__ = lambda self: "loud"

        class LoudFloat(float):
            __str__ = __repr__ = lambda self: "loud"

        self.assertEqual(to_json([LoudInt(3), LoudFloat(1.5)]), "[3,1.5]")

    def test_loops_and_sharing(self):
        loop = []
        loop.append({"a": loop})
        with self.assertRaises(ValueError):
            to_json(loop)
        shared = [1]
        self.assertEqual(to_json([shared, shared]), "[[1],[1]]")


class BruteForceTests(unittest.TestCase):
    def compare(self, text):
        ok, value = brute_parse(text)
        first = outcome(parse_json, text)
        self.assertEqual(first, outcome(parse_json_any_depth, text), text)
        self.assertEqual(first[0], ok, text)
        if ok:
            self.assertEqual(first[1], repr(value), text)
        return ok

    def test_every_short_text(self):
        accepted = 0
        for length in range(6):
            for letters in itertools.product('[]{},:"1', repeat=length):
                accepted += self.compare("".join(letters))
        self.assertGreater(accepted, 50)

    def test_every_short_number(self):
        for length in range(1, 6):
            for letters in itertools.product("01-+.e", repeat=length):
                self.compare("".join(letters))

    def test_strict_keys_agree_on_random_texts(self):
        rng = random.Random(640)
        parts = ["{", "}", "[", "]", ",", ":", " ", "1", '"a"', '"\\u0061"', '{"a":']

        def strict(parser, text):
            return outcome(lambda t: parser(t, duplicate_keys="error"), text)

        for _ in range(20_000):
            text = "".join(rng.choice(parts) for _ in range(rng.randint(1, 9)))
            self.assertEqual(strict(parse_json, text),
                             strict(parse_json_any_depth, text), text)

    def test_random_documents(self):
        rng = random.Random(64)
        seen = {True: 0, False: 0}
        for _ in range(4000):
            text = random_document(rng, 3)
            self.assertTrue(self.compare(text), text)
            value = parse_json(text)
            self.assertEqual(repr(parse_json(to_json(value))), repr(value))
            for _ in range(rng.randint(1, 2)):  # damage the text
                at = rng.randint(0, len(text))
                text = (text[:at] + rng.choice(["", *'[]{},:"\\u0e.-1 \n'])
                        + text[at + rng.randint(0, 1):])
            seen[self.compare(text)] += 1
        self.assertGreater(min(seen.values()), 200)


if __name__ == "__main__":
    unittest.main()

"""Tests for i014. They use only the public names of the module solution."""

import json
import math
import random
import unittest
from unittest import mock

from solution import (
    MAX_NUMBER_CHARS,
    Violation,
    check_dataset,
    find_violations,
    matches_shape,
    parse_json,
    validate,
)

BOARD = """
{
  "type": "object",
  "required": ["id", "pins"],
  "allow_extra": false,
  "properties": {
    "id": {"type": "integer"},
    "title": {"type": "string", "nullable": true},
    "pins": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["url", "saves"],
        "properties": {"url": {"type": "string"}, "saves": {"type": "integer"}}
      }
    }
  }
}
"""
GOOD = '{"id": 7, "title": null, "pins": [{"url": "a.png", "saves": 2}]}'
BAD = '{"id": "7", "pins": [{"url": "a.png", "saves": true}, {"saves": 1}], "vip": 1}'


def found(data_text, schema_text, **kwargs):
    return [tuple(v) for v in find_violations(data_text, schema_text, **kwargs)]


class Examples(unittest.TestCase):
    def test_good_board(self):
        self.assertIs(validate(GOOD, BOARD), True)
        self.assertEqual(find_violations(GOOD, BOARD), [])

    def test_missing_nested_field(self):
        self.assertIs(validate('{"id": 7, "pins": [{"url": "a.png"}]}', BOARD), False)

    def test_bad_board(self):
        self.assertIs(validate(BAD, BOARD), False)
        self.assertEqual(find_violations(BAD, BOARD), [
            Violation("$.id", "type"),
            Violation("$.pins[0].saves", "type"),
            Violation("$.pins[1].url", "missing"),
            Violation("$.vip", "unexpected"),
        ])

    def test_malformed_data(self):
        self.assertIs(validate('{"id": 7, "pins": []', BOARD), False)
        self.assertEqual(find_violations('{"id": 7, "pins": []', BOARD), [Violation("$", "malformed")])

    def test_small_cases(self):
        self.assertFalse(validate("true", '{"type": "integer"}'))
        self.assertFalse(validate("1.0", '{"type": "integer"}'))
        self.assertTrue(validate("[]", '{"type": "array", "items": {"type": "string"}}'))
        need_a = '{"type": "object", "required": ["a"], "properties": {"a": {"type": "any"}}}'
        self.assertTrue(validate('{"a": null}', need_a))
        self.assertFalse(validate("{}", need_a))
        self.assertTrue(validate('"}, {"', '{"type": "string"}'))
        self.assertTrue(validate('{"\\u0061": 1}', need_a))
        self.assertFalse(validate('{"a": 1, "a": 2}', need_a))

    def test_dataset(self):
        schema = '{"type": "object", "required": ["id"], "properties": {"id": {"type": "integer"}}}'
        text = '{"id": 1}\n\n{"id": "2"}\n{"id": 3\n{}\n'
        self.assertEqual(check_dataset(text, schema), [
            (3, Violation("$.id", "type")),
            (4, Violation("$", "malformed")),
            (5, Violation("$.id", "missing")),
        ])

    def test_shape(self):
        shape = '{"id": "integer", "title?": "string?", "pins": [{"url": "string", "saves": "integer"}]}'
        self.assertIs(matches_shape(GOOD, shape), True)
        self.assertIs(matches_shape('{"id": 7, "pins": []}', shape), True)
        self.assertIs(matches_shape('{"id": 7}', shape), False)
        self.assertIs(matches_shape(BAD, shape), False)


class Parsing(unittest.TestCase):
    def test_values_and_exact_types(self):
        cases = {
            " null ": None, "true": True, "false": False, "0": 0, "-0": 0, "-12": -12, "1.50": 1.5,
            "0.0": 0.0, "1e2": 100.0, "1E+2": 100.0, "25e-1": 2.5, "-0.5": -0.5, '""': "",
            "[]": [], "{}": {}, "[ ]": [], "{ }": {}, "\t[1 ,\r\n2 ]\n": [1, 2],
            '{"a" : {"b":[{}, []]}, "":0}': {"a": {"b": [{}, []]}, "": 0},
        }
        for text, value in cases.items():
            with self.subTest(text=text):
                self.assertEqual(repr(parse_json(text)), repr(value))

    def test_strings(self):
        self.assertEqual(parse_json(r'"\"\\\/\b\f\n\r\t"'), '"\\/\b\f\n\r\t')
        self.assertEqual(parse_json(r'"\u00e9\u00E9x"'), "\u00e9\u00e9x")
        self.assertEqual(parse_json(r'"\ud83d\ude00"'), "\U0001f600")
        self.assertEqual(parse_json(r'"\uDBFF\uDFFF\ud800\udc00"'), "\U0010ffff\U00010000")
        self.assertEqual(parse_json(r'"\ud83dx"'), "\ud83dx")
        self.assertEqual(parse_json(r'"\ud83d\u0041"'), "\ud83dA")
        self.assertEqual(parse_json('"{[,:]} \u2028\x7f"'), "{[,:]} \u2028\x7f")

    def test_malformed(self):
        bad = [
            "", "  ", "{", "[", "]", "}", "[1", "[1,", "[1,]", "[,1]", "[,]", "[1 2]", "[1}", '{"a":1]',
            "{,}", '{"a"}', '{"a":}', '{"a":1,}', '{"a" 1}', "{a:1}", "{1:2}", '{"a":1 "b":2}', '{"a"',
            '{"a":', "1 2", "[] []", "tru", "True", "nul", "truex", "NaN", "Infinity", "-Infinity", "-", "+1",
            "01", "-01", "00", "1.", ".5", "1.e2", "1e", "1e+", "0x1", "1_0", "--1", "'a'", '"', '"a', '"\\',
            '"\\"', '"\\x"', '"\\u12"', '"\\u12G4"', '"\\u+123"', '"\\ud83d\\u12"', '"a\nb"', '"\x1f"',
            "\u0661", "1\u0661", "1.\u0661", '"\\u\u0661\u0661\u0661\u0661"', "\u00a01", "\ufeff1", "\x0b1",
            "1e999", "-1e999", "// c\n1", "[1]]",
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_json(text)

    def test_repeated_names(self):
        for text in ('{"a":1,"a":1}', r'{"a":1,"\u0061":2}', '[{"b":{"a":1,"a":2}}]'):
            with self.assertRaises(ValueError):
                parse_json(text)
        self.assertEqual(parse_json('{"a":{"a":1},"b":{"a":2}}'), {"a": {"a": 1}, "b": {"a": 2}})

    def test_number_length_limit(self):
        for sign in ("", "-"):
            longest = sign + "9" * (MAX_NUMBER_CHARS - len(sign))
            self.assertEqual(parse_json(longest), int(longest))
            with self.assertRaises(ValueError):
                parse_json(longest + "9")

    def test_number_range(self):
        # Integers are exact at any allowed length, and only a float can overflow.
        text = "1" + "0" * 400
        self.assertEqual(parse_json(text), 10**400)
        self.assertTrue(validate(text, '{"type":"number"}'))
        for too_large in (text + ".0", text + "e0"):
            with self.assertRaises(ValueError):
                parse_json(too_large)
        self.assertEqual(repr(parse_json("-1e-999")), "-0.0")

    def test_closing_bracket_of_the_wrong_kind_deep_inside(self):
        for text in ('{"a":[{"b":[1}]}', '[{"a":[]]}', '{"a":{}]', "[[],{]]"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_json(text)

    def test_not_a_string(self):
        for value in (None, 1, b"1", ["1"], {}):
            with self.assertRaises(ValueError):
                parse_json(value)
            for function in (validate, find_violations, check_dataset):
                with self.assertRaises(ValueError):
                    function(value, '{"type": "any"}')
                with self.assertRaises(ValueError):
                    function("1", value)
            with self.assertRaises(ValueError):
                matches_shape(value, '"any"')
            with self.assertRaises(ValueError):
                matches_shape("1", value)

    def test_library_parser_is_not_used(self):
        with mock.patch("json.loads", side_effect=AssertionError("json.loads was called")), \
                mock.patch("json.JSONDecoder.decode", side_effect=AssertionError("the decoder was called")):
            self.assertTrue(validate(GOOD, BOARD))


class Checking(unittest.TestCase):
    def test_type_table(self):
        samples = ["null", "true", "false", "0", "-3", "1.0", "1e2", '""', '"1"', "[]", "{}"]
        accepted = {
            "null": {0}, "boolean": {1, 2}, "integer": {3, 4}, "number": {3, 4, 5, 6},
            "string": {7, 8}, "array": {9}, "object": {10}, "any": set(range(11)),
        }
        for name, good in accepted.items():
            for index, sample in enumerate(samples):
                for nullable in (False, True):
                    schema = json.dumps({"type": name, "nullable": nullable})
                    expected = index in good or (nullable and index == 0)
                    with self.subTest(schema=schema, sample=sample):
                        self.assertIs(validate(sample, schema), expected)
                        self.assertEqual(found(sample, schema), [] if expected else [("$", "type")])

    def test_null_is_not_missing(self):
        schema = '{"type":"object","required":["a"],"properties":{"a":{"type":"string"}}}'
        self.assertEqual(found('{"a":null}', schema), [("$.a", "type")])
        self.assertEqual(found("{}", schema), [("$.a", "missing")])

    def test_optional_and_extra_fields(self):
        schema = {"type": "object", "properties": {"a": {"type": "string"}}}
        self.assertTrue(validate("{}", json.dumps(schema)))
        self.assertTrue(validate('{"b":1}', json.dumps(schema)))
        self.assertFalse(validate('{"a":1}', json.dumps(schema)))
        schema["allow_extra"] = False
        self.assertFalse(validate('{"b":1}', json.dumps(schema)))
        # An extra field must not stand in for a missing one.
        schema.update(required=["a"], allow_extra=True)
        self.assertFalse(validate('{"b":1}', json.dumps(schema)))
        schema["properties"]["b"] = {"type": "any"}
        self.assertFalse(validate('{"b":1}', json.dumps(schema)))

    def test_nullable_containers(self):
        for kind in ("array", "object"):
            schema = json.dumps({"type": kind, "nullable": True})
            self.assertTrue(validate("null", schema))
            self.assertEqual(found("null", schema), [])
        items = '{"type":"array","nullable":true,"items":{"type":"integer"}}'
        self.assertTrue(validate("null", items))
        self.assertFalse(validate("[null]", items))

    def test_order(self):
        schema = json.dumps({"type": "object", "allow_extra": False, "required": ["c", "a"], "properties": {
            "a": {"type": "null"}, "b": {"type": "array", "items": {"type": "null"}}, "c": {"type": "null"}}})
        self.assertEqual(found('{"z":0,"b":[1,null,2],"y":0}', schema), [
            ("$.a", "missing"), ("$.b[0]", "type"), ("$.b[2]", "type"), ("$.c", "missing"),
            ("$.z", "unexpected"), ("$.y", "unexpected")])

    def test_paths(self):
        names = ["a.b", "", "1a", 'q"t', "b\\s", "ok_1", "caf\u00e9", "a\n"]
        paths = [p for p, _ in found(json.dumps({n: 0 for n in names}), '{"type":"object","allow_extra":false}')]
        self.assertEqual(paths, ['$["a.b"]', '$[""]', '$["1a"]', '$["q\\"t"]', '$["b\\\\s"]', "$.ok_1",
                                 '$["caf\u00e9"]', '$["a\\u000a"]'])

    def test_limit(self):
        schema = '{"type":"array","items":{"type":"integer"}}'
        data = '["a",1,"b","c"]'
        self.assertEqual(found(data, schema, limit=1), [("$[0]", "type")])
        self.assertEqual(found(data, schema, limit=2), [("$[0]", "type"), ("$[2]", "type")])
        self.assertEqual(len(found(data, schema, limit=3)), 3)
        self.assertEqual(len(found(data, schema, limit=9)), 3)
        for bad in (0, -1, True, 1.0, "1"):
            with self.assertRaises(ValueError):
                find_violations(data, schema, limit=bad)

    def test_malformed_schemas(self):
        bad = [
            "", "{", "null", "[]", '"string"', "{}", '{"type":"str"}', '{"type":3}', '{"type":["string"]}',
            '{"type":"string","typo":1}', '{"type":"string","items":{"type":"any"}}',
            '{"type":"array","required":[]}', '{"type":"string","nullable":1}', '{"type":"object","allow_extra":0}',
            '{"type":"array","items":"string"}', '{"type":"array","items":null}',
            '{"type":"array","items":{"type":"nope"}}', '{"type":"object","properties":[]}',
            '{"type":"object","properties":{"a":{}}}', '{"type":"object","required":["a"]}',
            '{"type":"object","required":"a","properties":{"a":{"type":"any"}}}',
            '{"type":"object","required":[1],"properties":{"1":{"type":"any"}}}',
            '{"type":"object","required":["a","a"],"properties":{"a":{"type":"any"}}}',
            '{"type":"any","type":"any"}',
        ]
        for schema in bad:
            for function in (validate, find_violations, check_dataset):
                for data in ("1", "{", ""):  # the schema error wins over bad data
                    with self.subTest(schema=schema, data=data), self.assertRaises(ValueError):
                        function(data, schema)

    def test_deep_nesting(self):
        depth = 50_000
        opened, closed = "[" * depth, "]" * depth
        any_list = '{"type":"array"}'
        self.assertTrue(validate(opened + closed, any_list))
        self.assertFalse(validate(opened + closed[1:], any_list))
        self.assertFalse(validate(opened + closed + "]", any_list))
        schema = '{"type":"array","items":' * depth + '{"type":"integer"}' + "}" * depth
        self.assertTrue(validate(opened + "1" + closed, schema))
        self.assertEqual(found(opened + '"x"' + closed, schema), [("$" + "[0]" * depth, "type")])
        self.assertTrue(matches_shape(opened + "1" + closed, opened + '"integer"' + closed))

    def test_nesting_at_the_full_text_length(self):
        depth = 500_000
        self.assertTrue(validate("[" * depth + "]" * depth, '{"type":"array"}'))
        self.assertFalse(validate("[" * depth, '{"type":"array"}'))

    def test_large_flat_input(self):
        data = json.dumps([{"id": i} for i in range(50_000)])
        schema = '{"type":"array","items":{"type":"object","required":["id"],"properties":{"id":{"type":"integer"}}}}'
        self.assertTrue(validate(data, schema))
        self.assertEqual(found(data[:-2] + ',"x":[]},{}]', schema), [("$[50000].id", "missing")])


class Datasets(unittest.TestCase):
    def test_lines(self):
        schema = '{"type":"string"}'
        self.assertEqual(check_dataset("", schema), [])
        self.assertEqual(check_dataset(" \t\r\n\r\n", schema), [])
        self.assertEqual(check_dataset('"a"\r\n"b"\r\n1', schema), [(3, Violation("$", "type"))])
        # These characters may stand inside a JSON string, so they do not end a line.
        self.assertEqual(check_dataset('"a\u2028b\x85c"\n2', schema), [(2, Violation("$", "type"))])
        # A no-break space is not JSON white space.
        self.assertEqual(check_dataset("\u00a0", schema), [(1, Violation("$", "malformed"))])

    def test_several_violations_on_one_line(self):
        self.assertEqual(check_dataset(f"{GOOD}\n{BAD}", BOARD),
                         [(2, v) for v in find_violations(BAD, BOARD)])


class Shapes(unittest.TestCase):
    def test_rules(self):
        cases = [
            ("1", '"integer"', True), ("null", '"integer"', False), ("null", '"integer?"', True),
            ("[]", '["integer"]', True), ("[1,null]", '["integer?"]', True), ('[1,"a"]', '["integer"]', False),
            ('[1,"a"]', "[]", True), ("{}", "[]", False), ("{}", "{}", True), ('{"a":1}', "{}", False),
            ("{}", '{"a?":"any"}', True), ("{}", '{"a":"any"}', False), ('{"a":null}', '{"a?":"string"}', False),
            ("[1", '["integer"]', False), ("[[[1]]]", '[[["integer"]]]', True),
        ]
        for data, shape, expected in cases:
            with self.subTest(data=data, shape=shape):
                self.assertIs(matches_shape(data, shape), expected)

    def test_malformed_shapes(self):
        for shape in ("", "1", "null", "true", '"int"', '""', '"?"', '"integer??"', '"array"', '"object?"',
                      '["integer","string"]', '{"a":1}', '{"a":"any","a?":"any"}'):
            with self.subTest(shape=shape), self.assertRaises(ValueError):
                matches_shape("1", shape)


# --- a strict library parse and a recursive checker, used only as references ---


def strict_loads(text):
    def pairs(items):
        if len({name for name, _ in items}) != len(items):
            raise ValueError("repeated name")
        return dict(items)

    def constant(name):
        raise ValueError(name)

    def number(literal):
        if math.isinf(float(literal)):
            raise ValueError(literal)
        return float(literal)

    return json.loads(text, object_pairs_hook=pairs, parse_constant=constant, parse_float=number)


def reference(value, schema, path="$"):
    if value is None and schema.get("nullable"):
        return []
    kind = schema["type"]
    names = {"NoneType": ["null"], "bool": ["boolean"], "int": ["integer", "number"], "float": ["number"],
             "str": ["string"], "list": ["array"], "dict": ["object"]}[type(value).__name__]
    if kind != "any" and kind not in names:
        return [(path, "type")]
    out = []
    if kind == "array" and "items" in schema:
        for i, element in enumerate(value):
            out += reference(element, schema["items"], f"{path}[{i}]")
    if kind == "object":
        fields = schema.get("properties", {})
        for name, child in fields.items():
            if name in value:
                out += reference(value[name], child, f"{path}.{name}")
            elif name in schema.get("required", []):
                out.append((f"{path}.{name}", "missing"))
        if not schema.get("allow_extra", True):
            out += [(f"{path}.{name}", "unexpected") for name in value if name not in fields]
    return out


def random_schema(rng, depth):
    kinds = ["any", "null", "boolean", "integer", "number", "string"] + ["array", "object"] * (4 if depth else 0)
    schema = {"type": rng.choice(kinds)}
    if schema["type"] == "array" and rng.random() < 0.9:
        schema["items"] = random_schema(rng, depth - 1)
    if schema["type"] == "object":
        names = rng.sample("abc", rng.randint(0, 3))
        schema["properties"] = {n: random_schema(rng, depth - 1) for n in names}
        schema["required"] = [n for n in names if rng.random() < 0.5]
        schema["allow_extra"] = rng.random() < 0.5
    if rng.random() < 0.15:
        schema["nullable"] = True
    return schema


def random_data(rng, depth):
    if depth == 0 or rng.random() < 0.3:
        return rng.choice([None, True, False, 0, -7, 1.0, 2.5e-9, "", "a", '\\"{', "\u00e9\n", "\U0001f600"])
    if rng.random() < 0.5:
        return [random_data(rng, depth - 1) for _ in range(rng.randint(0, 3))]
    return {n: random_data(rng, depth - 1) for n in rng.sample("abcd", rng.randint(0, 4))}


def fitting_data(rng, schema):
    if rng.random() < 0.05:
        return random_data(rng, 1)
    kind = schema["type"]
    if kind == "object":
        return {n: fitting_data(rng, s) for n, s in schema["properties"].items()
                if n in schema["required"] or rng.random() < 0.5}
    if kind == "array":
        return [fitting_data(rng, schema.get("items", {"type": "any"})) for _ in range(rng.randint(0, 3))]
    return {"any": 0, "null": None, "boolean": True, "integer": -3, "number": 1.5, "string": "]"}[kind]


class RandomComparison(unittest.TestCase):
    def test_checks_against_reference(self):
        rng = random.Random(14)
        good = bad = 0
        for _ in range(4000):
            schema = random_schema(rng, 3)
            data = fitting_data(rng, schema) if rng.random() < 0.7 else random_data(rng, 3)
            text = json.dumps(data, ensure_ascii=rng.random() < 0.5, indent=rng.choice([None, 1]))
            schema_text = json.dumps(schema)
            expected = reference(data, schema)
            self.assertEqual(found(text, schema_text), expected, (text, schema_text))
            self.assertIs(validate(text, schema_text), not expected)
            self.assertEqual(found(text, schema_text, limit=2), expected[:2])
            good, bad = good + (not expected), bad + bool(expected)
        self.assertGreater(min(good, bad), 1000)

    def test_parser_on_damaged_text(self):
        rng = random.Random(41)
        good = bad = 0
        for _ in range(20000):
            chars = list(json.dumps(random_data(rng, 3), ensure_ascii=rng.random() < 0.5))
            for _ in range(rng.randint(0, 2)):
                spot = rng.randrange(len(chars) + 1)
                chars[spot:spot + rng.randint(0, 1)] = rng.choice(["", *'{}[],:"\\ \n019.-+eEutab'])
                chars = chars or [" "]
            text = "".join(chars)
            try:
                expected = strict_loads(text)
            except ValueError:
                bad += 1
                with self.assertRaises(ValueError, msg=text):
                    parse_json(text)
            else:
                good += 1
                self.assertEqual(repr(parse_json(text)), repr(expected), text)
        self.assertGreater(min(good, bad), 4000)


if __name__ == "__main__":
    unittest.main()

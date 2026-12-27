"""Tests for x012. Run with: practicebank test x012 --target solution"""

import copy
import json
import random
import time
import unittest
from collections import defaultdict

from solution import parse_json, query, query_pairs, query_values


def sample():
    return {
        "name": "Ana",
        "contacts": {"cell": "555-0100", "home": "555-0101"},
        "backup": {"cell": "555-0199", "email": None},
        "office": {},
    }


def all_entries(node, keys=()):
    """Every (keys, value) in the document, with the root included."""
    yield keys, node
    if isinstance(node, dict):
        for key, child in node.items():
            yield from all_entries(child, keys + (key,))


def slow_pairs(data, segments):
    """Compare the pattern with the full key list of every node."""
    return [
        (keys, value) for keys, value in all_entries(data)
        if len(keys) == len(segments)
        and all(s == "*" or s == k for s, k in zip(segments, keys))
    ]


def slow_query(data, segments):
    """The rules of query, built only from slow_pairs."""
    if segments and segments[-1] == "*":
        groups = {}
        for keys, value in slow_pairs(data, segments):
            groups.setdefault(keys[:-1], {})[keys[-1]] = value
        found, before = list(groups.values()), segments[:-1]
    else:
        found = [value for _, value in slow_pairs(data, segments)]
        before = segments
    if not found:
        return None
    return found if "*" in before else found[0]


def random_map(rng, depth):
    keys = rng.sample(["a", "b", "c", "*", "a*", "", "x.y"], rng.randint(0, 5))
    return {
        key: random_map(rng, depth - 1)
        if depth and rng.random() < 0.7
        else rng.choice([None, 0, 1, "", "a", False, 2.5])
        for key in keys
    }


class QueryExamples(unittest.TestCase):
    def test_examples(self):
        contacts = {"cell": "555-0100", "home": "555-0101"}
        backup = {"cell": "555-0199", "email": None}
        cases = [
            (".contacts.cell", "555-0100"),
            ("contacts.cell", "555-0100"),
            ("name", "Ana"),
            ("contacts", contacts),
            (".contacts.fax", None),
            ("name.first", None),
            (".*.cell", ["555-0100", "555-0199"]),
            (".*.home", ["555-0101"]),
            (".*.fax", None),
            (".*.email", [None]),
            ("contacts.*", contacts),
            ("office.*", None),
            (".*.*", [contacts, backup]),
            (".", sample()),
        ]
        for path, expected in cases:
            with self.subTest(path=path):
                self.assertEqual(query(sample(), path), expected)

    def test_malformed_paths(self):
        for path in ("contacts..cell", "..name", "name.", "..", "...", ".*.",
                     None, 3, ["name"]):
            for function in (query, query_values, query_pairs):
                with self.subTest(path=path, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(sample(), path)

    def test_malformed_path_is_reported_after_a_miss(self):
        with self.assertRaises(ValueError):
            query({}, "missing..x")

    def test_data_must_be_a_map(self):
        for data in (None, 5, "text", [1]):
            for function in (query, query_values, query_pairs):
                with self.assertRaises(ValueError):
                    function(data, "a")


class QueryEdges(unittest.TestCase):
    def test_no_segments(self):
        data = sample()
        self.assertIs(query(data, ""), data)
        self.assertIs(query(data, "."), data)
        self.assertEqual(query({}, ""), {})

    def test_single_star(self):
        self.assertEqual(query({"a": 1, "b": {}}, "*"), {"a": 1, "b": {}})
        self.assertEqual(query({"a": 1}, ".*"), {"a": 1})
        self.assertIsNone(query({}, "*"))

    def test_star_below_scalar_or_missing_key(self):
        self.assertIsNone(query({"a": 1}, "a.*"))
        self.assertIsNone(query({"a": 1}, "b.*"))
        self.assertIsNone(query({"a": 1, "b": {}}, "*.*"))

    def test_double_star_keeps_scalars_out(self):
        data = {"a": 1, "b": {"x": 2}, "c": {}, "d": {"x": 3, "y": {"z": 4}}}
        self.assertEqual(query(data, ".*.*"), [{"x": 2}, {"x": 3, "y": {"z": 4}}])
        self.assertEqual(query(data, "*.*.*"), [{"z": 4}])
        self.assertIsNone(query(data, "*.*.*.*"))

    def test_star_positions(self):
        data = {"r": {"a": {"k": {"v": 1}}, "b": {"k": {"v": 2}}, "c": {"k": 3}}}
        self.assertEqual(query(data, "r.*.k"), [{"v": 1}, {"v": 2}, 3])
        self.assertEqual(query(data, "r.*.k.v"), [1, 2])
        self.assertEqual(query(data, "r.*.k.*"), [{"v": 1}, {"v": 2}])
        self.assertEqual(query(data, "*.*.*.v"), [1, 2])
        self.assertEqual(query(data, "r.a.*"), {"k": {"v": 1}})

    def test_one_match_under_an_inner_star_is_a_list(self):
        self.assertEqual(query({"a": {"b": 1}}, "*.b"), [1])
        self.assertEqual(query({"a": {"b": 1}}, "*.*"), [{"b": 1}])

    def test_falsy_values_are_matches(self):
        for value in (0, "", False, {}):
            self.assertEqual(query({"a": value}, "a"), value)
            self.assertEqual(query({"p": {"a": value}}, "*.a"), [value])
        self.assertEqual(query({"a": None}, "*"), {"a": None})
        self.assertEqual(query({"p": {"a": None}}, "*.*"), [{"a": None}])

    def test_order_follows_the_maps(self):
        data = {"z": {"k": 1}, "a": {"k": 2}, "m": {"k": 1}}
        self.assertEqual(query(data, "*.k"), [1, 2, 1])

    def test_star_is_special_only_as_a_whole_segment(self):
        data = {"a*": 1, "ab": 2, "*": 3}
        self.assertEqual(query(data, "a*"), 1)
        self.assertIsNone(query(data, "**"))
        self.assertEqual(query(data, "*"), data)

    def test_keys_match_exactly(self):
        data = {"a b": 1, "É": 2, "x.y": 3, "": 4, "0": 5}
        self.assertEqual(query(data, "a b"), 1)
        self.assertEqual(query(data, "É"), 2)
        self.assertEqual(query(data, "0"), 5)
        self.assertIsNone(query(data, "A b"))
        self.assertIsNone(query(data, "x.y"))
        self.assertEqual(query_values(data, "*"), [1, 2, 3, 4, 5])

    def test_lists_and_strings_have_no_keys(self):
        data = {"a": [{"b": 1}], "s": "text"}
        self.assertEqual(query(data, "a"), [{"b": 1}])
        for path in ("a.b", "a.0", "a.*", "s.t", "*.b", "*.*"):
            self.assertIsNone(query(data, path))

    def test_data_is_not_changed(self):
        data = defaultdict(dict, {"a": {"b": 1}})
        self.assertIsNone(query(data, "missing.b"))
        self.assertEqual(query_pairs(data, "missing"), [])
        self.assertEqual(dict(data), {"a": {"b": 1}})

        plain = sample()
        query(plain, "contacts.*")["new"] = 1
        query(plain, "*.*")[0]["new"] = 1
        query(plain, "*")["new"] = 1
        self.assertEqual(plain, sample())


class Variants(unittest.TestCase):
    def test_values(self):
        data = sample()
        self.assertEqual(
            query_values(data, ".*.*"),
            ["555-0100", "555-0101", "555-0199", None],
        )
        self.assertEqual(query_values(data, "name"), ["Ana"])
        self.assertEqual(query_values(data, "backup.email"), [None])
        self.assertEqual(query_values(data, "office"), [{}])
        self.assertEqual(query_values(data, "office.*"), [])
        self.assertEqual(query_values(data, "fax"), [])
        self.assertEqual(query_values(data, "."), [data])

    def test_pairs(self):
        data = sample()
        self.assertEqual(query_pairs(data, ".*.cell"), [
            (("contacts", "cell"), "555-0100"),
            (("backup", "cell"), "555-0199"),
        ])
        self.assertEqual(query_pairs(data, "backup.*"), [
            (("backup", "cell"), "555-0199"),
            (("backup", "email"), None),
        ])
        self.assertEqual(query_pairs(data, "name.first"), [])
        self.assertEqual(query_pairs(data, ""), [((), data)])


class RandomAndLarge(unittest.TestCase):
    def test_random_against_brute_force(self):
        rng = random.Random(12)
        hits = 0
        for _ in range(4000):
            data = random_map(rng, 4)
            before = copy.deepcopy(data)
            segments = [rng.choice(["a", "b", "c", "a*", "*", "*", "*"])
                        for _ in range(rng.randint(0, 5))]
            path = rng.choice(["", "."]) + ".".join(segments)
            pairs = slow_pairs(data, segments)
            expected = slow_query(data, segments)
            # repr also tells 0 from False and checks the order of the keys.
            self.assertEqual(repr(query(data, path)), repr(expected), path)
            self.assertEqual(repr(query_pairs(data, path)), repr(pairs), path)
            self.assertEqual(repr(query_values(data, path)),
                             repr([v for _, v in pairs]), path)
            self.assertEqual(data, before)
            hits += len(segments) > 1 and expected is not None
        self.assertGreater(hits, 400)

    def test_long_path(self):
        data = 7
        for _ in range(5000):
            data = {"a": data}
        self.assertEqual(query(data, ".".join(["a"] * 5000)), 7)
        self.assertEqual(query(data, ".".join(["*"] * 4999 + ["a"])), [7])

    def test_full_size_document(self):
        data = {f"u{i}": {"cell": i, "home": -i} for i in range(33_333)}
        start = time.perf_counter()
        self.assertEqual(query(data, ".*.cell"), list(range(33_333)))
        self.assertEqual(len(query(data, ".*.*")), 33_333)
        self.assertEqual(len(query_pairs(data, "*.*")), 66_666)
        self.assertLess(time.perf_counter() - start, 3)


class Adversarial(unittest.TestCase):
    def test_only_one_star_decides_the_shape(self):
        data = {"a": {"b": {"c": {"d": 1}}}}
        inner = {"c": {"d": 1}}
        self.assertEqual(query(data, "a.b.*"), {"c": {"d": 1}})
        self.assertEqual(query(data, "*.b"), [inner])
        self.assertEqual(query(data, "a.*.*"), [{"c": {"d": 1}}])
        self.assertEqual(query(data, "a.*.c"), [{"d": 1}])
        self.assertEqual(query(data, "*.b.*"), [{"c": {"d": 1}}])
        self.assertEqual(query(data, "*.*.*.*"), [{"d": 1}])
        self.assertIsNone(query(data, "*.*.*.*.*"))

    def test_stored_star_key(self):
        data = {"*": {"x": 1}, "a": {"*": 2, "x": 3}}
        self.assertEqual(query(data, "*.x"), [1, 3])
        self.assertEqual(query(data, "a.*"), {"*": 2, "x": 3})
        self.assertEqual(query_pairs(data, "*.*"),
                         [(("*", "x"), 1), (("a", "*"), 2), (("a", "x"), 3)])

    def test_star_reads_a_default_map_without_growing_it(self):
        inner = defaultdict(dict, {"cell": 1})
        data = {"a": inner, "b": defaultdict(dict)}
        self.assertEqual(query(data, "*.fax"), None)
        self.assertEqual(query(data, "*.cell"), [1])
        self.assertEqual(query(data, "*.*"), [{"cell": 1}])
        self.assertEqual((len(inner), len(data["b"])), (1, 0))

    def test_deep_pairs_do_not_recurse(self):
        data = "end"
        for _ in range(1500):
            data = {"a": data}
        self.assertEqual(query_pairs(data, ".".join(["*"] * 1500)),
                         [(("a",) * 1500, "end")])


class ParseJson(unittest.TestCase):
    def test_sample_round_trip(self):
        for indent in (None, 2):
            parsed = parse_json(json.dumps(sample(), indent=indent))
            self.assertEqual(parsed, sample())
        self.assertEqual(query(parsed, ".*.cell"), ["555-0100", "555-0199"])

    def test_accepted_text(self):
        for text in (
            "{}", " \t\r\n{ } \n", '{"a":{}}', '{"a":{},"b":{"c":{}}}',
            '{"a":0,"b":-0,"c":-12,"d":1.50,"e":1e3,"f":2E-2,"g":0.5e+1}',
            '{"t":true,"f":false,"n":null}', '{"":1}', '{"a":1,"a":2}',
            '{"a":{"b":1},"a":{"c":2}}',
            r'{"s":"\"\\\/\b\f\n\r\t\u0041\u00e9"}',
            r'{"s":"\ud83d\ude00 \ud83d \ude00 \ud83dA \ud83d\u0041"}',
            '{"é ☃":"{,}:"}',
            r'{"s":"\ud83d\uffff \ud83d\ue000 \udbff\udfff \ud800\udc00 \udc00"}',
        ):
            with self.subTest(text=text):
                self.assertEqual(repr(parse_json(text)), repr(json.loads(text)))

    def test_rejected_text(self):
        for text in (
            "", "  ", "{", "}", "{}}", "{} x", "1", '"a"', "null", "[]",
            '{"a"}', '{"a":}', '{"a":1,}', '{,"a":1}', '{"a":1 "b":2}',
            '{"a" 1}', "{a:1}", "{'a':1}", '{"a":1', '{"a":{"b":1}',
            '{"a":01}', '{"a":-}', '{"a":+1}', '{"a":1.}', '{"a":.5}',
            '{"a":1e}', '{"a":١}', '{"a":1²}', '{"a":True}', '{"a":nul}',
            '{"a":nullx}', '{"a":NaN}', '{"a":Infinity}', '{"a":"b}',
            '{"a":"\n"}', '{"a":"\x1f"}', r'{"a":"\x"}', r'{"a":"\u12g4"}',
            r'{"a":"\u12"}', '{"a":"\\', '{"a":[1]}', '{"a":[]}',
            '\u00a0{}', None, 5, b"{}",
        ):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_json(text)

    def test_random_against_the_library(self):
        rng = random.Random(7)
        for _ in range(500):
            text = json.dumps(random_map(rng, 4), indent=rng.choice([None, 1]),
                              ensure_ascii=rng.random() < 0.5)
            self.assertEqual(repr(parse_json(text)), repr(json.loads(text)))
            # Damage one character. Both parsers must agree on the outcome.
            spot = rng.randrange(len(text))
            broken = text[:spot] + rng.choice('{}":,0 -e') + text[spot + 1:]
            try:
                expected = json.loads(broken)
            except ValueError:
                expected = None
            if isinstance(expected, dict):
                self.assertEqual(repr(parse_json(broken)), repr(expected))
            else:
                with self.assertRaises(ValueError):
                    parse_json(broken)

    def test_deep_text(self):
        depth = 20_000
        node = parse_json('{"a":' * depth + "1" + "}" * depth)
        for _ in range(depth):
            node = node["a"]
        self.assertEqual(node, 1)


if __name__ == "__main__":
    unittest.main()

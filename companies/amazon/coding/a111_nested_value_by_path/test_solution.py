import copy
import random
import re
import unittest
from collections import defaultdict

from solution import (get, get_escaped, get_loose, get_quoted, get_strict,
                      get_with_negative, has, set_value)

SAMPLE = {"a": {"b": [10, 20, {"c": None}]}, "0": "zero", "n": 0}
MISSING = object()

INDEX = r"\[(?:0|[1-9][0-9]{0,17})\]"
NAME = r"[^.\[\]]+"
VALID_PATH = re.compile(rf"(?:(?:{NAME}|{INDEX})(?:\.{NAME}|{INDEX})*)?")

MALFORMED = [
    "a[1.2]", ".", ".a", "a.", "a..b", "a.[0]", "a[0]b", "a[0].", "a[", "a[0", "a[]",
    "a]", "]", "[", "a[-1]", "a[+1]", "a[ 1]", "a[1 ]", "a[1_0]", "a[01]",
    "a[00]", "a[x]", "a[1.5]", "a[0]]", "a[[0]]", "a[\u0661]", "a[\u00b2]",
    "a[" + "1" * 19 + "]", "a[" + "1" * 5000 + "]",
]


def all_paths(value, prefix=""):
    """Brute force: list every (path, value) pair in a small structure."""
    pairs = [(prefix, value)]
    if isinstance(value, dict):
        for key, child in value.items():
            pairs += all_paths(child, f"{prefix}.{key}" if prefix else key)
    elif isinstance(value, list):
        for i, child in enumerate(value):
            pairs += all_paths(child, f"{prefix}[{i}]")
    return pairs


def random_value(rng, depth):
    kind = rng.randrange(5) if depth else 4
    if kind < 2:
        keys = rng.sample(["a", "b", "0", "1"], rng.randrange(4))
        return {key: random_value(rng, depth - 1) for key in keys}
    if kind < 4:
        return [random_value(rng, depth - 1) for _ in range(rng.randrange(4))]
    return rng.choice([None, 0, 1, False, "", "ab"])


class GetTest(unittest.TestCase):
    def test_source_path(self):
        obj = {"ab": [0, {"c": {"d": [[], [], list(range(100, 114))]}}]}
        self.assertEqual(get(obj, "ab[1].c.d[2][13]"), 113)
        self.assertEqual(get(obj, "ab[1].c.d[2][14]", "gone"), "gone")

    def test_source_object(self):
        obj = {"ab": [None, {"c": {"d": [None, None, list(range(50))]}}]}
        self.assertEqual(get(obj, "ab[1].c.d[2][13]"), 13)
        self.assertTrue(has(obj, "ab[1].c.d[2][49]"))
        self.assertFalse(has(obj, "ab[1].c.d[2][50]"))

    def test_source_tokenizer_path(self):
        obj = {"a": {"b": [{"c": [0, 1, list(range(20))]}]}}
        self.assertEqual(get(obj, "a.b[0].c[2][13]"), 13)

    def test_question_table(self):
        self.assertEqual(get(SAMPLE, "a.b[1]"), 20)
        self.assertEqual(get(SAMPLE, "a.b"), [10, 20, {"c": None}])
        self.assertIsNone(get(SAMPLE, "a.b[2].c", "none"))
        self.assertEqual(get(SAMPLE, "n", 99), 0)
        self.assertEqual(get(SAMPLE, "0"), "zero")
        for path in ("a.b[3]", "a.x.y", "n.b", "a.b.0"):
            with self.subTest(path=path):
                self.assertEqual(get(SAMPLE, path, -1), -1)
        self.assertIs(get(SAMPLE, ""), SAMPLE)

    def test_default_is_none(self):
        self.assertIsNone(get(SAMPLE, "missing"))

    def test_falsy_values_are_returned(self):
        for value in (None, 0, False, "", [], {}):
            with self.subTest(value=value):
                self.assertIs(get({"k": [value]}, "k[0]", MISSING), value)

    def test_step_must_fit_the_container(self):
        self.assertIs(get({"0": 1}, "[0]", MISSING), MISSING)
        self.assertIs(get({"s": "text"}, "s[0]", MISSING), MISSING)
        self.assertIs(get({"s": None}, "s.t", MISSING), MISSING)
        self.assertIs(get(5, "a", MISSING), MISSING)

    def test_tuple_is_not_an_array(self):
        self.assertIs(get({"t": (1, 2)}, "t[0]", MISSING), MISSING)
        self.assertIs(get({(0,): 1}, "(0,)", MISSING), MISSING)

    def test_whitespace_names_are_kept(self):
        obj = {"\n": {" ": 1}, "a\n": 2}
        self.assertEqual(get(obj, "\n. "), 1)
        self.assertEqual(get(obj, "a\n"), 2)
        self.assertIs(get(obj, "a", MISSING), MISSING)

    def test_root_list(self):
        self.assertEqual(get([[1, 2], {"a": 3}], "[0][1]"), 2)
        self.assertEqual(get([[1, 2], {"a": 3}], "[1].a"), 3)
        self.assertIs(get([], "[0]", MISSING), MISSING)

    def test_index_of_two_digits_and_longest_index(self):
        self.assertEqual(get(list(range(20)), "[10]"), 10)
        self.assertIs(get([1], "[" + "9" * 18 + "]", MISSING), MISSING)

    def test_unusual_names_are_literal(self):
        obj = {" x y ": 1, "\u00e9\u4e2d": 2, "-1": 3, 'q"': 4, "A": 5}
        for key, value in obj.items():
            with self.subTest(key=key):
                self.assertEqual(get(obj, key), value)
        self.assertIs(get(obj, "a", MISSING), MISSING)

    def test_malformed_paths(self):
        for path in MALFORMED + ['a["b"]']:
            with self.subTest(path=path[:30]):
                with self.assertRaises(ValueError):
                    get({"a": [1, 2]}, path)
                # The path is checked even when its first key is missing.
                with self.assertRaises(ValueError):
                    get({}, path)

    def test_path_must_be_a_string(self):
        for path in (None, 0, ["a"]):
            with self.subTest(path=path), self.assertRaises(ValueError):
                get({}, path)

    def test_lookup_adds_nothing(self):
        obj = defaultdict(dict)
        self.assertIs(get(obj, "a.b", MISSING), MISSING)
        self.assertEqual(len(obj), 0)

    def test_deep_structure(self):
        obj = "leaf"
        for _ in range(25000):
            obj = {"a": [obj]}
        path = ".".join(["a[0]"] * 25000)
        self.assertEqual(get(obj, path), "leaf")

    def test_random_against_listing_every_path(self):
        rng = random.Random(111)
        pool = ["a", "b", "0", "1", "[0]", "[1]", "[2]", "[3]"]
        for _ in range(1500):
            obj = random_value(rng, 4)
            before = copy.deepcopy(obj)
            table = dict(all_paths(obj))
            queries = list(table)
            for _ in range(10):
                path = ""
                for part in rng.choices(pool, k=rng.randrange(1, 5)):
                    path += part if part[0] == "[" or not path else "." + part
                queries.append(path)
            for path in queries:
                expected = table.get(path, MISSING)
                self.assertIs(get(obj, path, MISSING), expected, path)
                self.assertIs(get_quoted(obj, path, MISSING), expected, path)
            self.assertEqual(obj, before)

    def test_random_strings_against_a_pattern(self):
        rng = random.Random(112)
        seen = {True: 0, False: 0}
        for _ in range(20000):
            path = "".join(rng.choices("a.[]01", k=rng.randrange(8)))
            valid = VALID_PATH.fullmatch(path) is not None
            seen[valid] += 1
            if valid:
                get({}, path)
            else:
                with self.assertRaises(ValueError, msg=path):
                    get({}, path)
        self.assertGreater(min(seen.values()), 500)


class SetValueTest(unittest.TestCase):
    def test_replace(self):
        obj = {"a": [1, {"b": 2}]}
        self.assertIsNone(set_value(obj, "a[1].b", 3))
        set_value(obj, "a[0]", 0)
        self.assertEqual(obj, {"a": [0, {"b": 3}]})

    def test_create_and_append(self):
        obj = {}
        set_value(obj, "a.b[0].c", 1)
        self.assertEqual(obj, {"a": {"b": [{"c": 1}]}})
        set_value(obj, "a.b[1][0]", 2)
        self.assertEqual(obj, {"a": {"b": [{"c": 1}, [2]]}})
        root = []
        set_value(root, "[0]", "x")
        self.assertEqual(root, ["x"])

    def test_falsy_entries_count_as_existing(self):
        obj = {"a": {}, "b": [], "z": 0}
        inner, items = obj["a"], obj["b"]
        set_value(obj, "a.x", 1)
        set_value(obj, "b[0][0][0]", None)
        set_value(obj, "z", False)
        self.assertIs(obj["a"], inner)
        self.assertIs(obj["b"], items)
        self.assertEqual(obj, {"a": {"x": 1}, "b": [[[None]]], "z": False})
        with self.assertRaises(TypeError):
            set_value(obj, "z.x", 1)

    def test_errors_leave_the_object_unchanged(self):
        cases = [
            ("l[3]", IndexError), ("l[3].x", IndexError),
            ("new[1]", IndexError), ("new.a[0].b[2]", IndexError),
            ("l[2][1]", IndexError),
            ("l.x", TypeError), ("m[0]", TypeError), ("none.x", TypeError),
            ("l[0].x", TypeError), ("", ValueError), ("new..x", ValueError),
            ("l[-1]", ValueError),
        ]
        for path, error in cases:
            obj = {"l": [1, 2], "m": {}, "none": None}
            before = copy.deepcopy(obj)
            with self.subTest(path=path):
                with self.assertRaises(error):
                    set_value(obj, path, 9)
                self.assertEqual(obj, before)

    def test_random_set_then_get(self):
        rng = random.Random(113)
        for _ in range(1500):
            obj = random_value(rng, 4)
            places = [path for path, _ in all_paths(obj) if path]
            if not places:
                continue
            path = rng.choice(places)
            inside = (path + ".", path + "[")
            others = {p: v for p, v in all_paths(obj)
                      if not isinstance(v, (dict, list))
                      and p != path and not p.startswith(inside)}
            marker = object()
            set_value(obj, path, marker)
            self.assertIs(get(obj, path), marker)
            for other, value in others.items():
                self.assertIs(get(obj, other, MISSING), value)

    def test_deep_create(self):
        obj = {}
        path = ".".join(["a[0]"] * 5000)
        set_value(obj, path, 7)
        self.assertEqual(get(obj, path), 7)


class GetQuotedTest(unittest.TestCase):
    def test_quoted_keys(self):
        obj = {"a": {"x.y": [5], "]": 6, "": 7, 'q"\\': 8, "0": 9}}
        self.assertEqual(get_quoted(obj, 'a["x.y"][0]'), 5)
        self.assertEqual(get_quoted(obj, 'a["]"]'), 6)
        self.assertEqual(get_quoted(obj, 'a[""]'), 7)
        self.assertEqual(get_quoted(obj, r'a["q\"\\"]'), 8)
        self.assertEqual(get_quoted(obj, 'a["0"]'), 9)
        self.assertEqual(get_quoted(obj, '["a"]["0"]'), 9)
        self.assertIs(get_quoted([1], '["0"]', MISSING), MISSING)

    def test_quotes_outside_brackets_are_literal(self):
        self.assertEqual(get_quoted({'"a"': 1}, '"a"'), 1)

    def test_malformed(self):
        extra = ['a["', 'a["b', 'a["b"', 'a["b]', r'a["\n"]', 'a["\\',
                 'a["b"c]', 'a["b"]c', "a['b']", 'a."b.c"[']
        for path in MALFORMED + extra:
            with self.subTest(path=path[:30]):
                with self.assertRaises(ValueError):
                    get_quoted({}, path)

    def test_random_round_trip(self):
        rng = random.Random(114)
        for _ in range(3000):
            key = "".join(rng.choices('a.[]"\\0', k=rng.randrange(7)))
            text = key.replace("\\", "\\\\").replace('"', '\\"')
            self.assertEqual(get_quoted({key: [1]}, f'["{text}"][0]'), 1, key)


class HasAndStrictTest(unittest.TestCase):
    def test_has(self):
        for value in (None, 0, False, "", [], {}):
            with self.subTest(value=value):
                self.assertIs(has({"k": value}, "k"), True)
        self.assertIs(has(SAMPLE, ""), True)
        for path in ("a.b[3]", "a.x", "n.b", "a.b.0", "[0]"):
            with self.subTest(path=path):
                self.assertIs(has(SAMPLE, path), False)

    def test_strict_returns_values(self):
        self.assertEqual(get_strict(SAMPLE, "a.b[0]"), 10)
        self.assertIsNone(get_strict(SAMPLE, "a.b[2].c"))
        self.assertIs(get_strict(SAMPLE, ""), SAMPLE)

    def test_strict_errors(self):
        cases = [("a.x", KeyError), ("a.b[3]", IndexError),
                 ("n.b", TypeError), ("a.b.0", TypeError), ("a[0]", TypeError),
                 ("zz..a", ValueError), ("a[-1]", ValueError)]
        for path, error in cases:
            with self.subTest(path=path), self.assertRaises(error):
                get_strict(SAMPLE, path)
        with self.assertRaises(TypeError):
            get_strict({"s": "text"}, "s[0]")

    def test_nothing_is_added(self):
        obj = defaultdict(dict)
        self.assertFalse(has(obj, "a.b"))
        self.assertIs(get_loose(obj, "a", MISSING), MISSING)
        with self.assertRaises(KeyError):
            get_strict(obj, "a")
        self.assertEqual(len(obj), 0)

    def test_malformed(self):
        for path in MALFORMED:
            for call in (has, get_strict, get_loose):
                with self.subTest(path=path[:30], call=call.__name__):
                    with self.assertRaises(ValueError):
                        call({}, path)

    def test_random_against_listing_every_path(self):
        rng = random.Random(115)
        pool = ["a", "b", "0", "1", "[0]", "[1]", "[2]", "[3]"]
        for _ in range(800):
            obj = random_value(rng, 4)
            table = dict(all_paths(obj))
            queries = list(table)
            for _ in range(10):
                path = ""
                for part in rng.choices(pool, k=rng.randrange(1, 5)):
                    path += part if part[0] == "[" or not path else "." + part
                queries.append(path)
            for path in queries:
                self.assertIs(has(obj, path), path in table, path)
                if path in table:
                    self.assertIs(get_strict(obj, path), table[path])
                else:
                    with self.assertRaises((KeyError, IndexError, TypeError)):
                        get_strict(obj, path)


class GetLooseTest(unittest.TestCase):
    def test_keys_and_positions_mix(self):
        obj = {"a": [5, 6], "m": {"0": "z"}}
        self.assertEqual(get_loose(obj, "a.1"), 6)
        self.assertEqual(get_loose(obj, "a[1]"), 6)
        self.assertEqual(get_loose(obj, "m[0]"), "z")
        self.assertEqual(get_loose(obj, "m.0"), "z")
        self.assertIsNone(get_loose({"k": None}, "k", "d"))

    def test_misses(self):
        obj = {"a": [5, 6], "s": "text"}
        for path in ("a.2", "a[2]", "a.01", "a.00", "a.x", "a.-1", "a.+1",
                     "a.\u0661", "a." + "1" * 5000, "s.0", "s[0]", "z"):
            with self.subTest(path=path[:30]):
                self.assertIs(get_loose(obj, path, MISSING), MISSING)


class GetEscapedTest(unittest.TestCase):
    def test_escapes(self):
        obj = {"a.b": [1], "a": {"b": 2}, "x[0]": 3, "q\\": {"r": 4}}
        self.assertEqual(get_escaped(obj, r"a\.b[0]"), 1)
        self.assertEqual(get_escaped(obj, "a.b"), 2)
        self.assertEqual(get_escaped(obj, r"x\[0\]"), 3)
        self.assertEqual(get_escaped(obj, r"q\\.r"), 4)
        self.assertEqual(get_escaped({"a": {".": 5}}, r"a.\."), 5)

    def test_backslash_is_literal_in_get(self):
        self.assertEqual(get({"a\\": {"b": 1}}, r"a\.b"), 1)

    def test_malformed(self):
        for path in MALFORMED + ["a\\", r"a\b", "\\", r"a[0\]", r"a[0]\."]:
            with self.subTest(path=path[:30]):
                with self.assertRaises(ValueError):
                    get_escaped({}, path)

    def test_random_round_trip(self):
        rng = random.Random(116)
        for _ in range(3000):
            keys = ["".join(rng.choices("a.[]\\0", k=rng.randrange(1, 6)))
                    for _ in range(2)]
            texts = []
            for key in keys:
                for char in "\\.[]":
                    key = key.replace(char, "\\" + char)
                texts.append(key)
            obj = {keys[0]: {keys[1]: 1}}
            self.assertEqual(get_escaped(obj, ".".join(texts)), 1, keys)


class GetWithNegativeTest(unittest.TestCase):
    def test_from_the_end(self):
        obj = {"a": [10, 20, 30]}
        self.assertEqual(get_with_negative(obj, "a[-1]"), 30)
        self.assertEqual(get_with_negative(obj, "a[-3]"), 10)
        self.assertEqual(get_with_negative(obj, "a[0]"), 10)
        self.assertIs(get_with_negative(obj, "a[-4]", MISSING), MISSING)
        self.assertIs(get_with_negative(obj, "a[3]", MISSING), MISSING)
        self.assertIs(get_with_negative([], "[-1]", MISSING), MISSING)
        self.assertIs(get_with_negative("abc", "[-1]", MISSING), MISSING)

    def test_malformed(self):
        for path in ("[-0]", "[-01]", "[-]", "[--1]", "[1-]", "[- 1]"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                get_with_negative([1], path)


class ReviewTest(unittest.TestCase):
    def test_line_break_next_to_an_index_is_malformed(self):
        for path in ("a[0]\n", "a[0\n]", "a[\n0]", "a[\uff11]"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                get({"a": [1, 2]}, path)

    def test_failed_set_adds_nothing_to_a_defaultdict(self):
        obj = defaultdict(dict)
        with self.assertRaises(IndexError):
            set_value(obj, "k[1]", 0)
        self.assertEqual(len(obj), 0)

    def test_minus_sign_outside_brackets_is_part_of_a_key(self):
        self.assertEqual(get_with_negative({"a": {"-1": 4}}, "a.-1"), 4)
        self.assertEqual(get_with_negative({"a": [4]}, "a.-1", "d"), "d")


if __name__ == "__main__":
    unittest.main()

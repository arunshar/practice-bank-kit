import io
import json
import random
import re
import unittest
from unittest import mock

from solution import main, parse_scalar, parse_yaml, to_json, yaml_to_json


def brute_parse(text):
    """Slow reference: split a block into chunks by its first indent, recurse."""
    lines = []
    for raw in text.split("\n"):
        if raw.strip() and not raw.strip().startswith("#"):
            lines.append((len(raw) - len(raw.lstrip(" ")), raw.strip()))
    return brute_block(lines)


def brute_scalar(token):
    if token[0] == "'":
        return token[1:-1].replace("''", "'")
    if token[0] == '"':
        return json.loads(token)
    if token in ("true", "false", "null", "~"):
        return {"true": True, "false": False}.get(token)
    for kind in (int, float):
        try:
            return kind(token)
        except ValueError:
            pass
    return token


def brute_block(lines):
    if not lines:
        return None
    base = lines[0][0]
    is_list = lines[0][1] == "-" or lines[0][1].startswith("- ")
    chunks = []
    for indent, content in lines:
        starts_item = content == "-" or content.startswith("- ")
        if indent == base and starts_item == is_list:
            chunks.append([(indent, content)])
        else:
            chunks[-1].append((indent, content))
    if is_list:
        result = []
        for (indent, content), *rest in chunks:
            tail = content[1:].strip()
            if tail and (tail.startswith("- ") or tail == "-"
                         or re.match(r"""[^'"]*?:( |$)""", tail)):
                rest = [(indent + len(content) - len(tail), tail)] + rest
                tail = ""
            result.append(brute_scalar(tail) if tail else brute_block(rest))
        return result
    result = {}
    for (indent, content), *rest in chunks:
        key, _, tail = content.partition(":")
        tail = tail.strip()
        result[key] = brute_scalar(tail) if tail else brute_block(rest)
    return result


SCALARS = [
    ("web", "web"), ("two words", "two words"), ("7", 7), ("-12", -12),
    ("2.5", 2.5), ("1e3", 1000.0), ("true", True), ("false", False),
    ("null", None), ("~", None), ("'8080'", "8080"), ('"true"', "true"),
    ("'it''s: ok'", "it's: ok"), ('"a\\nb"', "a\nb"), ("http://x.y:80/z", "http://x.y:80/z"),
]


def random_tree(rng, depth):
    """Return (value, function that renders it as lines at an indent)."""
    kind = rng.choice("mls" if depth else "s")
    if kind == "s":
        token, value = rng.choice(SCALARS)
        return value, token
    if kind == "l":
        return build_list(rng, depth)
    return build_map(rng, depth)


def build_list(rng, depth):
    kids = [random_tree(rng, depth - 1) for _ in range(rng.randint(1, 4))]
    return [value for value, _ in kids], ("l", [form for _, form in kids])


def build_map(rng, depth):
    keys = rng.sample(["a", "b", "Z", "k1", "10", "9", "long key", "x.y"], rng.randint(1, 4))
    kids = {key: random_tree(rng, depth - 1) for key in keys}
    return ({key: value for key, (value, _) in kids.items()},
            ("m", [(key, form) for key, (_, form) in kids.items()]))


def render(rng, form, indent):
    kind, children = form
    out = []
    for child in children:
        key, body = child if kind == "m" else (None, child)
        head = " " * indent + (key + ":" if kind == "m" else "-")
        if isinstance(body, str):
            out.append(head + " " + body + " " * rng.randint(0, 2))
        elif kind == "l" and rng.random() < 0.5:
            gap = rng.randint(1, 3)
            inner = render(rng, body, indent + 1 + gap)
            inner_text = "\n".join(inner).split("\n")
            first = next(i for i, line in enumerate(inner_text)
                         if line.strip() and not line.strip().startswith("#"))
            out.extend(inner_text[:first])
            out.append(head + " " * gap + inner_text[first].lstrip(" "))
            out.extend(inner_text[first + 1:])
        else:
            same = kind == "m" and body[0] == "l" and rng.random() < 0.4
            out.append(head)
            out.extend(render(rng, body, indent + (0 if same else rng.randint(1, 4))))
        if rng.random() < 0.15:
            out.append(rng.choice(["", "   ", "# note", "         # deep: note", " \t"]))
    return out


class SourceExamples(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(yaml_to_json("server:\n  host: localhost\n  port: 8080"),
                         '{"server":{"host":"localhost","port":8080}}')

    def test_example_2(self):
        text = ("service:\n  enabled: true\n  replicas: 3\n  tags:\n"
                "    - backend\n    - production")
        self.assertEqual(
            yaml_to_json(text),
            '{"service":{"enabled":true,"replicas":3,"tags":["backend","production"]}}')

    def test_stdin_to_stdout(self):
        with mock.patch("sys.stdin", io.StringIO("b: 1\na: ~\n")), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            main()
        self.assertEqual(out.getvalue(), '{"a":null,"b":1}\n')


class Scalars(unittest.TestCase):
    def check(self, token, expected):
        value = parse_scalar(token)
        self.assertEqual(value, expected, token)
        self.assertIs(type(value), type(expected), token)

    def test_table(self):
        for token, expected in SCALARS:
            self.check(token, expected)

    def test_numbers(self):
        for token, expected in [("0", 0), ("+5", 5), ("007", 7), ("1.", 1.0), (".5", 0.5),
                                ("-.5e-1", -0.05), ("3.0", 3.0), ("2E2", 200.0)]:
            self.check(token, expected)

    def test_tokens_that_stay_text(self):
        for token in ["True", "NULL", "yes", "1_000", "1.2.3", "-", ".", "e5", "1e", "0x1F",
                      "nan", ".inf", "inf", "1e999", "\u0663", "\u00b2", "[1, 2]", "{}", "# x",
                      "2026-07-31", "1 2"]:
            self.check(token, token)

    def test_quotes(self):
        self.check("''", "")
        self.check('""', "")
        self.check("'null'", "null")
        self.check("'a\\n'", "a\\n")
        self.check('"q\\"\\\\\\/\\t\\r"', 'q"\\/\t\r')
        self.check("''''", "'")

    def test_bad_quotes(self):
        for token in ["'", '"', "'a", '"a\\"', "'a' b", '"a"b', '"\\x"', "'''"]:
            with self.assertRaises(ValueError, msg=token):
                parse_scalar(token)

    def test_integer_digit_limit(self):
        self.assertEqual(to_json(parse_scalar("-" + "9" * 4300)), "-" + "9" * 4300)
        with self.assertRaises(ValueError):
            parse_scalar("9" * 4301)


class Structure(unittest.TestCase):
    def test_no_content_is_null(self):
        for text in ["", "\n\n", "  # only a note\n\t\n"]:
            self.assertEqual(yaml_to_json(text), "null")

    def test_missing_values_are_null(self):
        self.assertEqual(parse_yaml("a:\nb:\n  c:\nd: 1"), {"a": None, "b": {"c": None}, "d": 1})
        self.assertEqual(parse_yaml("-\n- 1\n-"), [None, 1, None])

    def test_comments_and_blanks_do_not_end_blocks(self):
        text = "a:\n  b: 1\n# at the margin\n\n        # deep\n  c: 2\r\n"
        self.assertEqual(parse_yaml(text), {"a": {"b": 1, "c": 2}})

    def test_hash_inside_a_value_is_text(self):
        self.assertEqual(parse_yaml("a: 1 # x\nb: x#y"), {"a": "1 # x", "b": "x#y"})

    def test_colons(self):
        self.assertEqual(parse_yaml("u: http://h:80/p\nx:y: 1\nt: 10:30\nm: b: c\nn: - q"),
                         {"u": "http://h:80/p", "x:y": 1, "t": "10:30", "m": "b: c", "n": "- q"})

    def test_keys_stay_strings_and_may_be_quoted(self):
        text = "8080: a\ntrue: b\n'k: 1': c\n\"\": d\n'q' :   e\np : f"
        self.assertEqual(parse_yaml(text),
                         {"8080": "a", "true": "b", "k: 1": "c", "": "d", "q": "e", "p": "f"})

    def test_quoted_list_item_with_colon_is_a_scalar(self):
        self.assertEqual(parse_yaml("- 'a: b'\n- \"c:\"\n- 'k': 1"), ["a: b", "c:", {"k": 1}])

    def test_nested_list_on_deeper_lines(self):
        self.assertEqual(parse_yaml("-\n  - 1\n  - 2\n-\n  a: 3"), [[1, 2], {"a": 3}])

    def test_several_levels_close_at_once(self):
        self.assertEqual(parse_yaml("a:\n  b:\n     c:\n      - 1\nd: 2"),
                         {"a": {"b": {"c": [1]}}, "d": 2})

    def test_siblings_may_use_different_child_indents(self):
        self.assertEqual(parse_yaml("a:\n b: 1\nc:\n    d: 2"), {"a": {"b": 1}, "c": {"d": 2}})

    def test_whole_document_may_be_indented(self):
        self.assertEqual(parse_yaml("  a: 1\n  b: 2"), {"a": 1, "b": 2})

    def test_only_newline_ends_a_line(self):
        self.assertEqual(parse_yaml("a: x\u2028y\nb: p\x0bq"), {"a": "x\u2028y", "b": "p\x0bq"})

    def test_errors_name_the_line(self):
        bad = {
            "a: 1\n  b: 2": 2,              # deeper line after an inline value
            "a:\n    b: 1\n  c: 2": 3,      # indent that matches no open block
            "  a: 1\nb: 2": 2,              # shallower than the document
            "a: 1\n- 2": 2,                 # item among keys
            "- 1\na: 2": 2,                 # key among items
            "a:\n  - 1\n  b: 2": 3,
            "a: 1\n\n# n\na: 2": 4,         # duplicate key, count skipped lines
            "\ta: 1": 1,
            "a:\n \tb: 1": 2,
            "hello": 1,
            "a:\n  hello": 2,
            "---": 1,
            "-5": 1,
            ": 1": 1,
            "a: 'x": 1,
            "a: |\n  text": 2,
            "- 1\n  - 2": 2,
            "-\n  a: 1\n - 2": 3,
            " a:\n- 1": 2,                 # list one column left of its key
            "x:\n   a:\n  - 1": 3,
        }
        for text, number in bad.items():
            with self.assertRaisesRegex(ValueError, rf"^line {number}: ", msg=repr(text)):
                parse_yaml(text)


class Variants(unittest.TestCase):
    def test_compact_items(self):
        text = "jobs:\n  - name: build\n    steps:\n      - run: make\n      - run: test\n  - name: ship"
        self.assertEqual(parse_yaml(text), {"jobs": [
            {"name": "build", "steps": [{"run": "make"}, {"run": "test"}]}, {"name": "ship"}]})

    def test_compact_item_column_counts_the_spaces(self):
        self.assertEqual(parse_yaml("-   a: 1\n    b: 2"), [{"a": 1, "b": 2}])
        with self.assertRaises(ValueError):
            parse_yaml("-   a: 1\n  b: 2")

    def test_compact_nested_lists(self):
        self.assertEqual(parse_yaml("- - 1\n  - 2\n- - - 3\n- -"), [[1, 2], [[3]], [None]])

    def test_compact_key_with_deeper_block(self):
        self.assertEqual(parse_yaml("- a:\n    b: 1\n  c: 2\n- a:\n- 4"),
                         [{"a": {"b": 1}, "c": 2}, {"a": None}, 4])

    def test_list_at_the_indent_of_its_key(self):
        self.assertEqual(parse_yaml("a:\n- 1\n- 2\nb:\n- x: 1\n  y:\n  - 3\nc: 4"),
                         {"a": [1, 2], "b": [{"x": 1, "y": [3]}], "c": 4})

    def test_same_indent_list_inside_an_item(self):
        # The list under "a" shares the column of "a", not the column of the dash.
        self.assertEqual(parse_yaml("- a:\n  - 1\n  b: 2\n- 3"), [{"a": [1], "b": 2}, 3])
        self.assertEqual(parse_yaml("- a:\n- 1"), [{"a": None}, 1])
        with self.assertRaisesRegex(ValueError, "^line 3: "):
            parse_yaml("a:\n- 1\n - 2")
        with self.assertRaisesRegex(ValueError, "^line 4: "):
            parse_yaml("a:\n- 1\nb: 2\n- 3")

    def test_inline_comment_edges(self):
        text = "a: #b: c\nb: x: y # z\nc: 'it' # it's\nd: don't # 'q"
        self.assertEqual(parse_yaml(text, inline_comments=True),
                         {"a": None, "b": "x: y", "c": "it", "d": "don't"})

    def test_inline_comments_switch(self):
        text = ("a: 1 # one\n'k # q': 'v # w' # two\nb: x#y\nc: # none\n"
                "d:  # list\n  - p # i\n  - \"#1\"\n  - # empty\n  - 'm': z # t\ne: 'it''s # in'")
        self.assertEqual(parse_yaml(text, inline_comments=True),
                         {"a": 1, "k # q": "v # w", "b": "x#y", "c": None,
                          "d": ["p", "#1", None, {"m": "z"}], "e": "it's # in"})
        self.assertEqual(yaml_to_json("a: 1 # one", inline_comments=True), '{"a":1}')
        with self.assertRaises(ValueError):
            parse_yaml("a # b: 1", inline_comments=True)


class Output(unittest.TestCase):
    def test_key_order_is_by_code_point(self):
        self.assertEqual(yaml_to_json("b: 1\na: 2\nB: 3\n10: 4\n9: 5"),
                         '{"10":4,"9":5,"B":3,"a":2,"b":1}')

    def test_matches_the_json_module(self):
        value = {"z": [1, 2.5, True, None, "q\"\n\u00e9"], "a": {"c": [], "b": {}}, "m": [[], {}]}
        self.assertEqual(to_json(value), json.dumps(value, sort_keys=True, separators=(",", ":")))

    def test_tuple_prints_like_a_list(self):
        self.assertEqual(to_json({"a": (1, (2, 3)), "b": ()}), '{"a":[1,[2,3]],"b":[]}')

    def test_rejects_what_json_cannot_hold(self):
        for value in [float("inf"), [float("nan")], {1: 2}]:
            with self.assertRaises(ValueError):
                to_json(value)


class Scale(unittest.TestCase):
    def test_depth_1000_mappings(self):
        # This text is longer than the 100,000 character limit on purpose, because
        # one deeper line per level needs about 500,000 characters of indentation.
        text = "\n".join(" " * i + "k:" for i in range(1000)) + " 1"
        self.assertEqual(yaml_to_json(text), '{"k":' * 1000 + "1" + "}" * 1000)

    def test_depth_1000_inside_the_size_limit(self):
        self.assertEqual(yaml_to_json("- " * 1000 + "1"), "[" * 1000 + "1" + "]" * 1000)

    def test_depth_far_beyond_the_limit(self):
        self.assertEqual(yaml_to_json("- " * 40000 + "1"), "[" * 40000 + "1" + "]" * 40000)

    def test_10000_lines(self):
        text = "\n".join(f"k{i:05d}: {i}" for i in reversed(range(10000)))
        expected = "{" + ",".join(f'"k{i:05d}":{i}' for i in range(10000)) + "}"
        self.assertEqual(yaml_to_json(text), expected)


class Randomized(unittest.TestCase):
    def test_against_built_tree_and_brute_force(self):
        rng = random.Random(48)
        for _ in range(2500):
            build = build_map if rng.random() < 0.5 else build_list
            value, form = build(rng, rng.randint(1, 4))
            text = "\n".join(render(rng, form, rng.choice([0, 0, 2])))
            expected = json.dumps(value, sort_keys=True, separators=(",", ":"))
            self.assertEqual(yaml_to_json(text), expected, text)
            brute = json.dumps(brute_parse(text), sort_keys=True, separators=(",", ":"))
            self.assertEqual(brute, expected, text)


if __name__ == "__main__":
    unittest.main()

"""Tests for j022. They import only from the module `solution`."""
import itertools
import random
import unittest

from solution import (
    MAX_DEPTH,
    YamlError,
    construct_scalar,
    dump_flow,
    load,
    read_flow,
    read_plain,
    resolve_tag,
)


def typed(value):
    """Pair each scalar with its type, because True == 1 == 1.0 in Python."""
    if isinstance(value, list):
        return [typed(item) for item in value]
    if isinstance(value, dict):
        return {key: typed(item) for key, item in value.items()}
    return type(value).__name__, value


class Case(unittest.TestCase):
    def same(self, actual, expected):
        self.assertEqual(typed(actual), typed(expected))

    def rejects(self, text, *part):
        with self.assertRaises(YamlError) as caught:
            load(text)
        for piece in part:
            self.assertIn(piece, str(caught.exception))


class QuestionExamples(Case):
    def test_example_1_commas_in_a_block_value(self):
        self.same(load("columns: id,amount,currency\nlimit: 3"),
                  {"columns": "id,amount,currency", "limit": 3})

    def test_example_2_switch_words(self):
        self.same(load("flag: on\nsandbox: Off"), {"flag": True, "sandbox": False})
        self.same(load("flag: On"), {"flag": True})

    def test_example_3_yes_is_true(self):
        self.same(load("live: yes\nrefunds: No"), {"live": True, "refunds": False})

    def test_example_4_trailing_comma(self):
        self.same(load("currencies: [usd, eur, ]"), {"currencies": ["usd", "eur"]})

    def test_example_5_quotes_inside_a_row(self):
        self.same(load('row: 7,"Smith, Jo",usd'), {"row": '7,"Smith, Jo",usd'})

    def test_example_6_already_works(self):
        text = "accounts:\n  - id: 7\n    name: 'yes'\n  - id: 8\n    name: ~\n"
        self.same(load(text), {"accounts": [{"id": 7, "name": "yes"},
                                            {"id": 8, "name": None}]})

    def test_example_7_version_changes_no(self):
        self.same(load("country: no"), {"country": False})
        self.same(load("country: no", version="1.2"), {"country": "no"})

    def test_example_8_writer(self):
        value = {"country": "no", "row": "a,b", "n": 5}
        self.assertEqual(dump_flow(value), '{country: "no", row: "a,b", n: 5}')


class ReadPlain(unittest.TestCase):
    def test_context_decides_which_characters_end_a_scalar(self):
        self.assertEqual(read_plain("a,b,c", 0, False), "a,b,c")
        self.assertEqual(read_plain("a,b,c", 0, True), "a")
        self.assertEqual(read_plain("a[0]{x}", 0, False), "a[0]{x}")
        for char in ",[]{}":
            self.assertEqual(read_plain(f"a{char}b", 0, True), "a")

    def test_colon_needs_a_following_blank_or_end(self):
        self.assertEqual(read_plain("http://h:80", 0, False), "http://h:80")
        self.assertEqual(read_plain("a: b", 0, False), "a")
        self.assertEqual(read_plain("a:", 0, False), "a")
        self.assertEqual(read_plain("a:\tb", 0, False), "a")
        self.assertEqual(read_plain("a:, b", 0, True), "a")
        self.assertEqual(read_plain("a:, b", 0, False), "a:, b")

    def test_hash_needs_a_preceding_blank(self):
        self.assertEqual(read_plain("a#b", 0, False), "a#b")
        self.assertEqual(read_plain("a  # b", 0, False), "a")

    def test_start_in_the_middle_and_trailing_blanks(self):
        self.assertEqual(read_plain("k: two words \t", 3, False), "two words")

    def test_first_character(self):
        for text in ("-1", "-a", ":a", "?a"):
            self.assertEqual(read_plain(text, 0, False), text)
        for text in ("", " a", "- a", "-", ": a", "?", "&a", "*a", "!a", "|", ">", "@a",
                     "`a", "%a", "#a", ",a", "[a", "]", "{a", "}", "'a'", '"a"'):
            with self.subTest(text=text), self.assertRaises(YamlError):
                read_plain(text, 0, False)
        with self.assertRaises(YamlError):
            read_plain("-,", 0, True)

    def test_start_is_checked(self):
        for start in (-1, 4):
            for read in (lambda: read_plain("abc", start, False),
                         lambda: read_flow("abc", start)):
                with self.assertRaises(ValueError) as caught:
                    read()
                self.assertNotIsInstance(caught.exception, YamlError)
        with self.assertRaises(YamlError):
            read_plain("abc", 3, False)
        with self.assertRaises(YamlError):
            read_flow("abc", 3)


TRUE_WORDS = {"yes", "Yes", "YES", "true", "True", "TRUE", "on", "On", "ON"}
FALSE_WORDS = {"no", "No", "NO", "false", "False", "FALSE", "off", "Off", "OFF"}


class Scalars(Case):
    def test_every_boolean_word(self):
        for word in TRUE_WORDS | FALSE_WORDS:
            with self.subTest(word=word):
                self.assertEqual(resolve_tag(word), "bool")
                self.assertIs(construct_scalar(word, "bool"), word in TRUE_WORDS)
                core = word.lower() in ("true", "false")
                self.assertEqual(resolve_tag(word, "1.2"), "bool" if core else "str")

    def test_near_booleans_are_text(self):
        for word in ("y", "n", "yEs", "tRUE", "yess", "o", "oN", "of", "onn", "offs", "t"):
            self.assertEqual(resolve_tag(word), "str", word)

    def test_null_words(self):
        for word in ("", "~", "null", "Null", "NULL"):
            for version in ("1.1", "1.2"):
                self.assertEqual(resolve_tag(word, version), "null")
        self.assertEqual(resolve_tag("nULL"), "str")
        self.assertEqual(resolve_tag("~~"), "str")

    def test_numbers_1_1(self):
        for text, value in {
            "0": 0, "-5": -5, "+5": 5, "010": 8, "-017": -15, "0x1F": 31, "-0b101": -5,
            "1_000": 1000, "1.5": 1.5, "-.5": -0.5, "1.": 1.0, "1e3": 1000.0,
            "1_0.2_5": 10.25, "089": "089", "0o10": "0o10", "1:30": "1:30",
            ".": ".", "1.2.3": "1.2.3", "0x": "0x", "_1": "_1", "\u0661": "\u0661",
        }.items():
            with self.subTest(text=text):
                self.same(load("v: " + text), {"v": value})

    def test_numbers_1_2(self):
        for text, value in {"010": 10, "0o10": 8, "0x1f": 31, "1_000": "1_000",
                            "0b1": "0b1", "089": 89, "1e3": 1000.0, "-.5": -0.5}.items():
            with self.subTest(text=text):
                self.same(load("v: " + text, "1.2"), {"v": value})

    def test_construct_rejects_a_wrong_tag(self):
        for text, tag in (("maybe", "bool"), ("1.5", "int"), ("5", "float"), ("x", "null")):
            with self.assertRaises(YamlError):
                construct_scalar(text, tag)
        with self.assertRaises(YamlError):
            construct_scalar("yes", "bool", "1.2")
        self.assertEqual(construct_scalar("yes", "str"), "yes")
        with self.assertRaises(ValueError):
            construct_scalar("a", "date")

    def test_quotes_inside_plain_text_are_kept(self):
        for text in ('7,"Ann",usd', 'a,""', "a,'b'", '5"', 'say "hi"', "it's", 'x,"y, z"'):
            with self.subTest(text=text):
                self.assertEqual(construct_scalar(text, "str"), text)
                self.same(load("v: " + text), {"v": text})
                self.same(load("- " + text), [text])
                self.same(load(dump_flow(text)), text)
        # Quotes around the whole value belong to YAML, so they do go away.
        self.same(load("""v: '7,"Ann",usd'"""), {"v": '7,"Ann",usd'})
        self.same(load('v: "Ann"'), {"v": "Ann"})

    def test_numbers_out_of_range(self):
        self.rejects("v: 1e999", "line 1")
        self.rejects("a: 1\nv: 1" + "0" * 5000, "line 2")

    def test_unknown_version(self):
        for call in (lambda: load("a", "2.0"), lambda: resolve_tag("a", ""),
                     lambda: read_flow("a", 0, "1.0"),
                     lambda: construct_scalar("a", "str", "3")):
            with self.assertRaises(ValueError):
                call()

    def test_resolver_against_every_short_word(self):
        """The oracle checks each word with plain string operations."""
        def digits(text, allowed):
            return bool(text) and all(c in allowed for c in text)

        def oracle(word):
            if word in ("", "~"):
                return "null"
            if word in TRUE_WORDS | FALSE_WORDS:
                return "bool"
            body = word[1:] if word[0] in "+-" else word
            if digits(body, "01238") and (body[0] != "0" or "8" not in body):
                return "int"
            mantissa, mark, power = body.partition("e")
            if mark:
                power = power[1:] if power[:1] in ("+", "-") else power
                if not digits(power, "01238"):
                    return "str"
            whole, dot, part = mantissa.partition(".")
            if not dot:
                return "float" if mark and digits(whole, "01238") else "str"
            if not digits(whole + part, "01238"):
                return "str"
            return "float"

        for size in range(5):
            for letters in itertools.product("018.e-noNf", repeat=size):
                word = "".join(letters)
                self.assertEqual(resolve_tag(word), oracle(word), word)


class Flow(Case):
    def test_end_index_is_just_past_the_node(self):
        self.assertEqual(read_flow("x [a, b] y", 2), (["a", "b"], 8))
        self.assertEqual(read_flow("off, 1", 0), (False, 3))
        self.assertEqual(read_flow("'a, b' ]", 0), ("a, b", 6))

    def test_lists(self):
        for text, value in {
            "[]": [], "[ ]": [], "[a]": ["a"], "[a,]": ["a"], "[a , b ,  ]": ["a", "b"],
            "[[], [1, ], {}]": [[], [1], {}], "['a,b', \"c]\"]": ["a,b", "c]"],
            "[~, null, '']": [None, None, ""], "[on, Off, 'on']": [True, False, "on"],
            "[http://h:80, a#b]": ["http://h:80", "a#b"],
        }.items():
            with self.subTest(text=text):
                self.same(load(text), value)

    def test_mappings(self):
        for text, value in {
            "{}": {}, "{a: 1}": {"a": 1}, "{a: 1, }": {"a": 1}, "{a: , b}": {"a": None, "b": None},
            '{"a":1,\'b\':[2]}': {"a": 1, "b": [2]}, "{a:1}": {"a:1": None},
            "{yes: no}": {"yes": False}, "{a: {b: {}}}": {"a": {"b": {}}},
        }.items():
            with self.subTest(text=text):
                self.same(load(text), value)

    def test_malformed(self):
        for text in ("[a", "[a,", "[", "{", "{a: 1", "{a: ", "[a}", "{a: 1]", "[,]", "[a,,b]",
                     "[,a]", "{,}", "{a: 1,, b: 2}", "{a: 1, a: 2}", "[a: 1]", "[a] b",
                     "[a]# b", "['a' b]", "['a", '["\\q"]', "{[a]: 1}", "[a # b]"):
            with self.subTest(text=text):
                self.rejects(text, "line 1")

    def test_quotes(self):
        self.same(load(r'''["a\"b\\\/\n\t\r\0", "\x41\u00e9\U0001F600", 'it''s', 'a\n']'''),
                  ['a"b\\/\n\t\r\0', "A\u00e9\U0001F600", "it's", "a\\n"])
        self.same(load(r'"\ud7ff\ue000\U0010FFFF"'), "\ud7ff\ue000\U0010FFFF")
        for text in (r'"\x4"', r'"\ud800"', r'"\udfff"', r'"\U00110000"', '"a\\', "'a''", r'"\u00g0"'):
            with self.subTest(text=text):
                self.rejects(text)


class Block(Case):
    def test_empty_documents_and_root_values(self):
        for text in ("", "\n \n", "# only a note", "~"):
            self.assertIsNone(load(text))
        self.same(load("hello, world"), "hello, world")
        self.same(load("a,b: c,d"), {"a,b": "c,d"})
        self.rejects("one\ntwo", "line 2")
        self.rejects("~\na: 1", "line 2")

    def test_lists_and_nesting(self):
        text = ("a:\n- 1\n- 2\nb:\n  - x: 1\n    y:\n  -\n    - 3\n  - - 4\n    - 5\n  - # note\n"
                "c:\n  far, away\n")
        self.same(load(text), {"a": [1, 2], "b": [{"x": 1, "y": None}, [3], [4, 5], None],
                               "c": "far, away"})

    def test_comments_and_line_ends(self):
        self.same(load("a: 1 # x\r\n# y\r\n\r\nb: # z\r\n  c: 'p # q' # r\r\nd: e#f\r\n"),
                  {"a": 1, "b": {"c": "p # q"}, "d": "e#f"})

    def test_byte_order_mark(self):
        self.same(load("\ufeffa: yes\nb: \ufeffx"), {"a": True, "b": "\ufeffx"})
        self.same(load("\ufeff"), None)
        self.assertEqual(dump_flow("\ufeffx"), '"\ufeffx"')
        self.same(load(dump_flow("\ufeffx")), "\ufeffx")

    def test_dash_and_key_columns(self):
        self.same(load("- a:\n  - 1\n  b: 2\n-  - 3\n   - on"),
                  [{"a": [1], "b": 2}, [3, True]])
        self.same(load("a:\n-\n-\nb: 1"), {"a": [None, None], "b": 1})
        self.same(load("a:\n- b:\n  - 1\n- c\nd: 2"), {"a": [{"b": [1]}, "c"], "d": 2})
        for text, line in (("- a: 1\n b: 2", 2), ("a:\n  - 1\n - 2", 3), ("a: [1]\n  - x", 2)):
            with self.subTest(text=text):
                self.rejects(text, f"line {line}:")

    def test_row_that_begins_with_a_quote(self):
        # The quote opens a quoted scalar, so the rest of the row is an error and is not lost.
        self.rejects('row: "Smith, Jo",7,usd', "line 1:", "','")
        self.same(load("row: '\"Smith, Jo\",7,usd'"), {"row": '"Smith, Jo",7,usd'})
        self.same(load('- "a"\n- 7,"b"'), ["a", '7,"b"'])

    def test_every_repair_at_once(self):
        text = 'header: id,name,note\nrows:\n- {live: [On, off, ], note: x"y", }\n- 3,"a, b",\n'
        self.same(load(text), {"header": "id,name,note",
                               "rows": [{"live": [True, False], "note": 'x"y"'}, '3,"a, b",']})

    def test_keys_are_text(self):
        self.same(load("on: 1\n007: 2\n'a: b': 3\n\"c\" : 4"),
                  {"on": 1, "007": 2, "a: b": 3, "c": 4})

    def test_malformed(self):
        for text, line in (("a: 1\n  b: 2", 2), ("a:\n    b: 1\n  c: 2", 3), ("a: 1\n- 2", 2),
                           ("- 1\na: 2", 2), ("a: 1\n\n# n\na: 2", 4), ("a:\n\tb: 1", 2),
                           ("a: b: c", 1), ("a: 'b' c", 1), ("a: 'b'# c", 1), ("---\na: 1", 1),
                           ("...", 1), ("a: - 1", 1), ("a: &x 1", 1), ("a: |\n  b", 1),
                           (": 1", 1), ("a:\nb c", 2)):
            with self.subTest(text=text):
                self.rejects(text, f"line {line}:")

    def test_depth_limit(self):
        n = MAX_DEPTH
        self.assertEqual(MAX_DEPTH, 50)
        for opener, closer in (("[", "]"), ("{a: ", "}")):
            load(opener * n + closer * n)
            self.rejects(opener * (n + 1) + closer * (n + 1), "line 1")
        self.rejects("[" * 100_000)
        load("- " * n + "1")
        self.rejects("- " * (n + 1) + "1")
        load("- " * (n - 1) + "[1]")
        self.rejects("- " * n + "[1]")

        def blocks(depth):
            return "\n".join(" " * i + "k:" for i in range(depth))
        load(blocks(n))
        self.rejects(blocks(n + 1), f"line {n + 1}")
        load("\n".join(["- [1]"] * 200))      # siblings do not add depth


class Writer(Case):
    def test_text_is_quoted_only_when_needed(self):
        for text in ("a", "two words", "a#b", "h:80", "-a", "\u00e9"):
            self.assertEqual(dump_flow(text), text)
        for text in ("", "yes", "Off", "null", "~", "12", "0o7", "1_0", "1.5", "a,b", "a: b",
                     "a:", " a", "a ", "- a", "-", "[", "a #b", "---", "'", "a}"):
            self.assertEqual(dump_flow(text), f'"{text}"')
        self.assertEqual(dump_flow('"\\\n'), '"\\"\\\\\\x0a"')

    def test_other_values(self):
        self.assertEqual(dump_flow([None, True, False, 1, -2.5, [], {}]),
                         "[null, true, false, 1, -2.5, [], {}]")
        deep = []
        for _ in range(MAX_DEPTH - 1):
            deep = [deep]
        self.same(load(dump_flow(deep)), deep)
        loop = []
        loop.append(loop)
        for bad in ([deep], loop, float("inf"), float("nan"), (1,), {1: 2}, {"a": {3}}):
            with self.assertRaises(ValueError):
                dump_flow(bad)


WORDS = ["", "a", "a,b", "a, b", "yes", "No", "on", "OFF", "true", "null", "~", "12", "010",
         "0x1f", "1e3", "1.5", ".5", "it's", '"', "\\", "a: b", "a:b", "a:", "#", "a #b", "a#b",
         "[x]", "{", "- a", "-", "---", "\n", "\t", "\x85", "\u2028", "\u00e9", "\U0001F600", " a "]
PLAIN = {"a,b": "a,b", '7,"x, y",z': '7,"x, y",z', '5"': '5"', "x y": "x y", "a:b": "a:b", "a#b": "a#b", "z[0]": "z[0]",
         "on": True, "Off": False, "yes": True, "NO": False, "TRUE": True, "false": False,
         "~": None, "010": 8, "-7": -7, "2.5": 2.5}


class RandomTrees(Case):
    def tree(self, rng, depth, leaf):
        kind = rng.random()
        if depth == 0 or kind < 0.4:
            return leaf(rng)
        size = rng.randrange(4)
        if kind < 0.7:
            return [self.tree(rng, depth - 1, leaf) for _ in range(size)]
        return {key: self.tree(rng, depth - 1, leaf) for key in rng.sample(WORDS, size)}

    def test_writer_round_trip(self):
        def leaf(rng):
            return rng.choice([None, True, False, rng.randint(-99, 99), rng.uniform(-1e20, 1e20),
                               rng.uniform(-1, 1) * 1e-9, 1e16] + rng.sample(WORDS, 6))

        rng = random.Random(22)
        for _ in range(1500):
            value = self.tree(rng, 4, leaf)
            line = dump_flow(value)
            self.assertNotIn("\n", line)
            for version in ("1.1", "1.2"):
                self.same(load(line, version), value)

    def test_reader_against_a_generator(self):
        """Generate text and its value together, so no second parser is needed."""
        rng = random.Random(23)

        def quoted(text):
            return "'" + text.replace("'", "''") + "'"

        def gap():
            return rng.choice(["", " ", "  "])

        def scalar(in_flow):
            text, value = rng.choice(list(PLAIN.items()))
            if rng.random() < 0.3 or (in_flow and set(text) & set(",[]{}")):
                return quoted(text), text
            return text, value

        def flow(depth):
            if depth == 0 or rng.random() < 0.4:
                return scalar(True)
            nodes = [flow(depth - 1) for _ in range(rng.randrange(4))]
            tail = gap() + "," if nodes and rng.random() < 0.4 else ""
            if rng.random() < 0.5:
                body = (gap() + "," + gap()).join(text for text, _ in nodes)
                return f"[{gap()}{body}{tail}{gap()}]", [value for _, value in nodes]
            body = (gap() + "," + gap()).join(f"k{i}: {t}" for i, (t, _) in enumerate(nodes))
            return (f"{{{gap()}{body}{tail}{gap()}}}",
                    {f"k{i}": value for i, (_, value) in enumerate(nodes)})

        def note():
            return rng.choice(["", "", " # a, [b]: c"])

        def block(depth, indent):
            """Return the lines of one block collection and its value."""
            is_list = rng.random() < 0.5
            lines, value = [], [] if is_list else {}
            for i in range(rng.randint(1, 3)):
                if rng.random() < 0.2:
                    lines.append(rng.choice(["", "# note", "        # yes: ["]))
                key = rng.choice([f"k{i}", f"a,b{i}", f"on {i}"])
                head = " " * indent + ("-" if is_list else key + ":")
                if depth and rng.random() < 0.5:
                    below, child = block(depth - 1, indent + rng.randint(1, 3))
                    lines += [head + note()] + below
                elif rng.random() < 0.1:
                    lines.append(head + note())
                    child = None
                else:
                    text, child = flow(2) if rng.random() < 0.5 else scalar(False)
                    lines.append(head + " " + text + note())
                if is_list:
                    value.append(child)
                else:
                    value[key] = child
            return lines, value

        for _ in range(3000):
            lines, value = block(3, rng.randrange(3))
            text = "\n".join(lines)
            try:
                result = load(text)
            except YamlError as error:
                self.fail(f"{error}\n{text}")
            self.assertEqual(typed(result), typed(value), text)


if __name__ == "__main__":
    unittest.main()

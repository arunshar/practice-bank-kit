"""Tests for j026. Example 1 uses the source's document. Every other case is this bank's own.

The classes are grouped by layer. Run one test the way the real round suggests:
    practicebank test j026 --target solution.ReaderTest.test_unicode_escape -v
"""
import json
import math
import random
import unittest
from dataclasses import dataclass, field
from typing import Annotated, Any, Optional

from solution import (
    MAX_DEPTH, JsonAdapter, JsonDataError, JsonEncodingError, JsonReader, JsonWriter, Moshi, Token,
)


@dataclass
class User:
    name: str
    age: int


@dataclass
class Payment:
    id: str
    amount_cents: int = field(metadata={"json": "amountCents"})
    note: Optional[str] = None
    tags: list[str] = field(default_factory=list)


@dataclass
class Node:
    value: int
    next: Optional["Node"] = None


@dataclass
class Tree:
    label: str
    children: list["Tree"] = field(default_factory=list)


@dataclass
class Color:
    rgb: Annotated[int, "hex"]
    alpha: int


@dataclass
class ReversedColor:
    alpha: int
    rgb: Annotated[int, "hex"]


@dataclass
class MaybeColor:
    rgb: Annotated[Optional[int], "hex"]
    other: Optional[Annotated[int, "hex"]]


@dataclass
class Clash:
    first: int = field(metadata={"json": "x"})
    x: int = 0


@dataclass
class Bad:
    good: Optional["Good"]
    broken: set


@dataclass
class Good:
    bad: Optional[Bad] = None


@dataclass
class Counted:
    value: int
    doubled: int = field(init=False, default=0)

    def __post_init__(self):
        self.doubled = 2 * self.value


@dataclass
class Everything:
    text: str
    count: int = field(metadata={"json": "the-count"})
    ratio: float
    flag: bool
    maybe: Optional[int]
    rows: list[list[int]]
    table: dict[str, Optional[str]]
    user: Optional[User]


def hex_factory(type_, qualifiers, moshi):
    """Handles an int that carries the qualifier "hex", and nothing else."""
    if type_ is int and qualifiers == frozenset({"hex"}):
        return HexAdapter()
    return None


class HexAdapter(JsonAdapter):
    def read(self, reader):
        return int(reader.next_string().removeprefix("#"), 16)

    def write(self, writer, value):
        writer.string(f"#{value:06x}")


class UpperAdapter(JsonAdapter):
    def __init__(self, inner):
        self.inner = inner

    def read(self, reader):
        return self.inner.read(reader).upper()

    def write(self, writer, value):
        self.inner.write(writer, value.lower())


def upper_factory(type_, qualifiers, moshi):
    """Wraps the adapter that would have handled str without this factory."""
    if type_ is str and not qualifiers:
        return UpperAdapter(moshi.next_adapter(upper_factory, type_, qualifiers))
    return None


def read_tokens(text):
    """List the tokens of a document through the streaming interface."""
    reader, tokens = JsonReader(text), []
    actions = {
        Token.BEGIN_ARRAY: reader.begin_array, Token.END_ARRAY: reader.end_array,
        Token.BEGIN_OBJECT: reader.begin_object, Token.END_OBJECT: reader.end_object,
        Token.NAME: reader.next_name, Token.STRING: reader.next_string,
        Token.NUMBER: reader.next_float, Token.BOOLEAN: reader.next_boolean,
        Token.NULL: reader.next_null,
    }
    while reader.peek() is not Token.END_DOCUMENT:
        token = reader.peek()
        value = actions[token]()
        tokens.append(token.value if value is None else value)
    return tokens


class ExampleTest(unittest.TestCase):
    def test_example_1_user_round_trip(self):
        adapter = Moshi().adapter(User)
        user = adapter.from_json('{"name":"John","age":30}')
        self.assertEqual(user, User("John", 30))
        self.assertEqual(adapter.to_json(user), '{"name":"John","age":30}')

    def test_example_2_unicode_escape(self):
        self.assertEqual(Moshi().adapter(str).from_json('"\\u0041bc"'), "Abc")

    def test_example_3_path_after_null(self):
        with self.assertRaises(JsonDataError) as caught:
            Moshi().adapter(list[Optional[int]]).from_json('[1, null, "x"]')
        self.assertEqual(caught.exception.path, "$[2]")

    def test_example_4_unknown_nested_member(self):
        text = '{"name":"Ada","extra":{"a":[1,{"b":2}],"c":3},"age":36}'
        self.assertEqual(Moshi().adapter(User).from_json(text), User("Ada", 36))

    def test_example_5_renamed_member(self):
        adapter = Moshi().adapter(Payment)
        payment = adapter.from_json('{"id":"p1","amountCents":500}')
        self.assertEqual(payment, Payment("p1", 500, None, []))
        self.assertEqual(adapter.to_json(payment), '{"id":"p1","amountCents":500,"tags":[]}')

    def test_example_6_qualified_and_plain_int(self):
        adapter = Moshi([hex_factory]).adapter(Color)
        color = adapter.from_json('{"rgb":"#00ff00","alpha":7}')
        self.assertEqual(color, Color(65280, 7))
        self.assertEqual(adapter.to_json(color), '{"rgb":"#00ff00","alpha":7}')

    def test_example_7_delegating_factory(self):
        adapter = Moshi([upper_factory]).adapter(User)
        self.assertEqual(adapter.from_json('{"name":"John","age":30}'), User("JOHN", 30))
        self.assertEqual(adapter.to_json(User("JOHN", 30)), '{"name":"john","age":30}')

    def test_example_8_missing_member(self):
        with self.assertRaises(JsonDataError) as caught:
            Moshi().adapter(list[User]).from_json('[{"name":"A","age":1},{"name":"B"}]')
        self.assertEqual(caught.exception.path, "$[1]")
        self.assertIn("age", str(caught.exception))


class ReaderTest(unittest.TestCase):
    def test_token_stream(self):
        self.assertEqual(
            read_tokens(' { "a" : [ 1 , true , null ] , "b" : { } , "c" : "x" } '),
            ["BEGIN_OBJECT", "a", "BEGIN_ARRAY", 1.0, True, "NULL", "END_ARRAY",
             "b", "BEGIN_OBJECT", "END_OBJECT", "c", "x", "END_OBJECT"])

    def test_peek_does_not_consume(self):
        reader = JsonReader("[1]")
        self.assertEqual([reader.peek(), reader.peek()], [Token.BEGIN_ARRAY] * 2)
        reader.begin_array()
        self.assertTrue(reader.has_next())
        self.assertTrue(reader.has_next())
        self.assertEqual(reader.next_int(), 1)
        self.assertFalse(reader.has_next())
        reader.end_array()
        self.assertFalse(reader.has_next())
        self.assertIs(reader.peek(), Token.END_DOCUMENT)

    def test_unicode_escape(self):
        for text, expected in (
            ('"\\u0041"', "A"), ('"x\\u00e9y"', "x\u00e9y"), ('"\\u004a\\u004B"', "JK"),
            ('"\\ud83d\\ude00!"', "\U0001f600!"), ('"\\ud83d"', "\ud83d"),
            ('"\\ud83dx"', "\ud83dx"), ('"\\ud83d\\u0041"', "\ud83dA"),
            ('"\\ude00\\ud83d"', "\ude00\ud83d"),
            ('"\\ud800\\udc00"', "\U00010000"), ('"\\udbff\\udfff"', "\U0010ffff"),
            ('"\\udc00\\udc00"', "\udc00\udc00"), ('"\\ud83d\\ud83d"', "\ud83d\ud83d"),
        ):
            with self.subTest(text=text):
                self.assertEqual(JsonReader(text).next_string(), expected)

    def test_simple_escapes(self):
        self.assertEqual(JsonReader('" ~\x7f"').next_string(), " ~\x7f")
        self.assertEqual(JsonReader(r'"\"\\\/\b\f\n\r\t"').next_string(), '"\\/\b\f\n\r\t')

    def test_bad_syntax(self):
        for text in (
            "", " ", "[", "[1", "[1,]", "[,1]", "[1 2]", "{", '{"a"}', '{"a":}', '{"a":1,}',
            '{a:1}', '{"a" 1}', '{"a":1 "b":2}', "]", "}", "[}", "01", "-", "+1", "1.", ".5",
            "1e", "tru", "True", "NaN", "Infinity", "nullx", "'a'", '"a', '"a\\', '"\\x41"',
            '"\\u00g0"', '"\\u12"', '"\\u\u0661\u0661\u0661\u0661"', '"a\nb"', '"\x1f"', "\u0661\u0662", "1\u00a0",
            "1 2", "[] []", "{} x", "[1]]",
        ):
            with self.subTest(text=text), self.assertRaises(JsonEncodingError):
                reader = JsonReader(text)
                reader.skip_value()
                reader.peek()

    def test_path_follows_every_kind_of_value(self):
        reader = JsonReader('{"a":[null,true,2,"s",[],{},9],"b":{"c":1}}')
        self.assertEqual(reader.path, "$")
        reader.begin_object()
        reader.next_name()
        self.assertEqual(reader.path, "$.a")
        reader.begin_array()
        steps = (reader.next_null, reader.next_boolean, reader.next_int, reader.next_string,
                 lambda: (reader.begin_array(), reader.end_array()),
                 lambda: (reader.begin_object(), reader.end_object()), reader.skip_value)
        for index, step in enumerate(steps):
            self.assertEqual(reader.path, f"$.a[{index}]")
            step()
        self.assertEqual(reader.path, "$.a[7]")
        reader.end_array()
        reader.next_name()
        reader.begin_object()
        reader.next_name()
        self.assertEqual(reader.path, "$.b.c")
        reader.next_int()
        self.assertFalse(reader.has_next())
        self.assertEqual(reader.path, "$.b")

    def test_skip_value_takes_exactly_one_value(self):
        for value in ("1", '"s"', "null", "false", "[]", "{}", "[[]]", "[[],[]]", "[[[1],2],3]",
                      '{"a":{"b":{}},"c":1}', '[{"a":[]},{"b":[[]]}]'):
            with self.subTest(value=value):
                reader = JsonReader(f'[{value},"next"]')
                reader.begin_array()
                reader.skip_value()
                self.assertEqual(reader.path, "$[1]")
                self.assertEqual(reader.next_string(), "next")
                reader.end_array()

    def test_skip_value_needs_a_value(self):
        reader = JsonReader('[{"a":1}]')
        reader.begin_array()
        reader.begin_object()
        with self.assertRaises(JsonDataError):
            reader.skip_value()  # a name is not a value
        reader.next_name()
        reader.next_int()
        with self.assertRaises(JsonDataError):
            reader.skip_value()
        reader.end_object()
        with self.assertRaises(JsonDataError):
            reader.skip_value()
        reader.end_array()
        with self.assertRaises(JsonDataError):
            reader.skip_value()

    def test_wrong_token_is_not_consumed(self):
        reader = JsonReader('["7"]')
        with self.assertRaises(JsonDataError):
            reader.begin_object()
        reader.begin_array()
        with self.assertRaises(JsonDataError):
            reader.next_int()
        self.assertEqual(reader.next_string(), "7")

    def test_whole_numbers(self):
        for text, expected in (("0", 0), ("-0", 0), ("30.0", 30), ("3e1", 30), ("120e-1", 12),
                               ("9223372036854775807", 2**63 - 1),
                               ("-9223372036854775808", -(2**63))):
            with self.subTest(text=text):
                value = JsonReader(text).next_int()
                self.assertEqual(value, expected)
                self.assertIs(type(value), int)
        for text in ("1.5", "1e-1", "9223372036854775808", "-9223372036854775809", "1e999999999",
                     "1e99999999999999999999", "9" * 5000, "9223372036854775806.5"):
            with self.subTest(text=text[:30]), self.assertRaises(JsonDataError):
                JsonReader(text).next_int()

    def test_zero_with_a_huge_exponent(self):
        for text in ("0e999999999", "-0e500000000", "0e-999999999"):
            self.assertEqual(JsonReader(text).next_int(), 0)
        with self.assertRaises(JsonDataError):
            JsonReader("0e99999999999999999999").next_int()

    def test_floats(self):
        self.assertEqual(JsonReader("1").next_float(), 1.0)
        self.assertEqual(JsonReader("-2.5E+1").next_float(), -25.0)
        with self.assertRaises(JsonEncodingError):
            JsonReader("1e999").next_float()

    def test_depth_limit(self):
        def deep(count):
            reader = JsonReader("[" * count + "]" * count)
            reader.skip_value()
            return reader.peek()

        self.assertEqual(MAX_DEPTH, 255)
        self.assertIs(deep(255), Token.END_DOCUMENT)
        with self.assertRaises(JsonDataError):
            deep(256)

    def test_input_must_be_text(self):
        with self.assertRaises(TypeError):
            JsonReader(b"[]")


class WriterTest(unittest.TestCase):
    def test_strings_are_escaped(self):
        text = '"\\/\b\f\n\r\t\x00\x1f\u2028\u2029\u00e9\U0001f600\ud800'
        written = Moshi().adapter(str).to_json(text)
        self.assertEqual(written, '"\\"\\\\/\\b\\f\\n\\r\\t\\u0000\\u001f\\u2028\\u2029'
                                  '\u00e9\U0001f600\\ud800"')
        self.assertEqual(json.loads(written), text)

    def test_nulls_in_objects_and_lists(self):
        moshi = Moshi()
        adapter = moshi.adapter(dict[str, Optional[int]])
        value = {"a": None, "b": 1, "c": None}
        self.assertEqual(adapter.to_json(value), '{"b":1}')
        self.assertEqual(adapter.to_json(value, serialize_nulls=True), '{"a":null,"b":1,"c":null}')
        self.assertEqual(moshi.adapter(list[Optional[int]]).to_json([None, 1]), "[null,1]")
        self.assertEqual(moshi.adapter(Optional[int]).to_json(None), "null")

    def test_numbers(self):
        moshi = Moshi()
        self.assertEqual(moshi.adapter(float).to_json(3), "3.0")
        self.assertEqual(moshi.adapter(int).to_json(2**63 - 1), "9223372036854775807")
        self.assertEqual(moshi.adapter(int).to_json(-(2**63)), "-9223372036854775808")
        for type_, value in ((float, math.nan), (float, math.inf), (float, 10**400),
                             (int, 2**63), (int, -(2**63) - 1)):
            with self.subTest(value=str(value)[:20]), self.assertRaises(JsonDataError):
                moshi.adapter(type_).to_json(value)

    def test_wrong_calls(self):
        writer = JsonWriter()
        with self.assertRaises(RuntimeError):
            writer.result()
        with self.assertRaises(RuntimeError):
            writer.name("a")
        writer.begin_object()
        with self.assertRaises(RuntimeError):
            writer.string("value without a name")
        with self.assertRaises(RuntimeError):
            writer.end_array()
        writer.name("a")
        with self.assertRaises(RuntimeError):
            writer.name("b")
        with self.assertRaises(RuntimeError):
            writer.end_object()
        writer.boolean(True)
        with self.assertRaises(RuntimeError):
            writer.result()
        writer.end_object()
        self.assertEqual(writer.result(), '{"a":true}')
        with self.assertRaises(RuntimeError):
            writer.number(1)
        for value in (True, False):
            with self.subTest(value=value), self.assertRaises(JsonDataError):
                JsonWriter().number(value)


class AdapterTest(unittest.TestCase):
    def test_wrong_types_when_reading(self):
        moshi = Moshi()
        for type_, text in ((int, '"1"'), (int, "true"), (int, "null"), (str, "1"), (str, "null"),
                            (bool, "0"), (float, '"1"'), (list[int], "{}"), (dict[str, int], "[]"),
                            (User, "[]"), (User, "null")):
            with self.subTest(type_=type_, text=text), self.assertRaises(JsonDataError) as caught:
                moshi.adapter(type_).from_json(text)
            self.assertEqual(caught.exception.path, "$")

    def test_wrong_types_when_writing(self):
        moshi = Moshi()
        for type_, value in ((int, "1"), (int, True), (int, 1.0), (int, None), (str, 1),
                             (bool, 1), (float, "1"), (float, True), (list[int], (1,)),
                             (dict[str, int], {1: 1}), (User, "John"), (User, User("A", None))):
            with self.subTest(type_=type_, value=value), self.assertRaises(JsonDataError) as caught:
                moshi.adapter(type_).to_json(value)
            self.assertIsNone(caught.exception.path)

    def test_error_for_a_value_that_cannot_be_printed(self):
        # Python refuses to turn an int of more than 4300 digits into text.
        moshi = Moshi()
        for type_, value in ((str, 10**5000), (bool, 10**5000), (dict[str, int], {10**5000: 1})):
            with self.subTest(type_=type_), self.assertRaises(JsonDataError):
                moshi.adapter(type_).to_json(value)

    def test_null_for_a_required_int(self):
        with self.assertRaises(JsonDataError) as caught:
            Moshi().adapter(User).from_json('{"name":"John","age":null}')
        self.assertEqual(caught.exception.path, "$.age")

    def test_optional_without_default_is_still_required(self):
        with self.assertRaises(JsonDataError):
            Moshi([hex_factory]).adapter(MaybeColor).from_json('{"rgb":null}')

    def test_text_after_the_document(self):
        with self.assertRaises(JsonEncodingError):
            Moshi().adapter(int).from_json("1 2")

    def test_repeated_names(self):
        moshi = Moshi()
        self.assertEqual(moshi.adapter(User).from_json('{"age":1,"name":"A","age":2}'), User("A", 2))
        with self.assertRaises(JsonDataError) as caught:
            moshi.adapter(dict[str, int]).from_json('{"a":1,"a":2}')
        self.assertEqual(caught.exception.path, "$.a")

    def test_python_name_is_unknown_when_a_field_is_renamed(self):
        adapter = Moshi().adapter(Payment)
        with self.assertRaises(JsonDataError) as caught:
            adapter.from_json('{"id":"p1","amount_cents":500}')
        self.assertIn("amountCents", str(caught.exception))

    def test_renamed_member_is_written_with_its_json_name(self):
        written = Moshi().adapter(list[Payment]).to_json([Payment("p", 1, "n", ["t"])])
        self.assertEqual(written, '[{"id":"p","amountCents":1,"note":"n","tags":["t"]}]')

    def test_defaults_are_not_shared(self):
        adapter = Moshi().adapter(Payment)
        first, second = (adapter.from_json('{"id":"p","amountCents":1}') for _ in range(2))
        first.tags.append("x")
        self.assertEqual(second.tags, [])

    def test_field_outside_the_constructor_is_ignored(self):
        adapter = Moshi().adapter(Counted)
        self.assertEqual(adapter.from_json('{"value":4,"doubled":1}').doubled, 8)
        self.assertEqual(adapter.to_json(Counted(4)), '{"value":4}')

    def test_type_that_contains_itself(self):
        moshi = Moshi()
        node = Node(1, Node(2, Node(3)))
        text = '{"value":1,"next":{"value":2,"next":{"value":3}}}'
        self.assertEqual(moshi.adapter(Node).to_json(node), text)
        self.assertEqual(moshi.adapter(Node).from_json(text), node)
        tree = Tree("r", [Tree("a"), Tree("b", [Tree("c")])])
        self.assertEqual(moshi.adapter(Tree).from_json(moshi.adapter(Tree).to_json(tree)), tree)

    def test_depth_limit_for_objects(self):
        adapter = Moshi().adapter(Node)
        node = Node(0)
        for value in range(1, 255):
            node = Node(value, node)
        text = adapter.to_json(node)  # 255 open objects
        self.assertEqual(adapter.to_json(adapter.from_json(text)), text)
        with self.assertRaises(JsonDataError):
            adapter.to_json(Node(255, node))
        with self.assertRaises(JsonDataError):
            adapter.from_json('{"value":0,"next":' * 255 + '{"value":0}' + "}" * 255)
        loop = Node(1)
        loop.next = loop
        with self.assertRaises(JsonDataError):
            adapter.to_json(loop)


class RegistryTest(unittest.TestCase):
    def test_qualified_type_does_not_depend_on_the_request_order(self):
        for first, second in ((Color, ReversedColor), (ReversedColor, Color)):
            with self.subTest(first=first.__name__):
                moshi = Moshi([hex_factory])
                text = '{"rgb":"#0000ff","alpha":16}'
                for cls in (first, second):
                    value = moshi.adapter(cls).from_json(text)
                    self.assertEqual((value.rgb, value.alpha), (255, 16))

    def test_qualifier_as_an_argument(self):
        moshi = Moshi([hex_factory])
        self.assertEqual(moshi.adapter(int).from_json("5"), 5)
        self.assertEqual(moshi.adapter(int, ["hex"]).from_json('"#000005"'), 5)
        self.assertEqual(moshi.adapter(Annotated[int, "hex"]).from_json('"#000005"'), 5)
        self.assertEqual(moshi.adapter(int).to_json(5), "5")

    def test_qualifier_on_an_optional_type(self):
        adapter = Moshi([hex_factory]).adapter(MaybeColor)
        self.assertEqual(adapter.from_json('{"rgb":null,"other":"#000002"}'), MaybeColor(None, 2))
        self.assertEqual(adapter.from_json('{"rgb":"#000001","other":null}'), MaybeColor(1, None))

    def test_unhandled_qualifier(self):
        moshi = Moshi()
        moshi.adapter(int)
        with self.assertRaises(ValueError):
            moshi.adapter(int, ["hex"])
        with self.assertRaises(ValueError):
            moshi.adapter(int, "hex")  # one bare string is a mistake, not three qualifiers

    def test_metadata_that_is_not_text_is_ignored(self):
        self.assertEqual(Moshi().adapter(Annotated[int, 5]).from_json("5"), 5)

    def test_unsupported_types(self):
        moshi = Moshi()
        for type_ in (set, list, dict, dict[int, str], tuple[int, ...], int | str, Any, object):
            with self.subTest(type_=type_), self.assertRaises(ValueError):
                moshi.adapter(type_)

    def test_two_fields_with_one_json_name(self):
        with self.assertRaises(ValueError):
            Moshi().adapter(Clash)

    def test_adapter_is_reused(self):
        moshi = Moshi()
        self.assertIs(moshi.adapter(User), moshi.adapter(User))
        self.assertIsNot(moshi.adapter(User), Moshi().adapter(User))

    def test_failed_lookup_leaves_nothing_behind(self):
        moshi = Moshi()
        for _ in range(2):
            with self.assertRaises(ValueError):
                moshi.adapter(Bad)
            with self.assertRaises(ValueError):
                moshi.adapter(Good)
        self.assertEqual(moshi.adapter(User).from_json('{"name":"A","age":1}'), User("A", 1))

    def test_first_factory_wins(self):
        def constant(result):
            class Constant(JsonAdapter):
                def read(self, reader):
                    reader.skip_value()
                    return result

            return lambda type_, qualifiers, moshi: Constant() if type_ is int else None

        self.assertEqual(Moshi([constant(1), constant(2)]).adapter(int).from_json("9"), 1)

    def test_two_wrappers_are_applied_in_turn(self):
        def wrapper(mark):
            class Mark(JsonAdapter):
                def __init__(self, inner):
                    self.inner = inner

                def read(self, reader):
                    return mark + self.inner.read(reader)

            def factory(type_, qualifiers, moshi):
                if type_ is not str:
                    return None
                return Mark(moshi.next_adapter(factory, type_, qualifiers))

            return factory

        self.assertEqual(Moshi([wrapper("a"), wrapper("b")]).adapter(str).from_json('"x"'), "abx")

    def test_next_adapter_errors(self):
        with self.assertRaises(ValueError):
            Moshi().next_adapter(upper_factory, str)

        def last(type_, qualifiers, moshi):
            return None

        with self.assertRaises(ValueError):
            Moshi([last]).next_adapter(last, set)

    def test_null_safe(self):
        adapter = HexAdapter().null_safe()
        self.assertIsNone(adapter.from_json("null"))
        self.assertEqual(adapter.from_json('"#00000a"'), 10)
        self.assertEqual([adapter.to_json(None), adapter.to_json(10)], ["null", '"#00000a"'])


# ---- randomized checks. The reference is Python's own json module plus the slow code below.

TEXT = 'ab "\\/\n\t\x01\u00e9\u2028\U0001f600{}[],:'


def random_text(rng):
    return "".join(rng.choice(TEXT) for _ in range(rng.randrange(6)))


def random_json(rng, depth):
    """A random value made of the types that json.loads returns."""
    kind = rng.randrange(7 if depth else 5)
    if kind < 5:
        return [None, rng.random() < 0.5, rng.randrange(-99, 99), rng.uniform(-9, 9),
                random_text(rng)][kind]
    if kind == 5:
        return [random_json(rng, depth - 1) for _ in range(rng.randrange(4))]
    return {random_text(rng): random_json(rng, depth - 1) for _ in range(rng.randrange(4))}


def random_dump(rng, value):
    separators = rng.choice([(",", ":"), (" , ", " : "), ("\n,", ":\t")])
    return json.dumps(value, ensure_ascii=rng.random() < 0.5, separators=separators,
                      indent=rng.choice([None, 2]))


def rebuild(reader):
    """Read any document through the streaming interface."""
    token = reader.peek()
    if token is Token.BEGIN_ARRAY:
        values = []
        reader.begin_array()
        while reader.has_next():
            values.append(rebuild(reader))
        reader.end_array()
        return values
    if token is Token.BEGIN_OBJECT:
        members = {}
        reader.begin_object()
        while reader.has_next():
            name = reader.next_name()
            members[name] = rebuild(reader)
        reader.end_object()
        return members
    return {Token.STRING: reader.next_string, Token.NUMBER: reader.next_float,
            Token.BOOLEAN: reader.next_boolean, Token.NULL: reader.next_null}[token]()


class RandomizedTest(unittest.TestCase):
    def test_streaming_reader_agrees_with_json_loads(self):
        rng = random.Random(26)
        for _ in range(1500):
            value = random_json(rng, 3)
            text = random_dump(rng, value)
            self.assertEqual(rebuild(JsonReader(text)), value, text)
            reader = JsonReader(f"[{text},7]")
            reader.begin_array()
            reader.skip_value()
            self.assertEqual((reader.path, reader.next_int()), ("$[1]", 7), text)

    def test_damaged_documents_agree_with_json_loads(self):
        def refuse(name):
            raise ValueError(name)

        rng = random.Random(27)
        outcomes = {True: 0, False: 0}
        for _ in range(6000):
            text = random_dump(rng, random_json(rng, 2))
            place = rng.randrange(len(text) + 1)
            text = text[:place] + rng.choice(["", *'{}[],:"\\0-1.eu tn\n']) + text[place + rng.randrange(2):]
            try:
                json.loads(text, parse_constant=refuse)
                valid = True
            except ValueError:
                valid = False
            outcomes[valid] += 1
            reader = JsonReader(text)
            try:
                reader.skip_value()
                accepted = reader.peek() is Token.END_DOCUMENT
            except (JsonEncodingError, JsonDataError):
                accepted = False
            self.assertEqual(accepted, valid, repr(text))
        self.assertGreater(min(outcomes.values()), 500)

    def test_class_adapter_round_trip(self):
        rng = random.Random(28)
        adapter = Moshi().adapter(Everything)
        for _ in range(600):
            members = {
                "text": random_text(rng), "the-count": rng.randrange(-(2**63), 2**63),
                "ratio": rng.uniform(-1e6, 1e6), "flag": rng.random() < 0.5,
                "maybe": rng.choice([None, 0, 5]),
                "rows": [[rng.randrange(9) for _ in range(rng.randrange(3))]
                         for _ in range(rng.randrange(3))],
                "table": {random_text(rng): rng.choice([None, "v"]) for _ in range(rng.randrange(3))},
                "user": rng.choice([None, {"name": random_text(rng), "age": rng.randrange(9)}]),
            }
            document = list(members.items())
            for number in range(rng.randrange(3)):
                document.append((f"unknown{number}", random_json(rng, 3)))
            rng.shuffle(document)
            value = adapter.from_json(random_dump(rng, dict(document)))
            user = members["user"]
            self.assertEqual(value, Everything(
                members["text"], members["the-count"], members["ratio"], members["flag"],
                members["maybe"], members["rows"], members["table"], user and User(**user)))
            self.assertEqual(json.loads(adapter.to_json(value, serialize_nulls=True)), members)
            kept = {name: member for name, member in members.items() if member is not None}
            kept["table"] = {k: v for k, v in members["table"].items() if v is not None}
            self.assertEqual(json.loads(adapter.to_json(value)), kept)

    def test_error_path_points_at_the_wrong_value(self):
        rng = random.Random(29)
        adapter = Moshi().adapter(list[dict[str, list[Optional[int]]]])
        for _ in range(500):
            value = [{key: [rng.choice([None, 1]) for _ in range(rng.randrange(1, 5))]
                      for key in rng.sample("abcd", rng.randrange(1, 4))}
                     for _ in range(rng.randrange(1, 4))]
            row = rng.randrange(len(value))
            key = rng.choice(list(value[row]))
            place = rng.randrange(len(value[row][key]))
            value[row][key][place] = rng.choice(["x", True, [], {}, 1.5])
            with self.assertRaises(JsonDataError) as caught:
                adapter.from_json(random_dump(rng, value))
            self.assertEqual(caught.exception.path, f"$[{row}].{key}[{place}]")


if __name__ == "__main__":
    unittest.main()

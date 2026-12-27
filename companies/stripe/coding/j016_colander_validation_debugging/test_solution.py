"""Tests for j016. They import only from the module `solution`."""
import random
import unittest

from solution import (All, AnyOf, Integer, Invalid, Length, Mapping, Node, Range, Sequence,
                      String, Tuple, null, required)


def failing(msg):
    """A validator that rejects every value with `msg`."""
    def validator(node, value):
        raise Invalid(node, msg, value)
    return validator


def rejects_field(pos, msg, own_msg=None):
    """A validator for a parent node that rejects the child at `pos`."""
    def validator(node, value):
        exc = Invalid(node, own_msg, value)
        child = node.children[0] if len(node.children) == 1 else node.children[pos]
        exc.add(Invalid(child, msg), pos)
        raise exc
    return validator


class Base(unittest.TestCase):
    def error(self, node, value, method="deserialize"):
        with self.assertRaises(Invalid) as caught:
            getattr(node, method)(value)
        return caught.exception


class ReportedBugs(Base):
    """The three failing tests that the exercise names."""

    def test_report_1_validator_without_message(self):
        node = Node(Integer(), name="age", validator=All(failing(None), Range(max=120)))
        self.assertEqual(self.error(node, "130").asdict(), {"age": "130 is greater than 120"})

    def test_report_2_layered_validators(self):
        inner = All(failing(None), failing("not even"))
        node = Node(Integer(), name="qty", validator=All(inner, Range(min=10)))
        self.assertEqual(self.error(node, "7").asdict(), {"qty": "not even; 7 is less than 10"})

    def test_report_3_empty_list_defaults(self):
        node = Node(Sequence(), Node(String()), default=["card"])
        self.assertEqual(node.serialize([null, null]), ["card"])
        self.assertEqual(node.serialize([]), ["card"])


class Messages(Base):
    def test_empty_messages_leave_no_separator(self):
        node = Node(String(), name="s", validator=All(failing(""), failing("a"), failing(""), failing("b")))
        self.assertEqual(self.error(node, "x").asdict(), {"s": "a; b"})

    def test_field_without_any_message_keeps_its_key(self):
        for msg in (None, "", [], [None, ["", []]]):
            node = Node(Mapping(), Node(String(), name="s", validator=All(failing(msg), failing(None))))
            exc = self.error(node, {"s": "x"})
            self.assertEqual(exc.asdict(), {"s": ""})
            self.assertEqual(exc.asdict(separator=None), {"s": []})

    def test_messages_of_one_error(self):
        node = Node(String())
        self.assertEqual(Invalid(node).messages(), [])
        self.assertEqual(Invalid(node, "a").messages(), ["a"])
        self.assertEqual(Invalid(node, ["a", [None, ("b", [""])], "c"]).messages(), ["a", "b", "c"])
        self.assertEqual(Invalid(node, [0, " "]).messages(), ["0", " "])

    def test_messages_does_not_change_the_error(self):
        msg = ["a", [None, "b"]]
        exc = Invalid(Node(String()), msg)
        exc.asdict()
        self.assertEqual(exc.asdict(), {"": "a; b"})
        self.assertEqual(msg, ["a", [None, "b"]])

    def test_equal_texts_from_two_validators_both_stay(self):
        node = Node(String(), name="s", validator=All(failing("bad"), failing("bad")))
        self.assertEqual(self.error(node, "x").asdict(), {"s": "bad; bad"})

    def test_deeply_nested_messages(self):
        msg = "deep"
        for _ in range(20_000):
            msg = [None, msg]
        exc = Invalid(Node(String(), name="s"), msg)
        self.assertEqual(exc.messages(), ["deep"])
        while isinstance(msg, list):  # take the nesting apart gently
            msg = msg.pop()


class Paths(Base):
    def order(self, validator=None):
        line = Node(Mapping(), Node(String(), name="sku"),
                    Node(Integer(), name="qty", validator=All(failing(None), Range(min=1))))
        return Node(Mapping(), Node(Integer(), name="id"),
                    Node(Sequence(), line, name="lines", validator=validator))

    def test_nested_paths(self):
        value = {"id": "x", "lines": [{"sku": "A", "qty": "0"}, {"qty": "zz"}]}
        self.assertEqual(self.error(self.order(), value).asdict(), {
            "id": "Not a number",
            "lines.0.qty": "0 is less than 1",
            "lines.1.sku": "Required",
            "lines.1.qty": "Not a number",
        })

    def test_parent_message_is_added_to_each_leaf(self):
        node = Node(Mapping(), Node(String(), name="a"), Node(String(), name="b"))
        exc = Invalid(node, "form")
        exc.add(Invalid(node.children[0], "x"), 0)
        exc.add(Invalid(node.children[1], "y"), 1)
        self.assertEqual(exc.asdict(), {"a": "form; x", "b": "form; y"})

    def test_two_validators_reject_the_same_field(self):
        node = Node(Mapping(), Node(String(), name="a"), Node(String(), name="b"),
                    validator=All(rejects_field(0, "x"), rejects_field(0, [None, ["y"]]), rejects_field(1, None)))
        self.assertEqual(self.error(node, {"a": "1", "b": "2"}).asdict(), {"a": "x; y", "b": ""})

    def test_shared_parent_message_appears_once_for_a_field(self):
        node = Node(Mapping(), Node(String(), name="a"), name="form",
                    validator=All(rejects_field(0, "x", "p"), rejects_field(0, "y", "q")))
        self.assertEqual(self.error(node, {"a": "1"}).asdict(), {"form.a": "p; q; x; y"})

    def test_positions_survive_layered_validators(self):
        node = Node(Sequence(), Node(String(), name="item"), name="tags",
                    validator=All(All(rejects_field(1, "dup")), failing("too many")))
        self.assertEqual(self.error(node, ["a", "a"]).asdict(), {"tags.1": "too many; dup"})

    def test_leaves_with_one_key_that_are_not_neighbors(self):
        node = Node(Mapping(), Node(String(), name="a"), Node(String(), name="b"), name="f")
        exc = Invalid(node, ["", "top"])
        for child, msg in ((0, "1"), (1, "2"), (0, None), (0, ("3", [None, "4"]))):
            exc.add(Invalid(node.children[child], msg), child)
        self.assertEqual(exc.asdict(), {"f.a": "top; 1; 3; 4", "f.b": "top; 2"})
        self.assertEqual(list(exc.asdict()), ["f.a", "f.b"])

    def test_position_zero_is_a_position(self):
        node = Node(Tuple(), Node(Integer(), name="lat"), Node(Integer(), name="lon"))
        self.assertEqual(self.error(node, ["x", "1"]).asdict(), {"0": "Not a number"})

    def test_bad_position(self):
        node = Node(Sequence(), Node(String()))
        for pos in (-1, True, "0"):
            with self.assertRaises(ValueError):
                Invalid(node).add(Invalid(node.children[0]), pos)

    def test_deep_error_tree(self):
        node = Node(Mapping(), name="n")
        root = tail = Invalid(node, None)
        for _ in range(3000):
            child = Invalid(node, None)
            tail.add(child, 0)
            tail = child
        tail.msg = "end"
        self.assertEqual(root.asdict(), {".".join(["n"] * 3001): "end"})


class Defaults(Base):
    def test_sequence_with_default(self):
        node = Node(Sequence(), Node(Integer(), default=9), default=[1, 2])
        for value in (null, None, [], (), [null], [None, null]):
            self.assertEqual(node.serialize(value), ["1", "2"], value)
        self.assertEqual(node.serialize([null, 5]), ["9", "5"])

    def test_sequence_without_default(self):
        node = Node(Sequence(), Node(Integer(), default=9))
        self.assertIs(node.serialize(null), null)
        self.assertEqual(node.serialize([]), [])
        self.assertEqual(node.serialize([null, None]), ["9", "9"])

    def test_items_that_are_empty_but_not_null(self):
        inner = Node(Sequence(), Node(Integer()), default=[7])
        node = Node(Sequence(), inner, default=[[1]])
        self.assertEqual(node.serialize([[]]), [["7"]])
        self.assertEqual(node.serialize([null]), [["1"]])
        text = Node(Sequence(), Node(String()), default=["d"])
        self.assertEqual(text.serialize([""]), [""])
        self.assertEqual(Node(Sequence(), Node(Integer()), default=[4]).serialize([0]), ["0"])

    def test_tuple(self):
        kids = (Node(Integer(), default=0), Node(String()))
        plain = Node(Tuple(), *kids)
        self.assertEqual(plain.serialize([]), ["0", null])
        self.assertEqual(plain.serialize([null, None]), ["0", null])
        whole = Node(Tuple(), *kids, default=[3, "x"])
        for value in (null, None, [], [null, null]):
            self.assertEqual(whole.serialize(value), ["3", "x"], value)
        self.assertEqual(whole.serialize([null, "y"]), ["0", "y"])

    def test_tuple_of_wrong_length_is_still_an_error(self):
        for default in (null, [3, "x"]):
            node = Node(Tuple(), Node(Integer()), Node(String()), name="t", default=default)
            for value in ([null], [null] * 3, [1]):
                self.assertEqual(self.error(node, value, "serialize").asdict(),
                                 {"t": f"Expected 2 items, got {len(value)}"})

    def test_empty_list_inside_a_fixed_length_node(self):
        node = Node(Tuple(), Node(Sequence(), Node(String()), default=["d"]), Node(Integer(), default=1))
        for value in ([], (), [null, null], [[], None], [[null], null]):
            self.assertEqual(node.serialize(value), [["d"], "1"], value)
        self.assertEqual(node.serialize([["x"], 0]), [["x"], "0"])

    def test_mapping_fills_children(self):
        node = Node(Mapping(), Node(Sequence(), Node(String()), name="methods", default=["card"]),
                    Node(Integer(), name="cents", default=0))
        self.assertEqual(node.serialize({"methods": []}), {"methods": ["card"], "cents": "0"})
        self.assertEqual(node.serialize({}), {"methods": ["card"], "cents": "0"})
        self.assertIs(node.serialize(None), null)

    def test_empty_default(self):
        self.assertEqual(Node(Sequence(), Node(String()), default=[]).serialize(null), [])

    def test_serialize_errors(self):
        node = Node(Sequence(), Node(Integer()), name="s", default=[1])
        self.assertEqual(self.error(node, [1, "a", True], "serialize").asdict(),
                         {"s.1": "Not a number", "s.2": "Not a number"})
        self.assertEqual(self.error(node, "", "serialize").asdict(), {"s": "Not a list"})
        self.assertEqual(self.error(node, {}, "serialize").asdict(), {"s": "Not a list"})

    def test_deserialize_keeps_an_empty_list(self):
        node = Node(Sequence(), Node(String()), default=["card"], missing=["m"])
        self.assertEqual(node.deserialize([]), [])
        self.assertEqual(self.error(node, [null]).asdict(), {"0": "Required"})
        first = node.deserialize(null)
        first.append("changed")
        self.assertEqual(node.deserialize(), ["m"])
        pair = Node(Tuple(), Node(String()), Node(String()))
        self.assertEqual(self.error(pair, []).asdict(), {"": "Expected 2 items, got 0"})
        self.assertEqual(pair.deserialize(["a", "b"]), ("a", "b"))


class Validators(Base):
    def test_success_and_bounds(self):
        node = Node(Integer(), validator=All(Range(1, 3), All()))
        self.assertEqual([node.deserialize(str(i)) for i in (1, 2, 3)], [1, 2, 3])
        for bad in (0, 4):
            self.error(node, bad)
        text = Node(String(), validator=Length(1, 2))
        self.assertEqual(text.deserialize("ab"), "ab")
        self.assertEqual(self.error(text, "abc").asdict(), {"": "Longer than 2"})

    def test_integer_text(self):
        node = Node(Integer())
        self.assertEqual(node.deserialize("-07"), -7)
        for bad in ("1_0", " 7", "\u0663", "7\n", "1.0", True, 1.0, "9" * 5000):
            self.assertEqual(self.error(node, bad).asdict(), {"": "Not a number"})

    def test_required_and_missing(self):
        self.assertIs(Node(String()).missing, required)
        for value in (null, None, ""):
            self.assertEqual(self.error(Node(String(), name="s"), value).asdict(), {"s": "Required"})
            self.assertEqual(Node(String(), missing="m").deserialize(value), "m")

    def test_bad_construction(self):
        for build in (lambda: Node(Sequence()), lambda: Node(Tuple()),
                      lambda: Node(String(), Node(String())),
                      lambda: Node(Mapping(), Node(String())),
                      lambda: Node(Mapping(), Node(String(), name="a"), Node(String(), name="a")),
                      lambda: Range(2, 1), lambda: Length(-1), lambda: Length(2, 1), lambda: AnyOf()):
            with self.assertRaises(ValueError):
                build()

    def test_other_exceptions_pass_through(self):
        def broken(node, value):
            raise KeyError("bug in the validator")
        with self.assertRaises(KeyError):
            Node(String(), validator=All(failing("x"), broken)).deserialize("a")


class Variants(Base):
    def test_variant_1_lists(self):
        node = Node(Integer(), name="n", validator=All(failing(None), All(failing("a"), failing("b"))))
        self.assertEqual(self.error(node, "1").asdict(separator=None), {"n": ["a", "b"]})
        self.assertEqual(self.error(node, "1").asdict(separator=""), {"n": "ab"})

    def test_variant_2_translate(self):
        calls = []

        def shout(text):
            calls.append(text)
            return text.upper()

        node = Node(Integer(), name="n", validator=All(failing(None), failing(["a", [""]]), failing("b")))
        self.assertEqual(self.error(node, "1").asdict(translate=shout), {"n": "A; B"})
        self.assertEqual(calls, ["a", "b"])

    def test_variant_3_any_of(self):
        node = Node(Integer(), name="n", validator=AnyOf(Range(max=0), failing(None), Range(min=10)))
        self.assertEqual(node.deserialize("0"), 0)
        self.assertEqual(node.deserialize("10"), 10)
        self.assertEqual(self.error(node, "5").asdict(), {"n": "5 is greater than 0; 5 is less than 10"})


# ---------------------------------------------------------------- randomized checks

def flat(msg):
    if msg is None or msg == "":
        return []
    return [msg] if isinstance(msg, str) else [m for part in msg for m in flat(part)]


def brute_asdict(tree):
    """tree = (key part, msg, children). List every leaf, then rescan all of them for each key."""
    ids = []

    def leaves(node, path):
        path = path + [node]
        return [p for child in node[2] for p in leaves(child, path)] if node[2] else [path]

    rows = [(".".join(n[0] for n in path if n[0]), path) for path in leaves(tree, [])]
    result = {}
    for key, _ in rows:
        ids, parts = [], []
        for other, path in rows:
            for node in path if other == key else []:
                if not any(node is old for old in ids):
                    ids.append(node)
                    parts += flat(node[1])
        result[key] = "; ".join(parts)
    return result


class Randomized(Base):
    def random_msg(self, rng, depth=0):
        if depth < 3 and rng.random() < 0.4:
            return [self.random_msg(rng, depth + 1) for _ in range(rng.randrange(4))]
        return rng.choice([None, "", "a", "b", "c"])

    def random_error(self, rng, index=None, depth=0):
        """Build an Invalid and the plain tree that describes it."""
        name = rng.choice(["", "x", "y"])
        positional = rng.random() < 0.5
        node = Node(Sequence(), Node(String()), name=name) if positional else Node(Mapping(), name=name)
        msg = self.random_msg(rng)
        exc, kids = Invalid(node, msg), []
        for _ in range(rng.randrange(4) if depth < 3 else 0):
            pos = rng.randrange(2)
            child, tree = self.random_error(rng, pos if positional else None, depth + 1)
            exc.add(child, pos)
            kids.append(tree)
        return exc, (name if index is None else str(index), msg, kids)

    def test_asdict_against_brute_force(self):
        rng = random.Random(16)
        for _ in range(1500):
            exc, tree = self.random_error(rng)
            got, want = exc.asdict(), brute_asdict(tree)
            self.assertEqual(got, want)
            self.assertEqual(list(got), list(want))

    def test_defaults_against_brute_force(self):
        rng = random.Random(61)

        def brute(value, item_default, default):
            empty = value is null or value is None or not [v for v in value if v is not None and v is not null]
            if empty and default is not null:
                value = default
            if value is null or value is None:
                return null
            out = []
            for v in value:
                v = item_default if v is None or v is null else v
                out.append(null if v is null else str(v))
            return out

        for _ in range(3000):
            item_default = rng.choice([null, 0, 8])
            default = rng.choice([null, [], [5], [null, 6]])
            value = rng.choice([null, None] + [[rng.choice([null, None, 0, 3]) for _ in range(rng.randrange(4))]] * 6)
            node = Node(Sequence(), Node(Integer(), default=item_default), default=default)
            self.assertEqual(node.serialize(value), brute(value, item_default, default))


if __name__ == "__main__":
    unittest.main()

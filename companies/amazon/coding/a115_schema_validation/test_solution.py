"""Tests for a115. They use only the public names of the module solution."""

import json
import math
import random
import unittest

from solution import (
    PointerError,
    SchemaValidator,
    Violation,
    conforms,
    pointer_errors,
    validate,
)

ORDER = {
    "type": "object",
    "required": ["id", "lines"],
    "allow_extra": False,
    "properties": {
        "id": {"type": "integer"},
        "note": {"type": "string", "nullable": True},
        "lines": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["sku", "qty"],
                "properties": {"sku": {"type": "string"}, "qty": {"type": "integer"}},
            },
        },
    },
}
TREE = {
    "node": {
        "type": "object",
        "required": ["value"],
        "allow_extra": False,
        "properties": {
            "value": {"type": "integer"},
            "children": {"type": "array", "items": {"ref": "node"}},
        },
    }
}


def errs(data, schema, **kwargs):
    return [tuple(v) for v in SchemaValidator(schema, **kwargs).errors(data)]


class Examples(unittest.TestCase):
    def test_good_order(self):
        data = {"id": 7, "note": None, "lines": [{"sku": "A1", "qty": 2}]}
        self.assertIs(conforms(data, ORDER), True)
        self.assertEqual(SchemaValidator(ORDER).errors(data), [])

    def test_bad_order(self):
        data = {"id": "7", "lines": [{"sku": "A1", "qty": True}, {"qty": 1}], "vip": 1}
        self.assertIs(conforms(data, ORDER), False)
        self.assertEqual(
            SchemaValidator(ORDER).errors(data),
            [
                Violation("$.id", "type"),
                Violation("$.lines[0].qty", "type"),
                Violation("$.lines[1].sku", "missing"),
                Violation("$.vip", "unexpected"),
            ],
        )

    def test_union_example(self):
        schema = {"type": "array", "items": {"any_of": [
            {"type": "integer", "minimum": 0}, {"enum": ["auto", "off"]}]}}
        self.assertEqual(errs([3, "auto", -1, "on"], schema),
                         [("$[2]", "no_match"), ("$[3]", "no_match")])

    def test_tree_example(self):
        data = {"value": 1, "children": [{"value": 2}, {"value": 3, "children": [{}]}]}
        self.assertEqual(errs(data, {"ref": "node"}, definitions=TREE),
                         [("$.children[1].children[0].value", "missing")])

    def test_custom_type_example(self):
        even = {"even": lambda v: type(v) is int and v % 2 == 0}
        schema = {"type": "array", "items": {"type": "even"}}
        self.assertEqual(errs([2, 3, "4"], schema, custom_types=even),
                         [("$[1]", "type"), ("$[2]", "type")])


class Types(unittest.TestCase):
    def test_type_table(self):
        samples = [None, True, False, 0, 1, 1.0, 1.5, "", "1", [], {}, (), math.nan, math.inf, -math.inf]
        accepted = {
            "null": [0],
            "boolean": [1, 2],
            "integer": [3, 4],
            "number": [3, 4, 5, 6],
            "string": [7, 8],
            "array": [9],
            "object": [10],
            "any": list(range(len(samples))),
        }
        for name, good in accepted.items():
            for index, sample in enumerate(samples):
                with self.subTest(type=name, sample=sample):
                    self.assertIs(conforms(sample, {"type": name}), index in good)
                    self.assertEqual(errs(sample, {"type": name}),
                                     [] if index in good else [("$", "type")])

    def test_huge_integer_is_a_number(self):
        self.assertTrue(conforms(10**400, {"type": "number", "minimum": 0.5}))

    def test_nullable(self):
        for schema in ({"type": "integer"}, {"enum": ["a"]}, {"any_of": [{"type": "string"}]},
                       {"type": "object"}, {"type": "array"}):
            self.assertFalse(conforms(None, schema))
            self.assertTrue(conforms(None, {**schema, "nullable": True}))
            self.assertFalse(conforms(False, {**schema, "nullable": True}))

    def test_nullable_ref(self):
        validator = SchemaValidator({"ref": "n", "nullable": True}, {"n": {"type": "integer"}})
        self.assertTrue(validator.is_valid(None))
        self.assertEqual(validator.errors(None), [])
        self.assertFalse(SchemaValidator({"ref": "n"}, {"n": {"type": "integer"}}).is_valid(None))


class Objects(unittest.TestCase):
    def test_null_is_not_missing(self):
        schema = {"type": "object", "required": ["a"], "properties": {"a": {"type": "string"}}}
        self.assertEqual(errs({"a": None}, schema), [("$.a", "type")])
        self.assertEqual(errs({}, schema), [("$.a", "missing")])

    def test_required_any_accepts_null(self):
        schema = {"type": "object", "required": ["a"], "properties": {"a": {"type": "any"}}}
        self.assertTrue(conforms({"a": None}, schema))
        self.assertFalse(conforms({}, schema))

    def test_optional_field(self):
        schema = {"type": "object", "properties": {"a": {"type": "string"}}}
        self.assertTrue(conforms({}, schema))
        self.assertFalse(conforms({"a": 1}, schema))

    def test_extra_fields(self):
        self.assertTrue(conforms({"x": 1}, {"type": "object"}))
        self.assertEqual(errs({"y": 1, "x": 2}, {"type": "object", "allow_extra": False}),
                         [("$.y", "unexpected"), ("$.x", "unexpected")])

    def test_non_string_key(self):
        self.assertEqual(errs({1: "a"}, {"type": "object"}), [("$", "type")])

    def test_order_follows_schema_then_extras(self):
        schema = {"type": "object", "allow_extra": False, "required": ["c", "a"],
                  "properties": {"a": {"type": "null"}, "b": {"type": "null"}, "c": {"type": "null"}}}
        self.assertEqual(errs({"z": 0, "b": 1}, schema),
                         [("$.a", "missing"), ("$.b", "type"), ("$.c", "missing"), ("$.z", "unexpected")])

    def test_path_quoting(self):
        names = ["a.b", "", "1a", 'q"t', "ok_1", "caf\u00e9", "a\n"]
        found = errs({n: 0 for n in names}, {"type": "object", "allow_extra": False})
        self.assertEqual([p for p, _ in found],
                         ['$["a.b"]', '$[""]', '$["1a"]', '$["q\\"t"]', "$.ok_1",
                          '$["caf\\u00e9"]', '$["a\\n"]'])


class LimitsAndChoices(unittest.TestCase):
    def test_number_bounds_are_inclusive(self):
        schema = {"type": "number", "minimum": 1, "maximum": 3}
        self.assertEqual([errs(v, schema) for v in (0.5, 1, 3, 3.5)],
                         [[("$", "too_small")], [], [], [("$", "too_large")]])

    def test_zero_bounds_count(self):
        self.assertFalse(conforms(-1, {"type": "integer", "minimum": 0}))
        self.assertFalse(conforms(1, {"type": "integer", "maximum": 0}))
        self.assertFalse(conforms([1], {"type": "array", "max_length": 0}))
        self.assertTrue(conforms("", {"type": "string", "max_length": 0, "min_length": 0}))

    def test_length_bounds_are_inclusive(self):
        for kind, unit in (("string", "x"), ("array", [0])):
            schema = {"type": kind, "min_length": 1, "max_length": 2}
            self.assertEqual([errs(unit * n, schema) for n in range(4)],
                             [[("$", "too_short")], [], [], [("$", "too_long")]])

    def test_long_array_still_checks_elements(self):
        schema = {"type": "array", "max_length": 1, "items": {"type": "integer"}}
        self.assertEqual(errs([1, "a"], schema), [("$", "too_long"), ("$[1]", "type")])

    def test_enum_is_strict_about_type(self):
        self.assertTrue(conforms(1, {"enum": [1]}))
        for value in (True, 1.0, "1", [1], {}, None):
            self.assertEqual(errs(value, {"enum": [1]}), [("$", "enum")])
        self.assertTrue(conforms(None, {"enum": [None]}))


class Unions(unittest.TestCase):
    def test_branch_errors_stay_hidden(self):
        schema = {"any_of": [{"type": "array", "items": {"type": "integer"}}, {"type": "string"}]}
        self.assertEqual(errs([1, "a"], schema), [("$", "no_match")])

    def test_errors_after_a_union_are_kept(self):
        schema = {"type": "array", "items": {"type": "object", "properties": {
            "u": {"any_of": [{"type": "string"}, {"type": "array", "items": {"type": "null"}}]},
            "v": {"type": "integer"}}}}
        self.assertEqual(errs([{"u": [None], "v": "x"}, {"u": [1], "v": 1}, {"u": "s", "v": None}], schema),
                         [("$[0].v", "type"), ("$[1].u", "no_match"), ("$[2].v", "type")])

    def test_same_value_inside_and_outside_a_union(self):
        definitions = {"s": {"type": "array", "items": {"type": "string"}}}
        schema = {"type": "object", "properties": {
            "u": {"any_of": [{"ref": "s"}]}, "v": {"ref": "s"}, "w": {"ref": "s"}}}
        shared = ["a", 1]
        self.assertEqual(errs({"u": shared, "v": shared, "w": shared}, schema, definitions=definitions),
                         [("$.u", "no_match"), ("$.v[1]", "type"), ("$.w[1]", "type")])

    def test_nullable_branch_and_failed_first_branch(self):
        schema = {"any_of": [{"type": "integer", "minimum": 1}, {"type": "array", "nullable": True}]}
        self.assertEqual([conforms(v, schema) for v in (None, 0, 1, [], False)],
                         [True, False, True, True, False])

    def test_failed_inner_union_does_not_fail_the_outer_one(self):
        inner = {"type": "array", "items": {"any_of": [{"type": "null"}, {"type": "string"}]}}
        schema = {"any_of": [inner, {"type": "array", "items": {"type": "integer"}}]}
        self.assertEqual([conforms(v, schema) for v in ([None, "a"], [1, 2], [None, 1])],
                         [True, True, False])
        self.assertEqual(errs([None, 1], schema), [("$", "no_match")])

    def test_nested_unions(self):
        schema = {"any_of": [{"any_of": [{"type": "null"}, {"type": "boolean"}]}, {"type": "string"}]}
        self.assertEqual([conforms(v, schema) for v in (None, True, "s", 1)], [True, True, True, False])

    def test_overlapping_branches_on_a_deep_chain(self):
        # Both branches walk the whole chain, and the only mistake is at the end.
        calls = []
        custom = {"leaf": lambda v: calls.append(v) or v == "ok"}
        link = {"type": "object", "required": ["next"], "properties": {"next": {"ref": "c"}}}
        definitions = {"c": {"any_of": [dict(link), dict(link), {"type": "leaf"}]}}
        validator = SchemaValidator({"ref": "c"}, definitions, custom)
        for end, good in (("ok", True), ("bad", False)):
            data = end
            for _ in range(300):
                data = {"next": data}
            calls.clear()
            self.assertIs(validator.is_valid(data), good)
            self.assertLessEqual(len(calls), 301)
            self.assertEqual(validator.errors(data), [] if good else [("$", "no_match")])


class Definitions(unittest.TestCase):
    def test_deep_data(self):
        depth = 50_000
        validator = SchemaValidator({"ref": "l"}, {"l": {"type": "array", "items": {"ref": "l"}}})
        good, bad = [], 5
        for _ in range(depth):
            good, bad = [good], [bad]
        self.assertTrue(validator.is_valid(good))
        self.assertFalse(validator.is_valid(bad))
        self.assertEqual(validator.errors(bad), [("$" + "[0]" * depth, "type")])

    def test_deep_schema(self):
        schema, data = {"type": "integer"}, 1
        for _ in range(20_000):
            schema, data = {"type": "array", "items": schema}, [data]
        self.assertTrue(conforms(data, schema))

    def test_mutual_definitions(self):
        definitions = {
            "even": {"type": "object", "properties": {"n": {"ref": "odd"}}, "allow_extra": False},
            "odd": {"type": "object", "properties": {"n": {"ref": "even"}}, "required": ["n"]},
        }
        validator = SchemaValidator({"ref": "even"}, definitions)
        self.assertTrue(validator.is_valid({"n": {"n": {}}}))
        self.assertEqual(validator.errors({"n": {}}), [("$.n.n", "missing")])

    def test_endless_definitions(self):
        for definitions in (
            {"a": {"ref": "a"}},
            {"a": {"ref": "b"}, "b": {"ref": "a"}},
            {"a": {"any_of": [{"type": "string"}, {"ref": "a"}]}},
        ):
            with self.assertRaises(ValueError):
                SchemaValidator({"type": "any"}, definitions)

    def test_shared_definition_is_not_a_loop(self):
        validator = SchemaValidator({"any_of": [{"ref": "a"}, {"ref": "b"}]},
                                    {"a": {"ref": "b"}, "b": {"type": "null"}})
        self.assertTrue(validator.is_valid(None))
        self.assertFalse(validator.is_valid(0))

    def test_data_that_contains_itself(self):
        loop = []
        loop.append(loop)
        validator = SchemaValidator({"ref": "l"}, {"l": {"type": "array", "items": {"ref": "l"}}})
        with self.assertRaises(ValueError):
            validator.is_valid(loop)
        with self.assertRaises(ValueError):
            validator.errors(loop)
        self.assertTrue(conforms(loop, {"type": "array"}))

    def test_loop_through_objects_and_a_union(self):
        data = {}
        data["next"] = data
        definitions = {"n": {"any_of": [{"type": "null"}, {
            "type": "object", "properties": {"next": {"ref": "n"}}}]}}
        with self.assertRaises(ValueError):
            SchemaValidator({"ref": "n"}, definitions).errors(data)

    def test_shared_value_is_not_a_loop(self):
        node = {"value": 1}
        data = {"value": 0, "children": [node, node]}
        validator = SchemaValidator({"ref": "node"}, TREE)
        self.assertTrue(validator.is_valid(data))
        node["value"] = "x"
        self.assertEqual(validator.errors(data),
                         [("$.children[0].value", "type"), ("$.children[1].value", "type")])


class Adversarial(unittest.TestCase):
    def test_length_upper_bound_on_strings_and_arrays(self):
        for schema, fits, too_long in (
            ({"type": "string", "max_length": 0}, "", "\u0967"),
            ({"type": "array", "max_length": 0}, [], [None]),
        ):
            self.assertEqual(errs(fits, schema), [])
            self.assertEqual(errs(too_long, schema), [("$", "too_long")])

    def test_non_ascii_digits_and_letters_in_names(self):
        # Arabic-Indic digits are digits to str.isdigit, but not plain name characters.
        schema = {"type": "object", "properties": {"\u0663": {"type": "integer"}}}
        self.assertEqual(errs({"\u0663": "\u0663"}, schema), [('$["\\u0663"]', "type")])
        draft = {"type": "object", "properties": {"\u00e9/~": {"type": "integer"}}}
        self.assertEqual([tuple(e) for e in pointer_errors({"\u00e9/~": "1"}, draft)],
                         [("/\u00e9~1~0", "wrong type")])

    def test_huge_integers_are_compared_exactly(self):
        limit = 10**400
        self.assertTrue(conforms(limit, {"type": "integer", "maximum": limit}))
        self.assertFalse(conforms(limit + 1, {"type": "integer", "maximum": limit}))
        self.assertFalse(conforms(-limit, {"type": "number", "minimum": -1e308}))


class Interface(unittest.TestCase):
    def test_limit(self):
        validator = SchemaValidator({"type": "array", "items": {"type": "integer"}})
        data = ["a", 1, "b", "c"]
        self.assertEqual(validator.errors(data, limit=1), [("$[0]", "type")])
        self.assertEqual(validator.errors(data, limit=2), [("$[0]", "type"), ("$[2]", "type")])
        self.assertEqual(len(validator.errors(data, limit=9)), 3)
        for bad in (0, -1, True, 1.0, "1"):
            with self.assertRaises(ValueError):
                validator.errors(data, limit=bad)

    def test_later_schema_changes_do_not_matter(self):
        schema = {"type": "object", "required": ["a"], "properties": {"a": {"type": "integer"}}}
        validator = SchemaValidator(schema)
        schema["required"].clear()
        schema["properties"]["a"]["type"] = "string"
        self.assertEqual(validator.errors({"a": "x"}), [("$.a", "type")])
        self.assertFalse(validator.is_valid({}))

    def test_inputs_are_not_changed(self):
        data, schema = {"id": 1, "lines": [{}]}, json.loads(json.dumps(ORDER))
        before = json.dumps([data, schema])
        conforms(data, schema)
        self.assertEqual(json.dumps([data, schema]), before)

    def test_malformed_schemas(self):
        bad = [
            None, [], "string", {}, {"type": "str"}, {"type": 3}, {"type": ["string"]},
            {"type": "string", "enum": ["a"]}, {"type": "string", "minlength": 1},
            {"type": "string", "minimum": 1}, {"type": "string", "nullable": 1},
            {"type": "string", "min_length": -1}, {"type": "string", "min_length": True},
            {"type": "string", "min_length": None},
            {"type": "array", "min_length": 2, "max_length": 1}, {"type": "array", "items": "string"},
            {"type": "number", "minimum": "0"}, {"type": "number", "maximum": math.nan},
            {"type": "number", "minimum": 2, "maximum": 1},
            {"type": "object", "properties": []}, {"type": "object", "properties": {1: {"type": "any"}}},
            {"type": "object", "required": ["a"]}, {"type": "object", "required": "a", "properties": {"a": {"type": "any"}}},
            {"type": "object", "required": ["a", "a"], "properties": {"a": {"type": "any"}}},
            {"type": "object", "allow_extra": 0}, {"type": "object", "properties": {"a": {}}},
            {"enum": []}, {"enum": "ab"}, {"enum": [[1]]}, {"enum": [math.nan]},
            {"any_of": []}, {"any_of": [{"type": "nope"}]}, {"ref": "missing"},
        ]
        for schema in bad:
            with self.subTest(schema=schema), self.assertRaises(ValueError):
                conforms(None, schema)

    def test_malformed_definitions_and_types(self):
        ok = {"type": "any"}
        for kwargs in ({"definitions": {"unused": {"type": "nope"}}}, {"definitions": {1: ok}},
                       {"custom_types": {"string": bool}}, {"custom_types": {"array": bool}},
                       {"custom_types": {"x": 1}}, {"custom_types": {2: bool}},
                       {"definitions": 5}, {"definitions": []}, {"custom_types": 5}, {"custom_types": []}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                SchemaValidator(ok, **kwargs)


# --- a direct recursive checker, used only as a reference -------------------


def reference(value, schema, definitions, path="$"):
    if value is None and schema.get("nullable"):
        return []
    if "ref" in schema:
        return reference(value, definitions[schema["ref"]], definitions, path)
    if "enum" in schema:
        good = any(type(c) is type(value) and c == value for c in schema["enum"])
        return [] if good else [(path, "enum")]
    if "any_of" in schema:
        good = any(not reference(value, s, definitions, path) for s in schema["any_of"])
        return [] if good else [(path, "no_match")]
    kind, python_type = schema["type"], type(value)
    allowed = {"any": None, "null": (type(None),), "boolean": (bool,), "integer": (int,),
               "number": (int, float), "string": (str,), "array": (list,), "object": (dict,)}[kind]
    if allowed is not None and python_type not in allowed:
        return [(path, "type")]
    found = []
    if kind in ("integer", "number"):
        if value < schema.get("minimum", -math.inf):
            found.append((path, "too_small"))
        elif value > schema.get("maximum", math.inf):
            found.append((path, "too_large"))
    if kind in ("string", "array"):
        if len(value) < schema.get("min_length", 0):
            found.append((path, "too_short"))
        elif len(value) > schema.get("max_length", math.inf):
            found.append((path, "too_long"))
    if kind == "array":
        for i, element in enumerate(value):
            found += reference(element, schema.get("items", {"type": "any"}), definitions, f"{path}[{i}]")
    if kind == "object":
        fields = schema.get("properties", {})
        for name, sub in fields.items():
            if name in value:
                found += reference(value[name], sub, definitions, f"{path}.{name}")
            elif name in schema.get("required", []):
                found.append((f"{path}.{name}", "missing"))
        if not schema.get("allow_extra", True):
            found += [(f"{path}.{name}", "unexpected") for name in value if name not in fields]
    return found


def random_schema(rng, depth, nested=False):
    kinds = ["any", "null", "boolean", "integer", "number", "string", "enum"]
    if depth > 0:
        kinds += ["array", "object", "any_of"] * 3
    if nested:  # a ref is safe only below an array or an object
        kinds += ["ref"] * 2
    kind = rng.choice(kinds)
    if kind == "ref":
        schema = {"ref": rng.choice("pq")}
    elif kind == "enum":
        schema = {"enum": rng.sample([0, 1, True, None, 1.0, "a", "b"], rng.randint(1, 4))}
    elif kind == "any_of":
        schema = {"any_of": [random_schema(rng, depth - 1, nested) for _ in range(rng.randint(1, 3))]}
    else:
        schema = {"type": kind}
        low = rng.randint(0, 2)
        if kind in ("integer", "number") and rng.random() < 0.5:
            schema.update(minimum=low, maximum=low + rng.randint(0, 2))
        if kind in ("string", "array") and rng.random() < 0.4:
            schema.update(min_length=low, max_length=low + rng.randint(0, 2))
        if kind == "array" and rng.random() < 0.9:
            schema["items"] = random_schema(rng, depth - 1, True)
        if kind == "object":
            names = rng.sample("abc", rng.randint(0, 3))
            schema["properties"] = {n: random_schema(rng, depth - 1, True) for n in names}
            schema["required"] = [n for n in names if rng.random() < 0.5]
            schema["allow_extra"] = rng.random() < 0.5
    if rng.random() < 0.15:
        schema["nullable"] = True
    return schema


def random_data(rng, depth):
    if depth == 0 or rng.random() < 0.3:
        return rng.choice([None, True, False, 0, 1, 2, 4, 1.0, 2.5, "", "a", "b", "abc"])
    if rng.random() < 0.5:
        return [random_data(rng, depth - 1) for _ in range(rng.randint(0, 3))]
    return {n: random_data(rng, depth - 1) for n in rng.sample("abcd", rng.randint(0, 4))}


def fitting_data(rng, schema, definitions, depth):
    """Build data that usually conforms, so that both answers are common."""
    if depth <= 0 or rng.random() < 0.04:
        return random_data(rng, 1)
    if "ref" in schema:
        return fitting_data(rng, definitions[schema["ref"]], definitions, depth - 1)
    if "enum" in schema:
        return rng.choice(schema["enum"])
    if "any_of" in schema:
        return fitting_data(rng, rng.choice(schema["any_of"]), definitions, depth - 1)
    kind = schema["type"]
    if kind == "object":
        return {n: fitting_data(rng, s, definitions, depth - 1) for n, s in schema["properties"].items()
                if n in schema["required"] or rng.random() < 0.5}
    size = rng.randint(schema.get("min_length", 0), schema.get("max_length", 2))
    if kind == "array":
        return [fitting_data(rng, schema.get("items", {"type": "any"}), definitions, depth - 1)
                for _ in range(size)]
    return {"any": 0, "null": None, "boolean": True, "integer": schema.get("minimum", 1),
            "number": schema.get("maximum", 2.5), "string": "x" * size}[kind]


class RandomComparison(unittest.TestCase):
    def test_against_reference(self):
        rng = random.Random(115)
        good = bad = 0
        for _ in range(6000):
            definitions = {}
            for name in "pq":
                body = random_schema(rng, 2, True)
                # Wrapping keeps every named definition from looping on one value.
                definitions[name] = {"type": "array", "items": body} if rng.random() < 0.5 else {
                    "type": "object", "properties": {"a": body}, "required": [], "allow_extra": True}
            schema = random_schema(rng, 3)
            data = fitting_data(rng, schema, definitions, 8) if rng.random() < 0.7 else random_data(rng, 3)
            expected = reference(data, schema, definitions)
            validator = SchemaValidator(schema, definitions)
            self.assertEqual(validator.errors(data), expected, (data, schema, definitions))
            self.assertIs(validator.is_valid(data), not expected)
            self.assertEqual(validator.errors(data, limit=2), expected[:2])
            good, bad = good + (not expected), bad + bool(expected)
        self.assertGreater(min(good, bad), 1500)


# --- the draft-07 spelling --------------------------------------------------

SOURCE = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["name"],
}


def found(data, schema, documents=(), **kwargs):
    return [tuple(e) for e in pointer_errors(data, schema, documents, **kwargs)]


class JsonSchemaExamples(unittest.TestCase):
    def test_source_example(self):
        data = {"name": "foo", "tags": ["a", "b"]}
        self.assertIs(validate(data, SOURCE), True)
        self.assertIs(conforms(data, SOURCE), True)
        self.assertEqual(pointer_errors(data, SOURCE), [])

    def test_failing_paths(self):
        schema = {**SOURCE, "additionalProperties": False}
        data = {"tags": ["a", 2], "x": 1}
        self.assertIs(validate(data, schema), False)
        self.assertEqual(
            pointer_errors(data, schema),
            [
                PointerError("/name", "required field is missing"),
                PointerError("/tags/1", "wrong type"),
                PointerError("/x", "field is not allowed"),
            ],
        )

    def test_root_pointer_and_escapes(self):
        self.assertEqual(found(1, {"type": "string"}), [("", "wrong type")])
        schema = {"type": "object", "additionalProperties": False}
        names = ["a/b", "m~n", "~1", "", "a.b"]
        self.assertEqual([p for p, _ in found({n: 0 for n in names}, schema)],
                         ["/a~1b", "/m~0n", "/~01", "/", "/a.b"])

    def test_every_message(self):
        cases = [
            (1, {"enum": [2]}, "value is not one of the choices"),
            (1, {"type": "integer", "minimum": 2}, "number is too small"),
            (3, {"type": "number", "maximum": 2}, "number is too large"),
            ("", {"type": "string", "minLength": 1}, "value is too short"),
            ([1, 2], {"type": "array", "maxItems": 1}, "value is too long"),
            (1, {"anyOf": [{"type": "string"}]}, "value matches no branch"),
        ]
        for data, schema, message in cases:
            with self.subTest(message=message):
                self.assertEqual(found(data, schema), [("", message)])


class JsonSchemaRules(unittest.TestCase):
    def test_additional_properties_defaults_to_true(self):
        self.assertTrue(validate({"name": "a", "x": 1}, SOURCE))
        self.assertFalse(validate({"name": "a", "x": 1}, {**SOURCE, "additionalProperties": False}))

    def test_integer_and_number(self):
        for value, good in ((1, True), (1.0, True), (-2.0, True), (1.5, False), (True, False),
                            (math.nan, False), (math.inf, False), ("1", False), (None, False)):
            with self.subTest(value=value):
                self.assertIs(validate(value, {"type": "integer"}), good)
        self.assertFalse(validate(True, {"type": "number"}))
        self.assertTrue(validate(1.5, {"type": "number"}))
        self.assertFalse(validate(1.0, {"enum": [1]}))

    def test_bounds_are_inclusive(self):
        for kind, unit, low, high in (("string", "x", "minLength", "maxLength"),
                                      ("array", [0], "minItems", "maxItems")):
            schema = {"type": kind, low: 1, high: 2}
            self.assertEqual([validate(unit * n, schema) for n in range(4)],
                             [False, True, True, False])
        schema = {"type": "integer", "minimum": 0, "maximum": 0}
        self.assertEqual([validate(v, schema) for v in (-1, 0, 1)], [False, True, False])

    def test_two_ways_to_allow_null(self):
        for schema in ({"type": ["string", "null"]}, {"type": ["null", "string"]},
                       {"type": "string", "nullable": True}):
            with self.subTest(schema=schema):
                self.assertEqual([validate(v, schema) for v in (None, "a", 1)], [True, True, False])
        self.assertFalse(validate(None, {"type": "string"}))

    def test_annotations_are_ignored(self):
        schema = {"$schema": "draft-07", "$id": "s",
                  "title": "t", "description": "d", "type": "array",
                  "items": {"type": "null", "description": "d"}}
        self.assertTrue(validate([None], schema))

    def test_limit(self):
        schema = {"type": "array", "items": {"type": "string"}}
        self.assertEqual(found([1, "a", 2], schema, limit=1), [("/0", "wrong type")])
        self.assertEqual(len(found([1, "a", 2], schema, limit=5)), 2)
        with self.assertRaises(ValueError):
            pointer_errors([], schema, limit=0)


class JsonSchemaReferences(unittest.TestCase):
    def test_self_reference(self):
        tree = {"type": "object", "properties": {"kids": {"type": "array", "items": {"$ref": "#"}}}}
        self.assertTrue(validate({"kids": [{"kids": []}]}, tree))
        self.assertEqual(found({"kids": [{"kids": [3]}]}, tree), [("/kids/0/kids/0", "wrong type")])

    def test_two_documents_that_refer_to_each_other(self):
        person = {"$id": "person", "type": "object", "required": ["name"], "properties": {
            "name": {"type": "string"}, "pet": {"$ref": "pet"}}}
        pet = {"$id": "pet", "type": "object", "properties": {"owner": {"$ref": "person"}}}
        data = {"name": "a", "pet": {"owner": {"name": "b", "pet": {"owner": {}}}}}
        self.assertEqual(found(data, person, [pet]),
                         [("/pet/owner/pet/owner/name", "required field is missing")])

    def test_definitions_stay_with_their_document(self):
        other = {"$id": "other", "type": "array", "items": {"$ref": "#/definitions/x"},
                 "definitions": {"x": {"type": "string"}}}
        root = {"type": "object", "definitions": {"x": {"type": "integer"}}, "properties": {
            "mine": {"$ref": "#/definitions/x"},
            "theirs": {"$ref": "other"},
            "direct": {"$ref": "other#/definitions/x"},
            "whole": {"$ref": "other#"}}}
        good = {"mine": 1, "theirs": ["a"], "direct": "b", "whole": ["c"]}
        self.assertEqual(found(good, root, [other]), [])
        bad = {"mine": "a", "theirs": [1], "direct": 2, "whole": [3]}
        self.assertEqual([p for p, _ in found(bad, root, [other])],
                         ["/mine", "/theirs/0", "/direct", "/whole/0"])

    def test_deep_data_through_a_reference(self):
        schema = {"type": "array", "items": {"$ref": "#"}}
        data = 5
        for _ in range(20_000):
            data = [data]
        self.assertFalse(validate(data, schema))
        self.assertEqual(found(data, schema), [("/0" * 20_000, "wrong type")])

    def test_data_that_contains_itself(self):
        loop = []
        loop.append(loop)
        with self.assertRaises(ValueError):
            validate(loop, {"type": "array", "items": {"$ref": "#"}})

    def test_malformed(self):
        ok = {"type": "null"}
        bad_schemas = [
            None, {}, {"type": "any"}, {"type": "str"}, {"type": ["string"]},
            {"type": ["string", "integer"]}, {"type": ["null", "null"]},
            {"type": ["string", "null", "null"]}, {"type": "string", "nullable": 1},
            {"type": "string", "format": "date"}, {"type": "array", "min_length": 1},
            {"type": "array", "items": [ok]}, {"type": "array", "minItems": -1},
            {"type": "array", "minItems": 2, "maxItems": 1},
            {"type": "number", "minimum": 2, "maximum": 1},
            {"type": "object", "allow_extra": False},
            {"type": "object", "additionalProperties": {"type": "null"}},
            {"type": "object", "required": ["a"]},
            {"type": "array", "items": {"type": "null", "definitions": {}}},
            {"$ref": "#"}, {"$ref": "nowhere"}, {"$ref": ""}, {"$ref": 3},
            {"$ref": "#/definitions/none"}, {"$ref": "#/properties/a"},
            {"type": "null", "$ref": "#"}, {"type": "null", "definitions": 5},
            {"type": "null", "definitions": {"unused": {"type": "nope"}}},
            {"$id": "", **ok}, {"$id": "a#b", **ok}, {"$id": 7, **ok},
        ]
        for schema in bad_schemas:
            with self.subTest(schema=schema), self.assertRaises(ValueError):
                validate(None, schema)
        for documents in ([ok], [None], {"$id": "a", **ok}, [{"$id": "a", **ok}, {"$id": "a", **ok}],
                          [{"$id": "a", "type": "nope"}]):
            with self.subTest(documents=documents), self.assertRaises(ValueError):
                validate(None, ok, documents)
        with self.assertRaises(ValueError):  # the root has an $id, the extra one does not
            validate(None, {"$id": "r", **ok}, [dict(ok)])


def as_draft(schema):
    """Spell a random schema of the first format with draft-07 keywords."""
    if "ref" in schema:
        out = {"$ref": "#/definitions/" + schema["ref"]}
    elif "enum" in schema:
        out = {"enum": schema["enum"]}
    elif "any_of" in schema:
        out = {"anyOf": [as_draft(s) for s in schema["any_of"]]}
    else:
        kind = schema["type"]
        if kind == "any":
            out = {"anyOf": [{"type": t} for t in ("null", "boolean", "number", "string", "array", "object")]}
        else:
            sizes = ("minLength", "maxLength") if kind == "string" else ("minItems", "maxItems")
            names = {"min_length": sizes[0], "max_length": sizes[1], "allow_extra": "additionalProperties"}
            out = {names.get(k, k): v for k, v in schema.items() if k != "nullable"}
            if "items" in out:
                out["items"] = as_draft(out["items"])
            if "properties" in out:
                out["properties"] = {n: as_draft(s) for n, s in out["properties"].items()}
    if schema.get("nullable"):
        out["nullable"] = True
    return out


class RandomDraftComparison(unittest.TestCase):
    def test_against_reference(self):
        # random_data holds no float with a zero fraction except 1.0, so map it
        # away: draft-07 treats 1.0 as an integer and the first format does not.
        def strip(value):
            if isinstance(value, list):
                return [strip(v) for v in value]
            if isinstance(value, dict):
                return {k: strip(v) for k, v in value.items()}
            return 1.5 if type(value) is float and value == 1.0 else value

        messages = {
            "type": "wrong type", "missing": "required field is missing",
            "unexpected": "field is not allowed", "enum": "value is not one of the choices",
            "too_small": "number is too small", "too_large": "number is too large",
            "too_short": "value is too short", "too_long": "value is too long",
            "no_match": "value matches no branch",
        }
        rng = random.Random(1150)
        good = bad = 0
        for _ in range(1500):
            definitions = {
                name: {"type": "array", "items": random_schema(rng, 2, True)} for name in "pq"
            }
            schema = random_schema(rng, 3)
            data = strip(fitting_data(rng, schema, definitions, 8) if rng.random() < 0.7
                         else random_data(rng, 3))
            expected = [
                (p[1:].replace("[", "/").replace("]", "").replace(".", "/"), messages[code])
                for p, code in reference(data, schema, definitions)
            ]
            draft = {**as_draft(schema), "definitions": {n: as_draft(s) for n, s in definitions.items()}}
            self.assertEqual(found(data, draft), expected, (data, draft))
            self.assertIs(validate(data, draft), not expected)
            good, bad = good + (not expected), bad + bool(expected)
        self.assertGreater(min(good, bad), 300)


if __name__ == "__main__":
    unittest.main()

"""Tests for w069. They import only public names from the solution module."""

import csv
import io
import random
import unittest
from datetime import date

from solution import (
    infer_schema,
    iter_checked,
    parse_checked,
    parse_columns,
    parse_rows,
    read_quoted_records,
)

SOURCE_TEXT = "col1,col2,col3,col4\nvalue1,value2,value3,value4\n"
TRIPS = (
    "trip_id,city,miles,night\n"
    "1,Phoenix,3.5,true\n"
    "2,Tempe,7\n"
    "3,Mesa,4.1,false,x\n"
    "four,Mesa,2.0,true\n"
    "5,,2.5,maybe\n"
)
TRIP_SCHEMA = {"trip_id": "int", "miles": "float", "night": "bool"}


def kinds(row):
    return [(error.kind, error.column) for error in row.errors]


class CleanTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            parse_rows(SOURCE_TEXT),
            [{"col1": "value1", "col2": "value2", "col3": "value3", "col4": "value4"}],
        )
        self.assertEqual(
            parse_columns(SOURCE_TEXT),
            {"col1": ["value1"], "col2": ["value2"], "col3": ["value3"], "col4": ["value4"]},
        )

    def test_header_only_line_ends_and_empty_fields(self):
        self.assertEqual(parse_rows("a,b"), [])
        self.assertEqual(parse_columns("a,b\n"), {"a": [], "b": []})
        for text in ("a,b\n1,2\n,", "a,b\r\n1,2\r\n,\r\n", "\na,b\n\n1,2\n\n\n,\n\n"):
            self.assertEqual(parse_rows(text), [{"a": "1", "b": "2"}, {"a": "", "b": ""}])
            self.assertEqual(parse_columns(text), {"a": ["1", ""], "b": ["2", ""]})

    def test_wrong_width_is_loud(self):
        for text in ("a,b\n1", "a,b\n1,2,3", "a\n1,2"):
            for function in (parse_rows, parse_columns):
                with self.assertRaises(ValueError):
                    function(text)

    def test_bad_headers(self):
        for text in ("", "\n\n", "a,a\n1,2", "a,\n1,2", "a, ,b\n1,2,3"):
            for function in (parse_rows, parse_columns, parse_checked, infer_schema):
                with self.subTest(text=text, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(text)
            with self.assertRaises(ValueError):
                list(iter_checked(text.split("\n")))


class CheckedTests(unittest.TestCase):
    def test_trips_example(self):
        rows = parse_checked(TRIPS, TRIP_SCHEMA)
        self.assertEqual([r.line_number for r in rows], [2, 3, 4, 5, 6])
        self.assertEqual([r.is_valid for r in rows], [True, False, False, False, False])
        self.assertEqual(
            [kinds(r) for r in rows],
            [
                [],
                [("missing_field", None)],
                [("extra_field", None)],
                [("wrong_type", "trip_id")],
                [("missing_field", "city"), ("wrong_type", "night")],
            ],
        )
        self.assertEqual(
            [r.values for r in rows],
            [
                {"trip_id": 1, "city": "Phoenix", "miles": 3.5, "night": True},
                {},
                {},
                {"trip_id": None, "city": "Mesa", "miles": 2.0, "night": True},
                {"trip_id": 5, "city": None, "miles": 2.5, "night": None},
            ],
        )
        self.assertEqual(rows[2].raw, ("3", "Mesa", "4.1", "false", "x"))
        self.assertTrue(all(e.detail for r in rows for e in r.errors))

    def test_without_schema_every_field_is_text(self):
        rows = parse_checked(TRIPS)
        self.assertEqual([r.is_valid for r in rows], [True, False, False, True, False])
        self.assertEqual(rows[3].values["trip_id"], "four")

    def test_types(self):
        good = {
            "int": [("0", 0), ("-12", -12), ("+7", 7), ("007", 7)],
            "float": [("3", 3.0), ("-2.5", -2.5), (".5", 0.5), ("4.", 4.0), ("1e-3", 0.001)],
            "bool": [("true", True), ("FALSE", False)],
            "date": [("2026-02-28", date(2026, 2, 28))],
            "str": [(" x ", " x "), ("5", "5")],
        }
        bad = {
            "int": ["1.0", "1_000", " 5", "5 ", "\u0665", "--1", "x", "+", "9" * 5000],
            "float": ["nan", "inf", "1e999", "1_0.5", ".", "1e", " 1.5", "\u0665"],
            "bool": ["1", "yes", " true"],
            "date": ["2026-02-30", "20260228", "2026-2-3", "2026-W01-1", "02/28/2026"],
            "str": [],
        }
        for kind, cases in good.items():
            for text, value in cases:
                with self.subTest(kind=kind, text=text):
                    (row,) = parse_checked(f"a,b\n{text},z", {"a": kind})
                    self.assertTrue(row.is_valid)
                    self.assertEqual((row.values["a"], type(row.values["a"])), (value, type(value)))
        for kind, cases in bad.items():
            for text in cases:
                with self.subTest(kind=kind, text=text[:20]):
                    (row,) = parse_checked(f"a,b\n{text},z", {"a": kind})
                    self.assertEqual(kinds(row), [("wrong_type", "a")])
                    self.assertEqual(row.values, {"a": None, "b": "z"})

    def test_bad_schema(self):
        for schema in ({"nope": "int"}, {"city": "integer"}, {"city": None}):
            with self.assertRaises(ValueError):
                parse_checked(TRIPS, schema)
            with self.assertRaises(ValueError):
                list(iter_checked(TRIPS.split("\n"), schema))

    def test_random_damage(self):
        rng = random.Random(69)
        columns = ["id", "name", "price"]
        schema = {"id": "int", "price": "float"}
        for _ in range(200):
            lines, want = [",".join(columns)], []
            for _ in range(rng.randrange(12)):
                if rng.random() < 0.1:
                    lines.append("")
                fields = [str(rng.randrange(100)), rng.choice("abc"), f"{rng.randrange(9)}.5"]
                values = {"id": int(fields[0]), "name": fields[1], "price": float(fields[2])}
                errors = []
                damage = rng.choice(["none", "none", "short", "long", "fields"])
                if damage == "short":
                    fields = fields[: rng.randrange(1, 3)]
                    values, errors = {}, [("missing_field", None)]
                elif damage == "long":
                    fields += ["x"] * rng.randrange(1, 3)
                    values, errors = {}, [("extra_field", None)]
                elif damage == "fields":
                    for i, name in enumerate(columns):
                        if rng.random() < 0.5:
                            fields[i] = rng.choice(["", "?"]) if name != "name" else ""
                            values[name] = None
                            errors.append(("missing_field" if fields[i] == "" else "wrong_type", name))
                lines.append(",".join(fields))
                want.append((len(lines), not errors, errors, values, tuple(fields)))
            text = "\n".join(lines) + rng.choice(["", "\n"])
            rows = parse_checked(text, schema)
            got = [(r.line_number, r.is_valid, kinds(r), r.values, r.raw) for r in rows]
            self.assertEqual(got, want)
            self.assertEqual(list(iter_checked(io.StringIO(text), schema)), rows)
            self.assertEqual(parse_checked(text, schema, quoted=True), rows)
            self.assertEqual(list(iter_checked(text.split("\n"), schema)), rows)


class StreamTests(unittest.TestCase):
    def test_rows_come_before_the_input_ends(self):
        def endless():
            yield "n\n"
            number = 0
            while True:
                yield f"{number}\n"
                number += 1

        rows = iter_checked(endless(), {"n": "int"})
        self.assertEqual([next(rows).values["n"] for _ in range(5)], [0, 1, 2, 3, 4])


class InferTests(unittest.TestCase):
    def test_example(self):
        want = {"trip_id": "int", "city": "str", "miles": "float", "night": "bool"}
        self.assertEqual(infer_schema(TRIPS, 0.6), want)
        # At 0.9, one bad id in three and one bad flag in three are too many.
        self.assertEqual(infer_schema(TRIPS), {**want, "trip_id": "str", "night": "str"})

    def test_columns(self):
        def one(fields, share=0.9):
            return infer_schema("a,b\n" + "".join(f"{f},\n" for f in fields), share)["a"]

        self.assertEqual(one(["1", "2"]), "int")
        self.assertEqual(one(["1"] * 99 + ["2.5"]), "float")
        self.assertEqual(one(["00123", "00456"]), "str")
        self.assertEqual(one(["0", "0.5"]), "float")
        self.assertEqual(one(["2026-01-01", "", ""]), "date")
        self.assertEqual(one(["", ""]), "str")
        self.assertEqual(one([]), "str")
        self.assertEqual(one(["1"] * 9 + ["x"]), "int")
        self.assertEqual(one(["1"] * 8 + ["x"]), "str")
        self.assertEqual(one(["1", "x"], 0.5), "int")
        self.assertEqual(infer_schema("a,b\n1,2\n1,2,x\ny\n"), {"a": "int", "b": "int"})

    def test_bad_share(self):
        for share in (0, -1, 1.1, float("nan")):
            with self.assertRaises(ValueError):
                infer_schema("a\n1", share)


class QuotedTests(unittest.TestCase):
    def test_examples(self):
        text = 'id,note\r\n1,"slow, then stop"\r\n\r\n2,"say ""go"""\r\n3,"two\nlines"\r\n4,"",\r\n""\r\n'
        self.assertEqual(
            read_quoted_records(text),
            [["id", "note"], ["1", "slow, then stop"], ["2", 'say "go"'], ["3", "two\nlines"],
             ["4", "", ""], [""]],
        )
        rows = parse_checked(text, {"id": "int"}, quoted=True)
        self.assertEqual([r.line_number for r in rows], [2, 4, 5, 7, 8])
        self.assertEqual([r.is_valid for r in rows], [True, True, True, False, False])
        self.assertEqual(rows[0].values, {"id": 1, "note": "slow, then stop"})
        # The plain reader cuts the quoted comma and reports the row.
        self.assertEqual(kinds(parse_checked('id,note\n1,"a, b"')[0]), [("extra_field", None)])

    def test_broken_quotes(self):
        for text in ('a\n"x', '"', 'a\n"x"y', 'a\n"x" ,1', 'a\n"x"\ry'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                read_quoted_records(text)
        self.assertEqual(read_quoted_records('a"b,c ""\n'), [['a"b', 'c ""']])

    def test_random_against_the_csv_module(self):
        rng = random.Random(4)
        errors = 0
        for _ in range(4000):
            text = "".join(rng.choice(['"', '"', "a", ",", "\n", "\r\n", " "]) for _ in range(rng.randrange(12)))
            try:
                want = [r for r in csv.reader(io.StringIO(text, newline=""), strict=True) if r]
            except csv.Error:
                errors += 1
                with self.assertRaises(ValueError, msg=repr(text)):
                    read_quoted_records(text)
                continue
            self.assertEqual(read_quoted_records(text), want, repr(text))
        self.assertGreater(errors, 100)


class AdversarialTests(unittest.TestCase):
    def test_other_line_marks_stay_inside_a_field(self):
        # str.splitlines would cut at each of these characters, but only a line feed ends a line.
        for mark in ("\x0b", "\x0c", "\x1c", "\x85", "\u2028", "\r"):
            text = f"a,b\nx{mark}y,1\n"
            with self.subTest(mark=mark):
                self.assertEqual(parse_rows(text), [{"a": f"x{mark}y", "b": "1"}])
                for quoted in (False, True):
                    (row,) = parse_checked(text, {"b": "int"}, quoted)
                    self.assertEqual((row.line_number, row.values), (2, {"a": f"x{mark}y", "b": 1}))

    def test_empty_line_and_empty_quotes_in_one_column(self):
        text = 'n\n1\n\n""\n2'
        rows = parse_checked(text, {"n": "int"}, quoted=True)
        self.assertEqual([(r.line_number, r.is_valid) for r in rows], [(2, True), (4, False), (5, True)])
        self.assertEqual(kinds(rows[1]), [("missing_field", "n")])
        rows = parse_checked(text, {"n": "int"})  # without quotes, the two marks are plain text
        self.assertEqual(kinds(rows[1]), [("wrong_type", "n")])


if __name__ == "__main__":
    unittest.main()

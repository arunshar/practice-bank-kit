"""Tests for o023. SQLite serves as an independent second opinion."""

import random
import sqlite3
import unittest
from functools import cmp_to_key

from solution import Database, TypedDatabase

USERS = [
    {"id": "1", "name": "Alice", "birthday": "1990-05-15"},
    {"id": "2", "name": "Bob", "birthday": "1985-08-20"},
    {"id": "3", "name": "Charlie", "birthday": "1992-03-10"},
]
AGED_USERS = [
    {"id": "1", "name": "Alice", "age": "30", "birthday": "1990-05-15"},
    {"id": "2", "name": "Bob", "age": "25", "birthday": "1985-08-20"},
    {"id": "3", "name": "Charlie", "age": "35", "birthday": "1992-03-10"},
    {"id": "4", "name": "Diana", "age": "28", "birthday": "1995-12-25"},
]
FIFTH_USER = {"id": "5", "name": "Alice", "age": "30", "birthday": "1993-01-01"}


def filled(columns, rows):
    db = Database()
    db.create_table("t", columns)
    for row in rows:
        db.insert("t", row)
    return db


def users(rows=USERS):
    db = Database()
    db.create_table("users", list(rows[0]))
    for row in rows:
        db.insert("users", row)
    return db


class SourceExampleTests(unittest.TestCase):
    """Examples 1 to 7 in question.md. Each call comes from the source."""

    def test_example_1_projection(self):
        self.assertEqual(
            users().query("users", ["id", "name"]),
            [{"id": "1", "name": "Alice"}, {"id": "2", "name": "Bob"}, {"id": "3", "name": "Charlie"}])

    def test_example_2_one_condition(self):
        self.assertEqual(
            users().query("users", ["name", "birthday"], where=lambda row: row["birthday"] > "1990-01-01"),
            [{"name": "Alice", "birthday": "1990-05-15"}, {"name": "Charlie", "birthday": "1992-03-10"}])

    def test_example_3_two_conditions_in_both_designs(self):
        db = users()
        expected = [{"id": "3", "name": "Charlie"}]
        self.assertEqual(
            db.query("users", ["id", "name"],
                     where=lambda row: int(row["id"]) > 1 and row["name"].startswith("C")), expected)
        self.assertEqual(
            db.query("users", ["id", "name"], where=[("id", ">", "1"), ("name", "=", "Charlie")]), expected)

    def test_example_3_on_the_larger_table(self):
        rows = users(AGED_USERS).query(
            "users", ["name", "age"],
            where=lambda row: int(row["age"]) > 28 and row["name"][0] in ["A", "C"])
        self.assertEqual(rows, [{"name": "Alice", "age": "30"}, {"name": "Charlie", "age": "35"}])

    def test_example_4_order_by_one_column(self):
        db = users(AGED_USERS)
        self.assertEqual(
            db.query("users", ["name", "age"], order_by="name"),
            [{"name": "Alice", "age": "30"}, {"name": "Bob", "age": "25"},
             {"name": "Charlie", "age": "35"}, {"name": "Diana", "age": "28"}])
        self.assertEqual(
            db.query("users", ["name", "age"], where=lambda row: int(row["age"]) > 28, order_by="name"),
            [{"name": "Alice", "age": "30"}, {"name": "Charlie", "age": "35"}])

    def test_example_5_order_by_two_columns_descending(self):
        self.assertEqual(
            users().query("users", ["id", "name", "birthday"], order_by=(["name", "birthday"], False)),
            [USERS[2], USERS[1], USERS[0]])

    def test_example_6_age_then_name_descending(self):
        rows = users([*AGED_USERS, FIFTH_USER]).query(
            "users", ["name", "age"], order_by=(["age", "name"], False))
        self.assertEqual([(row["name"], row["age"]) for row in rows],
                         [("Charlie", "35"), ("Alice", "30"), ("Alice", "30"), ("Diana", "28"), ("Bob", "25")])

    def test_example_7_filter_and_sort(self):
        rows = users([*AGED_USERS, FIFTH_USER]).query(
            "users", ["id", "name"], where=lambda row: int(row["age"]) >= 28, order_by=(["name"], True))
        self.assertEqual([(row["id"], row["name"]) for row in rows],
                         [("1", "Alice"), ("5", "Alice"), ("3", "Charlie"), ("4", "Diana")])


class DatabaseTests(unittest.TestCase):
    def test_new_table_and_two_tables(self):
        db = Database()
        self.assertIsNone(db.create_table("t", ["a"]))
        self.assertIsNone(db.create_table("u", ["a", "b"]))
        self.assertIsNone(db.insert("u", {"a": 1, "b": 2}))
        self.assertEqual(db.query("t", ["a"]), [])
        self.assertEqual(db.query("u", ["b"]), [{"b": 2}])

    def test_bad_tables(self):
        db = Database()
        db.create_table("t", ["a"])
        db.insert("t", {"a": 1})
        for name, columns in [("t", ["b"]), ("u", []), ("u", ["a", "a"])]:
            with self.subTest(name=name, columns=columns), self.assertRaises(ValueError):
                db.create_table(name, columns)
        self.assertEqual(db.query("t", ["a"]), [{"a": 1}])
        for call in (lambda: db.query("u", ["a"]), lambda: db.query("u", []),
                     lambda: db.insert("u", {"a": 1}), lambda: db.insert("u", {}),
                     lambda: db.query_mixed_order("u", ["a"])):
            with self.assertRaises(ValueError):
                call()

    def test_unknown_columns_fail_on_an_empty_table(self):
        db = Database()
        db.create_table("t", ["a"])
        for kwargs in ({"columns": ["b"]}, {"columns": ["a", "A"]},
                       {"columns": ["a"], "where": [("b", "=", 1)]},
                       {"columns": ["a"], "where": [("a", "=", 1), ("b", "=", 1)]},
                       {"columns": ["a"], "where": [("a", "==", 1)]},
                       {"columns": ["a"], "where": [("a", "", 1)]},
                       {"columns": ["a"], "order_by": "b"},
                       {"columns": ["a"], "order_by": (["a", "b"], True)}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                db.query("t", **kwargs)
        with self.assertRaises(ValueError):
            db.query_mixed_order("t", ["a"], order_by=[("a", True), ("b", True)])
        with self.assertRaises(ValueError):
            db.query_mixed_order("t", ["b"])

    def test_bad_row_changes_nothing(self):
        db = users()
        with self.assertRaises(ValueError):
            db.insert("users", {"id": "4", "nope": 1})
        self.assertEqual(db.query("users", ["id", "name", "birthday"]), USERS)

    def test_missing_column_holds_none(self):
        db = filled(["a", "b"], [{"b": "x"}, {}])
        self.assertEqual(db.query("t", ["a", "b"]), [{"a": None, "b": "x"}, {"a": None, "b": None}])

    def test_changes_outside_do_not_reach_the_table(self):
        db = Database()
        columns, row = ["a", "b"], {"a": 1, "b": 2}
        db.create_table("t", columns)
        columns.append("c")
        db.insert("t", row)
        row["a"] = 9
        result = db.query("t", ["a", "b"])
        result[0]["b"] = 9
        result.clear()
        self.assertEqual(db.query("t", ["a", "b"]), [{"a": 1, "b": 2}])
        with self.assertRaises(ValueError):
            db.query("t", ["c"])

    def test_sorting_does_not_change_the_stored_order(self):
        db = filled(["a"], [{"a": 3}, {"a": 1}, {"a": 2}])
        db.query("t", ["a"], order_by="a")
        db.query_mixed_order("t", ["a"], order_by=[("a", False)])
        self.assertEqual(db.query("t", ["a"]), [{"a": 3}, {"a": 1}, {"a": 2}])

    def test_projection_edges(self):
        db = users()
        self.assertEqual(db.query("users", ["name"])[1], {"name": "Bob"})
        self.assertEqual(db.query("users", []), [{}, {}, {}])
        self.assertEqual(db.query("users", ["id", "id"])[0], {"id": "1"})

    def test_filter_edges(self):
        db = users()
        everyone = db.query("users", ["id"])
        self.assertEqual(db.query("users", ["id"], where=None, order_by=None), everyone)
        self.assertEqual(db.query("users", ["id"], where=[]), everyone)
        self.assertEqual(db.query("users", ["id"], where=lambda row: False), [])
        self.assertEqual(db.query("users", ["id"], where=[("name", "=", "Zoe")]), [])
        self.assertEqual(db.query("users", ["id"], where=lambda row: row["name"] == "Alice"), [{"id": "1"}])
        # The filter may use a column that the result leaves out.
        self.assertEqual(db.query("users", ["id"], where=[("birthday", "<", "1990-01-01")]), [{"id": "2"}])

    def test_error_inside_the_filter_function_passes_through(self):
        with self.assertRaises(KeyError):
            users().query("users", ["id"], where=lambda row: row["nope"] == 1)

    def test_each_operator_at_the_boundary(self):
        db = filled(["a"], [{"a": 1}, {"a": 2}, {"a": 3}])
        expected = {"=": [2], "!=": [1, 3], "<": [1], "<=": [1, 2], ">": [3], ">=": [2, 3]}
        for symbol, values in expected.items():
            with self.subTest(symbol=symbol):
                self.assertEqual(db.query("t", ["a"], where=[("a", symbol, 2)]), [{"a": v} for v in values])

    def test_none_never_passes_a_rule(self):
        db = filled(["a"], [{"a": None}, {"a": 1}])
        for symbol in ("=", "!=", "<", "<=", ">", ">="):
            with self.subTest(symbol=symbol):
                self.assertEqual(db.query("t", ["a"], where=[("a", symbol, None)]), [])
        self.assertEqual(db.query("t", ["a"], where=[("a", "!=", 2)]), [{"a": 1}])
        self.assertEqual(db.query("t", ["a"], where=lambda row: row["a"] is None), [{"a": None}])

    def test_text_and_numbers_sort_differently(self):
        values = ["10", "9", "1"]
        db = filled(["s", "n"], [{"s": v, "n": int(v)} for v in values])
        self.assertEqual([r["s"] for r in db.query("t", ["s"], order_by="s")], ["1", "10", "9"])
        self.assertEqual([r["n"] for r in db.query("t", ["n"], order_by="n")], [1, 9, 10])
        self.assertEqual(db.query("t", ["s"], where=[("s", ">", "5")]), [{"s": "9"}])
        self.assertEqual(db.query("t", ["n"], where=[("n", ">", 5)]), [{"n": 10}, {"n": 9}])

    def test_text_against_number(self):
        db = filled(["a"], [{"a": "1"}, {"a": 1}])
        self.assertEqual(db.query("t", ["a"], where=[("a", "=", 1)]), [{"a": 1}])
        for call in (lambda: db.query("t", ["a"], where=[("a", ">", 1)]),
                     lambda: db.query("t", ["a"], order_by="a")):
            with self.assertRaises(TypeError):
                call()

    def test_ties_keep_insertion_order_in_both_directions(self):
        db = filled(["k", "i"], [{"k": k, "i": i} for i, k in enumerate("abab")])
        self.assertEqual([r["i"] for r in db.query("t", ["i"], order_by=(["k"], True))], [0, 2, 1, 3])
        self.assertEqual([r["i"] for r in db.query("t", ["i"], order_by=(["k"], False))], [1, 3, 0, 2])
        self.assertEqual([r["i"] for r in db.query("t", ["i"], order_by=([], False))], [0, 1, 2, 3])
        self.assertEqual([r["i"] for r in db.query_mixed_order("t", ["i"], order_by=[("k", False)])],
                         [1, 3, 0, 2])

    def test_two_letter_sort_column_is_not_a_pair(self):
        # "id" can be unpacked into two parts, so a careless check reads it as a pair.
        db = filled(["id", "i", "d"], [{"id": 2, "i": 0, "d": 0}, {"id": 1, "i": 1, "d": 1}])
        self.assertEqual(db.query("t", ["id"], order_by="id"), [{"id": 1}, {"id": 2}])
        self.assertEqual(db.query("t", ["id"], order_by=(["id"], False)), [{"id": 2}, {"id": 1}])

    def test_none_is_smallest(self):
        db = filled(["a"], [{"a": 2}, {"a": None}, {"a": 1}])
        self.assertEqual([r["a"] for r in db.query("t", ["a"], order_by="a")], [None, 1, 2])
        self.assertEqual([r["a"] for r in db.query("t", ["a"], order_by=(["a"], False))], [2, 1, None])

    def test_example_8_mixed_directions(self):
        db = users([*AGED_USERS, FIFTH_USER])
        rows = db.query_mixed_order("users", ["id"], order_by=[("age", False), ("birthday", False)])
        self.assertEqual([row["id"] for row in rows], ["3", "5", "1", "4", "2"])
        rows = db.query_mixed_order("users", ["id"], order_by=[("age", False), ("name", True)])
        self.assertEqual([row["id"] for row in rows], ["3", "1", "5", "4", "2"])
        rows = db.query_mixed_order("users", ["id"], [("age", "<", "35")], [("name", True), ("birthday", False)])
        self.assertEqual([row["id"] for row in rows], ["5", "1", "2", "4"])
        self.assertEqual(db.query_mixed_order("users", ["id"]), db.query("users", ["id"]))

    def test_many_rows(self):
        db = filled(["id", "group"], [{"id": i, "group": i % 7} for i in range(20_000)])
        rows = db.query("t", ["id"], where=[("group", "=", 3), ("id", ">=", 19_000)],
                        order_by=(["group", "id"], False))
        self.assertEqual([r["id"] for r in rows], [i for i in range(19_999, 18_999, -1) if i % 7 == 3])


PEOPLE = [("name", "text"), ("team", "text"), ("age", "int")]
ROWS = [
    ("Ana", "core", 31),
    ("Bo", "infra", 25),
    ("Cy", "core", 25),
    ("Di", "infra", None),
    ("Ed", "core", 40),
]


def people():
    db = TypedDatabase()
    db.create_table("people", PEOPLE)
    for name, team, age in ROWS:
        db.insert("people", {"name": name, "team": team, "age": age})
    return db


class TypedCreateAndInsertTests(unittest.TestCase):
    def test_new_table_is_empty(self):
        db = TypedDatabase()
        self.assertIsNone(db.create_table("t", [("a", "int")]))
        self.assertEqual(db.select("t"), [])

    def test_bad_tables(self):
        db = TypedDatabase()
        db.create_table("t", [("a", "int")])
        for name, columns in [
            ("t", [("a", "int")]),
            ("", [("a", "int")]),
            (None, [("a", "int")]),
            ("u", []),
            ("u", [("a", "int"), ("a", "text")]),
            ("u", [("a", "float")]),
            ("u", [("", "int")]),
        ]:
            with self.subTest(name=name, columns=columns), self.assertRaises(ValueError):
                db.create_table(name, columns)
        with self.assertRaises(ValueError):
            db.select("u")

    def test_missing_column_becomes_null(self):
        db = TypedDatabase()
        db.create_table("t", [("a", "int"), ("b", "text")])
        db.insert("t", {"b": "x"})
        db.insert("t", {})
        self.assertEqual(db.select("t"), [(None, "x"), (None, None)])

    def test_bad_rows_change_nothing(self):
        db = people()
        for row in [{"nope": 1}, {"age": "31"}, {"name": 5}, {"age": True}, {"age": 1.0},
                    {"name": "Flo", "age": "x"}]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                db.insert("people", row)
        self.assertEqual(db.select("people"), ROWS)
        with self.assertRaises(ValueError):
            db.insert("nobody", {})

    def test_later_change_to_input_is_not_seen(self):
        db = TypedDatabase()
        db.create_table("t", [("a", "int")])
        row = {"a": 1}
        db.insert("t", row)
        row["a"] = 2
        db.select("t").clear()
        self.assertEqual(db.select("t"), [(1,)])

    def test_duplicate_rows_are_kept(self):
        db = TypedDatabase()
        db.create_table("t", [("a", "int")])
        db.insert("t", {"a": 1})
        db.insert("t", {"a": 1})
        self.assertEqual(db.select("t"), [(1,), (1,)])


class TypedSelectTests(unittest.TestCase):
    def test_example_9_projection(self):
        self.assertEqual(people().select("people", ["age", "name"]),
                         [(31, "Ana"), (25, "Bo"), (25, "Cy"), (None, "Di"), (40, "Ed")])

    def test_projection_edges(self):
        db = people()
        self.assertEqual(db.select("people", ["name", "name"])[0], ("Ana", "Ana"))
        for columns in ([], ["nope"], ["name", "Age"]):
            with self.subTest(columns=columns), self.assertRaises(ValueError):
                db.select("people", columns)

    def test_example_9_where(self):
        db = people()
        self.assertEqual(db.select("people", ["name"], [("team", "=", "core"), ("age", ">", 25)]),
                         [("Ana",), ("Ed",)])
        self.assertEqual(db.select("people", ["name"], [("age", "!=", 25)]), [("Ana",), ("Ed",)])

    def test_each_operator_at_the_boundary(self):
        db = TypedDatabase()
        db.create_table("t", [("a", "int")])
        for a in (1, 2, 3):
            db.insert("t", {"a": a})
        expected = {"=": [2], "!=": [1, 3], "<": [1], "<=": [1, 2], ">": [3], ">=": [2, 3]}
        for indexed in (False, True):
            if indexed:
                db.create_index("t", "a")
            for op, values in expected.items():
                with self.subTest(op=op, indexed=indexed):
                    self.assertEqual(db.select("t", where=[("a", op, 2)]), [(v,) for v in values])

    def test_null_matches_no_condition(self):
        db = people()
        for op in ("=", "!=", "<", "<=", ">", ">="):
            with self.subTest(op=op):
                self.assertEqual(db.select("people", where=[("age", op, None)]), [])

    def test_bad_conditions_fail_on_an_empty_table(self):
        db = TypedDatabase()
        db.create_table("t", [("a", "int")])
        for condition in [("b", "=", 1), ("a", "==", 1), ("a", "=", "1"), ("a", "=", True)]:
            with self.subTest(condition=condition), self.assertRaises(ValueError):
                db.select("t", where=[condition])

    def test_example_9_order_by(self):
        db = people()
        self.assertEqual(db.select("people", ["name"], order_by=[("age", "desc"), ("name", "asc")]),
                         [("Ed",), ("Ana",), ("Bo",), ("Cy",), ("Di",)])
        self.assertEqual(db.select("people", ["name"], order_by=[("team", "asc"), ("age", "desc")]),
                         [("Ed",), ("Ana",), ("Cy",), ("Bo",), ("Di",)])

    def test_nulls_first_ascending_last_descending(self):
        db = people()
        self.assertEqual(db.select("people", ["age"], order_by=[("age", "asc")])[0], (None,))
        self.assertEqual(db.select("people", ["age"], order_by=[("age", "desc")])[-1], (None,))

    def test_ties_keep_insertion_order_in_both_directions(self):
        db = people()
        for direction in ("asc", "desc"):
            for limit in (None, 5):
                with self.subTest(direction=direction, limit=limit):
                    rows = db.select("people", ["name"], [("age", "=", 25)], [("age", direction)], limit)
                    self.assertEqual(rows, [("Bo",), ("Cy",)])

    def test_text_order_is_by_code_point(self):
        db = TypedDatabase()
        db.create_table("t", [("s", "text")])
        for s in ("b", "", "a", "B", "é", "10", "9"):
            db.insert("t", {"s": s})
        self.assertEqual([s for s, in db.select("t", order_by=[("s", "asc")])],
                         ["", "10", "9", "B", "a", "b", "é"])

    def test_bad_order(self):
        for item in [("nope", "asc"), ("age", "up"), ("age", "DESC")]:
            with self.subTest(item=item), self.assertRaises(ValueError):
                people().select("people", order_by=[item])


class TypedLimitTests(unittest.TestCase):
    def test_limit(self):
        db = people()
        order = [("age", "desc")]
        self.assertEqual(db.select("people", ["name"], order_by=order, limit=2), [("Ed",), ("Ana",)])
        self.assertEqual(db.select("people", ["name"], order_by=order, limit=3),
                         [("Ed",), ("Ana",), ("Bo",)])
        self.assertEqual(db.select("people", ["name"], limit=2), [("Ana",), ("Bo",)])
        self.assertEqual(len(db.select("people", limit=99)), 5)
        self.assertEqual(db.select("people", limit=0), [])
        self.assertEqual(db.select("people", order_by=order, limit=0), [])

    def test_huge_limit_returns_every_row(self):
        db = people()
        for limit in (5, 6, 2**63, 10**30):
            for order in ([], [("age", "asc"), ("name", "desc")]):
                with self.subTest(limit=limit, order=order):
                    self.assertEqual(db.select("people", order_by=order, limit=limit),
                                     db.select("people", order_by=order))
        self.assertEqual(len(db.execute(f"SELECT name FROM people LIMIT {10**30}")), 5)

    def test_bad_limit(self):
        for limit in (-1, 1.5, True, "2"):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                people().select("people", limit=limit)


class IndexTests(unittest.TestCase):
    def test_example_10_fewer_rows_are_examined(self):
        db = TypedDatabase()
        db.create_table("t", [("a", "int"), ("b", "int")])
        for i in range(1000):
            db.insert("t", {"a": i % 100, "b": i})
        where = [("a", "=", 7), ("b", "<", 300)]
        before = db.select("t", ["b"], where)
        self.assertEqual(before, [(7,), (107,), (207,)])
        self.assertEqual(db.rows_examined(), 1000)
        db.create_index("t", "a")
        self.assertEqual(db.select("t", ["b"], where), before)
        self.assertEqual(db.rows_examined(), 10)
        db.create_index("t", "b")
        self.assertEqual(db.select("t", ["b"], [("a", "=", 7), ("b", "<", 5)]), [])
        self.assertEqual(db.rows_examined(), 5)

    def test_limit_can_stop_early(self):
        db = people()
        db.select("people", limit=2)
        self.assertEqual(db.rows_examined(), 2)
        db.select("people", limit=0)
        self.assertEqual(db.rows_examined(), 0)
        db.select("people", order_by=[("age", "asc")], limit=2)
        self.assertEqual(db.rows_examined(), 5)
        db.aggregate("people", "count", None, [("age", "=", 25)])
        self.assertEqual(db.rows_examined(), 5)

    def test_index_examines_only_the_matching_values(self):
        db = TypedDatabase()
        db.create_table("t", [("a", "int")])
        for a in (1, 2, 2, 3, 3, 3, None):
            db.insert("t", {"a": a})
        db.create_index("t", "a")
        for op, count in {"=": 2, "<": 1, "<=": 3, ">": 3, ">=": 5, "!=": 7}.items():
            with self.subTest(op=op):
                db.select("t", where=[("a", op, 2)])
                self.assertEqual(db.rows_examined(), count)

    def test_result_order_does_not_change(self):
        db = TypedDatabase()
        db.create_table("t", [("a", "int")])
        for a in (3, 1, 2):
            db.insert("t", {"a": a})
        db.create_index("t", "a")
        self.assertEqual(db.select("t", where=[("a", ">=", 1)]), [(3,), (1,), (2,)])

    def test_bad_index(self):
        db = people()
        db.create_index("people", "age")
        for table, column in [("people", "age"), ("people", "nope"), ("nope", "age")]:
            with self.subTest(table=table, column=column), self.assertRaises(ValueError):
                db.create_index(table, column)


class UnhashableArgumentTests(unittest.TestCase):
    def test_a_list_in_place_of_a_name_is_a_value_error(self):
        db = people()
        for call in (
            lambda: db.select(["people"]),
            lambda: db.select("people", [["name"]]),
            lambda: db.select("people", where=[("age", ["="], 1)]),
            lambda: db.select("people", order_by=[(["age"], "asc")]),
            lambda: db.create_table("t", [("a", ["int"])]),
        ):
            with self.assertRaises(ValueError):
                call()


class AggregateTests(unittest.TestCase):
    def test_example_11(self):
        db = people()
        self.assertEqual(db.aggregate("people", "count"), 5)
        self.assertEqual(db.aggregate("people", "count", "age"), 4)
        self.assertEqual(db.aggregate("people", "sum", "age"), 121)
        self.assertEqual(db.aggregate("people", "avg", "age"), 30.25)
        self.assertEqual(db.aggregate("people", "min", "name"), "Ana")
        self.assertEqual(db.aggregate("people", "max", "age", [("team", "=", "infra")]), 25)
        self.assertEqual(db.aggregate_by("people", "team", "avg", "age"), [("core", 32.0), ("infra", 25.0)])

    def test_no_values(self):
        db = people()
        nobody = [("age", ">", 100)]
        self.assertEqual(db.aggregate("people", "count", None, nobody), 0)
        for function in ("sum", "avg", "min", "max"):
            self.assertIsNone(db.aggregate("people", function, "age", nobody))
        self.assertEqual(db.aggregate_by("people", "team", "count", None, nobody), [])

    def test_null_group_and_all_null_values(self):
        db = people()
        self.assertEqual(db.aggregate_by("people", "age", "count"), [(None, 1), (25, 2), (31, 1), (40, 1)])
        self.assertEqual(db.aggregate_by("people", "name", "sum", "age")[3], ("Di", None))
        self.assertEqual(db.aggregate_by("people", "name", "count", "age")[3], ("Di", 0))

    def test_bad_aggregates(self):
        db = people()
        for args in [("median", "age"), ("sum",), ("sum", "name"), ("avg", "name"), ("min", "nope")]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    db.aggregate("people", *args)
                with self.assertRaises(ValueError):
                    db.aggregate_by("people", "team", *args)
        with self.assertRaises(ValueError):
            db.aggregate_by("people", "nope", "count")


class WriteTests(unittest.TestCase):
    def test_example_12(self):
        db = people()
        db.create_index("people", "age")
        self.assertEqual(db.update("people", {"age": 26}, [("age", "=", 25)]), 2)
        self.assertEqual(db.select("people", ["name"], [("age", "=", 26)]), [("Bo",), ("Cy",)])
        self.assertEqual(db.select("people", ["name"], [("age", "=", 25)]), [])
        self.assertEqual(db.delete("people", [("team", "=", "core")]), 3)
        self.assertEqual(db.select("people", ["name"]), [("Bo",), ("Di",)])
        self.assertEqual(db.select("people", ["name"], [("age", ">", 0)]), [("Bo",)])

    def test_index_with_equal_values_loses_only_the_written_row(self):
        db = TypedDatabase()
        db.create_table("t", [("a", "int"), ("b", "int")])
        db.create_index("t", "a")
        for b in range(4):
            db.insert("t", {"a": 0, "b": b})
        db.update("t", {"a": -1}, [("b", "=", 2)])
        db.delete("t", [("b", "=", 0)])
        self.assertEqual(db.select("t", ["b"], [("a", "=", 0)]), [(1,), (3,)])
        self.assertEqual(db.select("t", ["b"], [("a", "<=", 0)]), [(1,), (2,), (3,)])
        self.assertEqual(db.update("t", {"a": None}, [("a", "<", 0)]), 1)
        self.assertEqual(db.select("t", ["b"], [("a", "<", 0)]), [])

    def test_everything_and_nothing(self):
        db = people()
        self.assertEqual(db.update("people", {"age": None}), 5)
        self.assertEqual(db.delete("people", [("age", "=", 1)]), 0)
        self.assertEqual(db.delete("people"), 5)
        self.assertEqual(db.select("people"), [])

    def test_bad_update_changes_nothing(self):
        db = people()
        for changes in ({}, {"nope": 1}, {"age": "x"}, {"team": "x", "age": "x"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                db.update("people", changes)
        with self.assertRaises(ValueError):
            db.delete("people", [("nope", "=", 1)])
        self.assertEqual(db.select("people"), ROWS)


class SqlTextTests(unittest.TestCase):
    def test_example_13(self):
        db = TypedDatabase()
        self.assertIsNone(db.execute("CREATE TABLE pets (name TEXT, age INT);"))
        self.assertIsNone(db.execute("INSERT INTO pets VALUES ('O''Neil', 3)"))
        self.assertIsNone(db.execute("insert into pets (age, name) values (-2, 'x;y')"))
        self.assertIsNone(db.execute("INSERT INTO pets (name) VALUES ('Zed')"))
        self.assertEqual(db.execute("SELECT * FROM pets"), [("O'Neil", 3), ("x;y", -2), ("Zed", None)])
        self.assertEqual(
            db.execute("SELECT name FROM pets\nWHERE age>=-2 AND name<>'Zed' ORDER BY age DESC, name LIMIT 1"),
            [("O'Neil",)])
        self.assertEqual(db.execute("SELECT name FROM pets ORDER BY age"), [("Zed",), ("x;y",), ("O'Neil",)])
        self.assertEqual(db.execute("SELECT name FROM pets WHERE age = NULL"), [])

    def test_bad_text(self):
        db = people()
        for sql in [
            "", ";", "people", "DROP TABLE people", "SELECT FROM people", "SELECT name people",
            "SELECT name, FROM people", "SELECT name FROM people WHERE", "SELECT name FROM people WHERE age",
            "SELECT name FROM people WHERE age = 1 OR age = 2", "SELECT name FROM people WHERE name = 'x",
            "SELECT name FROM people LIMIT -1", "SELECT name FROM people LIMIT 'a'",
            "SELECT name FROM people LIMIT NULL", "SELECT name FROM people ORDER age",
            "SELECT name FROM people; SELECT name FROM people", "SELECT name FROM people extra",
            "SELECT name FROM people WHERE age = 12abc", "SELECT name FROM people WHERE age = \u0663",
            "SELECT Name FROM people", "SELECT name FROM people WHERE age ( 1", "INSERT INTO people VALUES (1)",
            "INSERT INTO people (name, name) VALUES ('a', 'b')", "INSERT INTO nope VALUES (1)",
            "CREATE TABLE people (a INT)", "CREATE TABLE t (a FLOAT)", "CREATE TABLE t ()", "SELECT name FROM $",
        ]:
            with self.subTest(sql=sql), self.assertRaises(ValueError):
                db.execute(sql)
        self.assertEqual(db.select("people"), ROWS)


COLUMNS = ["a", "b", "s"]
OPS = ["=", "!=", "<", "<=", ">", ">="]


def random_value(rng, column):
    if rng.random() < 0.15:
        return None
    return rng.choice(["", "x", "y", "Z", "é"]) if column == "s" else rng.randint(-3, 3)


def random_where(rng):
    where = []
    for _ in range(rng.randint(0, 3)):
        column = rng.choice(COLUMNS)
        where.append((column, rng.choice(OPS), random_value(rng, column)))
    return where


def slow_match(row, where):
    for column, op, value in where:
        cell = row[column]
        if cell is None or value is None:
            return False
        less, equal = cell < value, cell == value
        if not {"=": equal, "!=": not equal, "<": less, "<=": less or equal,
                ">": not (less or equal), ">=": not less}[op]:
            return False
    return True


def slow_select(rows, columns, where, order_by, limit):
    def compare(left, right):
        for column, direction in order_by:
            x, y = left[column], right[column]
            if x == y:
                continue
            sign = -1 if x is None or (y is not None and x < y) else 1
            return sign if direction == "asc" else -sign
        return left["id"] - right["id"]

    found = sorted((r for r in rows if slow_match(r, where)), key=cmp_to_key(compare))
    return [tuple(r[c] for c in columns) for r in found][:limit]


def sql_where(where):
    if not where:
        return "", []
    return " WHERE " + " AND ".join(f"{c} {op} ?" for c, op, _ in where), [v for _, _, v in where]


class RandomTests(unittest.TestCase):
    def test_against_brute_force_and_sqlite(self):
        rng = random.Random(230)
        for _ in range(150):
            rows = [{c: random_value(rng, c) for c in COLUMNS} for _ in range(rng.randint(0, 12))]
            db = filled(COLUMNS, rows)
            lite = sqlite3.connect(":memory:")
            lite.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, a INTEGER, b INTEGER, s TEXT)")
            numbered = [{**row, "id": i} for i, row in enumerate(rows)]
            lite.executemany("INSERT INTO t VALUES (:id, :a, :b, :s)", numbered)
            for _ in range(12):
                columns = rng.sample(COLUMNS, rng.randint(1, 3))
                where = random_where(rng)
                pairs = [(c, rng.random() < 0.5) for c in rng.sample(COLUMNS, rng.randint(0, 3))]
                clause, params = sql_where(where)

                def both(order):
                    """The answer from the brute force, which must agree with SQLite."""
                    named = [(c, "asc" if up else "desc") for c, up in order]
                    slow = slow_select(numbered, columns, where, named, None)
                    keys = ", ".join([f"{c} {d}" for c, d in named] + ["id"])
                    sql = f"SELECT {', '.join(columns)} FROM t{clause} ORDER BY {keys}"
                    self.assertEqual(lite.execute(sql, params).fetchall(), slow)
                    return [dict(zip(columns, row)) for row in slow]

                expected = both(pairs)
                self.assertEqual(db.query_mixed_order("t", columns, where, pairs), expected)
                one_way = bool(pairs) and pairs[0][1]
                names = [c for c, _ in pairs]
                expected = both([(c, one_way) for c in names])
                self.assertEqual(db.query("t", columns, where, (names, one_way)), expected)
                self.assertEqual(
                    db.query("t", columns, lambda row: slow_match(row, where), (names, one_way)), expected)
                if names:
                    self.assertEqual(db.query("t", columns, where, names[0]), both([(names[0], True)]))
            lite.close()


class TypedRandomTests(unittest.TestCase):
    def test_against_brute_force_and_sqlite(self):
        rng = random.Random(23)
        for _ in range(60):
            db = TypedDatabase()
            db.create_table("t", [("a", "int"), ("b", "int"), ("s", "text")])
            lite = sqlite3.connect(":memory:")
            lite.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, a INTEGER, b INTEGER, s TEXT)")
            rows, next_id, indexed = [], 0, set()
            for _ in range(70):
                action = rng.random()
                where = random_where(rng)
                clause, params = sql_where(where)
                if action < 0.45:
                    row = {c: random_value(rng, c) for c in COLUMNS}
                    db.insert("t", row)
                    rows.append({**row, "id": next_id})
                    lite.execute("INSERT INTO t VALUES (?, ?, ?, ?)", (next_id, *row.values()))
                    next_id += 1
                elif action < 0.5:
                    column = rng.choice(COLUMNS)
                    if column not in indexed:
                        indexed.add(column)
                        db.create_index("t", column)
                elif action < 0.55:
                    kept = [r for r in rows if not slow_match(r, where)]
                    self.assertEqual(db.delete("t", where), len(rows) - len(kept))
                    rows = kept
                    lite.execute("DELETE FROM t" + clause, params)
                elif action < 0.62:
                    column = rng.choice(COLUMNS)
                    value = random_value(rng, column)
                    hit = [r for r in rows if slow_match(r, where)]
                    self.assertEqual(db.update("t", {column: value}, where), len(hit))
                    for r in hit:
                        r[column] = value
                    lite.execute(f"UPDATE t SET {column} = ?{clause}", [value, *params])
                elif action < 0.72:
                    function = rng.choice(["count", "sum", "min", "max", "avg"])
                    column, group = rng.choice(["a", "b"]), rng.choice(COLUMNS)
                    self.assertEqual(
                        db.aggregate("t", function, column, where),
                        lite.execute(f"SELECT {function}({column}) FROM t{clause}", params).fetchone()[0])
                    self.assertEqual(
                        db.aggregate_by("t", group, function, column, where),
                        lite.execute(f"SELECT {group}, {function}({column}) FROM t{clause} "
                                     f"GROUP BY {group} ORDER BY {group}", params).fetchall())
                else:
                    columns = [rng.choice(COLUMNS) for _ in range(rng.randint(1, 3))]
                    order = [(rng.choice(COLUMNS), rng.choice(["asc", "desc"])) for _ in range(rng.randint(0, 3))]
                    limit = rng.choice([None, 0, 1, 3, 100])
                    got = db.select("t", columns, where, order, limit)
                    self.assertEqual(got, slow_select(rows, columns, where, order, limit))
                    keys = ", ".join([f"{c} {d}" for c, d in order] + ["id"])
                    query = f"SELECT {', '.join(columns)} FROM t{clause} ORDER BY {keys} LIMIT ?"
                    self.assertEqual(
                        got, lite.execute(query, [*params, -1 if limit is None else limit]).fetchall())
            lite.close()


if __name__ == "__main__":
    unittest.main()

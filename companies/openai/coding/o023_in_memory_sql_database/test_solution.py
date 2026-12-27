"""Tests for o023. SQLite serves as an independent second opinion."""

import random
import sqlite3
import unittest
from functools import cmp_to_key

from solution import Database

PEOPLE = [("name", "text"), ("team", "text"), ("age", "int")]
ROWS = [
    ("Ana", "core", 31),
    ("Bo", "infra", 25),
    ("Cy", "core", 25),
    ("Di", "infra", None),
    ("Ed", "core", 40),
]


def people():
    db = Database()
    db.create_table("people", PEOPLE)
    for name, team, age in ROWS:
        db.insert("people", {"name": name, "team": team, "age": age})
    return db


class CreateAndInsertTests(unittest.TestCase):
    def test_new_table_is_empty(self):
        db = Database()
        self.assertIsNone(db.create_table("t", [("a", "int")]))
        self.assertEqual(db.select("t"), [])

    def test_bad_tables(self):
        db = Database()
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
        db = Database()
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
        db = Database()
        db.create_table("t", [("a", "int")])
        row = {"a": 1}
        db.insert("t", row)
        row["a"] = 2
        db.select("t").clear()
        self.assertEqual(db.select("t"), [(1,)])

    def test_duplicate_rows_are_kept(self):
        db = Database()
        db.create_table("t", [("a", "int")])
        db.insert("t", {"a": 1})
        db.insert("t", {"a": 1})
        self.assertEqual(db.select("t"), [(1,), (1,)])


class SelectTests(unittest.TestCase):
    def test_example_1_projection(self):
        self.assertEqual(people().select("people", ["age", "name"]),
                         [(31, "Ana"), (25, "Bo"), (25, "Cy"), (None, "Di"), (40, "Ed")])

    def test_projection_edges(self):
        db = people()
        self.assertEqual(db.select("people", ["name", "name"])[0], ("Ana", "Ana"))
        for columns in ([], ["nope"], ["name", "Age"]):
            with self.subTest(columns=columns), self.assertRaises(ValueError):
                db.select("people", columns)

    def test_example_2_where(self):
        db = people()
        self.assertEqual(db.select("people", ["name"], [("team", "=", "core"), ("age", ">", 25)]),
                         [("Ana",), ("Ed",)])
        self.assertEqual(db.select("people", ["name"], [("age", "!=", 25)]), [("Ana",), ("Ed",)])

    def test_each_operator_at_the_boundary(self):
        db = Database()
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
        db = Database()
        db.create_table("t", [("a", "int")])
        for condition in [("b", "=", 1), ("a", "==", 1), ("a", "=", "1"), ("a", "=", True)]:
            with self.subTest(condition=condition), self.assertRaises(ValueError):
                db.select("t", where=[condition])

    def test_example_3_order_by(self):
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
        db = Database()
        db.create_table("t", [("s", "text")])
        for s in ("b", "", "a", "B", "é", "10", "9"):
            db.insert("t", {"s": s})
        self.assertEqual([s for s, in db.select("t", order_by=[("s", "asc")])],
                         ["", "10", "9", "B", "a", "b", "é"])

    def test_bad_order(self):
        for item in [("nope", "asc"), ("age", "up"), ("age", "DESC")]:
            with self.subTest(item=item), self.assertRaises(ValueError):
                people().select("people", order_by=[item])


class LimitTests(unittest.TestCase):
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
    def test_example_4_fewer_rows_are_examined(self):
        db = Database()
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
        db = Database()
        db.create_table("t", [("a", "int")])
        for a in (1, 2, 2, 3, 3, 3, None):
            db.insert("t", {"a": a})
        db.create_index("t", "a")
        for op, count in {"=": 2, "<": 1, "<=": 3, ">": 3, ">=": 5, "!=": 7}.items():
            with self.subTest(op=op):
                db.select("t", where=[("a", op, 2)])
                self.assertEqual(db.rows_examined(), count)

    def test_result_order_does_not_change(self):
        db = Database()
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
    def test_example_5(self):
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
    def test_example_6(self):
        db = people()
        db.create_index("people", "age")
        self.assertEqual(db.update("people", {"age": 26}, [("age", "=", 25)]), 2)
        self.assertEqual(db.select("people", ["name"], [("age", "=", 26)]), [("Bo",), ("Cy",)])
        self.assertEqual(db.select("people", ["name"], [("age", "=", 25)]), [])
        self.assertEqual(db.delete("people", [("team", "=", "core")]), 3)
        self.assertEqual(db.select("people", ["name"]), [("Bo",), ("Di",)])
        self.assertEqual(db.select("people", ["name"], [("age", ">", 0)]), [("Bo",)])

    def test_index_with_equal_values_loses_only_the_written_row(self):
        db = Database()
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
    def test_example_7(self):
        db = Database()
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
        rng = random.Random(23)
        for _ in range(60):
            db = Database()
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

import random
import sqlite3
import time
import unittest

from solution import MAX_DEPTH, Database

LISTINGS = [
    (1, "Paris", 120.0, 4),
    (2, "Rome", 80.0, 2),
    (3, "Paris", 95.5, 2),
    (4, "Oslo", None, 6),
    (5, None, 60.0, 1),
]
SCHEMA = [("id", "INT"), ("city", "TEXT"), ("price", "FLOAT"), ("beds", "INT")]


def listings_db():
    db = Database()
    db.create_table("listings", SCHEMA)
    for row in LISTINGS:
        db.insert("listings", row)
    return db


def ids(rows):
    return [row[0] for row in rows]


class BaseExamples(unittest.TestCase):
    def setUp(self):
        self.db = listings_db()

    def find(self, where):
        return ids(self.db.select("listings", ["id"], where))

    def test_example_1_no_filter(self):
        self.assertEqual(self.db.select("listings"), LISTINGS)
        self.assertEqual(self.db.select("listings", ["city", "id"]),
                         [("Paris", 1), ("Rome", 2), ("Paris", 3), ("Oslo", 4), (None, 5)])

    def test_example_2_filters(self):
        self.assertEqual(
            self.db.select("listings", ["id", "price"],
                           [("city", "=", "Paris"), ("price", "<", 100)]),
            [(3, 95.5)])
        self.assertEqual(self.find([("beds", ">=", 2)]), [1, 2, 3, 4])
        self.assertEqual(self.find([("city", "=", "Lima")]), [])

    def test_example_3_missing_values(self):
        self.assertEqual(self.find([("city", "!=", "Paris")]), [2, 4])
        self.assertEqual(self.find([("city", "=", None)]), [])
        self.assertEqual(self.find([("city", "!=", None)]), [])
        self.assertEqual(self.find([("city", "IS", None)]), [5])
        self.assertEqual(self.find([("price", "IS NOT", None)]), [1, 2, 3, 5])

    def test_example_4_nested(self):
        self.assertEqual(self.find(
            ("OR", ("city", "=", "Rome"),
             ("AND", ("city", "=", "Paris"), ("beds", ">", 2)))), [1, 2])
        self.assertEqual(self.find(("NOT", ("city", "=", "Paris"))), [2, 4])

    def test_example_5_sql(self):
        db = Database()
        self.assertEqual(db.execute(
            "CREATE TABLE guests (name TEXT, age INT, city TEXT)"), [])
        self.assertEqual(db.execute(
            "INSERT INTO guests VALUES ('Ann', 30, 'Rome'), ('O''Neil', 41, NULL)"), [])
        self.assertEqual(db.execute("insert into guests (age, name) values (17, 'Bo');"), [])
        self.assertEqual(db.execute(
            "SELECT name FROM guests WHERE age >= 18 AND (city = 'Rome' OR city IS NULL)"),
            [("Ann",), ("O'Neil",)])
        self.assertEqual(db.execute("SELECT * FROM guests WHERE age < 18"),
                         [("Bo", 17, None)])

    def test_every_operator_at_the_boundary(self):
        for symbol, expected in [("=", [2, 3]), ("!=", [1, 4, 5]), ("<>", [1, 4, 5]),
                                 ("<", [5]), ("<=", [2, 3, 5]),
                                 (">", [1, 4]), (">=", [1, 2, 3, 4])]:
            self.assertEqual(self.find([("beds", symbol, 2)]), expected, symbol)

    def test_filter_shapes(self):
        condition = ("beds", "=", 2)
        for where in [condition, [condition], (condition,), ("AND", condition),
                      ("OR", condition), [("OR", condition), ("id", "<", 9)]]:
            self.assertEqual(self.find(where), [2, 3])
        for where in [None, [], ()]:
            self.assertEqual(self.find(where), [1, 2, 3, 4, 5])

    def test_unknown_in_and_or(self):
        # Row 5 has no city, so its city condition is unknown.
        unknown, true, false = ("city", "=", "Rome"), ("id", "=", 5), ("id", "=", 9)
        self.assertEqual(self.find(("AND", true, ("OR", unknown, true))), [5])
        self.assertEqual(self.find(("AND", true, ("OR", unknown, false))), [])
        self.assertEqual(self.find(("AND", true, ("NOT", ("AND", unknown, false)))), [5])
        self.assertEqual(self.find(("AND", true, ("NOT", ("AND", unknown, true)))), [])
        self.assertEqual(self.find(("AND", true, ("NOT", ("OR", unknown, false)))), [])

    def test_result_is_a_copy(self):
        self.db.select("listings").clear()
        self.assertEqual(len(self.db.select("listings")), 5)

    def test_repeated_columns_and_rows_are_kept(self):
        db = Database()
        db.create_table("t", [("a", "INT")])
        db.insert("t", [1])
        db.insert("t", [1])
        self.assertEqual(db.select("t", ["a", "a"]), [(1, 1), (1, 1)])

    def test_tables_are_separate(self):
        self.db.create_table("other", [("id", "INT")])
        self.assertEqual(self.db.select("other"), [])
        self.db.insert("other", [7])
        self.assertEqual(self.db.select("other"), [(7,)])
        self.assertEqual(len(self.db.select("listings")), 5)


class Validation(unittest.TestCase):
    def setUp(self):
        self.db = listings_db()

    def tearDown(self):
        self.assertEqual(self.db.select("listings"), LISTINGS)

    def test_create_table(self):
        for name, schema in [
            ("listings", [("a", "INT")]), ("t", []), ("", [("a", "INT")]),
            ("1t", [("a", "INT")]), ("t\n", [("a", "INT")]), ("select", [("a", "INT")]),
            ("t", [("a", "INT"), ("a", "TEXT")]), ("t", [("a", "BLOB")]),
            ("t", [("a", "int")]), ("t", [("Or", "INT")]), ("t", [("a b", "INT")]),
            ("t", [("caf\u00e9", "INT")]),
        ]:
            with self.assertRaises(ValueError, msg=(name, schema)):
                self.db.create_table(name, schema)
        with self.assertRaises(ValueError):
            self.db.select("t")

    def test_insert(self):
        for values, columns in [([1], None), ([1, "a", 1.0, 1, 1], None),
                                ([1], ["id", "beds"]), ([1], ["nope"]),
                                ([1, 2], ["id", "id"]),
                                ([float("nan")], ["price"]), ([float("inf")], ["price"]),
                                ([10 ** 400], ["price"])]:
            with self.assertRaises(ValueError, msg=(values, columns)):
                self.db.insert("listings", values, columns)
        for values, columns in [(["1"], ["id"]), ([1.0], ["id"]), ([True], ["id"]),
                                ([5], ["city"]), (["9"], ["price"]), ([False], ["price"]),
                                ("abcd", None), ([1], "id")]:
            with self.assertRaises(TypeError, msg=(values, columns)):
                self.db.insert("listings", values, columns)
        with self.assertRaises(ValueError):
            self.db.insert("nope", [1])

    def test_select(self):
        for columns, where in [
            ([], None), (["nope"], None), (None, [("nope", "=", 1)]),
            (None, [("id", "==", 1)]), (None, [("id", "LIKE", 1)]),
            (None, [("id", "=")]), (None, [()]), (None, ["id"]),
            (None, ("AND",)), (None, ("OR",)), (None, ("NOT",)),
            (None, ("NOT", ("id", "=", 1), ("id", "=", 2))),
            (None, [("id", "IS", 1)]), (None, [("id", "IS NOT", 1)]),
            (None, [("price", "<", float("nan"))]),
        ]:
            with self.assertRaises(ValueError, msg=(columns, where)):
                self.db.select("listings", columns, where)
        for columns, where in [("id", None), (None, [("id", "=", "1")]),
                               (None, [("city", "=", 1)]), (None, [("id", "=", True)]),
                               (None, "id = 1"), (None, "")]:
            with self.assertRaises(TypeError, msg=(columns, where)):
                self.db.select("listings", columns, where)
        with self.assertRaises(ValueError):
            self.db.select("nope")

    def test_errors_do_not_depend_on_the_data(self):
        self.db.create_table("empty", [("a", "INT")])
        with self.assertRaises(TypeError):
            self.db.select("empty", None, [("a", "=", "x")])
        # The first condition already fails on every row.
        with self.assertRaises(TypeError):
            self.db.select("listings", None, [("id", "=", 99), ("city", "=", 1)])
        self.db.create_index("listings", "id")
        with self.assertRaises(ValueError):
            self.db.select("listings", None, [("id", "=", 99), ("nope", "=", 1)])

    def test_number_types(self):
        self.db.create_table("n", [("i", "INT"), ("f", "FLOAT")])
        self.db.insert("n", [3, 3])
        row = self.db.select("n")[0]
        self.assertEqual([type(value) for value in row], [int, float])
        self.db.create_index("n", "i")
        self.assertEqual(self.db.select("n", ["i"], [("i", "=", 3.0), ("f", "=", 3)]), [(3,)])
        self.assertEqual(self.db.select("n", ["i"], [("i", "=", 2.5)]), [])
        self.assertEqual(self.db.select("n", ["i"], [("i", ">", 2.5)]), [(3,)])

    def test_text_is_compared_as_text(self):
        self.db.create_table("w", [("s", "TEXT")])
        for word in ["10", "9", "", "a", "B"]:
            self.db.insert("w", [word])
        self.assertEqual(self.db.select("w", None, [("s", "<", "9")]), [("10",), ("",)])
        self.assertEqual(self.db.select("w", None, [("s", "=", "b")]), [])

    def test_depth_limit(self):
        def nest(levels):
            condition = ("id", "=", 1)
            for _ in range(levels):
                condition = ("NOT", condition)
            return condition

        self.assertEqual(MAX_DEPTH % 2, 0)
        self.assertEqual(ids(self.db.select("listings", ["id"], nest(MAX_DEPTH))), [1])
        for levels in (MAX_DEPTH + 1, 20000):
            with self.assertRaises(ValueError):
                self.db.select("listings", ["id"], nest(levels))
        for opening, closing in [("NOT ", ""), ("(", ")")]:
            text = "SELECT id FROM listings WHERE {}id = 1{}"
            good = text.format(opening * MAX_DEPTH, closing * MAX_DEPTH)
            self.assertEqual(self.db.execute(good), [(1,)])
            for levels in (MAX_DEPTH + 1, 20000):
                with self.assertRaises(ValueError):
                    self.db.execute(text.format(opening * levels, closing * levels))
        # Brackets side by side are not nested.
        wide = " OR ".join(["(id = 1)"] * 500)
        self.assertEqual(self.db.execute(f"SELECT id FROM listings WHERE {wide}"), [(1,)])


class Adversarial(unittest.TestCase):
    def test_containers_that_would_store_wrong_data(self):
        db = Database()
        for schema in ["ab", "", {"a": "TEXT"}]:
            with self.assertRaises(TypeError, msg=schema):
                db.create_table("t", schema)
        db.create_table("t", [("a", "TEXT"), ("b", "TEXT")])
        db.create_table("n", [("a", "INT"), ("b", "INT")])
        for table, values in [("t", {"a": "x", "b": "y"}), ("t", {"x", "y"}), ("n", b"ab")]:
            with self.assertRaises(TypeError, msg=values):
                db.insert(table, values)
        self.assertEqual(db.select("t") + db.select("n"), [])

    def test_a_number_must_end_before_a_word(self):
        db = listings_db()
        for text in ["id = 1OR id = 2", "id = 1x", "price = 1.5.2", "price = 1e", "id = 1_0"]:
            with self.assertRaises(ValueError, msg=text):
                db.execute(f"SELECT id FROM listings WHERE {text}")
        self.assertEqual(db.execute("SELECT id FROM listings WHERE(id=1)OR(id=2)"), [(1,), (2,)])

    def test_a_list_counts_as_one_level(self):
        db, condition = listings_db(), ("id", "=", 1)
        for _ in range(MAX_DEPTH):
            condition = ("AND", condition)
        self.assertEqual(ids(db.select("listings", ["id"], condition)), [1])
        with self.assertRaises(ValueError):
            db.select("listings", ["id"], [condition])

    def test_zero_and_empty_text_are_not_missing(self):
        db = Database()
        db.create_table("t", [("a", "FLOAT"), ("b", "TEXT")])
        db.insert("t", [-0.0, ""])
        for column in "ab":
            db.create_index("t", column)
        self.assertEqual(db.select("t", ["b"], [("a", "=", 0), ("b", "=", "")]), [("",)])
        self.assertEqual(db.select("t", None, ("OR", ("a", "IS", None), ("b", "IS", None))), [])


class SqlText(unittest.TestCase):
    def setUp(self):
        self.db = listings_db()

    def run_ids(self, condition):
        return ids(self.db.execute(f"SELECT id FROM listings WHERE {condition}"))

    def test_precedence(self):
        self.assertEqual(self.run_ids("city = 'Rome' OR city = 'Paris' AND beds = 4"), [1, 2])
        self.assertEqual(self.run_ids("(city = 'Rome' OR city = 'Paris') AND beds = 4"), [1])
        self.assertEqual(self.run_ids("NOT beds = 2 AND id < 5"), [1, 4])
        self.assertEqual(self.run_ids("NOT (beds = 2 AND id < 3)"), [1, 3, 4, 5])

    def test_literals_and_spacing(self):
        self.db.execute("CREATE TABLE t(a FLOAT,b TEXT)")
        self.db.execute("INSERT INTO t VALUES(-1.5,'WHERE; (x,y)'),(+2,''),(.5e1,'''')")
        self.assertEqual(self.db.execute("select\n*\tfrom t"),
                         [(-1.5, "WHERE; (x,y)"), (2.0, ""), (5.0, "'")])
        self.assertEqual(self.db.execute("SELECT b FROM t WHERE a>-1.5 AND b!=''''"), [("",)])

    def test_names_keep_their_case(self):
        with self.assertRaises(ValueError):
            self.db.execute("SELECT ID FROM listings")
        self.db.execute("create table T (a int)")
        with self.assertRaises(ValueError):
            self.db.execute("SELECT a FROM t")

    def test_bad_statements_change_nothing(self):
        for sql in [
            "", ";", "DROP TABLE listings", "SELECT", "SELECT FROM listings",
            "SELECT id listings", "SELECT id, FROM listings", "SELECT id FROM listings;;",
            "SELECT id FROM listings WHERE", "SELECT id FROM listings WHERE id",
            "SELECT id FROM listings WHERE id = ", "SELECT id FROM listings WHERE id = beds",
            "SELECT id FROM listings WHERE (id = 1", "SELECT id FROM listings WHERE id = 1)",
            "SELECT id FROM listings WHERE id = 1 beds = 2",
            "SELECT id FROM listings WHERE city = 'Rome",
            "SELECT id FROM listings WHERE city IS 'Rome'",
            "SELECT id FROM listings WHERE id = 1 AND", "SELECT id FROM listings WHERE id == 1",
            "SELECT id FROM listings WHERE id = \u0661", "SELECT 'id' FROM listings",
            "SELECT id FROM listings WHERE price < 1e999",
            "INSERT INTO listings VALUES ()", "INSERT INTO listings (1, 'a', 2, 3)",
            "INSERT INTO listings (id) VALUES (6), (7, 8)",
            "INSERT INTO listings (id) VALUES (6) (7)",
            "CREATE TABLE t ()", "CREATE TABLE t (a)", "CREATE TABLE t (a BLOB)",
            "CREATE TABLE listings (a INT)",
        ]:
            with self.assertRaises(ValueError, msg=sql):
                self.db.execute(sql)
        with self.assertRaises(TypeError):
            self.db.execute("INSERT INTO listings (id) VALUES (6), ('7')")
        self.assertEqual(self.db.select("listings"), LISTINGS)


class Index(unittest.TestCase):
    def test_index_sees_old_and_new_rows(self):
        db = listings_db()
        db.create_index("listings", "city")
        db.insert("listings", [6, "Paris", 10.0, 1])
        db.create_index("listings", "city")
        paris = ("city", "=", "Paris")
        self.assertEqual(ids(db.select("listings", ["id"], [paris])), [1, 3, 6])
        self.assertEqual(ids(db.select("listings", ["id"], paris)), [1, 3, 6])
        self.assertEqual(ids(db.select("listings", ["id"], [("beds", "=", 1), paris])), [6])
        self.assertEqual(ids(db.select("listings", ["id"], ("NOT", paris))), [2, 4])
        self.assertEqual(ids(db.select("listings", ["id"],
                                       ("OR", paris, ("id", "=", 2)))), [1, 2, 3, 6])
        self.assertEqual(db.select("listings", ["id"], [("city", "=", None)]), [])
        self.assertEqual(ids(db.select("listings", ["id"], [("city", "IS", None)])), [5])

    def test_index_avoids_the_scan(self):
        # "a" is unique and "b" is always 0, so the smaller bucket must be used.
        size = 20000
        db = Database()
        db.create_table("t", [("a", "INT"), ("b", "INT")])
        for i in range(size):
            db.insert("t", [i, 0])

        def seconds(queries):
            start = time.perf_counter()
            for i in range(queries):
                where = [("b", "=", 0), ("a", "=", i)]
                self.assertEqual(db.select("t", ["a"], where), [(i,)])
            return time.perf_counter() - start

        scans = seconds(20)
        db.create_index("t", "b")
        db.create_index("t", "a")
        self.assertLess(seconds(20), scans / 10)

    def test_unknown_names(self):
        db = listings_db()
        for table, column in [("nope", "id"), ("listings", "nope")]:
            with self.assertRaises(ValueError):
                db.create_index(table, column)


# ------------------------------------------------- brute force for random tests

def slow_truth(row, condition):
    """Return 1 for true, 0 for false and 0.5 for unknown."""
    if condition[0] == "AND":
        return min(slow_truth(row, part) for part in condition[1:])
    if condition[0] == "OR":
        return max(slow_truth(row, part) for part in condition[1:])
    if condition[0] == "NOT":
        return 1 - slow_truth(row, condition[1])
    column, symbol, literal = condition
    cell = row[column]
    if symbol == "IS":
        return int(cell is None)
    if symbol == "IS NOT":
        return int(cell is not None)
    if cell is None or literal is None:
        return 0.5
    return int({"=": cell == literal, "!=": cell != literal, "<>": cell != literal,
                "<": cell < literal, "<=": cell <= literal,
                ">": cell > literal, ">=": cell >= literal}[symbol])


COLUMNS = {"a": [0, 1, 2, None], "b": [0.0, 0.5, 1.0, None], "c": ["", "x", "y'z", None]}


def random_comparison(rng):
    column = rng.choice("abc")
    symbol = rng.choice(["=", "=", "!=", "<>", "<", "<=", ">", ">=", "IS", "IS NOT"])
    return column, symbol, None if symbol.startswith("IS") else rng.choice(COLUMNS[column])


def random_condition(rng, depth):
    if depth == 0 or rng.random() < 0.3:
        return random_comparison(rng)
    head = rng.choice(["AND", "OR", "NOT"])
    count = 1 if head == "NOT" else rng.randint(1, 3)
    return (head, *[random_condition(rng, depth - 1) for _ in range(count)])


def sql_literal(value):
    if value is None:
        return "NULL"
    return "'" + value.replace("'", "''") + "'" if isinstance(value, str) else repr(value)


def random_text(rng, depth):
    """Build filter text with few brackets, so that precedence matters."""
    parts = []
    for _ in range(rng.randint(1, 4)):
        if depth and rng.random() < 0.3:
            part = "(" + random_text(rng, depth - 1) + ")"
        else:
            column, symbol, literal = random_comparison(rng)
            part = f"{column} {symbol} {sql_literal(literal)}"
        parts.append(rng.choice(["", "", "NOT "]) + part)
        parts.append(rng.choice([" AND ", " OR "]))
    return "".join(parts[:-1])


class RandomTests(unittest.TestCase):
    def random_rows(self, rng):
        return [tuple(rng.choice(COLUMNS[name]) for name in "abc")
                for _ in range(rng.randint(0, 12))]

    def test_against_brute_force(self):
        rng = random.Random(34)
        for _ in range(1500):
            rows = self.random_rows(rng)
            db = Database()
            db.create_table("t", [("a", "INT"), ("b", "FLOAT"), ("c", "TEXT")])
            split = rng.randint(0, len(rows))
            for row in rows[:split]:
                db.insert("t", row)
            for name in "abc":
                if rng.random() < 0.4:
                    db.create_index("t", name)
            for row in rows[split:]:
                db.insert("t", row)
            where = random_condition(rng, 3)
            if rng.random() < 0.5:
                where = [random_condition(rng, 1) for _ in range(rng.randint(1, 3))]
            tree = ("AND", *where) if isinstance(where, list) else where
            expected = [(row[2], row[0]) for row in rows
                        if slow_truth(dict(zip("abc", row)), tree) == 1]
            self.assertEqual(db.select("t", ["c", "a"], where), expected, (rows, where))

    def test_sql_text_against_sqlite(self):
        rng = random.Random(35)
        for _ in range(400):
            rows = self.random_rows(rng) or [(1, 0.5, "x")]
            db = Database()
            reference = sqlite3.connect(":memory:")
            values = ", ".join("(" + ", ".join(map(sql_literal, row)) + ")" for row in rows)
            for sql in ["CREATE TABLE t (a INT, b FLOAT, c TEXT)", f"INSERT INTO t VALUES {values}"]:
                db.execute(sql)
                reference.execute(sql)
            for _ in range(4):
                sql = "SELECT b, c, a FROM t WHERE " + random_text(rng, 2)
                self.assertEqual(db.execute(sql), reference.execute(sql).fetchall(), sql)
            reference.close()


if __name__ == "__main__":
    unittest.main()

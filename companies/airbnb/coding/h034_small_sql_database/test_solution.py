import random
import sqlite3
import time
import unittest

from solution import (
    MAX_DEPTH,
    And,
    ConflictError,
    Engine,
    Eq,
    Ge,
    Gt,
    IsNull,
    Le,
    Lt,
    Ne,
    Not,
    Or,
    Predicate,
)

COLUMNS = {"id": "INT", "city": "TEXT", "price": "FLOAT", "beds": "INT"}
LISTINGS = [
    {"id": 1, "city": "Paris", "price": 120.0, "beds": 4},
    {"id": 2, "city": "Rome", "price": 80.0, "beds": 2},
    {"id": 3, "city": "Paris", "price": 95.5, "beds": 2},
    {"id": 4, "city": "Oslo", "price": None, "beds": 6},
    {"id": 5, "city": None, "price": 60.0, "beds": 1},
]


def listings_db():
    db = Engine()
    db.create_table("listings", COLUMNS)
    for row in LISTINGS:
        db.insert("listings", row)
    return db


def ids(rows):
    return [row["id"] for row in rows]


class BaseExamples(unittest.TestCase):
    def setUp(self):
        self.db = listings_db()

    def find(self, where):
        return ids(self.db.select("listings", ["id"], where))

    def test_reported_predicate(self):
        adult_in_sf = And(Eq("city", "SF"), Gt("age", 18))
        self.assertIs(adult_in_sf.matches({"city": "SF", "age": 19}), True)
        self.assertIs(adult_in_sf.matches({"city": "SF", "age": 18}), False)
        self.assertIs(adult_in_sf.matches({"city": "NY", "age": 40}), False)
        db = Engine()
        db.create_table("people", {"name": "TEXT", "city": "TEXT", "age": "INT"})
        db.insert("people", {"name": "Ann", "city": "SF", "age": 30})
        db.insert("people", {"name": "Bo", "city": "SF", "age": 18})
        db.insert("people", {"name": "Cy", "city": "NY", "age": 40})
        self.assertEqual(db.select("people", ["name"], adult_in_sf), [{"name": "Ann"}])

    def test_example_1_no_filter(self):
        self.assertEqual(self.db.select("listings"), LISTINGS)
        result = self.db.select("listings", ["city", "id"])
        self.assertEqual(result[0], {"city": "Paris", "id": 1})
        self.assertEqual(list(result[0]), ["city", "id"])
        self.assertEqual(ids(result), [1, 2, 3, 4, 5])

    def test_example_2_filters(self):
        where = And(Eq("city", "Paris"), Lt("price", 100))
        self.assertEqual(
            self.db.select("listings", ["id", "price"], where), [{"id": 3, "price": 95.5}]
        )
        self.assertEqual(self.find(Or(Eq("city", "Rome"), Gt("beds", 4))), [2, 4])
        self.assertEqual(self.find(Eq("city", "Lima")), [])

    def test_example_3_missing_values(self):
        self.assertEqual(self.find(Ne("city", "Paris")), [2, 4])
        self.assertEqual(self.find(Not(Eq("city", "Paris"))), [2, 4])
        self.assertEqual(self.find(Eq("city", None)), [])
        self.assertEqual(self.find(Ne("city", None)), [])
        self.assertEqual(self.find(IsNull("city")), [5])
        self.assertEqual(self.find(Not(IsNull("price"))), [1, 2, 3, 5])

    def test_every_operator_at_the_boundary(self):
        for kind, expected in [(Eq, [2, 3]), (Ne, [1, 4, 5]), (Lt, [5]), (Le, [2, 3, 5]),
                               (Gt, [1, 4]), (Ge, [1, 2, 3, 4])]:
            self.assertEqual(self.find(kind("beds", 2)), expected, kind.__name__)

    def test_unknown_in_and_or(self):
        # Row 5 has no city, so its city condition is unknown.
        row = LISTINGS[4]
        unknown, true, false = Eq("city", "Rome"), Eq("id", 5), Eq("id", 9)
        for part, expected in [
            (unknown, None), (Not(unknown), None),
            (Or(unknown, true), True), (Or(unknown, false), None),
            (And(unknown, true), None), (And(unknown, false), False),
            (Not(And(unknown, false)), True), (Not(Or(unknown, false)), None),
            (And(true), True), (Or(false), False),
        ]:
            self.assertIs(part.matches(row), expected)
            self.assertEqual(self.find(And(true, part)), [5] if expected else [])

    def test_result_and_input_are_copies(self):
        row = {"id": 6, "city": "Lima"}
        self.db.insert("listings", row)
        row["city"] = "Rome"
        result = self.db.select("listings")
        self.assertEqual(result[5], {"id": 6, "city": "Lima", "price": None, "beds": None})
        result[0]["city"] = "Rome"
        result.clear()
        self.assertEqual(self.db.select("listings")[:5], LISTINGS)

    def test_equal_rows_are_kept(self):
        db = Engine()
        db.create_table("t", {"a": "INT"})
        db.insert("t", {"a": 1})
        db.insert("t", {"a": 1})
        db.insert("t", {})
        self.assertEqual(db.select("t"), [{"a": 1}, {"a": 1}, {"a": None}])

    def test_tables_are_separate(self):
        self.db.create_table("other", {"id": "INT"})
        self.assertEqual(self.db.select("other"), [])
        self.db.insert("other", {"id": 7})
        self.assertEqual(self.db.select("other"), [{"id": 7}])
        self.assertEqual(len(self.db.select("listings")), 5)


class Validation(unittest.TestCase):
    def setUp(self):
        self.db = listings_db()

    def tearDown(self):
        self.assertEqual(self.db.select("listings"), LISTINGS)

    def test_create_table(self):
        for name, columns in [
            ("listings", {"a": "INT"}), ("t", {}), ("", {"a": "INT"}), ("1t", {"a": "INT"}),
            ("t\n", {"a": "INT"}), ("select", {"a": "INT"}), ("t", {"a": "BLOB"}),
            ("t", {"a": "int"}), ("t", {"Or": "INT"}), ("t", {"a b": "INT"}),
            ("t", {"caf\u00e9": "INT"}), ("t", {"a": None}),
        ]:
            with self.assertRaises(ValueError, msg=(name, columns)):
                self.db.create_table(name, columns)
        for name, columns in [(5, {"a": "INT"}), ("t", ["a"]), ("t", "a"), ("t", {5: "INT"})]:
            with self.assertRaises(TypeError, msg=(name, columns)):
                self.db.create_table(name, columns)
        with self.assertRaises(ValueError):
            self.db.select("t")

    def test_insert(self):
        for row in [{"nope": 1}, {"id": 1, "Id": 2}, {"price": float("nan")},
                    {"price": float("inf")}, {"price": 10 ** 400}]:
            with self.assertRaises(ValueError, msg=row):
                self.db.insert("listings", row)
        for row in [{"id": "1"}, {"id": 1.0}, {"id": True}, {"city": 5}, {"price": "9"},
                    {"price": False}, [1, "a", 1.0, 1], "id", None]:
            with self.assertRaises(TypeError, msg=row):
                self.db.insert("listings", row)
        for table in ("nope", None, ["listings"]):
            with self.assertRaises(ValueError):
                self.db.insert(table, {"id": 1})

    def test_select(self):
        for columns, where in [
            ([], None), (["nope"], None), (["id", "id"], None), (None, Eq("nope", 1)),
            (None, Or(Eq("id", 1), IsNull("nope"))), (None, Lt("price", float("nan"))),
            (None, Eq("price", float("inf"))),
        ]:
            with self.assertRaises(ValueError, msg=(columns, where)):
                self.db.select("listings", columns, where)
        for columns, where in [
            ("id", None), ({"id"}, None), ([1], None), (None, Eq("id", "1")),
            (None, Eq("city", 1)), (None, Eq("id", True)), (None, "id = 1"), (None, ""),
            (None, [Eq("id", 1)]), (None, ("id", "=", 1)), (None, Predicate()),
        ]:
            with self.assertRaises(TypeError, msg=(columns, where)):
                self.db.select("listings", columns, where)
        with self.assertRaises(ValueError):
            self.db.select("nope")

    def test_malformed_predicates(self):
        for kind in (And, Or):
            with self.assertRaises(ValueError):
                kind()
            with self.assertRaises(TypeError):
                kind(Eq("id", 1), "id = 2")
        with self.assertRaises(TypeError):
            Not("id = 1")

    def test_errors_do_not_depend_on_the_data(self):
        self.db.create_table("empty", {"a": "INT"})
        with self.assertRaises(TypeError):
            self.db.select("empty", None, Eq("a", "x"))
        # The first condition already fails on every row.
        with self.assertRaises(TypeError):
            self.db.select("listings", None, And(Eq("id", 99), Eq("city", 1)))
        self.db.create_index("listings", "id")
        with self.assertRaises(ValueError):
            self.db.select("listings", None, And(Eq("id", 99), Eq("nope", 1)))

    def test_number_types(self):
        self.db.create_table("n", {"i": "INT", "f": "FLOAT"})
        self.db.insert("n", {"i": 3, "f": 3})
        row = self.db.select("n")[0]
        self.assertEqual([type(value) for value in row.values()], [int, float])
        for kind in ("hash", "ordered"):
            self.db.create_index("n", "i", kind)
            both = And(Eq("i", 3.0), Eq("f", 3))
            self.assertEqual(self.db.select("n", ["i"], both), [{"i": 3}])
            self.assertEqual(self.db.select("n", ["i"], Eq("i", 2.5)), [])
            self.assertEqual(self.db.select("n", ["i"], Gt("i", 2.5)), [{"i": 3}])

    def test_text_is_compared_as_text(self):
        self.db.create_table("w", {"s": "TEXT"})
        for word in ["10", "9", "", "a", "B"]:
            self.db.insert("w", {"s": word})
        self.assertEqual(self.db.select("w", None, Lt("s", "9")), [{"s": "10"}, {"s": ""}])
        self.assertEqual(self.db.select("w", None, Eq("s", "b")), [])

    def test_zero_and_empty_text_are_not_missing(self):
        self.db.create_table("z", {"a": "FLOAT", "b": "TEXT"})
        self.db.insert("z", {"a": -0.0, "b": ""})
        for column in "ab":
            self.db.create_index("z", column)
        self.assertEqual(self.db.select("z", ["b"], And(Eq("a", 0), Eq("b", ""))), [{"b": ""}])
        self.assertEqual(self.db.select("z", None, Or(IsNull("a"), IsNull("b"))), [])

    def test_depth_limit(self):
        def nest(levels):
            condition = Eq("id", 1)
            for _ in range(levels):
                condition = Not(condition)
            return condition

        self.assertEqual(MAX_DEPTH % 2, 0)
        self.assertEqual(ids(self.db.select("listings", ["id"], nest(MAX_DEPTH))), [1])
        for levels in (MAX_DEPTH + 1, 20000):
            with self.assertRaises(ValueError):
                self.db.select("listings", ["id"], nest(levels))
        wide = Or(*[Eq("id", 1)] * 500)
        self.assertEqual(ids(self.db.select("listings", ["id"], wide)), [1])


class Index(unittest.TestCase):
    def test_index_sees_old_and_new_rows(self):
        for kind in ("hash", "ordered"):
            db = listings_db()
            db.create_index("listings", "city", kind)
            db.insert("listings", {"id": 6, "city": "Paris", "price": 10, "beds": 1})
            db.create_index("listings", "city", kind)
            paris = Eq("city", "Paris")
            for where, expected in [
                (paris, [1, 3, 6]), (And(Eq("beds", 1), paris), [6]), (Not(paris), [2, 4]),
                (Or(paris, Eq("id", 2)), [1, 2, 3, 6]), (Eq("city", None), []),
                (IsNull("city"), [5]), (And(And(paris), Lt("id", 6)), [1, 3]),
            ]:
                self.assertEqual(ids(db.select("listings", ["id"], where)), expected)

    def test_ranges_keep_insertion_order(self):
        db = listings_db()
        db.create_index("listings", "price", "ordered")
        for where, expected in [
            (Lt("price", 120), [2, 3, 5]), (Le("price", 120), [1, 2, 3, 5]),
            (Gt("price", 80), [1, 3]), (Ge("price", 80), [1, 2, 3]),
            (Ne("price", 80), [1, 3, 5]), (Eq("price", 80), [2]), (Lt("price", 0), []),
        ]:
            self.assertEqual(ids(db.select("listings", ["id"], where)), expected)

    def test_index_avoids_the_scan(self):
        # "a" is unique and "b" is always 0, so the smaller set of rows must be used.
        size = 20000
        db = Engine()
        db.create_table("t", {"a": "INT", "b": "INT", "c": "INT"})
        for i in range(size):
            db.insert("t", {"a": i, "b": 0, "c": size - i})

        def seconds(make):
            start = time.perf_counter()
            for i in range(1, 21):
                where, expected = make(i)
                self.assertEqual(db.select("t", ["a"], where), [{"a": expected}])
            return time.perf_counter() - start

        equal = lambda i: (And(Eq("b", 0), Eq("a", i)), i)
        small = lambda i: (And(Eq("b", 0), And(Lt("c", i + 1), Gt("c", i - 1))), size - i)
        scans = seconds(equal)
        db.create_index("t", "b")
        db.create_index("t", "a")
        db.create_index("t", "c", "ordered")
        self.assertLess(seconds(equal), scans / 10)
        self.assertLess(seconds(small), scans / 10)

    def test_bad_arguments(self):
        db = listings_db()
        for args in [("nope", "id"), ("listings", "nope"), ("listings", "id", "tree")]:
            with self.assertRaises(ValueError):
                db.create_index(*args)


class IndexAndLogic(unittest.TestCase):
    def test_or_and_not_get_no_help_from_an_index(self):
        # An index on one side of Or, or below Not, must not drop rows.
        db = Engine()
        db.create_table("t", {"a": "INT", "b": "INT"})
        for a, b in ((1, 9), (2, 1), (None, 1), (3, 9), (1, 1)):
            db.insert("t", {"a": a, "b": b})
        filters = (
            (Or(Eq("a", 1), Eq("b", 1)), [(1, 9), (2, 1), (None, 1), (1, 1)]),
            (Not(Eq("a", 1)), [(2, 1), (3, 9)]),
            (And(Not(Gt("a", 1)), Eq("b", 1)), [(1, 1)]),
            (And(Or(Eq("a", 1), Gt("b", 5)), Ne("a", 3)), [(1, 9), (1, 1)]),
        )
        for kind in (None, "hash", "ordered"):
            if kind is not None:
                db.create_index("t", "a", kind)
                db.create_index("t", "b", kind)
            for where, expected in filters:
                with self.subTest(kind=kind, expected=expected):
                    rows = [(r["a"], r["b"]) for r in db.select("t", None, where)]
                    self.assertEqual(rows, expected)

    def test_numbers_of_both_types_meet_in_an_index(self):
        # 2**53 and 2**53 + 1 round to the same float, so a cast would mix them up.
        big = 2**53
        db = Engine()
        db.create_table("t", {"n": "INT"})
        for n in (big, big + 1, 2):
            db.insert("t", {"n": n})
        for kind in ("hash", "ordered"):
            db.create_index("t", "n", kind)
            self.assertEqual(db.select("t", None, Eq("n", float(big))), [{"n": big}])
            self.assertEqual(db.select("t", None, Gt("n", float(big))), [{"n": big + 1}])
            self.assertEqual(db.select("t", None, Eq("n", 2.0)), [{"n": 2}])


class GroupBy(unittest.TestCase):
    def setUp(self):
        self.db = listings_db()

    def test_question_example(self):
        self.assertEqual(
            self.db.group_by("listings", ["city"],
                             {"homes": ("COUNT", "*"), "average": ("AVG", "price")}),
            [{"city": "Paris", "homes": 2, "average": 107.75},
             {"city": "Rome", "homes": 1, "average": 80.0},
             {"city": "Oslo", "homes": 1, "average": None},
             {"city": None, "homes": 1, "average": 60.0}])

    def test_missing_values_and_all_functions(self):
        result = self.db.group_by("listings", [], {
            "rows": ("COUNT", "*"), "priced": ("COUNT", "price"), "beds": ("SUM", "beds"),
            "low": ("MIN", "price"), "high": ("MAX", "price"), "last": ("MAX", "city")})
        self.assertEqual(result, [{"rows": 5, "priced": 4, "beds": 15, "low": 60.0,
                                   "high": 120.0, "last": "Rome"}])

    def test_no_rows(self):
        nothing = Eq("id", 99)
        totals = {"n": ("COUNT", "*"), "s": ("SUM", "beds")}
        self.assertEqual(self.db.group_by("listings", ["city"], totals, nothing), [])
        self.assertEqual(self.db.group_by("listings", [], totals, nothing), [{"n": 0, "s": None}])

    def test_keys_only_and_filter(self):
        self.assertEqual(self.db.group_by("listings", ["beds"], {}, Le("beds", 2)),
                         [{"beds": 2}, {"beds": 1}])

    def test_bad_arguments(self):
        for keys, aggregates in [
            (["nope"], {}), (["city", "city"], {}), ([], {}), (["city"], {"city": ("COUNT", "*")}),
            ([], {"x": ("MEDIAN", "beds")}), ([], {"x": ("SUM", "nope")}),
            ([], {"x": ("SUM", "*")}), ([], {"a b": ("COUNT", "*")}),
        ]:
            with self.assertRaises(ValueError, msg=(keys, aggregates)):
                self.db.group_by("listings", keys, aggregates)
        for keys, aggregates in [("city", {}), ([], {"x": ("SUM", "city")}),
                                 ([], {"x": ("AVG", "city")}), ([], [("COUNT", "*")])]:
            with self.assertRaises(TypeError, msg=(keys, aggregates)):
                self.db.group_by("listings", keys, aggregates)
        self.db.insert("listings", {"price": 1e308})
        self.db.insert("listings", {"price": 1e308})
        with self.assertRaises(ValueError):
            self.db.group_by("listings", [], {"x": ("SUM", "price")})


class Join(unittest.TestCase):
    def setUp(self):
        self.db = listings_db()
        self.db.create_table("cities", {"name": "TEXT", "country": "TEXT", "size": "FLOAT"})
        for name, country in [("Rome", "IT"), ("Paris", "FR"), (None, "XX"), ("Paris", "US")]:
            self.db.insert("cities", {"name": name, "country": country})

    def test_question_example(self):
        result = self.db.join("listings", "cities", ("city", "name"))
        self.assertEqual(
            [(row["listings.id"], row["cities.country"]) for row in result],
            [(1, "FR"), (1, "US"), (2, "IT"), (3, "FR"), (3, "US")])
        self.assertEqual(result[2], {
            "listings.id": 2, "listings.city": "Rome", "listings.price": 80.0,
            "listings.beds": 2, "cities.name": "Rome", "cities.country": "IT",
            "cities.size": None})

    def test_bad_arguments(self):
        for args in [("nope", "cities", ("city", "name")), ("listings", "nope", ("city", "name")),
                     ("listings", "cities", ("nope", "name")),
                     ("listings", "cities", ("city", "nope")),
                     ("listings", "listings", ("id", "beds"))]:
            with self.assertRaises(ValueError, msg=args):
                self.db.join(*args)
        with self.assertRaises(TypeError):
            self.db.join("listings", "cities", ("id", "name"))
        self.assertEqual(self.db.join("listings", "cities", ("id", "size")), [])


class Transactions(unittest.TestCase):
    def setUp(self):
        self.db = listings_db()

    def count(self, source, where=None):
        return len(source.select("listings", ["id"], where))

    def test_question_example(self):
        first = self.db.begin()
        first.insert("listings", {"id": 6})
        first.insert("listings", {"id": 7})
        self.assertEqual((self.count(first), self.count(self.db)), (7, 5))
        first.commit()
        self.assertEqual(self.count(self.db), 7)

    def test_snapshot_does_not_move(self):
        reader = self.db.begin()
        self.db.insert("listings", {"id": 6})
        self.db.insert("listings", {"id": 7})
        self.assertEqual((self.count(reader), self.count(self.db)), (5, 7))
        reader.commit()  # a reader never conflicts
        self.assertEqual(self.count(self.db), 7)

    def test_rollback(self):
        draft = self.db.begin()
        draft.insert("listings", {"id": 6})
        draft.rollback()
        self.assertEqual(self.db.select("listings"), LISTINGS)
        self.db.insert("listings", {"id": 8})
        self.assertEqual(self.count(self.db), 6)

    def test_first_writer_wins(self):
        first, second = self.db.begin(), self.db.begin()
        first.insert("listings", {"id": 6})
        second.insert("listings", {"id": 7})
        self.assertEqual((self.count(first), self.count(second)), (6, 6))
        second.commit()
        with self.assertRaises(ConflictError):
            first.commit()
        self.assertEqual(ids(self.db.select("listings")), [1, 2, 3, 4, 5, 7])
        with self.assertRaises(ValueError):
            first.commit()

    def test_a_plain_insert_also_conflicts(self):
        draft = self.db.begin()
        draft.insert("listings", {"id": 6})
        self.db.insert("listings", {"id": 7})
        with self.assertRaises(ConflictError):
            draft.commit()
        self.assertEqual(ids(self.db.select("listings")), [1, 2, 3, 4, 5, 7])

    def test_a_conflict_on_one_table_drops_all_changes(self):
        self.db.create_table("notes", {"text": "TEXT"})
        draft = self.db.begin()
        draft.insert("notes", {"text": "a"})
        draft.insert("listings", {"id": 6})
        self.db.insert("listings", {"id": 7})
        with self.assertRaises(ConflictError):
            draft.commit()
        self.assertEqual(self.db.select("notes"), [])

    def test_different_tables_do_not_conflict(self):
        # Each transaction reads the table that the other one writes (write skew).
        self.db.create_table("notes", {"text": "TEXT"})
        first, second = self.db.begin(), self.db.begin()
        self.assertEqual(first.select("notes"), [])
        self.assertEqual(self.count(second), 5)
        first.insert("listings", {"id": 6})
        second.insert("notes", {"text": "a"})
        first.commit()
        second.commit()
        self.assertEqual((self.count(self.db), self.db.select("notes")), (6, [{"text": "a"}]))

    def test_indexes_stay_right(self):
        self.db.create_index("listings", "city")
        self.db.create_index("listings", "beds", "ordered")
        draft = self.db.begin()
        draft.insert("listings", {"id": 6, "city": "Rome", "beds": 3})
        where = And(Eq("city", "Rome"), Ge("beds", 1))
        self.assertEqual((self.count(draft, where), self.count(self.db, where)), (2, 1))
        draft.commit()
        self.assertEqual(ids(self.db.select("listings", None, where)), [2, 6])

    def test_index_made_during_a_transaction(self):
        draft = self.db.begin()
        draft.insert("listings", {"id": 6})
        self.db.create_index("listings", "city")
        with self.assertRaises(ConflictError):
            draft.commit()

    def test_errors_and_ended_transactions(self):
        draft = self.db.begin()
        with self.assertRaises(ValueError):
            draft.insert("nope", {})
        with self.assertRaises(TypeError):
            draft.insert("listings", {"id": "x"})
        self.assertEqual(draft.select("listings"), LISTINGS)
        self.db.create_table("late", {"a": "INT"})
        with self.assertRaises(ValueError):
            draft.select("late")
        draft.rollback()
        for call in (draft.commit, draft.rollback, lambda: draft.insert("listings", {}),
                     lambda: draft.select("listings")):
            with self.assertRaises(ValueError):
                call()

    def test_random_histories(self):
        # The reference stores a full copy of every table at each step.
        rng = random.Random(340)
        for _ in range(150):
            db, truth = Engine(), {"x": [], "y": []}
            for name in truth:
                db.create_table(name, {"a": "INT"})
            written, clock, running = {"x": 0, "y": 0}, 0, []
            for step in range(25):
                clock += 1
                name, action = rng.choice("xy"), rng.random()
                if action < 0.25:
                    copy = {key: list(rows) for key, rows in truth.items()}
                    running.append((db.begin(), copy, set(), clock))
                elif action < 0.4 or not running:
                    db.insert(name, {"a": step})
                    truth[name].append({"a": step})
                    written[name] = clock
                else:
                    place = rng.randrange(len(running))
                    draft, view, touched, began = running[place]
                    if action < 0.75:
                        draft.insert(name, {"a": step})
                        view[name].append({"a": step})
                        touched.add(name)
                    else:
                        running.pop(place)
                        if any(written[key] > began for key in touched):
                            with self.assertRaises(ConflictError):
                                draft.commit()
                        else:
                            draft.commit()
                            for key in touched:
                                truth[key], written[key] = view[key], clock
                for source, rows in [(db, truth)] + [(run[0], run[1]) for run in running]:
                    for key in "xy":
                        self.assertEqual(source.select(key), rows[key])


class SqlText(unittest.TestCase):
    def setUp(self):
        self.db = listings_db()

    def run_ids(self, condition):
        return ids(self.db.execute(f"SELECT id FROM listings WHERE {condition}"))

    def test_question_example(self):
        db = Engine()
        self.assertEqual(db.execute("CREATE TABLE guests (name TEXT, age INT, city TEXT)"), [])
        self.assertEqual(db.execute(
            "INSERT INTO guests VALUES ('Ann', 30, 'Rome'), ('O''Neil', 41, NULL)"), [])
        self.assertEqual(db.execute("insert into guests (age, name) values (17, 'Bo');"), [])
        self.assertEqual(db.execute(
            "SELECT name FROM guests WHERE age >= 18 AND (city = 'Rome' OR city IS NULL)"),
            [{"name": "Ann"}, {"name": "O'Neil"}])
        self.assertEqual(db.execute("SELECT * FROM guests WHERE age < 18"),
                         [{"name": "Bo", "age": 17, "city": None}])

    def test_precedence(self):
        self.assertEqual(self.run_ids("city = 'Rome' OR city = 'Paris' AND beds = 4"), [1, 2])
        self.assertEqual(self.run_ids("(city = 'Rome' OR city = 'Paris') AND beds = 4"), [1])
        self.assertEqual(self.run_ids("NOT beds = 2 AND id < 5"), [1, 4])
        self.assertEqual(self.run_ids("NOT (beds = 2 AND id < 3)"), [1, 3, 4, 5])
        self.assertEqual(self.run_ids("city IS NOT NULL AND price IS NULL"), [4])

    def test_literals_and_spacing(self):
        self.db.execute("CREATE TABLE t(a FLOAT,b TEXT)")
        self.db.execute("INSERT INTO t VALUES(-1.5,'WHERE; (x,y)'),(+2,''),(.5e1,'''')")
        self.assertEqual(self.db.execute("select\n*\tfrom t"), [
            {"a": -1.5, "b": "WHERE; (x,y)"}, {"a": 2.0, "b": ""}, {"a": 5.0, "b": "'"}])
        self.assertEqual(self.db.execute("SELECT b FROM t WHERE a>-1.5 AND b!=''''"), [{"b": ""}])

    def test_names_keep_their_case(self):
        with self.assertRaises(ValueError):
            self.db.execute("SELECT ID FROM listings")
        self.db.execute("create table T (a int)")
        with self.assertRaises(ValueError):
            self.db.execute("SELECT a FROM t")

    def test_a_number_must_end_before_a_word(self):
        for text in ["id = 1OR id = 2", "id = 1x", "price = 1.5.2", "price = 1e", "id = 1_0"]:
            with self.assertRaises(ValueError, msg=text):
                self.run_ids(text)
        self.assertEqual(self.run_ids("(id=1)OR(id=2)"), [1, 2])

    def test_depth_limit(self):
        for opening, closing in [("NOT ", ""), ("(", ")")]:
            self.assertEqual(self.run_ids(opening * MAX_DEPTH + "id = 1" + closing * MAX_DEPTH), [1])
            for levels in (MAX_DEPTH + 1, 20000):
                with self.assertRaises(ValueError):
                    self.run_ids(opening * levels + "id = 1" + closing * levels)
        # Brackets side by side are not nested.
        self.assertEqual(self.run_ids(" OR ".join(["(id = 1)"] * 500)), [1])

    def test_bad_statements_change_nothing(self):
        for sql in [
            "", ";", "DROP TABLE listings", "SELECT", "SELECT FROM listings",
            "SELECT id listings", "SELECT id, FROM listings", "SELECT id FROM listings;;",
            "SELECT id, id FROM listings",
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
            "INSERT INTO listings VALUES (6)", "INSERT INTO listings (id, id) VALUES (6, 6)",
            "INSERT INTO listings (id) VALUES (6), (7, 8)",
            "INSERT INTO listings (id) VALUES (6) (7)",
            "CREATE TABLE t ()", "CREATE TABLE t (a)", "CREATE TABLE t (a BLOB)",
            "CREATE TABLE t (a INT, a TEXT)", "CREATE TABLE listings (a INT)",
        ]:
            with self.assertRaises(ValueError, msg=sql):
                self.db.execute(sql)
        with self.assertRaises(TypeError):
            self.db.execute("INSERT INTO listings (id) VALUES (6), ('7')")
        self.assertEqual(self.db.select("listings"), LISTINGS)


# ------------------------------------------------- brute force for random tests

OPERATORS = {"=": Eq, "!=": Ne, "<": Lt, "<=": Le, ">": Gt, ">=": Ge}
POOLS = {"a": [0, 1, 2, None], "b": [0.0, 0.5, 1.0, None], "c": ["", "x", "y'z", None]}


def sql_literal(value):
    if value is None:
        return "NULL"
    return "'" + value.replace("'", "''") + "'" if isinstance(value, str) else repr(value)


def random_filter(rng, depth):
    """Return the same random filter as a predicate and as SQL text."""
    if depth == 0 or rng.random() < 0.3:
        column = rng.choice("abc")
        if rng.random() < 0.15:
            return IsNull(column), f"{column} IS NULL"
        symbol, value = rng.choice(list(OPERATORS)), rng.choice(POOLS[column])
        return OPERATORS[symbol](column, value), f"{column} {symbol} {sql_literal(value)}"
    kind = rng.choice([And, Or, Not])
    if kind is Not:
        part, text = random_filter(rng, depth - 1)
        return Not(part), f"(NOT {text})"
    pairs = [random_filter(rng, depth - 1) for _ in range(rng.randint(1, 3))]
    word = " AND " if kind is And else " OR "
    return kind(*[part for part, _ in pairs]), "(" + word.join(text for _, text in pairs) + ")"


def random_text(rng, depth):
    """Build filter text with few brackets, so that precedence matters."""
    parts = []
    for _ in range(rng.randint(1, 4)):
        if depth and rng.random() < 0.3:
            part = "(" + random_text(rng, depth - 1) + ")"
        else:
            part = random_filter(rng, 0)[1]
        parts.append(rng.choice(["", "", "NOT "]) + part)
        parts.append(rng.choice([" AND ", " OR "]))
    return "".join(parts[:-1])


class AgainstSqlite(unittest.TestCase):
    """SQLite is an independent implementation of the same rules."""

    def setUp(self):
        self.rng = random.Random(34)

    def both(self, tables):
        db, reference = Engine(), sqlite3.connect(":memory:")
        self.addCleanup(reference.close)
        for name in tables:
            db.create_table(name, {"a": "INT", "b": "FLOAT", "c": "TEXT"})
            reference.execute(f"CREATE TABLE {name} (a INT, b FLOAT, c TEXT)")
            total = self.rng.randint(0, 12)
            index_at = self.rng.randint(0, 12)
            for i in range(total):
                if i == index_at:
                    for column in "abc":
                        if self.rng.random() < 0.6:
                            db.create_index(name, column, self.rng.choice(["hash", "ordered"]))
                row = tuple(self.rng.choice(POOLS[column]) for column in "abc")
                db.insert(name, dict(zip("abc", row)))
                reference.execute(f"INSERT INTO {name} VALUES (?, ?, ?)", row)
        return db, reference

    def test_select(self):
        for _ in range(400):
            db, reference = self.both("t")
            for _ in range(3):
                where, text = random_filter(self.rng, 3)
                expected = reference.execute(f"SELECT c, a FROM t WHERE {text}").fetchall()
                found = [tuple(row.values()) for row in db.select("t", ["c", "a"], where)]
                self.assertEqual(found, expected, text)
                text = random_text(self.rng, 2)
                expected = reference.execute(f"SELECT b, c, a FROM t WHERE {text}").fetchall()
                found = [tuple(row.values()) for row in db.execute(
                    f"SELECT b, c, a FROM t WHERE {text}")]
                self.assertEqual(found, expected, text)

    def test_group_by(self):
        for _ in range(200):
            db, reference = self.both("t")
            keys = self.rng.sample("abc", self.rng.randint(0, 2))
            functions = [("COUNT", "*"), ("COUNT", "b"), ("SUM", "a"), ("AVG", "b"),
                         ("MIN", "c"), ("MAX", "b")]
            where, text = random_filter(self.rng, 1)
            wanted = ", ".join(keys + [f"{name}({column})" for name, column in functions])
            sql = f"SELECT {wanted} FROM t WHERE {text}"
            if keys:
                sql += " GROUP BY " + ", ".join(keys)
            outputs = {f"o{i}": pair for i, pair in enumerate(functions)}
            found = [tuple(row.values()) for row in db.group_by("t", keys, outputs, where)]
            expected = reference.execute(sql).fetchall()
            self.assertEqual(sorted(found, key=repr), sorted(expected, key=repr), sql)

    def test_join(self):
        for _ in range(200):
            db, reference = self.both("tu")
            left, right = self.rng.choice([("a", "a"), ("a", "b"), ("b", "a"), ("c", "c")])
            sql = (f"SELECT * FROM t JOIN u ON t.{left} = u.{right} "
                   "ORDER BY t.rowid, u.rowid")
            found = [tuple(row.values()) for row in db.join("t", "u", (left, right))]
            self.assertEqual(found, reference.execute(sql).fetchall(), sql)


if __name__ == "__main__":
    unittest.main()

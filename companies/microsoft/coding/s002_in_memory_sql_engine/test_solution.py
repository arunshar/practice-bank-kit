import random
import unittest

from solution import InMemoryDB, parse_csv

WEATHER = 'Key,location,weather,temperature,data\n1,"Sunnyvale","sunny",100,"datetimestamp"\n'

PEOPLE = """name,age,city
Ann,30,NYC
Bob,17,NYC
Cid,30,LA
Dee,45,NYC
Eve,,LA
"""


def names(rows):
    return [row["name"] for row in rows]


def people():
    return InMemoryDB(PEOPLE)


class ParserTest(unittest.TestCase):
    def test_source_practice_strings(self):
        self.assertEqual(parse_csv('a,"b,c",d'), [["a", "b,c", "d"]])
        self.assertEqual(parse_csv('"he said ""hi"""'), [['he said "hi"']])

    def test_empty_fields_and_line_ends(self):
        self.assertEqual(parse_csv(""), [])
        self.assertEqual(parse_csv("a,b\n1,"), [["a", "b"], ["1", ""]])
        self.assertEqual(parse_csv(",\n"), [["", ""]])
        self.assertEqual(parse_csv("a\r\nb\rc\n"), [["a"], ["b"], ["c"]])
        self.assertEqual(parse_csv('""'), [[""]])
        self.assertEqual(parse_csv('a\n""\n'), [["a"], [""]])
        self.assertEqual(parse_csv('"",""""'), [["", '"']])

    def test_blank_lines_are_skipped(self):
        self.assertEqual(parse_csv("\na\n\n  \nb\n\n"), [["a"], ["b"]])
        self.assertEqual(parse_csv("a\n  \n", trim=False), [["a"], ["  "]])

    def test_line_break_inside_quotes(self):
        self.assertEqual(parse_csv('"a\r\nb",c\nd,e'), [["a\r\nb", "c"], ["d", "e"]])

    def test_whitespace(self):
        text = ' a , "b,c" \t,"  d  ",e f\t\n'
        self.assertEqual(parse_csv(text), [["a", "b,c", "  d  ", "e f"]])
        self.assertEqual(parse_csv(' a ,b\t,"c "', trim=False), [[" a ", "b\t", "c "]])

    def test_malformed_quotes(self):
        for text in ('"abc', '"abc""', '"', '"a"b', 'a"b', 'a"b"', '"a" "b"', '"a""b'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_csv(text)
        for text in ('"a" ,b', ' "a"'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_csv(text, trim=False)

    def test_random_round_trip(self):
        rng = random.Random(1)
        for _ in range(500):
            width = rng.randint(1, 4)
            rows = [["".join(rng.choice('ab ,"\n\r\t1') for _ in range(rng.randint(0, 6)))
                     for _ in range(width)] for _ in range(rng.randint(1, 5))]
            pad = lambda: rng.choice(["", " ", "\t "])
            end = rng.choice(["\n", "\r\n", "\r"])
            encoded = []
            for row in rows:
                cells = []
                for cell in row:
                    plain = not set(cell) & set(' ,"\n\r\t') and cell != ""
                    if plain and rng.random() < 0.5:
                        cells.append(pad() + cell + pad())
                    else:
                        cells.append(pad() + '"' + cell.replace('"', '""') + '"' + pad())
                encoded.append(",".join(cells))
            text = end.join(encoded) + rng.choice(["", end])
            self.assertEqual(parse_csv(text), rows, text)


class LoadTest(unittest.TestCase):
    def test_types_at_load(self):
        db = InMemoryDB('a,b,c,d,e,f\n100,"100",-2.5,,"",x\n')
        row = db.select(db.columns)[0]
        self.assertEqual(row, {"a": 100, "b": "100", "c": -2.5, "d": None, "e": "", "f": "x"})
        self.assertIs(type(row["a"]), int)

    def test_untyped_load(self):
        db = InMemoryDB('a,b\n100,\n', typed=False)
        self.assertEqual(db.select(["a", "b"]), [{"a": "100", "b": None}])

    def test_things_that_are_not_numbers(self):
        cells = ["nan", "inf", "1_000", "0x10", "\u0661\u0662", "\u00b2", "1e999", "1 2", "-", "."]
        for cell in cells:
            with self.subTest(cell=cell):
                self.assertEqual(InMemoryDB("a\n" + cell).select(["a"]), [{"a": cell}])

    def test_numbers(self):
        for cell, value in [("+5", 5), ("007", 7), (".5", 0.5), ("5.", 5.0), ("1e3", 1000.0)]:
            with self.subTest(cell=cell):
                self.assertEqual(InMemoryDB("a\n" + cell).select(["a"]), [{"a": value}])

    def test_header(self):
        db = InMemoryDB('name , "full, name" ,2026\n')
        self.assertEqual(db.columns, ["name", "full, name", "2026"])
        self.assertEqual(db.select(["2026"]), [])
        for text in ("", "\n\n", "a,a\n1,2", "a,\n1,2", 'a,""\n'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                InMemoryDB(text)

    def test_row_width(self):
        for text in ("a,b\n1", "a,b\n1,2,3", "a,b\n1,2\n3\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                InMemoryDB(text)


class SelectTest(unittest.TestCase):
    def test_source_example(self):
        db = InMemoryDB(WEATHER)
        self.assertEqual(db.select(["location", "temperature"], where=[("temperature", ">", 50)]),
                         [{"location": "Sunnyvale", "temperature": 100}])
        self.assertEqual(db.select(["location"], where=[("temperature", ">", 100)]), [])

    def test_projection(self):
        rows = people().select(["city", "name"])
        self.assertEqual(list(rows[0]), ["city", "name"])
        self.assertEqual(names(rows), ["Ann", "Bob", "Cid", "Dee", "Eve"])

    def test_where_is_conjunctive(self):
        rows = people().select(["name"], where=[("age", ">", 18), ("city", "==", "NYC")])
        self.assertEqual(names(rows), ["Ann", "Dee"])

    def test_every_operator_at_the_boundary(self):
        expected = {"<": ["Bob"], "<=": ["Ann", "Bob", "Cid"], "==": ["Ann", "Cid"],
                    "!=": ["Bob", "Dee"], ">": ["Dee"], ">=": ["Ann", "Cid", "Dee"]}
        for symbol, result in expected.items():
            with self.subTest(symbol=symbol):
                self.assertEqual(names(people().select(["name"], where=[("age", symbol, 30)])), result)

    def test_coercion(self):
        for typed in (True, False):
            for literal in (9, 9.0):
                db = InMemoryDB('v\n"10"\n"9"\n"8.5"\n', typed=typed)
                self.assertEqual(db.select(["v"], where=[("v", ">", literal)]), [{"v": "10"}])
                self.assertEqual(db.select(["v"], where=[("v", "==", literal)]), [{"v": "9"}])
        self.assertEqual(names(people().select(["name"], where=[("age", ">", "30")])), ["Dee"])

    def test_large_integers_compare_exactly(self):
        # Both numbers become the same float, so a float conversion would tie them.
        db = InMemoryDB('v\n"9007199254740993"\n9007199254740992\n')
        self.assertEqual(db.select(["v"], where=[("v", ">", 9007199254740992)]),
                         [{"v": "9007199254740993"}])
        self.assertEqual(db.select(["v"], order_by=[("v", "ASC")]),
                         [{"v": 9007199254740992}, {"v": "9007199254740993"}])

    def test_two_strings_compare_as_text(self):
        db = InMemoryDB('v\n"10"\n"9"\n')
        self.assertEqual(db.select(["v"], where=[("v", "<", "9")]), [{"v": "10"}])
        self.assertEqual(db.select(["v"], where=[("v", "==", "9.0")]), [])

    def test_mismatch_raises(self):
        db = people()
        for where in ([("city", "==", 5)], [("age", ">", "old")], [("age", "<", "")],
                      [("age", "==", None)], [("age", "==", True)], [("age", "==", [30])],
                      [("age", ">", 1000), ("city", "<", 5)],
                      [("city", "<", 5), ("age", ">", 1000)]):
            with self.subTest(where=where), self.assertRaises(TypeError):
                db.select(["name"], where=where)

    def test_bad_arguments(self):
        db = people()
        calls = [dict(columns=["nope"]), dict(columns=[]), dict(columns=["name", "name"]),
                 dict(columns=["name"], where=[("nope", "==", 1)]),
                 dict(columns=["name"], where=[("age", "=", 1)]),
                 dict(columns=["name"], where=[("age", "<", float("nan"))]),
                 dict(columns=["name"], order_by=[("nope", "ASC")]),
                 dict(columns=["name"], order_by=[("age", "UP")])]
        for call in calls:
            with self.subTest(call=call), self.assertRaises(ValueError):
                db.select(**call)

    def test_result_is_a_copy(self):
        db = people()
        db.select(["name"])[0]["name"] = "changed"
        db.columns.append("x")
        self.assertEqual(names(db.select(["name"]))[0], "Ann")
        self.assertEqual(db.columns, ["name", "age", "city"])


class OrderTest(unittest.TestCase):
    def test_two_keys(self):
        rows = people().select(["name"], where=[("age", ">", 0)],
                               order_by=[("age", "DESC"), ("name", "ASC")])
        self.assertEqual(names(rows), ["Dee", "Ann", "Cid", "Bob"])
        rows = people().select(["name"], order_by=[("city", "ASC"), ("name", "DESC")])
        self.assertEqual(names(rows), ["Eve", "Cid", "Dee", "Bob", "Ann"])

    def test_ties_keep_insertion_order_in_both_directions(self):
        db = InMemoryDB("name,k\nc,1\na,1\nb,1\nz,2\n")
        self.assertEqual(names(db.select(["name"], order_by=[("k", "ASC")])), ["c", "a", "b", "z"])
        self.assertEqual(names(db.select(["name"], order_by=[("k", "DESC")])), ["z", "c", "a", "b"])

    def test_missing_values(self):
        self.assertEqual(names(people().select(["name"], order_by=[("age", "ASC")]))[-1], "Eve")
        self.assertEqual(names(people().select(["name"], order_by=[("age", "DESC")]))[0], "Eve")

    def test_numbers_and_text(self):
        quoted = 'v\n"10"\n"9"\n'
        self.assertEqual(InMemoryDB(quoted).select(["v"], order_by=[("v", "ASC")]),
                         [{"v": "10"}, {"v": "9"}])
        self.assertEqual(InMemoryDB(quoted, typed=False).select(["v"], order_by=[("v", "ASC")]),
                         [{"v": "9"}, {"v": "10"}])
        mixed = InMemoryDB('v\n"10"\n9.5\n"9"\n')
        self.assertEqual(mixed.select(["v"], order_by=[("v", "ASC")]),
                         [{"v": "9"}, {"v": 9.5}, {"v": "10"}])

    def test_mixed_column_raises(self):
        db = InMemoryDB("v\n5\nabc\n")
        with self.assertRaises(TypeError):
            db.select(["v"], order_by=[("v", "ASC")])
        untyped = InMemoryDB("v\nabc\n5\n", typed=False)
        self.assertEqual(untyped.select(["v"], order_by=[("v", "ASC")]), [{"v": "5"}, {"v": "abc"}])

    def test_order_does_not_change_the_table(self):
        db = people()
        db.select(["name"], order_by=[("name", "DESC")])
        self.assertEqual(names(db.select(["name"])), ["Ann", "Bob", "Cid", "Dee", "Eve"])


class AggregateTest(unittest.TestCase):
    ALL = [("COUNT", "*"), ("COUNT", "age"), ("SUM", "age"), ("AVG", "age"),
           ("MIN", "age"), ("MAX", "age")]

    def test_whole_table(self):
        self.assertEqual(people().aggregate(self.ALL), [
            {"COUNT(*)": 5, "COUNT(age)": 4, "SUM(age)": 122, "AVG(age)": 30.5,
             "MIN(age)": 17, "MAX(age)": 45}])

    def test_group_by(self):
        rows = people().aggregate([("COUNT", "*"), ("AVG", "age")], group_by=["city"])
        self.assertEqual(rows, [{"city": "NYC", "COUNT(*)": 3, "AVG(age)": 92 / 3},
                                {"city": "LA", "COUNT(*)": 2, "AVG(age)": 30.0}])

    def test_where_runs_first(self):
        rows = people().aggregate([("MIN", "name")], where=[("age", ">=", 30)], group_by=["city"])
        self.assertEqual(rows, [{"city": "NYC", "MIN(name)": "Ann"}, {"city": "LA", "MIN(name)": "Cid"}])

    def test_no_rows(self):
        nothing = [("age", ">", 1000)]
        self.assertEqual(people().aggregate(self.ALL, where=nothing), [
            {"COUNT(*)": 0, "COUNT(age)": 0, "SUM(age)": None, "AVG(age)": None,
             "MIN(age)": None, "MAX(age)": None}])
        self.assertEqual(people().aggregate(self.ALL, where=nothing, group_by=["city"]), [])

    def test_missing_group_key_is_a_group(self):
        rows = people().aggregate([("COUNT", "*")], group_by=["age"])
        self.assertEqual(rows[-1], {"age": None, "COUNT(*)": 1})
        self.assertEqual(rows[0], {"age": 30, "COUNT(*)": 2})

    def test_numeric_strings(self):
        db = InMemoryDB("v\n10\n9\n", typed=False)
        self.assertEqual(db.aggregate([("SUM", "v"), ("MIN", "v"), ("MAX", "v")]),
                         [{"SUM(v)": 19, "MIN(v)": "9", "MAX(v)": "10"}])

    def test_extreme_ties_return_the_earliest_cell(self):
        for cells, first in ((['"5"', "5"], "5"), (["5", '"5"'], 5)):
            db = InMemoryDB("v\n" + "\n".join(cells))
            self.assertEqual(db.aggregate([("MIN", "v"), ("MAX", "v")]),
                             [{"MIN(v)": first, "MAX(v)": first}])

    def test_column_named_star(self):
        self.assertEqual(InMemoryDB("*\n5\n\n7\n").aggregate([("SUM", "*"), ("COUNT", "*")]),
                         [{"SUM(*)": 12, "COUNT(*)": 2}])

    def test_errors(self):
        with self.assertRaises(TypeError):
            people().aggregate([("SUM", "city")])
        for aggregates, group_by in [([("MEDIAN", "age")], None), ([("SUM", "*")], None),
                                     ([("SUM", "nope")], None), ([], None),
                                     ([("SUM", "age")] * 2, None), ([("SUM", "age")], ["nope"])]:
            with self.subTest(aggregates=aggregates), self.assertRaises(ValueError):
                people().aggregate(aggregates, group_by=group_by)


class MutationTest(unittest.TestCase):
    def test_insert(self):
        db = people()
        db.insert({"name": "Abe", "age": 31})
        self.assertEqual(db.select(["name", "city"], where=[("age", "==", 31)]),
                         [{"name": "Abe", "city": None}])
        self.assertEqual(names(db.select(["name"], order_by=[("name", "ASC")]))[0], "Abe")

    def test_insert_copies_its_argument(self):
        db, row = people(), {"name": "Abe"}
        db.insert(row)
        row["name"] = "changed"
        self.assertEqual(names(db.select(["name"]))[-1], "Abe")

    def test_insert_into_an_untyped_table(self):
        db = InMemoryDB("v\n10\n", typed=False)
        db.insert({"v": 9})
        self.assertEqual(db.select(["v"], order_by=[("v", "ASC")]), [{"v": "9"}, {"v": "10"}])

    def test_bad_values(self):
        for action in (lambda db, row: db.insert(row), lambda db, row: db.update(row)):
            db = people()
            for row, error in [({"nope": 1}, ValueError), ({"age": float("inf")}, ValueError),
                               ({"age": [1]}, TypeError), ({"age": True}, TypeError)]:
                with self.subTest(row=row), self.assertRaises(error):
                    action(db, row)
            self.assertEqual(db.select(db.columns), people().select(db.columns))

    def test_update(self):
        db = people()
        self.assertEqual(db.update({"age": 18, "city": "SF"}, where=[("age", "<", 18)]), 1)
        self.assertEqual(db.select(["name", "age"], where=[("city", "==", "SF")]),
                         [{"name": "Bob", "age": 18}])
        self.assertEqual(db.update({"age": None}), 5)
        self.assertEqual(db.aggregate([("COUNT", "age")]), [{"COUNT(age)": 0}])
        with self.assertRaises(ValueError):
            db.update({})

    def test_delete(self):
        db = people()
        self.assertEqual(db.delete(where=[("city", "==", "NYC"), ("age", ">=", 30)]), 2)
        self.assertEqual(names(db.select(["name"])), ["Bob", "Cid", "Eve"])
        self.assertEqual(db.delete(where=[("age", ">", 99)]), 0)
        self.assertEqual(db.delete(), 3)
        self.assertEqual(db.select(["name"]), [])

    def test_change_of_the_filtered_column_and_equal_rows(self):
        db = InMemoryDB("v,w\n1,a\n1,a\n2,b\n")
        self.assertEqual(db.update({"v": 2}, where=[("v", "==", 1)]), 2)
        self.assertEqual(db.update({"w": "c"}, where=[("w", "==", "b")]), 1)
        self.assertEqual(db.delete(where=[("w", "==", "a")]), 2)
        self.assertEqual(db.select(["v", "w"]), [{"v": 2, "w": "c"}])

    def test_failed_change_leaves_the_table_alone(self):
        db = InMemoryDB("v\n5\nabc\n")
        for action in (lambda: db.update({"v": 1}, where=[("v", ">", 0)]),
                       lambda: db.delete(where=[("v", ">", 0)])):
            with self.assertRaises(TypeError):
                action()
            self.assertEqual(db.select(["v"]), [{"v": 5}, {"v": "abc"}])


# ----------------------------------------------- slow reference implementation

def slow_match(cell, symbol, literal):
    if cell is None:
        return False
    sign = (cell > literal) - (cell < literal)
    return {"<": sign < 0, "<=": sign <= 0, "==": sign == 0,
            "!=": sign != 0, ">": sign > 0, ">=": sign >= 0}[symbol]


def slow_before(a, b, order_by):
    """True when row a must come strictly before row b."""
    for column, direction in order_by:
        x, y = a[column], b[column]
        if x == y:
            continue
        smaller = y is None or (x is not None and x < y)
        return smaller == (direction == "ASC")
    return False


def slow_select(table, columns, where, order_by):
    result = []
    for row in table:
        if all(slow_match(row[c], s, v) for c, s, v in where):
            spot = len(result)
            while spot and slow_before(row, result[spot - 1], order_by):
                spot -= 1
            result.insert(spot, row)
    return [{c: row[c] for c in columns} for row in result]


def slow_groups(table, where, column):
    """One pass over the table for each distinct key."""
    kept = slow_select(table, ["k", "x", "s"], where, [])
    keys = []
    for row in kept:
        if row["s"] not in keys:
            keys.append(row["s"])
    result = []
    for key in keys:
        values = [row[column] for row in kept if row["s"] == key and row[column] is not None]
        result.append({"s": key,
                       "COUNT(*)": len([1 for row in kept if row["s"] == key]),
                       f"COUNT({column})": len(values),
                       f"SUM({column})": sum(values) if values else None,
                       f"AVG({column})": sum(values) / len(values) if values else None,
                       f"MIN({column})": min(values) if values else None,
                       f"MAX({column})": max(values) if values else None})
    return result


class RandomTest(unittest.TestCase):
    def test_against_the_slow_version(self):
        rng = random.Random(7)
        pools = {"k": [None, 1, 2, 9, 10, -3], "x": [None, 0.25, 1.5, 10.75, 2],
                 "s": [None, "", "a", "b,c", 'q"', "10", "9"]}

        def random_where():
            result = []
            for _ in range(rng.randint(0, 2)):
                column = rng.choice("kxs")
                literal = rng.choice([v for v in pools[column] if v is not None])
                result.append((column, rng.choice(["<", "<=", "==", "!=", ">", ">="]), literal))
            return result

        def encode(value):
            if value is None:
                return ""
            if isinstance(value, str):
                return '"' + value.replace('"', '""') + '"'
            return str(value)

        for _ in range(400):
            table = [{c: rng.choice(pools[c]) for c in "kxs"} for _ in range(rng.randint(0, 12))]
            lines = ["k,x,s"] + [",".join(encode(row[c]) for c in "kxs") for row in table]
            db = InMemoryDB("\n".join(lines))
            for _ in range(6):
                action = rng.random()
                where = random_where()
                if action < 0.15:
                    row = {c: rng.choice(pools[c]) for c in "kxs"}
                    db.insert(row)
                    table.append(row)
                elif action < 0.3:
                    column = rng.choice("kxs")
                    value = rng.choice(pools[column])
                    hit = [r for r in table if all(slow_match(r[c], s, v) for c, s, v in where)]
                    self.assertEqual(db.update({column: value}, where), len(hit))
                    for row in hit:
                        row[column] = value
                elif action < 0.4 and where:
                    keep = [r for r in table if not all(slow_match(r[c], s, v) for c, s, v in where)]
                    self.assertEqual(db.delete(where), len(table) - len(keep))
                    table = keep
                order_by = [(c, rng.choice(["ASC", "DESC"]))
                            for c in rng.sample("kxs", rng.randint(0, 3))]
                columns = rng.sample("kxs", rng.randint(1, 3))
                where = random_where()
                self.assertEqual(db.select(columns, where, order_by),
                                 slow_select(table, columns, where, order_by))
                column = rng.choice("kx")
                aggregates = [("COUNT", "*")] + [(f, column) for f in
                                                 ("COUNT", "SUM", "AVG", "MIN", "MAX")]
                self.assertEqual(db.aggregate(aggregates, where, ["s"]),
                                 slow_groups(table, where, column))


if __name__ == "__main__":
    unittest.main()

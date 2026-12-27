import random
import sqlite3
import unittest
from itertools import count, islice

from solution import (
    inner_join,
    join_data_set,
    join_sorted_streams,
    join_tables,
    left_join,
)

PAYMENTS = [
    "payment_id,merchant_id,amount",
    "p1,m1,500",
    "p2,m2,120",
    "p3,m9,75",
    "p4,m1,60",
]
MERCHANTS = [
    "merchant_id,name,country",
    "m1,Acme,US",
    "m2,Blue Cafe,CA",
    "m3,Corner Books,US",
]
CONTACTS = ["merchant_id,contact", "m1,billing", "m2,support", "m1,legal"]


def brute_join(left, right, left_keys, right_keys, how):
    """Compare every left row with every right row. No quoting and no name clashes."""
    lh, *lrows = [line.split(",") for line in left]
    rh, *rrows = [line.split(",") for line in right]
    extra = [n for n in rh if n not in right_keys]
    out = [",".join(lh + extra)]
    used = set()
    for lrow in lrows:
        a = dict(zip(lh, lrow))
        hits = 0
        for j, rrow in enumerate(rrows):
            b = dict(zip(rh, rrow))
            if all(a[x] == b[y] and a[x] != "" for x, y in zip(left_keys, right_keys)):
                hits += 1
                used.add(j)
                out.append(",".join(lrow + [b[n] for n in extra]))
        if hits == 0 and how in ("left", "full"):
            out.append(",".join(lrow + [""] * len(extra)))
    if how in ("right", "full"):
        for j, rrow in enumerate(rrows):
            if j not in used:
                b = dict(zip(rh, rrow))
                back = dict(zip(left_keys, right_keys))
                out.append(",".join([b[back[n]] if n in back else "" for n in lh]
                                    + [b[n] for n in extra]))
    return out


def random_table(rng, names, prefix, key_names, keys, max_rows=8):
    """Rows whose non-key fields are unique labels, or empty now and then."""
    lines = [",".join(names)]
    for i in range(rng.randint(0, max_rows)):
        lines.append(",".join(
            rng.choice(keys) if n in key_names else rng.choice([f"{prefix}{i}{n}"] * 4 + [""])
            for n in names
        ))
    return lines


class PartOneAndTwo(unittest.TestCase):
    def test_inner_example(self):
        self.assertEqual(inner_join(PAYMENTS, MERCHANTS, "merchant_id"), [
            "payment_id,merchant_id,amount,name,country",
            "p1,m1,500,Acme,US",
            "p2,m2,120,Blue Cafe,CA",
            "p4,m1,60,Acme,US",
        ])

    def test_left_example(self):
        self.assertEqual(left_join(PAYMENTS, MERCHANTS, "merchant_id"), [
            "payment_id,merchant_id,amount,name,country",
            "p1,m1,500,Acme,US",
            "p2,m2,120,Blue Cafe,CA",
            "p3,m9,75,,",
            "p4,m1,60,Acme,US",
        ])

    def test_repeated_right_key_is_rejected(self):
        for join in (inner_join, left_join):
            with self.assertRaises(ValueError):
                join(PAYMENTS, CONTACTS, "merchant_id")
            # The repeated key is rejected even when no left row uses it.
            with self.assertRaises(ValueError):
                join(["k", "a"], ["k,v", "z,1", "z,2"], "k")

    def test_repeated_empty_right_key_is_allowed(self):
        right = ["k,v", ",1", ",2", "a,3"]
        self.assertEqual(inner_join(["k", "a", ""], right, "k"), ["k,v", "a,3"])
        self.assertEqual(left_join(["k", "a", ""], right, "k"), ["k,v", "a,3", ","])


class PartThreeAndFour(unittest.TestCase):
    def test_one_to_many_example(self):
        self.assertEqual(join_data_set(PAYMENTS, CONTACTS, "merchant_id"), [
            "payment_id,merchant_id,amount,contact",
            "p1,m1,500,billing",
            "p1,m1,500,legal",
            "p2,m2,120,support",
            "p3,m9,75,",
            "p4,m1,60,billing",
            "p4,m1,60,legal",
        ])

    def test_skip_unmatched_example(self):
        self.assertEqual(
            join_data_set(PAYMENTS, CONTACTS, "merchant_id", skip_unmatched=True), [
                "payment_id,merchant_id,amount,contact",
                "p1,m1,500,billing",
                "p1,m1,500,legal",
                "p2,m2,120,support",
                "p4,m1,60,billing",
                "p4,m1,60,legal",
            ])

    def test_match_with_empty_right_fields_is_not_skipped(self):
        self.assertEqual(
            join_data_set(["k", "a", "b"], ["k,v", "a,"], "k", skip_unmatched=True),
            ["k,v", "a,"])

    def test_key_position_differs_and_key_column_appears_once(self):
        self.assertEqual(
            join_data_set(["a,k,b", "1,x,2"], ["c,d,k", "3,4,x"], "k"),
            ["a,k,b,c,d", "1,x,2,3,4"])

    def test_empty_keys_never_match(self):
        left, right = ["k,a", ",1"], ["k,b", ",2"]
        self.assertEqual(join_data_set(left, right, "k"), ["k,a,b", ",1,"])
        self.assertEqual(join_data_set(left, right, "k", True), ["k,a,b"])

    def test_keys_compare_exactly(self):
        left = ["k", "m1", "M1", " m1", "01"]
        right = ["k,v", "m1,x", "1,y"]
        self.assertEqual(join_data_set(left, right, "k", True), ["k,v", "m1,x"])

    def test_digits_from_other_scripts_are_other_keys(self):
        self.assertEqual(join_data_set(["k", "1", "\u0661", "0", "-0"], ["k,v", "\u0661,x", "0,y"], "k"),
                         ["k,v", "1,", "\u0661,x", "0,y", "-0,"])

    def test_header_only_tables(self):
        self.assertEqual(join_data_set(["k,a"], ["k,b", "x,1"], "k"), ["k,a,b"])
        self.assertEqual(join_data_set(["k,a", "x,1"], ["k,b"], "k"), ["k,a,b", "x,1,"])
        self.assertEqual(join_data_set(["k"], ["k"], "k"), ["k"])

    def test_right_table_with_only_the_key(self):
        self.assertEqual(
            join_data_set(["k", "x", "y"], ["k", "x", "x"], "k"), ["k", "x", "x", "y"])

    def test_clashing_column_names(self):
        self.assertEqual(
            join_data_set(["k,name", "x,1"], ["k,name", "x,2"], "k"),
            ["k,name,right_name", "x,1,2"])
        with self.assertRaises(ValueError):
            join_data_set(["k,name,right_name"], ["k,name"], "k")
        with self.assertRaises(ValueError):
            join_data_set(["k,name"], ["k,name,right_name"], "k")

    def test_quote_is_an_ordinary_character(self):
        self.assertEqual(
            join_data_set(['k,a', 'x,"q'], ['k,b', 'x,r"'], "k"), ['k,a,b', 'x,"q,r"'])

    def test_inputs_are_not_changed(self):
        left, right = list(PAYMENTS), list(CONTACTS)
        join_data_set(left, right, "merchant_id")
        self.assertEqual((left, right), (PAYMENTS, CONTACTS))

    def test_bad_input(self):
        good = ["k,a", "x,1"]
        bad_tables = [
            [], "k,a", ["k,a", "x"], ["k,a", "x,1,2"], ["k,a", ""],
            ["k,k"], ["k,"], [""], ["a,b"], ["k,a", "x,1\n"], ["k,a", "x\r,1"],
        ]
        for bad in bad_tables:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    join_data_set(bad, ["k,b", "x,1"], "k")
                with self.assertRaises(ValueError):
                    join_data_set(["k,c", "x,1"], bad, "k")
                with self.assertRaises(ValueError):
                    list(join_sorted_streams(bad, ["k,b", "x,1"], "k"))
                with self.assertRaises(ValueError):
                    list(join_sorted_streams(["k,c", "x,1"], bad, "k"))
        with self.assertRaises(ValueError):
            join_data_set(good, good, "K")

    def test_large_input(self):
        n = 100_000
        left = ["k,a"] + [f"{i},{i}" for i in range(n)]
        right = ["k,b"] + [f"{i},{-i}" for i in reversed(range(0, 2 * n, 2))]
        out = join_data_set(left, right, "k", skip_unmatched=True)
        self.assertEqual(len(out), n // 2 + 1)
        self.assertEqual(out[-1], f"{n - 2},{n - 2},{2 - n}")


class GeneralJoin(unittest.TestCase):
    LEFT = ["cust,region,amt", "a,eu,1", "b,us,2", "a,us,3", "c,,4"]
    RIGHT = ["zone,id,tier", "us,a,gold", "eu,b,none", "us,a,new", ",c,x"]

    def run_join(self, how):
        return join_tables(self.LEFT, self.RIGHT, ["cust", "region"], ["id", "zone"], how)

    def test_two_keys_with_different_names(self):
        head = ["cust,region,amt,tier"]
        both = ["a,us,3,gold", "a,us,3,new"]
        self.assertEqual(self.run_join("inner"), head + both)
        self.assertEqual(
            self.run_join("left"), head + ["a,eu,1,", "b,us,2,"] + both + ["c,,4,"])
        self.assertEqual(self.run_join("right"), head + both + ["b,eu,,none", "c,,,x"])
        self.assertEqual(
            self.run_join("full"),
            head + ["a,eu,1,", "b,us,2,"] + both + ["c,,4,", "b,eu,,none", "c,,,x"])

    def test_defaults(self):
        self.assertEqual(
            join_tables(PAYMENTS, MERCHANTS, ["merchant_id"]),
            inner_join(PAYMENTS, MERCHANTS, "merchant_id"))

    def test_key_parts_do_not_run_together(self):
        self.assertEqual(
            join_tables(["p,q", "ab,c"], ["p,q,v", "a,bc,1"], ["p", "q"]), ["p,q,v"])

    def test_right_column_named_like_the_left_key(self):
        self.assertEqual(
            join_tables(["cust", "a"], ["id,cust", "a,z"], ["cust"], ["id"]),
            ["cust,right_cust", "a,z"])

    def test_quoted_fields(self):
        left = ["id,note", 'm1,"say ""hi"""', '"m,2",plain']
        right = ["id,name", 'm1,"Acme, Inc."', '"m,2","two\nlines"', '"m3",""']
        self.assertEqual(join_tables(left, right, ["id"], how="full", quoted=True), [
            "id,note,name",
            'm1,"say ""hi""","Acme, Inc."',
            '"m,2",plain,"two\nlines"',
            "m3,,",
        ])

    def test_quoted_blank_row_is_one_empty_field(self):
        self.assertEqual(
            join_tables(["k", "", '""'], ["k,v"], ["k"], how="left", quoted=True),
            ["k,v", ",", ","])

    def test_field_over_the_csv_limit(self):
        for size, fits in ((131072, True), (131073, False)):
            table = ["k,a", f'x,"{"y" * size}"']
            if fits:
                self.assertEqual(len(join_tables(table, ["k", "x"], ["k"], quoted=True)[1]), size + 2)
            else:
                with self.assertRaises(ValueError):
                    join_tables(table, ["k", "x"], ["k"], quoted=True)

    def test_every_column_is_a_key(self):
        names = [f"c{i}" for i in range(50)]
        row = ",".join(str(i) for i in range(50))
        flipped = ",".join(reversed(row.split(",")))
        self.assertEqual(
            join_tables([",".join(names), row], [",".join(reversed(names)), flipped, row],
                        names, how="full"),
            [",".join(names), row, flipped])

    def test_bad_quoting(self):
        for row in ['x,"open', 'x,"a"b', "x,1\n", "x\n,1"]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                join_tables(["k,a", row], ["k"], ["k"], quoted=True)

    def test_bad_arguments(self):
        t = ["k,a", "x,1"]
        u = ["k,b", "x,1"]
        for args in [("k",), ([],), (["k", "k"],), (["k"], ["k", "b"]), (["k"], "k"),
                     (["k"], []), (["z"],), (["k"], ["a"]), (["k"], None, "outer")]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                join_tables(t, u, *args)


class SortedStreams(unittest.TestCase):
    def test_example_sorted(self):
        left = ["k,a", ",0", "m1,1", "m1,2", "m10,3", "m3,4", "m9,5"]
        right = ["b,k", "w,", "x,m0", "y,m1", "z,m1", "q,m3", "r,m4", "s,m99"]
        expected = ["k,a,b", ",0,", "m1,1,y", "m1,1,z", "m1,2,y", "m1,2,z",
                    "m10,3,", "m3,4,q", "m9,5,"]
        self.assertEqual(list(join_sorted_streams(iter(left), iter(right), "k")), expected)

    def test_unsorted_input(self):
        good = ["k,a", "a,1", "b,1"]
        bad = ["k,b", "b,1", "a,1"]
        with self.assertRaises(ValueError):
            list(join_sorted_streams(bad, good, "k"))
        with self.assertRaises(ValueError):
            list(join_sorted_streams(good, bad, "k"))
        with self.assertRaises(ValueError):  # the bad order is after the last left key
            list(join_sorted_streams(["k,a", "a,1"], ["k,b", "a,1", "z,1", "y,1"], "k"))

    def test_rows_come_out_before_the_input_ends(self):
        def endless(name):
            yield f"k,{name}"
            for i in count():
                yield f"{i:09d},{i}"
        out = join_sorted_streams(endless("a"), endless("b"), "k")
        self.assertEqual(
            list(islice(out, 3)), ["k,a,b", "000000000,0,0", "000000001,1,1"])


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(30)
        keys = ["", "a", "b", "c", "ab", "d"]
        for _ in range(1500):
            left = random_table(rng, rng.sample(["k", "a", "b"], 3), "L", ["k"], keys)
            right = random_table(rng, rng.sample(["k", "c", "d"], 3), "R", ["k"], keys)
            for skip in (False, True):
                want = brute_join(left, right, ["k"], ["k"], "inner" if skip else "left")
                self.assertEqual(join_data_set(left, right, "k", skip), want)

    def test_general_join_against_brute_force(self):
        rng = random.Random(31)
        keys = ["", "a", "b", "ab"]
        for _ in range(1000):
            left = random_table(rng, rng.sample(["k", "j", "a"], 3), "L", ["k", "j"], keys)
            right = random_table(rng, rng.sample(["x", "y", "c"], 3), "R", ["x", "y"], keys)
            for how in ("inner", "left", "right", "full"):
                want = brute_join(left, right, ["k", "j"], ["x", "y"], how)
                for quoted in (False, True):
                    self.assertEqual(
                        join_tables(left, right, ["k", "j"], ["x", "y"], how, quoted), want)

    def test_sorted_streams_against_brute_force(self):
        rng = random.Random(32)
        keys = ["", "a", "b", "c", "ab", "d", "e"]
        for _ in range(1500):
            left = random_table(rng, ["k", "a"], "L", ["k"], keys)
            right = random_table(rng, ["k", "c"], "R", ["k"], keys)
            left[1:] = sorted(left[1:], key=lambda r: r.split(",")[0])
            right[1:] = sorted(right[1:], key=lambda r: r.split(",")[0])
            for skip in (False, True):
                want = brute_join(left, right, ["k"], ["k"], "inner" if skip else "left")
                self.assertEqual(list(join_sorted_streams(left, right, "k", skip)), want)

    def test_against_sqlite(self):
        rng = random.Random(33)
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE l (n INTEGER PRIMARY KEY, k TEXT, a TEXT)")
        db.execute("CREATE TABLE r (n INTEGER PRIMARY KEY, k TEXT, b TEXT)")
        for _ in range(150):
            left = random_table(rng, ["k", "a"], "L", ["k"], ["", "a", "b", "c"])
            right = random_table(rng, ["k", "b"], "R", ["k"], ["", "a", "b", "c"])
            for name, table in (("l", left), ("r", right)):
                db.execute(f"DELETE FROM {name}")
                db.executemany(f"INSERT INTO {name} VALUES (?, NULLIF(?, ''), ?)",
                               [(i, *row.split(",")) for i, row in enumerate(table[1:])])
            for skip, word in ((False, "LEFT"), (True, "INNER")):
                rows = db.execute(
                    "SELECT COALESCE(l.k, ''), l.a, COALESCE(r.b, '') "
                    f"FROM l {word} JOIN r ON l.k = r.k ORDER BY l.n, r.n").fetchall()
                self.assertEqual(join_data_set(left, right, "k", skip),
                                 ["k,a,b"] + [",".join(row) for row in rows])
        db.close()


if __name__ == "__main__":
    unittest.main()

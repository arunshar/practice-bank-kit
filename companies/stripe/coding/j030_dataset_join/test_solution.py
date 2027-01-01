import random
import sqlite3
import unittest
from itertools import count, islice

from solution import join_data_set, join_sorted_streams, join_tables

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

# The join column is first in one file and second in the other.
CUSTOMERS = ["payment_id,customer_name,amount", "p_001,Alice,100", "p_999,Orphan,50"]
PROCESSORS = ["processor_ref,payment_id,status", "r_a1,p_001,SETTLED"]
HEADER = "payment_id,customer_name,amount,processor_ref,payment_id,status"


def brute_data_set(field, customers, processors, skip):
    """Compare every customer row with every processor row."""
    ch, *crows = [line.split(",") for line in customers]
    ph, *prows = [line.split(",") for line in processors]
    out = [",".join(ch + ph)]
    for crow in crows:
        found = [prow for prow in prows if prow[ph.index(field)] == crow[ch.index(field)]]
        if not found and not skip:
            found = [[""] * len(ph)]
        out += [",".join(crow + prow) for prow in found]
    return out


def brute_join(left, right, left_keys, right_keys, how):
    """The rules of join_tables, without quoting and without name clashes."""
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


class Parts(unittest.TestCase):
    def test_part_1_every_row_has_one_match(self):
        processors = ["processor_ref,payment_id", "r_2,p_2", "r_1,p_1"]
        self.assertEqual(
            join_data_set("payment_id", ["payment_id,amount", "p_1,100", "p_2,50"], processors, False),
            ["payment_id,amount,processor_ref,payment_id", "p_1,100,r_1,p_1", "p_2,50,r_2,p_2"],
        )

    def test_part_2_source_example(self):
        self.assertEqual(join_data_set("payment_id", CUSTOMERS, PROCESSORS, False), [
            HEADER,
            "p_001,Alice,100,r_a1,p_001,SETTLED",
            "p_999,Orphan,50,,,",
        ])

    def test_part_3_order_from_the_source(self):
        customers = ["payment_id", "p_001", "p_002"]
        processors = ["ref,payment_id", "r_b1,p_002", "r_a1,p_001", "r_b2,p_002", "r_a2,p_001"]
        self.assertEqual(join_data_set("payment_id", customers, processors, False), [
            "payment_id,ref,payment_id",
            "p_001,r_a1,p_001", "p_001,r_a2,p_001", "p_002,r_b1,p_002", "p_002,r_b2,p_002",
        ])

    def test_part_4_skip_unmatched(self):
        self.assertEqual(
            join_data_set("payment_id", CUSTOMERS, PROCESSORS, True),
            [HEADER, "p_001,Alice,100,r_a1,p_001,SETTLED"],
        )

    def test_default_flag_keeps_unmatched_rows(self):
        self.assertEqual(
            join_data_set("payment_id", CUSTOMERS, PROCESSORS),
            join_data_set("payment_id", CUSTOMERS, PROCESSORS, False),
        )

    def test_repeated_customer_keys_each_get_all_matches(self):
        self.assertEqual(
            join_data_set("k", ["k,a", "x,1", "y,2", "x,3"], ["k,b", "x,4", "x,5"], True),
            ["k,a,k,b", "x,1,x,4", "x,1,x,5", "x,3,x,4", "x,3,x,5"],
        )

    def test_header_only_files(self):
        self.assertEqual(join_data_set("k", ["k,a"], ["k,b", "x,1"], False), ["k,a,k,b"])
        self.assertEqual(join_data_set("k", ["k,a", "x,1"], ["k,b"], False), ["k,a,k,b", "x,1,,"])
        self.assertEqual(join_data_set("k", ["k,a", "x,1"], ["k,b"], True), ["k,a,k,b"])
        self.assertEqual(join_data_set("k", ["k"], ["k"], False), ["k,k"])

    def test_empty_key_matches_an_empty_key(self):
        customers, processors = ["k,a", ",1", "x,2"], ["k,b", ",3", ",4"]
        self.assertEqual(
            join_data_set("k", customers, processors, False),
            ["k,a,k,b", ",1,,3", ",1,,4", "x,2,,"],
        )
        self.assertEqual(
            join_data_set("k", customers, processors, True), ["k,a,k,b", ",1,,3", ",1,,4"]
        )

    def test_match_with_empty_fields_is_not_skipped(self):
        self.assertEqual(
            join_data_set("k", ["k", "a", ""], ["v,k", ",a", ","], True), ["k,v,k", "a,,a", ",,"]
        )

    def test_keys_compare_exactly(self):
        customers = ["k", "m1", "M1", " m1", "01", "\u0661"]
        self.assertEqual(
            join_data_set("k", customers, ["k,v", "m1,x", "1,y"], True), ["k,k,v", "m1,m1,x"]
        )

    def test_same_names_are_kept_as_they_are(self):
        self.assertEqual(
            join_data_set("k", ["k,name", "x,1"], ["name,k", "2,x"], False),
            ["k,name,name,k", "x,1,2,x"],
        )

    def test_first_column_with_the_name_is_used(self):
        joined = ["k,a,k,b", "x,1,,", "y,2,y,3"]
        self.assertEqual(
            join_data_set("k", joined, ["k,c", "x,7", "y,8"], False),
            ["k,a,k,b,k,c", "x,1,,,x,7", "y,2,y,3,y,8"],
        )

    def test_quote_is_an_ordinary_character(self):
        self.assertEqual(
            join_data_set("k", ['k,a', 'x,"q'], ['k,b', 'x,r"'], False), ['k,a,k,b', 'x,"q,x,r"']
        )

    def test_inputs_are_not_changed(self):
        customers, processors = list(CUSTOMERS), list(PROCESSORS)
        join_data_set("payment_id", customers, processors, False)
        self.assertEqual((customers, processors), (CUSTOMERS, PROCESSORS))

    def test_join_column_with_an_empty_name(self):
        # A check such as `if not field_name` would refuse this valid call.
        self.assertEqual(
            join_data_set("", [",a", "x,1", "y,2"], ["b,", "3,x"], False),
            [",a,b,", "x,1,3,x", "y,2,,"],
        )

    def test_bad_row_that_no_customer_needs_is_still_an_error(self):
        for processors in (["k,b", "x,1", "zz"], ["k,b", "x,1", "zz,1,2"]):
            with self.subTest(processors=processors):
                with self.assertRaises(ValueError):
                    join_data_set("k", ["k,a", "x,1"], processors, True)
                with self.assertRaises(ValueError):
                    list(join_sorted_streams("k", ["k,a", "x,1"], processors, True))

    def test_bad_input(self):
        good = ["k,b", "x,1"]
        for bad in (
            [], "k,a", ["k,a", "x"], ["k,a", "x,1,2"], ["k,a", ""], [""], ["a,b"],
            ["k,a", "x,1\n"], ["k,a", "x\r,1"],
        ):
            for pair in ((bad, good), (good, bad)):
                with self.subTest(pair=pair):
                    with self.assertRaises(ValueError):
                        join_data_set("k", *pair, False)
                    with self.assertRaises(ValueError):
                        list(join_sorted_streams("k", *pair))
        with self.assertRaises(ValueError):
            join_data_set("K", good, good, False)

    def test_large_input(self):
        n = 100_000
        customers = ["k,a"] + [f"{i},{i}" for i in range(n)]
        processors = ["k,b"] + [f"{i},{-i}" for i in reversed(range(0, 2 * n, 2))]
        out = join_data_set("k", customers, processors, True)
        self.assertEqual(len(out), n // 2 + 1)
        self.assertEqual(out[-1], f"{n - 2},{n - 2},{n - 2},{2 - n}")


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
        self.assertEqual(join_tables(PAYMENTS, MERCHANTS, ["merchant_id"]), [
            "payment_id,merchant_id,amount,name,country",
            "p1,m1,500,Acme,US",
            "p2,m2,120,Blue Cafe,CA",
            "p4,m1,60,Acme,US",
        ])

    def test_clashing_column_names(self):
        self.assertEqual(
            join_tables(["k,name", "x,1"], ["k,name", "x,2"], ["k"]),
            ["k,name,right_name", "x,1,2"])
        for left, right in (
            (["k,name,right_name"], ["k,name"]), (["k,name"], ["k,name,right_name"]),
        ):
            with self.assertRaises(ValueError):
                join_tables(left, right, ["k"])

    def test_bad_tables(self):
        for bad in (["k,k"], ["k,"], [], ["k,a", "x"], "k,a"):
            for pair in ((bad, ["k,b"]), (["k,b"], bad)):
                with self.subTest(pair=pair), self.assertRaises(ValueError):
                    join_tables(*pair, ["k"])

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
        customers = ["k,a", ",0", "m1,1", "m1,2", "m10,3", "m3,4", "m9,5"]
        processors = ["b,k", "w,", "x,m0", "y,m1", "z,m1", "q,m3", "r,m4", "s,m99"]
        expected = [
            "k,a,b,k", ",0,w,", "m1,1,y,m1", "m1,1,z,m1", "m1,2,y,m1", "m1,2,z,m1",
            "m10,3,,", "m3,4,q,m3", "m9,5,,",
        ]
        self.assertEqual(
            list(join_sorted_streams("k", iter(customers), iter(processors))), expected
        )

    def test_unsorted_input(self):
        good = ["k,a", "a,1", "b,1"]
        bad = ["k,b", "b,1", "a,1"]
        for pair in (
            (bad, good), (good, bad),
            (["k,a", "a,1"], ["k,b", "a,1", "z,1", "y,1"]),  # wrong after the last customer
        ):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                list(join_sorted_streams("k", *pair))

    def test_rows_come_out_before_the_input_ends(self):
        def endless(name):
            yield f"k,{name}"
            for i in count():
                yield f"{i:09d},{i}"
        out = join_sorted_streams("k", endless("a"), endless("b"))
        self.assertEqual(
            list(islice(out, 3)),
            ["k,a,k,b", "000000000,0,000000000,0", "000000001,1,000000001,1"],
        )


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(30)
        keys = ["", "a", "b", "c", "ab", "d"]
        for _ in range(1500):
            left = random_table(rng, rng.sample(["k", "a", "b"], 3), "L", ["k"], keys)
            right = random_table(rng, rng.sample(["k", "c", "d"], 3), "R", ["k"], keys)
            for skip in (False, True):
                want = brute_data_set("k", left, right, skip)
                self.assertEqual(join_data_set("k", left, right, skip), want)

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
                want = brute_data_set("k", left, right, skip)
                self.assertEqual(list(join_sorted_streams("k", left, right, skip)), want)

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
                db.executemany(f"INSERT INTO {name} VALUES (?, ?, ?)",
                               [(i, *row.split(",")) for i, row in enumerate(table[1:])])
            for skip, word in ((False, "LEFT"), (True, "INNER")):
                rows = db.execute(
                    "SELECT l.k, l.a, COALESCE(r.k, ''), COALESCE(r.b, '') "
                    f"FROM l {word} JOIN r ON l.k = r.k ORDER BY l.n, r.n").fetchall()
                self.assertEqual(join_data_set("k", left, right, skip),
                                 ["k,a,k,b"] + [",".join(row) for row in rows])
        db.close()


if __name__ == "__main__":
    unittest.main()

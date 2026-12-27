import copy
import random
import time
import unittest
from fractions import Fraction

from solution import (
    MAX_FIELDS,
    MerchantDirectory,
    link_groups,
    linked_at_exactly_two_hops,
    linked_by_all_fields,
    linked_by_any_field,
    linked_by_score,
    linked_transitively,
    linked_within_two_hops,
    linked_within_two_hops_product,
)


def rec(record_id, name=None, email=None, company=None):
    return {"id": record_id, "name": name, "email": email, "company": company}


RECORDS = [
    rec("M1", "Acme", "a@x.test", "North"),
    rec("M2", "Acme Shop", "a@x.test", "North"),
    rec("M3", "Acme", "c@x.test", "North"),
    rec("M4", "Acme", "d@x.test", "West"),
    rec("M5", "Acme Shop", "e@x.test", "North"),
    rec("M6", "Bolt", "e@x.test", "West"),
    rec("M7", "", None, "North"),
]
WEIGHTS = {"email": 50, "name": 30, "company": 20}


# ------------------------------------------------- brute force for comparison

def pair_score(a, b, weights):
    return sum(w for f, w in weights.items() if a.get(f) and a.get(f) == b.get(f))


def brute_direct(records, target_id, weights, threshold):
    target = next(r for r in records if r["id"] == target_id)
    out = []
    for r in records:
        if r["id"] != target_id:
            score = pair_score(target, r, weights)
            if score >= threshold:
                out.append((r["id"], score))
    return out


def brute_two_hops(records, target_id, weights, threshold, join):
    direct = dict(brute_direct(records, target_id, weights, threshold))
    second = {}
    for middle, first in direct.items():
        for other, last in brute_direct(records, middle, weights, threshold):
            if other != target_id and other not in direct:
                second[other] = max(second.get(other, 0), join(first, last))
    out = []
    for r in records:
        if r["id"] in direct:
            out.append((r["id"], 1, direct[r["id"]]))
        elif r["id"] in second:
            out.append((r["id"], 2, second[r["id"]]))
    return out


def brute_hops(records, target_id, weights, threshold):
    hops = {target_id: 0}
    level = [target_id]
    while level:
        following = []
        for current in level:
            for other, _ in brute_direct(records, current, weights, threshold):
                if other not in hops:
                    hops[other] = hops[current] + 1
                    following.append(other)
        level = following
    return hops


class TestExamples(unittest.TestCase):
    def test_part_1(self):
        self.assertEqual(linked_by_any_field(RECORDS, "M1"), ["M2", "M3", "M4"])

    def test_part_2(self):
        self.assertEqual(linked_by_score(RECORDS, "M1", WEIGHTS, 50), [("M2", 70), ("M3", 50)])

    def test_part_3(self):
        self.assertEqual(linked_within_two_hops(RECORDS, "M1", WEIGHTS, 50),
                         [("M2", 1, 70), ("M3", 1, 50), ("M5", 2, 50)])

    def test_exactly_two(self):
        self.assertEqual(linked_at_exactly_two_hops(RECORDS, "M1", WEIGHTS, 50), [("M5", 50)])

    def test_product(self):
        self.assertEqual(linked_within_two_hops_product(RECORDS, "M1", WEIGHTS, 50),
                         [("M2", 1, Fraction(7, 10)), ("M3", 1, Fraction(1, 2)),
                          ("M5", 2, Fraction(7, 20))])

    def test_all_fields(self):
        self.assertEqual(linked_by_all_fields(RECORDS, "M1", ["name", "company"]), ["M3"])

    def test_transitive(self):
        self.assertEqual(linked_transitively(RECORDS, "M1", WEIGHTS, 50),
                         [("M2", 1), ("M3", 1), ("M5", 2), ("M6", 3)])

    def test_groups(self):
        self.assertEqual(link_groups(RECORDS, WEIGHTS, 50),
                         [["M1", "M2", "M3", "M5", "M6"], ["M4"], ["M7"]])

    def test_directory(self):
        directory = MerchantDirectory(WEIGHTS, 50)
        directory.add(RECORDS[0])
        self.assertEqual(directory.direct_links("M1"), [])
        for record in RECORDS[1:]:
            directory.add(record)
        self.assertEqual(directory.direct_links("M1"), [("M2", 70), ("M3", 50)])
        self.assertEqual(directory.direct_links("M7"), [])


class TestRules(unittest.TestCase):
    def test_threshold_is_inclusive(self):
        rows = [rec("a", "n", "e1"), rec("b", "n", "e2")]
        self.assertEqual(linked_by_score(rows, "a", WEIGHTS, 30), [("b", 30)])
        self.assertEqual(linked_by_score(rows, "a", WEIGHTS, 31), [])
        self.assertEqual(linked_transitively(rows, "a", WEIGHTS, 30), [("b", 1)])
        self.assertEqual(linked_transitively(rows, "a", WEIGHTS, 31), [])

    def test_second_link_threshold_is_inclusive(self):
        rows = [rec("a", None, "e1"), rec("m", "n", "e1"), rec("b", "n", "e2")]
        self.assertEqual(linked_within_two_hops(rows, "a", WEIGHTS, 30),
                         [("m", 1, 50), ("b", 2, 30)])
        self.assertEqual(linked_within_two_hops(rows, "a", WEIGHTS, 31), [("m", 1, 50)])

    def test_threshold_above_total_links_nothing(self):
        rows = [rec("a", "n", "e", "c"), rec("b", "n", "e", "c")]
        self.assertEqual(linked_by_score(rows, "a", WEIGHTS, 100), [("b", 100)])
        self.assertEqual(linked_within_two_hops(rows, "a", WEIGHTS, 101), [])
        self.assertEqual(link_groups(rows, WEIGHTS, 101), [["a"], ["b"]])

    def test_missing_values_never_match(self):
        rows = [{"id": "a"}, {"id": "b", "name": ""}, rec("c"), {"id": "d", "email": ""}]
        self.assertEqual(linked_by_any_field(rows, "a"), [])
        self.assertEqual(linked_by_any_field(rows, "b"), [])
        self.assertEqual(linked_by_all_fields(rows, "c", ["name"]), [])
        self.assertEqual(linked_within_two_hops(rows, "b", WEIGHTS, 1), [])
        self.assertEqual(link_groups(rows, WEIGHTS, 1), [["a"], ["b"], ["c"], ["d"]])

    def test_comparison_is_exact_and_stays_inside_one_field(self):
        rows = [rec("a", "Acme", "k"), rec("b", "acme", "x"), rec("c", "Acme ", "y"),
                rec("d", "k", "Acme")]
        self.assertEqual(linked_by_any_field(rows, "a"), [])
        self.assertEqual(linked_within_two_hops(rows, "a", WEIGHTS, 1), [])

    def test_two_shared_fields_give_one_result(self):
        rows = [rec("a", "n", "e"), rec("b", "n", "e")]
        self.assertEqual(linked_by_any_field(rows, "a"), ["b"])

    def test_no_duplicates_when_many_middles_reach_one_record(self):
        rows = [rec("t", None, "e")] + [rec(f"m{i}", "n", "e") for i in range(5)] + [rec("z", "n")]
        got = linked_within_two_hops(rows, "t", WEIGHTS, 30)
        self.assertEqual([r[0] for r in got], ["m0", "m1", "m2", "m3", "m4", "z"])
        self.assertEqual(got[-1], ("z", 2, 30))

    def test_direct_score_stays_when_a_two_hop_path_is_stronger(self):
        weights = {"email": 50, "name": 30, "phone": 60}
        rows = [{"id": "t", "name": "n", "email": "e", "phone": "p"},
                {"id": "m", "name": "x", "email": "e", "phone": "p"},
                {"id": "z", "name": "n", "email": "q", "phone": "r"}]
        rows.append({"id": "w", "name": "n", "email": "q", "phone": "r"})
        got = linked_within_two_hops(rows, "t", weights, 30)
        self.assertEqual(got, [("m", 1, 110), ("z", 1, 30), ("w", 1, 30)])

        # z links to t with 30, but t-m-z has a weakest link of 60.
        rows = [{"id": "t", "name": "n", "email": "e", "phone": "p"},
                {"id": "z", "name": "n", "acct": "9"},
                {"id": "m", "phone": "p", "acct": "9"}]
        weights = {"email": 50, "name": 30, "phone": 60, "acct": 70}
        self.assertEqual(linked_within_two_hops(rows, "t", weights, 30),
                         [("z", 1, 30), ("m", 1, 60)])

    def test_best_middle_can_differ_between_the_two_rules(self):
        # Path through m1 has scores 9 and 2. Path through m2 has scores 3 and 3.
        weights = {"a": 9, "b": 2, "c": 3, "d": 3}
        rows = [{"id": "t", "a": "1", "c": "1"}, {"id": "m1", "a": "1", "b": "1"},
                {"id": "m2", "c": "1", "d": "1"}, {"id": "z", "b": "1", "d": "1"}]
        self.assertEqual(linked_within_two_hops(rows, "t", weights, 2)[-1], ("z", 2, 3))
        self.assertEqual(linked_within_two_hops_product(rows, "t", weights, 2)[-1],
                         ("z", 2, Fraction(18, 17 * 17)))

    def test_third_hop_is_left_out(self):
        got = [r[0] for r in linked_within_two_hops(RECORDS, "M1", WEIGHTS, 50)]
        self.assertNotIn("M6", got)

    def test_order_follows_input(self):
        rows = list(reversed(RECORDS))
        self.assertEqual(linked_within_two_hops(rows, "M1", WEIGHTS, 50),
                         [("M5", 2, 50), ("M3", 1, 50), ("M2", 1, 70)])
        directory = MerchantDirectory(WEIGHTS, 1)
        for record in rows:
            directory.add(record)
        self.assertEqual(directory.direct_links("M1"), linked_by_score(rows, "M1", WEIGHTS, 1))

    def test_two_weak_fields_link_only_together(self):
        # name and company give 50 together, and neither is enough alone.
        rows = [rec("a", "n", "1", "c"), rec("b", "n", "2", "d"), rec("d", "m", "3", "c"),
                rec("e", "n", "4", "c"), rec("f", "q", "4", "d")]
        self.assertEqual(linked_within_two_hops(rows, "a", WEIGHTS, 50), [("e", 1, 50), ("f", 2, 50)])
        self.assertEqual(linked_transitively(rows, "a", WEIGHTS, 50), [("e", 1), ("f", 2)])
        self.assertEqual(link_groups(rows, WEIGHTS, 50), [["a", "e", "f"], ["b"], ["d"]])

    def test_target_is_not_its_own_second_hop(self):
        rows = [rec("a", "n", "e", "c"), rec("b", "n", "e", "c")]
        self.assertEqual(linked_within_two_hops(rows, "b", WEIGHTS, 1), [("a", 1, 100)])
        self.assertEqual(linked_at_exactly_two_hops(rows, "b", WEIGHTS, 1), [])

    def test_single_record(self):
        rows = [rec("a", "n")]
        self.assertEqual(linked_by_any_field(rows, "a"), [])
        self.assertEqual(linked_within_two_hops(rows, "a", WEIGHTS, 1), [])
        self.assertEqual(linked_transitively(rows, "a", WEIGHTS, 1), [])
        self.assertEqual(link_groups([], WEIGHTS, 1), [])

    def test_input_is_not_changed(self):
        rows, weights = copy.deepcopy(RECORDS), dict(WEIGHTS)
        linked_within_two_hops(rows, "M1", weights, 50)
        link_groups(rows, weights, 50)
        self.assertEqual((rows, weights), (RECORDS, WEIGHTS))


class TestBadInput(unittest.TestCase):
    def test_unknown_target(self):
        for bad in ("zz", "", None, 0, -1):
            with self.assertRaises(ValueError):
                linked_by_any_field(RECORDS, bad)
            with self.assertRaises(ValueError):
                linked_within_two_hops(RECORDS, bad, WEIGHTS, 50)
        with self.assertRaises(ValueError):
            linked_by_any_field([], "M1")
        with self.assertRaises(ValueError):
            MerchantDirectory(WEIGHTS, 50).direct_links("M1")

    def test_bad_records(self):
        for bad in ({"name": "x"}, {"id": ""}, {"id": 3}, {"id": "q", "email": 5}, "q"):
            with self.assertRaises(ValueError):
                linked_by_score([rec("a"), bad], "a", WEIGHTS, 1)
        with self.assertRaises(ValueError):
            linked_by_score([rec("a"), rec("a")], "a", WEIGHTS, 1)

    def test_bad_rule(self):
        for weights in ({}, {"email": 0}, {"email": -1}, {"email": 0.5}, {"email": True},
                        {"id": 1}, {"": 1}, ["email"]):
            with self.assertRaises(ValueError):
                linked_by_score(RECORDS, "M1", weights, 1)
        for threshold in (0, -1, 0.5, True, None):
            with self.assertRaises(ValueError):
                linked_by_score(RECORDS, "M1", WEIGHTS, threshold)

    def test_field_lists(self):
        for fields in ((), "email", ("email", "email"), ("id",), ("",), (3,)):
            with self.assertRaises(ValueError):
                linked_by_any_field(RECORDS, "M1", fields)
        many = {f"f{i}": 1 for i in range(MAX_FIELDS)}
        rows = [dict({f: "v" for f in many}, id=x) for x in "ab"]
        self.assertEqual(linked_within_two_hops(rows, "a", many, MAX_FIELDS),
                         [("b", 1, MAX_FIELDS)])
        with self.assertRaises(ValueError):
            linked_within_two_hops(rows, "a", dict(many, extra=1), 1)

    def test_directory_rejects_and_stays_unchanged(self):
        directory = MerchantDirectory(WEIGHTS, 30)
        directory.add(rec("a", "n"))
        for bad in (rec("a", "n"), {"id": "b", "name": "n", "email": 4}):
            with self.assertRaises(ValueError):
                directory.add(bad)
        self.assertEqual(directory.direct_links("a"), [])
        directory.add(rec("b", "n"))
        self.assertEqual(directory.direct_links("a"), [("b", 30)])


class TestRandomAndSize(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(19)
        for _ in range(1500):
            fields = ["f0", "f1", "f2", "f3"][: rng.randint(1, 4)]
            weights = {f: rng.randint(1, 6) for f in fields}
            threshold = rng.randint(1, sum(weights.values()) + 1)
            count, spread = rng.randint(1, 12), rng.randint(1, 5)
            rows = []
            for i in range(count):
                row = {"id": f"r{i}"}
                for f in fields:
                    row[f] = rng.choice([None, ""] + [str(v) for v in range(spread)] * 2)
                rows.append(row)
            target = f"r{rng.randrange(count)}"
            args = (rows, target, weights, threshold)

            direct = brute_direct(*args)
            self.assertEqual(linked_by_score(*args), direct)
            directory = MerchantDirectory(weights, threshold)
            for row in rows:
                directory.add(row)
            self.assertEqual(directory.direct_links(target), direct)

            ones = dict.fromkeys(fields, 1)
            self.assertEqual(linked_by_any_field(rows, target, fields),
                             [i for i, _ in brute_direct(rows, target, ones, 1)])
            self.assertEqual(linked_by_all_fields(rows, target, fields),
                             [i for i, _ in brute_direct(rows, target, ones, len(fields))])

            expected = brute_two_hops(*args, min)
            self.assertEqual(linked_within_two_hops(*args), expected)
            self.assertEqual(linked_at_exactly_two_hops(*args),
                             [(i, s) for i, h, s in expected if h == 2])
            total = sum(weights.values())
            self.assertEqual(
                linked_within_two_hops_product(*args),
                [(i, h, Fraction(s, total ** h))
                 for i, h, s in brute_two_hops(*args, lambda a, b: a * b)])

            hops = brute_hops(*args)
            self.assertEqual(linked_transitively(*args),
                             [(r["id"], hops[r["id"]]) for r in rows
                              if r["id"] in hops and r["id"] != target])
            groups, seen = [], set()
            for r in rows:
                if r["id"] not in seen:
                    members = brute_hops(rows, r["id"], weights, threshold)
                    seen.update(members)
                    groups.append([q["id"] for q in rows if q["id"] in members])
            self.assertEqual(link_groups(rows, weights, threshold), groups)

    def test_one_value_shared_by_many(self):
        # 10,000 middles and 10,000 second hop records all share one name.
        n = 10_000
        rows = [rec("t", None, "e")]
        rows += [rec(f"m{i}", "n", "e") for i in range(n)]
        rows += [rec(f"z{i}", "n") for i in range(n)]
        start = time.perf_counter()
        got = linked_within_two_hops(rows, "t", WEIGHTS, 30)
        self.assertEqual(len(got), 2 * n)
        self.assertEqual(got[-1], (f"z{n - 1}", 2, 30))
        self.assertEqual(len(linked_transitively(rows, "t", WEIGHTS, 30)), 2 * n)
        self.assertLess(time.perf_counter() - start, 5)

    def test_long_chain(self):
        n = 5_000
        rows = [rec(f"r{i}", f"n{(i + 1) // 2}", f"e{i // 2}") for i in range(n)]
        self.assertEqual(linked_transitively(rows, "r0", WEIGHTS, 30)[-1], (f"r{n - 1}", n - 1))
        self.assertEqual(len(link_groups(rows, WEIGHTS, 30)), 1)


if __name__ == "__main__":
    unittest.main()

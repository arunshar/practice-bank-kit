import copy
import random
import time
import unittest
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction

from solution import (
    MAX_FIELDS,
    MerchantDirectory,
    connected_records,
    directly_linked,
    link_groups,
    linked_at_exactly_two_hops,
    linked_by_all_fields,
    linked_by_any_field,
    linked_by_score,
    linked_through_one,
    linked_transitively,
    linked_within_two_hops,
    linked_within_two_hops_product,
    same_person_groups,
    same_person_pairs,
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


# ------------------------------------------------------ the reported user version

def user(user_id, name=None, email=None, company=None):
    return {"id": user_id, "name": name, "email": email, "company": company}


SOURCE_ROWS = [
    user(1, "Alice", "alice@gmail.com", "Stripe"),
    user(2, "Alicia", "alice@gmail.com", "Stripe"),
    user(3, "Alice", "alice@yahoo.com", "Google"),
    user(4, "Bob", "bob@gmail.com", "Stripe"),
]
LONGER_ROWS = SOURCE_ROWS + [user(5, "Alicia", "alicia@yahoo.com", "Stripe"),
                             user(6, "Ali", "alicia@yahoo.com", "Google")]
SHARES = {"name": 0.2, "email": 0.5, "company": 0.3}


class UnionFind:
    """The classic structure, with union by rank and path compression."""

    def __init__(self, names):
        self.parent = {name: name for name in names}
        self.rank = dict.fromkeys(self.parent, 0)

    def find(self, name):
        while self.parent[name] != name:
            self.parent[name] = self.parent[self.parent[name]]
            name = self.parent[name]
        return name

    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b:
            if self.rank[a] < self.rank[b]:
                a, b = b, a
            self.parent[b] = a
            self.rank[a] += self.rank[a] == self.rank[b]


def component_from_pairs(rows, weights, threshold, target):
    """Add up weights per pair from buckets of equal values, then join the strong pairs."""
    buckets = defaultdict(list)
    for row in rows:
        for field in weights:
            if row.get(field):
                buckets[field, row[field]].append(row["id"])
    score = defaultdict(Fraction)
    for (field, _), ids in buckets.items():
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                score[a, b] += weights[field]
    sets = UnionFind(row["id"] for row in rows)
    for (a, b), total in score.items():
        if total >= threshold:
            sets.union(a, b)
    return [row["id"] for row in rows if sets.find(row["id"]) == sets.find(target)]


class TestUserRecords(unittest.TestCase):
    def test_source_data(self):
        self.assertEqual(directly_linked(SOURCE_ROWS, SHARES, 0.5, 1), [2])
        self.assertEqual(linked_through_one(SOURCE_ROWS, SHARES, 0.5, 1), [2])
        self.assertEqual(connected_records(SOURCE_ROWS, SHARES, 0.5, 1), [1, 2])

    def test_longer_example(self):
        self.assertEqual(directly_linked(LONGER_ROWS, SHARES, 0.5, 1), [2])
        self.assertEqual(linked_through_one(LONGER_ROWS, SHARES, 0.5, 1), [2, 5])
        self.assertEqual(connected_records(LONGER_ROWS, SHARES, 0.5, 1), [1, 2, 5, 6])

    def test_lower_threshold(self):
        self.assertEqual(directly_linked(SOURCE_ROWS, SHARES, 0.3, 1), [2, 4])
        self.assertEqual(directly_linked(SOURCE_ROWS, SHARES, 0.2, 3), [1])
        self.assertEqual(linked_through_one(SOURCE_ROWS, SHARES, 0.2, 3), [1, 2, 4])
        self.assertEqual(connected_records(SOURCE_ROWS, SHARES, 0.3, 3), [3])

    def test_tie_is_exact_for_decimal_weights(self):
        rows = [user("a", "n", "e1", "c"), user("b", "n", "e2", "c")]
        weights = {"name": 0.1, "email": 0.2, "company": 0.7}
        self.assertLess(0.1 + 0.7, 0.8)  # the trap that plain floats fall into
        self.assertEqual(directly_linked(rows, weights, 0.8, "a"), ["b"])
        self.assertEqual(linked_through_one(rows, weights, 0.8, "a"), ["b"])
        self.assertEqual(connected_records(rows, weights, 0.8, "a"), ["a", "b"])
        self.assertEqual(directly_linked(rows, weights, 0.81, "a"), [])
        exact = {k: Decimal(str(v)) for k, v in weights.items()}
        self.assertEqual(directly_linked(rows, exact, Fraction(4, 5), "a"), ["b"])

    def test_thirds(self):
        rows = [user(1, "n", "e", "c"), user(2, "n", "e", "c"), user(3, "n", "e")]
        third = {"name": 1 / 3, "email": 1 / 3, "company": 1 / 3}  # the sum is not exactly 1
        self.assertEqual(directly_linked(rows, third, 0.66, 1), [2, 3])
        self.assertEqual(directly_linked(rows, dict.fromkeys(third, Fraction(1, 3)), 1, 1), [2])
        # Three floats of 1/3 add up to a little less than 1, and equal records still match fully.
        for find, expected in ((directly_linked, [2]), (linked_through_one, [2]),
                               (connected_records, [1, 2])):
            self.assertEqual(find(rows, third, 1, 1), expected)
        self.assertEqual(directly_linked(rows, third, 1 / 3, 3), [1, 2])

    def test_number_and_text_ids_stay_apart(self):
        rows = [user(1, "n", "e"), user("1", "m", "e"), user(2, "m", "f", "c"),
                user("2", "k", "f", "d")]
        self.assertEqual(directly_linked(rows, SHARES, 0.5, 1), ["1"])
        self.assertEqual(linked_through_one(rows, SHARES, 0.2, 1), ["1", 2])
        self.assertEqual(connected_records(rows, SHARES, 0.2, "1"), [1, "1", 2, "2"])

    def test_missing_values_and_single_row(self):
        rows = [{"id": 1}, {"id": 2, "name": ""}, user(3)]
        self.assertEqual(directly_linked(rows, SHARES, 0.1, 1), [])
        self.assertEqual(connected_records(rows, SHARES, 0.1, 2), [2])
        self.assertEqual(linked_through_one([user(7, "n")], SHARES, 0.1, 7), [])

    def test_bad_input(self):
        for weights in ({}, {"name": 0.5, "email": 0.4}, {"name": 0.5, "email": 0.6},
                        {"name": 1.5},
                        {"name": 1, "email": 0}, {"name": 1.2, "email": -0.2}, {"name": True},
                        {"name": "1"}, {"id": 1}, {"name": float("nan")}, {"name": float("inf")},
                        ["name"]):
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                directly_linked(SOURCE_ROWS, weights, 0.5, 1)
        for threshold in (0, -0.5, 1.01, True, None, "0.5", float("nan")):
            with self.subTest(threshold=threshold), self.assertRaises(ValueError):
                linked_through_one(SOURCE_ROWS, SHARES, threshold, 1)
        for target in (9, "1", None, True):
            with self.subTest(target=target), self.assertRaises(ValueError):
                connected_records(SOURCE_ROWS, SHARES, 0.5, target)
        for bad in (user(1, "x"), user(None), user(""), user(True), user(1.0), user(8, 5), "q"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                connected_records(SOURCE_ROWS + [bad], SHARES, 0.5, 2)

    def test_against_brute_force(self):
        rng = random.Random(45)
        for _ in range(500):
            fields = ["f0", "f1", "f2", "f3"][: rng.randint(1, 4)]
            cuts = sorted(rng.sample(range(1, 20), len(fields) - 1))
            shares = [b - a for a, b in zip([0] + cuts, cuts + [20])]
            weights = {f: Fraction(s, 20) for f, s in zip(fields, shares)}
            threshold = Fraction(rng.randint(1, 20), 20)
            count, spread = rng.randint(1, 12), rng.randint(1, 5)
            choices = [None, ""] + list("abcde")[:spread] * 2
            rows = [dict({f: rng.choice(choices) for f in fields}, id=i) for i in range(count)]
            target = rng.randrange(count)
            hops = brute_hops(rows, target, weights, threshold)
            floats = {f: float(w) for f, w in weights.items()}
            args = (rows, floats, float(threshold), target)
            self.assertEqual(directly_linked(*args), [i for i in range(count) if hops.get(i) == 1])
            self.assertEqual(linked_through_one(*args),
                             [i for i in range(count) if hops.get(i) in (1, 2)])
            component = [i for i in range(count) if i in hops]
            self.assertEqual(connected_records(*args), component)
            self.assertEqual(component_from_pairs(rows, weights, threshold, target), component)

    def test_large_shared_company(self):
        rows = [user(i, "n", f"e{i}", "c") for i in range(30_000)]
        start = time.perf_counter()
        self.assertEqual(len(connected_records(rows, SHARES, 0.5, 0)), 30_000)
        self.assertEqual(len(linked_through_one(rows, SHARES, 0.5, 0)), 29_999)
        self.assertLess(time.perf_counter() - start, 3)


def account(account_id, **metadata):
    return {"id": account_id, "metadata": metadata}


ACCOUNTS = [account("A", name="Ann", email="ann@x.test"),
            account("B", name="Ann", email="b@x.test"), account("C", name="Cy", email="b@x.test"),
            account("D", name="Dee", email="d@x.test"), account("E", email="")]


class TestSamePerson(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(same_person_pairs(ACCOUNTS), [("A", "B")])
        self.assertEqual(same_person_pairs(ACCOUNTS, ["name", "email"]), [("A", "B"), ("B", "C")])
        self.assertEqual(same_person_groups(ACCOUNTS), [["A", "B"], ["C"], ["D"], ["E"]])
        self.assertEqual(same_person_groups(ACCOUNTS, ["name", "email"]),
                         [["A", "B", "C"], ["D"], ["E"]])

    def test_value_does_not_match_another_field(self):
        rows = [account(1, name="x", email="y"), account(2, name="y", email="x")]
        self.assertEqual(same_person_pairs(rows, ["name", "email"]), [])
        self.assertEqual(same_person_groups(rows, ["name", "email"]), [[1], [2]])

    def test_empty_and_bad_input(self):
        self.assertEqual(same_person_pairs([]), [])
        self.assertEqual(same_person_groups([]), [])
        for bad in ([{"id": "A"}], [{"id": "A", "metadata": "Ann"}], [account("")],
                    [account("A")] * 2, [account("A", name=5)]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                same_person_groups(bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                same_person_pairs(bad)
        for fields in ("name", [], ["name", "name"], [""]):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                same_person_groups(ACCOUNTS, fields)

    def test_random_groups_follow_the_pairs(self):
        rng = random.Random(46)
        for _ in range(400):
            fields = ["name", "email", "phone"][: rng.randint(1, 3)]
            rows = [account(i, **{f: rng.choice([None, "", *"abcd"]) for f in fields})
                    for i in range(rng.randint(0, 9))]
            pairs = same_person_pairs(rows, fields)
            want = [(a["id"], b["id"]) for i, a in enumerate(rows) for b in rows[i + 1:]
                    if pair_score(a["metadata"], b["metadata"], dict.fromkeys(fields, 1))]
            self.assertEqual(pairs, want)
            group = {row["id"]: {row["id"]} for row in rows}
            for a, b in pairs:  # merge whole sets, one pair at a time
                joined = group[a] | group[b]
                for member in joined:
                    group[member] = joined
            expected, seen = [], set()
            for row in rows:
                if row["id"] not in seen:
                    seen |= group[row["id"]]
                    expected.append(sorted(group[row["id"]]))
            self.assertEqual(same_person_groups(rows, fields), expected)

    def test_many_accounts(self):
        rows = [account(i, name=f"n{i // 2}", email=f"e{(i + 1) // 2}") for i in range(50_000)]
        start = time.perf_counter()
        self.assertEqual(len(same_person_groups(rows, ["name", "email"])), 1)
        self.assertLess(time.perf_counter() - start, 3)


# --------------------------------------------------------- the merchant versions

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
        for _ in range(900):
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

import json
import random
import unittest
from dataclasses import dataclass
from decimal import Decimal

from solution import (And, Condition, EvaluationResult, ForbiddenPairRule, GroupRule, GroupRuleStream,
                      GroupViolation, MAX_DEPTH, MAX_NODES, Not, Operator, Or, PairViolation, Predicate, Rule,
                      RuleSet, SQLLikeRule, Violation, evaluate_all, evaluate_base_policy,
                      evaluate_first_violations, evaluate_forbidden_pairs, evaluate_group_rules,
                      evaluate_rules, parse_amount, resolve_definitions, rule_from_dict)


def exp(eid, trip="t1", amount="10", etype="meals", vtype="restaurant", name="Cafe"):
    """Build an expense. A None argument leaves the field out."""
    row = {"expense_id": eid, "trip_id": trip, "amount_usd": amount,
           "expense_type": etype, "vendor_type": vtype, "vendor_name": name}
    return {k: v for k, v in row.items() if v is not None}


def eq(field, value):
    return Condition(field, Operator.EQ, value)


def over(limit):
    return Condition("amount_usd", Operator.GT, limit)


def pairs(violations):
    return [(v.expense_id, v.rule_id) for v in violations]


# Row 001 is the source's own row. The other rows are ours, built to reproduce every reported flag.
SAMPLE = [
    exp("001", "001", "49.99", "client_hosting", "restaurant", "Outback Roadhouse"),
    exp("002", "001", "59.50", "entertainment", "theater", "Example Theater"),
    exp("003", "002", "153.00", "meals", "restaurant", "Example Bistro"),
    exp("004", "002", "1996.00", "airfare", "airline", "Example Air"),
    exp("005", "002", "57.08", "meals", "restaurant", "Example Diner"),
]


class BasePolicy(unittest.TestCase):
    def test_reported_flags(self):
        result = evaluate_base_policy(SAMPLE)
        self.assertEqual(pairs(result.expense_violations), [
            ("002", "no-entertainment"), ("003", "restaurant-limit"),
            ("004", "no-airfare"), ("004", "single-expense-limit")])
        self.assertEqual(
            [(g.group_key, g.rule_id, g.actual_value, g.threshold, g.expense_ids) for g in result.group_violations],
            [("002", "trip-total-limit", Decimal("2206.08"), Decimal("2000"), ("003", "004", "005")),
             ("002", "trip-meals-limit", Decimal("210.08"), Decimal("200"), ("003", "005"))])
        self.assertEqual(result.unreadable_expense_ids, [])

    def test_source_row_is_clean(self):
        self.assertEqual(evaluate_base_policy(SAMPLE[:1]), EvaluationResult([], [], []))

    def test_payload(self):
        body = evaluate_base_policy(SAMPLE).to_response()
        self.assertIn({"rule_id": "single-expense-limit", "expense_id": "004", "trip_id": "002",
                       "message": "Expense 004 exceeds $250"}, body["expense_violations"])
        self.assertEqual(body["group_violations"][1], {
            "rule_id": "trip-meals-limit", "group_by": "trip_id", "group_key": "002",
            "message": "Trip 002 exceeds $200 in meals", "actual_value": "210.08", "threshold": "200",
            "expense_ids": ["003", "005"]})
        self.assertEqual(json.loads(json.dumps(body)), body)

    def test_exact_limits_pass(self):
        rows = [exp("a", "t1", "75"), exp("b", "t2", "250", "lodging", "hotel"),
                *[exp(f"c{i}", "t3", "50") for i in range(4)],
                *[exp(f"d{i}", "t4", "250", "lodging", "hotel") for i in range(8)]]
        self.assertEqual(evaluate_base_policy(rows), EvaluationResult([], [], []))

    def test_one_cent_over_flags(self):
        rows = [exp("a", "t1", "75.01"), exp("b", "t2", "250.01", "lodging", "hotel"),
                *[exp(f"c{i}", "t3", "50") for i in range(4)], exp("c4", "t3", "0.01"),
                *[exp(f"d{i}", "t4", "250", "lodging", "hotel") for i in range(8)],
                exp("d8", "t4", "0.01", "lodging", "hotel")]
        result = evaluate_base_policy(rows)
        self.assertEqual(pairs(result.expense_violations),
                         [("a", "restaurant-limit"), ("b", "single-expense-limit")])
        self.assertEqual([(g.group_key, g.actual_value) for g in result.group_violations],
                         [("t4", Decimal("2000.01")), ("t3", Decimal("200.01"))])

    def test_empty(self):
        self.assertEqual(evaluate_base_policy([]), EvaluationResult([], [], []))

    def test_unreadable_amounts_are_reported(self):
        rows = [exp("a", amount="ABC"), exp("b", amount=None), exp("c", amount="ABC", etype="airfare")]
        result = evaluate_base_policy(rows)
        self.assertEqual(pairs(result.expense_violations), [("c", "no-airfare")])
        self.assertEqual(result.group_violations, [])
        self.assertEqual(result.unreadable_expense_ids, ["a", "b", "c"])


class Amounts(unittest.TestCase):
    def test_plain_numbers(self):
        for text, want in [("49.99", "49.99"), ("0", "0"), ("-12.50", "-12.5"), ("+3", "3"), (75, "75"),
                           (75.5, "75.5"), (Decimal("1.20"), "1.2"), ("007", "7")]:
            self.assertEqual(parse_amount(text), Decimal(want), text)

    def test_everything_else(self):
        for bad in ["ABC", "", " 5", "5 ", "5\n", "1,000", "$5", "1e3", "NaN", "Infinity", "1_000", ".5", "5.",
                    "\u0665", "\u00b2", "1" * 16, "1.1234567", None, True, [], float("nan"), float("inf")]:
            self.assertIsNone(parse_amount(bad), repr(bad))


class Conditions(unittest.TestCase):
    def test_numbers_do_not_compare_as_text(self):
        self.assertTrue(over("75").matches(exp("a", amount="100")))
        self.assertFalse(over("75").matches(exp("a", amount="9")))

    def test_operators_at_the_boundary(self):
        table = {Operator.GT: (False, False, True), Operator.GE: (False, True, True),
                 Operator.LT: (True, False, False), Operator.LE: (True, True, False)}
        for op, want in table.items():
            got = tuple(Condition("amount_usd", op, "50.00").matches(exp("a", amount=a)) for a in ("49", "50", "51"))
            self.assertEqual(got, want, op)

    def test_text_is_exact(self):
        self.assertTrue(eq("trip_id", "001").matches(exp("a", trip="001")))
        self.assertFalse(eq("trip_id", "1").matches(exp("a", trip="001")))
        self.assertFalse(eq("vendor_type", "Restaurant").matches(exp("a")))
        self.assertTrue(Condition("vendor_name", Operator.NE, "Staples").matches(exp("a")))

    def test_missing_field_is_a_non_match(self):
        row = exp("a", name=None, amount=None)
        self.assertFalse(eq("vendor_name", "Cafe").matches(row))
        self.assertFalse(Condition("vendor_name", Operator.NE, "Staples").matches(row))
        self.assertFalse(Condition("amount_usd", Operator.LT, "5").matches(row))
        self.assertTrue(Not(eq("vendor_name", "Staples")).matches(row))


R1 = And((eq("vendor_type", "restaurant"), eq("expense_type", "meals"), over("50")))
R2 = Or((And((eq("expense_type", "entertainment"), over("100"))), eq("expense_type", "client_hosting")))
R3 = And((over("100"), Not(eq("vendor_name", "Staples"))))


@dataclass(frozen=True)
class NameContains(Predicate):
    """A new predicate type that the engine has never seen."""
    text: str

    def matches(self, expense):
        return self.text in expense.get("vendor_name", "")


class Composite(unittest.TestCase):
    def test_source_composites(self):
        rules = [Rule("r1", "d", R1), Rule("r2", "d", R2), Rule("r3", "d", R3)]
        rows = [exp("a", amount="50.01"), exp("b", amount="50"),
                exp("c", amount="100", etype="entertainment", vtype="bar"),
                exp("d", amount="100.01", etype="entertainment", vtype="bar"),
                exp("e", amount="1", etype="client_hosting"),
                exp("f", amount="500", etype="office", vtype="store", name="Staples"),
                exp("g", amount="500", etype="office", vtype="store", name=None)]
        want = [("a", "r1"), ("d", "r2"), ("d", "r3"), ("e", "r2"), ("g", "r3")]
        self.assertEqual(pairs(evaluate_rules(rules, rows)), want)
        self.assertEqual(pairs(RuleSet(rules).evaluate(rows)), want)

    def test_new_predicate_needs_no_engine_change(self):
        rules = [Rule("bar", "d", And((NameContains("Bar"), Not(over("20")))))]
        rows = [exp("a", name="Joe's Bar"), exp("b", name="Joe's Bar", amount="21"), exp("c")]
        self.assertEqual(pairs(evaluate_rules(rules, rows)), [("a", "bar")])
        self.assertEqual(pairs(RuleSet(rules).evaluate(rows)), [("a", "bar")])

    def test_violation_record(self):
        got = evaluate_rules([Rule("x", "is big", over("5"))], [exp("a", trip=None)])
        self.assertEqual(got, [Violation("a", None, "x", "is big")])

    def test_sql_style_rule(self):
        rule = SQLLikeRule("s", "d", (eq("vendor_type", "restaurant"), eq("expense_type", "meals")), over("75"))
        rows = [exp("a", amount="80"), exp("b", amount="75"), exp("c", amount="80", etype="office")]
        self.assertEqual([rule.applies_to(r) for r in rows], [True, True, False])
        self.assertEqual(pairs(evaluate_rules([rule], rows)), [("a", "s")])
        self.assertEqual(pairs(RuleSet([rule]).evaluate(rows)), [("a", "s")])
        everywhere = SQLLikeRule("s", "d", (), over("75"))
        self.assertEqual(pairs(evaluate_rules([everywhere], rows)), [("a", "s"), ("c", "s")])


class Validation(unittest.TestCase):
    def test_bad_predicates(self):
        for bad in [And(()), Or(()), And([over("1")]), Not("x"), over("ABC"), over(True),
                    eq("vendor_type", 5), Condition("", Operator.EQ, "x"), Condition("a", ">", "1"),
                    Or((over("1"), And(())))]:
            for run in (lambda p: evaluate_rules([Rule("x", "d", p)], []), lambda p: RuleSet([Rule("x", "d", p)])):
                with self.assertRaises(ValueError, msg=repr(bad)):
                    run(bad)

    def test_ids(self):
        rule = Rule("x", "d", over("1"))
        with self.assertRaises(ValueError):
            evaluate_rules([rule, rule], [])
        with self.assertRaises(ValueError):
            evaluate_rules([Rule("", "d", over("1"))], [])
        with self.assertRaises(ValueError):
            evaluate_all([rule], [GroupRule("x", "d", "5")], [])
        for rows in ([exp("a"), exp("a")], [exp(None)], [exp("")]):
            for run in (lambda r: evaluate_rules([rule], r), lambda r: evaluate_group_rules([], r),
                        lambda r: RuleSet([rule]).evaluate(r), lambda r: evaluate_forbidden_pairs([], r),
                        lambda r: evaluate_first_violations([rule], r)):
                with self.assertRaises(ValueError):
                    run(rows)

    def test_depth_and_size_limits(self):
        def nested(depth):
            node = over("5")
            for _ in range(depth - 1):
                node = Not(node)
            return node
        self.assertEqual(len(evaluate_rules([Rule("x", "d", nested(MAX_DEPTH - 1))], [exp("a")])), 1)
        self.assertEqual(len(evaluate_rules([Rule("x", "d", nested(MAX_DEPTH))], [exp("a")])), 0)
        for depth in (MAX_DEPTH + 1, 5000):
            with self.assertRaises(ValueError):
                evaluate_rules([Rule("x", "d", nested(depth))], [])
        evaluate_rules([Rule("x", "d", And((over("5"),) * (MAX_NODES - 1)))], [])
        with self.assertRaises(ValueError):
            evaluate_rules([Rule("x", "d", And((over("5"),) * MAX_NODES))], [])


class Groups(unittest.TestCase):
    def test_refunds_count_and_zero_is_fine(self):
        rows = [exp("a", amount="150"), exp("b", amount="60"), exp("c", amount="-10"), exp("d", amount="0")]
        rule = GroupRule("g", "d", "200")
        self.assertEqual(evaluate_group_rules([rule], rows), [])
        self.assertEqual(evaluate_group_rules([rule], rows[:2])[0].actual_value, Decimal("210"))

    def test_empty_filter_result_and_zero_threshold(self):
        rule = GroupRule("g", "d", 0, filter=eq("expense_type", "airfare"))
        self.assertEqual(evaluate_group_rules([rule], [exp("a")]), [])
        got = evaluate_group_rules([rule], [exp("a"), exp("b", amount="0.01", etype="airfare")])
        self.assertEqual(got, [GroupViolation("trip_id", "t1", "g", "d", Decimal("0.01"), Decimal(0), ("b",))])

    def test_missing_trip_belongs_to_no_group(self):
        rows = [exp("a", trip=None, amount="999"), exp("b", trip="", amount="999")]
        self.assertEqual(evaluate_group_rules([GroupRule("g", "d", "5")], rows), [])

    def test_unreadable_amount_is_left_out(self):
        got = evaluate_group_rules([GroupRule("g", "d", "5")], [exp("a", amount="ABC"), exp("b", amount="6")])
        self.assertEqual((got[0].actual_value, got[0].expense_ids), (Decimal(6), ("b",)))

    def test_sums_are_exact(self):
        rows = [exp(str(i), amount="0.1") for i in range(3)]
        self.assertEqual(evaluate_group_rules([GroupRule("g", "d", "0.3")], rows), [])

    def test_other_group_field(self):
        rows = [exp("a", "t1", "6"), exp("b", "t2", "6")]
        got = evaluate_group_rules([GroupRule("g", "d", "10", group_by="vendor_name")], rows)
        self.assertEqual([(g.group_by, g.group_key) for g in got], [("vendor_name", "Cafe")])

    def test_group_message_reads_well_for_any_field(self):
        got = evaluate_all([], [GroupRule("g", "exceeds $5", "5", group_by="vendor_name")], [exp("a", amount="6")])
        self.assertEqual(got.to_response()["group_violations"][0]["message"], "Vendor name Cafe exceeds $5")

    def test_group_that_returns_to_the_limit_is_clean(self):
        rows = [exp("a", amount="100.01"), exp("b", amount="-0.01"), exp("c", "t2", "-5")]
        rule = GroupRule("g", "d", "100")
        self.assertEqual(evaluate_group_rules([rule], rows), [])
        self.assertEqual(len(evaluate_group_rules([rule], rows[:1])), 1)

    def test_bad_group_rules(self):
        for bad in [GroupRule("g", "d", "-1"), GroupRule("g", "d", "ABC"), GroupRule("g", "d", "1", group_by=""),
                    GroupRule("g", "d", "1", filter=And(())), GroupRule("", "d", "1")]:
            with self.assertRaises(ValueError):
                evaluate_group_rules([bad], [])

    def test_stream_reports_each_crossing_once(self):
        stream = GroupRuleStream([GroupRule("g", "d", "100")])
        steps = [("a", "100", 0), ("b", "0.01", 1), ("b", "0.01", 0), ("c", "5", 0), ("d", "-50", 0), ("e", "50", 1)]
        for eid, amount, count in steps:
            self.assertEqual(len(stream.add(exp(eid, amount=amount))), count, eid)
        self.assertEqual(stream.current_violations()[0].expense_ids, ("a", "b", "c", "d", "e"))

    def test_forbidden_pairs(self):
        rule = ForbiddenPairRule("p", "d", "airfare", "mileage")
        rows = [exp("a", "t1", etype="airfare"), exp("b", "t2", etype="mileage"), exp("c", "t1", etype="mileage"),
                exp("e", None, etype="airfare"), exp("f", None, etype="mileage"), exp("g", "t1", etype="airfare")]
        self.assertEqual(evaluate_forbidden_pairs([rule], rows), [PairViolation("t1", "p", "d", ("a", "g"), ("c",))])
        with self.assertRaises(ValueError):
            evaluate_forbidden_pairs([ForbiddenPairRule("p", "d", "airfare", "airfare")], [])


class Priorities(unittest.TestCase):
    def test_lowest_number_wins_and_ties_keep_order(self):
        rules = [Rule("late", "d", over("5"), 9), Rule("first", "d", over("50"), 1), Rule("second", "d", over("50"), 1)]
        rows = [exp("a", amount="60"), exp("b", amount="6"), exp("c", amount="1")]
        self.assertEqual(pairs(evaluate_first_violations(rules, rows)), [("a", "first"), ("b", "late")])


class ApiRules(unittest.TestCase):
    def test_expense_rule(self):
        data = {"scope": "expense", "rule_id": "r3", "description": "d", "priority": 2, "when": {"all": [
            {"field": "amount_usd", "op": ">", "value": "100"},
            {"not": {"field": "vendor_name", "op": "==", "value": "Staples"}}]}}
        self.assertEqual(rule_from_dict(json.loads(json.dumps(data))), Rule("r3", "d", R3, 2))

    def test_group_rule(self):
        data = {"scope": "group", "rule_id": "g", "description": "d", "threshold": 200,
                "filter": {"any": [{"field": "expense_type", "op": "==", "value": "meals"}]}}
        self.assertEqual(rule_from_dict(data), GroupRule("g", "d", 200, filter=Or((eq("expense_type", "meals"),))))

    def test_bad_data(self):
        leaf = {"field": "amount_usd", "op": ">", "value": "1"}
        good = {"scope": "expense", "rule_id": "x", "description": "d", "when": leaf}
        deep = leaf
        for _ in range(2000):
            deep = {"not": deep}
        for change in [{"scope": "team"}, {"rule_id": ""}, {"rule_id": 5}, {"description": ""}, {"extra": 1},
                       {"priority": "high"}, {"when": {}}, {"when": None}, {"when": {"all": []}}, {"when": {"all": leaf}},
                       {"when": {**leaf, "op": "LIKE"}}, {"when": {**leaf, "value": "ABC"}}, {"when": {**leaf, "x": 1}},
                       {"when": deep}, {"when": {"ref": "other"}}]:
            with self.assertRaises(ValueError, msg=str(change)[:80]):
                rule_from_dict({**good, **change})
        for bad in [None, [], {"scope": "group", "rule_id": "g", "description": "d", "threshold": "-1"},
                    {"scope": "group", "rule_id": "g", "description": "d", "threshold": "1", "group_by": 3}]:
            with self.assertRaises(ValueError):
                rule_from_dict(bad)

    def test_deeply_nested_junk_is_a_value_error(self):
        junk = []
        for _ in range(50_000):
            junk = [junk]
        leaf = {"field": "amount_usd", "op": ">", "value": "1"}
        good = {"scope": "expense", "rule_id": "x", "description": "d", "when": leaf}
        for change in [{"when": junk}, {"scope": junk}, {"rule_id": junk}, {"priority": junk},
                       {"when": {"ref": junk}}, *[{"when": {**leaf, key: junk}} for key in leaf]]:
            with self.assertRaises(ValueError):
                rule_from_dict({**good, **change})
        with self.assertRaises(ValueError):
            rule_from_dict({"scope": "group", "rule_id": "g", "description": "d", "threshold": junk})

    def test_references(self):
        a, b, c = ({"field": "expense_type", "op": "==", "value": v} for v in "abc")
        got = resolve_definitions({"X": {"all": [{"ref": "A"}, b]}, "Y": {"any": [{"ref": "X"}, c]}, "A": a})
        x = And((eq("expense_type", "a"), eq("expense_type", "b")))
        self.assertEqual(got, {"X": x, "Y": Or((x, eq("expense_type", "c"))), "A": eq("expense_type", "a")})
        self.assertEqual(list(got), ["X", "Y", "A"])

    def test_circular_and_unknown_references(self):
        b = {"field": "expense_type", "op": "==", "value": "b"}
        for bad in [{"A": {"all": [{"ref": "A"}, b]}, "B": {"all": [{"ref": "A"}, b]}},
                    {"A": {"all": [{"ref": "B"}, b]}, "B": {"not": {"ref": "A"}}}, {"A": {"ref": "Z"}}]:
            with self.assertRaises(ValueError):
                resolve_definitions(bad)
        doubling = {"n0": b, **{f"n{i}": {"all": [{"ref": f"n{i-1}"}] * 2} for i in range(1, 40)}}
        with self.assertRaises(ValueError):
            resolve_definitions(doubling)


CALLS = []


@dataclass(frozen=True)
class Counted(Predicate):
    name: str

    def matches(self, expense):
        CALLS.append((expense["expense_id"], self.name))
        return True


class Shared(unittest.TestCase):
    def test_shared_part_runs_once_per_expense(self):
        CALLS.clear()
        rules = [Rule(f"r{i}", "d", And((Counted("A"), Counted(f"B{i}")))) for i in range(5)]
        self.assertEqual(len(RuleSet(rules).evaluate([exp("a"), exp("b")])), 10)
        self.assertEqual(len(CALLS), len(set(CALLS)))
        self.assertEqual(len(CALLS), 12)

    def test_irrelevant_rules_are_not_run(self):
        CALLS.clear()
        rules = [Rule(f"r{i}", "d", And((Counted(f"C{i}"), eq("vendor_name", f"v{i}")))) for i in range(500)]
        self.assertEqual(pairs(RuleSet(rules).evaluate([exp("a", name="v7")])), [("a", "r7")])
        self.assertEqual(CALLS, [("a", "C7")])


def random_spec(rng, depth):
    kind = rng.choice(["leaf", "leaf", "all", "any", "not"]) if depth else "leaf"
    if kind == "leaf":
        if rng.random() < 0.5:
            return ("num", rng.choice(["<", "<=", ">", ">="]), rng.choice(["0", "5", "7.5", "10"]))
        return (rng.choice(["is", "isnt"]), rng.choice(["expense_type", "vendor_type"]), rng.choice("xyz"))
    if kind == "not":
        return ("not", random_spec(rng, depth - 1))
    return (kind, [random_spec(rng, depth - 1) for _ in range(rng.randint(1, 3))])


def to_predicate(spec):
    if spec[0] == "num":
        return Condition("amount_usd", Operator(spec[1]), spec[2])
    if spec[0] in ("is", "isnt"):
        return Condition(spec[1], Operator.EQ if spec[0] == "is" else Operator.NE, spec[2])
    if spec[0] == "not":
        return Not(to_predicate(spec[1]))
    return (And if spec[0] == "all" else Or)(tuple(to_predicate(s) for s in spec[1]))


def cents(row):
    """An independent amount reader. The random rows use only these values."""
    return {"-5": -500, "0": 0, "5": 500, "7.5": 750, "7.50": 750, "10": 1000, "12.25": 1225}.get(row.get("amount_usd"))


def brute(spec, row):
    if spec[0] == "num":
        have, limit = cents(row), int(float(spec[2]) * 100)
        if have is None:
            return False
        return {"<": have < limit, "<=": have <= limit, ">": have > limit, ">=": have >= limit}[spec[1]]
    if spec[0] in ("is", "isnt"):
        return spec[1] in row and (row[spec[1]] == spec[2]) == (spec[0] == "is")
    if spec[0] == "not":
        return not brute(spec[1], row)
    results = [brute(s, row) for s in spec[1]]
    return False not in results if spec[0] == "all" else True in results


def random_rows(rng):
    return [exp(f"e{i}", rng.choice(["t1", "t2", "t3", None]),
                rng.choice(["-5", "0", "5", "7.5", "7.50", "10", "12.25", "ABC", None]),
                rng.choice(["x", "y", "z", None]), rng.choice(["x", "y", "z", None]))
            for i in range(rng.randint(0, 10))]


class Randomized(unittest.TestCase):
    def test_expense_rules(self):
        rng = random.Random(3)
        for _ in range(600):
            specs = [random_spec(rng, 3) for _ in range(rng.randint(0, 6))]
            rules = [Rule(f"r{i}", "d", to_predicate(s), rng.randint(0, 2)) for i, s in enumerate(specs)]
            rows = random_rows(rng)
            want = [(r["expense_id"], f"r{i}") for r in rows for i, s in enumerate(specs) if brute(s, r)]
            self.assertEqual(pairs(evaluate_rules(rules, rows)), want)
            self.assertEqual(pairs(RuleSet(rules).evaluate(rows)), want)
            first = []
            for r in rows:
                broken = [(rules[i].priority, i) for i, s in enumerate(specs) if brute(s, r)]
                if broken:
                    first.append((r["expense_id"], f"r{min(broken)[1]}"))
            self.assertEqual(pairs(evaluate_first_violations(rules, rows)), first)

    def test_group_rules_and_stream(self):
        rng = random.Random(4)
        for _ in range(600):
            specs = [(random_spec(rng, 1) if rng.random() < 0.7 else None, rng.choice([0, 5, 10, 20]),
                      rng.choice(["trip_id", "vendor_type"])) for _ in range(rng.randint(0, 4))]
            rules = [GroupRule(f"g{i}", "d", limit, group_by=by, filter=s and to_predicate(s))
                     for i, (s, limit, by) in enumerate(specs)]
            rows = random_rows(rng)

            def expected(some_rows):
                want = []
                for i, (s, limit, by) in enumerate(specs):
                    used = [r for r in some_rows if by in r and cents(r) is not None and (s is None or brute(s, r))]
                    for key in dict.fromkeys(r[by] for r in used):
                        mine = [r for r in used if r[by] == key]
                        total = sum(map(cents, mine))
                        if total > limit * 100:
                            want.append((f"g{i}", key, total, tuple(r["expense_id"] for r in mine)))
                return want

            def flat(found):
                return [(g.rule_id, g.group_key, int(g.actual_value * 100), g.expense_ids) for g in found]

            self.assertEqual(flat(evaluate_group_rules(rules, rows)), expected(rows))
            stream = GroupRuleStream(rules)
            for n, row in enumerate(rows, 1):
                old = {(w[0], w[1]) for w in expected(rows[:n - 1])}
                new = [w for w in expected(rows[:n]) if (w[0], w[1]) not in old]
                self.assertEqual(flat(stream.add(row)), new)
                self.assertEqual(flat(stream.current_violations()), expected(rows[:n]))


if __name__ == "__main__":
    unittest.main()

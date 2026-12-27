"""Tests for t019. The naive interpreter below is the oracle for every randomized check."""

import copy
import random
import sqlite3
import unittest

from solution import (
    Aggregate, And, Arith, Col, Compare, Filter, IsNull, Join, Limit, Lit, Not, Or, Project, Scan,
    execute, explain, join_input_rows, optimize, output_columns, prune_columns, push_down_filters,
    simplify_expression, simplify_plan,
)

TABLES = {
    "users": [
        {"id": 1, "name": "Ana", "country": "US"},
        {"id": 2, "name": "Bo", "country": "CA"},
        {"id": 3, "name": "Cy", "country": "US"},
    ],
    "orders": [
        {"id": 10, "user_id": 1, "amount": 50, "note": "gift"},
        {"id": 11, "user_id": 1, "amount": 20, "note": None},
        {"id": 12, "user_id": 2, "amount": 90, "note": "rush"},
        {"id": 13, "user_id": 9, "amount": 70, "note": None},
    ],
}
USERS = Scan("users", ("id", "name", "country"), "u")
ORDERS = Scan("orders", ("id", "user_id", "amount", "note"), "o")
SAME_USER = Compare("=", Col("u.id"), Col("o.user_id"))
IN_US = Compare("=", Col("u.country"), Lit("US"))
OVER_30 = Compare(">", Col("o.amount"), Lit(30))
NAME_AMOUNT = (("name", Col("u.name")), ("amount", Col("o.amount")))
EXAMPLE_1 = Project(Filter(Join(USERS, ORDERS, SAME_USER), And((IN_US, OVER_30))), NAME_AMOUNT)


# ------------------------------------------------------------------ the oracle
def value_of(e, row):
    if isinstance(e, Col):
        return row[e.name]
    if isinstance(e, Lit):
        return e.value
    if isinstance(e, IsNull):
        return value_of(e.part, row) is None
    if isinstance(e, Not):
        v = value_of(e.part, row)
        return None if v is None else not v
    if isinstance(e, And):
        vs = [value_of(p, row) for p in e.parts]
        return False if any(v is False for v in vs) else None if any(v is None for v in vs) else True
    if isinstance(e, Or):
        vs = [value_of(p, row) for p in e.parts]
        return True if any(v is True for v in vs) else None if any(v is None for v in vs) else False
    a, b = value_of(e.left, row), value_of(e.right, row)
    if a is None or b is None:
        return None
    return {"=": lambda: a == b, "<>": lambda: a != b, "<": lambda: a < b, "<=": lambda: a <= b,
            ">": lambda: a > b, ">=": lambda: a >= b, "+": lambda: a + b, "-": lambda: a - b,
            "*": lambda: a * b}[e.op]()


def names_of(p):
    if isinstance(p, Scan):
        return [f"{p.alias}.{c}" if p.alias else c for c in p.columns]
    if isinstance(p, Join):
        return names_of(p.left) + names_of(p.right)
    if isinstance(p, Project):
        return [n for n, _ in p.columns]
    if isinstance(p, Aggregate):
        return list(p.group_by) + [n for n, _, _ in p.aggregates]
    return names_of(p.child)


def naive(p, tables):
    if isinstance(p, Scan):
        return [{(f"{p.alias}.{c}" if p.alias else c): r[c] for c in p.columns} for r in tables[p.table]]
    if isinstance(p, Join):
        out, rights = [], naive(p.right, tables)
        for l in naive(p.left, tables):
            hits = [{**l, **r} for r in rights if value_of(p.condition, {**l, **r}) is True]
            if not hits and p.kind == "left":
                hits = [{**l, **{n: None for n in names_of(p.right)}}]
            out += hits
        return out
    rows = naive(p.child, tables)
    if isinstance(p, Filter):
        return [r for r in rows if value_of(p.predicate, r) is True]
    if isinstance(p, Project):
        return [{n: value_of(e, r) for n, e in p.columns} for r in rows]
    if isinstance(p, Limit):
        return rows[:p.count]
    keys = [()] if not p.group_by else []
    for r in rows:
        k = tuple(r[c] for c in p.group_by)
        if k not in keys:
            keys.append(k)
    out = []
    for k in keys:
        members = [r for r in rows if tuple(r[c] for c in p.group_by) == k]
        res = dict(zip(p.group_by, k))
        for name, f, c in p.aggregates:
            vals = [1 if c is None else r[c] for r in members if c is None or r[c] is not None]
            res[name] = len(vals) if f == "count" else (
                None if not vals else {"sum": sum, "min": min, "max": max}[f](vals))
        out.append(res)
    return out


# ------------------------------------------------------------------ random plans
def random_number(rng, cols, depth=1):
    roll = rng.random()
    if cols and roll < 0.65:
        return Col(rng.choice(cols))
    if depth and roll < 0.8:
        return Arith(rng.choice("+-*"), random_number(rng, cols, 0), random_number(rng, cols, 0))
    return Lit(rng.choice([None, 0, 1, 2, 3]))


def random_condition(rng, cols, depth=2):
    roll = rng.random()
    if depth and roll < 0.4:
        parts = tuple(random_condition(rng, cols, depth - 1) for _ in range(rng.randint(0, 3)))
        return rng.choice([And, And, Or])(parts)
    if depth and roll < 0.5:
        return Not(random_condition(rng, cols, depth - 1))
    if roll < 0.62:
        return IsNull(random_number(rng, cols))
    if roll < 0.66:
        return Lit(rng.choice([True, False, None]))
    op = rng.choice(["=", "=", "<>", "<", "<=", ">", ">="])
    return Compare(op, random_number(rng, cols), random_number(rng, cols))


def random_plan(rng, depth, counter):
    counter[0] += 1
    tag = f"n{counter[0]}"
    if depth == 0:
        return Scan(rng.choice(["r", "s"]), rng.choice([("a", "b"), ("b", "a"), ("a",), ("a", "b", "c")]), tag)
    roll = rng.random()
    if roll < 0.35:
        left, right = random_plan(rng, depth - 1, counter), random_plan(rng, rng.randint(0, depth - 1), counter)
        cols = names_of(left) + names_of(right)
        return Join(left, right, random_condition(rng, cols), rng.choice(["inner", "left"]))
    child = random_plan(rng, depth - 1, counter)
    cols = names_of(child)
    if roll < 0.7:
        return Filter(child, random_condition(rng, cols))
    if roll < 0.85:
        return Project(child, tuple((f"{tag}.p{i}", random_number(rng, cols)) for i in range(rng.randint(1, 3))))
    if roll < 0.95:
        keys = tuple(rng.sample(cols, rng.randint(0, min(2, len(cols)))))
        aggs = tuple((f"{tag}.g{i}", f, None if f == "count" and rng.random() < 0.5 else rng.choice(cols))
                     for i, f in enumerate(rng.sample(["count", "sum", "min", "max"], rng.randint(1, 2))))
        return Aggregate(child, keys, aggs)
    return Limit(child, rng.randint(0, 4))


def random_tables(rng):
    cell = lambda: rng.choice([None, 0, 1, 2, 3])
    return {t: [{"a": cell(), "b": cell(), "c": cell()} for _ in range(rng.randint(0, 4))] for t in ("r", "s")}


def all_nodes(plan):
    out, stack = [], [plan]
    while stack:
        p = stack.pop()
        out.append(p)
        stack += [p.left, p.right] if isinstance(p, Join) else [] if isinstance(p, Scan) else [p.child]
    return out


def columns_in(e):
    out, stack = set(), [e]
    while stack:
        x = stack.pop()
        if isinstance(x, Col):
            out.add(x.name)
        elif isinstance(x, (And, Or)):
            stack += x.parts
        elif isinstance(x, (Not, IsNull)):
            stack.append(x.part)
        elif not isinstance(x, Lit):
            stack += [x.left, x.right]
    return out


class SourceTask(unittest.TestCase):
    """The task that the summary names: push predicates down and keep the plan runnable."""

    def test_example_1_inner_join(self):
        want = Project(Join(Filter(USERS, IN_US), Filter(ORDERS, OVER_30), SAME_USER), NAME_AMOUNT)
        self.assertEqual(push_down_filters(EXAMPLE_1), want)
        for plan in (EXAMPLE_1, want):
            self.assertEqual(execute(plan, TABLES), [{"name": "Ana", "amount": 50}])

    def test_example_1_work(self):
        self.assertEqual(join_input_rows(EXAMPLE_1, TABLES), 3 + 4)
        self.assertEqual(join_input_rows(push_down_filters(EXAMPLE_1), TABLES), 2 + 3)

    def test_example_2_through_a_project(self):
        doubled = Project(ORDERS, (("id", Col("o.id")), ("twice", Arith("*", Col("o.amount"), Lit(2)))))
        plan = Filter(doubled, Compare(">=", Col("twice"), Lit(140)))
        got = push_down_filters(plan)
        below = Compare(">=", Arith("*", Col("o.amount"), Lit(2)), Lit(140))
        self.assertEqual(got, Project(Filter(ORDERS, below), doubled.columns))
        self.assertEqual(execute(got, TABLES), [{"id": 12, "twice": 180}, {"id": 13, "twice": 140}])

    def test_two_sided_condition_joins_the_on_clause(self):
        wide = Compare("<", Col("u.id"), Col("o.amount"))
        got = push_down_filters(Filter(Join(USERS, ORDERS, SAME_USER), wide))
        self.assertEqual(got, Join(USERS, ORDERS, And((SAME_USER, wide))))

    def test_inner_on_conditions_move_too(self):
        got = push_down_filters(Join(USERS, ORDERS, And((SAME_USER, IN_US, OVER_30))))
        self.assertEqual(got, Join(Filter(USERS, IN_US), Filter(ORDERS, OVER_30), SAME_USER))

    def test_cross_join_becomes_a_condition(self):
        got = push_down_filters(Filter(Join(USERS, ORDERS, Lit(True)), SAME_USER))
        self.assertEqual(got, Join(USERS, ORDERS, SAME_USER))
        self.assertEqual(push_down_filters(Join(USERS, ORDERS, IN_US)),
                         Join(Filter(USERS, IN_US), ORDERS, Lit(True)))

    def test_stacked_filters_merge_with_the_inner_one_first(self):
        got = push_down_filters(Filter(Filter(USERS, IN_US), Compare(">", Col("u.id"), Lit(1))))
        self.assertEqual(got, Filter(USERS, And((IN_US, Compare(">", Col("u.id"), Lit(1))))))

    def test_or_across_sides_is_not_split(self):
        either = Or((IN_US, OVER_30))
        got = push_down_filters(Filter(Join(USERS, ORDERS, SAME_USER), either))
        self.assertEqual(got, Join(USERS, ORDERS, And((SAME_USER, either))))

    def test_self_join_with_aliases(self):
        a, b = Scan("users", ("id", "country"), "a"), Scan("users", ("id", "country"), "b")
        plan = Filter(Join(a, b, Compare("=", Col("a.country"), Col("b.country"))),
                      And((Compare("=", Col("a.id"), Lit(1)), Compare("<>", Col("b.id"), Lit(1)))))
        got = push_down_filters(plan)
        self.assertIsInstance(got, Join)
        self.assertEqual(execute(got, TABLES), [{"a.id": 1, "a.country": "US", "b.id": 3, "b.country": "US"}])

    def test_input_is_not_changed(self):
        tables, plan = copy.deepcopy(TABLES), copy.deepcopy(EXAMPLE_1)
        execute(USERS, tables)[0]["u.name"] = "changed"
        optimize(plan)
        self.assertEqual((tables, plan), (TABLES, EXAMPLE_1))


class Renaming(unittest.TestCase):
    def test_swapped_names_are_replaced_at_the_same_time(self):
        swap = Project(Scan("t", ("a", "b")), (("a", Col("b")), ("b", Col("a"))))
        plan = Filter(Filter(swap, Compare("<", Col("a"), Col("b"))), Compare("=", Col("b"), Lit(5)))
        got = push_down_filters(plan)
        self.assertEqual(got.child.predicate,
                         And((Compare("<", Col("b"), Col("a")), Compare("=", Col("a"), Lit(5)))))
        tables = {"t": [{"a": 5, "b": 1}, {"a": 1, "b": 5}, {"a": 5, "b": 5}]}
        for each in (plan, got, optimize(plan)):
            self.assertEqual(execute(each, tables), [{"a": 1, "b": 5}])

    def test_column_that_becomes_a_constant(self):
        # The substituted condition is always True, so no filter is left.
        plan = Filter(Project(USERS, (("id", Col("u.id")), ("gone", Lit(None)))), IsNull(Col("gone")))
        got = push_down_filters(plan)
        self.assertEqual(got, plan.child)
        self.assertEqual(len(execute(got, TABLES)), 3)


class LeftJoin(unittest.TestCase):
    JOINED = Join(USERS, ORDERS, SAME_USER, "left")

    def test_example_3_is_null_stays_above(self):
        plan = Filter(self.JOINED, And((IN_US, IsNull(Col("o.id")))))
        got = push_down_filters(plan)
        self.assertEqual(got, Filter(Join(Filter(USERS, IN_US), ORDERS, SAME_USER, "left"), IsNull(Col("o.id"))))
        self.assertEqual([r["u.name"] for r in execute(got, TABLES)], ["Cy"])

    def test_where_on_the_right_makes_it_inner(self):
        got = push_down_filters(Filter(self.JOINED, OVER_30))
        self.assertEqual(got, Join(USERS, Filter(ORDERS, OVER_30), SAME_USER, "inner"))
        self.assertEqual([r["o.id"] for r in execute(got, TABLES)], [10, 12])

    def test_or_with_is_null_keeps_the_left_join(self):
        plan = Filter(self.JOINED, Or((OVER_30, IsNull(Col("o.amount")))))
        self.assertEqual(push_down_filters(plan), plan)

    def test_mixed_condition_can_also_make_it_inner(self):
        mixed = Compare("<", Col("u.id"), Col("o.amount"))
        self.assertEqual(push_down_filters(Filter(self.JOINED, mixed)),
                         Join(USERS, ORDERS, And((SAME_USER, mixed)), "inner"))

    def test_chain_of_left_joins(self):
        # The condition on o rejects padding from the lower join only.
        again = Scan("orders", ("id", "user_id"), "x")
        chain = Join(self.JOINED, again, Compare("=", Col("o.id"), Col("x.user_id")), "left")
        plan = Filter(chain, And((OVER_30, IsNull(Col("x.id")))))
        got = push_down_filters(plan)
        self.assertEqual([n.kind for n in all_nodes(got) if isinstance(n, Join)], ["left", "inner"])
        self.assertEqual([r["o.id"] for r in execute(got, TABLES)], [10, 12])
        self.assertEqual(execute(got, TABLES), naive(plan, TABLES))

    def test_on_conditions_move_only_to_the_right(self):
        plan = Join(USERS, ORDERS, And((SAME_USER, IN_US, OVER_30)), "left")
        got = push_down_filters(plan)
        self.assertEqual(got, Join(USERS, Filter(ORDERS, OVER_30), And((SAME_USER, IN_US)), "left"))
        self.assertEqual([(r["u.name"], r["o.id"]) for r in execute(got, TABLES)],
                         [("Ana", 10), ("Bo", None), ("Cy", None)])

    def test_against_sqlite(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE users (id, name, country)")
        db.execute("CREATE TABLE orders (id, user_id, amount, note)")
        db.executemany("INSERT INTO users VALUES (:id, :name, :country)", TABLES["users"])
        db.executemany("INSERT INTO orders VALUES (:id, :user_id, :amount, :note)", TABLES["orders"])
        rush = Compare("<>", Col("o.note"), Lit("rush"))
        cases = [
            ("LEFT", "u.country = 'US' AND o.id IS NULL", And((IN_US, IsNull(Col("o.id"))))),
            ("LEFT", "NOT (o.note <> 'rush')", Not(rush)),
            ("LEFT", "o.note <> 'rush' OR o.amount IS NULL", Or((rush, IsNull(Col("o.amount"))))),
            ("INNER", "o.note <> 'rush' OR o.amount > 30", Or((rush, OVER_30))),
        ]
        for kind, where, predicate in cases:
            sql = f"SELECT u.id, o.id FROM users u {kind} JOIN orders o ON u.id = o.user_id WHERE {where}"
            want = sorted(db.execute(sql).fetchall(), key=repr)
            plan = optimize(Filter(Join(USERS, ORDERS, SAME_USER, kind.lower()), predicate))
            got = sorted(((r["u.id"], r["o.id"]) for r in execute(plan, TABLES)), key=repr)
            self.assertEqual(got, want, where)


class AggregateAndLimit(unittest.TestCase):
    TOTALS = Aggregate(ORDERS, ("o.user_id",), (("total", "sum", "o.amount"), ("n", "count", None)))

    def test_example_4_group_key_moves_and_total_stays(self):
        key, total = Compare("<", Col("o.user_id"), Lit(5)), Compare(">", Col("total"), Lit(80))
        got = push_down_filters(Filter(self.TOTALS, And((total, key))))
        moved = Aggregate(Filter(ORDERS, key), self.TOTALS.group_by, self.TOTALS.aggregates)
        self.assertEqual(got, Filter(moved, total))
        self.assertEqual(execute(got, TABLES), [{"o.user_id": 2, "total": 90, "n": 1}])

    def test_condition_on_a_key_and_a_total_stays(self):
        both = Compare("<", Col("o.user_id"), Col("total"))
        plan = Filter(self.TOTALS, And((both, both)))
        self.assertEqual(push_down_filters(plan), plan)

    def test_constant_stays_above_a_global_aggregate(self):
        count = Aggregate(ORDERS, (), (("n", "count", None),))
        plan = Filter(count, Lit(False))
        self.assertEqual(push_down_filters(plan), plan)
        self.assertEqual(execute(optimize(plan), TABLES), [])

    def test_limit_blocks_a_filter_but_not_the_ones_below_it(self):
        plan = Filter(Limit(Filter(Limit(ORDERS, 3), OVER_30), 1), Compare("=", Col("o.id"), Lit(12)))
        self.assertEqual(push_down_filters(plan), plan)
        self.assertEqual(execute(optimize(plan), TABLES), [])

    def test_aggregates_and_nulls(self):
        aggs = (("rows", "count", None), ("notes", "count", "o.note"), ("low", "min", "o.amount"),
                ("high", "max", "o.amount"), ("sum", "sum", "o.amount"))
        plan = Aggregate(ORDERS, (), aggs)
        self.assertEqual(execute(plan, TABLES), [{"rows": 4, "notes": 2, "low": 20, "high": 90, "sum": 230}])
        self.assertEqual(execute(plan, {"orders": []}),
                         [{"rows": 0, "notes": 0, "low": None, "high": None, "sum": None}])
        by_note = Aggregate(ORDERS, ("o.note",), (("n", "count", None),))
        self.assertEqual(execute(by_note, TABLES),
                         [{"o.note": "gift", "n": 1}, {"o.note": None, "n": 2}, {"o.note": "rush", "n": 1}])
        self.assertEqual(execute(by_note, {"orders": []}), [])


class Simplify(unittest.TestCase):
    def test_expressions(self):
        x = Compare("=", Col("x"), Lit(1))
        y = IsNull(Col("y"))
        cases = [
            (Arith("+", Lit(2), Arith("*", Lit(3), Lit(4))), Lit(14)),
            (And((x, Lit(True))), x),
            (And((x, Lit(False))), Lit(False)),
            (Or((x, Lit(True))), Lit(True)),
            (Or((x, Lit(False))), x),
            (Or((x, Lit(None))), Or((x, Lit(None)))),
            (And((And((x, y)), Lit(True), x)), And((x, y, x))),
            (Compare("=", Col("x"), Lit(None)), Lit(None)),
            (IsNull(Lit(None)), Lit(True)),
            (Not(Lit(None)), Lit(None)),
            (And(()), Lit(True)),
            (Or(()), Lit(False)),
            (Compare("<", Lit("a"), Lit(1)), Compare("<", Lit("a"), Lit(1))),
        ]
        for before, after in cases:
            got = simplify_expression(before)
            self.assertEqual(repr(got), repr(after))  # repr tells Lit(1) and Lit(True) apart

    def test_plan(self):
        self.assertEqual(simplify_plan(Filter(USERS, Compare("=", Lit(1), Lit(1)))), USERS)
        never = simplify_plan(Filter(USERS, Compare("=", Col("u.id"), Lit(None))))
        self.assertEqual(repr(never), repr(Filter(USERS, Lit(False))))
        self.assertEqual(execute(never, TABLES), [])


class Prune(unittest.TestCase):
    def test_example_5(self):
        got = optimize(EXAMPLE_1)
        want = Project(
            Join(Filter(Scan("users", ("id", "name", "country"), "u"), IN_US),
                 Filter(Scan("orders", ("user_id", "amount"), "o"), OVER_30), SAME_USER), NAME_AMOUNT)
        self.assertEqual(got, want)

    def test_unused_computed_columns_and_aggregates_go(self):
        inner = Project(ORDERS, (("a", Col("o.amount")), ("b", Col("o.note")), ("c", Col("o.user_id"))))
        agg = Aggregate(inner, ("c",), (("s", "sum", "a"), ("m", "max", "b")))
        got = prune_columns(Project(agg, (("s", Col("s")),)))
        want_inner = Project(Scan("orders", ("user_id", "amount"), "o"), (("a", Col("o.amount")), ("c", Col("o.user_id"))))
        self.assertEqual(got, Project(Aggregate(want_inner, ("c",), (("s", "sum", "a"),)), (("s", Col("s")),)))

    def test_row_count_survives_when_no_column_is_needed(self):
        plan = prune_columns(Aggregate(ORDERS, (), (("n", "count", None),)))
        self.assertEqual(plan.child, Scan("orders", (), "o"))
        self.assertEqual(execute(plan, TABLES), [{"n": 4}])

    def test_root_columns_are_kept_in_order(self):
        self.assertEqual(prune_columns(Filter(USERS, IN_US)), Filter(USERS, IN_US))
        self.assertEqual(output_columns(optimize(EXAMPLE_1)), ("name", "amount"))


class Validation(unittest.TestCase):
    def test_bad_plans(self):
        bad = [
            Filter(USERS, Compare("=", Col("nope"), Lit(1))),
            Filter(USERS, Compare("==", Col("u.id"), Lit(1))),
            Project(USERS, (("x", Arith("/", Col("u.id"), Lit(1))),)),
            Project(USERS, (("x", Lit(1)), ("x", Lit(2)))),
            Join(USERS, USERS, Lit(True)),
            Join(USERS, ORDERS, SAME_USER, "full"),
            Limit(USERS, -1),
            Limit(USERS, True),
            Aggregate(USERS, ("nope",), ()),
            Aggregate(USERS, (), (("x", "avg", "u.id"),)),
            Aggregate(USERS, (), (("x", "sum", None),)),
            Aggregate(USERS, ("u.id",), (("u.id", "count", None),)),
            Scan("users", ("id", "id")),
            Filter("users", Lit(True)),
            Filter(USERS, "u.id = 1"),
        ]
        for plan in bad:
            for action in (output_columns, push_down_filters, prune_columns, simplify_plan, optimize,
                           lambda p: execute(p, TABLES)):
                with self.assertRaises(ValueError, msg=repr(plan)):
                    action(plan)

    def test_bad_tables_and_conditions(self):
        for plan in (Scan("nope", ("id",)), Scan("users", ("nope",)), Filter(USERS, Col("u.id")),
                     Filter(USERS, And((Col("u.id"), Lit(True)))), Join(USERS, ORDERS, Col("u.id"))):
            with self.assertRaises(ValueError):
                execute(plan, TABLES)

    def test_limit_zero_and_empty_tables(self):
        self.assertEqual(execute(Limit(USERS, 0), TABLES), [])
        self.assertEqual(execute(optimize(EXAMPLE_1), {"users": [], "orders": []}), [])


class Display(unittest.TestCase):
    def test_shape_of_the_text(self):
        lines = explain(EXAMPLE_1).splitlines()
        self.assertEqual([len(s) - len(s.lstrip()) for s in lines], [0, 2, 4, 6, 6])
        self.assertEqual([s.split()[0] for s in lines], ["Project", "Filter", "Join", "Scan", "Scan"])
        self.assertIn("users", lines[3])


class LargeInputs(unittest.TestCase):
    def test_deep_plan_and_deep_expression(self):
        plan = Scan("t", ("x",))
        for i in range(1300):
            plan = Filter(plan, Compare("<>", Col("x"), Lit(i))) if i % 2 else Project(plan, (("x", Col("x")),))
        tables = {"t": [{"x": 1}, {"x": 2}]}
        self.assertEqual(execute(plan, tables), [{"x": 2}])
        self.assertEqual(execute(optimize(plan), tables), [{"x": 2}])
        deep = Lit(True)
        for _ in range(5001):
            deep = Not(deep)
        self.assertEqual(execute(Filter(Scan("t", ("x",)), deep), tables), [])
        self.assertEqual(execute(optimize(Filter(Scan("t", ("x",)), deep)), tables), [])

    def test_repeated_doubling_does_not_blow_up(self):
        plan = Scan("t", ("x",))
        for _ in range(60):
            plan = Project(plan, (("x", Arith("+", Col("x"), Col("x"))),))
        plan = Filter(plan, Compare(">", Col("x"), Lit(2 ** 60)))
        self.assertEqual(execute(optimize(plan), {"t": [{"x": 1}, {"x": 2}, {"x": None}]}), [{"x": 2 ** 61}])


class Randomized(unittest.TestCase):
    def test_every_rewrite_keeps_the_rows(self):
        rng = random.Random(19)
        nonempty = 0
        for trial in range(1500):
            plan = random_plan(rng, rng.randint(1, 5), [0])
            tables = random_tables(rng)
            want = naive(plan, tables)
            nonempty += bool(want)
            self.assertEqual(output_columns(plan), tuple(names_of(plan)))
            for step in (lambda p: p, simplify_plan, push_down_filters, prune_columns, optimize):
                new = step(plan)
                self.assertEqual(execute(new, tables), want, f"trial {trial}\n{plan}")
                self.assertEqual(output_columns(new), output_columns(plan))
                self.assertLessEqual(join_input_rows(new, tables), join_input_rows(plan, tables))
        self.assertGreater(nonempty, 300)

    def test_pushed_plans_are_settled(self):
        rng = random.Random(91)
        for _ in range(800):
            new = push_down_filters(random_plan(rng, rng.randint(1, 5), [0]))
            self.assertEqual(repr(push_down_filters(new)), repr(new))
            for node in all_nodes(new):
                if isinstance(node, Filter):
                    self.assertNotIsInstance(node.child, (Filter, Project))
                    self.assertFalse(isinstance(node.child, Join) and node.child.kind == "inner")
                if isinstance(node, Join):
                    parts = node.condition.parts if isinstance(node.condition, And) else (node.condition,)
                    left, right = set(names_of(node.left)), set(names_of(node.right))
                    for c in parts:
                        used = columns_in(c)
                        if used:
                            self.assertFalse(used <= right)
                            self.assertFalse(node.kind == "inner" and used <= left)


if __name__ == "__main__":
    unittest.main()

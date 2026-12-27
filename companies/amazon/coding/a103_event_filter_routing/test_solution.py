import json
import random
import unittest

from solution import MAX_DEPTH, EventRouter, LargeScaleEventRouter, filter_matches, parse_json

# The helper is given in the interview. This call at import time keeps it in the blank exercise.
HELPER_SAMPLE = parse_json('{"a": [1, true, null]}')


def leaf(field, op, value):
    return {"field": field, "op": op, "value": value}


def dump(node):
    return json.dumps(node)


BIG_ORDER = dump({"and": [leaf("type", "eq", "order"), leaf("amount", "ge", 100)]})
ORDER_EVENT = '{"id": 1, "type": "order", "amount": 250, "user": {"country": "US"}}'
SMALL_ORDER_EVENT = '{"id": 2, "type": "order", "amount": 30, "user": {"country": "DE"}}'
CLICK_EVENT = '{"id": 3, "type": "click", "user": {"country": "US"}}'
LOGIN_EVENT = '{"id": 4, "type": "login"}'


# ---------------------------------------------------------------- brute force

ABSENT = object()


def brute_get(event, field):
    for part in field.split("."):
        if type(event) is not dict or part not in event:
            return ABSENT
        event = event[part]
    return event


def brute_same(a, b):
    number = (int, float)
    if type(a) in number and type(b) in number:
        return a == b
    return type(a) is type(b) and type(a) not in (dict, list) and a == b


def brute_match(node, event):
    """Interpret the decoded expression directly, with no parsing step and no shared code."""
    if "and" in node:
        return all([brute_match(n, event) for n in node["and"]])
    if "or" in node:
        return any([brute_match(n, event) for n in node["or"]])
    if "not" in node:
        return not brute_match(node["not"], event)
    actual, op, value = brute_get(event, node["field"]), node["op"], node["value"]
    if op == "exists":
        return (actual is not ABSENT) == value
    if actual is ABSENT:
        return False
    if op == "in":
        return any([brute_same(actual, v) for v in value])
    if op == "eq":
        return brute_same(actual, value)
    if op == "ne":
        return not brute_same(actual, value)
    number = (int, float)
    if not (type(actual) in number and type(value) in number) and not (type(actual) is type(value) is str):
        return False
    sign = (actual > value) - (actual < value)
    return {"lt": sign < 0, "le": sign <= 0, "gt": sign > 0, "ge": sign >= 0}[op]


FIELDS = ["a", "b", "c.d", "c.e", "a.x"]
SCALARS = [0, 1, 1.0, 2, -1.5, "", "x", "y", "1", True, False, None]


def random_node(rng, depth):
    roll = rng.random()
    if depth == 0 or roll < 0.4:
        op = rng.choice(["eq", "eq", "ne", "lt", "le", "gt", "ge", "in", "exists"])
        if op == "in":
            value = rng.choices(SCALARS, k=rng.randint(1, 3))
        elif op == "exists":
            value = rng.random() < 0.7
        elif op in ("eq", "ne"):
            value = rng.choice(SCALARS)
        else:
            value = rng.choice([0, 1, 1.0, 2, -1.5, "", "x", "y"])
        return leaf(rng.choice(FIELDS), op, value)
    if roll < 0.55:
        return {"not": random_node(rng, depth - 1)}
    name = "and" if roll < 0.8 else "or"
    return {name: [random_node(rng, depth - 1) for _ in range(rng.randint(1, 3))]}


def random_event(rng):
    values = SCALARS + [[], [1], {"x": 1}, {"x": "x"}]
    event = {k: rng.choice(values) for k in "ab" if rng.random() < 0.8}
    if rng.random() < 0.8:
        event["c"] = {k: rng.choice(values) for k in "de" if rng.random() < 0.7}
    return event


def to_text(node, rng, parent=0):
    """Write the node in the text syntax, with parentheses where they are needed or at random."""
    symbols = {"eq": "==", "ne": "!=", "lt": "<", "le": "<=", "gt": ">", "ge": ">="}
    if "or" in node or "and" in node:
        name = "or" if "or" in node else "and"
        if len(node[name]) == 1:
            return to_text(node[name][0], rng, parent)
        level = 1 if name == "or" else 2
        text = f" {name.upper()} ".join(to_text(n, rng, level) for n in node[name])
    elif "not" in node:
        level, text = 3, "NOT " + to_text(node["not"], rng, 3)
    elif node["op"] == "exists":
        level, text = (4, "EXISTS " + node["field"]) if node["value"] else (3, "NOT EXISTS " + node["field"])
    elif node["op"] == "in":
        level, text = 4, f'{node["field"]} IN ({", ".join(map(json.dumps, node["value"]))})'
    else:
        space = rng.choice(["", " "])
        level, text = 4, f'{node["field"]}{space}{symbols[node["op"]]}{space}{json.dumps(node["value"])}'
    return f"({text})" if level < parent or rng.random() < 0.1 else text


class FilterTests(unittest.TestCase):
    def check(self, node, event, expected):
        self.assertIs(filter_matches(dump(node), json.dumps(event)), expected, (node, event))

    def test_ordering_boundaries(self):
        for op, below, equal, above in [("lt", True, False, False), ("le", True, True, False),
                                        ("gt", False, False, True), ("ge", False, True, True)]:
            for actual, expected in ((9, below), (10, equal), (11, above)):
                self.check(leaf("n", op, 10), {"n": actual}, expected)

    def test_strings_are_ordered_by_code_point(self):
        self.check(leaf("s", "lt", "a"), {"s": "Z"}, True)
        self.check(leaf("s", "gt", "10"), {"s": "9"}, True)
        self.check(leaf("s", "ge", ""), {"s": ""}, True)

    def test_types_do_not_mix(self):
        self.check(leaf("n", "eq", 1), {"n": 1.0}, True)
        self.check(leaf("n", "eq", 1), {"n": True}, False)
        self.check(leaf("n", "eq", False), {"n": 0}, False)
        self.check(leaf("n", "eq", 1), {"n": "1"}, False)
        self.check(leaf("n", "ne", 1), {"n": "1"}, True)
        self.check(leaf("n", "gt", 0), {"n": True}, False)
        self.check(leaf("n", "gt", 0), {"n": "5"}, False)
        self.check(leaf("n", "in", [1, "x"]), {"n": True}, False)

    def test_large_integers_stay_exact(self):
        self.check(leaf("n", "eq", 2 ** 53), {"n": 2 ** 53 + 1}, False)

    def test_missing_field_fails_each_comparison(self):
        for op in ("eq", "ne", "lt", "le", "gt", "ge"):
            self.check(leaf("n", op, 1), {}, False)
        self.check(leaf("n", "in", [None]), {}, False)
        self.check({"not": leaf("n", "eq", 1)}, {}, True)

    def test_null_is_present(self):
        self.check(leaf("n", "eq", None), {"n": None}, True)
        self.check(leaf("n", "ne", 1), {"n": None}, True)
        self.check(leaf("n", "exists", True), {"n": None}, True)
        self.check(leaf("n", "exists", False), {"n": None}, False)
        self.check(leaf("n", "exists", False), {}, True)

    def test_nested_paths(self):
        node = leaf("user.country", "eq", "US")
        self.check(node, {"user": {"country": "US"}}, True)
        self.check(node, {"user": "US"}, False)
        self.check(node, {"user.country": "US"}, False)
        self.check(leaf("items.0", "exists", True), {"items": [1]}, False)

    def test_containers(self):
        self.check(leaf("v", "eq", 1), {"v": [1]}, False)
        self.check(leaf("v", "ne", 1), {"v": [1]}, True)
        self.check(leaf("v", "in", [1]), {"v": {"x": 1}}, False)
        self.check(leaf("v", "exists", True), {"v": []}, True)

    def test_bad_expressions(self):
        good = leaf("a", "eq", 1)
        bad = [[], 1, None, "a", {}, {"and": []}, {"or": []}, {"and": good}, {"not": [good]}, {"xor": [good]},
               {"and": [good], "or": [good]}, {"field": "a", "op": "eq"}, {**good, "extra": 1},
               leaf("", "eq", 1), leaf("a.", "eq", 1), leaf(".a", "eq", 1),
               leaf("a..b", "eq", 1), leaf(3, "eq", 1), leaf("a", "like", "x"),
               leaf("a", ["eq"], 1), leaf("a", "eq", [1]), leaf("a", "ne", {}),
               leaf("a", "lt", True), leaf("a", "ge", None), leaf("a", "in", []),
               leaf("a", "in", 1), leaf("a", "in", [[1]]), leaf("a", "exists", 1),
               {"or": [good, {"and": []}]}]
        for node in bad:
            with self.subTest(node=node), self.assertRaises(ValueError):
                filter_matches(dump(node), "{}")
        for text in ("", "{", '{"field": "a", "op": "eq", "value": NaN}',
                     '{"field": "a", "op": "lt", "value": 1e999}', None):
            with self.subTest(text=text), self.assertRaises(ValueError):
                filter_matches(text, "{}")
        with self.assertRaises(ValueError):
            filter_matches(dump(good), "{}", syntax="yaml")

    def test_depth_limit(self):
        node = leaf("a", "eq", 1)
        for _ in range(MAX_DEPTH - 1):
            node = {"not": node}
        self.check(node, {"a": 1}, (MAX_DEPTH - 1) % 2 == 0)
        with self.assertRaises(ValueError):
            filter_matches(dump({"not": node}), "{}")

    def test_wide_expression(self):
        node = {"or": [leaf("a", "eq", i) for i in range(5000)]}
        self.check(node, {"a": 4999}, True)
        self.check(node, {"a": 5000}, False)

    def test_random_against_brute_force(self):
        rng = random.Random(103)
        for _ in range(4000):
            node, event = random_node(rng, 3), random_event(rng)
            self.check(node, event, brute_match(node, event))


class TextSyntaxTests(unittest.TestCase):
    def check(self, text, event, expected):
        self.assertIs(filter_matches(text, json.dumps(event), syntax="text"), expected, (text, event))

    def test_example(self):
        text = 'type == "order" AND amount >= 100'
        self.assertTrue(filter_matches(text, ORDER_EVENT, "text"))
        self.assertFalse(filter_matches(text, SMALL_ORDER_EVENT, "text"))

    def test_precedence(self):
        self.check("a == 1 OR b == 1 AND c == 1", {"a": 1}, True)
        self.check("(a == 1 OR b == 1) AND c == 1", {"a": 1}, False)
        self.check("NOT a == 1 AND b == 1", {"a": 2}, False)
        self.check("NOT (a == 1 AND b == 1)", {"a": 1}, True)
        self.check("NOT NOT a == 1", {"a": 1}, True)

    def test_literals(self):
        self.check('s == "a \\"b\\" AND (c)"', {"s": 'a "b" AND (c)'}, True)
        self.check('s == "\\u00e9"', {"s": "\u00e9"}, True)
        self.check("n>=-1.5e1", {"n": -15}, True)
        self.check("n == true", {"n": 1}, False)
        self.check("n == null", {"n": None}, True)
        self.check('n IN (1, "x", null)', {"n": "x"}, True)
        self.check("  EXISTS user.id  ", {"user": {"id": 0}}, True)
        self.check("NOT EXISTS user.id", {"user": {}}, True)

    def test_bad_text(self):
        for text in ("", "   ", "a", "a ==", "== 1", "a = 1", "a == b", "a == 01", "a == 'x'", 'a == "x',
                     "a == 1 b == 2", "a == 1 AND", "AND a == 1", "(a == 1", "a == 1)", "()", "NOT",
                     "a IN ()", "a IN (1,)", "a IN 1", "a IN (1 2)", "EXISTS", "EXISTS NOT", "a..b == 1",
                     "a < true", "a ! 1", "a == 1 and b == 2", '"a" == 1', "a == 1 OR OR b == 1",
                     "a == \u0661", "a == 1AND b == 1", "a == NaN"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                filter_matches(text, "{}", syntax="text")

    def test_depth_limit(self):
        inside = MAX_DEPTH - 1
        self.check("(" * inside + "a == 1" + ")" * inside, {"a": 1}, True)
        self.check("NOT " * inside + "a == 1", {"a": 1}, inside % 2 == 0)
        for text in ("(" * MAX_DEPTH + "a == 1" + ")" * MAX_DEPTH, "NOT " * MAX_DEPTH + "a == 1", "(" * 100000):
            with self.assertRaises(ValueError):
                filter_matches(text, "{}", syntax="text")

    def test_random_text_against_brute_force(self):
        rng = random.Random(104)
        for _ in range(3000):
            node, event = random_node(rng, 3), random_event(rng)
            self.check(to_text(node, rng), event, brute_match(node, event))


class RouterContract:
    """The tests that both router classes must pass."""

    router: type

    def example_router(self, **options):
        router = self.router(**options)
        router.add_filter("big-orders", BIG_ORDER, "orders-high")
        router.add_filter("us-users", dump(leaf("user.country", "eq", "US")), "us")
        router.add_filter("clicks", dump(leaf("type", "in", ["click", "view"])), "web")
        return router

    def test_example(self):
        router = self.example_router()
        self.assertEqual(router.route(ORDER_EVENT), ["orders-high", "us"])
        self.assertEqual(router.route(SMALL_ORDER_EVENT), [])
        self.assertEqual(router.route(CLICK_EVENT), ["us", "web"])
        self.assertEqual(router.route(LOGIN_EVENT), [])
        self.assertEqual(router.pending("orders-high"), [ORDER_EVENT])
        self.assertEqual(router.pending("us"), [ORDER_EVENT, CLICK_EVENT])
        self.assertEqual(router.pending("web"), [CLICK_EVENT])

    def test_first_match_and_default(self):
        router = self.example_router(first_match_only=True, default_queue="unmatched")
        self.assertEqual(router.route(ORDER_EVENT), ["orders-high"])
        self.assertEqual(router.route(CLICK_EVENT), ["us"])
        self.assertEqual(router.route(LOGIN_EVENT), ["unmatched"])
        self.assertEqual(router.pending("unmatched"), [LOGIN_EVENT])
        self.assertEqual(router.pending("web"), [])

    def test_receive_is_first_in_first_out(self):
        router = self.example_router()
        router.route(ORDER_EVENT)
        router.route(CLICK_EVENT)
        self.assertEqual(router.receive("us"), ORDER_EVENT)
        self.assertEqual(router.receive("us"), CLICK_EVENT)
        self.assertIsNone(router.receive("us"))
        self.assertEqual(router.pending("web"), [CLICK_EVENT])

    def test_one_copy_per_queue(self):
        router = self.router()
        router.add_filter("f1", dump(leaf("a", "eq", 1)), "q")
        router.add_filter("f2", dump(leaf("a", "gt", 0)), "q")
        self.assertEqual(router.route('{"a": 1}'), ["q"])
        self.assertEqual(router.pending("q"), ['{"a": 1}'])

    def test_order_is_by_first_matching_filter(self):
        router = self.router()
        router.add_filter("f1", dump(leaf("a", "eq", 5)), "late")
        router.add_filter("f2", dump(leaf("a", "gt", 0)), "early")
        router.add_filter("f3", dump(leaf("a", "eq", 1)), "late")
        self.assertEqual(router.route('{"a": 1}'), ["early", "late"])

    def test_original_text_is_delivered(self):
        router = self.router()
        router.add_filter("f", dump(leaf("a", "eq", 1)), "q")
        text = ' { "b" : 1.50 , "a" : 1 } '
        router.route(text)
        self.assertEqual(router.receive("q"), text)

    def test_repeated_key_uses_last_value(self):
        router = self.router()
        router.add_filter("f", dump(leaf("a", "eq", 2)), "q")
        self.assertEqual(router.route('{"a": 1, "a": 2}'), ["q"])

    def test_remove_filter(self):
        router = self.example_router()
        router.route(ORDER_EVENT)
        router.remove_filter("us-users")
        self.assertEqual(router.route(CLICK_EVENT), ["web"])
        self.assertEqual(router.pending("us"), [ORDER_EVENT])
        with self.assertRaises(ValueError):
            router.remove_filter("us-users")
        router.add_filter("us-users", dump(leaf("user.country", "eq", "US")), "us")
        self.assertEqual(router.route(CLICK_EVENT), ["web", "us"])

    def test_bad_event_changes_nothing(self):
        router = self.router(default_queue="rest")
        router.add_filter("f", dump(leaf("a", "exists", False)), "q")
        for text in ("", "{", "[]", "1", "null", '{"a": NaN}', '{"a": 1e999}', "{} {}", None, {},
                     '{"a": ' + "[" * 200000 + "]" * 200000 + "}"):
            with self.assertRaises(ValueError):
                router.route(text)
        self.assertEqual(router.pending("q"), [])
        self.assertEqual(router.pending("rest"), [])

    def test_dead_letter_queue(self):
        router = self.router(default_queue="rest", dead_letter_queue="dead")
        router.add_filter("f", dump(leaf("a", "exists", False)), "q")
        self.assertEqual(router.pending("dead"), [])
        bad = ["", "{", "[]", "1", "null", '{"a": NaN}', '{"a": 1e999}', "{} {}",
               '{"a": ' + "[" * 200000 + "]" * 200000 + "}"]
        for text in bad:
            self.assertEqual(router.route(text), ["dead"])
        self.assertEqual(router.filters_checked, 0)
        for value in (None, {}, b"{}"):
            with self.assertRaises(ValueError):
                router.route(value)
        self.assertEqual(router.pending("dead"), bad)
        self.assertEqual(router.pending("q"), [])
        self.assertEqual(router.pending("rest"), [])
        self.assertEqual(router.route('{"a": 1}'), ["rest"])
        self.assertEqual(router.route("{}"), ["q"])
        self.assertEqual(router.pending("dead"), bad)
        self.assertEqual(router.receive("dead"), "")

    def test_dead_letter_queue_can_be_shared(self):
        router = self.router(default_queue="d", dead_letter_queue="d")
        self.assertEqual(router.route("{"), ["d"])
        router.add_filter("f", dump(leaf("a", "eq", 1)), "d")
        self.assertEqual(router.route('{"a": 1}'), ["d"])
        self.assertEqual(router.route("{}"), ["d"])
        self.assertEqual(router.pending("d"), ["{", '{"a": 1}', "{}"])

    def test_bad_filter_changes_nothing(self):
        router = self.router()
        router.add_filter("f", dump(leaf("a", "eq", 1)), "q")
        with self.assertRaises(ValueError):
            router.add_filter("g", "{", "new")
        with self.assertRaises(ValueError):
            router.pending("new")
        with self.assertRaises(ValueError):
            router.add_filter("f", dump(leaf("a", "eq", 2)), "q")
        self.assertEqual(router.route('{"a": 2}'), [])
        self.assertEqual(router.route('{"a": 1}'), ["q"])
        router.add_filter("g", dump(leaf("a", "eq", 2)), "new")
        self.assertEqual(router.route('{"a": 2}'), ["new"])

    def test_bad_names(self):
        router = self.router()
        good = dump(leaf("a", "eq", 1))
        for filter_id, queue in (("", "q"), ("f", ""), (None, "q"), ("f", None), (1, "q")):
            with self.assertRaises(ValueError):
                router.add_filter(filter_id, good, queue)
        for call in (router.receive, router.pending, router.remove_filter):
            with self.assertRaises(ValueError):
                call("nope")
        for options in ({"syntax": "yaml"}, {"default_queue": ""}, {"dead_letter_queue": ""},
                        {"dead_letter_queue": 1}):
            with self.assertRaises(ValueError):
                self.router(**options)

    def test_no_filters(self):
        self.assertEqual(self.router().route("{}"), [])
        self.assertEqual(self.router(default_queue="d").route("{}"), ["d"])

    def test_text_syntax(self):
        router = self.router(syntax="text")
        router.add_filter("f", 'type == "order" AND amount >= 100', "high")
        self.assertEqual(router.route(ORDER_EVENT), ["high"])
        with self.assertRaises(ValueError):
            router.add_filter("g", BIG_ORDER, "high")

    def test_random_against_brute_force(self):
        rng = random.Random(105)
        for trial in range(120):
            first_only, default = rng.random() < 0.3, rng.choice([None, "q0", "d"])
            dead = rng.choice([None, "q1", "dead"])
            router = self.router(first_match_only=first_only, default_queue=default, dead_letter_queue=dead)
            stored, queues = [], {name: [] for name in (default, dead) if name is not None}
            for step in range(40):
                action = rng.random()
                if action < 0.4:
                    node, queue = random_node(rng, 2), f"q{rng.randrange(4)}"
                    router.add_filter(f"f{step}", dump(node), queue)
                    stored.append((f"f{step}", node, queue))
                    queues.setdefault(queue, [])
                elif action < 0.5 and stored:
                    router.remove_filter(stored.pop(rng.randrange(len(stored)))[0])
                elif action < 0.6 and queues:
                    name = rng.choice(sorted(queues))
                    self.assertEqual(router.receive(name), queues[name].pop(0) if queues[name] else None)
                elif action < 0.65:
                    text = rng.choice(["", "{", "[1]", '"a"', '{"a": NaN}'])
                    if dead is None:
                        with self.assertRaises(ValueError):
                            router.route(text)
                    else:
                        queues[dead].append(text)
                        self.assertEqual(router.route(text), [dead])
                else:
                    event = random_event(rng)
                    text = json.dumps(event)
                    hits = [q for _, node, q in stored if brute_match(node, event)]
                    expected = [q for i, q in enumerate(hits) if q not in hits[:i]]
                    if first_only:
                        expected = expected[:1]
                    if not expected and default is not None:
                        expected = [default]
                    for name in expected:
                        queues[name].append(text)
                    self.assertEqual(router.route(text), expected)
            for name, waiting in queues.items():
                self.assertEqual(router.pending(name), waiting)


class EventRouterTests(RouterContract, unittest.TestCase):
    router = EventRouter


class LargeScaleEventRouterTests(RouterContract, unittest.TestCase):
    router = LargeScaleEventRouter

    def test_few_filters_are_checked(self):
        router = self.router()
        for i in range(2000):
            node = {"and": [leaf("amount", "ge", 0), leaf("customer", "eq", i)]}
            router.add_filter(f"f{i}", dump(node), f"q{i}")
        router.add_filter("large", dump(leaf("amount", "ge", 1000)), "large")
        for i in range(100):
            self.assertEqual(router.route(dump({"customer": i, "amount": 5})), [f"q{i}"])
        self.assertGreaterEqual(router.filters_checked, 100)
        self.assertLessEqual(router.filters_checked, 200)


class LargeScaleAdversarialTests(unittest.TestCase):
    def test_shared_first_demand_does_not_collect_every_filter(self):
        router = LargeScaleEventRouter()
        for i in range(1000):
            node = {"and": [leaf("type", "eq", "order"), leaf("customer", "eq", i)]}
            router.add_filter(f"f{i}", dump(node), f"q{i}")
        for i in range(0, 1000, 10):
            self.assertEqual(router.route(dump({"type": "order", "customer": i})), [f"q{i}"])
        self.assertLessEqual(router.filters_checked, 500)

    def test_removal_after_the_stored_set_changed(self):
        router = LargeScaleEventRouter()
        both = dump({"and": [leaf("a", "eq", 1), leaf("b", "eq", 1)]})
        for name in ("f1", "f2", "f3", "f4"):
            router.add_filter(name, both, name)
        event = '{"a": 1, "b": 1}'
        for gone, left in (("f1", ["f2", "f3", "f4"]), ("f3", ["f2", "f4"]), ("f2", ["f4"]), ("f4", [])):
            router.remove_filter(gone)
            self.assertEqual(router.route(event), left)
        router.add_filter("f1", both, "f1")
        self.assertEqual(router.route(event), ["f1"])

    def test_huge_numbers(self):
        self.assertTrue(filter_matches(dump(leaf("n", "gt", 1.5)), dump({"n": 10 ** 400})))
        self.assertFalse(filter_matches(dump(leaf("n", "eq", 1.5)), dump({"n": -10 ** 400})))
        with self.assertRaises(ValueError):
            filter_matches(dump(leaf("n", "eq", 1)), '{"n": ' + "9" * 5000 + "}")


class ReviewTests(unittest.TestCase):
    def test_text_depth_counts_and_or_nodes(self):
        # Each round adds an "or" node and an "and" node, so the tree grows twice as fast.
        def nested(rounds):
            text = "a == 1"
            for _ in range(rounds):
                text = f"(a == 2 OR a == 1 AND {text})"
            return text

        fits = (MAX_DEPTH - 1) // 2
        self.assertTrue(filter_matches(nested(fits), '{"a": 1}', syntax="text"))
        with self.assertRaises(ValueError):
            filter_matches(nested(fits + 1), '{"a": 1}', syntax="text")

    def test_or_over_two_paths_delivers_once(self):
        for cls in (EventRouter, LargeScaleEventRouter):
            router = cls()
            node = {"or": [leaf("a", "eq", 1), leaf("b", "in", [True, 2])]}
            router.add_filter("f", dump(node), "q")
            self.assertEqual(router.route('{"a": 1.0, "b": true}'), ["q"])
            self.assertEqual(router.route('{"a": true, "b": 1}'), [])
            self.assertEqual(len(router.pending("q")), 1)
            self.assertEqual(router.filters_checked, 2 if cls is EventRouter else 1)


if __name__ == "__main__":
    unittest.main()

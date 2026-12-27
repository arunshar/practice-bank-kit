"""Tests for b050. The reference model keeps removed rules in the graph."""

import random
import unittest

from solution import (
    OrderValidator,
    default_validator,
    price_range_rule,
    prohibited_items_rule,
)


def order(*pairs):
    """Build an order from (name, price in cents) pairs."""
    return {"id": "o1", "items": [{"name": n, "price": p} for n, p in pairs]}


def ok(_order):
    return None


def bad(_order):
    return "bad"


def names(failures):
    return [rule for rule, _ in failures]


def build(*rules):
    """Build a validator from (name, check, prerequisites) triples."""
    validator = OrderValidator()
    for name, check, prerequisites in rules:
        validator.add_rule(name, check, prerequisites)
    return validator


class TestExamples(unittest.TestCase):
    """The examples of question.md, in the same order."""

    def test_example_1_built_in_rules(self):
        v = default_validator(["knife"], 100, 5000)
        r = v.validate(order(("pen", 250), ("book", 1800)))
        self.assertTrue(r.ok)
        self.assertEqual(r.passed, ["prohibited_items", "price_range"])
        self.assertEqual((r.failures, r.skipped), ([], []))

        r = v.validate(order(("knife", 900)))
        self.assertFalse(r.ok)
        self.assertEqual(names(r.failures), ["prohibited_items"])
        self.assertEqual(r.passed, ["price_range"])

        r = v.validate(order(("knife", 9900), ("gum", 99)))
        self.assertEqual(names(r.failures), ["prohibited_items", "price_range"])
        messages = dict(r.failures)
        self.assertIn("knife", messages["prohibited_items"])
        self.assertNotIn("gum", messages["prohibited_items"])
        self.assertIn("knife", messages["price_range"])
        self.assertIn("gum", messages["price_range"])

    def test_example_2_limits_are_inclusive(self):
        v = default_validator([], 100, 5000)
        for price, expected in [(99, False), (100, True), (5000, True), (5001, False)]:
            with self.subTest(price=price):
                self.assertEqual(v.validate(order(("pen", price))).ok, expected)

    def test_example_3_blocked_rules(self):
        v = build(("stock", bad, []), ("address", ok, []),
                  ("shipping", ok, ["stock", "address"]), ("eta", ok, ["shipping"]))
        r = v.validate(order())
        self.assertEqual(r.failures, [("stock", "bad")])
        self.assertEqual(r.passed, ["address"])
        self.assertEqual(r.skipped, ["shipping", "eta"])

    def test_example_4_removal_rewires(self):
        v = build(("a", ok, []), ("b", ok, []), ("m", ok, ["a", "b"]),
                  ("x", ok, ["m"]), ("y", ok, ["m"]))
        v.remove_rule("m")
        self.assertEqual(v.prerequisites_of("x"), {"a", "b"})
        self.assertEqual(v.prerequisites_of("y"), {"a", "b"})
        self.assertEqual(v.prerequisites_of("a"), set())
        self.assertEqual(v.execution_order(), ["a", "b", "x", "y"])

    def test_example_5_late_edge_and_cycle(self):
        v = build(("a", ok, []), ("b", ok, ["a"]), ("c", ok, []))
        v.add_dependency("a", "c")
        self.assertEqual(v.execution_order(), ["c", "a", "b"])
        with self.assertRaises(ValueError):
            v.add_dependency("c", "b")
        self.assertEqual(v.execution_order(), ["c", "a", "b"])
        self.assertEqual(v.prerequisites_of("c"), set())


class TestVariants(unittest.TestCase):
    def setUp(self):
        self.calls = []

    def recorder(self, name, message=None):
        def check(_order):
            self.calls.append(name)
            return message
        return check

    def validator(self):
        return build(("a", self.recorder("a"), []),
                     ("b", self.recorder("b", "no"), ["a"]),
                     ("c", self.recorder("c"), ["b"]),
                     ("d", self.recorder("d", "no"), []))

    def test_collect_all_is_the_default(self):
        r = self.validator().validate(order())
        self.assertEqual(self.calls, ["a", "b", "d"])
        self.assertEqual(names(r.failures), ["b", "d"])
        self.assertEqual(r.skipped, ["c"])

    def test_stop_at_first(self):
        r = self.validator().validate(order(), stop_at_first=True)
        self.assertEqual(self.calls, ["a", "b"])
        self.assertEqual(names(r.failures), ["b"])
        self.assertEqual(r.skipped, ["c", "d"])

    def test_order_only(self):
        r = self.validator().validate(order(), skip_blocked=False)
        self.assertEqual(self.calls, ["a", "b", "c", "d"])
        self.assertEqual(r.passed, ["a", "c"])
        self.assertEqual(names(r.failures), ["b", "d"])
        self.assertEqual(r.skipped, [])

    def test_order_only_and_stop_at_first(self):
        r = self.validator().validate(order(), skip_blocked=False, stop_at_first=True)
        self.assertEqual(self.calls, ["a", "b"])
        self.assertEqual(r.skipped, ["c", "d"])


class TestRuleChanges(unittest.TestCase):
    def test_empty_validator_accepts(self):
        r = OrderValidator().validate(order(("knife", 1)))
        self.assertTrue(r.ok)
        self.assertEqual((r.passed, r.failures, r.skipped), ([], [], []))

    def test_plan_is_refreshed_after_each_change(self):
        v = default_validator(["knife"], 100, 5000)
        target = order(("knife", 900), ("pen", 200))
        self.assertFalse(v.validate(target).ok)
        v.remove_rule("prohibited_items")
        self.assertTrue(v.validate(target).ok)
        v.add_rule("one_item", lambda o: "too many" if len(o["items"]) > 1 else None)
        self.assertEqual(names(v.validate(target).failures), ["one_item"])
        v.add_dependency("price_range", "one_item")
        self.assertEqual(v.validate(target).skipped, ["price_range"])

    def test_remove_root_and_leaf(self):
        v = build(("a", ok, []), ("b", ok, ["a"]), ("c", ok, ["b"]))
        v.remove_rule("a")
        self.assertEqual(v.prerequisites_of("b"), set())
        v.remove_rule("c")
        self.assertEqual(v.execution_order(), ["b"])
        v.remove_rule("b")
        self.assertEqual(v.execution_order(), [])

    def test_removal_keeps_existing_direct_edge(self):
        v = build(("a", ok, []), ("m", ok, ["a"]), ("x", ok, ["a", "m"]))
        v.remove_rule("m")
        self.assertEqual(v.prerequisites_of("x"), {"a"})
        self.assertEqual(v.execution_order(), ["a", "x"])

    def test_rewired_edge_blocks_and_still_prevents_cycles(self):
        v = build(("a", bad, []), ("m", ok, ["a"]), ("x", ok, ["m"]))
        v.remove_rule("m")
        self.assertEqual(v.validate(order()).skipped, ["x"])
        with self.assertRaises(ValueError):
            v.add_dependency("a", "x")

    def test_removal_of_a_young_hub_frees_an_older_rule_at_once(self):
        # x is older than y, but it waited for m. After the removal it runs before y again.
        v = build(("a", ok, []), ("x", ok, []), ("y", ok, []), ("m", ok, ["a"]))
        v.add_dependency("x", "m")
        self.assertEqual(v.execution_order(), ["a", "y", "m", "x"])
        v.remove_rule("m")
        self.assertEqual(v.execution_order(), ["a", "x", "y"])

    def test_removal_of_two_linked_hubs_in_either_order(self):
        for first, second in (("m", "n"), ("n", "m")):
            v = build(("a", bad, []), ("b", ok, []), ("m", ok, ["a", "b"]),
                      ("n", ok, ["m", "b"]), ("x", ok, ["n"]), ("y", ok, ["m", "n"]))
            v.remove_rule(first)
            v.remove_rule(second)
            for rule in ("x", "y"):
                self.assertEqual(v.prerequisites_of(rule), {"a", "b"})
            self.assertEqual(v.validate(order()).skipped, ["x", "y"])

    def test_readded_name_is_a_new_rule_with_no_old_edges(self):
        v = build(("a", ok, []), ("b", ok, ["a"]), ("c", ok, ["b"]))
        v.remove_rule("b")
        v.add_rule("b", bad)
        self.assertEqual(v.prerequisites_of("b"), set())
        self.assertEqual(v.prerequisites_of("c"), {"a"})
        self.assertEqual(v.execution_order(), ["a", "c", "b"])

    def test_ties_use_insertion_order_and_not_names(self):
        v = build(("z", ok, []), ("m", ok, []), ("a", ok, []))
        self.assertEqual(v.execution_order(), ["z", "m", "a"])
        v.add_dependency("z", "a")
        self.assertEqual(v.execution_order(), ["m", "a", "z"])

    def test_repeated_edge_changes_nothing(self):
        v = build(("a", ok, []), ("b", ok, ["a", "a"]))
        v.add_dependency("b", "a")
        self.assertEqual(v.prerequisites_of("b"), {"a"})
        self.assertEqual(v.execution_order(), ["a", "b"])

    def test_rejected_calls_change_nothing(self):
        v = build(("a", ok, []), ("b", ok, ["a"]))
        attempts = [
            lambda: v.add_rule("a", ok),                    # duplicate name
            lambda: v.add_rule("c", ok, ["a", "ghost"]),    # unknown prerequisite
            lambda: v.add_rule("c", ok, ["c"]),             # itself
            lambda: v.add_rule("c", ok, "ab"),              # one bare string
            lambda: v.add_rule("c", ok, None),              # not a collection
            lambda: v.add_rule("c", ok, [["a"]]),           # not hashable
            lambda: v.add_rule("c", ok, ["a", ""]),         # empty name
            lambda: v.add_rule("c", None),                  # not callable
            lambda: v.add_rule("", ok),
            lambda: v.add_rule(-1, ok),
            lambda: v.remove_rule("ghost"),
            lambda: v.prerequisites_of("ghost"),
            lambda: v.add_dependency("a", "a"),
            lambda: v.add_dependency("a", "b"),
            lambda: v.add_dependency("a", "ghost"),
            lambda: v.add_dependency("ghost", "a"),
        ]
        for number, attempt in enumerate(attempts):
            with self.subTest(number=number):
                with self.assertRaises(ValueError):
                    attempt()
                self.assertEqual(v.execution_order(), ["a", "b"])
                self.assertEqual(v.prerequisites_of("a"), set())
                self.assertEqual(v.prerequisites_of("b"), {"a"})
        # A half-finished add would leave a dangling edge that shows up here.
        v.remove_rule("a")
        self.assertEqual(v.execution_order(), ["b"])

    def test_returned_set_is_a_copy(self):
        v = build(("a", ok, []), ("b", ok, ["a"]))
        v.prerequisites_of("b").clear()
        self.assertEqual(v.prerequisites_of("b"), {"a"})

    def test_a_running_validation_uses_one_snapshot(self):
        v = OrderValidator()

        def remove_next(_order):
            v.remove_rule("next")
            return None

        v.add_rule("first", remove_next)
        v.add_rule("next", ok, ["first"])
        self.assertEqual(v.validate(order()).passed, ["first", "next"])
        self.assertEqual(v.execution_order(), ["first"])

    def test_long_chain_needs_no_recursion(self):
        v = OrderValidator()
        size = 5000
        v.add_rule("r0", ok)
        for i in range(1, size):
            v.add_rule(f"r{i}", ok, [f"r{i - 1}"])
        with self.assertRaises(ValueError):
            v.add_dependency("r0", f"r{size - 1}")
        self.assertEqual(len(v.validate(order()).passed), size)


class TestChecksAndOrders(unittest.TestCase):
    def test_empty_order_passes(self):
        self.assertTrue(default_validator(["knife"], 1, 2).validate(order()).ok)

    def test_names_match_exactly(self):
        check = prohibited_items_rule({"knife"})
        for name in ("Knife", "knife ", "penknife"):
            self.assertIsNone(check(order((name, 1))))
        self.assertIsNotNone(check(order(("pen", 1), ("knife", 1))))

    def test_prohibited_names_are_copied(self):
        banned = ["knife"]
        check = prohibited_items_rule(banned)
        banned.clear()
        self.assertIsNotNone(check(order(("knife", 1))))

    def test_generators_and_non_ascii_names(self):
        check = prohibited_items_rule(name for name in ("couteau", "\u5200"))
        self.assertIn("\u5200", check(order(("\u5200", 1))))
        v = build(("a", ok, []), ("b", ok, []))
        v.add_rule("c", ok, (name for name in "ab"))
        self.assertEqual(v.prerequisites_of("c"), {"a", "b"})

    def test_open_and_single_point_ranges(self):
        self.assertIsNone(price_range_rule()(order(("a", -10**12))))
        self.assertIsNone(price_range_rule(low=0)(order(("a", 10**12))))
        self.assertIsNotNone(price_range_rule(low=0)(order(("a", -1))))
        self.assertIsNone(price_range_rule(high=0)(order(("a", 0))))
        self.assertIsNotNone(price_range_rule(high=0)(order(("a", 1))))
        point = price_range_rule(5, 5)
        self.assertEqual([point(order(("a", p))) is None for p in (4, 5, 6)],
                         [False, True, False])

    def test_bad_settings(self):
        for make in (lambda: price_range_rule(2, 1),
                     lambda: price_range_rule(1.5, 2),
                     lambda: price_range_rule(True, 2),
                     lambda: prohibited_items_rule("knife"),
                     lambda: prohibited_items_rule(None),
                     lambda: prohibited_items_rule([["knife"]]),
                     lambda: prohibited_items_rule([3])):
            with self.assertRaises(ValueError):
                make()

    def test_malformed_orders_raise(self):
        v = default_validator(["knife"], 1, 100)
        item = {"name": "pen", "price": 5}
        for broken in (None, [], {}, {"items": None}, {"items": "pen"},
                       {"items": [None]}, {"items": [{"price": 5}]},
                       {"items": [{"name": "", "price": 5}]},
                       {"items": [{"name": 7, "price": 5}]},
                       {"items": [{"name": "pen"}]},
                       {"items": [item, {"name": "pen", "price": "5"}]},
                       {"items": [{"name": "pen", "price": 5.0}]},
                       {"items": [{"name": "pen", "price": True}]}):
            with self.subTest(broken=broken):
                with self.assertRaises(ValueError):
                    v.validate(broken)

    def test_check_with_wrong_return_type(self):
        for value in (True, False, "", 0):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    build(("r", lambda _o, value=value: value, [])).validate(order())

    def test_error_inside_a_check_reaches_the_caller(self):
        def broken(_order):
            raise KeyError("coupon")
        with self.assertRaises(KeyError):
            build(("r", broken, [])).validate(order())


class ReferenceModel:
    """Brute force. A removed rule stays in the graph and is only marked dead.

    A live rule p is a direct prerequisite of a live rule r exactly when some
    path from p to r has only dead rules in between.
    """

    def __init__(self):
        self.parents = []   # node number -> set of parent node numbers
        self.fails = []     # node number -> does the check fail
        self.live = {}      # name -> node number

    def add(self, name, fails, prerequisites):
        self.parents.append({self.live[p] for p in prerequisites})
        self.fails.append(fails)
        self.live[name] = len(self.parents) - 1

    def label(self, node):
        return next((n for n, i in self.live.items() if i == node), None)

    def nearest(self, node):
        found = set()
        for parent in self.parents[node]:
            name = self.label(parent)
            found |= {name} if name is not None else self.nearest(parent)
        return found

    def ancestors(self, node):
        found = set(self.parents[node])
        for parent in self.parents[node]:
            found |= self.ancestors(parent)
        return found

    def order(self):
        placed = []
        by_age = sorted(self.live, key=self.live.get)
        while len(placed) < len(by_age):
            placed.append(next(n for n in by_age if n not in placed
                               and self.nearest(self.live[n]) <= set(placed)))
        return placed

    def outcome(self):
        """A rule is skipped exactly when some live ancestor would fail."""
        passed, failed, skipped = [], [], []
        live_nodes = set(self.live.values())
        for name in self.order():
            node = self.live[name]
            if any(self.fails[a] for a in self.ancestors(node) & live_nodes):
                skipped.append(name)
            else:
                (failed if self.fails[node] else passed).append(name)
        return passed, failed, skipped


class TestAgainstBruteForce(unittest.TestCase):
    def test_random_operations(self):
        rng = random.Random(50)
        rejected = accepted = removed = 0
        for _ in range(250):
            v, model = OrderValidator(), ReferenceModel()
            for _ in range(22):
                existing = list(model.live)
                action = rng.random()
                if len(existing) < 2 or action < 0.4:
                    name = rng.choice("abcdefghij")
                    if name in model.live:
                        continue
                    chosen = rng.sample(existing, rng.randint(0, min(3, len(existing))))
                    fails = rng.random() < 0.25
                    v.add_rule(name, bad if fails else ok, chosen)
                    model.add(name, fails, chosen)
                elif action < 0.75:
                    rule, needed = rng.choice(existing), rng.choice(existing)
                    r, p = model.live[rule], model.live[needed]
                    if r == p or r in model.ancestors(p):
                        rejected += 1
                        with self.assertRaises(ValueError):
                            v.add_dependency(rule, needed)
                    else:
                        accepted += 1
                        v.add_dependency(rule, needed)
                        model.parents[r].add(p)
                else:
                    name = rng.choice(existing)
                    v.remove_rule(name)
                    del model.live[name]
                    removed += 1

                self.assertEqual(v.execution_order(), model.order())
                for name, node in model.live.items():
                    self.assertEqual(v.prerequisites_of(name), model.nearest(node))
                result = v.validate(order())
                self.assertEqual(
                    (result.passed, names(result.failures), result.skipped),
                    model.outcome())
        # The run must exercise each branch often enough to mean something.
        self.assertGreater(min(rejected, accepted, removed), 100)

    def test_random_orders(self):
        rng = random.Random(51)
        for _ in range(2000):
            low, high = sorted(rng.sample(range(-3, 8), 2))
            banned = set(rng.sample("abcde", rng.randint(0, 3)))
            pairs = [(rng.choice("abcde"), rng.randint(-4, 9))
                     for _ in range(rng.randint(0, 4))]
            expected = []
            if any(name in banned for name, _ in pairs):
                expected.append("prohibited_items")
            if any(price not in range(low, high + 1) for _, price in pairs):
                expected.append("price_range")
            r = default_validator(banned, low, high).validate(order(*pairs))
            self.assertEqual(names(r.failures), expected)


if __name__ == "__main__":
    unittest.main()

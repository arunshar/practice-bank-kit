import copy
import json
import random
import unittest

from solution import filter_by_rules, filter_products, run_filter


def product(pid, tags, price):
    return {"id": pid, "categoryTags": list(tags), "price": price}


def rule(operator, tags=None, low=None, high=None):
    out = {"operator": operator}
    if tags is not None:
        out["categoryTags"] = list(tags)
    if low is not None:
        out["minPrice"] = low
    if high is not None:
        out["maxPrice"] = high
    return out


SHOP = [product("a", ["Home"], 0), product("b", ["toys", "BOOKS"], 50), product("c", [], 100)]

EXAMPLE_1 = (
    '{"products":[{"id":"p1","categoryTags":["ELECTRONICS","HOME"],"price":100},'
    '{"id":"p2","categoryTags":["kitchen"],"price":50},'
    '{"id":"p3","categoryTags":["books"],"price":20}],'
    '"rule":{"categoryTags":["electronics"],"maxPrice":50,"operator":"OR"}}'
)
EXAMPLE_2 = (
    '{"products":[{"id":"p1","categoryTags":["ELECTRONICS","HOME"],"price":100},'
    '{"id":"p2","categoryTags":["kitchen"],"price":50},'
    '{"id":"p3","categoryTags":["electronics"],"price":101}],'
    '"rule":{"categoryTags":["Electronics"],"minPrice":80,"maxPrice":100,"operator":"AND"}}'
)


def brute_matches(item, r):
    results = []
    if r.get("categoryTags") is not None:
        hit = False
        for mine in item["categoryTags"]:
            for theirs in r["categoryTags"]:
                if mine.casefold() == theirs.casefold():
                    hit = True
        results.append(hit)
    low, high = r.get("minPrice"), r.get("maxPrice")
    if low is not None or high is not None:
        inside = True
        if low is not None and item["price"] < low:
            inside = False
        if high is not None and item["price"] > high:
            inside = False
        results.append(inside)
    if r["operator"] == "AND":
        return False not in results
    return True in results


class ExampleTests(unittest.TestCase):
    def test_source_examples(self):
        for text, expected in ((EXAMPLE_1, ["p1", "p2", "p3"]), (EXAMPLE_2, ["p1"])):
            request = json.loads(text)
            self.assertEqual(filter_products(request["products"], request["rule"]), expected)
            self.assertEqual(run_filter(text).replace(" ", ""),
                             json.dumps(expected, separators=(",", ":")))


class RuleTests(unittest.TestCase):
    def test_empty_catalog(self):
        self.assertEqual(filter_products([], rule("AND", ["x"])), [])
        self.assertEqual(run_filter('{"products":[],"rule":{"operator":"OR"}}'), "[]")

    def test_no_test_on(self):
        for r in ({"operator": "AND"},
                  {"operator": "AND", "categoryTags": None, "minPrice": None, "maxPrice": None}):
            self.assertEqual(filter_products(SHOP, r), ["a", "b", "c"])
            self.assertEqual(filter_products(SHOP, dict(r, operator="OR")), [])

    def test_empty_rule_tags(self):
        self.assertEqual(filter_products(SHOP, rule("AND", [])), [])
        self.assertEqual(filter_products(SHOP, rule("OR", [])), [])
        self.assertEqual(filter_products(SHOP, rule("AND", [], low=0)), [])
        self.assertEqual(filter_products(SHOP, rule("OR", [], low=50)), ["b", "c"])

    def test_only_one_test_on(self):
        for op in ("AND", "OR"):
            self.assertEqual(filter_products(SHOP, rule(op, ["books"])), ["b"])
            self.assertEqual(filter_products(SHOP, rule(op, low=50)), ["b", "c"])
            self.assertEqual(filter_products(SHOP, rule(op, high=50)), ["a", "b"])

    def test_bounds_are_inclusive(self):
        self.assertEqual(filter_products(SHOP, rule("AND", low=50, high=50)), ["b"])
        self.assertEqual(filter_products(SHOP, rule("AND", low=0, high=100)), ["a", "b", "c"])
        self.assertEqual(filter_products(SHOP, rule("AND", low=50.5, high=99.5)), [])

    def test_zero_bound_is_on(self):
        self.assertEqual(filter_products(SHOP, rule("OR", low=0)), ["a", "b", "c"])
        self.assertEqual(filter_products(SHOP, rule("AND", high=0)), ["a"])
        self.assertEqual(filter_products(SHOP, rule("OR", high=0)), ["a"])

    def test_bounds_form_one_test_under_or(self):
        items = [product("low", [], 10), product("in", [], 90), product("high", [], 200)]
        self.assertEqual(filter_products(items, rule("OR", ["x"], 80, 100)), ["in"])

    def test_case_is_ignored_both_ways(self):
        self.assertEqual(filter_products(SHOP, rule("AND", ["HOME"])), ["a"])
        self.assertEqual(filter_products(SHOP, rule("AND", ["books"])), ["b"])
        items = [product("s", ["STRASSE"], 1)]
        self.assertEqual(filter_products(items, rule("AND", ["stra\u00dfe"])), ["s"])
        items = [product("s", ["stra\u00dfe"], 1)]
        self.assertEqual(filter_products(items, rule("AND", ["STRASSE"])), ["s"])

    def test_tags_are_whole_strings(self):
        self.assertEqual(filter_products(SHOP, rule("AND", ["book"])), [])
        self.assertEqual(filter_products(SHOP, rule("AND", [" books"])), [])

    def test_order_and_repeated_ids(self):
        items = [product("z", ["t"], 3), product("a", ["t"], 2), product("z", ["T"], 1)]
        self.assertEqual(filter_products(items, rule("AND", ["t"])), ["z", "a", "z"])

    def test_inputs_are_not_changed(self):
        items, r = copy.deepcopy(SHOP), rule("OR", ["HoMe"], 1, 2)
        before = copy.deepcopy((items, r))
        filter_products(items, r)
        self.assertEqual((items, r), before)

    def test_bad_operator(self):
        for bad in ("and", "Or", "XOR", "", None):
            with self.assertRaises(ValueError):
                filter_products(SHOP, {"operator": bad})
        with self.assertRaises(ValueError):
            filter_products([], {"categoryTags": ["x"]})

    def test_reversed_bounds(self):
        with self.assertRaises(ValueError):
            filter_products(SHOP, rule("OR", low=2, high=1))


class SeveralRulesTests(unittest.TestCase):
    def test_joiners(self):
        rules = [rule("AND", low=50), rule("OR", ["toys"], high=0)]
        self.assertEqual(filter_by_rules(SHOP, rules, "AND"), ["b"])
        self.assertEqual(filter_by_rules(SHOP, rules, "OR"), ["a", "b", "c"])

    def test_no_rules(self):
        self.assertEqual(filter_by_rules(SHOP, [], "AND"), ["a", "b", "c"])
        self.assertEqual(filter_by_rules(SHOP, [], "OR"), [])

    def test_bad_joiner_and_bad_rule(self):
        with self.assertRaises(ValueError):
            filter_by_rules(SHOP, [], "xor")
        with self.assertRaises(ValueError):
            filter_by_rules([], [{"operator": "nope"}], "AND")


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(2026)
        pool = ["a", "A", "b", "B", "cc", "cC", "d"]

        def tags():
            return rng.sample(pool, rng.randint(0, 3))

        def random_rule():
            low, high = sorted((rng.randint(0, 5), rng.randint(0, 5)))
            return rule(rng.choice(["AND", "OR"]),
                        tags() if rng.random() < 0.7 else None,
                        low if rng.random() < 0.5 else None,
                        high if rng.random() < 0.5 else None)

        for _ in range(3000):
            items = [product(f"p{rng.randint(0, 9)}", tags(), rng.randint(0, 5))
                     for _ in range(rng.randint(0, 6))]
            r = random_rule()
            self.assertEqual(filter_products(items, r),
                             [p["id"] for p in items if brute_matches(p, r)], (items, r))
            rules = [random_rule() for _ in range(rng.randint(0, 3))]
            for joiner, combine in (("AND", all), ("OR", any)):
                expected = [p["id"] for p in items
                            if combine([brute_matches(p, x) for x in rules])]
                self.assertEqual(filter_by_rules(items, rules, joiner), expected)


class LargeInputTests(unittest.TestCase):
    def test_many_products_and_many_rule_tags(self):
        # Comparing every product tag with every rule tag is far too slow here.
        items = [product(str(i), [f"x{i}"], i) for i in range(100000)]
        wanted = [f"y{i}" for i in range(100000)] + ["X99999"]
        self.assertEqual(filter_products(items, rule("AND", wanted)), ["99999"])


class AdversarialTests(unittest.TestCase):
    def test_unicode_forms_are_not_merged(self):
        items = [product("composed", ["caf\u00e9"], 1), product("split", ["cafe\u0301"], 1)]
        self.assertEqual(filter_products(items, rule("AND", ["CAF\u00c9"])), ["composed"])

    def test_repeated_tags_do_not_repeat_ids(self):
        items = [product("", ["a", "A", "a"], 10**12)]
        for op in ("AND", "OR"):
            self.assertEqual(filter_products(items, rule(op, ["a", "a"], 10**12, 10**12)), [""])

    def test_null_values_in_json_turn_tests_off(self):
        text = ('{"products":[{"id":"\u00fc","categoryTags":[],"price":0}],'
                '"rule":{"categoryTags":null,"minPrice":null,"maxPrice":0,"operator":"AND"}}')
        self.assertEqual(json.loads(run_filter(text)), ["\u00fc"])


if __name__ == "__main__":
    unittest.main()

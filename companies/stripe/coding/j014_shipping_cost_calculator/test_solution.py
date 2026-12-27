"""Tests for j014. They import only from the module `solution`."""

import copy
import random
import unittest

from solution import (
    ShippingQuoter,
    flat_shipping_cost,
    mixed_shipping_cost,
    parse_rates_csv,
    quote_orders_csv,
    tiered_shipping_cost,
    volume_shipping_cost,
)


def order(*lines, country="US"):
    return {"country": country,
            "items": [{"product": p, "quantity": q} for p, q in lines]}


def tier(low, high, cost, kind=None):
    made = {"min": low, "max": high, "cost": cost}
    if kind is not None:
        made["type"] = kind
    return made


FLAT = {"US": {"mug": 500, "lamp": 1200}, "CA": {"mug": 700}}
MUG = [tier(1, 3, 500), tier(4, 6, 400), tier(7, None, 300)]
LAMP = [tier(1, 2, 1000, "fixed"), tier(3, 5, 900, "incremental"),
        tier(6, None, 2000, "fixed")]
TIERED = {"US": {"mug": MUG}}
MIXED = {"US": {"mug": MUG, "lamp": LAMP}}

RATES_CSV = """country,product,min,max,type,cost
US,lamp,3,5,incremental,900
US,lamp,1,2,fixed,1000
US,lamp,6,,fixed,2000

US, mug ,1,3,,500
US,mug,4,6,,400
US,mug,7,,,300
CA,mug,1,,,700
"""


def brute_mixed(quantity, tiers):
    """Price unit by unit, and charge a fixed tier on its first unit only."""
    total, seen = 0, set()
    for unit in range(1, quantity + 1):
        for i, t in enumerate(tiers):
            if t["min"] <= unit and (t["max"] is None or unit <= t["max"]):
                if t.get("type") != "fixed":
                    total += t["cost"]
                elif i not in seen:
                    seen.add(i)
                    total += t["cost"]
    return total


def brute_volume(quantity, tiers):
    for t in tiers:
        if t["min"] <= quantity and (t["max"] is None or quantity <= t["max"]):
            return t["cost"] if t.get("type") == "fixed" else t["cost"] * quantity
    return 0


def random_tiers(rng, kinds):
    tiers, low = [], 1
    for _ in range(rng.randint(0, 4)):
        high = low + rng.randint(0, 3)
        tiers.append(tier(low, high, rng.randint(0, 9), rng.choice(kinds)))
        low = high + 1
    tiers.append(tier(low, None, rng.randint(0, 9), rng.choice(kinds)))
    rng.shuffle(tiers)
    return tiers


class FlatTests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(flat_shipping_cost(order(("mug", 7), ("lamp", 2)), FLAT), 5900)

    def test_example_2_empty_order(self):
        self.assertEqual(flat_shipping_cost(order(), FLAT), 0)

    def test_country_changes_price(self):
        self.assertEqual(flat_shipping_cost(order(("mug", 2), country="CA"), FLAT), 1400)

    def test_repeated_line_and_zero(self):
        self.assertEqual(
            flat_shipping_cost(order(("mug", 1), ("lamp", 0), ("mug", 2)), FLAT), 1500)

    def test_bad_price(self):
        for price in (-1, 1.5, True, "5"):
            with self.subTest(price=price), self.assertRaises(ValueError):
                flat_shipping_cost(order(("mug", 1)), {"US": {"mug": price}})


class TieredTests(unittest.TestCase):
    def test_examples_3_to_5_and_edges(self):
        want = {0: 0, 1: 500, 3: 1500, 4: 1900, 6: 2700, 7: 3000, 8: 3300}
        for quantity, cost in want.items():
            with self.subTest(quantity=quantity):
                self.assertEqual(tiered_shipping_cost(order(("mug", quantity)), TIERED), cost)

    def test_example_6_split_lines(self):
        self.assertEqual(tiered_shipping_cost(order(("mug", 2), ("mug", 2)), TIERED), 1900)

    def test_huge_quantity(self):
        n = 10 ** 12
        self.assertEqual(tiered_shipping_cost(order(("mug", n)), TIERED),
                         2700 + (n - 6) * 300)

    def test_type_handling(self):
        explicit = {"US": {"mug": [tier(1, None, 5, "incremental")]}}
        self.assertEqual(tiered_shipping_cost(order(("mug", 2)), explicit), 10)
        with self.assertRaises(ValueError):
            tiered_shipping_cost(order(("lamp", 1)), MIXED)


class MixedTests(unittest.TestCase):
    def test_examples_7_to_10_and_edges(self):
        want = {0: 0, 1: 1000, 2: 1000, 3: 1900, 4: 2800, 5: 3700, 6: 5700, 50: 5700}
        for quantity, cost in want.items():
            with self.subTest(quantity=quantity):
                self.assertEqual(mixed_shipping_cost(order(("lamp", quantity)), MIXED), cost)

    def test_two_products(self):
        self.assertEqual(mixed_shipping_cost(order(("lamp", 4), ("mug", 4)), MIXED), 4700)

    def test_tier_order_does_not_matter_and_input_is_kept(self):
        rates = {"US": {"lamp": [LAMP[2], LAMP[0], LAMP[1]]}}
        before = copy.deepcopy(rates)
        self.assertEqual(mixed_shipping_cost(order(("lamp", 4)), rates), 2800)
        self.assertEqual(rates, before)

    def test_closed_last_tier(self):
        rates = {"US": {"mug": [tier(1, 1, 5), tier(2, 3, 4)]}}
        for price in (mixed_shipping_cost, tiered_shipping_cost,
                      volume_shipping_cost, lambda o, r: ShippingQuoter(r).quote(o)):
            self.assertEqual(price(order(("mug", 1)), rates), 5)
            price(order(("mug", 3)), rates)
            with self.assertRaises(ValueError):
                price(order(("mug", 4)), rates)


class ValidationTests(unittest.TestCase):
    def pricers(self):
        return [
            (flat_shipping_cost, FLAT),
            (tiered_shipping_cost, TIERED),
            (mixed_shipping_cost, MIXED),
            (volume_shipping_cost, MIXED),
            (lambda o, r: ShippingQuoter(r).quote(o), MIXED),
        ]

    def test_bad_orders(self):
        bad = [
            order(("mug", 1), country="FR"),
            order(country="FR"),
            order(("mug", 1), country="us"),
            order(("pen", 1)),
            order(("pen", 0)),
            order(("mug", -1)),
            order(("mug", 3), ("mug", -1)),
            order(("mug", 1.0)),
            order(("mug", True)),
        ]
        for price, rates in self.pricers():
            for item in bad:
                with self.subTest(item=item), self.assertRaises(ValueError):
                    price(item, rates)

    def test_bad_tiers(self):
        bad = [
            [],
            [tier(0, None, 5)],
            [tier(2, None, 5)],
            [tier(-1, None, 5)],
            [tier(1, 3, 5), tier(5, None, 5)],
            [tier(1, 3, 5), tier(3, None, 5)],
            [tier(1, None, 5), tier(4, None, 5)],
            [tier(1, None, 5), tier(1, None, 5)],
            [tier(1, 3, 5), tier(4, 3, 5)],
            [tier(1, None, -5)],
            [tier(1, None, 2.5)],
            [tier(1, True, 5)],
            [tier(1, None, 5, "bulk")],
        ]
        for price, _ in self.pricers()[1:]:
            for tiers in bad:
                with self.subTest(tiers=tiers), self.assertRaises(ValueError):
                    price(order(("mug", 1)), {"US": {"mug": tiers}})

    def test_only_used_rates_are_checked(self):
        rates = {"US": {"mug": MUG, "bad": []}}
        self.assertEqual(mixed_shipping_cost(order(("mug", 1)), rates), 500)
        with self.assertRaises(ValueError):
            ShippingQuoter(rates)


class VariantTests(unittest.TestCase):
    def test_volume(self):
        for quantity, cost in {0: 0, 3: 1500, 4: 1600, 6: 2400, 7: 2100}.items():
            with self.subTest(quantity=quantity):
                self.assertEqual(volume_shipping_cost(order(("mug", quantity)), MIXED), cost)
        for quantity, cost in {0: 0, 2: 1000, 3: 2700, 6: 2000, 50: 2000}.items():
            with self.subTest(quantity=quantity):
                self.assertEqual(volume_shipping_cost(order(("lamp", quantity)), MIXED), cost)

    def test_volume_adds_split_lines(self):
        self.assertEqual(volume_shipping_cost(order(("mug", 2), ("mug", 2)), MIXED), 1600)

    def test_quoter_keeps_its_own_rates(self):
        rates = copy.deepcopy(MIXED)
        quoter = ShippingQuoter(rates)
        rates["US"]["lamp"][1]["cost"] = 1
        rates["US"]["mug"].clear()
        self.assertEqual(quoter.quote(order(("lamp", 4), ("mug", 4))), 4700)
        self.assertEqual(quoter.quote(order()), 0)

    def test_quoter_many_tiers(self):
        tiers = [tier(i, i, 1) for i in range(1, 2001)] + [tier(2001, None, 0)]
        quoter = ShippingQuoter({"US": {"mug": tiers}})
        for quantity in range(0, 20000):
            self.assertEqual(quoter.quote(order(("mug", quantity))), min(quantity, 2000))

    def test_parse_rates(self):
        rates = parse_rates_csv(RATES_CSV)
        self.assertEqual(rates["US"]["lamp"], LAMP)
        self.assertEqual(rates["CA"]["mug"], [tier(1, None, 700, "incremental")])
        self.assertEqual([t["min"] for t in rates["US"]["mug"]], [1, 4, 7])
        self.assertEqual(parse_rates_csv("country,product,min,max,type,cost\r\n"), {})

    def test_quoted_product_name(self):
        text = 'country,product,min,max,type,cost\nUS,"mug, blue",1,,,5\n'
        self.assertEqual(list(parse_rates_csv(text)["US"]), ["mug, blue"])

    def test_bad_rates_csv(self):
        head = "country,product,min,max,type,cost\n"
        bad = ["", "a,b\n", head + "US,mug,1,,5\n", head + "US,mug,1,,,5,6\n",
               head + ",mug,1,,,5\n", head + "US,,1,,,5\n",
               head + "US,mug,1,,,-5\n", head + "US,mug,1,,,\n",
               head + "US,mug,1,,,\u0665\n", head + "US,mug,1,\u00b2,,5\n",
               head + "US,mug,1,,bulk,5\n", head + "US,mug,2,,,5\n"]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_rates_csv(text)

    def test_orders_csv(self):
        orders = ("order_id,country,product,quantity\n"
                  "o2,US,mug,2\no1,CA,mug,3\no2,US,lamp,4\no2,US,mug,2\n")
        got = quote_orders_csv(RATES_CSV, orders)
        self.assertEqual(list(got.items()), [("o2", 4700), ("o1", 2100)])

    def test_bad_orders_csv(self):
        head = "order_id,country,product,quantity\n"
        bad = ["order,country\n", head + "o1,US,mug,1\no1,CA,mug,1\n",
               head + ",US,mug,1\n", head + "o1,US,mug,-1\n",
               head + "o1,US,mug,\u0661\n", head + "o1,US,pen,1\n",
               head + "o1,FR,mug,1\n", head + "o1,US,mug\n"]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                quote_orders_csv(RATES_CSV, text)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(14)
        for _ in range(1500):
            products = ["a", "b", "c"]
            mixed = {p: random_tiers(rng, [None, "incremental", "fixed"]) for p in products}
            plain = {p: random_tiers(rng, [None, "incremental"]) for p in products}
            lines = [(rng.choice(products), rng.randint(0, 9))
                     for _ in range(rng.randint(0, 5))]
            totals = {}
            for p, q in lines:
                totals[p] = totals.get(p, 0) + q
            request = order(*lines)
            want = sum(brute_mixed(q, mixed[p]) for p, q in totals.items())
            self.assertEqual(mixed_shipping_cost(request, {"US": mixed}), want)
            self.assertEqual(ShippingQuoter({"US": mixed}).quote(request), want)
            self.assertEqual(
                tiered_shipping_cost(request, {"US": plain}),
                sum(brute_mixed(q, plain[p]) for p, q in totals.items()))
            self.assertEqual(
                volume_shipping_cost(request, {"US": mixed}),
                sum(brute_volume(q, mixed[p]) for p, q in totals.items()))


class AdversarialTests(unittest.TestCase):
    RATES = "country,product,min,max,type,cost\n"
    ORDERS = "order_id,country,product,quantity\n"

    def test_broken_quotes_and_empty_rows_are_errors(self):
        for row in ('US,"mug,1,,,500\nUS,lamp,1,,,5', 'US,"mu"g,1,,,5', ",,,,,", ","):
            with self.subTest(row=row), self.assertRaises(ValueError):
                parse_rates_csv(self.RATES + "US,mug,1,,,5\n" + row)
        for row in ('o1,US,mug,"2', ",,,", ","):
            with self.subTest(row=row), self.assertRaises(ValueError):
                quote_orders_csv(RATES_CSV, self.ORDERS + "o0,US,mug,1\n" + row)

    def test_oversized_cell_is_a_value_error(self):
        with self.assertRaises(ValueError):
            parse_rates_csv(self.RATES + "US," + "m" * 200_000 + ",1,,,5")

    def test_duplicate_tier_row(self):
        with self.assertRaises(ValueError):
            parse_rates_csv(self.RATES + "US,mug,1,3,,5\n" * 2)

    def test_one_unit_tiers_and_zero_cost(self):
        rates = {"US": {"mug": [tier(1, 1, 7, "fixed"), tier(2, 2, 0), tier(3, None, 5, "fixed")]}}
        quoter = ShippingQuoter(rates)
        for quantity, cost in {0: 0, 1: 7, 2: 7, 3: 12, 4: 12}.items():
            self.assertEqual(mixed_shipping_cost(order(("mug", quantity)), rates), cost)
            self.assertEqual(quoter.quote(order(("mug", quantity))), cost)

    def test_orders_with_only_a_header(self):
        self.assertEqual(quote_orders_csv(RATES_CSV, self.ORDERS), {})


if __name__ == "__main__":
    unittest.main()

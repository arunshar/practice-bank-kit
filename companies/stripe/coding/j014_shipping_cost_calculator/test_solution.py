"""Tests for j014. They import only from the module `solution`."""

import copy
import random
import unittest

from solution import (
    ShippingQuoter,
    calculate_shipping_cost,
    exclusive_shipping_cost,
    nested_shipping_cost,
    parse_shipping_cost_csv,
    quote_orders_csv,
    volume_shipping_cost,
)


def order(*lines, country="US"):
    return {"country": country,
            "items": [{"product": p, "quantity": q} for p, q in lines]}


def tier(low, high, cost, kind=None):
    made = {"minQuantity": low, "maxQuantity": high, "cost": cost}
    if kind is not None:
        made["type"] = kind
    return made


def rates(country="US", **products):
    """Each keyword is a product. A list gives tiers, and anything else gives a unit price."""
    return {country: [{"product": p, ("costs" if isinstance(r, list) else "cost"): r}
                      for p, r in products.items()]}


def quoted(request, table):
    return ShippingQuoter(table).quote(request)


ORDER_US = order(("mouse", 20), ("laptop", 5))
ORDER_CA = order(("mouse", 20), ("laptop", 5), country="CA")

STEP_1 = {**rates("US", mouse=550, laptop=1000), **rates("CA", mouse=750, laptop=1100)}
STEP_2 = {
    **rates("US", mouse=[tier(0, None, 550)], laptop=[tier(0, 2, 1000), tier(3, None, 900)]),
    **rates("CA", mouse=[tier(0, None, 750)], laptop=[tier(0, 2, 1100), tier(3, None, 1000)]),
}
STEP_3 = {
    **rates("US", mouse=[tier(0, None, 550, "incremental")],
            laptop=[tier(0, 2, 1000, "fixed"), tier(3, None, 900, "incremental")]),
    **rates("CA", mouse=[tier(0, None, 750, "incremental")],
            laptop=[tier(0, 2, 1100, "fixed"), tier(3, None, 1000, "incremental")]),
}

KEYBOARD = [tier(0, 2, 500), tier(3, 5, 400), tier(6, None, 300)]
MONITOR = [tier(0, 2, 1000, "fixed"), tier(3, 5, 900, "incremental"), tier(6, None, 2000, "fixed")]
SHOP = rates(keyboard=KEYBOARD, monitor=MONITOR)

RATES_CSV = """country,product,minQuantity,maxQuantity,type,cost
US,monitor,3,5,incremental,900
US,monitor,0,2,fixed,1000
US,monitor,6,,fixed,2000

US, keyboard ,0,2,,500
US,keyboard,3,5,,400
US,keyboard,6,,,300
CA,keyboard,0,,,700
"""


def brute_mixed(quantity, tiers):
    """Price unit by unit, and charge a fixed tier on its first unit only.

    `tiers` is sorted here. A unit belongs to the first tier that ends at or after it."""
    total, seen = 0, set()
    for unit in range(1, quantity + 1):
        for i, t in enumerate(tiers):
            if t["maxQuantity"] is None or unit <= t["maxQuantity"]:
                if t.get("type") != "fixed":
                    total += t["cost"]
                elif i not in seen:
                    seen.add(i)
                    total += t["cost"]
                break
    return total


def brute_volume(quantity, tiers):
    for t in tiers:
        if quantity and (t["maxQuantity"] is None or quantity <= t["maxQuantity"]):
            return t["cost"] if t.get("type") == "fixed" else t["cost"] * quantity
    return 0


def random_tiers(rng, kinds):
    """Sorted tiers. Each start repeats the end before it or comes one later."""
    tiers, end = [], 0
    for _ in range(rng.randint(0, 4)):
        high = end + rng.randint(1, 4)
        tiers.append(tier(end + rng.randint(0, 1), high, rng.randint(0, 9), rng.choice(kinds)))
        end = high
    tiers.append(tier(end + rng.randint(0, 1), None, rng.randint(0, 9), rng.choice(kinds)))
    return tiers


class SourceExampleTests(unittest.TestCase):
    def test_step_1(self):
        self.assertEqual(calculate_shipping_cost(ORDER_US, STEP_1), 16000)
        self.assertEqual(calculate_shipping_cost(ORDER_CA, STEP_1), 20500)

    def test_step_2(self):
        self.assertEqual(calculate_shipping_cost(ORDER_US, STEP_2), 15700)
        self.assertEqual(calculate_shipping_cost(ORDER_CA, STEP_2), 20200)

    def test_step_3(self):
        self.assertEqual(calculate_shipping_cost(ORDER_US, STEP_3), 14700)
        self.assertEqual(calculate_shipping_cost(ORDER_CA, STEP_3), 19100)


class TierTests(unittest.TestCase):
    def test_three_tiers(self):
        want = {0: 0, 1: 500, 2: 1000, 3: 1400, 5: 2200, 6: 2500, 10: 3700}
        for quantity, cost in want.items():
            with self.subTest(quantity=quantity):
                self.assertEqual(calculate_shipping_cost(order(("keyboard", quantity)), SHOP), cost)

    def test_three_mixed_tiers(self):
        want = {0: 0, 1: 1000, 2: 1000, 3: 1900, 4: 2800, 5: 3700, 6: 5700, 50: 5700}
        for quantity, cost in want.items():
            with self.subTest(quantity=quantity):
                self.assertEqual(calculate_shipping_cost(order(("monitor", quantity)), SHOP), cost)

    def test_types_that_alternate_on_one_unit_tiers(self):
        tiers = [tier(0, 1, 7, "fixed"), tier(2, 2, 3, "incremental"), tier(3, 3, 5, "fixed"),
                 tier(4, None, 1, "incremental")]
        for price in (calculate_shipping_cost, quoted):
            self.assertEqual([price(order(("x", q)), rates(x=tiers)) for q in range(7)],
                             [0, 7, 10, 15, 16, 17, 18])

    def test_touching_ends_price_the_same(self):
        touching = rates(keyboard=[tier(0, 2, 500), tier(2, 5, 400), tier(5, None, 300)])
        from_one = rates(keyboard=[tier(1, 2, 500), tier(3, 5, 400), tier(6, None, 300)])
        for quantity in range(12):
            request = order(("keyboard", quantity))
            want = calculate_shipping_cost(request, SHOP)
            self.assertEqual(calculate_shipping_cost(request, touching), want)
            self.assertEqual(calculate_shipping_cost(request, from_one), want)

    def test_unsorted_tiers_and_input_is_kept(self):
        table = rates(monitor=[MONITOR[2], MONITOR[0], MONITOR[1]])
        before = copy.deepcopy(table)
        self.assertEqual(calculate_shipping_cost(order(("monitor", 4)), table), 2800)
        self.assertEqual(table, before)

    def test_one_unit_tiers_in_any_order(self):
        tiers = [tier(1, 3, 2), tier(1, 1, 5), tier(3, None, 1)]
        for shuffled in (tiers, tiers[::-1]):
            got = [calculate_shipping_cost(order(("x", q)), rates(x=shuffled)) for q in range(6)]
            self.assertEqual(got, [0, 5, 7, 9, 10, 11])

    def test_split_lines_share_the_tiers(self):
        self.assertEqual(
            calculate_shipping_cost(order(("keyboard", 2), ("keyboard", 2)), SHOP), 1800)

    def test_mixed_entry_shapes_and_empty_order(self):
        table = rates(mouse=550, keyboard=KEYBOARD)
        self.assertEqual(calculate_shipping_cost(order(("mouse", 2), ("keyboard", 3)), table), 2500)
        self.assertEqual(calculate_shipping_cost(order(), table), 0)

    def test_huge_quantity(self):
        n = 10 ** 12
        self.assertEqual(calculate_shipping_cost(order(("keyboard", n)), SHOP), 2200 + (n - 5) * 300)

    def test_closed_last_tier(self):
        table = rates(mug=[tier(0, 1, 5), tier(2, 3, 4)])
        for price in (calculate_shipping_cost, volume_shipping_cost, quoted):
            self.assertEqual(price(order(("mug", 1)), table), 5)
            self.assertIsInstance(price(order(("mug", 3)), table), int)
            with self.assertRaises(ValueError):
                price(order(("mug", 4)), table)


class ValidationTests(unittest.TestCase):
    PRICERS = [calculate_shipping_cost, exclusive_shipping_cost, volume_shipping_cost, quoted]

    def test_bad_orders(self):
        table = rates(mug=500)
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
        for price in self.PRICERS:
            for item in bad:
                with self.subTest(item=item), self.assertRaises(ValueError):
                    price(item, table)

    def test_bad_tiers(self):
        bad = [
            [],
            [tier(2, None, 5)],
            [tier(-1, None, 5)],
            [tier(0, 0, 5), tier(1, None, 5)],
            [tier(0, 3, 5), tier(5, None, 5)],
            [tier(0, 3, 5), tier(2, None, 5)],
            [tier(0, 3, 5), tier(0, 3, 5)],
            [tier(0, None, 5), tier(4, None, 5)],
            [tier(0, None, 5), tier(0, None, 5)],
            [tier(0, 3, 5), tier(4, 3, 5)],
            [tier(0, None, -5)],
            [tier(0, None, 2.5)],
            [tier(0, True, 5)],
            [tier(0, None, 5, "bulk")],
        ]
        for price in self.PRICERS:
            for tiers in bad:
                with self.subTest(tiers=tiers), self.assertRaises(ValueError):
                    price(order(("mug", 1)), rates(mug=tiers))

    def test_bad_entries(self):
        both = {"US": [{"product": "mug", "cost": 5, "costs": [tier(0, None, 5)]}]}
        neither = {"US": [{"product": "mug"}]}
        twice = {"US": [{"product": "mug", "cost": 5}, {"product": "mug", "cost": 5}]}
        tables = [both, neither, twice] + [rates(mug=c) for c in (-1, 1.5, True, "5", None)]
        for price in self.PRICERS:
            for table in tables:
                with self.subTest(table=table), self.assertRaises(ValueError):
                    price(order(("mug", 1)), table)

    def test_only_used_tiers_are_checked(self):
        table = rates(mug=500, bad=[])
        self.assertEqual(calculate_shipping_cost(order(("mug", 1)), table), 500)
        with self.assertRaises(ValueError):
            ShippingQuoter(table)


class VariantTests(unittest.TestCase):
    def test_exclusive_ends(self):
        table = rates(laptop=[tier(0, 3, 1000), tier(3, None, 900)])
        want = {0: 0, 1: 1000, 2: 2000, 3: 2900, 5: 4700}
        for quantity, cost in want.items():
            with self.subTest(quantity=quantity):
                self.assertEqual(exclusive_shipping_cost(order(("laptop", quantity)), table), cost)
        # The inclusive reading gives three units to the first tier.
        self.assertEqual(calculate_shipping_cost(order(("laptop", 5)), table), 4800)

    def test_exclusive_rejects_inclusive_tiers(self):
        for tiers in ([tier(0, 2, 5), tier(3, None, 5)], [tier(0, 1, 5), tier(1, None, 5)],
                      [tier(0, 3, 5), tier(2, None, 5)]):
            with self.subTest(tiers=tiers), self.assertRaises(ValueError):
                exclusive_shipping_cost(order(("laptop", 1)), rates(laptop=tiers))

    def test_exclusive_one_unit_tiers(self):
        tiers = [tier(2, 3, 4), tier(0, 2, 9, "fixed"), tier(3, None, 1)]
        got = [exclusive_shipping_cost(order(("x", q)), rates(x=tiers)) for q in range(5)]
        self.assertEqual(got, [0, 9, 13, 14, 15])
        with self.assertRaises(ValueError):  # units count from 1, so [0, 1) holds no unit
            exclusive_shipping_cost(order(("x", 1)), rates(x=[tier(0, 1, 9), tier(1, None, 4)]))

    def test_exclusive_closed_end(self):
        table = rates(laptop=[tier(1, 4, 7)])
        self.assertEqual(exclusive_shipping_cost(order(("laptop", 3)), table), 21)
        with self.assertRaises(ValueError):
            exclusive_shipping_cost(order(("laptop", 4)), table)

    def test_volume(self):
        for quantity, cost in {0: 0, 2: 1000, 3: 1200, 5: 2000, 6: 1800}.items():
            with self.subTest(quantity=quantity):
                self.assertEqual(volume_shipping_cost(order(("keyboard", quantity)), SHOP), cost)
        for quantity, cost in {0: 0, 2: 1000, 3: 2700, 6: 2000, 50: 2000}.items():
            with self.subTest(quantity=quantity):
                self.assertEqual(volume_shipping_cost(order(("monitor", quantity)), SHOP), cost)
        self.assertEqual(volume_shipping_cost(order(("keyboard", 2), ("keyboard", 2)), SHOP), 1600)

    def test_quoter_keeps_its_own_rates(self):
        table = copy.deepcopy(SHOP)
        quoter = ShippingQuoter(table)
        table["US"][1]["costs"][1]["cost"] = 1
        table["US"][0]["costs"].clear()
        self.assertEqual(quoter.quote(order(("monitor", 4), ("keyboard", 4))), 4600)
        self.assertEqual(quoter.quote(order()), 0)

    def test_quoter_many_tiers(self):
        tiers = [tier(i, i, 1) for i in range(1, 2001)] + [tier(2001, None, 0)]
        quoter = ShippingQuoter(rates(mug=tiers))
        for quantity in range(0, 20000):
            self.assertEqual(quoter.quote(order(("mug", quantity))), min(quantity, 2000))

    def test_nested_rates(self):
        table = {"US": {"mouse": 550,
                        "laptop": [{"min": 1, "max": 2, "cost": 1000, "type": "fixed"},
                                   {"min": 3, "max": None, "cost": 900}]}}
        self.assertEqual(nested_shipping_cost(ORDER_US, table), 14700)
        for bad in (order(("pen", 1)), ORDER_CA, order(("mouse", -1))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                nested_shipping_cost(bad, table)


class CsvTests(unittest.TestCase):
    RATES = "country,product,minQuantity,maxQuantity,type,cost\n"
    ORDERS = "order_id,country,product,quantity\n"

    def test_parse_rates(self):
        table = parse_shipping_cost_csv(RATES_CSV)
        self.assertEqual([e["product"] for e in table["US"]], ["monitor", "keyboard"])
        self.assertEqual(table["US"][0]["costs"], MONITOR)
        self.assertEqual(table["CA"], [{"product": "keyboard",
                                        "costs": [tier(0, None, 700, "incremental")]}])
        self.assertEqual(parse_shipping_cost_csv(self.RATES.replace("\n", "\r\n")), {})

    def test_parsed_rates_price_an_order(self):
        text = self.RATES + "US,mouse,0,,,550\nUS,laptop,0,2,fixed,1000\nUS,laptop,3,,,900\n"
        orders = self.ORDERS + "o1,US,mouse,20\no1,US,laptop,5\n"
        self.assertEqual(quote_orders_csv(text, orders), {"o1": 14700})

    def test_tied_starts_come_back_sorted(self):
        text = self.RATES + "US,x,1,3,,2\nUS,x,1,1,,5\nUS,x,3,,,1\n"
        ends = [t["maxQuantity"] for t in parse_shipping_cost_csv(text)["US"][0]["costs"]]
        self.assertEqual(ends, [1, 3, None])

    def test_quoted_product_name(self):
        text = self.RATES + 'US,"mug, blue",0,,,5\n'
        self.assertEqual(parse_shipping_cost_csv(text)["US"][0]["product"], "mug, blue")

    def test_bad_rates_csv(self):
        head = self.RATES
        bad = ["", "a,b\n", head + "US,mug,0,,5\n", head + "US,mug,0,,,5,6\n",
               head + ",mug,0,,,5\n", head + "US,,0,,,5\n",
               head + "US,mug,0,,,-5\n", head + "US,mug,0,,,\n",
               head + "US,mug,0,,,\u0665\n", head + "US,mug,0,\u00b2,,5\n",
               head + "US,mug,0,,bulk,5\n", head + "US,mug,2,,,5\n",
               head + "US,mug,0,3,,5\n" * 2]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_shipping_cost_csv(text)

    def test_orders_csv(self):
        orders = (self.ORDERS + "o2,US,keyboard,2\no1,CA,keyboard,3\n"
                  "o2,US,monitor,4\no2,US,keyboard,2\n")
        got = quote_orders_csv(RATES_CSV, orders)
        self.assertEqual(list(got.items()), [("o2", 4600), ("o1", 2100)])
        self.assertEqual(quote_orders_csv(RATES_CSV, self.ORDERS), {})

    def test_bad_orders_csv(self):
        head = self.ORDERS
        bad = ["order,country\n", head + "o1,US,keyboard,1\no1,CA,keyboard,1\n",
               head + ",US,keyboard,1\n", head + "o1,US,keyboard,-1\n",
               head + "o1,US,keyboard,\u0661\n", head + "o1,US,pen,1\n",
               head + "o1,FR,keyboard,1\n", head + "o1,US,keyboard\n"]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                quote_orders_csv(RATES_CSV, text)

    def test_broken_quotes_and_empty_rows_are_errors(self):
        for row in ('US,"mug,0,,,500\nUS,lamp,0,,,5', 'US,"mu"g,0,,,5', ",,,,,", ","):
            with self.subTest(row=row), self.assertRaises(ValueError):
                parse_shipping_cost_csv(self.RATES + "US,mug,0,,,5\n" + row)
        for row in ('o1,US,mug,"2', ",,,", ","):
            with self.subTest(row=row), self.assertRaises(ValueError):
                quote_orders_csv(RATES_CSV, self.ORDERS + "o0,US,keyboard,1\n" + row)

    def test_cell_limit(self):
        fits = self.RATES + "US," + "m" * 131_072 + ",0,,,5"
        self.assertEqual(len(parse_shipping_cost_csv(fits)["US"][0]["product"]), 131_072)
        with self.assertRaises(ValueError):
            parse_shipping_cost_csv(self.RATES + "US," + "m" * 131_073 + ",0,,,5")


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(14)
        names = ["a", "b", "c"]
        for _ in range(1500):
            tiers = {p: random_tiers(rng, [None, "incremental", "fixed"]) for p in names}
            shuffled = {p: rng.sample(t, len(t)) for p, t in tiers.items()}
            table = rates(**shuffled)
            lines = [(rng.choice(names), rng.randint(0, 9)) for _ in range(rng.randint(0, 5))]
            totals = {}
            for p, q in lines:
                totals[p] = totals.get(p, 0) + q
            request = order(*lines)
            want = sum(brute_mixed(q, tiers[p]) for p, q in totals.items())
            self.assertEqual(calculate_shipping_cost(request, table), want)
            self.assertEqual(ShippingQuoter(table).quote(request), want)
            self.assertEqual(volume_shipping_cost(request, table),
                             sum(brute_volume(q, tiers[p]) for p, q in totals.items()))
            # The same tiers written with exclusive ends must price the same.
            shifted = {}
            for p, ts in tiers.items():
                end, out = 1, []
                for i, t in enumerate(ts):
                    high = None if t["maxQuantity"] is None else t["maxQuantity"] + 1
                    out.append({**t, "minQuantity": 0 if i == 0 else end, "maxQuantity": high})
                    end = high
                shifted[p] = out
            self.assertEqual(exclusive_shipping_cost(request, rates(**shifted)), want)


if __name__ == "__main__":
    unittest.main()

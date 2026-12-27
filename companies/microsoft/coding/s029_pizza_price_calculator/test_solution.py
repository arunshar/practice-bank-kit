"""Tests for s029. Run: practicebank test s029 --target solution"""

import json
import random
import unittest
from decimal import ROUND_HALF_UP, Decimal

from solution import (
    Pizza,
    PriceBook,
    QuoteLine,
    calculate_pizza_price,
    format_cents,
    load_price_book,
    quote_order,
)


def book(tax=0):
    return PriceBook(
        version="v1",
        sizes={"small": 500, "medium": 1000, "large": 1500},
        toppings={"ham": 200, "olive": 150, "basil": 0},
        crusts={"regular": 0, "premium": 500},
        tax_basis_points=tax,
    )


def document(**changes):
    data = {
        "version": "v1",
        "sizes": {"small": 500, "medium": 1000, "large": 1500},
        "toppings": {"ham": 200, "olive": 150, "basil": 0},
        "crusts": {"regular": 0, "premium": 500},
        "tax_basis_points": 825,
    }
    data.update(changes)
    return json.dumps(data)


class CalculatePizzaPriceTest(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(calculate_pizza_price("medium", ["ham", "olive"], True), 19.0)
        self.assertEqual(calculate_pizza_price("small", ["ham"], False), 7.0)
        self.assertEqual(calculate_pizza_price("large", ["a", "b", "c", "d"], True), 28.0)

    def test_no_toppings(self):
        self.assertEqual(calculate_pizza_price("small", [], False), 5.0)
        self.assertEqual(calculate_pizza_price("medium", [], False), 10.0)
        self.assertEqual(calculate_pizza_price("large", [], True), 20.0)

    def test_result_is_a_float(self):
        self.assertIsInstance(calculate_pizza_price("small", [], False), float)

    def test_invalid_size_returns_none(self):
        for size in ("", "Medium", " small", "xl", None, 5, ["small"]):
            with self.subTest(size=size):
                self.assertIsNone(calculate_pizza_price(size, ["ham"], True))

    def test_invalid_size_wins_over_other_bad_input(self):
        self.assertIsNone(calculate_pizza_price("xl", "ham", "no"))

    def test_repeated_topping_is_charged_each_time(self):
        self.assertEqual(calculate_pizza_price("small", ["ham", "ham"], False), 9.0)

    def test_toppings_must_be_a_list(self):
        for toppings in ("ham", None, 3):
            with self.subTest(toppings=toppings), self.assertRaises(ValueError):
                calculate_pizza_price("small", toppings, False)

    def test_premium_crust_must_be_a_bool(self):
        for crust in ("no", None, 1):
            with self.subTest(crust=crust), self.assertRaises(ValueError):
                calculate_pizza_price("small", [], crust)

    def test_input_list_is_not_changed(self):
        toppings = ["ham", "olive"]
        calculate_pizza_price("small", toppings, True)
        self.assertEqual(toppings, ["ham", "olive"])

    def test_random_against_adding_one_charge_at_a_time(self):
        rng = random.Random(29)
        for _ in range(2000):
            size = rng.choice(["small", "medium", "large", "huge"])
            toppings = [rng.choice(["ham", "olive"]) for _ in range(rng.randrange(12))]
            premium = rng.random() < 0.5
            if size == "huge":
                expected = None
            else:
                charges = [{"small": 5, "medium": 10, "large": 15}[size]]
                for _topping in toppings:
                    charges.append(2)
                if premium:
                    charges.append(5)
                expected = 0
                for charge in charges:
                    expected += charge
            self.assertEqual(calculate_pizza_price(size, toppings, premium), expected)


class QuoteOrderTest(unittest.TestCase):
    def test_itemized_example(self):
        quote = quote_order([Pizza("medium", ("ham", "olive"), "premium")], book(825))
        self.assertEqual(quote.price_version, "v1")
        self.assertEqual(
            quote.lines,
            (
                QuoteLine("size", "medium", 1000),
                QuoteLine("topping", "ham", 200),
                QuoteLine("topping", "olive", 150),
                QuoteLine("crust", "premium", 500),
            ),
        )
        # 1850 * 0.0825 = 152.625, which rounds to 153.
        self.assertEqual((quote.subtotal_cents, quote.tax_cents, quote.total_cents), (1850, 153, 2003))

    def test_half_a_cent_rounds_up(self):
        # 500 cents at 0.10, 0.09 and 0.30 percent give 0.5, 0.45 and 1.5 cents.
        for points, tax in ((10, 1), (9, 0), (30, 2)):
            with self.subTest(points=points):
                self.assertEqual(quote_order([Pizza("small", (), "regular")], book(points)).tax_cents, tax)

    def test_tax_is_rounded_once_per_order(self):
        # Each pizza alone would give 0.5 cents of tax, which rounds up to 1.
        pizzas = [Pizza("small", (), "regular")] * 2
        self.assertEqual(quote_order(pizzas, book(10)).tax_cents, 1)

    def test_free_items_keep_their_lines(self):
        quote = quote_order([Pizza("small", ("basil",), "regular")], book())
        self.assertEqual([line.name for line in quote.lines], ["small", "basil", "regular"])
        self.assertEqual(quote.total_cents, 500)

    def test_invalid_orders(self):
        bad_orders = {
            "empty": [],
            "size": [Pizza("xl", (), "regular")],
            "topping": [Pizza("small", ("ham", "gravel"), "regular")],
            "crust": [Pizza("small", (), "stuffed")],
            "string toppings": [Pizza("small", "ham", "regular")],
            "empty string toppings": [Pizza("small", "", "regular")],
            "unhashable size": [Pizza(["small"], (), "regular")],
            "second pizza": [Pizza("small", (), "regular"), Pizza("Small", (), "regular")],
        }
        for label, pizzas in bad_orders.items():
            with self.subTest(label), self.assertRaises(ValueError):
                quote_order(pizzas, book())

    def test_random_against_decimal(self):
        rng = random.Random(290)
        for _ in range(1000):
            prices = book(rng.randrange(0, 2500))
            pizzas = [
                Pizza(
                    rng.choice(["small", "medium", "large"]),
                    tuple(rng.choice(["ham", "olive", "basil"]) for _ in range(rng.randrange(5))),
                    rng.choice(["regular", "premium"]),
                )
                for _ in range(rng.randrange(1, 5))
            ]
            dollars = Decimal(0)
            for pizza in pizzas:
                dollars += {"small": Decimal(5), "medium": Decimal(10), "large": Decimal(15)}[pizza.size]
                for topping in pizza.toppings:
                    dollars += {"ham": Decimal("2"), "olive": Decimal("1.5"), "basil": Decimal(0)}[topping]
                dollars += Decimal(5) if pizza.crust == "premium" else Decimal(0)
            rate = Decimal(prices.tax_basis_points) / Decimal(10000)
            tax = (dollars * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            quote = quote_order(pizzas, prices)
            self.assertEqual(Decimal(quote.subtotal_cents) / 100, dollars)
            self.assertEqual(Decimal(quote.tax_cents) / 100, tax)
            self.assertEqual(Decimal(quote.total_cents) / 100, dollars + tax)


class LoadPriceBookTest(unittest.TestCase):
    def test_valid_document(self):
        self.assertEqual(load_price_book(document()), book(825))

    def test_toppings_may_be_empty_and_prices_may_be_zero(self):
        loaded = load_price_book(document(toppings={}, sizes={"slice": 0}))
        self.assertEqual((dict(loaded.toppings), dict(loaded.sizes)), ({}, {"slice": 0}))

    def test_new_price_needs_no_code_change(self):
        loaded = load_price_book(document(version="v2", sizes={"party": 2999}, tax_basis_points=0))
        quote = quote_order([Pizza("party", (), "regular")], loaded)
        self.assertEqual((quote.price_version, quote.total_cents), ("v2", 2999))

    def test_invalid_documents(self):
        bad = {
            "not json": "{",
            "not an object": "[]",
            "missing key": '{"version": "v1"}',
            "extra key": document(discount=5),
            "empty version": document(version=""),
            "number version": document(version=1),
            "no sizes": document(sizes={}),
            "no crusts": document(crusts={}),
            "sizes list": document(sizes=["small"]),
            "negative price": document(toppings={"ham": -1}),
            "fractional price": document(toppings={"ham": 2.5}),
            "string price": document(toppings={"ham": "200"}),
            "true price": document(toppings={"ham": True}),
            "negative tax": document(tax_basis_points=-1),
            "fractional tax": document(tax_basis_points=8.25),
            "repeated name": document().replace('"ham": 200', '"ham": 200, "ham": 20'),
        }
        for label, text in bad.items():
            with self.subTest(label), self.assertRaises(ValueError):
                load_price_book(text)

    def test_deeply_nested_document(self):
        with self.assertRaises(ValueError):
            load_price_book("[" * 200_000)

    def test_not_a_number_and_huge_prices(self):
        for value in ("NaN", "Infinity", "1e3"):
            text = document().replace('"ham": 200', f'"ham": {value}')
            with self.subTest(value=value), self.assertRaises(ValueError):
                load_price_book(text)
        # A float would lose the last digit of this price.
        loaded = load_price_book(document(sizes={"gold": 10**17 + 1}, tax_basis_points=0))
        quote = quote_order([Pizza("gold", (), "regular")], loaded)
        self.assertEqual(quote.total_cents, 10**17 + 1)


class FormatCentsTest(unittest.TestCase):
    def test_values(self):
        for cents, text in ((0, "$0.00"), (5, "$0.05"), (99, "$0.99"), (100, "$1.00"), (2003, "$20.03")):
            with self.subTest(cents=cents):
                self.assertEqual(format_cents(cents), text)

    def test_invalid(self):
        for cents in (-1, 19.0, True):
            with self.subTest(cents=cents), self.assertRaises(ValueError):
                format_cents(cents)


if __name__ == "__main__":
    unittest.main()

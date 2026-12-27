import random
import unittest
from fractions import Fraction

from solution import (
    BuyXGetY,
    Cart,
    Catalog,
    ItemRule,
    OrderRule,
    PackMix,
    PackPrice,
    Product,
    SpendAndSave,
    UndoableCart,
    VolumePercent,
    best_pack_total,
)


def make_catalog():
    return Catalog(
        [
            Product("APPLE", "Apple", 50),
            Product("BREAD", "Bread", 300),
            Product("SOAP", "Soap", 250),
            Product("RICE", "Rice", 1000),
        ]
    )


def make_cart(cls=Cart):
    return cls(
        make_catalog(),
        [PackPrice("APPLE", 3, 120), BuyXGetY("SOAP", 2, 1), VolumePercent("RICE", 5, 10)],
        [SpendAndSave(5000, 5)],
    )


def one_product_total(price, rules, quantity):
    cart = Cart(Catalog([Product("X", "x", price)]), rules)
    cart.add("X", quantity)
    return cart.total()


class Examples(unittest.TestCase):
    def test_example_1_item_promotions(self):
        cart = make_cart()
        cart.add("APPLE", 4)
        cart.add("SOAP", 3)
        cart.add("BREAD")
        receipt = cart.receipt()
        self.assertEqual(
            [(x.sku, x.quantity, x.regular_total, x.total) for x in receipt.lines],
            [("APPLE", 4, 200, 170), ("SOAP", 3, 750, 500), ("BREAD", 1, 300, 300)],
        )
        self.assertEqual([bool(x.rule) for x in receipt.lines], [True, True, False])
        self.assertEqual((receipt.subtotal, receipt.order_discount), (970, 0))
        self.assertEqual(receipt.order_rule, "")
        self.assertEqual(cart.total(), 970)

    def test_examples_2_and_3_threshold(self):
        cart = make_cart()
        cart.add("RICE", 5)
        cart.add("SOAP", 2)
        receipt = cart.receipt()
        self.assertEqual(
            (receipt.subtotal, receipt.order_discount, receipt.total), (5000, 250, 4750)
        )
        cart.remove("SOAP")
        receipt = cart.receipt()
        self.assertEqual(
            (receipt.subtotal, receipt.order_discount, receipt.total), (4750, 0, 4750)
        )

    def test_example_4_best_rule_wins(self):
        rules = [PackPrice("X", 3, 120), VolumePercent("X", 6, 25)]
        self.assertEqual(one_product_total(50, rules, 5), 220)
        self.assertEqual(one_product_total(50, rules, 6), 225)


class CartBehaviour(unittest.TestCase):
    def test_empty_cart(self):
        receipt = make_cart().receipt()
        self.assertEqual((receipt.lines, receipt.subtotal, receipt.total), ((), 0, 0))

    def test_quantities(self):
        cart = make_cart()
        cart.add("BREAD")
        cart.add("BREAD", 2)
        self.assertEqual(cart.quantity_of("BREAD"), 3)
        cart.remove("BREAD")
        self.assertEqual(cart.quantity_of("BREAD"), 2)
        cart.set_quantity("BREAD", 7)
        self.assertEqual(cart.quantity_of("BREAD"), 7)
        cart.remove("BREAD", 7)
        self.assertEqual(cart.quantity_of("BREAD"), 0)
        self.assertEqual(cart.receipt().lines, ())
        cart.add("SOAP")
        cart.set_quantity("SOAP", 0)
        self.assertEqual(cart.receipt().lines, ())
        cart.add("SOAP")
        cart.add("RICE")
        cart.clear()
        self.assertEqual(cart.receipt().lines, ())

    def test_line_order(self):
        cart = make_cart()
        for sku in ("SOAP", "APPLE", "BREAD", "SOAP"):
            cart.add(sku)
        self.assertEqual([x.sku for x in cart.receipt().lines], ["SOAP", "APPLE", "BREAD"])
        cart.set_quantity("SOAP", 0)
        cart.add("SOAP")
        self.assertEqual([x.sku for x in cart.receipt().lines], ["APPLE", "BREAD", "SOAP"])

    def test_price_change_reaches_cart_but_not_old_receipt(self):
        catalog = make_catalog()
        cart = Cart(catalog)
        cart.add("BREAD", 2)
        old = cart.receipt()
        catalog.set_price("BREAD", 310)
        self.assertEqual((old.total, cart.total()), (600, 620))

    def test_two_carts_are_independent(self):
        catalog = make_catalog()
        first, second = Cart(catalog), Cart(catalog)
        first.add("BREAD")
        self.assertEqual((first.total(), second.total()), (300, 0))

    def test_errors_leave_cart_unchanged(self):
        cart = make_cart()
        cart.add("BREAD", 2)
        before = cart.receipt()
        bad_calls = [
            lambda: cart.add("NOPE"),
            lambda: cart.add(""),
            lambda: cart.add(None),
            lambda: cart.quantity_of("NOPE"),
            lambda: cart.remove("NOPE"),
            lambda: cart.set_quantity("NOPE", 0),
            lambda: cart.add("BREAD", 0),
            lambda: cart.add("BREAD", -1),
            lambda: cart.add("BREAD", True),
            lambda: cart.add("BREAD", 1.0),
            lambda: cart.remove("BREAD", 0),
            lambda: cart.remove("BREAD", -1),
            lambda: cart.remove("BREAD", 3),
            lambda: cart.remove("SOAP"),
            lambda: cart.set_quantity("BREAD", -1),
        ]
        for number, call in enumerate(bad_calls):
            with self.subTest(number), self.assertRaises(ValueError):
                call()
        self.assertEqual(cart.receipt(), before)

    def test_bad_setup(self):
        bad_calls = [
            lambda: Product("", "x", 1),
            lambda: Product("X", "x", -1),
            lambda: Product("X", "x", 1.5),
            lambda: Catalog([Product("X", "x", 1), Product("X", "y", 2)]),
            lambda: make_catalog().get("NOPE"),
            lambda: make_catalog().set_price("NOPE", 1),
            lambda: make_catalog().set_price("SOAP", -1),
            lambda: Cart(make_catalog(), [PackPrice("NOPE", 2, 1)]),
            lambda: PackPrice("X", 1, 1),
            lambda: PackPrice("X", 2, -1),
            lambda: BuyXGetY("X", 0, 1),
            lambda: BuyXGetY("X", 1, 0),
            lambda: VolumePercent("X", 0, 10),
            lambda: VolumePercent("X", 1, 0),
            lambda: VolumePercent("X", 1, 101),
            lambda: SpendAndSave(-1, 10),
            lambda: SpendAndSave(1, 0),
            lambda: SpendAndSave(1, 101),
            lambda: PackMix("X", [(1, 5)]),
            lambda: PackMix("X", [(2, -5)]),
        ]
        for number, call in enumerate(bad_calls):
            with self.subTest(number), self.assertRaises(ValueError):
                call()


class Rules(unittest.TestCase):
    def test_pack_boundaries(self):
        rule = PackPrice("X", 3, 120)
        self.assertEqual(
            [rule.line_total(50, q) for q in range(1, 8)], [50, 100, 120, 170, 220, 240, 290]
        )

    def test_buy_x_get_y_boundaries(self):
        rule = BuyXGetY("X", 2, 2)
        self.assertEqual(
            [rule.line_total(10, q) for q in range(1, 10)],
            [10, 20, 20, 20, 30, 40, 40, 40, 50],
        )

    def test_volume_boundary(self):
        rule = VolumePercent("X", 3, 50)
        self.assertEqual([rule.line_total(10, q) for q in (2, 3, 4)], [20, 15, 20])
        self.assertEqual(VolumePercent("X", 1, 100).line_total(10, 4), 0)

    def test_half_cent_rounds_discount_up(self):
        # One percent of 50 is exactly half a cent, and of 49 it is less.
        self.assertEqual(VolumePercent("X", 1, 1).line_total(50, 1), 49)
        self.assertEqual(VolumePercent("X", 1, 1).line_total(49, 1), 49)
        self.assertEqual(SpendAndSave(0, 1).discount(150), 2)
        self.assertEqual(SpendAndSave(0, 1).discount(149), 1)

    def test_rounding_is_on_the_line(self):
        # Rounding each unit would give 3 * 49 = 147.
        self.assertEqual(VolumePercent("X", 1, 1).line_total(50, 3), 148)

    def test_rule_never_raises_the_price(self):
        self.assertEqual(one_product_total(50, [PackPrice("X", 3, 999)], 3), 150)

    def test_ties(self):
        catalog = Catalog([Product("X", "x", 50)])
        same = Cart(catalog, [PackPrice("X", 2, 100)])
        same.add("X", 2)
        self.assertEqual(same.receipt().lines[0].rule, "")
        first = PackPrice("X", 2, 50)
        second = BuyXGetY("X", 1, 1)
        for rules in ([first, second], [second, first]):
            cart = Cart(catalog, rules)
            cart.add("X", 2)
            self.assertEqual(cart.receipt().lines[0].rule, rules[0].label)

    def test_only_largest_order_discount(self):
        low, high = SpendAndSave(100, 5), SpendAndSave(200, 10)
        catalog = Catalog([Product("X", "x", 100)])
        for rules in ([low, high], [high, low]):
            cart = Cart(catalog, [], rules)
            cart.add("X")
            self.assertEqual((cart.total(), cart.receipt().order_rule), (95, low.label))
            cart.add("X")
            self.assertEqual((cart.total(), cart.receipt().order_rule), (180, high.label))

    def test_cheaper_line_can_miss_the_order_promotion(self):
        # The regular price would reach 1000 and then cost 500.
        catalog = Catalog([Product("X", "x", 500)])
        cart = Cart(catalog, [PackPrice("X", 2, 900)], [SpendAndSave(1000, 50)])
        cart.add("X", 2)
        self.assertEqual(cart.total(), 900)

    def test_new_kinds_of_rule_need_no_cart_change(self):
        class SecondHalfPrice(ItemRule):
            def line_total(self, unit_price, quantity):
                return unit_price * quantity - (quantity // 2) * (unit_price // 2)

        class FlatOff(OrderRule):
            def discount(self, subtotal):
                return min(subtotal, 100)

        cart = Cart(
            make_catalog(), [SecondHalfPrice("BREAD", "second half price")], [FlatOff("flat")]
        )
        cart.add("BREAD", 3)
        receipt = cart.receipt()
        self.assertEqual((receipt.subtotal, receipt.total), (750, 650))
        self.assertEqual(receipt.lines[0].rule, "second half price")

    def test_broken_custom_rules_are_reported(self):
        class Negative(ItemRule):
            def line_total(self, unit_price, quantity):
                return -1

        class TooMuch(OrderRule):
            def discount(self, subtotal):
                return subtotal + 1

        for item, order in (([Negative("SOAP", "n")], []), ([], [TooMuch("t")])):
            cart = Cart(make_catalog(), item, order)
            cart.add("SOAP")
            with self.assertRaises(ValueError):
                cart.receipt()


class PackMixVariant(unittest.TestCase):
    PACKS = [(3, 450), (4, 620)]

    def test_examples(self):
        costs = [best_pack_total(200, self.PACKS, q) for q in (0, 1, 2, 3, 4, 6, 7, 8)]
        self.assertEqual(costs, [0, 200, 400, 450, 620, 900, 1070, 1240])

    def test_no_extra_units(self):
        self.assertEqual(best_pack_total(200, [(3, 100)], 2), 400)

    def test_as_a_rule(self):
        self.assertEqual(one_product_total(200, [PackMix("X", self.PACKS)], 8), 1240)

    def test_large_quantity(self):
        self.assertEqual(best_pack_total(2, [(10, 15)], 10000), 15000)

    def test_bad_input(self):
        for args in ((-1, [], 1), (1, [], -1), (1, [(1, 1)], 1), (1, [(2, -1)], 1)):
            with self.subTest(args), self.assertRaises(ValueError):
                best_pack_total(*args)

    def test_random_against_enumeration(self):
        def brute(price, packs, quantity):
            if not packs:
                return price * quantity
            size, cost = packs[0]
            return min(
                k * cost + brute(price, packs[1:], quantity - k * size)
                for k in range(quantity // size + 1)
            )

        rng = random.Random(38)
        for _ in range(500):
            price = rng.randint(0, 20)
            packs = [
                (rng.randint(2, 6), rng.randint(0, 80)) for _ in range(rng.randint(0, 3))
            ]
            quantity = rng.randint(0, 20)
            self.assertEqual(
                best_pack_total(price, packs, quantity), brute(price, packs, quantity)
            )


class UndoVariant(unittest.TestCase):
    def test_undo_each_kind(self):
        cart = make_cart(UndoableCart)
        cart.add("BREAD", 2)
        cart.add("SOAP")
        cart.remove("BREAD")
        cart.set_quantity("SOAP", 4)
        cart.clear()
        seen = []
        while cart.undo():
            seen.append((cart.quantity_of("BREAD"), cart.quantity_of("SOAP")))
        self.assertEqual(seen, [(1, 4), (1, 1), (2, 1), (2, 0), (0, 0)])
        self.assertFalse(cart.undo())

    def test_no_step_for_failures_and_no_ops(self):
        cart = make_cart(UndoableCart)
        cart.clear()
        self.assertFalse(cart.undo())
        cart.add("BREAD")
        cart.set_quantity("BREAD", 1)
        with self.assertRaises(ValueError):
            cart.remove("BREAD", 2)
        self.assertTrue(cart.undo())
        self.assertEqual(cart.quantity_of("BREAD"), 0)
        self.assertFalse(cart.undo())

    def test_restored_line_goes_to_the_end(self):
        cart = make_cart(UndoableCart)
        cart.add("BREAD")
        cart.add("SOAP")
        cart.remove("BREAD")
        cart.undo()
        self.assertEqual([x.sku for x in cart.receipt().lines], ["SOAP", "BREAD"])

    def test_undo_keeps_new_price(self):
        catalog = make_catalog()
        cart = UndoableCart(catalog)
        cart.add("BREAD")
        cart.add("BREAD")
        catalog.set_price("BREAD", 400)
        cart.undo()
        self.assertEqual(cart.total(), 400)


class RandomSessions(unittest.TestCase):
    """Compare whole sessions with a slow model that keeps one list entry per unit."""

    @staticmethod
    def slow_percent(amount, percent):
        exact = Fraction(amount * percent, 100)
        whole = exact.numerator // exact.denominator
        return whole + (1 if exact - whole >= Fraction(1, 2) else 0)

    def slow_line(self, price, spec, quantity):
        kind, a, b = spec
        if kind == "pack":
            cost, left = 0, quantity
            while left >= a:
                cost, left = cost + b, left - a
            return cost + sum(price for _ in range(left))
        if kind == "free":
            cost, paid, given = 0, 0, 0
            for _ in range(quantity):
                if paid < a:
                    cost, paid = cost + price, paid + 1
                else:
                    given += 1
                    if given == b:
                        paid = given = 0
            return cost
        regular = sum(price for _ in range(quantity))
        return regular - self.slow_percent(regular, b) if quantity >= a else regular

    def test_random_sessions(self):
        rng = random.Random(2026)
        makers = {"pack": PackPrice, "free": BuyXGetY, "volume": VolumePercent}
        skus = ["A", "B", "C", "D"]
        for _ in range(250):
            prices = {s: rng.randint(0, 120) for s in skus}
            specs = []
            for _ in range(rng.randint(0, 6)):
                kind = rng.choice(list(makers))
                second = {
                    "pack": rng.randint(0, 300),
                    "free": rng.randint(1, 3),
                    "volume": rng.randint(1, 100),
                }[kind]
                specs.append((rng.choice(skus), (kind, rng.randint(2, 5), second)))
            orders = [
                (rng.randint(0, 1500), rng.randint(1, 100)) for _ in range(rng.randint(0, 3))
            ]
            catalog = Catalog([Product(s, s, prices[s]) for s in skus])
            cart = UndoableCart(
                catalog,
                [makers[kind](s, a, b) for s, (kind, a, b) in specs],
                [SpendAndSave(t, p) for t, p in orders],
            )
            units, snapshots = [], []
            for _ in range(25):
                sku, n = rng.choice(skus), rng.randint(1, 6)
                old = list(units)
                action = rng.choice(["add", "add", "remove", "set", "clear", "undo", "price"])
                if action == "add":
                    cart.add(sku, n)
                    units += [sku] * n
                elif action == "remove":
                    if units.count(sku) < n:
                        with self.assertRaises(ValueError):
                            cart.remove(sku, n)
                    else:
                        cart.remove(sku, n)
                        for _ in range(n):
                            units.remove(sku)
                elif action == "set":
                    cart.set_quantity(sku, n - 1)
                    units = [u for u in units if u != sku] + [sku] * (n - 1)
                elif action == "clear":
                    cart.clear()
                    units = []
                elif action == "undo":
                    self.assertEqual(cart.undo(), bool(snapshots))
                    if snapshots:
                        units = snapshots.pop()
                else:
                    prices[sku] = rng.randint(0, 120)
                    catalog.set_price(sku, prices[sku])
                if action != "undo" and sorted(units) != sorted(old):
                    snapshots.append(old)

                subtotal = 0
                for s in skus:
                    count = units.count(s)
                    self.assertEqual(cart.quantity_of(s), count)
                    options = [prices[s] * count]
                    options += [
                        self.slow_line(prices[s], spec, count) for t, spec in specs if t == s
                    ]
                    subtotal += min(options)
                discounts = [self.slow_percent(subtotal, p) for t, p in orders if subtotal >= t]
                receipt = cart.receipt()
                self.assertEqual(receipt.subtotal, subtotal)
                self.assertEqual(receipt.total, subtotal - max(discounts, default=0))


class Adversarial(unittest.TestCase):
    def test_rules_must_return_whole_cents(self):
        class Line(ItemRule):
            def __init__(self, answer):
                super().__init__("SOAP", "line")
                self.answer = answer

            def line_total(self, unit_price, quantity):
                return self.answer

        class Order(OrderRule):
            def __init__(self, answer):
                super().__init__("order")
                self.answer = answer

            def discount(self, subtotal):
                return self.answer

        for bad in (12.5, 12.0, True, None, "12", -1):
            for item, order in (([Line(bad)], []), ([], [Order(bad)])):
                cart = Cart(make_catalog(), item, order)
                cart.add("SOAP")
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    cart.total()

    def test_discount_may_equal_the_subtotal(self):
        cart = Cart(make_catalog(), [], [SpendAndSave(0, 100)])
        cart.add("SOAP", 2)
        self.assertEqual((cart.receipt().order_discount, cart.total()), (500, 0))

    def test_huge_quantity_is_exact(self):
        quantity = 10**20 + 2
        rule = BuyXGetY("X", 2, 1)  # 10**20 + 2 is a multiple of 3
        self.assertEqual(one_product_total(7, [rule], quantity), quantity // 3 * 14)

    def test_undo_of_clear_keeps_the_line_order(self):
        cart = make_cart(UndoableCart)
        for sku in ("RICE", "APPLE", "SOAP"):
            cart.add(sku, 2)
        before = cart.receipt()
        cart.clear()
        self.assertTrue(cart.undo())
        self.assertEqual(cart.receipt(), before)

    def test_free_products(self):
        rules = [PackPrice("X", 2, 5), BuyXGetY("X", 1, 1), VolumePercent("X", 1, 50)]
        self.assertEqual(one_product_total(0, rules, 4), 0)


if __name__ == "__main__":
    unittest.main()

import random
import threading
import unittest
from fractions import Fraction

from solution import (
    Adjustment,
    BuyOneGetOne,
    CartNotOpen,
    CartService,
    CartStatus,
    Coupon,
    CouponPromotions,
    Customization,
    DeliveryFee,
    Item,
    Kind,
    LineItem,
    MembershipDiscount,
    Menu,
    PaymentDeclined,
    PriceChanged,
    PricingDelta,
    PricingEngine,
    PricingStrategy,
    SalesTax,
    Stage,
    SurgePricing,
    VersionConflict,
)

DELTAS = {"cheese": 150, "no_onions": 0, "large": 300, "small": -200}
TIERS = ((0, 499), (1500, 299), (3000, 99))


def make_menu():
    options = tuple(Customization(k, k, v) for k, v in DELTAS.items())
    return Menu([Item("burger", "Burger", 1000, options), Item("fries", "Fries", 400)])


def make_coupons():
    return CouponPromotions(
        [
            Coupon("TEN", percent_bp=1000),
            Coupon("FIVE", amount_off=500),
            Coupon("BIG", amount_off=700, min_subtotal=2000),
            Coupon("SOON", percent_bp=2000, expires_at=100),
        ]
    )


def make_engine(*extra, surge=12000):
    # The rules are listed out of order on purpose.
    return PricingEngine(
        [
            SalesTax(800),
            DeliveryFee(TIERS),
            MembershipDiscount(500),
            SurgePricing(surge),
            make_coupons(),
            *extra,
        ]
    )


def line(base, quantity, *deltas, item_id="x"):
    options = tuple(Customization(f"o{i}", "o", d) for i, d in enumerate(deltas))
    return LineItem(Item(item_id, item_id, base, options), quantity)


class FakePayments:
    """Remembers the answer per token, as a real payment provider does."""

    def __init__(self, accept=True):
        self.accept = accept
        self.answers = {}
        self.amounts = {}
        self.fail_after_charge = False
        self.lock = threading.Lock()

    def __call__(self, token, amount):
        with self.lock:
            self.answers.setdefault(token, self.accept)
            self.amounts.setdefault(token, amount)
            if self.fail_after_charge:
                self.fail_after_charge = False
                raise TimeoutError("the reply was lost")
            return self.answers[token]


class ItemTests(unittest.TestCase):
    def test_customizations_change_the_price(self):
        item = make_menu().configure("burger", ["cheese", "large", "no_onions"])
        self.assertEqual((item.base_price, item.add_ons, item.unit_price), (1000, 450, 1450))
        self.assertEqual(make_menu().configure("burger", ["small"]).unit_price, 800)
        self.assertEqual(make_menu().configure("burger", ["cheese"] * 2).unit_price, 1300)

    def test_unit_price_stops_at_zero(self):
        cheap = line(100, 2, -250)
        self.assertEqual((cheap.base_total, cheap.add_on_total, cheap.line_price), (200, -200, 0))

    def test_bad_values(self):
        for call in (
            lambda: Item("", "x", 1),
            lambda: Item("x", "x", -1),
            lambda: Item("x", "x", 1.5),
            lambda: Item("x", "x", True),
            lambda: Customization("", "x", 1),
            lambda: Customization("x", "x", 0.5),
            lambda: line(100, 0),
            lambda: line(100, -1),
            lambda: Menu([Item("x", "x", 1), Item("x", "y", 2)]),
            lambda: Menu([Item("x", "x", 1, (Customization("o", "o", 1),) * 2)]),
            lambda: make_menu().configure("pizza"),
            lambda: make_menu().configure("fries", ["cheese"]),
            lambda: make_menu().set_price("pizza", 5),
            lambda: make_menu().set_price("fries", -5),
        ):
            with self.assertRaises(ValueError):
                call()


class ExampleTests(unittest.TestCase):
    def setUp(self):
        menu = make_menu()
        self.lines = [
            LineItem(menu.configure("burger", ["cheese", "large"]), 2),
            LineItem(menu.configure("fries"), 1),
        ]

    def test_example_1_member(self):
        r = make_engine().price(self.lines, coupon_codes=["TEN"], is_member=True)
        self.assertEqual((r.base_price, r.add_ons, r.subtotal), (2400, 900, 3300))
        self.assertEqual([a.amount for a in r.adjustments], [-330, 594, -178, 0, 271])
        self.assertEqual((r.discounts, r.surge, r.fees, r.tax), (-508, 594, 0, 271))
        self.assertEqual(r.total, 3657)

    def test_example_1_non_member(self):
        r = make_engine().price(self.lines, coupon_codes=["TEN"])
        self.assertEqual([a.amount for a in r.adjustments], [-330, 594, 99, 293])
        self.assertEqual(r.total, 3956)

    def test_example_2_flat_coupon_before_surge(self):
        engine = PricingEngine([SurgePricing(12000), make_coupons()])
        self.assertEqual(engine.price([line(2000, 1)], coupon_codes=["FIVE"]).total, 1800)
        self.assertEqual(engine.price([line(2000, 1)], coupon_codes=["TEN"]).total, 2160)

    def test_example_3_two_coupons_in_either_order(self):
        engine = PricingEngine([make_coupons()])
        for codes in (["TEN", "FIVE"], ["FIVE", "TEN"]):
            self.assertEqual(engine.price([line(2000, 1)], coupon_codes=codes).total, 1300)

    def test_example_4_buy_one_get_one(self):
        engine = PricingEngine([BuyOneGetOne("x")])
        for quantity, total in ((1, 1150), (2, 1300), (3, 2450), (4, 2600)):
            self.assertEqual(engine.price([line(1000, quantity, 150)]).total, total)
        # Three units on two lines: one free unit, and it is the cheaper one.
        mixed = [line(1000, 1, 150), line(1000, 2, -200)]
        self.assertEqual(engine.price(mixed).total, 1150 + 800)


class StrategyTests(unittest.TestCase):
    def test_delivery_tier_boundaries(self):
        engine = PricingEngine([DeliveryFee(TIERS)])
        for subtotal, fee in ((0, 499), (1499, 499), (1500, 299), (2999, 299), (3000, 99)):
            self.assertEqual(engine.price([line(subtotal, 1)]).fees, fee)
            self.assertEqual(engine.price([line(subtotal, 1)], is_member=True).fees, 0)

    def test_delivery_tier_uses_subtotal_before_coupons(self):
        engine = PricingEngine([DeliveryFee(TIERS), make_coupons()])
        self.assertEqual(engine.price([line(1500, 1)], coupon_codes=["FIVE"]).fees, 299)

    def test_coupon_limits_and_notes(self):
        engine = PricingEngine([make_coupons()])
        r = engine.price([line(1999, 1)], coupon_codes=["SOON", "BIG", "NOPE"], now=100)
        self.assertEqual(r.total, 1999)
        self.assertEqual(r.notes, ("BIG: minimum not met", "NOPE: unknown code", "SOON: expired"))
        r = engine.price([line(2000, 1)], coupon_codes=["SOON", "BIG"], now=99)
        self.assertEqual((r.total, r.notes), (900, ()))

    def test_flat_coupon_never_goes_below_zero(self):
        r = PricingEngine([make_coupons()]).price([line(300, 1)], coupon_codes=["FIVE"])
        self.assertEqual((r.discounts, r.total), (-300, 0))

    def test_half_cent_rounds_up(self):
        engine = PricingEngine([make_coupons()])
        self.assertEqual(engine.price([line(5, 1)], coupon_codes=["TEN"]).discounts, -1)
        self.assertEqual(engine.price([line(4, 1)], coupon_codes=["TEN"]).discounts, 0)
        self.assertEqual(PricingEngine([SurgePricing(11000)]).price([line(5, 1)]).surge, 1)

    def test_no_surge_row_at_one(self):
        self.assertEqual(PricingEngine([SurgePricing(10000)]).price([line(5, 1)]).adjustments, ())

    def test_bogo_expiry_and_other_items(self):
        engine = PricingEngine([BuyOneGetOne("x", expires_at=10)])
        self.assertEqual(engine.price([line(100, 2)], now=9).total, 100)
        self.assertEqual(engine.price([line(100, 2)], now=10).total, 200)
        self.assertEqual(engine.price([line(100, 2, item_id="y")], now=9).total, 200)

    def test_empty_cart_costs_nothing(self):
        r = make_engine().price([], coupon_codes=["TEN"])
        self.assertEqual((r.total, r.adjustments), (0, ()))

    def test_bad_settings(self):
        for call in (
            lambda: SurgePricing(9999),
            lambda: SurgePricing(1.2),
            lambda: MembershipDiscount(0),
            lambda: MembershipDiscount(10001),
            lambda: SalesTax(-1),
            lambda: DeliveryFee([]),
            lambda: DeliveryFee([(1, 5)]),
            lambda: DeliveryFee([(0, 5), (0, 4)]),
            lambda: DeliveryFee([(0, -5)]),
            lambda: Coupon("A"),
            lambda: Coupon("A", percent_bp=1, amount_off=1),
            lambda: Coupon("A", percent_bp=10001),
            lambda: Coupon("A", amount_off=0),
            lambda: Coupon("", amount_off=1),
            lambda: Coupon("A", amount_off=1, expires_at="soon"),
            lambda: Coupon("A", amount_off=1, expires_at=-1),
            lambda: BuyOneGetOne("x", expires_at=1.5),
            lambda: CouponPromotions([Coupon("A", amount_off=1)] * 2),
        ):
            with self.assertRaises(ValueError):
                call()

    def test_new_strategy_needs_no_engine_change(self):
        class SmallOrderFee(PricingStrategy):
            stage = Stage.DELIVERY

            def apply(self, context):
                if context.subtotal >= 1000:
                    return PricingDelta()
                return PricingDelta((Adjustment(Kind.FEE, "Small order", 200),))

        engine = PricingEngine([SalesTax(1000), SmallOrderFee()])
        self.assertEqual(engine.price([line(800, 1)]).total, 1100)
        self.assertEqual(engine.price([line(1000, 1)]).total, 1100)

    def test_engine_rejects_a_broken_strategy(self):
        def rule(kind, amount):
            class Broken(PricingStrategy):
                stage = Stage.COUPON

                def apply(self, context):
                    return PricingDelta((Adjustment(kind, "bad", amount),))

            return Broken()

        for kind, amount in (
            (Kind.DISCOUNT, 1),
            (Kind.DISCOUNT, -101),
            (Kind.FEE, -1),
            (Kind.FEE, 1.5),
            (Kind.FEE, True),
        ):
            with self.assertRaises(ValueError):
                PricingEngine([rule(kind, amount)]).price([line(100, 1)])
        self.assertEqual(PricingEngine([rule(Kind.DISCOUNT, -100)]).price([line(100, 1)]).total, 0)


def reference_total(cart, codes, member, now, surge, bogo):
    """Unit by unit pricing with exact fractions, written apart from the solution.

    Codes run in sorted order inside each group, because rounding can show the order.
    """

    def cents(value):
        return int(value + Fraction(1, 2))  # value is never negative

    units = [(b, max(0, b + sum(ds)), item) for b, q, ds, item in cart for _ in range(q)]
    if not units:
        return 0
    subtotal = sum(price for _, price, _ in units)
    amount = subtotal
    if bogo:
        credits = sorted(min(b, price) for b, price, item in units if item == "x")
        amount -= sum(credits[: len(credits) // 2])
    if "SOON" in codes and now < 100:
        amount -= cents(Fraction(amount * 20, 100))
    if "TEN" in codes:
        amount -= cents(Fraction(amount * 10, 100))
    if "BIG" in codes and subtotal >= 2000:
        amount = max(0, amount - 700)
    if "FIVE" in codes:
        amount = max(0, amount - 500)
    amount += cents(amount * (Fraction(surge, 10000) - 1))
    if member:
        amount -= cents(Fraction(amount * 5, 100))
    elif subtotal < 1500:
        amount += 499
    elif subtotal < 3000:
        amount += 299
    else:
        amount += 99
    return amount + cents(Fraction(amount * 8, 100))


class RandomPricingTests(unittest.TestCase):
    def test_against_reference(self):
        rng = random.Random(16)
        for _ in range(4000):
            cart = [
                (
                    rng.choice([0, 1, 99, 500, 750, 1000, rng.randint(0, 2000)]),
                    rng.randint(1, 4),
                    [rng.randint(-300, 300) for _ in range(rng.randint(0, 3))],
                    rng.choice("xy"),
                )
                for _ in range(rng.randint(0, 4))
            ]
            codes = [c for c in ("SOON", "TEN", "BIG", "FIVE") if rng.random() < 0.4]
            rng.shuffle(codes)
            member, bogo = rng.random() < 0.5, rng.random() < 0.5
            now, surge = rng.choice([0, 99, 100, 101]), rng.choice([10000, 12000, 13750])
            extra = [BuyOneGetOne("x")] if bogo else []
            want = reference_total(cart, codes, member, now, surge, bogo)
            lines = [line(b, q, *ds, item_id=item) for b, q, ds, item in cart]
            got = make_engine(*extra, surge=surge).price(
                lines, coupon_codes=codes, is_member=member, now=now
            )
            self.assertEqual(got.total, want, (cart, codes, member, now, surge, bogo))
            parts = got.subtotal + got.discounts + got.surge + got.fees + got.tax
            self.assertEqual(got.total, parts)


class CartServiceTests(unittest.TestCase):
    def setUp(self):
        self.menu = make_menu()
        self.pay = FakePayments()
        self.service = CartService(self.menu, make_engine(), {"mia"}.__contains__, self.pay)
        self.cart = self.service.open_cart("mia", "m1").cart_id

    def filled(self):
        """A cart at version 2 with two burgers. Return the quote at time 0."""
        self.service.add_item(self.cart, "burger", [], 2, 1)
        return self.service.quote(self.cart, 0)

    def test_one_active_cart_per_customer_and_merchant(self):
        self.assertEqual(self.service.open_cart("mia", "m1").cart_id, self.cart)
        self.assertNotEqual(self.service.open_cart("mia", "m2").cart_id, self.cart)
        self.assertNotEqual(self.service.open_cart("bob", "m1").cart_id, self.cart)

    def test_versions_and_merging_lines(self):
        s = self.service
        self.assertEqual(s.get(self.cart).version, 1)
        self.assertEqual(s.add_item(self.cart, "burger", ["large", "cheese"], 1, 1), 2)
        self.assertEqual(s.add_item(self.cart, "burger", ["cheese", "large"], 2, 2), 3)
        self.assertEqual(s.add_item(self.cart, "burger", ["cheese"], 1, 3), 4)
        lines = list(s.get(self.cart).lines.values())
        self.assertEqual([(x.quantity, x.version) for x in lines], [(3, 2), (1, 1)])
        with self.assertRaises(TypeError):
            s.get(self.cart).lines[1] = lines[1]

    def test_stale_change_is_refused_and_nothing_changes(self):
        s = self.service
        self.filled()
        before = s.get(self.cart)
        line_id = next(iter(before.lines))
        for call in (
            lambda: s.add_item(self.cart, "fries", [], 1, 1),
            lambda: s.add_item(self.cart, "fries", [], 1, 3),
            lambda: s.set_quantity(self.cart, line_id, 5, 1),
            lambda: s.apply_coupon(self.cart, "TEN", 1),
            lambda: s.remove_coupon(self.cart, "TEN", 1),
            lambda: s.checkout(self.cart, 1, 0, 0),
        ):
            with self.assertRaises(VersionConflict):
                call()
        self.assertEqual(s.get(self.cart), before)

    def test_example_5_two_devices(self):
        self.filled()
        self.assertEqual(self.service.add_item(self.cart, "fries", [], 1, 2), 3)
        with self.assertRaises(VersionConflict):
            self.service.add_item(self.cart, "burger", ["cheese"], 1, 2)
        items = [x.item_id for x in self.service.get(self.cart).lines.values()]
        self.assertEqual(items, ["burger", "fries"])

    def test_bad_input(self):
        s = self.service
        self.filled()
        before = s.get(self.cart)
        for call in (
            lambda: s.get("cart-0"),
            lambda: s.open_cart("", "m1"),
            lambda: s.add_item(self.cart, "burger", [], 0, 2),
            lambda: s.add_item(self.cart, "pizza", [], 1, 2),
            lambda: s.add_item(self.cart, "fries", ["cheese"], 1, 2),
            lambda: s.add_item(self.cart, "burger", ["cheese", 1], 1, 2),
            lambda: s.add_item(self.cart, "burger", [["cheese"]], 1, 2),
            lambda: s.set_quantity(self.cart, -1, 1, 2),
            lambda: s.set_quantity(self.cart, 999, 1, 2),
            lambda: s.set_quantity(self.cart, 1, -1, 2),
            lambda: s.set_line_quantity(self.cart, 1, -1, 1),
            lambda: s.apply_coupon(self.cart, "", 2),
            lambda: s.remove_coupon(self.cart, "TEN", 2),
        ):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual(s.get(self.cart), before)

    def test_zero_quantity_deletes_the_line(self):
        self.filled()
        line_id = next(iter(self.service.get(self.cart).lines))
        self.assertEqual(self.service.set_quantity(self.cart, line_id, 0, 2), 3)
        self.assertEqual(self.service.quote(self.cart, 0).receipt.total, 0)
        with self.assertRaises(ValueError):
            self.service.checkout(self.cart, 3, 0, 0)

    def test_line_versions_let_two_devices_edit_different_lines(self):
        s = self.service
        s.add_item(self.cart, "burger", [], 1, 1)
        s.add_item(self.cart, "fries", [], 1, 2)
        burger, fries = s.get(self.cart).lines
        self.assertEqual(s.set_line_quantity(self.cart, burger, 3, 1), 4)
        self.assertEqual(s.set_line_quantity(self.cart, fries, 2, 1), 5)
        with self.assertRaises(VersionConflict):
            s.set_line_quantity(self.cart, burger, 9, 1)
        s.set_line_quantity(self.cart, fries, 0, 2)
        with self.assertRaises(VersionConflict):
            s.set_line_quantity(self.cart, fries, 1, 2)
        self.assertEqual([x.quantity for x in s.get(self.cart).lines.values()], [3])
        # A line edit still moves the cart version, so an old checkout fails.
        with self.assertRaises(VersionConflict):
            s.checkout(self.cart, 3, 0, 0)

    def test_checkout_and_retry_give_one_order(self):
        quote = self.filled()
        order = self.service.checkout(self.cart, quote.version, quote.receipt.total, 0)
        self.assertEqual(order.receipt, quote.receipt)
        self.menu.set_price("burger", 5000)
        again = self.service.checkout(self.cart, quote.version, quote.receipt.total, 500)
        self.assertEqual(again, order)
        self.assertEqual(list(self.pay.amounts.values()), [quote.receipt.total])
        self.assertIs(self.service.get(self.cart).status, CartStatus.CHECKED_OUT)
        self.assertEqual(self.service.quote(self.cart, 500).receipt, order.receipt)
        with self.assertRaises(CartNotOpen):
            self.service.add_item(self.cart, "fries", [], 1, 2)
        with self.assertRaises(VersionConflict):
            self.service.checkout(self.cart, 1, quote.receipt.total, 0)
        self.assertNotEqual(self.service.open_cart("mia", "m1").cart_id, self.cart)

    def test_price_change_before_checkout(self):
        quote = self.filled()
        self.menu.set_price("burger", 1100)
        with self.assertRaises(PriceChanged) as caught:
            self.service.checkout(self.cart, quote.version, quote.receipt.total, 0)
        self.assertEqual(self.pay.amounts, {})
        self.assertIs(self.service.get(self.cart).status, CartStatus.OPEN)
        new_total = caught.exception.receipt.total
        order = self.service.checkout(self.cart, quote.version, new_total, 0)
        self.assertEqual(order.receipt.base_price, 2200)

    def test_price_drop_also_needs_a_new_confirmation(self):
        quote = self.filled()
        self.menu.set_price("burger", 999)
        with self.assertRaises(PriceChanged):
            self.service.checkout(self.cart, quote.version, quote.receipt.total, 0)

    def test_coupon_expires_between_view_and_checkout(self):
        self.filled()
        version = self.service.apply_coupon(self.cart, "SOON", 2)
        with self.assertRaises(ValueError):
            self.service.apply_coupon(self.cart, "SOON", version)
        seen = self.service.quote(self.cart, 99).receipt
        with self.assertRaises(PriceChanged) as caught:
            self.service.checkout(self.cart, version, seen.total, 100)
        self.assertEqual(caught.exception.receipt.notes, ("SOON: expired",))
        self.assertEqual(self.service.remove_coupon(self.cart, "SOON", version), version + 1)

    def test_declined_payment_reopens_with_a_new_token(self):
        quote = self.filled()
        self.pay.accept = False
        with self.assertRaises(PaymentDeclined):
            self.service.checkout(self.cart, 2, quote.receipt.total, 0)
        cart = self.service.get(self.cart)
        self.assertEqual((cart.status, cart.version), (CartStatus.OPEN, 3))
        self.pay.accept = True
        order = self.service.checkout(self.cart, 3, quote.receipt.total, 0)
        self.assertEqual((order.cart_id, order.version), (self.cart, 3))
        self.assertIs(self.service.get(self.cart).status, CartStatus.CHECKED_OUT)

    def test_lost_payment_reply_is_finished_by_a_retry(self):
        quote = self.filled()
        self.pay.fail_after_charge = True
        with self.assertRaises(TimeoutError):
            self.service.checkout(self.cart, 2, quote.receipt.total, 0)
        self.assertIs(self.service.get(self.cart).status, CartStatus.LOCKED)
        with self.assertRaises(CartNotOpen):
            self.service.add_item(self.cart, "fries", [], 1, 2)
        self.menu.set_price("burger", 9000)
        order = self.service.checkout(self.cart, 2, quote.receipt.total, 0)
        self.assertEqual(order.receipt, quote.receipt)
        self.assertEqual(list(self.pay.amounts.values()), [quote.receipt.total])

    def test_many_devices_lose_no_update(self):
        errors = []

        def device():
            try:
                for _ in range(20):
                    while True:
                        version = self.service.get(self.cart).version
                        try:
                            self.service.add_item(self.cart, "fries", [], 1, version)
                            break
                        except VersionConflict:
                            continue
            except Exception as error:  # reported by the main thread
                errors.append(error)

        threads = [threading.Thread(target=device) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        cart = self.service.get(self.cart)
        self.assertEqual(errors, [])
        self.assertEqual(sum(x.quantity for x in cart.lines.values()), 160)
        self.assertEqual(cart.version, 161)

    def test_two_declined_checkouts_reopen_the_cart_once(self):
        quote = self.filled()
        barrier = threading.Barrier(2, timeout=5)
        tokens, declined = [], []

        def slow_decline(token, amount):
            tokens.append(token)
            barrier.wait()
            return False

        service = CartService(self.menu, make_engine(), {"mia"}.__contains__, slow_decline)
        cart = service.open_cart("mia", "m1").cart_id
        service.add_item(cart, "burger", [], 2, 1)

        def device():
            try:
                service.checkout(cart, 2, quote.receipt.total, 0)
            except PaymentDeclined as error:
                declined.append(error)

        threads = [threading.Thread(target=device) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(tokens), 2)
        self.assertEqual(len(set(tokens)), 1)
        self.assertEqual(len(declined), 2)
        view = service.get(cart)
        self.assertEqual((view.status, view.version), (CartStatus.OPEN, 3))

    def test_free_unit_that_costs_nothing(self):
        engine = PricingEngine([BuyOneGetOne("x"), make_coupons(), SalesTax(800)])
        r = engine.price([line(100, 2, -300), line(0, 1)], coupon_codes=["FIVE"])
        self.assertEqual((r.subtotal, r.discounts, r.total), (0, 0, 0))

    def test_two_checkouts_inside_payment_at_once(self):
        quote = self.filled()
        barrier = threading.Barrier(2, timeout=5)
        pay = self.pay

        def slow_charge(token, amount):
            barrier.wait()  # both calls are now past the first check
            return pay(token, amount)

        service = CartService(self.menu, make_engine(), {"mia"}.__contains__, slow_charge)
        cart = service.open_cart("mia", "m1").cart_id
        service.add_item(cart, "burger", [], 2, 1)
        orders = []

        def device():
            orders.append(service.checkout(cart, 2, quote.receipt.total, 0))

        threads = [threading.Thread(target=device) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(orders), 2)
        self.assertEqual(orders[0], orders[1])
        self.assertEqual(len(pay.amounts), 1)


if __name__ == "__main__":
    unittest.main()

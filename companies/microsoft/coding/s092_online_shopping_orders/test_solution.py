import dataclasses
import random
import threading
import unittest

from solution import (Catalog, CreditCard, Inventory, InvalidTransition, OrderEvent, OrderLine,
                      OrderStatus, OutOfStock, PaymentDeclined, PaymentMethod, ShoppingService,
                      Wallet, next_status, state_for)

S, E = OrderStatus, OrderEvent

# Written out again by hand, so the tests do not trust the solution's own rules.
LEGAL = {
    ("PENDING", "PAY"): "PAID", ("PENDING", "CANCEL"): "CANCELLED",
    ("PAID", "SHIP"): "SHIPPED", ("PAID", "CANCEL"): "CANCELLED",
    ("SHIPPED", "DELIVER"): "DELIVERED", ("DELIVERED", "RETURN"): "RETURNED",
}


class FakeClock:
    def __init__(self):
        self.now = 0

    def __call__(self):
        return self.now


def make_shop(stock=None, hold_seconds=None):
    clock = FakeClock()
    inventory = Inventory()
    inventory.add(stock or {"pen": 5, "book": 2})
    catalog = Catalog({"pen": 150, "book": 1200, "lamp": 3000})
    return ShoppingService(catalog, inventory, clock, hold_seconds), catalog, inventory, clock


class FlakyMethod(PaymentMethod):
    """Counts calls and can fail on refund."""

    def __init__(self, refund_fails=False):
        self.charges, self.refunds, self.refund_fails = [], [], refund_fails

    def charge(self, order_id, amount):
        self.charges.append((order_id, amount))
        return "r"

    def refund(self, receipt):
        if self.refund_fails:
            raise ConnectionError("provider is down")
        self.refunds.append(receipt)


class StatusRules(unittest.TestCase):
    def test_every_pair_in_both_forms(self):
        for status in S:
            for event in E:
                with self.subTest(status=status, event=event):
                    want = LEGAL.get((status.name, event.name))
                    if want is None:
                        with self.assertRaises(InvalidTransition):
                            next_status(status, event)
                        with self.assertRaises(InvalidTransition):
                            state_for(status).transition(event)
                    else:
                        self.assertIs(next_status(status, event), S[want])
                        self.assertIs(state_for(status).transition(event).status, S[want])

    def test_state_for(self):
        for status in S:
            self.assertIs(state_for(status).status, status)
        with self.assertRaises(ValueError):
            state_for("paid")


class Examples(unittest.TestCase):
    def test_example_1_full_life(self):
        shop, _, inv, clock = make_shop()
        wallet = Wallet(5000)
        order = shop.place_order("ann", {"pen": 2, "book": 1})
        self.assertEqual((order.order_id, order.total, order.status), (1, 1500, S.PENDING))
        self.assertEqual((inv.available("pen"), inv.on_hand("pen")), (3, 5))
        clock.now = 10
        self.assertIs(shop.pay(1, wallet).status, S.PAID)
        self.assertEqual(wallet.balance, 3500)
        clock.now = 20
        self.assertIs(shop.ship(1).status, S.SHIPPED)
        self.assertEqual((inv.available("pen"), inv.on_hand("pen")), (3, 3))
        with self.assertRaises(InvalidTransition):
            shop.cancel(1)
        clock.now = 30
        self.assertIs(shop.deliver(1).status, S.DELIVERED)
        clock.now = 40
        done = shop.return_order(1)
        self.assertEqual(done.history, ((S.PENDING, 0), (S.PAID, 10), (S.SHIPPED, 20),
                                        (S.DELIVERED, 30), (S.RETURNED, 40)))
        self.assertEqual(wallet.balance, 5000)
        self.assertEqual((inv.available("pen"), inv.on_hand("pen")), (5, 5))

    def test_example_2_all_or_nothing(self):
        shop, _, inv, _ = make_shop()
        with self.assertRaises(OutOfStock):
            shop.place_order("ann", {"pen": 1, "book": 3})
        self.assertEqual(inv.available("pen"), 5)
        self.assertEqual(shop.place_order("bob", {"pen": 5, "book": 2}).order_id, 1)
        self.assertEqual((inv.available("pen"), inv.available("book")), (0, 0))

    def test_example_3_declined_then_paid(self):
        shop, _, inv, _ = make_shop()
        shop.place_order("ann", {"book": 1})
        poor, card = Wallet(1199), CreditCard(1200)
        with self.assertRaises(PaymentDeclined):
            shop.pay(1, poor)
        self.assertEqual(poor.balance, 1199)
        self.assertIs(shop.get_order(1).status, S.PENDING)
        self.assertEqual(inv.available("book"), 1)
        shop.pay(1, card)
        self.assertEqual(card.owed, 1200)
        self.assertIs(shop.cancel(1).status, S.CANCELLED)
        self.assertEqual((card.owed, inv.available("book")), (0, 2))

    def test_example_4_expiry(self):
        shop, _, inv, clock = make_shop(hold_seconds=60)
        shop.place_order("ann", {"book": 2})
        clock.now = 59
        self.assertEqual(shop.expire_unpaid(), [])
        with self.assertRaises(OutOfStock):
            shop.place_order("bob", {"book": 1})
        clock.now = 60
        self.assertEqual(shop.place_order("bob", {"book": 1}).order_id, 2)
        self.assertIs(shop.get_order(1).status, S.CANCELLED)
        self.assertEqual(inv.available("book"), 1)


class ShopEdges(unittest.TestCase):
    def test_price_is_fixed_at_order_time(self):
        shop, catalog, _, _ = make_shop()
        shop.place_order("ann", {"pen": 1})
        catalog.set_price("pen", 999)
        wallet = Wallet(150)
        shop.pay(1, wallet)
        self.assertEqual(wallet.balance, 0)
        self.assertEqual(shop.get_order(1).lines, (OrderLine("pen", 1, 150),))
        self.assertEqual(shop.place_order("ann", {"pen": 1}).total, 999)

    def test_bad_order_input(self):
        shop, _, inv, _ = make_shop()
        for items in ({}, {"pen": 0}, {"pen": -1}, {"pen": True}, {"pen": 1.0}, {"pen": 1, "ghost": 1}):
            with self.subTest(items=items), self.assertRaises(ValueError):
                shop.place_order("ann", items)
        self.assertEqual(inv.available("pen"), 5)
        with self.assertRaises(OutOfStock):  # sold by the shop, never stocked
            shop.place_order("ann", {"lamp": 1})

    def test_unknown_order(self):
        shop, _, _, _ = make_shop()
        shop.place_order("ann", {"pen": 1})
        for bad in (0, -1, 2, True, 1.0, "1", None, [1]):
            for call in (shop.get_order, shop.ship, shop.deliver, shop.cancel, shop.return_order,
                         lambda i: shop.pay(i, Wallet(10**6))):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    call(bad)

    def test_refused_pay_does_not_charge(self):
        shop, _, _, _ = make_shop()
        shop.place_order("ann", {"pen": 1})
        method = FlakyMethod()
        shop.pay(1, method)
        with self.assertRaises(InvalidTransition):
            shop.pay(1, method)
        self.assertEqual(method.charges, [(1, 150)])
        shop.cancel(1)
        with self.assertRaises(InvalidTransition):
            shop.cancel(1)
        self.assertEqual(method.refunds, ["r"])

    def test_failed_refund_changes_nothing(self):
        shop, _, inv, _ = make_shop()
        method = FlakyMethod(refund_fails=True)
        shop.place_order("ann", {"pen": 2})
        shop.pay(1, method)
        with self.assertRaises(ConnectionError):
            shop.cancel(1)
        self.assertIs(shop.get_order(1).status, S.PAID)
        self.assertEqual(inv.available("pen"), 3)
        shop.ship(1)
        shop.deliver(1)
        with self.assertRaises(ConnectionError):
            shop.return_order(1)
        self.assertIs(shop.get_order(1).status, S.DELIVERED)
        self.assertEqual(inv.on_hand("pen"), 3)
        method.refund_fails = False
        self.assertIs(shop.return_order(1).status, S.RETURNED)

    def test_view_is_a_read_only_snapshot(self):
        shop, _, _, _ = make_shop()
        items = {"pen": 1}
        before = shop.place_order("ann", items, request_id="a")
        items["pen"] = 4  # the caller's dict must not reach into the order
        self.assertEqual(shop.place_order("ann", {"pen": 1}, request_id="a"), before)
        shop.pay(1, Wallet(1000))
        self.assertIs(before.status, S.PENDING)
        self.assertEqual(shop.get_order(1).lines, (OrderLine("pen", 1, 150),))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            before.status = S.PAID

    def test_repeated_request_id(self):
        shop, _, inv, _ = make_shop()
        with self.assertRaises(OutOfStock):
            shop.place_order("ann", {"pen": 6}, request_id="a")
        first = shop.place_order("ann", {"pen": 2}, request_id="a")  # a failed try kept no record
        self.assertEqual(shop.place_order("ann", {"pen": 2}, request_id="a"), first)
        self.assertEqual(inv.available("pen"), 3)
        for customer, items in (("ann", {"pen": 1}), ("bob", {"pen": 2})):
            with self.assertRaises(ValueError):
                shop.place_order(customer, items, request_id="a")
        shop.pay(1, Wallet(1000))
        self.assertIs(shop.place_order("ann", {"pen": 2}, request_id="a").status, S.PAID)
        self.assertEqual(shop.place_order("ann", {"pen": 2}).order_id, 2)


class Expiry(unittest.TestCase):
    def test_late_payment_is_refused_without_a_charge(self):
        shop, _, inv, clock = make_shop(hold_seconds=60)
        shop.place_order("ann", {"pen": 1})
        clock.now = 60
        method = FlakyMethod()
        with self.assertRaises(InvalidTransition):
            shop.pay(1, method)
        self.assertEqual(method.charges, [])
        self.assertEqual(inv.available("pen"), 5)

    def test_only_pending_orders_expire(self):
        shop, _, _, clock = make_shop(hold_seconds=10)
        for _ in range(4):
            shop.place_order("ann", {"pen": 1})
        shop.pay(2, Wallet(1000))
        shop.cancel(3)
        clock.now = 5
        shop.place_order("ann", {"pen": 1})
        clock.now = 10
        self.assertEqual(shop.expire_unpaid(), [1, 4])
        self.assertEqual(shop.expire_unpaid(), [])
        self.assertIs(shop.get_order(2).status, S.PAID)
        clock.now = 15
        self.assertEqual(shop.expire_unpaid(), [5])

    def test_no_limit_by_default(self):
        shop, _, _, clock = make_shop()
        shop.place_order("ann", {"pen": 1})
        clock.now = 10**9
        self.assertEqual(shop.expire_unpaid(), [])
        self.assertIs(shop.pay(1, Wallet(150)).status, S.PAID)

    def test_bad_hold_seconds(self):
        for bad in (0, -5, True, 1.5):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ShoppingService(Catalog({}), Inventory(), FakeClock(), bad)


class ExpiryMeetsOtherRules(unittest.TestCase):
    def test_refused_order_still_expires_old_ones(self):
        shop, _, inv, clock = make_shop(hold_seconds=60)
        shop.place_order("ann", {"book": 2})
        clock.now = 60
        with self.assertRaises(OutOfStock):
            shop.place_order("bob", {"book": 3})
        self.assertIs(shop.get_order(1).status, S.CANCELLED)
        self.assertEqual(inv.available("book"), 2)
        self.assertEqual(shop.place_order("bob", {"book": 2}).order_id, 2)

    def test_retry_after_expiry_returns_the_cancelled_order(self):
        shop, _, inv, clock = make_shop(hold_seconds=60)
        shop.place_order("ann", {"pen": 2}, request_id="a")
        clock.now = 60
        again = shop.place_order("ann", {"pen": 2}, request_id="a")
        self.assertEqual((again.order_id, again.status), (1, S.CANCELLED))
        self.assertEqual(inv.available("pen"), 5)

    def test_shipped_order_is_never_released_by_expiry(self):
        shop, _, inv, clock = make_shop(hold_seconds=1)
        shop.place_order("ann", {"pen": 5})
        shop.pay(1, Wallet(750))
        shop.ship(1)
        clock.now = 100
        self.assertEqual(shop.expire_unpaid(), [])
        self.assertEqual((inv.available("pen"), inv.on_hand("pen")), (0, 0))


class Parts(unittest.TestCase):
    def test_catalog(self):
        for bad in (0, -1, True, 1.5):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                Catalog({"pen": bad})
        with self.assertRaises(ValueError):
            Catalog({}).price("pen")

    def test_inventory(self):
        inv = Inventory()
        self.assertEqual((inv.available("x"), inv.on_hand("x")), (0, 0))
        inv.add({"x": 3, "y": 1})
        inv.hold({"x": 2, "y": 1})
        for call in (inv.release, inv.ship):
            with self.assertRaises(ValueError):
                call({"y": 1, "x": 3})
            for bad in ({}, {"x": 0}, {"x": -1}):
                with self.assertRaises(ValueError):
                    call(bad)
        self.assertEqual((inv.available("x"), inv.available("y")), (1, 0))
        inv.ship({"x": 1})
        inv.release({"x": 1, "y": 1})
        self.assertEqual((inv.available("x"), inv.on_hand("x"), inv.available("y")), (2, 2, 1))
        with self.assertRaises(ValueError):
            inv.add({"x": -1})

    def test_payment_methods(self):
        for method, left in ((Wallet(100), lambda m: m.balance), (CreditCard(100), lambda m: 100 - m.owed)):
            with self.subTest(method=type(method).__name__):
                with self.assertRaises(PaymentDeclined):
                    method.charge(1, 101)
                receipt = method.charge(1, 60)
                self.assertEqual(method.charge(1, 60), receipt)  # a retry takes nothing more
                self.assertEqual(left(method), 40)
                with self.assertRaises(ValueError):
                    method.charge(1, 61)
                other = method.charge(2, 40)  # exactly the rest is allowed
                self.assertNotEqual(other, receipt)
                self.assertEqual(left(method), 0)
                method.refund(receipt)
                self.assertEqual(left(method), 60)
                for bad in (receipt, "nope"):
                    with self.assertRaises(ValueError):
                        method.refund(bad)
                for amount in (0, -5, True):
                    with self.assertRaises(ValueError):
                        method.charge(3, amount)
        with self.assertRaises(ValueError):
            Wallet(-1)
        with self.assertRaises(ValueError):
            CreditCard(0)

    def test_payment_method_is_abstract(self):
        with self.assertRaises(TypeError):
            PaymentMethod()


class Threads(unittest.TestCase):
    def run_threads(self, work, count=8):
        threads = [threading.Thread(target=work) for _ in range(count)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

    def test_no_oversell(self):
        shop, _, inv, _ = make_shop({"pen": 50})
        won = []

        def buy():
            for _ in range(20):
                try:
                    won.append(shop.place_order("c", {"pen": 1}).order_id)
                except OutOfStock:
                    pass

        self.run_threads(buy)
        self.assertEqual(sorted(won), list(range(1, 51)))
        self.assertEqual(inv.available("pen"), 0)

    def test_one_charge(self):
        shop, _, _, _ = make_shop()
        shop.place_order("c", {"pen": 1})
        method = FlakyMethod()

        def pay():
            try:
                shop.pay(1, method)
            except InvalidTransition:
                pass

        self.run_threads(pay)
        self.assertEqual(len(method.charges), 1)


class RandomAgainstReplay(unittest.TestCase):
    """The model keeps only a list of orders and recounts stock and money from it."""

    HOLD = 12
    PRICES = {"pen": 150, "book": 1200}

    def expire(self, orders, now):
        ids = [i for i, o in enumerate(orders, 1)
               if o["status"] == "PENDING" and now - o["at"] >= self.HOLD]
        for i in ids:
            orders[i - 1]["status"] = "CANCELLED"
        return ids

    def test_random_runs(self):
        rng = random.Random(92)
        seen = set()
        for _ in range(150):
            stock = {"pen": rng.randint(1, 8), "book": rng.randint(1, 4)}
            shop, _, inv, clock = make_shop(stock, self.HOLD)
            start = rng.choice([2000, 6000, 50000])
            wallet = Wallet(start)
            orders = []

            def used(sku, statuses):
                return sum(o["items"].get(sku, 0) for o in orders if o["status"] in statuses)

            def money():
                return start - sum(o["total"] for o in orders if o["status"] in ("PAID", "SHIPPED", "DELIVERED"))

            for _ in range(40):
                clock.now += rng.randint(0, 3)
                action = rng.choice(["PLACE", "PLACE", "PAY", "PAY", "SHIP", "DELIVER", "CANCEL", "RETURN", "EXPIRE"])
                if action == "EXPIRE":
                    self.assertEqual(shop.expire_unpaid(), self.expire(orders, clock.now))
                elif action == "PLACE":
                    skus = rng.sample(["pen", "book"], rng.randint(1, 2))
                    items = {sku: rng.randint(1, 3) for sku in skus}
                    self.expire(orders, clock.now)
                    fits = all(n <= stock[s] - used(s, ("PENDING", "PAID", "SHIPPED", "DELIVERED"))
                               for s, n in items.items())
                    if fits:
                        view = shop.place_order("c", items)
                        orders.append({"items": items, "at": clock.now, "status": "PENDING",
                                       "total": sum(n * self.PRICES[s] for s, n in items.items())})
                        self.assertEqual((view.order_id, view.total), (len(orders), orders[-1]["total"]))
                    else:
                        with self.assertRaises(OutOfStock):
                            shop.place_order("c", items)
                elif orders:
                    order_id = rng.randint(1, len(orders))
                    order = orders[order_id - 1]
                    if action == "PAY":
                        self.expire(orders, clock.now)
                    call = {"PAY": lambda i: shop.pay(i, wallet), "SHIP": shop.ship, "DELIVER": shop.deliver,
                            "CANCEL": shop.cancel, "RETURN": shop.return_order}[action]
                    want = LEGAL.get((order["status"], action))
                    if want is None:
                        with self.assertRaises(InvalidTransition):
                            call(order_id)
                    elif action == "PAY" and order["total"] > money():
                        with self.assertRaises(PaymentDeclined):
                            call(order_id)
                        seen.add("DECLINED")
                    else:
                        self.assertEqual(call(order_id).status.name, want)
                        seen.add((order["status"], action))
                        order["status"] = want
                self.assertEqual(wallet.balance, money())
                for sku in stock:
                    on_hand = stock[sku] - used(sku, ("SHIPPED", "DELIVERED"))
                    self.assertEqual(inv.on_hand(sku), on_hand)
                    self.assertEqual(inv.available(sku), on_hand - used(sku, ("PENDING", "PAID")))
                for i, o in enumerate(orders, 1):
                    self.assertEqual(shop.get_order(i).status.name, o["status"])
        self.assertEqual(seen, set(LEGAL) | {"DECLINED"})  # the runs reached every legal move


if __name__ == "__main__":
    unittest.main()

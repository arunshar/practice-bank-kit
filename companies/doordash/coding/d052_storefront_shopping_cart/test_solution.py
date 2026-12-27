import random
import unittest

from solution import Storefront, run_actions


def product(pid="p1", name="Apple", price=250, quantity=2):
    return {"id": pid, "name": name, "price": price, "quantity": quantity}


def store_with(*products):
    store = Storefront()
    for item in products:
        store.add_product(item)
    return store


class SourceExamples(unittest.TestCase):
    def test_example_actions(self):
        out = run_actions([{"type": "addProduct", "product": product()}])
        self.assertEqual(
            out, {"products": [product()], "cartCount": 0, "cartTotal": 0}
        )

    def test_acceptance_case(self):
        store = store_with(product())
        store.add_to_cart("p1")
        store.add_to_cart("p1")
        self.assertEqual((store.cart_count, store.cart_total), (2, 500))
        with self.assertRaises(ValueError):
            store.add_to_cart("p1")
        self.assertEqual((store.cart_count, store.cart_total), (2, 500))
        self.assertEqual(store.snapshot()["products"], [product()])


class Rules(unittest.TestCase):
    def test_price_stock_and_delete_follow_into_cart(self):
        store = store_with(product())
        store.add_to_cart("p1")
        store.add_to_cart("p1")
        store.update_product("p1", {"price": 300})
        self.assertEqual(store.cart_total, 600)
        store.update_product("p1", {"quantity": 1})
        self.assertEqual(
            (store.cart_quantity("p1"), store.cart_total), (1, 300)
        )
        store.update_product("p1", {"quantity": 9})
        self.assertEqual(store.cart_quantity("p1"), 1)
        store.delete_product("p1")
        self.assertEqual(
            store.snapshot(), {"products": [], "cartCount": 0, "cartTotal": 0}
        )

    def test_stock_equal_to_cart_keeps_units(self):
        store = store_with(product())
        store.add_to_cart("p1")
        store.update_product("p1", {"quantity": 1})
        self.assertEqual(store.cart_quantity("p1"), 1)

    def test_stock_zero_empties_line(self):
        store = store_with(product())
        store.add_to_cart("p1")
        store.update_product("p1", {"quantity": 0})
        self.assertEqual((store.cart_count, store.cart_total), (0, 0))
        with self.assertRaises(ValueError):
            store.add_to_cart("p1")

    def test_price_and_quantity_in_one_update(self):
        store = store_with(product(quantity=5))
        for _ in range(4):
            store.add_to_cart("p1")
        store.update_product("p1", {"price": 100, "quantity": 3})
        self.assertEqual((store.cart_count, store.cart_total), (3, 300))

    def test_free_product(self):
        store = store_with(product(price=0))
        store.add_to_cart("p1")
        self.assertEqual((store.cart_count, store.cart_total), (1, 0))

    def test_duplicate_id_keeps_old_product(self):
        store = store_with(product())
        with self.assertRaises(ValueError):
            store.add_product(product(name="Pear"))
        self.assertEqual(store.snapshot()["products"], [product()])

    def test_delete_unknown_and_readd(self):
        store = store_with(product(), product("p2"))
        store.add_to_cart("p1")
        store.delete_product("nope")
        self.assertEqual(store.cart_count, 1)
        store.delete_product("p1")
        store.add_product(product())
        self.assertEqual(store.cart_quantity("p1"), 0)
        ids = [p["id"] for p in store.snapshot()["products"]]
        self.assertEqual(ids, ["p2", "p1"])

    def test_ids_are_case_sensitive(self):
        store = store_with(product(), product("P1"))
        store.add_to_cart("P1")
        self.assertEqual(store.cart_quantity("p1"), 0)

    def test_update_keeps_position(self):
        store = store_with(product(), product("p2"))
        store.update_product("p1", {"name": "Pear"})
        self.assertEqual(
            store.snapshot()["products"], [product(name="Pear"), product("p2")]
        )

    def test_bad_update_changes_nothing(self):
        store = store_with(product())
        store.add_to_cart("p1")
        before = store.snapshot()
        bad = [
            {"price": 1, "quantity": -1},
            {"name": "x", "id": "p9"},
            {"colour": "red"},
            {"name": "  "},
            {"price": -1},
            {"price": 2.5},
            {"quantity": True},
            None,
        ]
        for changes in bad:
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    store.update_product("p1", changes)
                self.assertEqual(store.snapshot(), before)
        with self.assertRaises(ValueError):
            store.update_product("nope", {"price": 1})
        store.update_product("p1", {})
        self.assertEqual(store.snapshot(), before)

    def test_bad_products(self):
        bad = [
            product(pid=""),
            product(pid=7),
            product(name=" "),
            product(price=-1),
            product(price="250"),
            product(quantity=-1),
            product(quantity=False),
            {"id": "p1", "name": "Apple", "price": 250},
            {**product(), "extra": 1},
            None,
        ]
        for item in bad:
            with self.subTest(item=item):
                with self.assertRaises(ValueError):
                    Storefront().add_product(item)

    def test_unknown_cart_id(self):
        with self.assertRaises(ValueError):
            Storefront().add_to_cart("p1")

    def test_caller_cannot_change_state_through_dicts(self):
        item = product()
        changes = {"name": "Pear"}
        store = store_with(item)
        item["price"] = 1
        store.update_product("p1", changes)
        changes["name"] = "Plum"
        store.snapshot()["products"][0]["quantity"] = 99
        self.assertEqual(store.snapshot()["products"], [product(name="Pear")])


class Actions(unittest.TestCase):
    def test_dispatch_reports_rejections(self):
        store = Storefront()
        add = {"type": "addProduct", "product": product(quantity=0)}
        self.assertIsNone(store.dispatch(add))
        self.assertIn("p1", store.dispatch(add))
        self.assertIn("p1", store.dispatch({"type": "addToCart", "id": "p1"}))

    def test_malformed_actions_raise(self):
        for action in [{}, {"type": "checkout"}, {"type": []},
                       {"type": "addToCart"},
                       {"type": "updateProduct", "id": "p1"}]:
            with self.subTest(action=action):
                with self.assertRaises(ValueError):
                    Storefront().dispatch(action)

    def test_run_actions_skips_rejected(self):
        out = run_actions([
            {"type": "addProduct", "product": product(quantity=1)},
            {"type": "addToCart", "id": "p1"},
            {"type": "addToCart", "id": "p1"},
            {"type": "updateProduct", "id": "p1", "changes": {"price": 40}},
            {"type": "addProduct", "product": product("p2")},
            {"type": "deleteProduct", "id": "p2"},
        ])
        self.assertEqual(
            out,
            {"products": [product(price=40, quantity=1)],
             "cartCount": 1, "cartTotal": 40},
        )

    def test_large_catalog(self):
        store = Storefront()
        for i in range(5000):
            store.add_product(product(f"p{i}", price=i, quantity=1))
        for i in range(5000):
            store.add_to_cart(f"p{i}")
        self.assertEqual(store.cart_total, 4999 * 5000 // 2)
        self.assertEqual(len(store.snapshot()["products"]), 5000)


class Adversarial(unittest.TestCase):
    def test_unhashable_and_non_string_ids_are_unknown(self):
        store = store_with(product())
        store.add_to_cart("p1")
        before = store.snapshot()
        for bad in (["p1"], {"p1": 1}, None, 1):
            with self.subTest(bad=bad):
                store.delete_product(bad)
                with self.assertRaises(ValueError):
                    store.add_to_cart(bad)
                with self.assertRaises(ValueError):
                    store.update_product(bad, {"price": 1})
                self.assertIsNotNone(
                    store.dispatch({"type": "addToCart", "id": bad})
                )
                self.assertEqual(store.snapshot(), before)

    def test_non_mapping_action(self):
        for bad in (None, "addToCart", [("type", "addToCart")]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                Storefront().dispatch(bad)

    def test_delete_one_of_two_cart_lines(self):
        store = store_with(product(), product("p2", price=7))
        for pid in ("p1", "p1", "p2"):
            store.add_to_cart(pid)
        store.delete_product("p1")
        self.assertEqual((store.cart_count, store.cart_total), (1, 7))


class Slow:
    """Brute force: a list of products and a list with one entry per unit."""

    def __init__(self):
        self.items, self.units = [], []

    def index(self, pid):
        return next(
            (i for i, p in enumerate(self.items) if p["id"] == pid), None
        )

    def apply(self, action):
        """Return True when the action is accepted."""
        kind = action["type"]
        if kind == "addProduct":
            if self.index(action["product"]["id"]) is not None:
                return False
            self.items.append(dict(action["product"]))
            return True
        pid = action["id"]
        at = self.index(pid)
        if kind == "deleteProduct":
            if at is not None:
                del self.items[at]
                self.units = [u for u in self.units if u != pid]
            return True
        if at is None:
            return False
        if kind == "addToCart":
            if self.units.count(pid) >= self.items[at]["quantity"]:
                return False
            self.units.append(pid)
            return True
        self.items[at] = {**self.items[at], **action["changes"]}
        while self.units.count(pid) > self.items[at]["quantity"]:
            self.units.remove(pid)
        return True

    def view(self):
        return {
            "products": self.items,
            "cartCount": len(self.units),
            "cartTotal": sum(
                self.items[self.index(u)]["price"] for u in self.units
            ),
        }


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(52)
        for _ in range(400):
            fast, slow = Storefront(), Slow()
            for _ in range(60):
                pid = rng.choice("abcd")
                kind = rng.choice(
                    ["addProduct", "updateProduct", "deleteProduct",
                     "addToCart", "addToCart", "addToCart"]
                )
                action = {"type": kind, "id": pid}
                if kind == "addProduct":
                    action = {"type": kind, "product": product(
                        pid, price=rng.randrange(5),
                        quantity=rng.randrange(4))}
                elif kind == "updateProduct":
                    keys = rng.sample(["price", "quantity"], rng.randrange(3))
                    action["changes"] = {k: rng.randrange(4) for k in keys}
                accepted = slow.apply(action)
                self.assertEqual(fast.dispatch(action) is None, accepted)
                self.assertEqual(fast.snapshot(), slow.view())
                for key in "abcd":
                    self.assertEqual(
                        fast.cart_quantity(key), slow.units.count(key)
                    )


if __name__ == "__main__":
    unittest.main()

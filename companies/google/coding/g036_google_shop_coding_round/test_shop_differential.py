"""Prices carts one unit at a time and checks every range, window and item pair by direct enumeration."""
from __future__ import annotations

import math
import random
import unittest
from fractions import Fraction

SEED = 20261211

CATALOG = {"pixel": 50000, "case": 2000, "cable": 1500}
REVENUE = [3, 4, -7, 1, 3, 3, 1, -4]
ITEM_POOL = ["pixel", "case", "cable", "mug", "pen", "hat"]
PRICE_POOL = [0, 1, 5, 15, 99, 1500, 2000, 50000]
CONTRACT_ERRORS = (KeyError, ValueError, IndexError)


def outcome(fn, *args):
    """Return ("value", result), or ("raises", name) for an error the contract names."""
    try:
        return ("value", fn(*args))
    except CONTRACT_ERRORS as exc:
        for cls in CONTRACT_ERRORS:
            if isinstance(exc, cls):
                return ("raises", cls.__name__)
        raise


# ---- Parts 1 and 2 and Variant 2: carts ----
def oracle_paid_units(qty, k):
    """Walk the units one by one. With a promotion, the unit after every k paid units is free."""
    if k is None:
        return qty
    paid = 0
    in_group = 0
    for _ in range(qty):
        if in_group == k:
            in_group = 0
        else:
            paid += 1
            in_group += 1
    return paid


def oracle_checkout(catalog, promotions, cart):
    totals = {}
    for item, qty in cart:
        if item not in catalog:
            raise KeyError(item)
        if qty <= 0:
            raise ValueError(item)
        totals[item] = totals.get(item, 0) + qty
    return sum(catalog[item] * oracle_paid_units(qty, promotions.get(item)) for item, qty in totals.items())


def oracle_coupon(catalog, promotions, cart, percent):
    if percent < 0 or percent > 100:
        raise ValueError(percent)
    total = oracle_checkout(catalog, promotions, cart)
    exact = Fraction(total * percent, 100)
    discount = math.floor(exact + Fraction(1, 2))
    return total - discount


def oracle_shop_init(catalog, promotions):
    for item, k in promotions.items():
        if item not in catalog:
            raise KeyError(item)
        if k <= 0:
            raise ValueError(item)
    return None


# ---- Variant 1: price strings ----
def oracle_price_to_cents(price):
    exact = Fraction(price) * 100
    return math.floor(exact + Fraction(1, 2))


# ---- Part 3 and Variant 3: ranges ----
def oracle_range(values, left, right):
    if not (0 <= left <= right < len(values)):
        raise IndexError((left, right))
    total = 0
    for day in range(left, right + 1):
        total += values[day]
    return total


class ListRevenue:
    """A plain list of daily values that sums each queried slice from scratch."""

    def __init__(self, values):
        self.values = list(values)

    def set(self, day, value):
        if not (0 <= day < len(self.values)):
            raise IndexError(day)
        self.values[day] = value

    def query(self, left, right):
        return oracle_range(self.values, left, right)


# ---- Part 4 and Variant 4: windows ----
def oracle_windows(values, target):
    """Count every (start, end) window with the target sum, and keep the longest, earliest start first."""
    count = 0
    longest = None
    for start in range(len(values)):
        for end in range(start, len(values)):
            if sum(values[start:end + 1]) == target:
                count += 1
                if longest is None or end - start > longest[1] - longest[0]:
                    longest = (start, end)
    return count, longest


def oracle_at_most(values, target):
    if any(v < 0 for v in values):
        raise ValueError("negative value")
    best = 0
    for start in range(len(values)):
        for end in range(start, len(values)):
            if sum(values[start:end + 1]) <= target:
                best = max(best, end - start + 1)
    return best


# ---- Part 5 and Follow-up 1 ----
def oracle_gift(catalog, budget):
    """Scan second items in catalog order and first items before them in catalog order."""
    items = list(catalog)
    for j in range(len(items)):
        for i in range(j):
            if catalog[items[i]] + catalog[items[j]] == budget:
                return (items[i], items[j])
    return None


def gift_ok(catalog, budget, got):
    """Check a gift_pair answer against the contract in question.md.

    The contract fixes the second item: it is the earliest item in catalog order
    that has an earlier partner. It does not say which earlier partner to return
    when several share the matching price, so any of them is accepted.
    """
    want = oracle_gift(catalog, budget)
    if want is None:
        return got is None
    if not isinstance(got, tuple) or len(got) != 2:
        return False
    first, second = got
    if second != want[1] or first not in catalog or first == second:
        return False
    items = list(catalog)
    return items.index(first) < items.index(second) and catalog[first] + catalog[second] == budget


def oracle_top_k(orders, k):
    units = {}
    for cart in orders:
        for item, qty in cart:
            units[item] = units.get(item, 0) + qty
    return sorted(units.items(), key=lambda kv: (-kv[1], kv[0]))[:k]


# ---- random input builders ----
def random_catalog(rng, max_items=5):
    names = rng.sample(ITEM_POOL, rng.randint(0, max_items))
    return {name: (rng.choice(PRICE_POOL) if rng.random() < 0.6 else rng.randint(0, 120)) for name in names}


def random_cart(rng, catalog, allow_error):
    """Build cart lines from the catalog, with at most one kind of bad line when allowed."""
    names = list(catalog)
    cart = [(rng.choice(names), rng.randint(1, 12)) for _ in range(rng.randint(0, 6))] if names else []
    if allow_error and rng.random() < 0.2:
        if names and rng.random() < 0.5:
            bad = (rng.choice(names), rng.choice([0, -1, -3]))
        else:
            bad = ("ghost", rng.randint(1, 5))
        cart.insert(rng.randint(0, len(cart)), bad)
    return cart


class ShopDifferential(unittest.TestCase):
    def _check(self, label, got, want, case):
        if got != want:
            self.fail(f"{label} seed {SEED} {case!r}: got {got!r}, want {want!r}")

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        # ---- hand-picked edge samples ----
        cart_cases = [
            (CATALOG, {}, [("pixel", 1), ("case", 2)]),
            (CATALOG, {}, [("cable", 1), ("cable", 2)]),
            (CATALOG, {}, []),
            ({}, {}, []),
            ({"free": 0}, {}, [("free", 9)]),
            ({"x": 10**12}, {}, [("x", 10**6)]),
            (CATALOG, {"cable": 2}, [("cable", 3)]),
            (CATALOG, {"cable": 2}, [("cable", 7)]),
            (CATALOG, {"cable": 2}, [("cable", 2), ("cable", 1)]),
            (CATALOG, {"cable": 2}, [("cable", 1)]),
            ({"x": 100}, {"x": 1}, [("x", 1), ("x", 1), ("x", 1)]),
            ({"x": 100}, {"x": 1}, [("x", 10**5)]),
            ({"a": 7, "b": 3}, {"a": 3, "b": 1}, [("b", 2), ("a", 4), ("b", 3), ("a", 5)]),
        ]
        for catalog, promotions, cart in cart_cases:
            want = oracle_checkout(catalog, promotions, cart)
            if not promotions:
                self._check("checkout", solution.checkout(dict(catalog), list(cart)), want, (catalog, cart))
                checked += 1
            shop = solution.Shop(dict(catalog), dict(promotions))
            self._check("shop", shop.checkout(list(cart)), want, (catalog, promotions, cart))
            checked += 1
            for percent in (0, 10, 33, 50, 100):
                self._check("coupon", shop.checkout_with_coupon(list(cart), percent),
                            oracle_coupon(catalog, promotions, cart, percent),
                            (catalog, promotions, cart, percent))
                checked += 1
        coupon_cases = [({"g": 15}, 10, 13), ({"y": 5}, 10, 4), ({"z": 2005}, 10, 1804), ({"w": 1}, 50, 0)]
        for catalog, percent, by_hand in coupon_cases:
            item = next(iter(catalog))
            want = oracle_coupon(catalog, {}, [(item, 1)], percent)
            self.assertEqual(want, by_hand)
            self._check("coupon", solution.Shop(dict(catalog)).checkout_with_coupon([(item, 1)], percent),
                        want, (catalog, percent))
            checked += 1

        error_cases = [
            (KeyError, "checkout", lambda: solution.checkout(dict(CATALOG), [("watch", 1)])),
            (KeyError, "checkout",
             lambda: solution.checkout(dict(CATALOG), [("case", 1), ("pixel", 2), ("watch", 1)])),
            (ValueError, "checkout", lambda: solution.checkout(dict(CATALOG), [("case", 0)])),
            (ValueError, "checkout", lambda: solution.checkout(dict(CATALOG), [("cable", 2), ("case", -2)])),
            (KeyError, "Shop promotions {'watch': 1}", lambda: solution.Shop(dict(CATALOG), {"watch": 1})),
            (ValueError, "Shop promotions {'cable': 0}", lambda: solution.Shop(dict(CATALOG), {"cable": 0})),
            (ValueError, "Shop promotions {'cable': -1}", lambda: solution.Shop(dict(CATALOG), {"cable": -1})),
            (ValueError, "coupon percent 101",
             lambda: solution.Shop(dict(CATALOG)).checkout_with_coupon([("case", 1)], 101)),
            (KeyError, "Shop {'cable': 2} cart [('cable', 3), ('ghost', 1)]",
             lambda: solution.Shop(dict(CATALOG), {"cable": 2}).checkout([("cable", 3), ("ghost", 1)])),
        ]
        for i, (exc, label, call) in enumerate(error_cases):
            with self.assertRaises(exc, msg=f"{label} case {i} seed {SEED} catalog {CATALOG!r}"):
                call()
            checked += 1

        price_cases = ["19.99", "0.1", "5", "0.005", "0.004", "0.0049", "2.675", "1.005", "0.015",
                       "0", "0.00", "1.00", "99.995", "123456789012.345", "7.5", "0.9999"]
        for text in price_cases:
            self._check("price", solution.price_to_cents(text), oracle_price_to_cents(text), text)
            checked += 1

        for values in (REVENUE, [5], [-2, 0, 2], []):
            ranged = solution.RevenueRange(list(values))
            fenwick = solution.RevenueFenwick(list(values))
            n = len(values)
            for left in range(-1, n + 1):
                for right in range(-1, n + 1):
                    want = outcome(oracle_range, values, left, right)
                    self._check("range", outcome(ranged.query, left, right), want, (values, left, right))
                    self._check("fenwick", outcome(fenwick.query, left, right), want, (values, left, right))
                    checked += 2
            # A negative day is left out of set() checks, because a common bug loops forever on it.
            for day in (n, n + 3):
                with self.assertRaises(IndexError, msg=f"fenwick set seed {SEED} {(values, day)!r}"):
                    fenwick.set(day, 1)
                checked += 1

        window_cases = [
            (REVENUE, 7), ([], 0), ([5], 5), ([5], 4), ([0, 0, 0], 0), ([2, 1, 2], 2),
            ([5, 0, 5], 5), ([1, 2, 3], 7), ([0] * 40, 0), ([-1, 1] * 6, 0), ([-3, -3, 6], 0),
        ]
        for values, target in window_cases:
            count, longest = oracle_windows(values, target)
            self._check("count", solution.count_target_windows(list(values), target), count, (values, target))
            self._check("longest", solution.longest_target_window(list(values), target), longest,
                        (values, target))
            checked += 2
        self.assertEqual(oracle_windows(REVENUE, 7), (4, (0, 5)))

        at_most_cases = [([2, 1, 5, 1, 1, 1], 3), ([], 3), ([9], 3), ([0, 0, 0], 0), ([4, 4], 8), ([1, 2], -1)]
        for values, target in at_most_cases:
            self._check("at_most", solution.longest_window_at_most(list(values), target),
                        oracle_at_most(values, target), (values, target))
            checked += 1
        with self.assertRaises(ValueError, msg=f"at_most seed {SEED} {([1, -1], 3)!r}"):
            solution.longest_window_at_most([1, -1], 3)
        checked += 1

        gift_cases = [
            (CATALOG, 3500), (CATALOG, 100), ({}, 0), ({"a": 5}, 10), ({"a": 5, "b": 5}, 10),
            ({"a": 50, "b": 10, "c": 50}, 100), ({"a": 3, "b": 3, "c": 7}, 10), ({"a": 0, "b": 0}, 0),
            ({"a": 4, "b": 6, "c": 1, "d": 9}, 10), ({"a": 5, "b": 5, "c": 5}, 10),
        ]
        for catalog, budget in gift_cases:
            got = solution.gift_pair(dict(catalog), budget)
            if not gift_ok(catalog, budget, got):
                self.fail(f"gift seed {SEED} {(catalog, budget)!r}: got {got!r}, "
                          f"want second item of {oracle_gift(catalog, budget)!r}")
            checked += 1
        self.assertEqual(oracle_gift(CATALOG, 3500), ("case", "cable"))
        # The question's example has one valid pair, so it is compared exactly.
        self._check("gift", solution.gift_pair(dict(CATALOG), 3500), ("case", "cable"), (CATALOG, 3500))
        checked += 1

        top_cases = [
            ([[("a", 2), ("b", 1)], [("b", 1), ("c", 5)], [("a", 1)]], 2),
            ([], 3),
            ([[("y", 2), ("x", 2)]], 1),
            ([[("y", 2), ("x", 2)]], 0),
            ([[], [("q", 1)]], 5),
        ]
        for orders, k in top_cases:
            self._check("top_k", solution.top_k_sellers(list(orders), k), oracle_top_k(orders, k), (orders, k))
            checked += 1

        # ---- random small inputs, one family per round ----
        rounds = 0
        while checked < 1500:
            family = rounds % 9
            rounds += 1
            if family == 0:
                catalog = random_catalog(rng)
                cart = random_cart(rng, catalog, allow_error=True)
                want = outcome(oracle_checkout, catalog, {}, cart)
                got = outcome(solution.checkout, dict(catalog), list(cart))
                self._check("checkout", got, want, (catalog, cart))
                checked += 1
            elif family == 1:
                catalog = random_catalog(rng)
                promotions = {name: rng.randint(1, 4) for name in catalog if rng.random() < 0.5}
                if catalog and rng.random() < 0.1:
                    promotions[rng.choice(list(catalog))] = rng.choice([0, -2])
                elif rng.random() < 0.1:
                    promotions["ghost"] = rng.randint(1, 3)
                init_want = outcome(oracle_shop_init, catalog, promotions)
                init_got = outcome(solution.Shop, dict(catalog), dict(promotions))
                kind_got = init_got if init_got[0] == "raises" else ("value", None)
                self._check("shop init", kind_got, init_want, (catalog, promotions))
                checked += 1
                if init_want[0] == "raises":
                    continue
                shop = init_got[1]
                cart = random_cart(rng, catalog, allow_error=True)
                want = outcome(oracle_checkout, catalog, promotions, cart)
                self._check("shop", outcome(shop.checkout, list(cart)), want, (catalog, promotions, cart))
                checked += 1
            elif family == 2:
                catalog = random_catalog(rng)
                promotions = {name: rng.randint(1, 3) for name in catalog if rng.random() < 0.4}
                shop = solution.Shop(dict(catalog), dict(promotions))
                cart = random_cart(rng, catalog, allow_error=True)
                clean = outcome(oracle_checkout, catalog, promotions, cart)[0] == "value"
                if clean and rng.random() < 0.15:
                    percent = rng.randint(101, 150)
                else:
                    percent = rng.randint(0, 100)
                want = outcome(oracle_coupon, catalog, promotions, cart, percent)
                got = outcome(shop.checkout_with_coupon, list(cart), percent)
                self._check("coupon", got, want, (catalog, promotions, cart, percent))
                checked += 1
            elif family == 3:
                for _ in range(3):
                    whole = rng.choice([0, 0, 1, 7, 19, 250, rng.randint(0, 10**6)])
                    digits = "".join(rng.choice("0123456789") for _ in range(rng.randint(0, 5)))
                    if digits and rng.random() < 0.3:
                        digits = digits[:2] + "5" + "0" * rng.randint(0, 2)
                    text = f"{whole}.{digits}" if digits else str(whole)
                    self._check("price", solution.price_to_cents(text), oracle_price_to_cents(text), text)
                    checked += 1
            elif family == 4:
                values = [rng.randint(-5, 5) for _ in range(rng.randint(0, 8))]
                ranged = solution.RevenueRange(list(values))
                for _ in range(4):
                    left = rng.randint(-1, len(values))
                    right = rng.randint(-1, len(values))
                    want = outcome(oracle_range, values, left, right)
                    self._check("range", outcome(ranged.query, left, right), want, (values, left, right))
                    checked += 1
            elif family == 5:
                values = [rng.randint(-9, 9) for _ in range(rng.randint(0, 8))]
                model = ListRevenue(values)
                fenwick = solution.RevenueFenwick(list(values))
                ops = []
                for _ in range(8):
                    n = len(values)
                    if rng.random() < 0.45:
                        op = ("set", rng.randint(0, n), rng.randint(-9, 9))
                        ops.append(op)
                        want = outcome(model.set, op[1], op[2])
                        got = outcome(fenwick.set, op[1], op[2])
                    else:
                        op = ("query", rng.randint(-1, n), rng.randint(-1, n))
                        ops.append(op)
                        want = outcome(model.query, op[1], op[2])
                        got = outcome(fenwick.query, op[1], op[2])
                    self._check("fenwick", got, want, (values, ops))
                    checked += 1
            elif family == 6:
                values = [rng.randint(-3, 3) for _ in range(rng.randint(0, 9))]
                target = rng.randint(-4, 4)
                count, longest = oracle_windows(values, target)
                self._check("count", solution.count_target_windows(list(values), target), count,
                            (values, target))
                self._check("longest", solution.longest_target_window(list(values), target), longest,
                            (values, target))
                checked += 2
            elif family == 7:
                values = [rng.randint(0, 6) for _ in range(rng.randint(0, 9))]
                if values and rng.random() < 0.1:
                    values[rng.randrange(len(values))] = -rng.randint(1, 3)
                target = rng.randint(-1, 15)
                want = outcome(oracle_at_most, values, target)
                got = outcome(solution.longest_window_at_most, list(values), target)
                self._check("at_most", got, want, (values, target))
                checked += 1
                names = rng.sample(ITEM_POOL, rng.randint(0, len(ITEM_POOL)))
                catalog = {name: rng.randint(0, 12) for name in names}
                budget = rng.randint(0, 24)
                got = solution.gift_pair(dict(catalog), budget)
                if not gift_ok(catalog, budget, got):
                    self.fail(f"gift seed {SEED} {(catalog, budget)!r}: got {got!r}, "
                              f"want second item of {oracle_gift(catalog, budget)!r}")
                checked += 1
            else:
                ids = ["a", "b", "c", "d", "e"]
                orders = [[(rng.choice(ids), rng.randint(1, 4)) for _ in range(rng.randint(0, 3))]
                          for _ in range(rng.randint(0, 5))]
                k = rng.randint(0, 6)
                stream = iter([list(cart) for cart in orders]) if rng.random() < 0.5 else [list(c) for c in orders]
                self._check("top_k", solution.top_k_sellers(stream, k), oracle_top_k(orders, k), (orders, k))
                checked += 1

        self.assertGreaterEqual(checked, 500)


if __name__ == "__main__":
    unittest.main()

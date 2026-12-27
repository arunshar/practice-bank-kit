"""Tests for g036 Google Shop. Run: practicebank test g036 --target solution"""

import random
import unittest
from collections import Counter

from solution import (
    RevenueFenwick,
    RevenueRange,
    Shop,
    checkout,
    count_target_windows,
    gift_pair,
    longest_target_window,
    longest_window_at_most,
    price_to_cents,
    top_k_sellers,
)

CATALOG = {"pixel": 50000, "case": 2000, "cable": 1500}
REVENUE = [3, 4, -7, 1, 3, 3, 1, -4]


# ---- brute forces written independently of solution.py ----
def brute_count(arr, t):
    return sum(1 for i in range(len(arr)) for j in range(i, len(arr)) if sum(arr[i:j + 1]) == t)


def brute_longest(arr, t):
    best = None
    for i in range(len(arr)):
        for j in range(i, len(arr)):
            if sum(arr[i:j + 1]) == t and (best is None or j - i > best[1] - best[0]):
                best = (i, j)
    return best


def brute_at_most(arr, t):
    best = 0
    for i in range(len(arr)):
        for j in range(i, len(arr)):
            if sum(arr[i:j + 1]) <= t:
                best = max(best, j - i + 1)
    return best


def brute_paid(qty, k):
    paid = 0
    for unit in range(1, qty + 1):
        if unit % (k + 1) != 0:  # every (k+1)-th unit is free
            paid += 1
    return paid


class TestCheckout(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(checkout(CATALOG, [("pixel", 1), ("case", 2)]), 54000)
        self.assertEqual(checkout(CATALOG, [("cable", 1), ("cable", 2)]), 4500)
        self.assertEqual(checkout(CATALOG, []), 0)

    def test_unknown_item(self):
        with self.assertRaises(KeyError):
            checkout(CATALOG, [("watch", 1)])

    def test_bad_quantity(self):
        with self.assertRaises(ValueError):
            checkout(CATALOG, [("case", 0)])
        with self.assertRaises(ValueError):
            checkout(CATALOG, [("case", -2)])

    def test_large_values(self):
        big = {"x": 10**12}
        self.assertEqual(checkout(big, [("x", 10**6)]), 10**18)

    def test_promotion_examples(self):
        shop = Shop(CATALOG, {"cable": 2})
        self.assertEqual(shop.checkout([("cable", 3)]), 3000)
        self.assertEqual(shop.checkout([("cable", 7)]), 7500)
        self.assertEqual(shop.checkout([("cable", 2), ("cable", 1)]), 3000)  # merged first
        self.assertEqual(shop.checkout([("cable", 1)]), 1500)

    def test_promotion_validation(self):
        with self.assertRaises(KeyError):
            Shop(CATALOG, {"watch": 1})
        with self.assertRaises(ValueError):
            Shop(CATALOG, {"cable": 0})

    def test_promotion_random(self):
        rng = random.Random(36)
        for _ in range(300):
            k = rng.randint(1, 5)
            qty = rng.randint(1, 40)
            shop = Shop({"a": 7}, {"a": k})
            self.assertEqual(shop.checkout([("a", qty)]), 7 * brute_paid(qty, k))

    def test_coupon(self):
        shop = Shop(CATALOG)
        self.assertEqual(shop.checkout_with_coupon([("case", 1)], 10), 1800)
        self.assertEqual(shop.checkout_with_coupon([("case", 1)], 0), 2000)
        self.assertEqual(shop.checkout_with_coupon([("case", 1)], 100), 0)
        # 15 cents * 10% = 1.5 cents, rounds half up to 2 cents off.
        self.assertEqual(Shop({"g": 15}).checkout_with_coupon([("g", 1)], 10), 13)
        with self.assertRaises(ValueError):
            shop.checkout_with_coupon([("case", 1)], 101)

    def test_price_to_cents(self):
        self.assertEqual(price_to_cents("19.99"), 1999)
        self.assertEqual(price_to_cents("0.1"), 10)
        self.assertEqual(price_to_cents("5"), 500)
        self.assertEqual(price_to_cents("0.005"), 1)


class TestRanges(unittest.TestCase):
    def test_examples(self):
        rr = RevenueRange(REVENUE)
        self.assertEqual(rr.query(0, 2), 0)
        self.assertEqual(rr.query(1, 4), 1)
        self.assertEqual(rr.query(5, 5), 3)

    def test_bad_ranges(self):
        rr = RevenueRange(REVENUE)
        for l, r in [(3, 2), (-1, 2), (0, 8)]:
            with self.assertRaises(IndexError):
                rr.query(l, r)
        with self.assertRaises(IndexError):
            RevenueRange([]).query(0, 0)

    def test_fenwick_random(self):
        rng = random.Random(7)
        arr = [rng.randint(-50, 50) for _ in range(60)]
        fw = RevenueFenwick(arr)
        for _ in range(500):
            if rng.random() < 0.4:
                d = rng.randrange(len(arr))
                arr[d] = rng.randint(-50, 50)
                fw.set(d, arr[d])
            else:
                l = rng.randrange(len(arr))
                r = rng.randrange(l, len(arr))
                self.assertEqual(fw.query(l, r), sum(arr[l:r + 1]))
        with self.assertRaises(IndexError):
            fw.set(60, 1)


class TestWindows(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_target_windows(REVENUE, 7), 4)
        self.assertEqual(longest_target_window(REVENUE, 7), (0, 5))

    def test_empty_and_single(self):
        self.assertEqual(count_target_windows([], 0), 0)
        self.assertIsNone(longest_target_window([], 0))
        self.assertEqual(count_target_windows([5], 5), 1)
        self.assertEqual(longest_target_window([5], 5), (0, 0))
        self.assertIsNone(longest_target_window([5], 4))

    def test_ties_and_zeros(self):
        self.assertEqual(count_target_windows([0, 0, 0], 0), 6)
        self.assertEqual(longest_target_window([2, 1, 2], 2), (0, 0))  # earliest start wins

    def test_random_against_brute(self):
        rng = random.Random(2026)
        for _ in range(300):
            arr = [rng.randint(-5, 5) for _ in range(rng.randint(0, 25))]
            t = rng.randint(-6, 6)
            self.assertEqual(count_target_windows(arr, t), brute_count(arr, t))
            self.assertEqual(longest_target_window(arr, t), brute_longest(arr, t))

    def test_at_most(self):
        self.assertEqual(longest_window_at_most([2, 1, 5, 1, 1, 1], 3), 3)
        self.assertEqual(longest_window_at_most([], 3), 0)
        self.assertEqual(longest_window_at_most([9], 3), 0)
        with self.assertRaises(ValueError):
            longest_window_at_most([1, -1], 3)
        rng = random.Random(11)
        for _ in range(300):
            arr = [rng.randint(0, 9) for _ in range(rng.randint(0, 20))]
            t = rng.randint(0, 20)
            self.assertEqual(longest_window_at_most(arr, t), brute_at_most(arr, t))


class TestGiftPairAndTopK(unittest.TestCase):
    def test_gift_examples(self):
        self.assertEqual(gift_pair(CATALOG, 3500), ("case", "cable"))
        self.assertIsNone(gift_pair(CATALOG, 100))
        self.assertIsNone(gift_pair({}, 0))
        self.assertIsNone(gift_pair({"a": 5}, 10))  # one item cannot pair with itself
        self.assertEqual(gift_pair({"a": 5, "b": 5}, 10), ("a", "b"))

    def test_gift_random(self):
        rng = random.Random(99)
        for _ in range(300):
            cat = {f"i{n}": rng.randint(0, 30) for n in range(rng.randint(0, 12))}
            b = rng.randint(0, 60)
            got = gift_pair(cat, b)
            items = list(cat)
            exists = any(cat[x] + cat[y] == b for a, x in enumerate(items) for y in items[a + 1:])
            if got is None:
                self.assertFalse(exists)
            else:
                self.assertNotEqual(got[0], got[1])
                self.assertEqual(cat[got[0]] + cat[got[1]], b)

    def test_top_k(self):
        orders = [[("a", 2), ("b", 1)], [("b", 1), ("c", 5)], [("a", 1)]]
        self.assertEqual(top_k_sellers(orders, 2), [("c", 5), ("a", 3)])
        self.assertEqual(top_k_sellers([], 3), [])
        tie = [[("y", 2), ("x", 2)]]
        self.assertEqual(top_k_sellers(tie, 1), [("x", 2)])
        rng = random.Random(5)
        orders = [[(f"i{rng.randint(0, 9)}", rng.randint(1, 4)) for _ in range(3)] for _ in range(50)]
        c = Counter()
        for cart in orders:
            for it, q in cart:
                c[it] += q
        expected = sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:4]
        self.assertEqual(top_k_sellers(orders, 4), expected)


class TestAdversarial(unittest.TestCase):
    def test_all_zero_revenue_target_zero(self):
        n = 2000
        zeros = [0] * n
        self.assertEqual(count_target_windows(zeros, 0), n * (n + 1) // 2)
        self.assertEqual(longest_target_window(zeros, 0), (0, n - 1))

    def test_longest_tie_prefers_earliest_start(self):
        self.assertEqual(longest_target_window([5, 0, 5], 5), (0, 1))
        self.assertEqual(longest_target_window([1, 2, 3], 7), None)

    def test_gift_pair_half_budget_needs_two_items(self):
        self.assertIsNone(gift_pair({"a": 50}, 100))
        self.assertEqual(gift_pair({"a": 50, "b": 10, "c": 50}, 100), ("a", "c"))

    def test_promotion_k_one_and_merge(self):
        shop = Shop({"x": 100}, {"x": 1})
        self.assertEqual(shop.checkout([("x", 1), ("x", 1), ("x", 1)]), 200)
        self.assertEqual(shop.checkout([("x", 10**6)]), 100 * 500000)

    def test_coupon_half_up_exact(self):
        shop = Shop({"y": 5})
        self.assertEqual(shop.checkout_with_coupon([("y", 1)], 10), 4)  # 0.5 cent rounds up to 1
        self.assertEqual(shop.checkout_with_coupon([("y", 1)], 100), 0)

    def test_fenwick_matches_prefix_after_updates(self):
        import random
        rng = random.Random(3636)
        vals = [rng.randint(-50, 50) for _ in range(300)]
        fw = RevenueFenwick(vals)
        for _ in range(500):
            d = rng.randrange(300)
            vals[d] = rng.randint(-50, 50)
            fw.set(d, vals[d])
            l = rng.randrange(300)
            r = rng.randrange(l, 300)
            self.assertEqual(fw.query(l, r), sum(vals[l:r + 1]))


if __name__ == "__main__":
    unittest.main()

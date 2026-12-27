"""Tests for m054. They import only from the module `solution`."""
import random
import time
import unittest

from solution import DEFAULT_WAREHOUSE, Inventory


class NaiveInventory:
    """Brute force: one flat list of batches, scanned once for every unit that leaves."""

    def __init__(self, by_arrival=False):
        self.by_arrival = by_arrival
        self.rows = []      # [warehouse, item, expiry or None, arrival, quantity]
        self.moves = []     # every accepted (item, quantity)
        self.now = 0
        self.arrivals = 0

    def live(self, item, wh):
        return [r for r in self.rows
                if r[0] == wh and r[1] == item and r[4] > 0 and (r[2] is None or r[2] > self.now)]

    def order(self, row):
        if self.by_arrival:
            return (row[3],)
        return (row[2] is None, row[2] or 0, row[3])

    def set_time(self, now):
        self.now = now

    def add_stock_with_expiry(self, item, quantity, expires_at, wh):
        if expires_at is not None and expires_at <= self.now:
            return None
        self.arrivals += 1
        self.rows.append([wh, item, expires_at, self.arrivals, quantity])
        self.moves.append((item, quantity))
        return self.get_quantity(item, wh)

    def add_stock(self, item, quantity, wh):
        return self.add_stock_with_expiry(item, quantity, None, wh)

    def pull(self, item, quantity, wh):
        units = []
        for _ in range(quantity):
            row = min(self.live(item, wh), key=self.order)
            row[4] -= 1
            units.append((row[2], row[3]))
        return units

    def remove_stock(self, item, quantity, wh):
        if self.get_quantity(item, wh) < quantity:
            return None
        self.pull(item, quantity, wh)
        self.moves.append((item, quantity))
        return self.get_quantity(item, wh)

    def get_quantity(self, item, wh):
        return sum(r[4] for r in self.live(item, wh))

    def get_batches(self, item, wh):
        merged = {}
        for r in sorted(self.live(item, wh), key=self.order):
            key = r[3] if self.by_arrival else r[2]
            merged.setdefault(key, [r[2], 0])[1] += r[4]
        return [tuple(pair) for pair in merged.values()]

    def top_items(self, n):
        totals = {}
        for item, quantity in self.moves:
            totals[item] = totals.get(item, 0) + quantity
        return sorted(totals.items(), key=lambda p: (-p[1], p[0]))[:n]

    def transfer(self, src, dst, item, quantity):
        if src == dst or self.get_quantity(item, src) < quantity:
            return False
        for expiry, arrival in self.pull(item, quantity, src):
            self.rows.append([dst, item, expiry, arrival, 1])
        return True


class ExampleTests(unittest.TestCase):
    def test_example_1_levels_1_and_2(self):
        inv = Inventory()
        self.assertEqual(inv.add_stock("bolt", 10), 10)
        self.assertEqual(inv.remove_stock("bolt", 4), 6)
        self.assertIsNone(inv.remove_stock("bolt", 7))
        self.assertEqual(inv.get_quantity("bolt"), 6)
        self.assertEqual(inv.get_quantity("nut"), 0)
        self.assertEqual(inv.add_stock("nut", 14), 14)
        self.assertEqual(inv.add_stock("cap", 20), 20)
        self.assertEqual(inv.top_items(2), [("cap", 20), ("bolt", 14)])
        self.assertEqual(inv.top_items(9), [("cap", 20), ("bolt", 14), ("nut", 14)])

    def test_example_2_level_3(self):
        inv = Inventory()
        self.assertEqual(inv.add_stock("milk", 5), 5)
        self.assertEqual(inv.add_stock_with_expiry("milk", 4, 20), 9)
        self.assertEqual(inv.add_stock_with_expiry("milk", 3, 10), 12)
        self.assertEqual(inv.remove_stock("milk", 5), 7)
        self.assertEqual(inv.get_batches("milk"), [(20, 2), (None, 5)])
        inv.set_time(19)
        self.assertEqual(inv.get_quantity("milk"), 7)
        inv.set_time(20)
        self.assertEqual(inv.get_quantity("milk"), 5)
        self.assertIsNone(inv.add_stock_with_expiry("milk", 1, 20))
        self.assertEqual(inv.top_items(1), [("milk", 17)])

    def test_example_3_level_4(self):
        inv = Inventory()
        self.assertEqual(inv.add_stock_with_expiry("milk", 3, 10, "east"), 3)
        self.assertEqual(inv.add_stock_with_expiry("milk", 4, 20, "east"), 7)
        self.assertEqual(inv.add_stock_with_expiry("milk", 2, 15, "west"), 2)
        self.assertTrue(inv.transfer("east", "west", "milk", 5))
        self.assertEqual(inv.get_batches("milk", "east"), [(20, 2)])
        self.assertEqual(inv.get_batches("milk", "west"), [(10, 3), (15, 2), (20, 2)])
        self.assertFalse(inv.transfer("east", "west", "milk", 3))
        inv.set_time(10)
        self.assertEqual(inv.get_quantity("milk", "west"), 4)
        self.assertEqual(inv.top_items(1), [("milk", 9)])

    def test_example_4_arrival_order(self):
        for by_arrival, left in ((False, 5), (True, 2)):
            inv = Inventory(by_arrival=by_arrival)
            self.assertEqual(inv.add_stock_with_expiry("milk", 5, 20), 5)
            self.assertEqual(inv.add_stock_with_expiry("milk", 3, 10), 8)
            self.assertEqual(inv.remove_stock("milk", 3), 5)
            inv.set_time(10)
            self.assertEqual(inv.get_quantity("milk"), left)


class BothOrders(unittest.TestCase):
    """Rules that hold for both removal orders."""

    def each(self):
        for by_arrival in (False, True):
            with self.subTest(by_arrival=by_arrival):
                yield Inventory(by_arrival=by_arrival)

    def test_remove_everything_then_refill(self):
        for inv in self.each():
            inv.add_stock("a", 3)
            self.assertEqual(inv.remove_stock("a", 3), 0)
            self.assertEqual(inv.get_batches("a"), [])
            self.assertIsNone(inv.remove_stock("a", 1))
            self.assertEqual(inv.add_stock("a", 2), 2)
            self.assertEqual(inv.top_items(1), [("a", 8)])

    def test_unknown_names_leave_no_trace(self):
        for inv in self.each():
            self.assertEqual(inv.get_quantity("a", "x"), 0)
            self.assertEqual(inv.get_batches("a", "x"), [])
            self.assertIsNone(inv.remove_stock("a", 1, "x"))
            self.assertFalse(inv.transfer("x", "y", "a", 1))
            self.assertEqual(inv.top_items(5), [])

    def test_failed_calls_change_nothing(self):
        for inv in self.each():
            inv.add_stock_with_expiry("a", 2, 5)
            inv.add_stock_with_expiry("a", 2, 7)
            before = inv.get_batches("a")
            self.assertIsNone(inv.remove_stock("a", 5))
            self.assertFalse(inv.transfer(DEFAULT_WAREHOUSE, "x", "a", 5))
            self.assertFalse(inv.transfer(DEFAULT_WAREHOUSE, DEFAULT_WAREHOUSE, "a", 1))
            self.assertIsNone(inv.add_stock_with_expiry("a", 1, 0))
            self.assertIsNone(inv.add_stock_with_expiry("a", 1, -3))
            self.assertEqual(inv.get_batches("a"), before)
            self.assertEqual(inv.get_quantity("a", "x"), 0)
            self.assertEqual(inv.top_items(1), [("a", 4)])

    def test_expiry_boundary_for_every_reader(self):
        def fresh(by_arrival, now):
            inv = Inventory(by_arrival=by_arrival)
            inv.add_stock_with_expiry("a", 2, 5)
            inv.set_time(now)
            return inv

        for by_arrival in (False, True):
            with self.subTest(by_arrival=by_arrival):
                self.assertEqual(fresh(by_arrival, 4).get_batches("a"), [(5, 2)])
                self.assertEqual(fresh(by_arrival, 5).get_batches("a"), [])
                self.assertEqual(fresh(by_arrival, 4).remove_stock("a", 2), 0)
                self.assertIsNone(fresh(by_arrival, 5).remove_stock("a", 1))
                self.assertTrue(fresh(by_arrival, 4).transfer("main", "x", "a", 2))
                self.assertFalse(fresh(by_arrival, 5).transfer("main", "x", "a", 1))
                self.assertEqual(fresh(by_arrival, 5).add_stock("a", 1), 1)

    def test_shortest_possible_life(self):
        for inv in self.each():
            inv.set_time(5)
            self.assertIsNone(inv.add_stock_with_expiry("a", 1, 5))
            self.assertEqual(inv.add_stock_with_expiry("a", 1, 6), 1)
            inv.set_time(6)
            self.assertEqual(inv.get_quantity("a"), 0)

    def test_expired_units_stay_in_the_movement_total(self):
        for inv in self.each():
            inv.add_stock_with_expiry("a", 4, 5)
            inv.set_time(9)
            self.assertEqual(inv.get_quantity("a"), 0)
            self.assertEqual(inv.top_items(3), [("a", 4)])

    def test_round_trip_keeps_order_and_expiry(self):
        for inv in self.each():
            inv.add_stock_with_expiry("a", 2, 5)
            inv.add_stock_with_expiry("a", 2, 7)
            before = inv.get_batches("a")
            for _ in range(3):
                self.assertTrue(inv.transfer("main", "x", "a", 3))
                self.assertTrue(inv.transfer("x", "main", "a", 3))
            self.assertEqual(inv.get_batches("a"), before)
            self.assertEqual(inv.get_batches("a", "x"), [])
            self.assertEqual(inv.remove_stock("a", 2), 2)
            inv.set_time(5)
            self.assertEqual(inv.get_quantity("a"), 2)

    def test_returned_batch_expires_only_once(self):
        # A full trip away and back can leave old bookkeeping for the same batch.
        for inv in self.each():
            inv.add_stock("a", 4)
            inv.add_stock_with_expiry("a", 2, 5)
            for _ in range(3):
                self.assertTrue(inv.transfer("main", "x", "a", 6))
                self.assertTrue(inv.transfer("x", "main", "a", 6))
            inv.set_time(5)
            self.assertEqual(inv.get_quantity("a"), 4)
            self.assertEqual(inv.get_quantity("a", "x"), 0)
            self.assertEqual(inv.remove_stock("a", 4), 0)
            self.assertIsNone(inv.remove_stock("a", 1))

    def test_huge_expiry_still_leaves_before_units_without_one(self):
        inv = Inventory()
        inv.add_stock("a", 1)
        inv.add_stock_with_expiry("a", 1, 10 ** 400)
        self.assertEqual(inv.get_batches("a"), [(10 ** 400, 1), (None, 1)])
        self.assertTrue(inv.transfer("main", "x", "a", 1))
        self.assertEqual(inv.get_batches("a", "x"), [(10 ** 400, 1)])

    def test_expired_target_batches_do_not_count_after_a_transfer(self):
        for inv in self.each():
            inv.add_stock_with_expiry("a", 3, 5, "x")
            inv.add_stock_with_expiry("a", 2, 9)
            inv.set_time(5)
            self.assertTrue(inv.transfer("main", "x", "a", 1))
            self.assertEqual(inv.get_batches("a", "x"), [(9, 1)])
            self.assertIsNone(inv.remove_stock("a", 2, "x"))

    def test_warehouses_and_items_are_separate(self):
        for inv in self.each():
            inv.add_stock("a", 1, "x")
            inv.add_stock("a", 2, "y")
            inv.add_stock("b", 4, "x")
            self.assertEqual(inv.get_quantity("a"), 0)
            self.assertEqual(inv.get_quantity("a", "x"), 1)
            self.assertIsNone(inv.remove_stock("a", 2, "x"))
            self.assertEqual(inv.top_items(2), [("b", 4), ("a", 3)])

    def test_top_items_sizes_and_ties(self):
        for inv in self.each():
            for name in ("b", "a10", "a2", "B"):
                inv.add_stock(name, 1)
            self.assertEqual(inv.top_items(0), [])
            self.assertEqual([p[0] for p in inv.top_items(4)], ["B", "a10", "a2", "b"])

    def test_bad_arguments_raise_and_change_nothing(self):
        for inv in self.each():
            inv.add_stock("a", 5)
            inv.set_time(3)
            for bad in (0, -1, 1.5, "1", True, None):
                calls = [
                    lambda: inv.add_stock("a", bad),
                    lambda: inv.remove_stock("a", bad),
                    lambda: inv.add_stock_with_expiry("a", bad, 9),
                    lambda: inv.transfer("main", "x", "a", bad),
                ]
                for call in calls:
                    self.assertRaises(ValueError, call)
            for bad in ("", None, 7):
                calls = [
                    lambda: inv.add_stock(bad, 1),
                    lambda: inv.add_stock("a", 1, bad),
                    lambda: inv.add_stock_with_expiry(bad, 1, 9),
                    lambda: inv.add_stock_with_expiry("a", 1, 9, bad),
                    lambda: inv.add_stock_with_expiry(bad, 1, 0),
                    lambda: inv.remove_stock(bad, 1),
                    lambda: inv.get_quantity(bad),
                    lambda: inv.get_batches("a", bad),
                    lambda: inv.transfer(bad, "x", "a", 1),
                    lambda: inv.transfer("main", bad, "a", 1),
                    lambda: inv.transfer("main", "x", bad, 1),
                ]
                for call in calls:
                    self.assertRaises(ValueError, call)
            for bad in (2, -1, 4.0, True, None):
                self.assertRaises(ValueError, inv.set_time, bad)
            for bad in (-1, 1.0, None, True):
                self.assertRaises(ValueError, inv.top_items, bad)
            for bad in (9.5, None, "9", True):
                self.assertRaises(ValueError, inv.add_stock_with_expiry, "a", 1, bad)
            inv.set_time(3)  # the same time is allowed
            self.assertEqual(inv.get_batches("a"), [(None, 5)])
            self.assertEqual(inv.top_items(5), [("a", 5)])


class OrderTests(unittest.TestCase):
    def test_equal_expiry_forms_one_batch(self):
        inv = Inventory()
        inv.add_stock_with_expiry("a", 2, 5)
        inv.add_stock_with_expiry("a", 3, 5)
        inv.add_stock("a", 1)
        inv.add_stock("a", 1)
        self.assertEqual(inv.get_batches("a"), [(5, 5), (None, 2)])

    def test_arrival_order_keeps_each_addition(self):
        inv = Inventory(by_arrival=True)
        inv.add_stock("a", 1)
        inv.add_stock_with_expiry("a", 2, 5)
        inv.add_stock_with_expiry("a", 3, 5)
        self.assertEqual(inv.get_batches("a"), [(None, 1), (5, 2), (5, 3)])
        self.assertEqual(inv.remove_stock("a", 2), 4)
        self.assertEqual(inv.get_batches("a"), [(5, 1), (5, 3)])

    def test_arrival_order_survives_a_transfer(self):
        inv = Inventory(by_arrival=True)
        inv.add_stock_with_expiry("a", 1, 30, "x")   # the oldest
        inv.add_stock_with_expiry("a", 1, 20, "y")
        inv.transfer("x", "y", "a", 1)
        self.assertEqual(inv.get_batches("a", "y"), [(30, 1), (20, 1)])

    def test_arrival_order_skips_an_expired_batch(self):
        inv = Inventory(by_arrival=True)
        inv.add_stock_with_expiry("a", 2, 5)
        inv.add_stock("a", 3)
        inv.set_time(5)
        self.assertEqual(inv.remove_stock("a", 1), 2)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(54)
        items, houses = ["a", "b", "c"], ["main", "x", "y"]
        for case in range(300):
            by_arrival = case % 2 == 1
            fast, slow = Inventory(by_arrival=by_arrival), NaiveInventory(by_arrival)
            now = 0
            for step in range(60):
                item, wh, other = rng.choice(items), rng.choice(houses), rng.choice(houses)
                quantity = rng.randint(1, 6)
                call = rng.choice(["add", "expiry", "expiry", "remove", "remove",
                                   "transfer", "transfer", "time", "top"])
                if call == "time":
                    now += rng.randint(0, 3)
                    fast.set_time(now)
                    slow.set_time(now)
                    continue
                name, args = {
                    "add": ("add_stock", (item, quantity, wh)),
                    "expiry": ("add_stock_with_expiry",
                               (item, quantity, now + rng.randint(0, 9), wh)),
                    "remove": ("remove_stock", (item, quantity, wh)),
                    "transfer": ("transfer", (wh, other, item, quantity)),
                    "top": ("top_items", (rng.randint(0, 4),)),
                }[call]
                self.assertEqual(getattr(fast, name)(*args), getattr(slow, name)(*args),
                                 (case, step, name, args))
                self.assertEqual(fast.get_quantity(item, wh), slow.get_quantity(item, wh))
                if step % 5 == 0:
                    for house in houses:
                        self.assertEqual(fast.get_batches(item, house),
                                         slow.get_batches(item, house), (case, step))

    def test_many_batches_finish_quickly(self):
        size = 40_000
        expiries = list(range(1, size + 1))
        random.Random(7).shuffle(expiries)
        for by_arrival in (False, True):
            with self.subTest(by_arrival=by_arrival):
                start = time.perf_counter()
                inv = Inventory(by_arrival=by_arrival)
                for expiry in expiries:
                    inv.add_stock_with_expiry("a", 1, expiry)
                for left in range(size - 1, size // 2 - 1, -1):
                    self.assertEqual(inv.remove_stock("a", 1), left)
                self.assertTrue(inv.transfer("main", "x", "a", size // 2))
                self.assertEqual(inv.get_quantity("a", "x"), size // 2)
                self.assertLess(time.perf_counter() - start, 4.0)


if __name__ == "__main__":
    unittest.main()

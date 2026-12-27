import math
import random
import unittest
from itertools import combinations, permutations

from solution import MAX_ROUTE_ITEMS, FoodDeliverySystem

RESTAURANTS = [(1, 4.5, 6.8), (2, 3.11, 8.89), (3, 34.5, 6.2), (4, 21.4, 7.23)]
MENU = [
    (1, "Burger", 8), (1, "Pizza", 10), (2, "Burger", 6), (2, "Sushi", 15),
    (3, "Burger", 9), (3, "Pizza", 7), (4, "Sushi", 12),
]
ORDERS = [
    (1, 101, 10.0, 1), (1, 102, 5.0, 1), (2, 101, 30.0, 3),
    (3, 103, 20.0, 5), (4, 101, 15.0, 8),
]


def sample():
    system = FoodDeliverySystem(3.0, 1.5, RESTAURANTS, MENU)
    system.load_orders(ORDERS)
    return system


def line_system():
    """User at the origin, restaurants on the x axis."""
    system = FoodDeliverySystem(0, 0, [(1, 1, 0), (2, 2, 0), (3, -5, 0)], [])
    system.add_menu_item(1, "a", 1)
    system.add_menu_item(2, "b", 1)
    system.add_menu_item(3, "a", 1)
    system.add_menu_item(3, "b", 1)
    return system


class SourceExamples(unittest.TestCase):
    def test_level_1(self):
        s = sample()
        self.assertEqual(s.find_cheapest("Burger"), (2, 6))
        self.assertEqual(s.find_cheapest("Sushi"), (4, 12))
        self.assertIsNone(s.find_cheapest("Taco"))
        self.assertIsNone(s.find_nearest("Taco"))
        rid, distance = s.find_nearest("Burger")
        self.assertEqual(rid, 1)
        self.assertAlmostEqual(distance, math.sqrt(1.5**2 + 5.3**2))
        self.assertEqual(s.find_nearest("Sushi")[0], 2)

    def test_level_2(self):
        s = sample()
        count, revenue, average = s.get_order_analytics(1, 5)
        self.assertEqual((count, revenue, round(average, 2)), (3, 65.0, 21.67))
        self.assertEqual(average, 65 / 3)
        self.assertEqual(s.get_order_analytics(10, 20), (0, 0.0, 0.0))

    def test_levels_3_and_4(self):
        s = sample()
        self.assertEqual(s.top_k_orders(1, 8, 2), [(2, 30.0), (3, 20.0)])
        self.assertEqual(s.top_k_items(1, 8, 2), [(101, 55.0), (103, 20.0)])


class Edges(unittest.TestCase):
    def test_range_ends_are_included(self):
        s = sample()
        self.assertEqual(s.get_order_analytics(3, 3), (1, 30.0, 30.0))
        self.assertEqual(s.get_order_analytics(8, 9), (1, 15.0, 15.0))
        self.assertEqual(s.top_k_items(5, 5, 9), [(103, 20.0)])
        self.assertEqual(s.top_k_orders(0, 1, 9), [(1, 15.0)])

    def test_reversed_range_and_k(self):
        s = sample()
        self.assertEqual(s.get_order_analytics(5, 1), (0, 0.0, 0.0))
        self.assertEqual(s.top_k_orders(5, 1, 3), [])
        self.assertEqual(s.top_k_items(5, 1, 3), [])
        self.assertEqual(s.top_k_orders(1, 8, 0), [])
        self.assertEqual(s.top_k_items(1, 8, 0), [])
        self.assertEqual(len(s.top_k_orders(1, 8, 99)), 4)
        with self.assertRaises(ValueError):
            s.top_k_orders(1, 8, -1)
        with self.assertRaises(ValueError):
            s.top_k_items(1, 8, -1)

    def test_queries_before_any_order(self):
        s = FoodDeliverySystem(0, 0)
        self.assertEqual(s.get_order_analytics(0, 9), (0, 0.0, 0.0))
        self.assertEqual(s.top_k_orders(0, 9, 2), [])
        self.assertEqual(s.top_k_items(0, 9, 2), [])

    def test_ties_go_to_the_smaller_id(self):
        s = FoodDeliverySystem(0, 0, [(9, 3, 4), (2, 4, 3)], [(9, "x", 5), (2, "x", 5)])
        self.assertEqual(s.find_cheapest("x"), (2, 5.0))
        self.assertEqual(s.find_nearest("x"), (2, 5.0))
        s.load_orders([(7, 30, 1.0, 1), (3, 40, 1.0, 1), (5, 20, 1.0, 1)])
        self.assertEqual(s.top_k_orders(1, 1, 2), [(3, 1.0), (5, 1.0)])
        self.assertEqual(s.top_k_items(1, 1, 2), [(20, 1.0), (30, 1.0)])

    def test_cents_add_exactly(self):
        s = FoodDeliverySystem(0, 0)
        s.load_orders([(2, 1, 0.1, 1), (2, 1, 0.2, 1), (1, 2, 0.3, 1)])
        self.assertEqual(s.top_k_orders(1, 1, 2), [(1, 0.3), (2, 0.3)])
        self.assertEqual(s.get_order_analytics(1, 1), (2, 0.6, 0.3))

    def test_reload_replaces_and_bad_load_keeps_old(self):
        s = sample()
        for bad in ([(9, 1, 1.0, 1), (9, 1, 1.0, 2)], [(9, 1, -1.0, 1)],
                    [(9, 1, 1.005, 1)], [(9, 1, float("nan"), 1)]):
            with self.assertRaises(ValueError):
                s.load_orders(bad)
        self.assertEqual(s.get_order_analytics(1, 8)[0], 4)
        s.load_orders([(9, 1, 2.0, 1)])
        self.assertEqual(s.get_order_analytics(1, 8), (1, 2.0, 2.0))

    def test_bad_registration(self):
        for restaurants, menu in (
            ([(1, 0, 0), (1, 1, 1)], []),
            ([(1, 0, 0)], [(2, "x", 1)]),
            ([(1, 0, 0)], [(1, "x", -1)]),
            ([(1, float("inf"), 0)], []),
        ):
            with self.assertRaises(ValueError):
                FoodDeliverySystem(0, 0, restaurants, menu)
        with self.assertRaises(ValueError):
            FoodDeliverySystem(float("nan"), 0)

    def test_repeated_offer_keeps_lower_price(self):
        s = FoodDeliverySystem(0, 0, [(1, 1, 0)], [(1, "x", 5), (1, "x", 9)])
        self.assertEqual(s.find_cheapest("x"), (1, 5.0))
        self.assertEqual(s.best_basket(5, {"x": 1}), (1, 5.0, ["x"]))


class Variants(unittest.TestCase):
    def test_registration_by_calls(self):
        s = sample()
        s.get_order_analytics(1, 8)  # query once, then change the data
        s.add_restaurant(5, 3.0, 1.5)
        s.add_menu_item(5, "Burger", 1)
        self.assertEqual(s.find_cheapest("Burger"), (5, 1.0))
        self.assertEqual(s.find_nearest("Burger"), (5, 0.0))
        s.add_order(5, [(102, 40.0), (102, 1.0)], 2)
        self.assertEqual(s.top_k_orders(1, 8, 1), [(5, 41.0)])
        self.assertEqual(s.top_k_items(1, 8, 1), [(101, 55.0)])
        self.assertEqual(s.get_order_analytics(2, 2), (1, 41.0, 41.0))
        for order_id, lines in ((5, [(1, 1.0)]), (6, []), (6, [(1, -2.0)])):
            with self.assertRaises(ValueError):
                s.add_order(order_id, lines, 2)
        self.assertEqual(s.get_order_analytics(1, 8)[0], 5)

    def test_average_price(self):
        s = FoodDeliverySystem(0, 0)
        self.assertIsNone(s.get_average_price("x", 0, 9))
        for price, time in ((6, 5), (2, 1), (4, 3), (8, 3)):
            s.record_price("x", price, time)
        self.assertEqual(s.get_average_price("x", 3, 5), 6.0)
        self.assertEqual(s.get_average_price("x", 1, 1), 2.0)
        self.assertIsNone(s.get_average_price("x", 2, 2))
        self.assertIsNone(s.get_average_price("x", 5, 1))
        s.record_price("x", 10, 2)
        self.assertEqual(s.get_average_price("x", 2, 2), 10.0)

    def test_route(self):
        s = line_system()
        self.assertEqual(s.shortest_route(["a", "b"]), s.shortest_route(["b", "a", "a"]))
        length, stops = s.shortest_route(["a", "b"])
        self.assertEqual((length, sorted(stops)), (4.0, [1, 2]))
        self.assertEqual(s.shortest_route(["a", "b"], courier=(-5, 0)), (5.0, [3]))
        self.assertEqual(s.shortest_route([]), (0.0, []))
        self.assertEqual(s.shortest_route([], courier=(3, 4)), (5.0, []))
        self.assertIsNone(s.shortest_route(["a", "zzz"]))
        with self.assertRaises(ValueError):
            s.shortest_route([str(i) for i in range(MAX_ROUTE_ITEMS + 1)])
        self.assertIsNone(s.shortest_route([str(i) for i in range(MAX_ROUTE_ITEMS)]))

    def test_basket(self):
        s = FoodDeliverySystem(0, 0, [(1, 0, 0)],
                               [(1, "a", 11), (1, "b", 10), (1, "c", 10), (1, "f", 0)])
        values = {"a": 12, "b": 10, "c": 10, "unsold": 99}
        self.assertEqual(s.best_basket(20, values), (20, 20.0, ["b", "c"]))
        self.assertEqual(s.ratio_basket(20, values), (12, 11.0, ["a"]))
        self.assertEqual(s.best_basket(11, values), (12, 11.0, ["a"]))
        self.assertEqual(s.best_basket(0, {"a": 1, "f": 3}), (3, 0.0, ["f"]))
        self.assertEqual(s.ratio_basket(0, {"a": 1, "f": 3}), (3, 0.0, ["f"]))
        self.assertEqual(s.best_basket(20, {"a": 0}), (0, 0.0, []))
        # Equal value: the cheaper basket wins.
        self.assertEqual(s.best_basket(20, {"a": 5, "b": 5}), (5, 10.0, ["b"]))
        for bad_budget, bad_values in ((-1, {}), (1, {"a": -1}), (1, {"a": 1.5})):
            with self.assertRaises(ValueError):
                s.best_basket(bad_budget, bad_values)
            with self.assertRaises(ValueError):
                s.ratio_basket(bad_budget, bad_values)


class Randomized(unittest.TestCase):
    def test_against_plain_scans(self):
        rng = random.Random(33)
        for _ in range(400):
            places = {r: (rng.randint(-3, 3), rng.randint(-3, 3))
                      for r in rng.sample(range(20), rng.randint(1, 5))}
            names = ["a", "b", "c", "d"]
            menu = [(rng.choice(list(places)), rng.choice(names), rng.randint(0, 9))
                    for _ in range(rng.randint(0, 12))]
            system = FoodDeliverySystem(0, 0, [(r, *p) for r, p in places.items()], menu)
            for name in names:
                offers = [(p, r) for r, n, p in menu if n == name]
                near = [(math.dist((0, 0), places[r]), r) for _, r in offers]
                self.assertEqual(system.find_cheapest(name),
                                 min(offers)[::-1] if offers else None)
                self.assertEqual(system.find_nearest(name),
                                 min(near)[::-1] if near else None)
            self.check_orders(system, rng)
            self.check_route(system, rng, places, menu)
            self.check_basket(system, rng, menu, names)

    def check_orders(self, system, rng):
        times = {o: rng.randint(0, 9) for o in range(rng.randint(0, 8))}
        rows = [(o, rng.randint(1, 4), rng.randint(0, 5), t)
                for o, t in times.items() for _ in range(rng.randint(1, 3))]
        rng.shuffle(rows)
        system.load_orders(rows)
        start, end, k = rng.randint(0, 9), rng.randint(0, 9), rng.randint(0, 5)
        inside = [row for row in rows if start <= row[3] <= end]
        orders, items = {}, {}
        for order_id, item_id, price, _ in inside:
            orders[order_id] = orders.get(order_id, 0) + price
            items[item_id] = items.get(item_id, 0) + price
        total = sum(orders.values())
        expected = (len(orders), total, total / len(orders)) if orders else (0, 0, 0)
        self.assertEqual(system.get_order_analytics(start, end), expected)

        def rank(table):
            return sorted(table.items(), key=lambda p: (-p[1], p[0]))[:k]

        self.assertEqual(system.top_k_orders(start, end, k), rank(orders))
        self.assertEqual(system.top_k_items(start, end, k), rank(items))

    def check_route(self, system, rng, places, menu):
        wanted = rng.sample(["a", "b", "c", "d"], rng.randint(1, 3))
        courier = (rng.randint(-3, 3), rng.randint(-3, 3))
        sells = {}
        for r, name, _ in menu:
            sells.setdefault(r, set()).add(name)

        def length(order):
            points = [courier, *(places[r] for r in order), (0, 0)]
            return sum(math.dist(p, q) for p, q in zip(points, points[1:]))

        lengths = [
            length(order)
            for size in range(1, len(places) + 1)
            for order in permutations(places, size)
            if set(wanted) <= set().union(*(sells.get(r, set()) for r in order))
        ]
        result = system.shortest_route(wanted, courier)
        if not lengths:
            self.assertIsNone(result)
            return
        got, stops = result
        self.assertAlmostEqual(got, min(lengths))
        self.assertAlmostEqual(got, length(stops))
        self.assertLessEqual(set(wanted), set().union(*(sells[r] for r in stops)))

    def check_basket(self, system, rng, menu, names):
        values = {name: rng.randint(0, 6) for name in names}
        price = {}
        for _, name, p in menu:
            price[name] = min(p, price.get(name, p))
        budget = rng.randint(0, 25)
        best = (0, 0)  # (value, -cost)
        for size in range(len(price) + 1):
            for chosen in combinations(price, size):
                cost = sum(price[n] for n in chosen)
                if cost <= budget:
                    best = max(best, (sum(values[n] for n in chosen), -cost))
        for method in (system.best_basket, system.ratio_basket):
            value, cost, chosen = method(budget, values)
            self.assertEqual(value, sum(values[n] for n in chosen))
            self.assertEqual(cost, sum(price[n] for n in chosen))
            self.assertEqual(len(chosen), len(set(chosen)))
            self.assertLessEqual(cost, budget)
            self.assertLessEqual(value, best[0])
        value, cost, _ = system.best_basket(budget, values)
        self.assertEqual((value, -cost), best)


class Adversarial(unittest.TestCase):
    def test_large_two_decimal_amounts(self):
        s = FoodDeliverySystem(0, 0, [(1, 0, 0)], [(1, "x", 1234567890.12)])
        self.assertEqual(s.find_cheapest("x"), (1, 1234567890.12))
        s.load_orders([(1, 1, 1234567890.12, 0)])
        self.assertEqual(s.top_k_orders(0, 0, 1), [(1, 1234567890.12)])
        for bad in (1234567890.125, 0.001, 1e308):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                s.add_menu_item(1, "y", bad)
        self.assertIsNone(s.find_cheapest("y"))

    def test_zero_and_negative_ids_and_times(self):
        s = FoodDeliverySystem(0, 0, [(0, 1, 0), (-1, -1, 0)],
                               [(0, "caf\u00e9", 0), (-1, "caf\u00e9", 0)])
        self.assertEqual(s.find_cheapest("caf\u00e9"), (-1, 0.0))
        self.assertEqual(s.find_nearest("caf\u00e9"), (-1, 1.0))
        self.assertIsNone(s.find_cheapest("cafe\u0301"))  # names match exactly
        s.load_orders([(0, 0, 0, -5), (-2, -1, 0, -5)])
        self.assertEqual(s.top_k_orders(-5, -5, 5), [(-2, 0.0), (0, 0.0)])
        self.assertEqual(s.top_k_items(-9, 0, 5), [(-1, 0.0), (0, 0.0)])
        self.assertEqual(s.get_order_analytics(-4, 9), (0, 0.0, 0.0))


if __name__ == "__main__":
    unittest.main()

import random
import sqlite3
import unittest
from collections import Counter, defaultdict
from datetime import date, timedelta

from solution import (
    SCHEMA,
    add_indexes,
    dasher_delivery_counts,
    deliveries_on_day,
    equal_order_groups,
    merchant_sizes,
    order_size_counts,
    order_sizes,
    rolling_deliveries,
    top_dashers_by_completion,
    top_merchants,
    top_merchants_by_orders,
    top_merchants_per_city,
    top_merchants_with_ties,
    top_revenue_levels,
    vegetarian_merchant_percentage,
    vegetarian_option_percentage,
)

# (merchant_id, name, city, active)
MERCHANTS = [
    (1, "Green Bowl", "Minneapolis", 1),
    (2, "Taco Stop", "Minneapolis", 1),
    (3, "Leaf Cafe", "St Paul", 1),
    (4, "Burger Barn", "St Paul", 0),
    (5, "Noodle Nook", "Minneapolis", 1),
    (6, "Sushi Go", "St Paul", 0),
    (7, "New Place", "St Paul", 1),
]
MENU_ITEMS = [
    (11, 1, "Falafel bowl", 1), (12, 1, "Lentil soup", 1),
    (21, 2, "Beef taco", 0), (22, 2, "Bean taco", 1),
    (31, 3, "Garden salad", 1),
    (41, 4, "Burger", 0),
    (51, 5, "Tofu noodles", 1), (52, 5, "Chicken noodles", 0),
    (61, 6, "Salmon roll", 0),
]
DASHERS = [(1, "Ana"), (2, "Ben"), (3, "Cam")]
ORDERS = [
    (101, 1, 1, "delivered", "2026-03-01 12:30:00"),
    (102, 2, 1, "delivered", "2026-03-01 18:40:00"),
    (103, 3, 2, "delivered", "2026-03-02 13:00:00"),
    (104, 4, 2, "delivered", "2026-03-03 19:15:00"),
    (105, 5, 1, "delivered", "2026-03-08 00:00:00"),
    (106, 6, 2, "cancelled", None),
    (107, 6, 1, "delivered", "2026-03-08 19:00:00"),
    (108, 2, None, "delivered", "2026-03-04 12:00:00"),
    (109, 1, 3, "placed", None),
]
ORDER_ITEMS = [
    (101, 11, 1, 1200),
    (102, 21, 2, 400), (102, 22, 2, 350),
    (103, 31, 3, 1500),
    (104, 41, 2, 1100),
    (105, 51, 1, 1300), (105, 52, 1, 1400),
    (106, 61, 5, 1600),
    (107, 61, 1, 1600),
    (108, 21, 7, 400), (108, 22, 2, 350),
    (109, 12, 3, 800),
]


def build(merchants=(), menu_items=(), dashers=(), orders=(), order_items=()):
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    conn.executemany("INSERT INTO merchants VALUES (?, ?, ?, ?)", merchants)
    conn.executemany("INSERT INTO menu_items VALUES (?, ?, ?, ?)", menu_items)
    conn.executemany("INSERT INTO dashers VALUES (?, ?)", dashers)
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", orders)
    conn.executemany("INSERT INTO order_items VALUES (?, ?, ?, ?)", order_items)
    conn.commit()
    return conn


def revenue_world(revenues, city="X"):
    """One delivered single-line order per merchant. revenues maps merchant_id to cents."""
    return build(
        merchants=[(m, f"M{m}", city, 1) for m in revenues],
        menu_items=[(m, m, "item", 0) for m in revenues],
        orders=[(m, m, None, "delivered", "2026-01-01 00:00:00") for m in revenues],
        order_items=[(m, m, 1, cents) for m, cents in revenues.items()],
    )


class DatabaseCase(unittest.TestCase):
    def make(self, *args, **kwargs):
        conn = build(*args, **kwargs)
        self.addCleanup(conn.close)
        return conn

    def make_revenue(self, revenues):
        conn = revenue_world(revenues)
        self.addCleanup(conn.close)
        return conn

    def example(self):
        return self.make(MERCHANTS, MENU_ITEMS, DASHERS, ORDERS, ORDER_ITEMS)


class ExampleTests(DatabaseCase):
    def test_order_sizes(self):
        self.assertEqual(order_sizes(self.example()), [
            (101, 1200, "small"), (102, 1500, "medium"), (103, 4500, "large"),
            (104, 2200, "medium"), (105, 2700, "medium"), (107, 1600, "medium"),
            (108, 3500, "large"),
        ])

    def test_top_five(self):
        self.assertEqual(top_merchants(self.example()), [
            (2, "Taco Stop", 5000), (3, "Leaf Cafe", 4500), (5, "Noodle Nook", 2700),
            (4, "Burger Barn", 2200), (6, "Sushi Go", 1600),
        ])

    def test_vegetarian_percentage(self):
        self.assertAlmostEqual(vegetarian_merchant_percentage(self.example()), 40)

    def test_dasher_counts(self):
        self.assertEqual(
            dasher_delivery_counts(self.example(), "2026-03-01 00:00:00", "2026-03-08 00:00:00"),
            [(1, "Ana", 2), (2, "Ben", 2), (3, "Cam", 0)])

    def test_size_counts(self):
        self.assertEqual(order_size_counts(self.example()),
                         [("small", 1), ("medium", 4), ("large", 2)])

    def test_equal_groups(self):
        self.assertEqual(equal_order_groups(self.example(), 3), [
            (101, 1200, 1), (102, 1500, 1), (107, 1600, 1),
            (104, 2200, 2), (105, 2700, 2), (108, 3500, 3), (103, 4500, 3),
        ])

    def test_top_per_city(self):
        self.assertEqual(top_merchants_per_city(self.example(), 1),
                         [("Minneapolis", 1, 2, 5000), ("St Paul", 1, 3, 4500)])

    def test_vegetarian_option(self):
        self.assertAlmostEqual(vegetarian_option_percentage(self.example()), 80)

    def test_rolling(self):
        self.assertEqual(rolling_deliveries(self.example()), [
            (1, "2026-03-01", 2), (1, "2026-03-08", 2),
            (2, "2026-03-02", 1), (2, "2026-03-03", 2),
        ])

    def test_merchant_sizes(self):
        self.assertEqual(merchant_sizes(self.example(), 1, 2), [
            (1, 1, "medium"), (2, 2, "large"), (3, 1, "medium"), (4, 1, "medium"),
            (5, 1, "medium"), (6, 1, "medium"), (7, 0, "small"),
        ])

    def test_top_by_orders(self):
        self.assertEqual(top_merchants_by_orders(self.example()), [
            (2, "Taco Stop", 2), (1, "Green Bowl", 1), (3, "Leaf Cafe", 1),
            (4, "Burger Barn", 1), (5, "Noodle Nook", 1),
        ])

    def test_completion_rate(self):
        rows = top_dashers_by_completion(self.example())
        self.assertEqual([row[:4] for row in rows], [(1, "Ana", 4, 4), (2, "Ben", 2, 3)])
        self.assertAlmostEqual(rows[0][4], 100)
        self.assertAlmostEqual(rows[1][4], 200 / 3)

    def test_revenue_levels(self):
        self.assertEqual(top_revenue_levels(self.example(), 2),
                         [(2, "Taco Stop", 5000, 1), (3, "Leaf Cafe", 4500, 2)])

    def test_day_count(self):
        conn = self.example()
        self.assertEqual(deliveries_on_day(conn, "2026-03-01"), 2)
        self.assertEqual(deliveries_on_day(conn, "2026-03-07"), 0)
        self.assertEqual(deliveries_on_day(conn, "2026-03-08"), 2)


class EdgeTests(DatabaseCase):
    def test_empty_database(self):
        conn = self.make()
        self.assertEqual(order_sizes(conn), [])
        self.assertEqual(top_merchants(conn), [])
        self.assertIsNone(vegetarian_merchant_percentage(conn))
        self.assertIsNone(vegetarian_option_percentage(conn))
        self.assertEqual(
            dasher_delivery_counts(conn, "2026-01-01 00:00:00", "2026-01-02 00:00:00"), [])
        self.assertEqual(order_size_counts(conn), [("small", 0), ("medium", 0), ("large", 0)])
        self.assertEqual(equal_order_groups(conn, 4), [])
        self.assertEqual(top_merchants_with_ties(conn), [])
        self.assertEqual(top_merchants_per_city(conn), [])
        self.assertEqual(rolling_deliveries(conn), [])
        self.assertEqual(deliveries_on_day(conn, "2026-01-01"), 0)
        self.assertEqual(merchant_sizes(conn), [])
        self.assertEqual(top_merchants_by_orders(conn), [])
        self.assertEqual(top_dashers_by_completion(conn), [])
        self.assertEqual(top_revenue_levels(conn), [])

    def test_no_active_merchant(self):
        conn = self.make(merchants=[(1, "A", "X", 0)], menu_items=[(1, 1, "salad", 1)])
        self.assertIsNone(vegetarian_merchant_percentage(conn))
        self.assertIsNone(vegetarian_option_percentage(conn))

    def test_active_merchant_without_a_menu_counts_below_the_line(self):
        conn = self.make(merchants=[(1, "A", "X", 1), (2, "B", "X", 1), (3, "C", "X", 0)],
                         menu_items=[(1, 1, "salad", 1), (2, 3, "salad", 1)])
        self.assertEqual(vegetarian_merchant_percentage(conn), 50)
        self.assertEqual(vegetarian_option_percentage(conn), 50)

    def test_percentage_keeps_the_fraction(self):
        conn = self.make(merchants=[(m, "A", "X", 1) for m in (1, 2, 3)],
                         menu_items=[(1, 1, "salad", 1)])
        self.assertAlmostEqual(vegetarian_merchant_percentage(conn), 100 / 3)

    def test_inactive_merchant_still_counts_outside_the_percentage(self):
        conn = self.make(merchants=[(1, "A", "X", 0)],
                         orders=[(1, 1, None, "delivered", "2026-01-01 00:00:00")])
        self.assertEqual(top_merchants(conn), [(1, "A", 0)])
        self.assertEqual(top_merchants_by_orders(conn), [(1, "A", 1)])
        self.assertEqual(merchant_sizes(conn, 1, 2), [(1, 1, "medium")])

    def test_merchant_size_edges(self):
        counts = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4}
        orders = [(100 * m + n, m, None, "delivered", "2026-01-01 00:00:00")
                  for m, many in counts.items() for n in range(many)]
        orders.append((999, 1, None, "cancelled", None))
        conn = self.make(merchants=[(m, "A", "X", 1) for m in counts], orders=orders)
        self.assertEqual([row[1:] for row in merchant_sizes(conn, 2, 4)],
                         [(0, "small"), (1, "small"), (2, "medium"), (3, "medium"), (4, "large")])
        self.assertEqual({row[2] for row in merchant_sizes(conn)}, {"small"})

    def test_order_count_tie_takes_the_lower_id(self):
        conn = self.make_revenue({3: 900, 1: 1, 2: 500})
        self.assertEqual([row[0] for row in top_merchants_by_orders(conn, 2)], [1, 2])

    def test_completion_rate_ties_and_open_orders(self):
        def order(number, dasher, status):
            stamp = "2026-01-01 00:00:00" if status == "delivered" else None
            return (number, 1, dasher, status, stamp)
        conn = self.make(
            merchants=[(1, "A", "X", 1)],
            dashers=[(d, f"D{d}") for d in (1, 2, 3, 4)],
            orders=[order(1, 2, "delivered"), order(2, 2, "cancelled"),
                    order(3, 1, "delivered"), order(4, 1, "delivered"),
                    order(5, 1, "cancelled"), order(6, 1, "cancelled"),
                    order(7, 3, "cancelled"), order(8, 4, "placed"),
                    order(9, 2, "placed"), order(10, None, "cancelled")])
        self.assertEqual(top_dashers_by_completion(conn),
                         [(1, "D1", 2, 4, 50.0), (2, "D2", 1, 2, 50.0), (3, "D3", 0, 1, 0.0)])
        self.assertEqual([row[0] for row in top_dashers_by_completion(conn, 1)], [1])

    def test_size_edges(self):
        conn = self.make_revenue({1: 9, 2: 10, 3: 19, 4: 20, 5: 0})
        self.assertEqual([row[2] for row in order_sizes(conn, 10, 20)],
                         ["small", "medium", "medium", "large", "small"])
        self.assertEqual(order_size_counts(conn, 10, 20),
                         [("small", 2), ("medium", 2), ("large", 1)])

    def test_order_without_lines_has_total_zero(self):
        conn = self.make(merchants=[(1, "A", "X", 1)],
                         orders=[(5, 1, None, "delivered", "2026-01-01 00:00:00")])
        self.assertEqual(order_sizes(conn), [(5, 0, "small")])
        self.assertEqual(top_merchants(conn), [(1, "A", 0)])

    def test_tie_at_the_cut(self):
        conn = self.make_revenue({1: 100, 2: 300, 3: 200, 4: 200, 5: 200, 6: 50})
        self.assertEqual([r[0] for r in top_merchants(conn, 2)], [2, 3])
        self.assertEqual([(r[0], r[3]) for r in top_merchants_with_ties(conn, 2)],
                         [(2, 1), (3, 2), (4, 2), (5, 2)])
        # The two highest distinct values are 300 and 200, and merchant 1 holds the third.
        self.assertEqual([(r[0], r[3]) for r in top_revenue_levels(conn, 2)],
                         [(2, 1), (3, 2), (4, 2), (5, 2)])
        self.assertEqual([(r[0], r[3]) for r in top_revenue_levels(conn, 3)],
                         [(2, 1), (3, 2), (4, 2), (5, 2), (1, 3)])
        # Three merchants share place 2, so the next place is 5.
        self.assertEqual([(r[0], r[3]) for r in top_merchants_with_ties(conn, 5)],
                         [(2, 1), (3, 2), (4, 2), (5, 2), (1, 5)])
        self.assertEqual([r[1:3] for r in top_merchants_per_city(conn, 3)],
                         [(1, 2), (2, 3), (3, 4)])

    def test_limit_beyond_the_data(self):
        conn = self.make_revenue({1: 100, 2: 300})
        self.assertEqual([r[0] for r in top_merchants(conn, 50)], [2, 1])

    def test_one_meat_item_breaks_a_vegetarian_menu(self):
        items = [(i, 1, "green", 1) for i in range(1, 100)] + [(100, 1, "beef", 0)]
        conn = self.make(merchants=[(1, "A", "X", 1)], menu_items=items)
        self.assertEqual(vegetarian_merchant_percentage(conn), 0)
        self.assertEqual(vegetarian_option_percentage(conn), 100)

    def test_long_menus_do_not_count_more(self):
        items = [(i, 1, "green", 1) for i in range(1, 10)] + [(10, 2, "beef", 0)]
        conn = self.make(merchants=[(1, "A", "X", 1), (2, "B", "X", 1)], menu_items=items)
        self.assertEqual(vegetarian_merchant_percentage(conn), 50)

    def test_dasher_period_includes_start_and_excludes_end(self):
        conn = self.make(
            merchants=[(1, "A", "X", 1)], dashers=[(1, "Ana")],
            orders=[(1, 1, 1, "delivered", "2026-01-01 09:59:59"),
                    (2, 1, 1, "delivered", "2026-01-01 10:00:00"),
                    (3, 1, 1, "delivered", "2026-01-01 10:59:59"),
                    (4, 1, 1, "delivered", "2026-01-01 11:00:00")])
        self.assertEqual(
            dasher_delivery_counts(conn, "2026-01-01 10:00:00", "2026-01-01 11:00:00"),
            [(1, "Ana", 2)])

    def test_rolling_reaches_exactly_the_requested_days(self):
        conn = self.make(
            merchants=[(1, "A", "X", 1)], dashers=[(1, "Ana")],
            orders=[(1, 1, 1, "delivered", "2026-02-27 23:59:59"),
                    (2, 1, 1, "delivered", "2026-03-01 00:00:00"),
                    (3, 1, 1, "delivered", "2026-03-02 08:00:00")])
        self.assertEqual([r[2] for r in rolling_deliveries(conn, 1)], [1, 1, 1])
        self.assertEqual([r[2] for r in rolling_deliveries(conn, 2)], [1, 1, 2])
        self.assertEqual([r[2] for r in rolling_deliveries(conn, 3)], [1, 2, 2])
        self.assertEqual([r[2] for r in rolling_deliveries(conn, 4)], [1, 2, 3])

    def test_day_count_edges(self):
        conn = self.make(
            merchants=[(1, "A", "X", 1)],
            orders=[(1, 1, None, "delivered", "2024-02-28 23:59:59"),
                    (2, 1, None, "delivered", "2024-02-29 00:00:00"),
                    (3, 1, None, "delivered", "2024-02-29 23:59:59"),
                    (4, 1, None, "delivered", "2024-03-01 00:00:00")])
        self.assertEqual(deliveries_on_day(conn, "2024-02-29"), 2)

    def test_first_and_last_supported_day(self):
        conn = self.make(
            merchants=[(1, "A", "X", 1)],
            orders=[(1, 1, None, "delivered", "9999-12-30 23:59:59"),
                    (2, 1, None, "delivered", "9999-12-31 00:00:00"),
                    (3, 1, None, "delivered", "9999-12-31 23:59:59")])
        self.assertEqual(deliveries_on_day(conn, "9999-12-31"), 2)
        self.assertEqual(deliveries_on_day(conn, "0001-01-01"), 0)

    def test_arguments_beyond_64_bits(self):
        conn, huge = self.example(), 10 ** 30
        for function in (top_merchants, top_merchants_with_ties, top_merchants_per_city,
                         equal_order_groups, rolling_deliveries, top_merchants_by_orders,
                         top_dashers_by_completion, top_revenue_levels):
            with self.subTest(function=function.__name__):
                self.assertEqual(function(conn, huge), function(conn, 10 ** 6))
        self.assertEqual({row[2] for row in order_sizes(conn, huge, huge + 1)}, {"small"})
        self.assertEqual(order_size_counts(conn, 1500, huge),
                         [("small", 1), ("medium", 6), ("large", 0)])

    def test_more_groups_than_orders(self):
        conn = self.make_revenue({1: 5, 2: 5})
        self.assertEqual(equal_order_groups(conn, 4), [(1, 5, 1), (2, 5, 2)])


class ValidationTests(DatabaseCase):
    def test_bad_counts(self):
        conn = self.example()
        for function in (top_merchants, top_merchants_with_ties, top_merchants_per_city,
                         equal_order_groups, rolling_deliveries, top_merchants_by_orders,
                         top_dashers_by_completion, top_revenue_levels):
            for bad in (0, -1, True, 2.0, "3", None):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(conn, bad)

    def test_bad_edges(self):
        conn = self.example()
        for function in (order_sizes, order_size_counts, merchant_sizes):
            for edges in ((0, 10), (-5, 10), (10, 10), (20, 10), (1.5, 10), (1, "x")):
                with self.subTest(function=function.__name__, edges=edges):
                    with self.assertRaises(ValueError):
                        function(conn, *edges)

    def test_bad_times(self):
        conn = self.example()
        good = "2026-03-02 00:00:00"
        for start, end in ((good, good), ("2026-03-03 00:00:00", good),
                           ("2026-3-1 00:00:00", good), ("2026-03-01", good),
                           ("2026-02-30 00:00:00", good), (None, good), (good, "later")):
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    dasher_delivery_counts(conn, start, end)
        for day in ("2026-3-1", "2026-02-29", "2026-03-01 00:00:00", "", None,
                    "2026-03-0\u0661"):
            with self.subTest(day=day):
                with self.assertRaises(ValueError):
                    deliveries_on_day(conn, day)


class IndexTests(DatabaseCase):
    def test_day_count_does_not_read_the_whole_table(self):
        conn = self.example()
        add_indexes(conn)
        add_indexes(conn)  # A second call must be harmless.
        statements = []
        conn.set_trace_callback(statements.append)
        self.assertEqual(deliveries_on_day(conn, "2026-03-01"), 2)
        conn.set_trace_callback(None)
        self.assertTrue(statements)
        for statement in statements:
            plan = " | ".join(row[3] for row in conn.execute("EXPLAIN QUERY PLAN " + statement))
            self.assertIn("SEARCH orders", plan)
            self.assertNotIn("SCAN orders", plan)
            # Both ends of the day must narrow the search, or one equality must do it.
            both_ends = "delivered_at>?" in plan and "delivered_at<?" in plan
            self.assertTrue(both_ends or "=?" in plan, plan)

    def test_answers_do_not_change(self):
        conn = self.example()

        def answers():
            return (order_sizes(conn), top_merchants(conn), rolling_deliveries(conn),
                    dasher_delivery_counts(conn, "2026-03-01 00:00:00", "2026-03-08 00:00:00"))
        before = answers()
        add_indexes(conn)
        self.assertEqual(answers(), before)


class RandomTests(DatabaseCase):
    """Compare every query with plain Python loops over the same rows."""

    def test_against_loops(self):
        rng = random.Random(20261223)
        for trial in range(150):
            with self.subTest(trial=trial):
                self.check_world(rng)

    def check_world(self, rng):
        merchants = [(m, f"M{m}", rng.choice("XYZ"), int(rng.random() < 0.7))
                     for m in range(1, rng.randint(1, 9) + 1)]
        items, veg = [], defaultdict(list)
        for m, *_ in merchants:
            for _ in range(rng.randint(0, 3)):
                flag = int(rng.random() < 0.7)
                items.append((len(items) + 1, m, "item", flag))
                veg[m].append(flag)
        dashers = [(d, f"D{d}") for d in range(1, rng.randint(1, 4) + 1)]
        orders, lines = [], []
        for order_id in range(1, rng.randint(0, 30) + 1):
            merchant = rng.choice(merchants)[0]
            status = rng.choice(["delivered"] * 4 + ["placed", "cancelled"])
            stamp = None
            if status == "delivered":
                day = date(2026, 2, 25) + timedelta(days=rng.randint(0, 12))
                stamp = f"{day} {rng.choice(['00:00:00', '12:00:00', '23:59:59'])}"
            dasher = rng.choice([None] + [d for d, _ in dashers])
            orders.append((order_id, merchant, dasher, status, stamp))
            own = [i[0] for i in items if i[1] == merchant]
            for item in rng.sample(own, rng.randint(0, len(own))):
                lines.append((order_id, item, rng.randint(1, 3), rng.choice([0, 1, 2, 5])))
        conn = self.make(merchants, items, dashers, orders, lines)
        if rng.random() < 0.5:
            add_indexes(conn)

        done = [o for o in orders if o[3] == "delivered"]
        totals = {o[0]: sum(q * p for i, _, q, p in lines if i == o[0]) for o in done}
        low = rng.randint(1, 6)
        high = low + rng.randint(1, 6)

        def size(total):
            return "small" if total < low else "medium" if total < high else "large"
        self.assertEqual(order_sizes(conn, low, high),
                         [(o, totals[o], size(totals[o])) for o in sorted(totals)])
        tally = Counter(size(t) for t in totals.values())
        self.assertEqual(order_size_counts(conn, low, high),
                         [(s, tally[s]) for s in ("small", "medium", "large")])

        revenue = {}
        for o in done:
            revenue[o[1]] = revenue.get(o[1], 0) + totals[o[0]]
        best = sorted(revenue, key=lambda m: (-revenue[m], m))
        k = rng.randint(1, 6)
        self.assertEqual(top_merchants(conn, k), [(m, f"M{m}", revenue[m]) for m in best[:k]])
        place = {m: 1 + sum(v > revenue[m] for v in revenue.values()) for m in best}
        self.assertEqual(top_merchants_with_ties(conn, k),
                         [(m, f"M{m}", revenue[m], place[m]) for m in best if place[m] <= k])
        expected = []
        for city in "XYZ":
            local = [m for m in best if merchants[m - 1][2] == city][:k]
            expected += [(city, n, m, revenue[m]) for n, m in enumerate(local, 1)]
        self.assertEqual(top_merchants_per_city(conn, k), expected)

        active = [m for m, _, _, on in merchants if on]
        for function, rule in ((vegetarian_merchant_percentage, all),
                               (vegetarian_option_percentage, any)):
            if active:
                good = sum(bool(veg.get(m)) and rule(veg[m]) for m in active)
                self.assertAlmostEqual(function(conn), 100 * good / len(active))
            else:
                self.assertIsNone(function(conn))

        many = {m: sum(o[1] == m for o in done) for m, *_ in merchants}
        busy = sorted((m for m in many if many[m]), key=lambda m: (-many[m], m))
        self.assertEqual(top_merchants_by_orders(conn, k), [(m, f"M{m}", many[m]) for m in busy[:k]])
        few = rng.randint(1, 4)
        more = few + rng.randint(1, 4)
        self.assertEqual(merchant_sizes(conn, few, more), [
            (m, n, "small" if n < few else "medium" if n < more else "large")
            for m, n in many.items()])

        rates = []
        for d, name in dashers:
            closed = [o[3] for o in orders if o[2] == d and o[3] != "placed"]
            if closed:
                good = closed.count("delivered")
                rates.append((d, name, good, len(closed), 100 * good / len(closed)))
        rates.sort(key=lambda r: (-r[4], r[0]))
        self.assertEqual(top_dashers_by_completion(conn, k), rates[:k])

        values = sorted(set(revenue.values()), reverse=True)
        self.assertEqual(top_revenue_levels(conn, k), [
            (m, f"M{m}", revenue[m], values.index(revenue[m]) + 1)
            for m in best if revenue[m] in values[:k]])

        first = date(2026, 2, 25) + timedelta(days=rng.randint(0, 8))
        start, end = f"{first} 00:00:00", f"{first + timedelta(days=rng.randint(1, 5))} 00:00:00"
        self.assertEqual(dasher_delivery_counts(conn, start, end), [
            (d, name, sum(o[2] == d and start <= o[4] < end for o in done))
            for d, name in dashers])
        self.assertEqual(deliveries_on_day(conn, str(first)),
                         sum(o[4][:10] == str(first) for o in done))

        span = rng.randint(1, 8)
        worked = sorted({(o[2], o[4][:10]) for o in done if o[2] is not None})
        self.assertEqual(rolling_deliveries(conn, span), [
            (d, day, sum(o[2] == d and 0 <= (date.fromisoformat(day)
                         - date.fromisoformat(o[4][:10])).days < span for o in done))
            for d, day in worked])

        groups = rng.randint(1, 5)
        ranked = sorted(totals, key=lambda o: (totals[o], o))
        base, extra = divmod(len(ranked), groups)
        numbers = [g for g in range(1, groups + 1) for _ in range(base + (g <= extra))]
        self.assertEqual(equal_order_groups(conn, groups),
                         [(o, totals[o], g) for o, g in zip(ranked, numbers)])


class AdversarialTests(unittest.TestCase):
    def test_schema_rejects_times_that_do_not_exist(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript(SCHEMA)
        conn.execute("INSERT INTO merchants VALUES (1, 'A', 'B', 1)")
        # Hour 24 would sort inside one day and belong to the next one.
        for number, stamp in enumerate(("2026-03-01 24:00:00", "2026-02-30 10:00:00")):
            with self.subTest(stamp=stamp), self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO orders VALUES (?, 1, NULL, 'delivered', ?)", (number, stamp))
        conn.close()

    def test_time_arguments_need_ascii_digits(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript(SCHEMA)
        with self.assertRaises(ValueError):
            deliveries_on_day(conn, "\u0662\u0660\u0662\u0666-03-01")
        with self.assertRaises(ValueError):
            dasher_delivery_counts(conn, "2026-03-01 00:00:00", "2026-03-0\uff12 00:00:00")
        conn.close()


if __name__ == "__main__":
    unittest.main()

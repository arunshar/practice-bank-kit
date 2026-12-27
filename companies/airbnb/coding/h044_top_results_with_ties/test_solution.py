import random
import sqlite3
import unittest

from solution import (
    SCHEMA,
    compare_places,
    cutoff_splits_tie,
    nth_highest_total,
    top_listings,
    top_listings_basic_sql,
    top_listings_per_city,
)

RULES = ("exact", "with_ties", "distinct_values")

LISTINGS = [
    (1, "River Loft", "Lisbon"),
    (2, "Tile House", "Lisbon"),
    (3, "Garden Flat", "Porto"),
    (4, "Wine Cellar", "Porto"),
    (5, "Hill Studio", "Lisbon"),
    (6, "Sea Cabin", "Porto"),
    (7, "Attic Room", "Lisbon"),
]
BOOKINGS = [
    (101, 1, 5, "completed"),
    (102, 1, 4, "completed"),
    (103, 2, 7, "completed"),
    (104, 3, 3, "completed"),
    (105, 3, 4, "completed"),
    (106, 4, 5, "completed"),
    (107, 5, 2, "completed"),
    (108, 5, 3, "completed"),
    (109, 6, 3, "completed"),
    (110, 6, 9, "cancelled"),
    (111, 7, 6, "cancelled"),
]


def make_db(listings, bookings):
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    conn.executemany("INSERT INTO listings VALUES (?, ?, ?)", listings)
    conn.executemany("INSERT INTO bookings VALUES (?, ?, ?, ?)", bookings)
    return conn


def totals_db(totals, city="Lisbon"):
    """One completed booking per listing, from a list of (listing_id, nights)."""
    return make_db(
        [(i, f"L{i}", city) for i, _ in totals],
        [(k, i, nights, "completed") for k, (i, nights) in enumerate(totals, 1)],
    )


def brute_totals(listings, bookings):
    rows = []
    for listing_id, name, city in listings:
        nights = [b[2] for b in bookings if b[1] == listing_id and b[3] == "completed"]
        if nights:
            rows.append((listing_id, name, city, sum(nights)))
    return rows


def brute_place(row, group, rule):
    higher = [r[3] for r in group if r[3] > row[3]]
    if rule == "with_ties":
        return 1 + len(higher)
    if rule == "distinct_values":
        return 1 + len(set(higher))
    return 1 + len(higher) + sum(1 for r in group if r[3] == row[3] and r[0] < row[0])


class DbCase(unittest.TestCase):
    def open(self, conn):
        self.addCleanup(conn.close)
        return conn

    def setUp(self):
        self.conn = self.open(make_db(LISTINGS, BOOKINGS))
        self.empty = self.open(make_db([], []))


class TopListingsTest(DbCase):
    def test_example_top_two(self):
        first_two = [(1, 1, "River Loft", 9), (2, 2, "Tile House", 7)]
        garden = (2, 3, "Garden Flat", 7)
        self.assertEqual(top_listings(self.conn, 2, "exact"), first_two)
        self.assertEqual(top_listings(self.conn, 2, "with_ties"), first_two + [garden])
        self.assertEqual(top_listings(self.conn, 2, "distinct_values"), first_two + [garden])

    def test_example_top_three(self):
        def pairs(rule):
            return [(r[0], r[1]) for r in top_listings(self.conn, 3, rule)]

        self.assertEqual(pairs("exact"), [(1, 1), (2, 2), (3, 3)])
        self.assertEqual(pairs("with_ties"), [(1, 1), (2, 2), (2, 3)])
        self.assertEqual(pairs("distinct_values"), [(1, 1), (2, 2), (2, 3), (3, 4), (3, 5)])

    def test_default_rule_keeps_ties(self):
        self.assertEqual(top_listings(self.conn, 2), top_listings(self.conn, 2, "with_ties"))
        self.assertEqual(len(top_listings(self.conn, 2)), 3)

    def test_cancelled_bookings_do_not_count(self):
        rows = top_listings(self.conn, 100, "exact")
        self.assertEqual([r[1] for r in rows], [1, 2, 3, 4, 5, 6])
        self.assertEqual(rows[-1], (6, 6, "Sea Cabin", 3))

    def test_all_equal(self):
        conn = self.open(totals_db([(30, 4), (10, 4), (20, 4)]))
        self.assertEqual([r[1] for r in top_listings(conn, 1, "exact")], [10])
        for rule in ("with_ties", "distinct_values"):
            self.assertEqual([r[:2] for r in top_listings(conn, 1, rule)],
                             [(1, 10), (1, 20), (1, 30)])

    def test_same_name_stays_two_listings(self):
        conn = self.open(make_db([(1, "Loft", "Porto"), (2, "Loft", "Porto")],
                                 [(1, 1, 2, "completed"), (2, 2, 3, "completed")]))
        self.assertEqual(top_listings(conn, 5), [(1, 2, "Loft", 3), (2, 1, "Loft", 2)])

    def test_totals_compare_as_numbers(self):
        conn = self.open(totals_db([(1, 9), (2, 10), (3, 100)]))
        self.assertEqual([r[1] for r in top_listings(conn, 3)], [3, 2, 1])

    def test_large_totals_that_differ_by_one_are_not_ties(self):
        # A float cannot tell these two totals apart.
        conn = self.open(totals_db([(1, 2**62), (2, 2**62 + 1)]))
        for rule in RULES:
            self.assertEqual([r[:2] for r in top_listings(conn, 5, rule)], [(1, 2), (2, 1)])
            self.assertEqual(top_listings_basic_sql(conn, 5, rule), top_listings(conn, 5, rule))
        self.assertIs(cutoff_splits_tie(conn, 1), False)

    def test_tie_made_of_different_bookings_with_odd_ids(self):
        listings = [(0, "a", "X"), (-3, "b", "X"), (8, "c", "X")]
        bookings = [(1, 0, 6, "completed"), (2, -3, 2, "completed"), (3, -3, 4, "completed"),
                    (4, 8, 3, "completed"), (5, 8, 3, "completed"), (6, 8, 9, "cancelled")]
        conn = self.open(make_db(listings, bookings))
        self.assertEqual([r[:2] for r in top_listings(conn, 2, "exact")], [(1, -3), (2, 0)])
        self.assertEqual([r[:2] for r in top_listings(conn, 1)], [(1, -3), (1, 0), (1, 8)])
        self.assertIs(cutoff_splits_tie(conn, 2), True)
        self.assertIs(cutoff_splits_tie(conn, 3), False)

    def test_empty_and_large_limit(self):
        for rule in RULES:
            self.assertEqual(top_listings(self.empty, 3, rule), [])
            self.assertEqual(len(top_listings(self.conn, 10**30, rule)), 6)


class VariantTest(DbCase):
    def test_compare_places_example(self):
        self.assertEqual(compare_places(self.conn), [
            (1, 9, 1, 1, 1),
            (2, 7, 2, 2, 2),
            (3, 7, 3, 2, 2),
            (4, 5, 4, 4, 3),
            (5, 5, 5, 4, 3),
            (6, 3, 6, 6, 4),
        ])
        self.assertEqual(compare_places(self.empty), [])

    def test_per_city_example(self):
        self.assertEqual(top_listings_per_city(self.conn, 1),
                         [("Lisbon", 1, 1, 9), ("Porto", 1, 3, 7)])

    def test_per_city_tie_inside_and_across(self):
        conn = self.open(make_db(
            [(1, "a", "Porto"), (2, "b", "Porto"), (3, "c", "Lisbon"), (4, "d", "Porto")],
            [(1, 1, 5, "completed"), (2, 2, 5, "completed"),
             (3, 3, 5, "completed"), (4, 4, 2, "completed")]))
        self.assertEqual(top_listings_per_city(conn, 1, "exact"),
                         [("Lisbon", 1, 3, 5), ("Porto", 1, 1, 5)])
        self.assertEqual(top_listings_per_city(conn, 2, "with_ties"),
                         [("Lisbon", 1, 3, 5), ("Porto", 1, 1, 5), ("Porto", 1, 2, 5)])
        self.assertEqual(top_listings_per_city(conn, 2, "distinct_values"),
                         [("Lisbon", 1, 3, 5), ("Porto", 1, 1, 5),
                          ("Porto", 1, 2, 5), ("Porto", 2, 4, 2)])

    def test_nth_highest_total(self):
        self.assertEqual([nth_highest_total(self.conn, n) for n in (1, 2, 3, 4, 5, 10**30)],
                         [9, 7, 5, 3, None, None])
        self.assertIsNone(nth_highest_total(self.empty, 1))

    def test_basic_sql_example(self):
        for rule in RULES:
            for limit in (1, 2, 3, 4, 10**30):
                self.assertEqual(top_listings_basic_sql(self.conn, limit, rule),
                                 top_listings(self.conn, limit, rule))
        self.assertEqual(top_listings_basic_sql(self.conn, 1), [(1, 1, "River Loft", 9)])

    def test_cutoff_splits_tie(self):
        self.assertEqual([cutoff_splits_tie(self.conn, n) for n in (1, 2, 3, 4, 5, 6, 7, 10**30)],
                         [False, True, False, True, False, False, False, False])
        self.assertIs(cutoff_splits_tie(self.empty, 1), False)
        self.assertIs(cutoff_splits_tie(self.conn, 2), True)


class ValidationTest(DbCase):
    def test_bad_counts(self):
        calls = (top_listings, top_listings_per_city, nth_highest_total,
                 top_listings_basic_sql, cutoff_splits_tie)
        for call in calls:
            for bad in (0, -1, True, 2.0, "2", None):
                with self.subTest(call=call.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        call(self.conn, bad)

    def test_bad_rules(self):
        for call in (top_listings, top_listings_per_city, top_listings_basic_sql):
            for bad in ("", "EXACT", "nights; DROP TABLE bookings", None, ["exact"]):
                with self.subTest(call=call.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        call(self.conn, 1, bad)


class RandomTest(DbCase):
    def test_against_brute_force(self):
        rng = random.Random(44)
        for _ in range(150):
            ids = rng.sample(range(1, 40), rng.randint(0, 9))
            listings = [(i, f"L{i}", rng.choice(["Lisbon", "Porto", "Rome"])) for i in ids]
            bookings = [
                (k, rng.choice(ids), rng.randint(1, 3), rng.choice(["completed"] * 3 + ["cancelled"]))
                for k in range(rng.randint(0, 18) if ids else 0)
            ]
            conn = self.open(make_db(listings, bookings))
            rows = brute_totals(listings, bookings)
            distinct = sorted({r[3] for r in rows}, reverse=True)
            for n in range(1, 11):
                expected_nth = distinct[n - 1] if n <= len(distinct) else None
                self.assertEqual(nth_highest_total(conn, n), expected_nth)
                kept = [r for r in rows if brute_place(r, rows, "exact") <= n]
                split = any(d[3] == k[3] for k in kept for d in rows if d not in kept)
                self.assertEqual(cutoff_splits_tie(conn, n), split)
            limit = rng.randint(1, 6)
            for rule in RULES:
                whole = sorted((brute_place(r, rows, rule), r[0], r[1], r[3]) for r in rows)
                whole = [r for r in whole if r[0] <= limit]
                self.assertEqual(top_listings(conn, limit, rule), whole)
                self.assertEqual(top_listings_basic_sql(conn, limit, rule), whole)
                by_city = sorted(
                    (r[2], brute_place(r, [q for q in rows if q[2] == r[2]], rule), r[0], r[3])
                    for r in rows)
                self.assertEqual(top_listings_per_city(conn, limit, rule),
                                 [r for r in by_city if r[1] <= limit])
            self.assertEqual(
                compare_places(conn),
                [(r[0], r[3], *(brute_place(r, rows, rule) for rule in RULES))
                 for r in sorted(rows, key=lambda r: (-r[3], r[0]))])


if __name__ == "__main__":
    unittest.main()

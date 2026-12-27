import random
import sqlite3
import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction

from solution import Review, SuperHostTracker, find_super_hosts, super_hosts_sql

TODAY = date(2026, 9, 16)


def ago(days):
    return TODAY - timedelta(days=days)


def rows_for(host, ages, rating=5):
    """One review per listing, with the given ages in days."""
    return [(host, f"{host}-{i}", rating, ago(age)) for i, age in enumerate(ages)]


EXAMPLE = [
    ("ana", "a1", 5, ago(6)),
    ("ana", "a1", 4, ago(77)),
    ("ana", "a2", 5, ago(30)),
    ("ana", "a3", 5, ago(1)),
    ("bo", "b1", 5, ago(2)),
    ("bo", "b2", 5, ago(3)),
    ("cy", "c1", 5, ago(5)),
    ("cy", "c2", 5, ago(5)),
    ("cy", "c3", 5, ago(31)),
    ("di", "d1", 5, ago(1)),
    ("di", "d2", 4, ago(1)),
    ("di", "d3", 4, ago(1)),
    ("di", "d3", 5, ago(1)),
]


def brute(rows, as_of, threshold, min_listings=3, window=30, percent=90, catalog=None,
          average_of="reviews"):
    """Rescan the full input for every host and every listing."""
    seen = [r for r in rows if r[3] <= as_of]
    pairs = {(r[0], r[1]) for r in seen}
    if catalog is not None:
        pairs = {(h, l) for l, h in catalog.items()}
    answer = []
    for host in sorted({h for h, _ in pairs}):
        homes = [l for h, l in pairs if h == host]
        ratings = [[r[2] for r in seen if r[1] == l] for l in homes]
        ratings = [r for r in ratings if r]
        if len(homes) < min_listings or not ratings:
            continue
        if average_of == "reviews":
            flat = [x for group in ratings for x in group]
            average = Fraction(sum(flat), len(flat))
        else:
            average = sum(Fraction(sum(g), len(g)) for g in ratings) / len(ratings)
        window_set = {as_of - timedelta(days=k) for k in range(window + 1)}
        fresh = sum(any(r[1] == l and r[3] in window_set for r in seen) for l in homes)
        if average > Fraction(threshold) and Fraction(fresh, len(homes)) >= Fraction(percent, 100):
            answer.append(host)
    return answer


def run_sql(rows, as_of, threshold, min_listings=3, window=30, percent=90):
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE reviews(host_id TEXT, listing_id TEXT, rating INTEGER, review_date TEXT)")
        db.executemany("INSERT INTO reviews VALUES (?, ?, ?, ?)",
                       [(h, l, r, d.isoformat()) for h, l, r, d in rows])
        found = db.execute(super_hosts_sql(), {
            "as_of": as_of.isoformat(), "rating_threshold": threshold,
            "min_listings": min_listings, "window_days": window, "recent_percent": percent})
        return [row[0] for row in found]
    finally:
        db.close()


def random_rows(rng):
    rows = []
    for _ in range(rng.randint(0, 40)):
        host = rng.choice("ABC")
        rows.append((host, f"{host}{rng.randint(1, 4)}", rng.choice([3, 4, 5, 5, 5]),
                     ago(rng.randint(-2, 9))))
    return rows


class Examples(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(find_super_hosts(EXAMPLE, TODAY, 4.5), ["ana"])

    def test_example_2_one_stale_listing_in_ten(self):
        self.assertEqual(find_super_hosts(rows_for("eve", [3] * 9 + [200]), TODAY, 4.5), ["eve"])
        self.assertEqual(find_super_hosts(rows_for("eve", [3] * 8 + [200]), TODAY, 4.5), [])

    def test_example_3_catalog(self):
        rows = rows_for("flo", [1, 2, 3])
        homes = {"flo-0": "flo", "flo-1": "flo", "flo-2": "flo"}
        self.assertEqual(find_super_hosts(rows, TODAY, 4.5, listing_hosts=homes), ["flo"])
        homes["flo-new"] = "flo"
        self.assertEqual(find_super_hosts(rows, TODAY, 4.5, listing_hosts=homes), [])

    def test_example_4_average_of(self):
        rows = rows_for("gus", [1, 1]) + [("gus", "busy", r, ago(1)) for r in [3] * 6]
        # Reviews: 28 / 8 = 3.5. Listings: (5 + 5 + 3) / 3 = 4.33.
        self.assertEqual(find_super_hosts(rows, TODAY, 4), [])
        self.assertEqual(find_super_hosts(rows, TODAY, 4, average_of="listings"), ["gus"])


class Boundaries(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(find_super_hosts([], TODAY, 4.5), [])
        self.assertEqual(find_super_hosts([], TODAY, 4.5, listing_hosts={"x": "h"}, min_listings=1), [])

    def test_average_equal_to_threshold_fails(self):
        rows = rows_for("h", [1, 1, 1], rating=4)
        self.assertEqual(find_super_hosts(rows, TODAY, 4), [])
        self.assertEqual(find_super_hosts(rows, TODAY, 3.99), ["h"])

    def test_decimal_threshold_is_exact(self):
        # 25 reviews that sum to 115 average exactly 4.6, but 4.6 * 25 < 115 in floats.
        rows = [("h", f"l{i % 3}", 5 if i < 15 else 4, ago(1)) for i in range(25)]
        self.assertEqual(sum(r[2] for r in rows), 115)
        for threshold in (4.6, Decimal("4.6")):
            with self.subTest(threshold=threshold):
                self.assertEqual(find_super_hosts(rows, TODAY, threshold), [])
                tracker = SuperHostTracker(threshold)
                for row in rows:
                    tracker.record(row)
                self.assertEqual(tracker.super_hosts(TODAY), [])
        self.assertEqual(run_sql(rows, TODAY, 4.6), [])
        self.assertEqual(find_super_hosts(rows, TODAY, 4.59), ["h"])

    def test_window_edge(self):
        self.assertEqual(find_super_hosts(rows_for("h", [30, 30, 30]), TODAY, 4), ["h"])
        self.assertEqual(find_super_hosts(rows_for("h", [30, 30, 31]), TODAY, 4), [])
        self.assertEqual(find_super_hosts(rows_for("h", [0, 0, 0]), TODAY, 4, window_days=0), ["h"])
        self.assertEqual(find_super_hosts(rows_for("h", [0, 0, 1]), TODAY, 4, window_days=0), [])

    def test_listing_count_edge(self):
        rows = rows_for("h", [1, 1]) + [("h", "h-0", 5, ago(2))]
        self.assertEqual(find_super_hosts(rows, TODAY, 4), [])
        self.assertEqual(find_super_hosts(rows, TODAY, 4, min_listings=2), ["h"])

    def test_percent_edges(self):
        self.assertEqual(find_super_hosts(rows_for("h", [1] * 18 + [99] * 2), TODAY, 4), ["h"])
        self.assertEqual(find_super_hosts(rows_for("h", [1] * 17 + [99] * 2), TODAY, 4), [])
        self.assertEqual(find_super_hosts(rows_for("h", [99] * 3), TODAY, 4, recent_percent=0), ["h"])

    def test_old_reviews_count_in_the_average(self):
        rows = rows_for("h", [1, 1, 1]) + [("h", "h-0", 1, ago(900))]
        self.assertEqual(find_super_hosts(rows, TODAY, 4), [])

    def test_older_review_after_newer_one_keeps_listing_recent(self):
        rows = rows_for("h", [1, 1, 1]) + [("h", "h-2", 5, ago(400))]
        self.assertEqual(find_super_hosts(rows, TODAY, 4), ["h"])

    def test_future_reviews_do_not_count(self):
        rows = rows_for("h", [1, 1, -1])
        self.assertEqual(find_super_hosts(rows, TODAY, 4), [])
        self.assertEqual(find_super_hosts(rows, TODAY + timedelta(days=1), 4), ["h"])

    def test_sorted_ids_and_one_pass_input(self):
        rows = rows_for("z", [1] * 3) + rows_for("B", [1] * 3) + rows_for("a", [1] * 3)
        self.assertEqual(find_super_hosts((Review(*r) for r in rows), TODAY, 4), ["B", "a", "z"])

    def test_average_over_listings_equal_to_threshold_fails(self):
        # The listing averages 13/3, 14/3 and 9/2 have a mean of exactly 4.5.
        groups = {"x": (5, 4, 4), "y": (5, 5, 4), "z": (5, 4)}
        rows = [("h", l, r, ago(1)) for l, ratings in groups.items() for r in ratings]
        for threshold, expected in ((4.5, []), (4.4999999999999, ["h"])):
            with self.subTest(threshold=threshold):
                self.assertEqual(
                    find_super_hosts(rows, TODAY, threshold, average_of="listings"), expected)

    def test_window_crosses_a_leap_day(self):
        as_of = date(2028, 3, 15)
        for first, expected in ((date(2028, 2, 14), ["h"]), (date(2028, 2, 13), [])):
            rows = [("h", "a", 5, first), ("h", "b", 5, as_of), ("h", "c", 5, as_of)]
            with self.subTest(first=first):
                self.assertEqual(find_super_hosts(rows, as_of, 4), expected)
                self.assertEqual(run_sql(rows, as_of, 4), expected)

    def test_future_review_does_not_refresh_a_stale_listing(self):
        rows = rows_for("h", [1, 1, 31]) + [("h", "h-2", 5, ago(-1))]
        self.assertEqual(find_super_hosts(rows, TODAY, 4), [])
        self.assertEqual(run_sql(rows, TODAY, 4), [])

    def test_input_is_not_changed(self):
        rows, homes = list(EXAMPLE), {r[1]: r[0] for r in EXAMPLE}
        before = dict(homes)
        find_super_hosts(rows, TODAY, 4.5, listing_hosts=homes)
        self.assertEqual((rows, homes), (EXAMPLE, before))


class Validation(unittest.TestCase):
    def test_bad_reviews(self):
        good = ("h", "l", 5, TODAY)
        bad = [("", "l", 5, TODAY), ("h", "", 5, TODAY), (7, "l", 5, TODAY), ("h", "l", 0, TODAY),
               ("h", "l", -1, TODAY), ("h", "l", 6, TODAY), ("h", "l", True, TODAY),
               ("h", "l", 4.5, TODAY), ("h", "l", 5, "2026-09-16"), ("h", "l", 5, None),
               ("h", "l", 5, datetime(2026, 9, 16)), ("h", "l", 5), ("h", "l", "\u0665", TODAY), ("other", "l", 5, TODAY)]
        for row in bad:
            with self.subTest(row=row):
                with self.assertRaises(ValueError):
                    find_super_hosts([good, row], TODAY, 4)
                tracker = SuperHostTracker(4, min_listings=1)
                tracker.record(good)
                with self.assertRaises(ValueError):
                    tracker.record(row)
                self.assertEqual(tracker.super_hosts(TODAY), ["h"])

    def test_bad_options(self):
        for options in ({"min_listings": 0}, {"min_listings": -1}, {"window_days": -1},
                        {"recent_percent": -1}, {"recent_percent": 101}, {"recent_percent": 0.9},
                        {"min_listings": True}):
            with self.subTest(options=options):
                with self.assertRaises(ValueError):
                    find_super_hosts([], TODAY, 4, **options)
                with self.assertRaises(ValueError):
                    SuperHostTracker(4, **options)
        for threshold in (float("nan"), float("inf"), Decimal("NaN"), "4.5", None, True):
            with self.subTest(threshold=threshold), self.assertRaises(ValueError):
                find_super_hosts([], TODAY, threshold)
        with self.assertRaises(ValueError):
            find_super_hosts([], TODAY, 4, average_of="hosts")
        for as_of in ("2026-09-16", datetime(2026, 9, 16)):
            with self.subTest(as_of=as_of), self.assertRaises(ValueError):
                find_super_hosts([], as_of, 4)

    def test_catalog_conflicts(self):
        rows = [("h", "l", 5, TODAY)]
        for homes in ({}, {"other": "h"}, {"l": "someone"}, {"l": ""}, {"": "h", "l": "h"}):
            with self.subTest(homes=homes), self.assertRaises(ValueError):
                find_super_hosts(rows, TODAY, 4, listing_hosts=homes)


class Tracker(unittest.TestCase):
    def test_status_expires_and_returns(self):
        tracker = SuperHostTracker(4.5)
        self.assertEqual(tracker.super_hosts(TODAY), [])
        for row in rows_for("h", [0, 0, 0]):
            tracker.record(row)
        self.assertEqual(tracker.super_hosts(TODAY), ["h"])
        self.assertEqual(tracker.super_hosts(TODAY + timedelta(days=30)), ["h"])
        self.assertEqual(tracker.super_hosts(TODAY + timedelta(days=31)), [])
        for row in rows_for("h", [-31, -31, -31]):
            tracker.record(row)
        self.assertEqual(tracker.super_hosts(TODAY + timedelta(days=31)), ["h"])

    def test_past_question_is_refused(self):
        tracker = SuperHostTracker(4)
        tracker.record(("h", "l", 5, TODAY))
        tracker.record(("h", "l", 5, ago(5)))
        with self.assertRaises(ValueError):
            tracker.super_hosts(ago(1))
        with self.assertRaises(ValueError):
            tracker.super_hosts(datetime(2026, 9, 17))


class Sql(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(run_sql(EXAMPLE, TODAY, 4.5), ["ana"])
        self.assertEqual(run_sql(rows_for("eve", [3] * 9 + [200]), TODAY, 4.5), ["eve"])
        self.assertEqual(run_sql(rows_for("eve", [3] * 8 + [200]), TODAY, 4.5), [])
        self.assertEqual(run_sql([], TODAY, 4.5), [])

    def test_window_edge(self):
        self.assertEqual(run_sql(rows_for("h", [30, 30, 30]), TODAY, 4), ["h"])
        self.assertEqual(run_sql(rows_for("h", [30, 30, 31]), TODAY, 4), [])


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(25)
        winners = 0
        for _ in range(1500):
            rows = random_rows(rng)
            threshold = Decimal(rng.choice(["3.5", "4", "4.2", "4.5"]))
            low, window, percent = rng.randint(1, 4), rng.randint(0, 6), rng.choice([0, 50, 75, 90, 100])
            options = dict(min_listings=low, window_days=window, recent_percent=percent)
            expected = brute(rows, TODAY, threshold, low, window, percent)
            winners += len(expected)
            self.assertEqual(find_super_hosts(rows, TODAY, threshold, **options), expected)
            self.assertEqual(run_sql(rows, TODAY, float(threshold), low, window, percent), expected)

            tracker = SuperHostTracker(threshold, **options)
            for row in rows:
                if row[3] <= TODAY:
                    tracker.record(row)
            self.assertEqual(tracker.super_hosts(TODAY), expected)

            homes = {f"{h}{i}": h for h in "ABCD" for i in range(1, rng.choice([5, 6]))}
            for average_of in ("reviews", "listings"):
                self.assertEqual(
                    find_super_hosts(rows, TODAY, threshold, listing_hosts=homes,
                                     average_of=average_of, **options),
                    brute(rows, TODAY, threshold, low, window, percent, homes, average_of))
        self.assertGreater(winners, 200)


if __name__ == "__main__":
    unittest.main()

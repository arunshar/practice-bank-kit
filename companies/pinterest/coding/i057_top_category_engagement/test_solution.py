import random
import sqlite3
import unittest
from datetime import date, timedelta
from fractions import Fraction

from solution import (
    SCHEMA,
    top_categories,
    top_categories_basic_sql,
    top_categories_by_users,
    unmapped_events,
)

TODAY = "2026-03-30"
NOON = "2026-03-15 12:00:00"


def make_db(events, pins):
    """events holds (user_id, pin_id, event_type, event_ts, country_code) tuples."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    conn.executemany(
        "INSERT INTO events VALUES (?, ?, ?, ?, ?, ?)",
        [(i, *event) for i, event in enumerate(events, 1)],
    )
    conn.executemany("INSERT INTO pin_info VALUES (?, ?)", sorted(pins.items()))
    return conn


def from_counts(counts, ts=NOON):
    """counts holds (country, category, impressions, clicks). Each pair gets one Pin."""
    pins, events = {}, []
    for pin, (country, category, impressions, clicks) in enumerate(counts, 1):
        pins[pin] = category
        events += [(1, pin, "impression", ts, country)] * impressions
        events += [(1, pin, "click", ts, country)] * clicks
    return events, pins


def in_window(events, today, days):
    last = date.fromisoformat(today)
    first = last - timedelta(days=days - 1)
    return [e for e in events if first <= date.fromisoformat(e[3][:10]) <= last]


def rank_rows(totals, min_bottom, max_rank):
    """totals maps (country, category) to [bottom, top]. Rates are exact fractions."""
    kept = {k: v for k, v in totals.items() if v[0] >= min_bottom}
    rows = []
    for (country, category), (bottom, top) in kept.items():
        rate = Fraction(top, bottom)
        higher = {Fraction(t, b) for (c, _), (b, t) in kept.items()
                  if c == country and Fraction(t, b) > rate}
        if len(higher) + 1 <= max_rank:
            rows.append((country, category, bottom, top, top / bottom, len(higher) + 1))
    return sorted(rows, key=lambda r: (r[0], r[5], r[1]))


def brute(events, pins, today, days=30, min_impressions=2, max_rank=2):
    totals = {}
    for _, pin, kind, _, country in in_window(events, today, days):
        if pin in pins:
            row = totals.setdefault((country, pins[pin]), [0, 0])
            row[kind == "click"] += 1
    return rank_rows(totals, min_impressions, max_rank)


def brute_users(events, pins, today):
    seen, clicked = {}, {}
    for user, pin, kind, _, country in in_window(events, today, 30):
        if pin in pins:
            box = seen if kind == "impression" else clicked
            box.setdefault((country, pins[pin]), set()).add(user)
    totals = {k: [len(v), len(v & clicked.get(k, set()))] for k, v in seen.items()}
    return rank_rows(totals, 2, 2)


def brute_unmapped(events, pins, today):
    totals = {}
    for _, pin, kind, _, country in in_window(events, today, 30):
        if pin not in pins:
            totals.setdefault(country, [0, 0])[kind == "click"] += 1
    return [(c, v[0], v[1]) for c, v in sorted(totals.items())]


class DbCase(unittest.TestCase):
    def db(self, events, pins):
        conn = make_db(events, pins)
        self.addCleanup(conn.close)
        return conn

    def counts(self, rows, ts=NOON):
        return self.db(*from_counts(rows, ts))


class BaseTests(DbCase):
    def test_source_example(self):
        conn = self.counts([("US", "travel", 2, 1), ("US", "food", 2, 1)])
        self.assertEqual(top_categories(conn, TODAY), [
            ("US", "food", 2, 1, 0.5, 1),
            ("US", "travel", 2, 1, 0.5, 1),
        ])

    def test_second_example(self):
        conn = self.counts([
            ("US", "travel", 2, 1), ("US", "home", 4, 1), ("US", "food", 4, 2),
            ("US", "diy", 1, 1), ("US", "art", 5, 1), ("CA", "food", 2, 0),
            ("CA", "art", 3, 0),
        ])
        expected = [
            ("CA", "art", 3, 0, 0.0, 1),
            ("CA", "food", 2, 0, 0.0, 1),
            ("US", "food", 4, 2, 0.5, 1),
            ("US", "travel", 2, 1, 0.5, 1),
            ("US", "home", 4, 1, 0.25, 2),
        ]
        self.assertEqual(top_categories(conn, TODAY), expected)
        self.assertEqual(top_categories_basic_sql(conn, TODAY), expected)

    def test_all_rows_tied_at_second_place(self):
        conn = self.counts([("US", "a", 2, 2), ("US", "b", 4, 1), ("US", "c", 8, 2),
                            ("US", "d", 12, 3), ("US", "e", 10, 1)])
        rows = top_categories(conn, TODAY)
        self.assertEqual([(r[1], r[5]) for r in rows],
                         [("a", 1), ("b", 2), ("c", 2), ("d", 2)])

    def test_rank_comes_before_category_in_the_output(self):
        conn = self.counts([("US", "a", 4, 1), ("US", "z", 2, 1)])
        self.assertEqual([r[1] for r in top_categories(conn, TODAY)], ["z", "a"])

    def test_dropped_pair_takes_no_rank(self):
        conn = self.counts([("US", "tiny", 1, 1), ("US", "a", 2, 1), ("US", "b", 4, 1)])
        rows = top_categories(conn, TODAY)
        self.assertEqual([(r[1], r[5]) for r in rows], [("a", 1), ("b", 2)])

    def test_clicks_only_pair_is_dropped(self):
        conn = self.counts([("US", "a", 0, 3)])
        self.assertEqual(top_categories(conn, TODAY), [])

    def test_rate_above_one(self):
        conn = self.counts([("US", "a", 2, 3)])
        self.assertEqual(top_categories(conn, TODAY), [("US", "a", 2, 3, 1.5, 1)])

    def test_pins_of_one_category_add_up(self):
        events = [(1, pin, "impression", NOON, "US") for pin in (1, 2)]
        events.append((1, 2, "click", NOON, "US"))
        conn = self.db(events, {1: "food", 2: "food"})
        self.assertEqual(top_categories(conn, TODAY), [("US", "food", 2, 1, 0.5, 1)])

    def test_window_edges(self):
        cases = [
            ("2026-02-28 23:59:59", False),
            ("2026-03-01 00:00:00", True),
            ("2026-03-30 00:00:00", True),
            ("2026-03-30 23:59:59", True),
            ("2026-03-31 00:00:00", False),
        ]
        for ts, counted in cases:
            with self.subTest(ts=ts):
                conn = self.counts([("US", "a", 2, 1)], ts)
                self.assertEqual(len(top_categories(conn, TODAY)), int(counted))
                self.assertEqual(len(top_categories_basic_sql(conn, TODAY)), int(counted))
                self.assertEqual(len(top_categories_by_users(conn, TODAY)), 0)

    def test_window_across_a_leap_day(self):
        conn = self.counts([("US", "a", 2, 1)], "2028-02-29 10:00:00")
        self.assertEqual(len(top_categories(conn, "2028-03-29")), 1)
        self.assertEqual(top_categories(conn, "2028-03-30"), [])

    def test_other_numbers(self):
        conn = self.counts([("US", "a", 3, 3), ("US", "b", 2, 1), ("US", "c", 4, 1)])
        self.assertEqual([r[1] for r in top_categories(conn, TODAY, max_rank=1)], ["a"])
        self.assertEqual([r[1] for r in top_categories(conn, TODAY, max_rank=3)],
                         ["a", "b", "c"])
        self.assertEqual([r[1] for r in top_categories(conn, TODAY, min_impressions=3)],
                         ["a", "c"])
        old = self.counts([("US", "a", 2, 1)], "2026-03-30 08:00:00")
        self.assertEqual(len(top_categories(old, TODAY, days=1)), 1)
        self.assertEqual(top_categories(old, "2026-03-31", days=1), [])
        self.assertEqual(top_categories(old, TODAY, min_impressions=10**30), [])
        self.assertEqual(len(top_categories(old, TODAY, max_rank=10**30)), 1)

    def test_empty_tables(self):
        conn = self.db([], {})
        self.assertEqual(top_categories(conn, TODAY), [])
        self.assertEqual(top_categories_basic_sql(conn, TODAY), [])
        self.assertEqual(top_categories_by_users(conn, TODAY), [])
        self.assertEqual(unmapped_events(conn, TODAY), [])

    def test_bad_arguments(self):
        conn = self.db([], {})
        arabic = "".join(chr(0x660 + int(c)) if c.isdigit() else c for c in TODAY)
        for today in ("", "2026-3-30", "20260330", "2026-02-30", "2026-03-30 ",
                      "2026-03-30\n", arabic, None, "9999-12-31", "0001-01-05"):
            with self.subTest(today=today), self.assertRaises(ValueError):
                top_categories(conn, today)
        for name in ("days", "min_impressions", "max_rank"):
            for value in (0, -1, True, 1.5, "2"):
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    top_categories(conn, TODAY, **{name: value})
        with self.assertRaises(ValueError):
            top_categories(conn, TODAY, days=10**30)


class VariantTests(DbCase):
    def test_users_are_counted_once(self):
        events = (
            [(1, 1, "impression", NOON, "US")] * 5
            + [(1, 1, "click", NOON, "US")] * 4
            + [(2, 1, "impression", NOON, "US"),
               (3, 1, "click", NOON, "US"),          # clicked but never saw it
               (7, 2, "impression", NOON, "US")]     # only one viewer of "art"
        )
        conn = self.db(events, {1: "food", 2: "art"})
        self.assertEqual(top_categories_by_users(conn, TODAY),
                         [("US", "food", 2, 1, 0.5, 1)])

    def test_users_cut_at_rank_two(self):
        pins = {1: "a", 2: "b", 3: "c"}
        events = [(u, p, "impression", NOON, "US") for p in pins for u in (1, 2, 3, 4)]
        for pin, clickers in ((1, 3), (2, 2), (3, 1)):
            events += [(u, pin, "click", NOON, "US") for u in range(1, clickers + 1)]
        rows = top_categories_by_users(self.db(events, pins), TODAY)
        self.assertEqual([(r[1], r[5]) for r in rows], [("a", 1), ("b", 2)])

    def test_unmapped(self):
        events = [
            (1, 9, "impression", NOON, "US"),
            (1, 9, "click", NOON, "US"),
            (1, 8, "impression", NOON, "US"),
            (1, 9, "click", NOON, "BR"),
            (1, 1, "impression", NOON, "US"),
            (1, 9, "impression", "2026-01-01 00:00:00", "US"),
        ]
        conn = self.db(events, {1: "food"})
        self.assertEqual(unmapped_events(conn, TODAY), [("BR", 0, 1), ("US", 2, 1)])


class RandomTests(DbCase):
    def test_against_brute_force(self):
        rng = random.Random(57)
        for trial in range(300):
            pins = {p: rng.choice("abcde") for p in range(1, 8) if rng.random() < 0.85}
            events = []
            for _ in range(rng.randrange(0, 90)):
                day = date(2026, 2, 26) + timedelta(days=rng.randrange(36))
                clock = rng.choice(["00:00:00", "12:30:00", "23:59:59"])
                events.append((
                    rng.randrange(1, 6),
                    rng.randrange(1, 8),
                    rng.choice(["impression", "impression", "click"]),
                    f"{day.isoformat()} {clock}",
                    rng.choice(["US", "CA"]),
                ))
            conn = self.db(events, pins)
            with self.subTest(trial=trial):
                expected = brute(events, pins, TODAY)
                self.assertEqual(top_categories(conn, TODAY), expected)
                self.assertEqual(top_categories_basic_sql(conn, TODAY), expected)
                self.assertEqual(top_categories_by_users(conn, TODAY),
                                 brute_users(events, pins, TODAY))
                self.assertEqual(unmapped_events(conn, TODAY),
                                 brute_unmapped(events, pins, TODAY))
                days, least, deepest = (rng.randrange(1, 35), rng.randrange(1, 5),
                                        rng.randrange(1, 4))
                self.assertEqual(
                    top_categories(conn, TODAY, days, least, deepest),
                    brute(events, pins, TODAY, days, least, deepest),
                )


class AdversarialTests(DbCase):
    def test_close_rates_are_not_tied(self):
        conn = self.counts([("US", "a", 3, 1), ("US", "b", 1000, 333)])
        rows = top_categories(conn, TODAY)
        self.assertEqual([(r[1], r[5]) for r in rows], [("a", 1), ("b", 2)])

    def test_click_from_another_country_stays_there(self):
        events = [(1, 1, "impression", NOON, "US")] * 2
        events.append((1, 1, "click", NOON, "CA"))
        conn = self.db(events, {1: ""})
        self.assertEqual(top_categories(conn, TODAY), [("US", "", 2, 0, 0.0, 1)])


if __name__ == "__main__":
    unittest.main()

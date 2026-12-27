import random
import unittest
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from solution import highly_active_report

TODAY = "2026-09-10"
THREE = ("home", "search", "related_pins")


def row(user, surface, day, country="US", clock="12:00:00"):
    stamp = None if day is None else f"{day} {clock}"
    return (1, user, "pin", surface, stamp, country)


def heavy(user, country="US", days=("07", "08", "09", "10"), surfaces=THREE):
    """All surfaces on the first day, then one surface on each later day."""
    first = f"2026-09-{days[0]}"
    out = [row(user, s, first, country) for s in surfaces]
    out += [row(user, "home", f"2026-09-{d}", country) for d in days[1:]]
    return out


def brute(rows, today):
    end = date.fromisoformat(today)
    window = [str(end - timedelta(days=i)) for i in range(7)]
    countries = {r[5] for r in rows if r[5] is not None}
    result = []
    for country in countries:
        mine = [r for r in rows
                if r[5] == country and r[1] is not None
                and r[4] is not None and r[4][:10] in window]
        users = {r[1] for r in mine}
        if not users:
            continue
        high = 0
        for user in users:
            days = {r[4][:10] for r in mine if r[1] == user}
            best = max(len({r[3] for r in mine
                            if r[1] == user and r[4][:10] == d and r[3] is not None})
                       for d in days)
            high += len(days) >= 4 and best >= 3
        pct = (Decimal(100 * high) / Decimal(len(users))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        result.append((country, len(users), high, float(pct)))
    return sorted(result, key=lambda r: (-r[3], r[0]))


class ReportTests(unittest.TestCase):
    def check(self, rows, expected, today=TODAY):
        self.assertEqual(highly_active_report(rows, today), expected)

    def test_source_example(self):
        rows = heavy("user_1") + [row("user_2", "home", "2026-09-10")]
        self.check(rows, [("US", 2, 1, 50.0)])

    def test_surfaces_spread_over_days(self):
        rows = [row("u", s, f"2026-09-0{d}")
                for d, s in zip((6, 7, 8, 9), THREE + ("home",))]
        self.check(rows, [("US", 1, 0, 0.0)])

    def test_exactly_three_days_is_not_enough(self):
        self.check(heavy("u", days=("08", "09", "10")), [("US", 1, 0, 0.0)])

    def test_two_surfaces_are_not_enough(self):
        self.check(heavy("u", surfaces=THREE[:2]), [("US", 1, 0, 0.0)])

    def test_repeated_surface_counts_once(self):
        self.check(heavy("u", surfaces=("home", "home", "search")),
                   [("US", 1, 0, 0.0)])

    def test_many_rows_on_one_day_are_one_day(self):
        rows = [row("u", s, "2026-09-10", clock=f"0{h}:00:00")
                for h, s in enumerate(THREE + ("home",))]
        self.check(rows, [("US", 1, 0, 0.0)])

    def test_first_day_of_window_is_included(self):
        rows = heavy("u", days=("04", "05", "06", "07"))
        self.check(rows, [("US", 1, 1, 100.0)])
        first_second = [row("v", "home", "2026-09-04", clock="00:00:00")]
        self.check(first_second, [("US", 1, 0, 0.0)])

    def test_eighth_day_is_excluded(self):
        self.check([row("u", "home", "2026-09-03", clock="23:59:59")], [])
        rows = heavy("u", days=("03", "05", "06", "07"))
        self.check(rows, [("US", 1, 0, 0.0)])

    def test_end_of_today_included_and_tomorrow_excluded(self):
        self.check([row("u", "home", TODAY, clock="23:59:59")],
                   [("US", 1, 0, 0.0)])
        self.check([row("u", "home", "2026-09-11", clock="00:00:00")], [])

    def test_window_crosses_a_year(self):
        rows = [row("u", "home", "2026-12-28"), row("v", "home", "2026-12-27")]
        self.check(rows, [("US", 1, 0, 0.0)], today="2027-01-03")

    def test_countries_are_judged_alone(self):
        split = (heavy("u", "US", days=("07", "08"))
                 + [row("u", "home", f"2026-09-{d}", "CA") for d in ("09", "10")])
        self.check(split, [("CA", 1, 0, 0.0), ("US", 1, 0, 0.0)])
        both = heavy("u", "US") + [row("u", "home", TODAY, "CA")]
        self.check(both, [("US", 1, 1, 100.0), ("CA", 1, 0, 0.0)])

    def test_surfaces_of_two_countries_do_not_add_up(self):
        rows = heavy("u", surfaces=THREE[:2]) + [row("u", THREE[2], "2026-09-07", "CA")]
        self.check(rows, [("CA", 1, 0, 0.0), ("US", 1, 0, 0.0)])

    def test_nulls(self):
        self.check(heavy("u", surfaces=("home", "search", None)),
                   [("US", 1, 0, 0.0)])
        self.check([row("u", None, TODAY)], [("US", 1, 0, 0.0)])
        self.check([row(None, "home", TODAY), row("u", "home", TODAY, None),
                    row("u", "home", None)], [])

    def test_duplicates_change_nothing(self):
        rows = heavy("u") + [row("v", "home", TODAY)]
        self.check(rows * 3, [("US", 2, 1, 50.0)])

    def test_two_decimals_and_half_rounds_up(self):
        third = heavy("a") + [row(u, "home", TODAY) for u in "bc"]
        self.check(third, [("US", 3, 1, 33.33)])
        two_thirds = heavy("a") + heavy("b") + [row("c", "home", TODAY)]
        self.check(two_thirds, [("US", 3, 2, 66.67)])
        halfway = heavy("a") + [row(f"u{i}", "home", TODAY) for i in range(31)]
        self.check(halfway, [("US", 32, 1, 3.13)])

    def test_tie_uses_country_code(self):
        rows = heavy("a", "US") + heavy("b", "BR") + [row("c", "home", TODAY, "AA")]
        self.check(rows, [("BR", 1, 1, 100.0), ("US", 1, 1, 100.0),
                          ("AA", 1, 0, 0.0)])

    def test_tie_is_on_the_rounded_value(self):
        # 99/199 is below 100/201, and both round to 49.75.
        rows = []
        for country, high, total in (("AA", 99, 199), ("BB", 100, 201)):
            for i in range(total):
                user = f"{country}{i}"
                rows += (heavy(user, country) if i < high
                         else [row(user, "home", TODAY, country)])
        self.check(rows, [("AA", 199, 99, 49.75), ("BB", 201, 100, 49.75)])

    def test_order_is_numeric(self):
        rows = heavy("a", "AA") + [row(f"u{i}", "home", TODAY, "AA") for i in range(10)]
        rows += heavy("b", "ZZ")
        self.check(rows, [("ZZ", 1, 1, 100.0), ("AA", 11, 1, 9.09)])

    def test_empty(self):
        self.check([], [])

    def test_bad_today(self):
        for bad in ("2026-9-10", "2026-02-30", "today", "", None, "2026-09-1\u0660"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                highly_active_report([], bad)

    def test_bad_rows(self):
        stamps = ("2026-09-10", "2026-09-10T12:00:00", "2026-09-31 00:00:00",
                  "2026-09-10 12:00:00+05:00", 20260910)
        for stamp in stamps:
            with self.subTest(stamp=stamp), self.assertRaises(ValueError):
                highly_active_report([(1, "u", "p", "home", stamp, "US")], TODAY)
        with self.assertRaises(ValueError):
            highly_active_report([(1, "u")], TODAY)

    def test_random_against_brute_force(self):
        rng = random.Random(56)
        nonzero = 0
        for trial in range(250):
            rows = []
            for _ in range(rng.randrange(0, 400)):
                day = f"2026-09-{rng.randrange(2, 13):02d}"
                clock = rng.choice(("00:00:00", "12:30:00", "23:59:59"))
                rows.append(row(
                    rng.choice(("a", "b", "c", "d", "e", "f", None)),
                    rng.choice(THREE + ("boards", None)),
                    None if rng.random() < 0.02 else day,
                    rng.choice(("US", "CA", "BR", None)),
                    clock))
            expected = brute(rows, TODAY)
            nonzero += any(r[2] for r in expected)
            with self.subTest(trial=trial):
                self.assertEqual(highly_active_report(rows, TODAY), expected)
        self.assertGreater(nonzero, 50)


class AdversarialTests(unittest.TestCase):
    def test_half_that_a_float_stores_low(self):
        # 3 of 4000 is exactly 0.075 percent.
        rows = heavy("a") + heavy("b") + heavy("c")
        rows += [row(f"u{i}", "home", TODAY) for i in range(3997)]
        self.assertEqual(highly_active_report(rows, TODAY), [("US", 4000, 3, 0.08)])

    def test_last_supported_day(self):
        with self.assertRaises(ValueError):
            highly_active_report([row("u", "home", "9999-12-31")], "9999-12-31")
        self.assertEqual(
            highly_active_report([row("u", "home", "9999-12-30")], "9999-12-30"),
            [("US", 1, 0, 0.0)])


if __name__ == "__main__":
    unittest.main()

import random
import unittest
from decimal import Decimal
from fractions import Fraction

from solution import ActiveLimitError, DeliveryBillingSystem, HistoricalRateBilling

HOUR = 3600
DAY = 86_400


def at(clock, day=0):
    """Turn 'HH:MM' on a given day into seconds."""
    hours, minutes = clock.split(":")
    return day * DAY + int(hours) * HOUR + int(minutes) * 60


def system_with(rates, **options):
    system = DeliveryBillingSystem(**options)
    for driver_id, rate in rates.items():
        system.add_driver(driver_id, rate)
    return system


class CostTests(unittest.TestCase):
    def test_source_one_hour(self):
        system = DeliveryBillingSystem()
        system.add_driver(1, 10.00)
        system.record_delivery(1, 100, 3700)
        self.assertEqual(system.get_total_cost(), 10.00)

    def test_source_ninety_minutes(self):
        system = system_with({1: 10.00})
        system.record_delivery(1, 0, 5400)
        self.assertEqual(system.get_total_cost(), 15.00)

    def test_empty(self):
        system = DeliveryBillingSystem()
        self.assertEqual(system.get_total_cost(), 0.0)
        self.assertEqual(system.get_unpaid_amount(), 0.0)
        self.assertEqual(system.max_simultaneous_drivers_in_past_24_hours(0), 0)
        self.assertEqual(system.peak_driver_windows_in_past_24_hours(DAY), (0, []))
        system.pay_up_to(10)

    def test_overlap_pays_in_full(self):
        system = system_with({1: 10, 2: 20})
        system.record_delivery(1, 0, HOUR)
        system.record_delivery(1, 0, HOUR)
        system.record_delivery(2, 1800, 5400)
        self.assertEqual(system.get_total_cost(), 40.0)

    def test_no_drift_over_many_records(self):
        system = system_with({1: 0.10})
        for i in range(10_000):
            system.record_delivery(1, i, i + HOUR)
        self.assertEqual(system.get_total_cost(), 1000.0)
        system.pay_up_to(10 * DAY)
        self.assertEqual(system.get_unpaid_amount(), 0.0)

    def test_one_second_delivery_keeps_fractional_cents(self):
        system = system_with({1: "10.00"})
        system.record_delivery(1, 5, 6)
        self.assertEqual(system.get_total_cost(), 1000 / 360_000)

    def test_zero_rate(self):
        system = system_with({1: 0})
        system.record_delivery(1, 0, HOUR)
        self.assertEqual(system.get_total_cost(), 0.0)

    def test_three_hour_boundary(self):
        system = system_with({1: 10})
        system.record_delivery(1, 0, 3 * HOUR)
        self.assertEqual(system.get_total_cost(), 30.0)
        with self.assertRaises(ValueError):
            system.record_delivery(1, 0, 3 * HOUR + 1)
        self.assertEqual(system.get_total_cost(), 30.0)

    def test_rate_text_is_plain_and_bounded(self):
        for rate in ["1_0", "\u0661\u0660", " 10 ", "1e2", "", "-0", "1000000.01", 1e308,
                     Decimal("1e999999999"), Decimal("1e-999999999"), Decimal("sNaN"),
                     Decimal("10." + "0" * 40 + "1")]:
            with self.subTest(rate=repr(rate)[:30]), self.assertRaises(ValueError):
                system_with({1: rate})
        for rate in [1_000_000, 1e6, "1000000.00", Decimal("1e6")]:
            system = system_with({1: rate})
            system.record_delivery(1, 0, HOUR)
            self.assertEqual(system.get_total_cost(), 1_000_000.0)

    def test_largest_timestamp(self):
        end = 2**63 - 1
        system = system_with({-1: 10, 0: 10})
        system.record_delivery(-1, end - HOUR, end)
        system.record_delivery(0, end - 1, end)
        self.assertEqual(
            system.peak_driver_windows_in_past_24_hours(end), (2, [(end - 1, end)])
        )
        system.pay_up_to(end)
        self.assertEqual(system.get_unpaid_amount(), 0.0)

    def test_bad_input(self):
        system = system_with({1: 10})
        for start, end in [(5, 5), (6, 5), (-1, 5), (0.0, 5), (0, True), (0, 2**63)]:
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                system.record_delivery(1, start, end)
        for rate in [-1, float("nan"), float("inf"), "ten", 1.005, True, None]:
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                system.add_driver(2, rate)
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                system.update_driver_rate(1, rate, 0)
        calls = [
            lambda: system.add_driver(1, 20),
            lambda: system.add_driver(True, 20),
            lambda: system.add_driver("7", 20),
            lambda: system.record_delivery(-1, 0, 5),
            lambda: system.record_delivery(99, 0, 5),
            lambda: system.update_driver_rate(99, 10, 0),
            lambda: system.update_driver_rate(1, 10, -1),
            lambda: system.get_driver_unpaid_amount(99),
            lambda: system.pay_up_to(-1),
            lambda: system.max_simultaneous_drivers_in_past_24_hours(-1),
            lambda: system.max_simultaneous_drivers_in_past_24_hours(1.5),
            lambda: DeliveryBillingSystem(max_active_per_driver=0),
        ]
        for i, call in enumerate(calls):
            with self.subTest(call=i), self.assertRaises(ValueError):
                call()
        self.assertEqual(system.get_total_cost(), 0.0)


class RateChangeTests(unittest.TestCase):
    def test_start_rate_prices_whole_delivery(self):
        system = system_with({1: 15.15})
        system.update_driver_rate(1, 30, at("04:30"))
        system.record_delivery(1, at("04:15"), at("05:15"))
        self.assertEqual(system.get_total_cost(), 15.15)
        system.record_delivery(1, at("04:40"), at("05:40"))
        self.assertEqual(system.get_total_cost(), 45.15)

    def test_split_pricing(self):
        system = system_with({1: 10}, split_on_rate_change=True)
        system.update_driver_rate(1, 40, 2 * HOUR)
        system.update_driver_rate(1, 20, HOUR)
        system.record_delivery(1, 1800, 1800 + 2 * HOUR)
        # Half an hour at 10, one hour at 20 and half an hour at 40.
        self.assertEqual(system.get_total_cost(), 45.0)
        system.record_delivery(1, 0, HOUR)
        self.assertEqual(system.get_total_cost(), 55.0)

    def test_recorded_delivery_is_not_repriced(self):
        system = system_with({1: 10})
        system.record_delivery(1, HOUR, 2 * HOUR)
        system.update_driver_rate(1, 99, 0)
        self.assertEqual(system.get_total_cost(), 10.0)
        system.pay_up_to(2 * HOUR)
        self.assertEqual(system.get_unpaid_amount(), 0.0)
        system.record_delivery(1, HOUR, 2 * HOUR)
        self.assertEqual(system.get_unpaid_amount(), 99.0)


class PaymentTests(unittest.TestCase):
    def test_cutoff_is_inclusive_and_total_is_unchanged(self):
        system = system_with({1: 10, 2: 20})
        system.record_delivery(1, 0, HOUR)
        system.record_delivery(2, 1, HOUR + 1)
        system.pay_up_to(HOUR - 1)
        self.assertEqual(system.get_unpaid_amount(), 30.0)
        system.pay_up_to(HOUR)
        self.assertEqual(system.get_unpaid_amount(), 20.0)
        self.assertEqual(system.get_total_cost(), 30.0)

    def test_same_then_earlier_cutoff_changes_nothing(self):
        system = system_with({1: 10})
        for start in (0, HOUR, 2 * HOUR):
            system.record_delivery(1, start, start + HOUR)
        system.pay_up_to(2 * HOUR)
        for cutoff in (2 * HOUR, HOUR, 0):
            system.pay_up_to(cutoff)
            self.assertEqual(system.get_unpaid_amount(), 10.0)

    def test_late_record_waits_for_the_next_payment(self):
        system = system_with({1: 10})
        system.pay_up_to(5 * HOUR)
        system.record_delivery(1, 0, HOUR)
        self.assertEqual(system.get_unpaid_amount(), 10.0)
        system.pay_up_to(5 * HOUR)
        self.assertEqual(system.get_unpaid_amount(), 0.0)

    def test_owed_to_one_driver(self):
        system = system_with({1: 10, 2: 20, 3: 30})
        system.record_delivery(1, 0, HOUR)
        system.record_delivery(1, HOUR, 2 * HOUR)
        system.record_delivery(2, 0, HOUR)
        system.pay_up_to(HOUR)
        owed = [system.get_driver_unpaid_amount(d) for d in (1, 2, 3)]
        self.assertEqual(owed, [10.0, 0.0, 0.0])


class PeakTests(unittest.TestCase):
    def test_source_one_driver_overlapping_himself(self):
        system = system_with({1: 10})
        system.record_delivery(1, at("01:00"), at("02:00"))
        system.record_delivery(1, at("01:30"), at("03:00"))
        now = at("04:00")
        self.assertEqual(system.max_simultaneous_drivers_in_past_24_hours(now), 1)
        self.assertEqual(
            system.peak_driver_windows_in_past_24_hours(now),
            (1, [(at("01:00"), at("03:00"))]),
        )

    def test_touching_drivers_do_not_overlap(self):
        system = system_with({1: 10, 2: 10})
        system.record_delivery(1, 100, 200)
        system.record_delivery(2, 200, 300)
        self.assertEqual(
            system.peak_driver_windows_in_past_24_hours(1000), (1, [(100, 300)])
        )

    def test_several_peak_windows(self):
        system = system_with({1: 10, 2: 10, 3: 10})
        for driver_id, start, end in [(1, 0, 100), (2, 50, 60), (3, 60, 70), (2, 90, 200)]:
            system.record_delivery(driver_id, start, end)
        self.assertEqual(
            system.peak_driver_windows_in_past_24_hours(500), (2, [(50, 70), (90, 100)])
        )

    def test_old_edge_of_window(self):
        system = system_with({1: 10, 2: 10})
        system.record_delivery(1, 100, 200)
        system.record_delivery(2, 150, 201)
        peak = system.max_simultaneous_drivers_in_past_24_hours
        self.assertEqual(peak(DAY + 199), 2)
        self.assertEqual(peak(DAY + 200), 1)
        self.assertEqual(peak(DAY + 201), 0)
        self.assertEqual(
            system.peak_driver_windows_in_past_24_hours(DAY + 199), (2, [(199, 200)])
        )

    def test_new_edge_of_window(self):
        system = system_with({1: 10, 2: 10})
        system.record_delivery(1, 100, 100 + 3 * HOUR)
        system.record_delivery(2, 200, 300)
        self.assertEqual(system.max_simultaneous_drivers_in_past_24_hours(99), 0)
        self.assertEqual(system.peak_driver_windows_in_past_24_hours(100), (1, [(100, 100)]))
        self.assertEqual(system.peak_driver_windows_in_past_24_hours(199), (1, [(100, 199)]))
        self.assertEqual(system.peak_driver_windows_in_past_24_hours(200), (2, [(200, 200)]))

    def test_payment_does_not_hide_activity(self):
        system = system_with({1: 10, 2: 10})
        system.record_delivery(1, 0, 100)
        system.record_delivery(2, 50, 150)
        system.pay_up_to(DAY)
        self.assertEqual(system.max_simultaneous_drivers_in_past_24_hours(200), 2)


class ActiveLimitTests(unittest.TestCase):
    def test_limit_of_three(self):
        system = system_with({1: 10, 2: 10}, max_active_per_driver=3)
        for start in (0, 10, 20):
            system.record_delivery(1, start, 100)
        with self.assertRaises(ActiveLimitError):
            system.record_delivery(1, 99, 200)
        total = system.get_total_cost()
        self.assertEqual(total, 1000 * 270 / 360_000)
        system.record_delivery(1, 100, 200)
        system.record_delivery(2, 0, 100)
        self.assertGreater(system.get_total_cost(), total)

    def test_overlaps_that_do_not_share_an_instant(self):
        system = system_with({1: 10}, max_active_per_driver=2)
        for start, end in [(0, 10), (10, 20), (20, 30)]:
            system.record_delivery(1, start, end)
        system.record_delivery(1, 0, 30)  # three neighbours, but one at a time
        with self.assertRaises(ActiveLimitError):
            system.record_delivery(1, 29, 40)

    def test_long_delivery_that_ends_later_still_counts(self):
        system = system_with({1: 10}, max_active_per_driver=1)
        system.record_delivery(1, 9, 9 + 3 * HOUR)
        with self.assertRaises(ActiveLimitError):
            system.record_delivery(1, 0, 10)
        system.record_delivery(1, 0, 9)


class HistoricalRateTests(unittest.TestCase):
    def test_source_rounding_happens_once(self):
        system = HistoricalRateBilling()
        system.add_driver(1, 15.15)
        self.assertTrue(system.record_delivery("a", 1, 0, 5400))
        self.assertEqual(system.get_exact_total(), Fraction("22.725"))
        self.assertEqual(system.get_total_cost(), "22.73")
        self.assertEqual(system.get_total_cost(), "22.73")
        self.assertTrue(system.record_delivery("b", 1, 0, 1800))
        self.assertEqual(system.get_exact_total(), Fraction("30.3"))
        self.assertEqual(system.get_total_cost(), "30.30")

    def test_source_rate_change(self):
        for start, end, cost in [("04:15", "05:15", "15.15"), ("04:40", "05:40", "30.00")]:
            system = HistoricalRateBilling()
            system.add_driver(1, 15.15)
            system.update_driver_rate(1, 30, at("04:30"))
            system.record_delivery(1, 1, at(start), at(end))
            self.assertEqual(system.get_total_cost(), cost)

    def test_start_exactly_at_the_change(self):
        system = HistoricalRateBilling()
        system.add_driver(1, 10)
        system.update_driver_rate(1, 20, 1000)
        system.record_delivery("before", 1, 999, 999 + HOUR)
        self.assertEqual(system.get_total_cost(), "10.00")
        system.record_delivery("at", 1, 1000, 1000 + HOUR)
        self.assertEqual(system.get_total_cost(), "30.00")

    def test_updates_in_any_order_and_same_instant(self):
        system = HistoricalRateBilling()
        system.add_driver(1, 10)
        system.update_driver_rate(1, 40, 4000)
        system.update_driver_rate(1, 20, 2000)
        system.update_driver_rate(1, 25, 2000)
        system.record_delivery("x", 1, 3000, 3000 + HOUR)
        self.assertEqual(system.get_total_cost(), "25.00")
        system.update_driver_rate(1, 99, 0)
        self.assertEqual(system.get_total_cost(), "25.00")

    def test_repeated_id_is_ignored(self):
        system = HistoricalRateBilling()
        system.add_driver(1, 10)
        system.add_driver(2, 50)
        self.assertTrue(system.record_delivery("a", 1, 0, HOUR))
        self.assertFalse(system.record_delivery("a", 1, 0, HOUR))
        self.assertFalse(system.record_delivery("a", 2, 0, 2 * HOUR))
        self.assertTrue(system.record_delivery("b", 1, 0, HOUR))
        self.assertEqual(system.get_total_cost(), "20.00")

    def test_three_hour_edge(self):
        system = HistoricalRateBilling()
        system.add_driver(1, 10)
        self.assertFalse(system.record_delivery("a", 1, 0, 3 * HOUR + 1))
        self.assertEqual(system.get_total_cost(), "0.00")
        self.assertTrue(system.record_delivery("a", 1, 0, 3 * HOUR))
        self.assertEqual(system.get_total_cost(), "30.00")

    def test_half_cent_rules(self):
        # Rate 0.01 for half an hour is exactly half a cent.
        for rule, expected in [("half_up", ["0.01", "0.01", "0.02"]),
                               ("half_even", ["0.00", "0.01", "0.02"])]:
            system = HistoricalRateBilling(rule)
            system.add_driver(1, 0.01)
            seen = []
            for i in range(3):
                system.record_delivery(i, 1, 0, 1800)
                seen.append(system.get_total_cost())
            self.assertEqual(seen, expected)
        system = HistoricalRateBilling("half_even")
        system.add_driver(1, 0.01)
        system.record_delivery(1, 1, 0, 1801)
        self.assertEqual(system.get_total_cost(), "0.01")

    def test_one_second_jobs_add_up(self):
        system = HistoricalRateBilling()
        system.add_driver(1, 1)
        for i in range(HOUR):
            system.record_delivery(i, 1, i, i + 1)
            if i % 100 == 0:
                system.get_total_cost()
        self.assertEqual(system.get_total_cost(), "1.00")

    def test_format(self):
        system = HistoricalRateBilling()
        self.assertEqual(system.get_total_cost(), "0.00")
        system.add_driver(1, Decimal("135.30"))
        system.record_delivery(1, 1, 0, HOUR)
        self.assertEqual(system.get_total_cost(), "135.30")

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            HistoricalRateBilling("down")
        system = HistoricalRateBilling()
        system.add_driver(1, 10)
        for args in [("a", 9, 0, 5), ("a", 1, 5, 5), ("a", 1, 6, 5), ("a", 1, -5, 5),
                     (None, 1, 0, 5), (True, 1, 0, 5), (1.0, 1, 0, 5)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                system.record_delivery(*args)
        self.assertTrue(system.record_delivery("a", 1, 0, 5))


class RandomizedTests(unittest.TestCase):
    """Compare against a direct model that keeps a plain list and loops over seconds."""

    def test_main_system(self):
        rng = random.Random(20261226)
        for trial in range(150):
            split = trial % 2 == 1
            limit = rng.choice([None, None, 1, 2, 3])
            system = DeliveryBillingSystem(split, limit)
            rates = {}
            for d in range(4):
                cents = rng.randint(0, 5000)
                rates[d] = [(-1, 0, cents)]
                system.add_driver(d, cents / 100)
            # The base is a day in, so some records sit on the old edge of the window.
            rows = []  # [driver, start, end, cent_seconds, paid]

            def rate_at(d, t):
                return max(r for r in rates[d] if r[0] <= t)[2]

            for step in range(40):
                action = rng.random()
                d = rng.randrange(4)
                if action < 0.55:
                    s = rng.choice([0, DAY]) + rng.randint(0, 60)
                    e = s + rng.randint(1, 25)
                    crowded = limit is not None and any(
                        sum(r[0] == d and r[1] <= t < r[2] for r in rows) >= limit
                        for t in range(s, e)
                    )
                    if crowded:
                        with self.assertRaises(ActiveLimitError):
                            system.record_delivery(d, s, e)
                    else:
                        system.record_delivery(d, s, e)
                        units = sum(rate_at(d, t if split else s) for t in range(s, e))
                        rows.append([d, s, e, units, False])
                elif action < 0.7:
                    t, cents = rng.choice([0, DAY]) + rng.randint(0, 80), rng.randint(0, 5000)
                    system.update_driver_rate(d, cents / 100, t)
                    rates[d].append((t, step + 1, cents))
                elif action < 0.85:
                    cutoff = rng.choice([0, DAY]) + rng.randint(0, 90)
                    system.pay_up_to(cutoff)
                    for r in rows:
                        if r[2] <= cutoff:
                            r[4] = True
                else:
                    self.check_peak(system, rows, DAY + rng.randint(0, 90))
                    self.check_peak(system, rows, rng.randint(0, 90))
                self.assertEqual(system.get_total_cost(), sum(r[3] for r in rows) / 360_000)
                unpaid = [r for r in rows if not r[4]]
                self.assertEqual(system.get_unpaid_amount(), sum(r[3] for r in unpaid) / 360_000)
                self.assertEqual(
                    system.get_driver_unpaid_amount(d),
                    sum(r[3] for r in unpaid if r[0] == d) / 360_000,
                )

    def check_peak(self, system, rows, now):
        low = now - DAY
        # Activity exists only near second 0 and near second DAY.
        seconds = [t for base in (0, DAY) for t in range(base, base + 100) if low <= t <= now]
        count = {t: len({r[0] for r in rows if r[1] <= t < r[2]}) for t in seconds}
        best = max(count.values(), default=0)
        windows = []
        if best:
            for t in seconds:
                if count[t] == best:
                    if windows and windows[-1][1] == t:
                        windows[-1][1] = t + 1
                    else:
                        windows.append([t, t + 1])
        expected = [(s, min(e, now)) for s, e in windows]
        self.assertEqual(system.max_simultaneous_drivers_in_past_24_hours(now), best)
        self.assertEqual(system.peak_driver_windows_in_past_24_hours(now), (best, expected))

    def test_historical_variant(self):
        rng = random.Random(7)
        for _ in range(150):
            rule = rng.choice(["half_up", "half_even"])
            system = HistoricalRateBilling(rule)
            system.add_driver(1, 10)
            changes, accepted, total = [(-1, 0, 1000)], set(), Fraction(0)
            for step in range(30):
                if rng.random() < 0.3:
                    t, cents = rng.randint(0, 20_000), rng.randint(0, 400)
                    system.update_driver_rate(1, Decimal(cents) / 100, t)
                    changes.append((t, step + 1, cents))
                    continue
                key = rng.randint(0, 25)
                start = rng.randint(0, 20_000)
                length = rng.choice([1, 900, 1800, 3600, 10_800, 10_801])
                take = key not in accepted and length <= 10_800
                self.assertEqual(system.record_delivery(key, 1, start, start + length), take)
                if take:
                    accepted.add(key)
                    cents = max(c for c in changes if c[0] <= start)[2]
                    total += Fraction(cents * length, 360_000)
                self.assertEqual(system.get_exact_total(), total)
                if rule == "half_even":
                    cents = round(total * 100)  # Fraction rounds ties to even
                else:
                    cents = int(total * 100 + Fraction(1, 2))
                self.assertEqual(system.get_total_cost(), f"{cents // 100}.{cents % 100:02d}")


if __name__ == "__main__":
    unittest.main()

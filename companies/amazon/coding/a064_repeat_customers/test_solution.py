import os
import random
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone

from solution import (
    RepeatCustomerCounter,
    SlidingRepeatCounter,
    count_repeat_customers,
    count_repeat_customers_between,
    count_repeat_customers_large,
    repeat_counts_by_period,
)

DAY = 86400
BAD_RECORDS = [
    ("", 0), (None, 0), (7, 0),
    ("ann", -1), ("ann", True), ("ann", 1.5), ("ann", "0"), ("ann", None),
    ("ann", 10**18),
]
BAD_COUNTS = [0, -1, True, 2.0, "3", None]


def noon(day_of_january):
    """Noon UTC on the given day of January 1970."""
    return (day_of_january - 1) * DAY + DAY // 2


def dates_by_customer(records, offset=0):
    """Brute force: every date number of every customer, by plain arithmetic."""
    seen = {}
    for customer, time in records:
        seen.setdefault(customer, set()).add((time + offset) // DAY)
    return seen


def brute(records, offset=0):
    return sum(len(d) >= 2 for d in dates_by_customer(records, offset).values())


def random_records(rng, size, customers=6, span=6 * DAY):
    # Half of the times sit within one second of midnight UTC.
    out = []
    for _ in range(size):
        time = rng.randrange(span)
        if rng.random() < 0.5:
            time = max(0, time // DAY * DAY + rng.choice([-1, 0, 1]))
        out.append(("c%d" % rng.randrange(customers), time))
    return out


class BatchTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_repeat_customers(
            [("ann", 0), ("ann", 3600), ("bob", 0), ("bob", 90000)]), 1)
        self.assertEqual(count_repeat_customers(
            [("ann", 200000), ("ann", 0), ("ann", 100000)]), 1)
        self.assertEqual(count_repeat_customers([]), 0)

    def test_midnight_and_zone(self):
        records = [("ann", 86399), ("ann", 86400)]
        self.assertEqual(count_repeat_customers(records), 1)
        west = timezone(timedelta(hours=-5))
        self.assertEqual(count_repeat_customers(records, west), 0)
        # Local midnight at UTC-5 is 05:00 UTC.
        local = [("ann", 5 * 3600 - 1), ("ann", 5 * 3600)]
        self.assertEqual(count_repeat_customers(local, west), 1)
        self.assertEqual(count_repeat_customers(local), 0)

    def test_same_date_and_duplicates(self):
        self.assertEqual(count_repeat_customers([("ann", 0)] * 5), 0)
        self.assertEqual(count_repeat_customers([("ann", 0), ("ann", 86399)]), 0)

    def test_return_to_first_date_counts_once(self):
        times = [0, DAY, 0, 2 * DAY, DAY, 0]
        self.assertEqual(count_repeat_customers([("ann", t) for t in times]), 1)

    def test_ids_are_exact(self):
        self.assertEqual(count_repeat_customers([("Ann", 0), ("ann", DAY)]), 0)

    def test_dates_far_apart(self):
        # Same day of the month and of the year, but different dates.
        self.assertEqual(count_repeat_customers([("ann", 0), ("ann", 31 * DAY)]), 1)
        self.assertEqual(count_repeat_customers([("ann", 0), ("ann", 365 * DAY)]), 1)

    def test_one_pass_iterator(self):
        self.assertEqual(count_repeat_customers(("ann", d * DAY) for d in range(3)), 1)

    def test_daylight_saving_zone(self):
        try:
            from zoneinfo import ZoneInfo
            zone = ZoneInfo("America/New_York")
        except Exception:
            self.skipTest("no time zone database")
        # 23:30 on 30 June and 00:30 on 1 July in New York, where summer is UTC-4.
        first = int(datetime(2026, 7, 1, 3, 30, tzinfo=timezone.utc).timestamp())
        records = [("ann", first), ("ann", first + 3600)]
        self.assertEqual(count_repeat_customers(records, zone), 1)
        # The winter offset puts both on 30 June.
        self.assertEqual(
            count_repeat_customers(records, timezone(timedelta(hours=-5))), 0)

    def test_bad_input(self):
        for record in BAD_RECORDS:
            with self.subTest(record=record), self.assertRaises(ValueError):
                count_repeat_customers([("ok", 0), record])
        for zone in ("UTC", None, 0):
            with self.subTest(zone=zone), self.assertRaises(ValueError):
                count_repeat_customers([], zone)

    def test_random(self):
        rng = random.Random(64)
        for _ in range(300):
            records = random_records(rng, rng.randrange(25))
            for hours in (-5, 0, 9):
                zone = timezone(timedelta(hours=hours))
                self.assertEqual(count_repeat_customers(records, zone),
                                 brute(records, hours * 3600))


class StreamingTest(unittest.TestCase):
    def test_example(self):
        c = RepeatCustomerCounter()
        self.assertEqual(c.count(), 0)
        self.assertIs(c.record("ann", 90000), False)
        self.assertIs(c.record("ann", 0), True)
        self.assertIs(c.record("ann", 200000), False)
        self.assertEqual(c.count(), 1)

    def test_rejected_call_changes_nothing(self):
        c = RepeatCustomerCounter()
        c.record("ann", 0)
        for record in BAD_RECORDS:
            with self.subTest(record=record), self.assertRaises(ValueError):
                c.record(*record)
        self.assertEqual(c.count(), 0)
        self.assertIs(c.record("ann", DAY), True)
        with self.assertRaises(ValueError):
            RepeatCustomerCounter("UTC")

    def test_every_prefix(self):
        rng = random.Random(65)
        for _ in range(100):
            records = random_records(rng, 30)
            c = RepeatCustomerCounter()
            before = 0
            for i, (customer, time) in enumerate(records, 1):
                became = c.record(customer, time)
                now = brute(records[:i])
                self.assertEqual(c.count(), now)
                self.assertIs(became, now > before)
                before = now


class FixedWindowTest(unittest.TestCase):
    def test_edges(self):
        records = [("ann", 0), ("ann", DAY)]
        self.assertEqual(count_repeat_customers_between(records, 0, DAY), 0)
        self.assertEqual(count_repeat_customers_between(records, 0, DAY + 1), 1)
        self.assertEqual(count_repeat_customers_between(records, 1, DAY + 1), 0)
        self.assertEqual(count_repeat_customers_between(records, 0, 0), 0)

    def test_bad_input(self):
        for start, end in [(2, 1), (-1, 1), (0, True), (0, 1.0), (None, 1)]:
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                count_repeat_customers_between([], start, end)
        for record in BAD_RECORDS:
            with self.subTest(record=record), self.assertRaises(ValueError):
                count_repeat_customers_between([record], 5, 5)

    def test_random(self):
        rng = random.Random(66)
        for _ in range(400):
            records = random_records(rng, rng.randrange(25))
            start, end = sorted(rng.choice([rng.randrange(6 * DAY),
                                            rng.randrange(7) * DAY]) for _ in "ab")
            inside = [r for r in records if start <= r[1] < end]
            self.assertEqual(count_repeat_customers_between(records, start, end),
                             brute(inside))


class PeriodTest(unittest.TestCase):
    def test_example(self):
        records = [("ann", noon(1)), ("ann", noon(2)), ("bob", noon(2)),
                   ("bob", noon(3)), ("bob", noon(7))]
        self.assertEqual(
            repeat_counts_by_period(records, 2, date(1970, 1, 1)),
            [(date(1970, 1, 1), 1), (date(1970, 1, 3), 0),
             (date(1970, 1, 5), 0), (date(1970, 1, 7), 0)])

    def test_anchor_after_the_entries(self):
        records = [("bob", noon(3)), ("bob", noon(2))]
        self.assertEqual(repeat_counts_by_period(records, 2, date(1970, 1, 6)),
                         [(date(1970, 1, 2), 1)])

    def test_empty_and_one_day(self):
        self.assertEqual(repeat_counts_by_period([], 3, date(1970, 1, 1)), [])
        self.assertEqual(
            repeat_counts_by_period([("a", 0), ("a", DAY)], 1, date(1970, 1, 1)),
            [(date(1970, 1, 1), 0), (date(1970, 1, 2), 0)])

    def test_bad_input(self):
        for days in BAD_COUNTS:
            with self.subTest(days=days), self.assertRaises(ValueError):
                repeat_counts_by_period([], days, date(1970, 1, 1))
        for anchor in ("1970-01-01", None, datetime(1970, 1, 1)):
            with self.subTest(anchor=anchor), self.assertRaises(ValueError):
                repeat_counts_by_period([], 1, anchor)
        for record in BAD_RECORDS:
            with self.subTest(record=record), self.assertRaises(ValueError):
                repeat_counts_by_period([record], 1, date(1970, 1, 1))
        with self.assertRaises(ValueError):
            repeat_counts_by_period([], 1, date(1970, 1, 1), "UTC")
        with self.assertRaises(ValueError):  # the block would start before year 1
            repeat_counts_by_period([("a", 0)], 10**7, date(1970, 1, 2))

    def test_random(self):
        rng = random.Random(67)
        epoch = date(1970, 1, 1)
        for _ in range(300):
            records = random_records(rng, rng.randrange(1, 25), span=12 * DAY)
            days = rng.randrange(1, 6)
            anchor = epoch + timedelta(days=rng.randrange(-8, 20))
            got = repeat_counts_by_period(records, days, anchor)
            entry_dates = [epoch + timedelta(days=t // DAY) for _, t in records]
            self.assertLessEqual(got[0][0], min(entry_dates))
            self.assertLess(min(entry_dates), got[0][0] + timedelta(days=days))
            self.assertLessEqual(got[-1][0], max(entry_dates))
            self.assertLess(max(entry_dates), got[-1][0] + timedelta(days=days))
            for i, (first, count) in enumerate(got):
                self.assertEqual((first - anchor).days % days, 0)
                self.assertEqual(first, got[0][0] + timedelta(days=days * i))
                last = first + timedelta(days=days)
                inside = [r for r, d in zip(records, entry_dates) if first <= d < last]
                self.assertEqual(count, brute(inside))


class SlidingTest(unittest.TestCase):
    def test_example(self):
        c = SlidingRepeatCounter(3)
        c.record("ann", noon(1))
        c.record("ann", noon(2))
        self.assertEqual(c.count(noon(2)), 1)
        self.assertEqual(c.count(noon(3)), 1)
        self.assertEqual(c.count(noon(4)), 0)
        c.record("ann", noon(3))
        self.assertEqual(c.count(noon(4)), 1)
        self.assertEqual(c.count(noon(6)), 0)

    def test_window_moves_at_midnight(self):
        c = SlidingRepeatCounter(2)
        c.record("ann", 0)
        c.record("ann", DAY)
        self.assertEqual(c.count(2 * DAY - 1), 1)
        self.assertEqual(c.count(2 * DAY), 0)

    def test_customers_are_forgotten(self):
        c = SlidingRepeatCounter(2)
        self.assertEqual(c.stored_customers(), 0)
        for i in range(50):
            c.record("c%d" % i, noon(1))
        self.assertEqual(c.stored_customers(), 50)
        c.count(noon(2))
        self.assertEqual(c.stored_customers(), 50)
        c.record("new", noon(3))
        self.assertEqual(c.stored_customers(), 1)
        c.record("late", noon(1))
        self.assertEqual(c.stored_customers(), 1)
        self.assertEqual(c.count(noon(20000)), 0)
        self.assertEqual(c.stored_customers(), 0)

    def test_one_day_window(self):
        c = SlidingRepeatCounter(1)
        for day in (1, 2, 3):
            c.record("ann", noon(day))
            self.assertEqual(c.count(noon(day)), 0)

    def test_huge_window(self):
        c = SlidingRepeatCounter(10**12)
        c.record("ann", 0)
        c.record("ann", noon(20000))
        self.assertEqual(c.count(noon(20001)), 1)

    def test_clock_and_bad_input(self):
        c = SlidingRepeatCounter(3)
        c.record("ann", 100)
        with self.assertRaises(ValueError):
            c.count(99)
        for now in (-1, True, 1.0, None, 10**18):
            with self.subTest(now=now), self.assertRaises(ValueError):
                c.count(now)
        for record in BAD_RECORDS:
            with self.subTest(record=record), self.assertRaises(ValueError):
                c.record(*record)
        with self.assertRaises(ValueError):
            c.record("", noon(9))  # must not move the clock
        self.assertEqual(c.count(100), 0)
        for days in BAD_COUNTS:
            with self.subTest(days=days), self.assertRaises(ValueError):
                SlidingRepeatCounter(days)
        with self.assertRaises(ValueError):
            SlidingRepeatCounter(1, "UTC")

    def test_zone(self):
        c = SlidingRepeatCounter(2, timezone(timedelta(hours=-5)))
        c.record("ann", 5 * 3600 - 1)
        c.record("ann", 5 * 3600)
        self.assertEqual(c.count(DAY + 5 * 3600 - 1), 1)
        self.assertEqual(c.count(DAY + 5 * 3600), 0)

    def test_local_date_that_steps_back(self):
        try:
            from zoneinfo import ZoneInfo
            zone = ZoneInfo("America/St_Johns")
        except Exception:
            self.skipTest("no time zone database")
        # On 7 Nov 2010 the clocks there went from 00:01 back to 23:01 on 6 Nov.
        first = int(datetime(2010, 11, 7, 2, 30, 30, tzinfo=timezone.utc).timestamp())
        c = SlidingRepeatCounter(2, zone)
        c.record("ann", first)          # 7 November, 00:00:30
        c.record("ann", first + 1800)   # 6 November, 23:30:30
        self.assertEqual(c.count(first + 1800), 1)
        self.assertEqual(c.count(first + 30 * DAY), 0)
        self.assertEqual(c.stored_customers(), 0)

    def test_late_entry_with_a_later_local_date(self):
        try:
            from zoneinfo import ZoneInfo
            zone = ZoneInfo("America/St_Johns")
        except Exception:
            self.skipTest("no time zone database")
        first = int(datetime(2010, 11, 7, 2, 30, 30, tzinfo=timezone.utc).timestamp())
        c = SlidingRepeatCounter(2, zone)
        c.record("ann", first + 1800)   # 6 November, 23:30:30, after the change
        c.record("ann", first)          # late: 7 November, 00:00:30, before the change
        self.assertEqual(c.count(first + 1800), 1)
        self.assertEqual(c.count(first + 30 * DAY), 0)
        self.assertEqual(c.stored_customers(), 0)

    def test_one_loyal_customer_does_not_fill_memory(self):
        import tracemalloc
        c = SlidingRepeatCounter(10**6)
        c.record("ann", 0)
        tracemalloc.start()
        for day in range(1, 20000):
            c.record("ann", day * DAY)
        used = tracemalloc.get_traced_memory()[0]
        tracemalloc.stop()
        self.assertEqual(c.count(20000 * DAY), 1)
        self.assertLess(used, 100_000)  # one map entry per past date needs megabytes

    def test_random_with_late_entries(self):
        rng = random.Random(68)
        for _ in range(300):
            days = rng.randrange(1, 6)
            c = SlidingRepeatCounter(days)
            history, clock = [], 0
            for _ in range(60):
                if rng.random() < 0.5:
                    clock += rng.choice([0, 1, DAY // 2, DAY, DAY, 3 * DAY])
                    now = clock
                else:
                    now = max(0, clock + rng.randrange(-7 * DAY, DAY))
                    customer = "c%d" % rng.randrange(4)
                    c.record(customer, now)
                    history.append((customer, now))
                    clock = max(clock, now)
                first = clock // DAY - days + 1
                live = [r for r in history if r[1] // DAY >= first]
                if rng.random() < 0.7:
                    self.assertEqual(c.count(clock), brute(live))
                    self.assertEqual(c.stored_customers(), len({r[0] for r in live}))


class LargeLogTest(unittest.TestCase):
    def test_matches_and_cleans_up(self):
        rng = random.Random(69)
        with tempfile.TemporaryDirectory() as folder:
            for max_files in (1, 2, 7):
                for _ in range(15):
                    records = random_records(rng, 60, customers=25)
                    got = count_repeat_customers_large(iter(records), max_files, folder)
                    self.assertEqual(got, brute(records))
                    self.assertEqual(os.listdir(folder), [])

    def test_unusual_ids(self):
        ids = ["a\nb", 'q"', "\u00e9", "\u5ba2", "\ud800", " "]
        records = [(i, d * DAY) for d in range(2) for i in ids]
        self.assertEqual(count_repeat_customers_large(records, 3), len(ids))

    def test_zone(self):
        records = [("ann", 86399), ("ann", 86400)]
        west = timezone(timedelta(hours=-5))
        self.assertEqual(count_repeat_customers_large(records, 2), 1)
        self.assertEqual(count_repeat_customers_large(records, 2, zone=west), 0)

    def test_no_more_files_than_allowed(self):
        with tempfile.TemporaryDirectory() as folder:
            most = 0

            def watched():
                nonlocal most
                for i in range(200):
                    yield ("c%d" % i, 0)
                    found = sum(len(f) for _, _, f in os.walk(folder))
                    most = max(most, found)

            self.assertEqual(count_repeat_customers_large(watched(), 4, folder), 0)
            self.assertLessEqual(most, 4)

    def test_bad_input(self):
        for max_files in BAD_COUNTS:
            with self.subTest(max_files=max_files), self.assertRaises(ValueError):
                count_repeat_customers_large([], max_files)
        with self.assertRaises(ValueError):
            count_repeat_customers_large([], 1, zone="UTC")
        with tempfile.TemporaryDirectory() as folder:
            for record in BAD_RECORDS:
                with self.subTest(record=record), self.assertRaises(ValueError):
                    count_repeat_customers_large([("ok", 0), record], 2, folder)
            self.assertEqual(os.listdir(folder), [])


if __name__ == "__main__":
    unittest.main()

"""Tests for p013. Days are written as 0 for Monday through 6 for Sunday."""
import random
import unittest

from solution import StoreSchedule

MON, TUE, WED, THU, FRI, SAT, SUN = range(7)
NINE_TO_FIVE = ((9, 0), (17, 0))
MORNING = ((8, 0), (10, 0))
AFTERNOON = ((14, 0), (20, 0))
LATE = ((22, 0), (2, 0))
FULL_DAY = ((0, 0), (24, 0))
DAY = 24 * 60
WEEK = 7 * DAY


def simulated_open_minutes(windows_by_day):
    """Brute force: walk each window minute by minute around the week."""
    minutes = set()
    for day, windows in windows_by_day.items():
        for (open_h, open_m), (close_h, close_m) in windows:
            minute = open_h * 60 + open_m
            closing = (close_h * 60 + close_m) % DAY
            while True:
                minutes.add((day * DAY + minute) % WEEK)
                minute += 1
                if minute % DAY == closing:
                    break
    return minutes


def random_windows(rng, count):
    windows = []
    while len(windows) < count:
        # A small set of minutes makes touching and equal ends common.
        opening = (rng.choice([0, 1, 8, 12, 22, 23]), rng.choice([0, 1, 30, 59]))
        closing = (rng.choice([0, 1, 8, 12, 22, 23, 24]), rng.choice([0, 1, 30, 59]))
        if closing[0] == 24:
            closing = (24, 0)
        if opening != closing:
            windows.append((opening, closing))
    return windows


class StepTests(unittest.TestCase):
    def check(self, schedule, cases):
        for day, hour, minute, expected in cases:
            with self.subTest(day=day, hour=hour, minute=minute):
                self.assertIs(schedule.is_open(hour, minute, day), expected)

    def test_step_1_one_daily_window(self):
        store = StoreSchedule([NINE_TO_FIVE])
        for hour, minute, expected in [
            (9, 0, True), (16, 59, True), (17, 0, False), (8, 59, False),
            (0, 0, False), (23, 59, False),
        ]:
            with self.subTest(hour=hour, minute=minute):
                self.assertIs(store.is_open(hour, minute), expected)
        self.assertIs(store.is_open(9), True)

    def test_step_1_window_across_midnight_without_a_day(self):
        store = StoreSchedule([LATE])
        self.assertTrue(store.is_open(23))
        self.assertTrue(store.is_open(1, 59))
        self.assertFalse(store.is_open(2))

    def test_step_2_weekdays(self):
        store = StoreSchedule([NINE_TO_FIVE], [MON, TUE, WED, THU, FRI])
        self.check(store, [
            (FRI, 12, 0, True), (SAT, 12, 0, False), (SUN, 12, 0, False),
            (MON, 9, 0, True), (MON, 8, 59, False), (FRI, 17, 0, False),
        ])

    def test_step_3_several_windows(self):
        expected = [
            (TUE, 9, 30, True), (TUE, 10, 0, False), (TUE, 14, 0, True),
            (TUE, 12, 0, False), (TUE, 19, 59, True), (TUE, 20, 0, False),
            (TUE, 7, 59, False), (SAT, 9, 30, False),
        ]
        days = [MON, TUE, WED, THU, FRI]
        self.check(StoreSchedule([MORNING, AFTERNOON], days), expected)
        self.check(StoreSchedule([AFTERNOON, MORNING], days), expected)

    def test_step_4_friday_and_saturday_night(self):
        self.check(StoreSchedule([LATE], [FRI, SAT]), [
            (FRI, 1, 0, False), (FRI, 21, 59, False), (FRI, 22, 0, True),
            (FRI, 22, 10, True), (SAT, 0, 0, True), (SAT, 1, 59, True),
            (SAT, 2, 0, False), (SAT, 12, 0, False), (SUN, 1, 0, True),
            (SUN, 2, 0, False), (SUN, 22, 0, False), (MON, 1, 0, False),
        ])

    def test_step_4_sunday_into_monday(self):
        self.check(StoreSchedule([LATE], [SUN]), [
            (SUN, 23, 0, True), (MON, 0, 0, True), (MON, 1, 59, True),
            (MON, 2, 0, False), (SUN, 1, 0, False), (TUE, 1, 0, False),
        ])


class EdgeCaseTests(unittest.TestCase):
    def test_never_open(self):
        for store in (StoreSchedule([]), StoreSchedule([NINE_TO_FIVE], [])):
            self.assertFalse(store.is_open(12, 0, MON))
            self.assertFalse(store.is_open(12))
            self.assertIsNone(store.next_open_time(MON, 0))
            self.assertEqual(store.open_intervals(), [])

    def test_full_day(self):
        store = StoreSchedule([FULL_DAY], [WED])
        self.assertTrue(store.is_open(0, 0, WED))
        self.assertTrue(store.is_open(23, 59, WED))
        self.assertFalse(store.is_open(23, 59, TUE))
        self.assertFalse(store.is_open(0, 0, THU))

    def test_both_ways_to_close_at_midnight(self):
        for closing in ((0, 0), (24, 0)):
            store = StoreSchedule([((22, 0), closing)], [SUN])
            self.assertTrue(store.is_open(23, 59, SUN))
            self.assertFalse(store.is_open(0, 0, MON))
            self.assertFalse(store.is_open(0, 0, SUN))
            self.assertEqual(store.open_intervals(), [(WEEK - 120, WEEK)])
        # Days that use different spellings still have the same windows.
        by_day = {day: [((22, 0), (0, 0))] for day in range(7)}
        by_day[SUN] = [((22, 0), (24, 0))]
        self.assertTrue(StoreSchedule.from_day_windows(by_day).is_open(23))

    def test_window_of_one_minute_less_than_a_day(self):
        store = StoreSchedule([((8, 0), (7, 59))], [MON])
        self.assertTrue(store.is_open(8, 0, MON))
        self.assertTrue(store.is_open(7, 58, TUE))
        self.assertFalse(store.is_open(7, 59, TUE))
        self.assertFalse(store.is_open(7, 58, MON))

    def test_touching_and_overlapping_windows(self):
        store = StoreSchedule([((8, 0), (10, 0)), ((10, 0), (12, 0)), ((9, 0), (11, 0))])
        self.assertTrue(store.is_open(10))
        self.assertFalse(store.is_open(12))

    def test_iterators_and_repeated_days(self):
        store = StoreSchedule(iter([MORNING, AFTERNOON]), iter([MON, TUE, TUE]))
        self.assertTrue(store.is_open(9, 0, MON))
        self.assertTrue(store.is_open(15, 0, TUE))
        self.assertFalse(store.is_open(9, 0, WED))


class ValidationTests(unittest.TestCase):
    def test_bad_query(self):
        store = StoreSchedule([NINE_TO_FIVE], [MON])
        for hour, minute, day in [
            (24, 0, MON), (-1, 0, MON), (9, 60, MON), (9, -1, MON),
            (9, 0, 7), (9, 0, -1), (9.5, 0, MON), (9, 0, "Monday"), (True, 0, MON),
        ]:
            with self.subTest(hour=hour, minute=minute, day=day):
                with self.assertRaises(ValueError):
                    store.is_open(hour, minute, day)
                with self.assertRaises(ValueError):
                    store.next_open_time(day, hour, minute)

    def test_next_open_time_needs_a_day(self):
        with self.assertRaises(ValueError):
            StoreSchedule([NINE_TO_FIVE], [MON]).next_open_time(None, 9)
        # is_open allows a missing day here, but this method must still refuse it.
        for hour in (8, 9):
            with self.subTest(hour=hour), self.assertRaises(ValueError):
                StoreSchedule([NINE_TO_FIVE]).next_open_time(None, hour)

    def test_missing_day(self):
        with self.assertRaises(ValueError):
            StoreSchedule([NINE_TO_FIVE], [MON, TUE]).is_open(12)
        # The same windows in another order still count as the same.
        by_day = {day: [MORNING, AFTERNOON] for day in range(7)}
        by_day[SUN] = [AFTERNOON, MORNING, MORNING]
        self.assertTrue(StoreSchedule.from_day_windows(by_day).is_open(9))
        by_day[SUN] = [MORNING]
        with self.assertRaises(ValueError):
            StoreSchedule.from_day_windows(by_day).is_open(9)

    def test_bad_windows(self):
        for window in [
            ((9, 0), (9, 0)), ((0, 0), (0, 0)), ((24, 0), (2, 0)),
            ((9, 0), (24, 1)), ((9, 0), (25, 0)), ((-1, 0), (9, 0)),
            ((9, 60), (10, 0)), ((9, 0),), (9, 17), ((9, 0), (17.0, 0)),
            ((9, 0), (24.0, 0)), ((9, 0), (24, False)), ((9, 0), (24, 0.0)),
        ]:
            for days in ([MON], []):
                with self.subTest(window=window, days=days):
                    with self.assertRaises(ValueError):
                        StoreSchedule([window], days)
            with self.subTest(window=window, by_day=True):
                with self.assertRaises(ValueError):
                    StoreSchedule.from_day_windows({MON: [window]})

    def test_bad_open_days(self):
        for day in (-1, 7, "Mon", None):
            with self.subTest(day=day):
                with self.assertRaises(ValueError):
                    StoreSchedule([NINE_TO_FIVE], [day])
                with self.assertRaises(ValueError):
                    StoreSchedule.from_day_windows({day: [NINE_TO_FIVE]})


class VariantTests(unittest.TestCase):
    def test_different_hours_per_day(self):
        store = StoreSchedule.from_day_windows({FRI: [NINE_TO_FIVE, LATE], SAT: [MORNING]})
        self.assertTrue(store.is_open(16, 0, FRI))
        self.assertTrue(store.is_open(1, 0, SAT))
        self.assertTrue(store.is_open(8, 0, SAT))
        self.assertFalse(store.is_open(16, 0, SAT))
        self.assertFalse(store.is_open(1, 0, SUN))

    def test_next_open_time(self):
        store = StoreSchedule([LATE], [FRI, SAT])
        self.assertEqual(store.next_open_time(SUN, 2), (FRI, 22, 0))
        self.assertEqual(store.next_open_time(SAT, 1, 30), (SAT, 1, 30))
        self.assertEqual(store.next_open_time(SAT, 2, 0), (SAT, 22, 0))
        self.assertEqual(store.next_open_time(FRI, 21, 59), (FRI, 22, 0))
        weekly = StoreSchedule([((9, 5), (10, 0))], [MON])
        self.assertEqual(weekly.next_open_time(MON, 10), (MON, 9, 5))
        self.assertEqual(weekly.next_open_time(SUN, 23, 59), (MON, 9, 5))

    def test_open_intervals(self):
        self.assertEqual(
            StoreSchedule([LATE], [SUN]).open_intervals(), [(0, 120), (9960, 10080)]
        )
        # One single minute of Monday belongs to the Sunday window.
        self.assertEqual(
            StoreSchedule([((22, 0), (0, 1))], [SUN]).open_intervals(),
            [(0, 1), (9960, 10080)],
        )
        self.assertEqual(StoreSchedule([FULL_DAY]).open_intervals(), [(0, 10080)])
        self.assertEqual(
            StoreSchedule([((10, 0), (12, 0)), MORNING, MORNING], [TUE]).open_intervals(),
            [(DAY + 480, DAY + 720)],
        )


class RandomizedTests(unittest.TestCase):
    def test_against_minute_by_minute_simulation(self):
        rng = random.Random(13)
        for trial in range(40):
            if trial % 2:
                shared = random_windows(rng, rng.randint(0, 3))
                days = rng.sample(range(7), rng.randint(0, 7))
                by_day = {day: shared for day in days}
                store = StoreSchedule(shared, days)
            else:
                by_day = {
                    day: random_windows(rng, rng.randint(0, 2))
                    for day in rng.sample(range(7), rng.randint(0, 4))
                }
                store = StoreSchedule.from_day_windows(by_day)
            expected = simulated_open_minutes(by_day)

            actual = {
                m for m in range(WEEK)
                if store.is_open(m % DAY // 60, m % 60, m // DAY)
            }
            self.assertEqual(actual, expected, by_day)

            pairs = store.open_intervals()
            covered = {m for start, end in pairs for m in range(start, end)}
            self.assertEqual(covered, expected, by_day)
            for (_, end), (start, _) in zip(pairs, pairs[1:]):
                self.assertLess(end, start)

            for now in rng.sample(range(WEEK), 40):
                wait = next((w for w in range(WEEK) if (now + w) % WEEK in expected), None)
                answer = None
                if wait is not None:
                    then = (now + wait) % WEEK
                    answer = (then // DAY, then % DAY // 60, then % 60)
                got = store.next_open_time(now // DAY, now % DAY // 60, now % 60)
                self.assertEqual(got, answer, (by_day, now))


if __name__ == "__main__":
    unittest.main()

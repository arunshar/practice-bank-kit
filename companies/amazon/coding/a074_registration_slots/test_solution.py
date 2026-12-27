import random
import unittest
from datetime import date, datetime, timedelta

from solution import (
    even_loads,
    move_closed_slots,
    open_slots,
    plan_registrations,
    schedule,
    spread_loads,
    top_up_loads,
)

XMAS = date(2026, 12, 25)


def names(n):
    return [f"car{i}" for i in range(1, n + 1)]


def at(day, hour):
    return datetime(2026, 12, day, hour)


def one_by_one(existing, n_cars):
    """Slow reference: put each car in the first slot with the least load."""
    loads = list(existing)
    for _ in range(n_cars):
        loads[loads.index(min(loads))] += 1
    return loads


def slow_slots(start, end, holidays, open_hour, close_hour):
    """Slow reference: test every hour in the window."""
    out = []
    now = datetime(start.year, start.month, start.day)
    stop = datetime(end.year, end.month, end.day)
    while now < stop:
        if now.date() not in holidays and open_hour <= now.hour < close_hour:
            out.append(now)
        now += timedelta(hours=1)
    return out


def window_end(start):
    """Return the first day after the six-month window, read from the last slot."""
    return max(plan_registrations([], start, [])).date() + timedelta(days=1)


class TestSixMonthWindow(unittest.TestCase):
    def test_plain_and_year_change(self):
        self.assertEqual(window_end(date(2027, 1, 1)), date(2027, 7, 1))
        self.assertEqual(window_end(date(2026, 6, 15)), date(2026, 12, 15))
        self.assertEqual(window_end(date(2026, 7, 15)), date(2027, 1, 15))

    def test_short_month(self):
        self.assertEqual(window_end(date(2026, 8, 31)), date(2027, 2, 28))
        self.assertEqual(window_end(date(2027, 8, 31)), date(2028, 2, 29))

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            plan_registrations([], datetime(2026, 1, 1), [])


class TestOpenSlots(unittest.TestCase):
    def test_example_1(self):
        got = open_slots(date(2026, 12, 24), date(2026, 12, 27), [XMAS])
        want = [at(d, h) for d in (24, 26) for h in (10, 11, 12, 13, 14, 15)]
        self.assertEqual(got, want)

    def test_follow_up_hours(self):
        got = open_slots(date(2026, 12, 24), date(2026, 12, 25), [], 11, 15)
        self.assertEqual(got, [at(24, h) for h in (11, 12, 13, 14)])

    def test_window_edges(self):
        day = date(2026, 12, 24)
        self.assertEqual(open_slots(day, day, []), [])
        self.assertEqual(open_slots(day, XMAS, [day]), [])
        with self.assertRaises(ValueError):
            open_slots(XMAS, day, [])

    def test_repeated_and_outside_holidays(self):
        got = open_slots(
            date(2026, 12, 24),
            date(2026, 12, 26),
            [XMAS, XMAS, date(2026, 12, 26), date(2020, 1, 1)],
        )
        self.assertEqual(len(got), 6)

    def test_full_day_and_single_hour(self):
        day = date(2026, 12, 24)
        self.assertEqual(len(open_slots(day, XMAS, [], 0, 24)), 24)
        self.assertEqual(open_slots(day, XMAS, [], 23, 24), [at(24, 23)])

    def test_bad_hours(self):
        day = date(2026, 12, 24)
        for pair in ((10, 10), (16, 10), (-1, 5), (10, 25), (9.5, 12), (True, 5)):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                open_slots(day, XMAS, [], *pair)

    def test_datetime_is_rejected(self):
        day = date(2026, 12, 24)
        with self.assertRaises(ValueError):
            open_slots(day, date(2026, 12, 27), [datetime(2026, 12, 25)])
        with self.assertRaises(ValueError):
            open_slots(datetime(2026, 12, 24), XMAS, [])
        with self.assertRaises(ValueError):
            open_slots(day, "2026-12-27", [])

    def test_hours_change_inside_window(self):
        change = date(2026, 12, 26)
        got = open_slots(date(2026, 12, 24), change, [XMAS]) + open_slots(
            change, date(2026, 12, 27), [XMAS], 11, 15
        )
        self.assertEqual([s.hour for s in got], [10, 11, 12, 13, 14, 15, 11, 12, 13, 14])
        self.assertEqual(sum(map(len, schedule(names(25), got).values())), 25)

    def test_random_against_hour_scan(self):
        rng = random.Random(74)
        for _ in range(100):
            start = date(2026, 1, 1) + timedelta(days=rng.randrange(700))
            end = start + timedelta(days=rng.randrange(20))
            holidays = [start + timedelta(days=rng.randrange(-2, 22)) for _ in range(4)]
            a = rng.randrange(24)
            b = rng.randrange(a + 1, 25)
            self.assertEqual(
                open_slots(start, end, holidays, a, b),
                slow_slots(start, end, holidays, a, b),
            )


class TestLoads(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(even_loads(14, 12), [2, 2] + [1] * 10)
        self.assertEqual(even_loads(3, 5), [1, 1, 1, 0, 0])

    def test_small_cases(self):
        self.assertEqual(even_loads(0, 3), [0, 0, 0])
        self.assertEqual(even_loads(0, 0), [])
        self.assertEqual(even_loads(6, 3), [2, 2, 2])
        self.assertEqual(spread_loads(0, 0), [])
        self.assertEqual(spread_loads(0, 2), [0, 0])
        self.assertEqual(spread_loads(1, 4), [1, 0, 0, 0])
        self.assertEqual(spread_loads(2, 4), [1, 0, 1, 0])
        self.assertEqual(spread_loads(7, 1), [7])
        self.assertEqual(top_up_loads([], 0), [])

    def test_bad_counts(self):
        for function in (even_loads, spread_loads):
            for pair in ((-1, 3), (1, -3), (1, 0), (1.0, 2), (True, 2)):
                with self.subTest(f=function.__name__, pair=pair):
                    with self.assertRaises(ValueError):
                        function(*pair)
        for existing, n in (([], 1), ([1], -1), ([-1, 2], 1), ([1.0], 1)):
            with self.subTest(existing=existing, n=n), self.assertRaises(ValueError):
                top_up_loads(existing, n)

    def test_even_loads_match_reference(self):
        for n in range(30):
            for s in range(1, 12):
                self.assertEqual(even_loads(n, s), one_by_one([0] * s, n))

    def test_spread_is_even_over_every_run(self):
        for n in range(30):
            for s in range(1, 13):
                loads = spread_loads(n, s)
                self.assertEqual((len(loads), sum(loads)), (s, n))
                self.assertEqual(loads[0] > 0, n > 0)
                for size in range(1, s + 1):
                    runs = [sum(loads[i:i + size]) for i in range(s - size + 1)]
                    self.assertLessEqual(max(runs) - min(runs), 1)

    def test_top_up_by_hand(self):
        self.assertEqual(top_up_loads([3, 0, 1], 0), [3, 0, 1])
        self.assertEqual(top_up_loads([3, 0, 1], 1), [3, 1, 1])
        self.assertEqual(top_up_loads([3, 0, 1], 2), [3, 2, 1])
        self.assertEqual(top_up_loads([3, 0, 1], 5), [3, 3, 3])
        self.assertEqual(top_up_loads([3, 0, 1], 6), [4, 3, 3])

    def test_top_up_random(self):
        rng = random.Random(740)
        for _ in range(1500):
            existing = [rng.randrange(7) for _ in range(rng.randrange(1, 9))]
            before = list(existing)
            n = rng.randrange(35)
            self.assertEqual(top_up_loads(existing, n), one_by_one(existing, n))
            self.assertEqual(existing, before)


class TestSchedule(unittest.TestCase):
    def setUp(self):
        self.slots = open_slots(date(2026, 12, 24), date(2026, 12, 27), [XMAS])

    def test_example_1(self):
        plan = schedule(names(14), self.slots)
        self.assertEqual(list(plan), self.slots)
        self.assertEqual(plan[at(24, 10)], ["car1", "car2"])
        self.assertEqual(plan[at(24, 11)], ["car3", "car4"])
        self.assertEqual(plan[at(24, 12)], ["car5"])
        self.assertEqual(plan[at(26, 15)], ["car14"])

    def test_every_car_once_in_order(self):
        for spread in (False, True):
            for n in (0, 1, 5, 11, 12, 13, 40):
                plan = schedule(names(n), self.slots, spread=spread)
                self.assertEqual(list(plan), self.slots)
                self.assertEqual([c for s in self.slots for c in plan[s]], names(n))
                sizes = [len(group) for group in plan.values()]
                self.assertLessEqual(max(sizes) - min(sizes), 1)

    def test_spread_balances_days(self):
        def day_totals(plan):
            return [sum(len(plan[s]) for s in self.slots if s.day == d) for d in (24, 26)]

        self.assertEqual(day_totals(schedule(names(6), self.slots)), [6, 0])
        self.assertEqual(day_totals(schedule(names(6), self.slots, spread=True)), [3, 3])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            schedule(["a", "a"], self.slots)
        with self.assertRaises(ValueError):
            schedule(["a"], [])
        with self.assertRaises(ValueError):
            schedule(["a"], [at(24, 11), at(24, 10)])
        with self.assertRaises(ValueError):
            schedule(["a"], [at(24, 10), at(24, 10)])
        self.assertEqual(schedule([], []), {})


class TestPlanRegistrations(unittest.TestCase):
    HOLIDAYS = [date(2027, 1, 1), date(2027, 5, 31)]

    def test_example_3(self):
        plan = plan_registrations(names(1100), date(2027, 1, 1), self.HOLIDAYS)
        sizes = [len(group) for group in plan.values()]
        self.assertEqual(sizes, [2] * 26 + [1] * 1048)
        self.assertEqual(min(plan), datetime(2027, 1, 2, 10))
        self.assertEqual(max(plan), datetime(2027, 6, 30, 15))

    def test_shorter_hours(self):
        plan = plan_registrations(names(1100), date(2027, 1, 1), self.HOLIDAYS, 11, 15)
        sizes = [len(group) for group in plan.values()]
        self.assertEqual(sizes, [2] * 384 + [1] * 332)
        self.assertEqual({slot.hour for slot in plan}, {11, 12, 13, 14})


class TestMoveClosedSlots(unittest.TestCase):
    def test_small_case(self):
        old = {at(24, 10): ["a", "b"], at(24, 11): ["c"], at(24, 12): ["d"]}
        got = move_closed_slots(old, [at(24, 11), at(24, 12)])
        self.assertEqual(got, {at(24, 11): ["c", "a"], at(24, 12): ["d", "b"]})
        self.assertEqual(
            old, {at(24, 10): ["a", "b"], at(24, 11): ["c"], at(24, 12): ["d"]}
        )

    def test_new_slot_and_no_slot(self):
        old = {at(24, 10): ["a", "b"]}
        self.assertEqual(
            move_closed_slots(old, [at(24, 10), at(24, 11)]),
            {at(24, 10): ["a", "b"], at(24, 11): []},
        )
        self.assertEqual(move_closed_slots({at(24, 10): []}, []), {})
        with self.assertRaises(ValueError):
            move_closed_slots(old, [])
        with self.assertRaises(ValueError):
            move_closed_slots(old, [at(24, 11), at(24, 10)])

    def test_new_hours_stay_even_and_move_only_closed(self):
        start, end = date(2026, 12, 20), date(2026, 12, 30)
        before = open_slots(start, end, [XMAS])
        after = open_slots(start, end, [XMAS], 11, 15)
        for spread in (False, True):
            for n in (0, 1, 20, 54, 55, 100, 333):
                old = schedule(names(n), before, spread=spread)
                new = move_closed_slots(old, after)
                self.assertEqual(list(new), after)
                self.assertEqual(sorted(c for g in new.values() for c in g), sorted(names(n)))
                for slot in after:
                    self.assertEqual(new[slot][:len(old[slot])], old[slot])
                sizes = [len(group) for group in new.values()]
                self.assertLessEqual(max(sizes) - min(sizes), 1)


class TestAdversarial(unittest.TestCase):
    def test_moved_cars_follow_time_order_when_the_plan_is_not_sorted(self):
        old = {at(24, 12): ["late"], at(24, 10): ["early"], at(24, 11): []}
        got = move_closed_slots(old, [at(24, 11), at(24, 13)])
        self.assertEqual(got, {at(24, 11): ["early"], at(24, 13): ["late"]})

    def test_leap_day_and_last_supported_date(self):
        self.assertEqual(window_end(date(2028, 2, 29)), date(2028, 8, 29))
        self.assertEqual(window_end(date(2027, 8, 30)), date(2028, 2, 29))
        self.assertEqual(len(open_slots(date(9999, 12, 30), date.max, [])), 6)
        with self.assertRaises(ValueError):
            plan_registrations([], date(9999, 12, 1), [])

    def test_exact_fill_and_ties_go_to_the_earliest_slots(self):
        self.assertEqual(top_up_loads([1, 0], 1), [1, 1])
        self.assertEqual(top_up_loads([1, 0], 2), [2, 1])
        self.assertEqual(top_up_loads([2, 0, 0], 3), [2, 2, 1])
        self.assertEqual(top_up_loads([0, 10**12], 10**12 + 1), [10**12 + 1, 10**12])


if __name__ == "__main__":
    unittest.main()

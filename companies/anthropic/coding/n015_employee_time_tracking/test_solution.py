import random
import time
import unittest

from solution import TimeTracker


def make(*rates, **options):
    """Return a tracker with one employee per rate: e1, e2, ..."""
    tracker = TimeTracker(**options)
    for number, rate in enumerate(rates, 1):
        tracker.add_employee(f"name{number}", "Junior", rate)
    return tracker


def work(tracker, employee_id, *spans):
    for start, end in spans:
        tracker.clock_in(employee_id, start)
        tracker.clock_out(employee_id, end)


class TickModel:
    """Brute force: write down the rate of every single time unit."""

    def __init__(self, rates):
        self.role = {f"e{i}": ("Junior", r) for i, r in enumerate(rates, 1)}
        self.pending, self.open = {}, {}
        self.paid = {e: {} for e in self.role}  # employee -> {time unit: rate}
        self.promoted_at = {e: [] for e in self.role}
        self.doubled = set()

    def clock_in(self, e, t):
        if e not in self.open:
            if e in self.pending:
                self.role[e] = self.pending.pop(e)
                self.promoted_at[e].append(t)
            self.open[e] = t

    def clock_out(self, e, t):
        if e in self.open:
            for unit in range(self.open.pop(e), t):
                self.paid[e][unit] = self.role[e][1]

    def pay(self, e, start, end, include_open=False):
        units = dict(self.paid[e])
        if include_open and e in self.open:
            units.update({u: self.role[e][1] for u in range(self.open[e], end)})
        return sum(r * (2 if u in self.doubled else 1)
                   for u, r in units.items() if start <= u < end)

    def grant(self, start, end):
        return sum(r for units in self.paid.values() for u, r in units.items()
                   if start <= u < end and u in self.doubled)

    def top(self, k):
        return sorted(self.paid, key=lambda e: (-len(self.paid[e]), e))[:k]


class SourceExample(unittest.TestCase):
    def test_promotion_and_double_pay(self):
        t = make(10)
        work(t, "e1", (100, 200))
        t.set_promotion("e1", "Senior", 20)
        self.assertEqual(t.current_role("e1"), ("Junior", 10))
        t.clock_in("e1", 300)
        self.assertEqual(t.current_role("e1"), ("Senior", 20))
        t.clock_out("e1", 400)
        self.assertEqual(t.calculate_pay("e1", 0, 500), 3000)
        t.set_double_pay(350, 450)
        self.assertEqual(t.calculate_pay("e1", 100, 200), 1000)
        self.assertEqual(t.calculate_pay("e1", 300, 350), 1000)
        self.assertEqual(t.calculate_pay("e1", 350, 400), 2000)
        self.assertEqual(t.calculate_pay("e1", 0, 500), 4000)


class Level1And2(unittest.TestCase):
    def test_example_2(self):
        t = make(10, 10, 10)
        t.clock_in("e1", 0)
        t.clock_in("e1", 4)  # ignored
        self.assertEqual(t.get_total_work_time("e1"), 0)
        t.clock_out("e1", 10)
        t.clock_out("e1", 12)  # ignored
        self.assertEqual(t.get_total_work_time("e1"), 10)
        work(t, "e1", (20, 25))
        work(t, "e2", (5, 20))
        self.assertEqual(t.get_total_work_time("e1"), 15)
        self.assertEqual(t.top_k_workers(2), ["e1", "e2"])
        self.assertEqual(t.top_k_workers(5), ["e1", "e2", "e3"])
        self.assertEqual(t.top_k_workers(0), [])

    def test_methods_return_none(self):
        t = TimeTracker()
        self.assertIsNone(t.add_employee("Ana", "Junior", 10))
        self.assertIsNone(t.clock_in("e1", 0))
        self.assertIsNone(t.clock_out("e1", 1))
        self.assertIsNone(t.set_promotion("e1", "Senior", 20))
        self.assertIsNone(t.set_double_pay(0, 1))

    def test_clock_out_without_clock_in(self):
        t = make(10)
        t.clock_out("e1", 50)
        t.clock_in("e1", 3)  # the ignored event left no trace
        t.clock_out("e1", 5)
        self.assertEqual(t.get_total_work_time("e1"), 2)

    def test_ignored_clock_in_does_not_move_the_clock(self):
        t = make(10)
        t.clock_in("e1", 5)
        t.clock_in("e1", 90)
        t.clock_in("e1", 1)
        t.clock_out("e1", 8)
        self.assertEqual(t.get_total_work_time("e1"), 3)

    def test_time_order(self):
        t = make(10, 10)
        t.clock_in("e1", 10)
        with self.assertRaises(ValueError):
            t.clock_out("e1", 9)
        t.clock_out("e1", 20)
        with self.assertRaises(ValueError):
            t.clock_in("e1", 19)
        self.assertEqual(t.get_total_work_time("e1"), 10)
        work(t, "e2", (0, 1))  # each employee has a separate clock
        self.assertEqual(t.get_total_work_time("e2"), 1)

    def test_touching_and_zero_length_sessions(self):
        t = make(10)
        work(t, "e1", (0, 5), (5, 5), (5, 9))
        self.assertEqual(t.get_total_work_time("e1"), 9)
        self.assertEqual(t.calculate_pay("e1", 0, 9), 90)
        self.assertEqual(t.calculate_pay("e1", 5, 9), 40)

    def test_ids_are_compared_as_strings(self):
        t = make(*[1] * 11)
        self.assertEqual(t.top_k_workers(4), ["e1", "e10", "e11", "e2"])

    def test_tie_break_by_name(self):
        t = TimeTracker(tie_break="name")
        for name in ("Cy", "Ana", "Bo", "Ana"):
            t.add_employee(name, "Junior", 1)
        work(t, "e3", (0, 1))
        self.assertEqual(t.top_k_workers(9), ["e3", "e2", "e4", "e1"])
        with self.assertRaises(ValueError):
            TimeTracker(tie_break="salary")

    def test_empty_tracker(self):
        t = TimeTracker()
        self.assertEqual(t.top_k_workers(3), [])
        self.assertEqual(t.get_total_grant(0, 10), 0)


class Level3(unittest.TestCase):
    def test_promotion_while_clocked_in_waits(self):
        t = make(10)
        t.clock_in("e1", 0)
        t.set_promotion("e1", "Senior", 20)
        t.clock_in("e1", 2)  # ignored, so it must not start the promotion
        self.assertEqual(t.current_role("e1"), ("Junior", 10))
        t.clock_out("e1", 5)
        self.assertEqual(t.calculate_pay("e1", 0, 9), 50)
        work(t, "e1", (5, 7))
        self.assertEqual(t.calculate_pay("e1", 0, 9), 90)

    def test_failed_clock_in_does_not_start_promotion(self):
        t = make(10)
        work(t, "e1", (0, 10))
        t.set_promotion("e1", "Senior", 20)
        with self.assertRaises(ValueError):
            t.clock_in("e1", 9)
        self.assertEqual(t.current_role("e1"), ("Junior", 10))

    def test_later_promotion_replaces_waiting_one(self):
        t = make(10)
        t.set_promotion("e1", "Senior", 20)
        t.set_promotion("e1", "Lead", 30)
        work(t, "e1", (0, 1), (2, 3))
        self.assertEqual(t.current_role("e1"), ("Lead", 30))
        self.assertEqual(t.calculate_pay("e1", 0, 3), 60)

    def test_window_edges(self):
        t = make(10)
        work(t, "e1", (10, 20), (30, 40))
        for start, end, pay in ((15, 32, 70), (20, 30, 0), (12, 14, 20), (19, 20, 10),
                                (30, 31, 10), (15, 15, 0), (0, 10, 0), (40, 90, 0)):
            with self.subTest(start=start, end=end):
                self.assertEqual(t.calculate_pay("e1", start, end), pay)

    def test_open_session(self):
        t = make(10)
        work(t, "e1", (0, 5))
        t.set_promotion("e1", "Senior", 20)
        t.clock_in("e1", 10)
        t.set_double_pay(12, 13)
        self.assertEqual(t.calculate_pay("e1", 0, 15), 50)
        self.assertEqual(t.calculate_pay("e1", 0, 15, include_open=True), 170)
        self.assertEqual(t.calculate_pay("e1", 14, 15, include_open=True), 20)
        self.assertEqual(t.calculate_pay("e1", 0, 10, include_open=True), 50)
        self.assertEqual(t.calculate_pay("e1", 0, 8, include_open=True), 50)


class Level4(unittest.TestCase):
    def setUp(self):
        self.t = make(10)
        work(self.t, "e1", (0, 100))

    def pay(self, start=0, end=100):
        return self.t.calculate_pay("e1", start, end)

    def test_example_3_overlapping_windows_count_once(self):
        self.t.set_double_pay(20, 60)
        self.t.set_double_pay(50, 80)
        self.assertEqual(self.pay(), 1600)
        self.assertEqual(self.pay(55, 90), 600)

    def test_same_nested_and_touching_windows(self):
        self.t.set_double_pay(20, 60)
        self.t.set_double_pay(20, 60)
        self.t.set_double_pay(30, 40)
        self.assertEqual(self.pay(), 1400)
        self.t.set_double_pay(60, 70)
        self.t.set_double_pay(10, 20)
        self.assertEqual(self.pay(), 1600)

    def test_one_window_joins_several(self):
        for start, end in ((80, 90), (10, 20), (40, 50)):
            self.t.set_double_pay(start, end)
        self.assertEqual(self.pay(), 1300)
        self.t.set_double_pay(15, 45)
        self.assertEqual(self.pay(), 1500)
        self.t.set_double_pay(5, 95)
        self.assertEqual(self.pay(), 1900)

    def test_window_over_the_session_edge_and_zero_length(self):
        self.t.set_double_pay(50, 50)
        self.assertEqual(self.pay(), 1000)
        self.t.set_double_pay(90, 500)
        self.assertEqual(self.pay(), 1100)
        self.assertEqual(self.pay(0, 900), 1100)

    def test_order_of_windows_does_not_matter(self):
        rng = random.Random(4)
        for _ in range(200):
            windows = []
            for _ in range(rng.randint(1, 6)):
                a = rng.randint(0, 25)
                windows.append((a, a + rng.randint(0, 12)))
            doubled = {u for a, b in windows for u in range(a, b)}
            for order in (windows, windows[::-1], sorted(windows)):
                t = make(1)
                for window in order:
                    t.set_double_pay(*window)
                work(t, "e1", (3, 30))  # the windows are older than the work
                for lo, hi in ((0, 40), (3, 30), (7, 19), (12, 13)):
                    a, b = max(lo, 3), min(hi, 30)
                    self.assertEqual(t.calculate_pay("e1", lo, hi),
                                     b - a + len(doubled & set(range(a, b))), windows)

    def test_huge_timestamps_stay_exact(self):
        t = make(3)
        big = 10 ** 18
        work(t, "e1", (big, 2 * big + 1))
        t.set_double_pay(big + 1, 2 * big)
        self.assertEqual(t.calculate_pay("e1", 0, 3 * big), 3 * (2 * big))

    def test_every_employee_gets_double_pay(self):
        self.t.set_double_pay(0, 10)
        self.t.add_employee("late", "Junior", 7)
        work(self.t, "e2", (0, 10))
        self.assertEqual(self.t.calculate_pay("e2", 0, 10), 140)


class Variants(unittest.TestCase):
    def test_example_4_total_grant(self):
        t = make(10, 3)
        work(t, "e1", (0, 100))
        t.set_double_pay(20, 40)
        t.set_double_pay(60, 70)
        self.assertEqual(t.get_total_grant(30, 100), 200)
        work(t, "e2", (35, 65))
        self.assertEqual(t.get_total_grant(30, 100), 230)
        self.assertEqual(t.get_total_grant(40, 60), 0)

    def test_single_rate(self):
        t = make(10)
        work(t, "e1", (100, 200))
        t.set_promotion("e1", "Senior", 20)
        work(t, "e1", (300, 400))
        t.set_double_pay(350, 450)
        self.assertEqual(t.calculate_single_rate_pay("e1", 0, 300), 1000)
        self.assertEqual(t.calculate_single_rate_pay("e1", 300, 500), 3000)
        for window in ((0, 301), (299, 500), (0, 500)):
            with self.assertRaises(ValueError):
                t.calculate_single_rate_pay("e1", *window)

    def test_single_rate_promotion_before_any_work(self):
        t = make(10)
        self.assertEqual(t.calculate_single_rate_pay("e1", 0, 9), 0)
        t.set_promotion("e1", "Senior", 20)
        work(t, "e1", (5, 7))
        self.assertEqual(t.calculate_single_rate_pay("e1", 0, 9), 40)


class Validation(unittest.TestCase):
    def test_bad_numbers(self):
        t = make(10)
        for bad in (-1, True, 1.5, "3", None):
            for call in (
                lambda: t.add_employee("x", "p", bad),
                lambda: t.clock_in("e1", bad),
                lambda: t.clock_out("e1", bad),
                lambda: t.top_k_workers(bad),
                lambda: t.set_promotion("e1", "p", bad),
                lambda: t.calculate_pay("e1", bad, 5),
                lambda: t.calculate_pay("e1", 0, bad),
                lambda: t.set_double_pay(bad, 5),
                lambda: t.set_double_pay(0, bad),
                lambda: t.get_total_grant(bad, 5),
                lambda: t.calculate_single_rate_pay("e1", bad, 5),
            ):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    call()
        self.assertEqual(t.top_k_workers(9), ["e1"])

    def test_reversed_windows(self):
        t = make(10)
        for call in (t.set_double_pay, t.get_total_grant,
                     lambda a, b: t.calculate_pay("e1", a, b),
                     lambda a, b: t.calculate_single_rate_pay("e1", a, b)):
            with self.assertRaises(ValueError):
                call(5, 4)

    def test_bad_text(self):
        t = make(10)
        for bad in ("", None, 3):
            with self.assertRaises(ValueError):
                t.add_employee(bad, "p", 1)
            with self.assertRaises(ValueError):
                t.add_employee("x", bad, 1)
            with self.assertRaises(ValueError):
                t.set_promotion("e1", bad, 1)

    def test_unknown_id(self):
        t = make(10)
        for bad in ("e0", "e2", "e-1", "", None, 1, ["e1"]):
            for call in (
                lambda: t.clock_in(bad, 1),
                lambda: t.clock_out(bad, 1),
                lambda: t.get_total_work_time(bad),
                lambda: t.set_promotion(bad, "p", 1),
                lambda: t.current_role(bad),
                lambda: t.calculate_pay(bad, 0, 1),
                lambda: t.calculate_single_rate_pay(bad, 0, 1),
            ):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    call()


class AgainstBruteForce(unittest.TestCase):
    def test_random_histories(self):
        rng = random.Random(15)
        single_rate_checked = 0
        for _ in range(250):
            rates = [rng.randint(0, 9) for _ in range(rng.randint(1, 3))]
            real, model = make(*rates), TickModel(rates)
            clock = 0
            for step in range(35):
                e = f"e{rng.randint(1, len(rates))}"
                action = rng.randrange(6)
                clock += rng.randint(0, 3)
                if action in (0, 1):
                    real.clock_in(e, clock)
                    model.clock_in(e, clock)
                elif action in (2, 3):
                    real.clock_out(e, clock)
                    model.clock_out(e, clock)
                elif action == 4:
                    role = (f"p{step}", rng.randint(0, 9))
                    real.set_promotion(e, *role)
                    model.pending[e] = role
                elif rng.random() < 0.5:
                    a = rng.randint(0, 60)
                    b = a + rng.randint(0, 12)
                    real.set_double_pay(a, b)
                    model.doubled.update(range(a, b))
                lo, hi = sorted((rng.randint(0, 65), rng.randint(0, 65)))
                self.assertEqual(real.current_role(e), model.role[e])
                self.assertEqual(real.get_total_work_time(e), len(model.paid[e]))
                k = rng.randint(0, 4)
                self.assertEqual(real.top_k_workers(k), model.top(k))
                pay = model.pay(e, lo, hi)
                self.assertEqual(real.calculate_pay(e, lo, hi), pay)
                self.assertEqual(real.calculate_pay(e, lo, hi, True),
                                 model.pay(e, lo, hi, True))
                self.assertEqual(real.get_total_grant(lo, hi), model.grant(lo, hi))
                if not any(lo < p < hi for p in model.promoted_at[e]):
                    single_rate_checked += 1
                    self.assertEqual(real.calculate_single_rate_pay(e, lo, hi), pay)
        self.assertGreater(single_rate_checked, 1000)

    def test_many_sessions(self):
        t = make(3)
        for i in range(20_000):
            work(t, "e1", (10 * i, 10 * i + 6))
        for i in range(1_000):
            t.set_double_pay(200 * i, 200 * i + 3)
        begin = time.perf_counter()
        self.assertEqual(t.calculate_pay("e1", 0, 200_000), 3 * (120_000 + 3_000))
        for i in range(2_000):
            self.assertEqual(t.calculate_pay("e1", 100 * i + 10, 100 * i + 20), 18)
        self.assertLess(time.perf_counter() - begin, 3)


if __name__ == "__main__":
    unittest.main()

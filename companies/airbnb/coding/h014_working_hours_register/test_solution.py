import random
import unittest

from solution import BadgeRegister, EmployeeRegister


def work(reg, employee_id, *spans):
    """Record finished sessions and insist that every event is accepted."""
    for start, end in spans:
        assert reg.enter(employee_id, start) is True
        assert reg.exit(employee_id, end) is True


class NaiveRegister:
    """Brute force: keep raw facts, and price every time unit on its own."""

    def __init__(self):
        self.roles, self.pending, self.open, self.last = {}, {}, {}, {}
        self.sessions, self.grants = [], []

    def add(self, e, position, pay):
        if e in self.roles:
            return False
        self.roles[e] = (position, pay)
        self.last[e] = 0
        return True

    def enter(self, e, t):
        if e not in self.roles or e in self.open or t < self.last[e]:
            return False
        if e in self.pending and t >= self.pending[e][2]:
            self.roles[e] = self.pending.pop(e)[:2]
        self.open[e] = (t, self.roles[e][1])
        self.last[e] = t
        return True

    def exit(self, e, t):
        if e not in self.open or t < self.last[e]:
            return False
        start, pay = self.open.pop(e)
        self.sessions.append((e, start, t, pay))
        self.last[e] = t
        return True

    def promote(self, e, position, pay, not_before):
        if e not in self.roles or e in self.pending:
            return False
        self.pending[e] = (position, pay, not_before)
        return True

    def doubled(self, a, b):
        return any(s <= a and b <= f for s, f in self.grants)

    def time(self, e):
        return sum(b - a for who, a, b, _ in self.sessions if who == e)

    def salary(self, e, lo=0, hi=10**6):
        total = 0
        for who, a, b, pay in self.sessions:
            if who == e:
                for tick in range(a, b):
                    if lo <= tick and tick + 1 <= hi:
                        total += pay * (2 if self.doubled(a, b) else 1)
        return total

    def extra(self):
        return sum((b - a) * p for _, a, b, p in self.sessions if self.doubled(a, b))

    def top(self, n, position):
        rows = [(e, self.time(e)) for e in self.roles
                if position is None or self.roles[e][0] == position]
        return sorted(rows, key=lambda r: (-r[1], r[0]))[:n]


class Level1(unittest.TestCase):
    def setUp(self):
        self.reg = EmployeeRegister()
        self.assertTrue(self.reg.add_employee("ana", "engineer", 10))

    def test_example_1_attendance(self):
        reg = self.reg
        self.assertFalse(reg.add_employee("ana", "designer", 99))
        self.assertEqual(reg.current_role("ana"), ("engineer", 10))
        self.assertTrue(reg.enter("ana", 10))
        self.assertFalse(reg.enter("ana", 12))
        self.assertEqual(reg.total_time("ana"), 0)
        self.assertTrue(reg.exit("ana", 20))
        self.assertFalse(reg.exit("ana", 25))
        self.assertEqual(reg.total_time("ana"), 10)
        work(reg, "ana", (30, 45))
        self.assertEqual(reg.total_time("ana"), 25)
        self.assertIsNone(reg.total_time("bob"))

    def test_rejected_second_entry_keeps_first_start(self):
        self.reg.enter("ana", 10)
        self.reg.enter("ana", 15)
        self.reg.exit("ana", 20)
        self.assertEqual(self.reg.total_time("ana"), 10)

    def test_unknown_employee(self):
        self.assertFalse(self.reg.enter("bob", 1))
        self.assertFalse(self.reg.exit("bob", 1))
        self.assertIsNone(self.reg.current_role("bob"))

    def test_time_cannot_go_back(self):
        self.reg.enter("ana", 10)
        self.assertFalse(self.reg.exit("ana", 9))
        self.assertTrue(self.reg.exit("ana", 20))
        self.assertFalse(self.reg.enter("ana", 19))
        self.assertEqual(self.reg.total_time("ana"), 10)

    def test_employees_have_separate_clocks(self):
        self.reg.add_employee("bob", "engineer", 1)
        work(self.reg, "ana", (100, 110))
        work(self.reg, "bob", (5, 8))
        self.assertEqual(self.reg.total_time("bob"), 3)

    def test_touching_and_zero_length_sessions(self):
        work(self.reg, "ana", (0, 5), (5, 9), (9, 9))
        self.assertEqual(self.reg.total_time("ana"), 9)
        self.assertEqual(self.reg.salary("ana"), 90)

    def test_bad_arguments(self):
        reg = self.reg
        for bad in (-1, True, 1.5, "3", None):
            with self.subTest(bad=bad):
                for call in (
                    lambda: reg.add_employee("x", "p", bad),
                    lambda: reg.enter("ana", bad),
                    lambda: reg.exit("ana", bad),
                    lambda: reg.top_employees(bad),
                    lambda: reg.schedule_promotion("ana", "p", bad),
                    lambda: reg.schedule_promotion("ana", "p", 1, bad),
                    lambda: reg.salary_between("ana", bad, 5),
                    lambda: reg.salary_between("ana", 0, bad),
                    lambda: reg.add_grant_period(bad, 5),
                    lambda: reg.add_grant_period(0, bad),
                ):
                    with self.assertRaises(ValueError):
                        call()
        for args in (("", "p", 1), (None, "p", 1), ("x", "", 1)):
            with self.assertRaises(ValueError):
                reg.add_employee(*args)
        with self.assertRaises(ValueError):
            reg.schedule_promotion("ana", "", 1)


class Level2(unittest.TestCase):
    def setUp(self):
        self.reg = EmployeeRegister()
        for name, job, spans in (
            ("cal", "engineer", [(0, 10)]),
            ("ana", "engineer", [(0, 4), (6, 12)]),
            ("bob", "designer", [(0, 30)]),
            ("dee", "designer", []),
        ):
            self.reg.add_employee(name, job, 1)
            work(self.reg, name, *spans)

    def test_example_2_ranking(self):
        reg = self.reg
        self.assertEqual(reg.top_employees(2), [("bob", 30), ("ana", 10)])
        self.assertEqual(
            reg.top_employees(10),
            [("bob", 30), ("ana", 10), ("cal", 10), ("dee", 0)],
        )
        self.assertEqual(reg.top_employees(0), [])

    def test_open_session_does_not_count(self):
        self.reg.enter("dee", 50)
        self.assertEqual(self.reg.top_employees(4)[-1], ("dee", 0))

    def test_position_filter_uses_current_position(self):
        reg = self.reg
        self.assertEqual(reg.top_employees(5, "designer"), [("bob", 30), ("dee", 0)])
        self.assertEqual(reg.top_employees(5, "pilot"), [])
        reg.schedule_promotion("bob", "lead", 9)
        self.assertEqual(reg.top_employees(5, "lead"), [])
        reg.enter("bob", 40)
        self.assertEqual(reg.top_employees(5, "lead"), [("bob", 30)])
        self.assertEqual(reg.top_employees(5, "designer"), [("dee", 0)])

    def test_empty_register(self):
        self.assertEqual(EmployeeRegister().top_employees(3), [])


class Level3(unittest.TestCase):
    def setUp(self):
        self.reg = EmployeeRegister()
        self.reg.add_employee("ana", "engineer", 10)

    def test_example_3_promotion(self):
        reg = self.reg
        work(reg, "ana", (10, 20))
        self.assertTrue(reg.schedule_promotion("ana", "lead", 20))
        self.assertEqual(reg.current_role("ana"), ("engineer", 10))
        self.assertEqual(reg.salary("ana"), 100)
        reg.enter("ana", 30)
        self.assertEqual(reg.current_role("ana"), ("lead", 20))
        reg.exit("ana", 40)
        self.assertEqual(reg.salary("ana"), 300)

    def test_promotion_while_inside_waits(self):
        reg = self.reg
        reg.enter("ana", 0)
        reg.schedule_promotion("ana", "lead", 20)
        self.assertFalse(reg.enter("ana", 1))  # a rejected entry starts nothing
        self.assertEqual(reg.current_role("ana"), ("engineer", 10))
        reg.exit("ana", 5)
        self.assertEqual(reg.salary("ana"), 50)
        self.assertEqual(reg.current_role("ana"), ("engineer", 10))
        work(reg, "ana", (5, 6))
        self.assertEqual(reg.salary("ana"), 70)

    def test_entry_rejected_for_time_starts_nothing(self):
        work(self.reg, "ana", (0, 10))
        self.reg.schedule_promotion("ana", "lead", 20)
        self.assertFalse(self.reg.enter("ana", 9))
        self.assertEqual(self.reg.current_role("ana"), ("engineer", 10))

    def test_second_promotion_is_refused_until_the_first_starts(self):
        reg = self.reg
        self.assertTrue(reg.schedule_promotion("ana", "lead", 20))
        self.assertFalse(reg.schedule_promotion("ana", "boss", 90))
        work(reg, "ana", (0, 1))
        self.assertEqual(reg.current_role("ana"), ("lead", 20))
        self.assertTrue(reg.schedule_promotion("ana", "boss", 90))
        work(reg, "ana", (1, 2))
        self.assertEqual(reg.salary("ana"), 110)

    def test_unknown_employee(self):
        self.assertFalse(self.reg.schedule_promotion("bob", "lead", 1))
        self.assertIsNone(self.reg.salary("bob"))
        self.assertIsNone(self.reg.salary_between("bob", 0, 1))

    def test_not_before(self):
        reg = self.reg
        reg.schedule_promotion("ana", "lead", 20, not_before=10)
        work(reg, "ana", (9, 10))
        self.assertEqual(reg.current_role("ana"), ("engineer", 10))
        work(reg, "ana", (10, 11))
        self.assertEqual(reg.current_role("ana"), ("lead", 20))
        self.assertEqual(reg.salary("ana"), 30)

    def test_open_session_is_not_paid(self):
        self.reg.enter("ana", 0)
        self.assertEqual(self.reg.salary("ana"), 0)

    def test_example_5_salary_window(self):
        reg = self.reg
        work(reg, "ana", (10, 20), (30, 40))
        self.assertEqual(reg.salary_between("ana", 15, 32), 70)
        self.assertEqual(reg.salary_between("ana", 20, 30), 0)
        self.assertEqual(reg.salary_between("ana", 12, 12), 0)
        self.assertEqual(reg.salary_between("ana", 0, 99), 200)
        reg.add_grant_period(10, 20)
        self.assertEqual(reg.salary_between("ana", 15, 32), 120)
        with self.assertRaises(ValueError):
            reg.salary_between("ana", 5, 4)

    def test_window_does_not_make_a_session_qualify(self):
        work(self.reg, "ana", (10, 20))
        self.reg.add_grant_period(12, 18)
        self.assertEqual(self.reg.salary_between("ana", 13, 17), 40)


class Level4(unittest.TestCase):
    def setUp(self):
        self.reg = EmployeeRegister()
        self.reg.add_employee("ana", "engineer", 10)

    def test_example_4_double_pay(self):
        reg = self.reg
        work(reg, "ana", (10, 20))
        reg.schedule_promotion("ana", "lead", 20)
        work(reg, "ana", (30, 40))
        self.assertEqual(reg.double_pay_total(), 0)
        reg.add_grant_period(15, 25)
        self.assertEqual(reg.salary("ana"), 300)
        reg.add_grant_period(30, 45)
        self.assertEqual(reg.salary("ana"), 500)
        self.assertEqual(reg.double_pay_total(), 400)
        self.assertEqual(reg.double_pay_total(extra_only=True), 200)

    def test_containment_edges(self):
        for grant, qualifies in (
            ((10, 20), True), ((9, 21), True), ((11, 20), False),
            ((10, 19), False), ((12, 18), False), ((0, 10), False), ((20, 30), False),
        ):
            with self.subTest(grant=grant):
                reg = EmployeeRegister()
                reg.add_employee("ana", "engineer", 1)
                reg.add_grant_period(*grant)
                work(reg, "ana", (10, 20))
                self.assertEqual(reg.double_pay_total(), 20 if qualifies else 0)

    def test_overlapping_grants_pay_double_once(self):
        for grant in ((0, 50), (5, 25), (0, 50), (10, 20)):
            self.reg.add_grant_period(*grant)
        work(self.reg, "ana", (10, 20))
        self.assertEqual(self.reg.salary("ana"), 200)

    def test_two_touching_grants_do_not_join(self):
        self.reg.add_grant_period(0, 10)
        self.reg.add_grant_period(10, 20)
        work(self.reg, "ana", (5, 15))
        self.assertEqual(self.reg.double_pay_total(), 0)

    def test_long_early_grant_survives_short_later_grant(self):
        self.reg.add_grant_period(0, 100)
        self.reg.add_grant_period(10, 20)
        work(self.reg, "ana", (15, 60))
        self.assertEqual(self.reg.double_pay_total(), 900)

    def test_total_covers_all_employees_and_skips_open_sessions(self):
        self.reg.add_employee("bob", "designer", 3)
        self.reg.add_grant_period(0, 10)
        work(self.reg, "ana", (0, 2))
        work(self.reg, "bob", (0, 10))
        self.reg.enter("ana", 4)
        self.assertEqual(self.reg.double_pay_total(), 100)

    def test_new_grant_replaces_several_and_keeps_its_neighbors(self):
        for grant in ((0, 5), (10, 14), (12, 18), (15, 20), (30, 40)):
            self.reg.add_grant_period(*grant)
        self.reg.add_grant_period(10, 20)  # shares a start with one and an end with another
        work(self.reg, "ana", (0, 5), (5, 10), (10, 20), (20, 30), (30, 40))
        self.assertEqual(self.reg.double_pay_total(extra_only=True), 50 + 100 + 100)

    def test_zero_length_session_and_zero_pay(self):
        self.reg.add_employee("vol", "volunteer", 0)
        self.reg.add_grant_period(5, 9)
        work(self.reg, "ana", (5, 5), (9, 9))
        work(self.reg, "vol", (5, 9))
        self.assertEqual(self.reg.double_pay_total(), 0)
        self.assertEqual(self.reg.salary("vol"), 0)
        self.assertEqual(self.reg.top_employees(10**18), [("vol", 4), ("ana", 0)])

    def test_bad_grants(self):
        for grant in ((5, 5), (6, 5)):
            with self.assertRaises(ValueError):
                self.reg.add_grant_period(*grant)


class Badge(unittest.TestCase):
    def test_badge_alternates(self):
        reg = BadgeRegister()
        reg.add_employee("ana", "engineer", 10)
        reg.schedule_promotion("ana", "lead", 20)
        self.assertEqual(reg.badge("ana", 3), "entry")
        self.assertIsNone(reg.badge("ana", 2))
        self.assertEqual(reg.badge("ana", 8), "exit")
        self.assertIsNone(reg.badge("ana", 7))
        self.assertIsNone(reg.badge("bob", 9))
        self.assertEqual(reg.total_time("ana"), 5)
        self.assertEqual(reg.salary("ana"), 100)
        with self.assertRaises(ValueError):
            reg.badge("ana", -1)


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(14)
        names, jobs = ["a", "b", "c", "d"], ["p", "q", "r"]
        for _ in range(250):
            reg, naive, clock = EmployeeRegister(), NaiveRegister(), 0
            for _ in range(60):
                clock += rng.randint(0, 3)
                t = max(0, clock - rng.choice([0, 0, 0, 0, 4]))
                e, job, pay = rng.choice(names), rng.choice(jobs), rng.randint(0, 9)
                kind = rng.choice(["add", "in", "in", "out", "out", "out", "promo", "grant"])
                if kind == "add":
                    self.assertEqual(reg.add_employee(e, job, pay), naive.add(e, job, pay))
                elif kind == "in":
                    self.assertEqual(reg.enter(e, t), naive.enter(e, t))
                elif kind == "out":
                    self.assertEqual(reg.exit(e, t), naive.exit(e, t))
                elif kind == "promo":
                    nb = rng.choice([0, 0, clock + 5])
                    self.assertEqual(
                        reg.schedule_promotion(e, job, pay, nb), naive.promote(e, job, pay, nb)
                    )
                else:
                    start = rng.randint(0, 90)
                    end = start + rng.randint(1, 25)
                    reg.add_grant_period(start, end)
                    naive.grants.append((start, end))
                self.assertEqual(reg.double_pay_total(extra_only=True), naive.extra())
            self.assertEqual(reg.double_pay_total(), 2 * naive.extra())
            for position in [None, *jobs]:
                n = rng.randint(0, 5)
                self.assertEqual(reg.top_employees(n, position), naive.top(n, position))
            for e in naive.roles:
                lo = rng.randint(0, 80)
                hi = lo + rng.randint(0, 40)
                self.assertEqual(reg.total_time(e), naive.time(e))
                self.assertEqual(reg.current_role(e), naive.roles[e])
                self.assertEqual(reg.salary(e), naive.salary(e))
                self.assertEqual(reg.salary_between(e, lo, hi), naive.salary(e, lo, hi))


if __name__ == "__main__":
    unittest.main()

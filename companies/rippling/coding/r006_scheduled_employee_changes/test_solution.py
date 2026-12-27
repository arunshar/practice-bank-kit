"""Tests for r006. Run with: practicebank test r006 --target solution"""
import os
import random
import tempfile
import threading
import unittest
from datetime import date, datetime, timedelta

from solution import (
    FIELDS,
    PAY_TYPES,
    ConflictError,
    HRSystem,
    NotEditableError,
    NotFoundError,
    SalarySchedule,
)

HIRE = date(2024, 1, 1)
TODAY = date(2026, 1, 15)
FEB = date(2026, 2, 1)
MAR = date(2026, 3, 1)
APR = date(2026, 4, 1)
END = date(2026, 12, 31)
DAY = timedelta(days=1)
BASE = {"manager": "boss", "department": "Sales", "salary": 100, "title": "Analyst"}


class HRCase(unittest.TestCase):
    def setUp(self):
        self.hr = HRSystem()
        self.addCleanup(self.hr.close)
        self.hr.add_employee("boss", HIRE, "Sales", 900, "Director")
        self.hr.add_employee("ann", HIRE, "Sales", 100, "Analyst", "boss", END)

    def plan(self, changes, day, **options):
        return self.hr.schedule_change("ann", changes, day, TODAY, **options)


class TestScheduling(HRCase):
    def test_constants(self):
        self.assertEqual(FIELDS, ("manager", "department", "salary", "title"))

    def test_source_same_field_same_day(self):
        self.plan({"salary": 120}, FEB)
        self.plan({"salary": 130}, FEB)
        self.assertEqual(self.hr.state_as_of("ann", FEB)["salary"], 130)
        self.assertEqual(self.hr.history("ann", TODAY)[0]["changes"], {"salary": 130})

    def test_source_other_field_same_day_is_merged(self):
        first = self.plan({"salary": 120}, FEB)
        second = self.plan({"title": "Manager"}, FEB)
        self.assertLess(first, second)
        self.assertEqual(self.hr.state_as_of("ann", FEB), {**BASE, "salary": 120, "title": "Manager"})
        self.assertEqual(self.hr.history("ann", TODAY), [
            {"effective_date": FEB, "status": "scheduled",
             "changes": {"salary": 120, "title": "Manager"}, "submission_ids": [first, second]}])

    def test_partial_overlap_on_one_day(self):
        self.plan({"salary": 120, "title": "Manager"}, FEB)
        self.plan({"salary": 130, "department": "Ops"}, FEB)
        self.assertEqual(self.hr.state_as_of("ann", FEB),
                         {"manager": "boss", "department": "Ops", "salary": 130, "title": "Manager"})

    def test_takes_effect_on_the_day_itself(self):
        self.plan({"title": "Manager"}, FEB)
        self.assertEqual(self.hr.state_as_of("ann", FEB - DAY), BASE)
        self.assertEqual(self.hr.state_as_of("ann", FEB)["title"], "Manager")

    def test_effective_date_beats_submission_order(self):
        self.plan({"salary": 140}, APR)
        self.plan({"salary": 120}, FEB)
        self.assertEqual(self.hr.state_as_of("ann", MAR)["salary"], 120)
        self.assertEqual(self.hr.state_as_of("ann", APR)["salary"], 140)
        self.assertEqual([e["effective_date"] for e in self.hr.history("ann", TODAY)], [FEB, APR])

    def test_later_submission_does_not_erase_other_fields(self):
        self.plan({"title": "Manager"}, FEB)
        self.plan({"salary": 150}, MAR)
        self.assertEqual(self.hr.state_as_of("ann", MAR), {**BASE, "title": "Manager", "salary": 150})

    def test_manager_can_be_cleared(self):
        self.plan({"manager": None}, FEB)
        self.assertIsNone(self.hr.state_as_of("ann", FEB)["manager"])
        self.assertEqual(self.hr.history("ann", TODAY)[0]["changes"], {"manager": None})

    def test_history_status_changes_on_the_effective_day(self):
        self.plan({"salary": 120}, FEB)
        status = lambda day: self.hr.history("ann", day)[0]["status"]
        self.assertEqual([status(FEB - DAY), status(FEB), status(FEB + DAY)],
                         ["scheduled", "effective", "effective"])

    def test_new_employee_has_empty_history(self):
        self.assertEqual(self.hr.history("ann", TODAY), [])

    def test_employees_are_independent(self):
        self.plan({"salary": 120}, FEB)
        self.assertEqual(self.hr.state_as_of("boss", FEB)["salary"], 900)
        self.assertEqual(self.hr.history("boss", TODAY), [])

    def test_caller_dict_is_copied(self):
        changes = {"salary": 120}
        self.plan(changes, FEB)
        changes["salary"] = 999
        self.assertEqual(self.hr.state_as_of("ann", FEB)["salary"], 120)


class TestLimits(HRCase):
    def test_must_be_after_today(self):
        for day in (TODAY - DAY, TODAY):
            with self.assertRaises(ValueError):
                self.plan({"salary": 120}, day)
        self.plan({"salary": 120}, TODAY + DAY)

    def test_termination_limit_is_inclusive(self):
        self.plan({"salary": 120}, END)
        with self.assertRaises(ValueError):
            self.plan({"salary": 120}, END + DAY)
        self.assertEqual(self.hr.state_as_of("ann", END)["salary"], 120)
        self.assertIsNone(self.hr.state_as_of("ann", END + DAY))

    def test_hire_limit_is_inclusive(self):
        self.hr.add_employee("new", MAR, "Ops", 50, "Intern")
        with self.assertRaises(ValueError):
            self.hr.schedule_change("new", {"salary": 60}, MAR - DAY, TODAY)
        self.hr.schedule_change("new", {"salary": 60}, MAR, TODAY)
        self.assertIsNone(self.hr.state_as_of("new", MAR - DAY))
        self.assertEqual(self.hr.state_as_of("new", MAR)["salary"], 60)

    def test_no_termination_date_means_no_upper_limit(self):
        self.hr.schedule_change("boss", {"salary": 950}, date(9999, 12, 31), TODAY)
        self.assertEqual(self.hr.state_as_of("boss", date(9999, 12, 31))["salary"], 950)

    def test_one_day_employment(self):
        self.hr.add_employee("temp", MAR, "Ops", 50, "Temp", termination_date=MAR)
        self.hr.schedule_change("temp", {"salary": 60}, MAR, TODAY)
        self.assertEqual(self.hr.state_as_of("temp", MAR)["salary"], 60)
        with self.assertRaises(ValueError):
            self.hr.add_employee("bad", MAR, "Ops", 50, "Temp", termination_date=MAR - DAY)

    def test_bad_changes_are_rejected_and_leave_no_rows(self):
        bad = [{}, None, [("salary", 5)], {"email": "x"}, {"salary": 0}, {"salary": -1},
               {"salary": True}, {"salary": 1.5}, {"salary": "120"}, {"salary": 2**63},
               {"title": ""}, {"title": None}, {"department": "  "}, {"manager": "ann"},
               {"manager": "ghost"}, {"manager": ""}, {"title": "Good", "salary": 0}]
        for changes in bad:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.plan(changes, FEB)
        self.assertEqual(self.hr.history("ann", TODAY), [])

    def test_dates_must_be_plain_dates(self):
        for day in ("2026-02-01", datetime(2026, 2, 1, 9), None):
            with self.subTest(day=day), self.assertRaises(ValueError):
                self.plan({"salary": 120}, day)
            with self.subTest(day=day), self.assertRaises(ValueError):
                self.hr.state_as_of("ann", day)

    def test_unknown_and_duplicate_employees(self):
        with self.assertRaises(NotFoundError):
            self.hr.schedule_change("ghost", {"salary": 1}, FEB, TODAY)
        with self.assertRaises(NotFoundError):
            self.hr.state_as_of("ghost", FEB)
        with self.assertRaises(NotFoundError):
            self.hr.history("ghost", TODAY)
        with self.assertRaises(ConflictError):
            self.hr.add_employee("ann", HIRE, "Ops", 1, "Copy")


class TestMoreScheduling(HRCase):
    def test_return_to_todays_value_is_a_real_change(self):
        self.plan({"salary": 120}, FEB)
        self.plan({"salary": 100}, APR)
        self.assertEqual([self.hr.state_as_of("ann", d)["salary"] for d in (TODAY, MAR, APR)],
                         [100, 120, 100])

    def test_later_submission_overrides_part_of_an_earlier_one_only(self):
        self.plan({"manager": None, "salary": 120}, FEB)
        self.plan({"title": "Lead"}, MAR)
        self.plan({"manager": "boss"}, FEB)
        self.assertEqual(self.hr.state_as_of("ann", MAR), {**BASE, "salary": 120, "title": "Lead"})
        self.assertEqual(self.hr.history("ann", TODAY)[0]["changes"], {"manager": "boss", "salary": 120})

    def test_non_ascii_text_survives(self):
        self.plan({"title": "Ingénieur ٣ 工程"}, FEB)
        self.assertEqual(self.hr.state_as_of("ann", FEB)["title"], "Ingénieur ٣ 工程")


class TestStorage(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "hr.db")

    def open(self):
        hr = HRSystem(self.path)
        self.addCleanup(hr.close)
        return hr

    def test_changes_survive_a_restart(self):
        first = HRSystem(self.path)
        first.add_employee("ann", HIRE, "Sales", 100, "Analyst")
        first.schedule_change("ann", {"salary": 120}, FEB, TODAY)
        first.close()
        self.assertEqual(self.open().state_as_of("ann", FEB)["salary"], 120)

    def test_concurrent_submissions(self):
        self.open().add_employee("ann", HIRE, "Sales", 100, "Analyst")
        ids, errors, lock = [], [], threading.Lock()

        def work(number):
            try:
                hr = HRSystem(self.path)
                try:
                    for step in range(5):
                        salary = 1000 + number * 10 + step
                        got = hr.schedule_change("ann", {"salary": salary}, FEB, TODAY)
                        retry = hr.schedule_change("ann", {"title": "Lead"}, MAR, TODAY,
                                                   idempotency_key="one-click")
                        with lock:
                            ids.append((got, salary, retry))
                finally:
                    hr.close()
            except Exception as error:  # reported by the main thread
                with lock:
                    errors.append(error)

        threads = [threading.Thread(target=work, args=(n,)) for n in range(6)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        self.assertEqual(len({got for got, _, _ in ids}), 30)
        self.assertEqual(len({retry for _, _, retry in ids}), 1)
        self.assertEqual(self.open().state_as_of("ann", FEB)["salary"], max(ids)[1])


class TestFollowUps(HRCase):
    def test_backdated_change_stops_at_the_next_known_change(self):
        jan, dec = date(2026, 1, 1), date(2025, 12, 1)
        self.plan({"salary": 150}, jan, allow_past=True)
        late = self.plan({"salary": 120, "title": "Senior"}, dec, allow_past=True)
        self.assertEqual(self.hr.state_as_of("ann", dec - DAY), BASE)
        self.assertEqual(self.hr.state_as_of("ann", dec)["salary"], 120)
        self.assertEqual(self.hr.state_as_of("ann", jan), {**BASE, "salary": 150, "title": "Senior"})
        self.assertEqual(self.hr.retroactive_effect(late, TODAY), {
            "salary": {"first_day": dec, "last_day": jan - DAY, "before": 100, "after": 120},
            "title": {"first_day": dec, "last_day": TODAY, "before": "Analyst", "after": "Senior"}})

    def test_backdating_keeps_the_employment_limits(self):
        self.plan({"salary": 90}, HIRE, allow_past=True)
        self.assertEqual(self.hr.state_as_of("ann", HIRE)["salary"], 90)
        with self.assertRaises(ValueError):
            self.plan({"salary": 90}, HIRE - DAY, allow_past=True)

    def test_what_was_known_earlier(self):
        first = self.plan({"salary": 120}, FEB)
        second = self.plan({"salary": 130}, FEB)
        values = [self.hr.state_as_of("ann", FEB, known)["salary"] for known in (0, first, second)]
        self.assertEqual(values, [100, 120, 130])
        for bad in (-1, True, 1.0):
            with self.assertRaises(ValueError):
                self.hr.state_as_of("ann", FEB, bad)

    def test_retroactive_effect_edges(self):
        future = self.plan({"salary": 120}, FEB)
        self.assertEqual(self.hr.retroactive_effect(future, FEB - DAY), {})
        self.assertEqual(self.hr.retroactive_effect(future, FEB)["salary"]["last_day"], FEB)
        same = self.plan({"salary": 120}, FEB)
        self.assertEqual(self.hr.retroactive_effect(same, MAR), {})
        # A change submitted later must not shorten the effect of an earlier submission.
        self.plan({"salary": 140}, MAR)
        self.assertEqual(self.hr.retroactive_effect(future, APR)["salary"]["last_day"], APR)
        # Nothing is owed after the termination date.
        self.assertEqual(self.hr.retroactive_effect(future, END + DAY)["salary"]["last_day"], END)
        # A following change that starts today leaves yesterday as the last day.
        middle = self.plan({"salary": 125}, date(2026, 2, 10))
        self.assertEqual(self.hr.retroactive_effect(middle, MAR)["salary"]["last_day"], MAR - DAY)
        with self.assertRaises(NotFoundError):
            self.hr.retroactive_effect(99, TODAY)
        for bad in (0, -1, True):
            with self.assertRaises(ValueError):
                self.hr.retroactive_effect(bad, TODAY)

    def test_retry_with_the_same_key(self):
        first = self.plan({"salary": 120, "title": "Lead"}, FEB, idempotency_key="k1")
        self.assertEqual(self.plan({"title": "Lead", "salary": 120}, FEB, idempotency_key="k1"), first)
        # The retry can arrive after the change has taken effect.
        self.assertEqual(self.hr.schedule_change("ann", {"salary": 120, "title": "Lead"}, FEB, MAR,
                                                 idempotency_key="k1"), first)
        self.assertEqual(self.hr.history("ann", TODAY)[0]["submission_ids"], [first])

    def test_key_reuse_with_other_input(self):
        self.plan({"salary": 120}, FEB, idempotency_key="k1")
        for changes, day in (({"salary": 121}, FEB), ({"salary": 120}, MAR), ({"title": "X"}, FEB),
                             ({"salary": 120, "title": "X"}, FEB)):
            with self.subTest(changes=changes, day=day), self.assertRaises(ConflictError):
                self.plan(changes, day, idempotency_key="k1")
        with self.assertRaises(ConflictError):
            self.hr.schedule_change("boss", {"salary": 120}, FEB, TODAY, idempotency_key="k1")
        with self.assertRaises(ValueError):
            self.plan({"salary": 120}, FEB, idempotency_key=" ")

    def test_failed_request_does_not_use_up_the_key(self):
        with self.assertRaises(ValueError):
            self.plan({"salary": 120}, TODAY, idempotency_key="k1")
        self.plan({"salary": 120}, FEB, idempotency_key="k1")

    def test_due_changes(self):
        self.plan({"salary": 120}, FEB)
        self.plan({"title": "Lead"}, FEB)
        self.hr.schedule_change("boss", {"title": "VP"}, FEB, TODAY)
        self.plan({"salary": 150}, MAR)
        both = [(FEB, "ann", {"salary": 120, "title": "Lead"}), (FEB, "boss", {"title": "VP"})]
        self.assertEqual(self.hr.due_changes(FEB - DAY, FEB), both)
        self.assertEqual(self.hr.due_changes(FEB, MAR - DAY), [])
        self.assertEqual(self.hr.due_changes(TODAY, MAR), both + [(MAR, "ann", {"salary": 150})])
        self.assertEqual(self.hr.due_changes(FEB, FEB), [])
        with self.assertRaises(ValueError):
            self.hr.due_changes(MAR, FEB)


class TestRandom(unittest.TestCase):
    def test_against_replay(self):
        rng = random.Random(6)
        start = date(2025, 1, 1)
        for _ in range(60):
            length = rng.randint(1, 12)
            end = start + length * DAY
            hr = HRSystem()
            hr.add_employee("m1", start, "A", 1, "T")
            hr.add_employee("m2", start, "A", 1, "T")
            base = {"manager": "m1", "department": "A", "salary": 1, "title": "T"}
            hr.add_employee("e", start, "A", 1, "T", "m1", end)
            log = []

            def replay(day, known):
                """Apply every known change by date, then by submission number."""
                state = dict(base)
                for when, number, changes in sorted(log, key=lambda item: item[:2]):
                    if when <= day and number <= known:
                        state.update(changes)
                return state

            for _ in range(rng.randint(0, 12)):
                pool = {"manager": rng.choice(["m1", "m2", None]), "department": rng.choice("AB"),
                        "salary": rng.randint(1, 3), "title": rng.choice("TU")}
                names = rng.sample(list(pool), rng.randint(1, 4))
                changes = {name: pool[name] for name in names}
                when = start + rng.randint(0, length) * DAY
                number = hr.schedule_change("e", changes, when, start, allow_past=True)
                log.append((when, number, changes))
            top = max([number for _, number, _ in log], default=0)
            days = [start + n * DAY for n in range(length + 1)]
            for day in days:
                self.assertEqual(hr.state_as_of("e", day), replay(day, top))
                known = rng.randint(0, top)
                self.assertEqual(hr.state_as_of("e", day, known), replay(day, known))
            now = rng.choice(days)
            merged = {}
            for when, _, changes in sorted(log, key=lambda item: item[:2]):
                merged.setdefault(when, {}).update(changes)
            self.assertEqual({e["effective_date"]: e["changes"] for e in hr.history("e", now)}, merged)
            for _, number, _ in log:
                expected = {}
                for name in base:
                    changed = [d for d in days if d <= now
                               and replay(d, number)[name] != replay(d, number - 1)[name]]
                    if changed:
                        expected[name] = {"first_day": changed[0], "last_day": changed[-1],
                                          "before": replay(changed[0], number - 1)[name],
                                          "after": replay(changed[0], number)[name]}
                self.assertEqual(hr.retroactive_effect(number, now), expected)
            hr.close()


class TestSalarySchedule(unittest.TestCase):
    NOW = date(2025, 1, 1)
    JULY = date(2025, 7, 1)
    OLD = {"amount": 10_000_000, "currency": "USD", "pay_type": "annual"}

    def setUp(self):
        self.pay = SalarySchedule()
        self.addCleanup(self.pay.close)
        self.pay.add_employee("emp_123", HIRE, END)
        self.first = self.pay.create("emp_123", 10_000_000, "USD", "annual", HIRE, HIRE, "hr")

    def july(self, amount=12_000_000, **options):
        return self.pay.create("emp_123", amount, "USD", "annual", self.JULY, self.NOW, "hr", **options)

    def test_source_example(self):
        made = self.july()
        self.assertEqual(made, {
            "change_id": made["change_id"], "employee_id": "emp_123", "amount": 12_000_000,
            "currency": "USD", "pay_type": "annual", "effective_date": self.JULY,
            "status": "scheduled", "version": 1, "supersedes_id": None})
        self.assertEqual(self.pay.salary_on("emp_123", date(2025, 6, 30)), self.OLD)
        self.assertEqual(self.pay.salary_on("emp_123", self.JULY), {**self.OLD, "amount": 12_000_000})

    def test_second_change_on_one_day_is_refused(self):
        self.july()
        for amount in (12_000_000, 13_000_000):
            with self.assertRaises(ConflictError):
                self.july(amount)
        self.assertEqual(self.pay.salary_on("emp_123", self.JULY)["amount"], 12_000_000)

    def test_create_limits(self):
        create = lambda day, now: self.pay.create("emp_123", 5, "USD", "hourly", day, now, "hr")
        with self.assertRaises(ValueError):
            create(self.NOW - DAY, self.NOW)
        self.assertEqual(create(self.NOW, self.NOW)["status"], "effective")
        create(END, self.NOW)
        with self.assertRaises(ValueError):
            create(END + DAY, self.NOW)
        with self.assertRaises(ValueError):
            create(HIRE - DAY, HIRE - DAY)

    def test_no_salary_outside_employment_or_before_the_first_change(self):
        self.assertIsNone(self.pay.salary_on("emp_123", HIRE - DAY))
        self.assertEqual(self.pay.salary_on("emp_123", END), self.OLD)
        self.assertIsNone(self.pay.salary_on("emp_123", END + DAY))
        self.pay.add_employee("empty", HIRE)
        self.assertIsNone(self.pay.salary_on("empty", self.JULY))

    def test_update(self):
        made = self.july()
        edited = self.pay.update(made["change_id"], 1, self.NOW, "hr", amount=12_500_000,
                                 effective_date=self.JULY + DAY)
        self.assertEqual((edited["amount"], edited["version"], edited["currency"]), (12_500_000, 2, "USD"))
        self.assertEqual(self.pay.salary_on("emp_123", self.JULY), self.OLD)
        self.assertEqual(self.pay.salary_on("emp_123", self.JULY + DAY)["amount"], 12_500_000)
        with self.assertRaises(ConflictError):  # a second editor still holds version 1
            self.pay.update(made["change_id"], 1, self.NOW, "other", amount=1)
        self.july()
        with self.assertRaises(ConflictError):  # the target day is taken
            self.pay.update(made["change_id"], 2, self.NOW, "hr", effective_date=self.JULY)
        for bad in ({}, {"amount": 0}, {"effective_date": self.NOW}, {"effective_date": END + DAY}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.pay.update(made["change_id"], 2, self.NOW, "hr", **bad)
        self.assertEqual(self.pay.events(made["change_id"]), [("created", "hr", 1), ("updated", "hr", 2)])

    def test_no_edit_or_cancel_from_the_effective_day(self):
        made = self.july()
        number = made["change_id"]
        for now in (self.JULY, self.JULY + DAY):
            with self.assertRaises(NotEditableError):
                self.pay.update(number, 1, now, "hr", amount=1)
            with self.assertRaises(NotEditableError):
                self.pay.cancel(number, 1, now, "hr")
        self.assertEqual(self.pay.cancel(number, 1, self.JULY - DAY, "hr")["status"], "cancelled")

    def test_cancel_frees_the_day_and_restores_the_old_salary(self):
        made = self.july()
        with self.assertRaises(ConflictError):
            self.pay.cancel(made["change_id"], 2, self.NOW, "hr")
        self.pay.cancel(made["change_id"], 1, self.NOW, "lead")
        self.assertEqual(self.pay.salary_on("emp_123", self.JULY), self.OLD)
        with self.assertRaises(NotEditableError):
            self.pay.cancel(made["change_id"], 2, self.NOW, "hr")
        again = self.july(13_000_000)
        ids = lambda **options: [c["change_id"] for c in self.pay.timeline("emp_123", self.NOW, **options)]
        self.assertEqual(ids(), [self.first["change_id"], again["change_id"]])
        self.assertEqual(ids(include_inactive=True),
                         [self.first["change_id"], made["change_id"], again["change_id"]])
        self.assertEqual(self.pay.events(made["change_id"]), [("created", "hr", 1), ("cancelled", "lead", 2)])

    def test_correction(self):
        made = self.july()
        with self.assertRaises(NotEditableError):
            self.pay.correct(made["change_id"], 1, self.JULY - DAY, "hr", amount=1)
        fixed = self.pay.correct(made["change_id"], 1, self.JULY, "hr", amount=12_100_000)
        self.assertEqual((fixed["supersedes_id"], fixed["effective_date"], fixed["status"]),
                         (made["change_id"], self.JULY, "effective"))
        self.assertEqual(self.pay.salary_on("emp_123", self.JULY)["amount"], 12_100_000)
        with self.assertRaises(NotEditableError):
            self.pay.correct(made["change_id"], 2, self.JULY, "hr", amount=1)
        with self.assertRaises(ConflictError):
            self.pay.correct(fixed["change_id"], 9, self.JULY, "hr", amount=1)
        with self.assertRaises(ValueError):
            self.pay.correct(fixed["change_id"], 1, self.JULY, "hr")
        self.assertEqual([c["status"] for c in self.pay.timeline("emp_123", self.JULY, True)],
                         ["effective", "superseded", "effective"])

    def test_idempotent_create(self):
        made = self.july(idempotency_key="k")
        self.pay.update(made["change_id"], 1, self.NOW, "hr", amount=1)
        self.assertEqual(self.july(idempotency_key="k"), made)
        with self.assertRaises(ConflictError):
            self.july(13_000_000, idempotency_key="k")
        self.assertEqual(len(self.pay.timeline("emp_123", self.NOW)), 2)

    def test_bad_input(self):
        self.assertEqual(PAY_TYPES, ("annual", "hourly"))
        good = ("emp_123", 5, "USD", "annual", self.JULY, self.NOW, "hr")
        for place, value in ((1, 0), (1, -5), (1, True), (1, 5.0), (1, 2**63), (2, "usd"), (2, "US"),
                             (2, "ÜSD"), (2, None), (3, "weekly"), (4, "2025-07-01"),
                             (4, datetime(2025, 7, 1)), (6, "")):
            bad = list(good)
            bad[place] = value
            with self.subTest(place=place, value=value), self.assertRaises(ValueError):
                self.pay.create(*bad)
        for number in (0, -1, True):
            with self.assertRaises(ValueError):
                self.pay.cancel(number, 1, self.NOW, "hr")
        with self.assertRaises(NotFoundError):
            self.pay.cancel(99, 1, self.NOW, "hr")
        with self.assertRaises(NotFoundError):
            self.pay.events(99)
        with self.assertRaises(NotFoundError):
            self.pay.create("ghost", *good[1:])
        with self.assertRaises(ConflictError):
            self.pay.add_employee("emp_123", HIRE)

    def test_odd_types_are_rejected_as_bad_input(self):
        for employee in ({"emp_123"}, None, 5, HIRE, ""):
            with self.subTest(employee=employee), self.assertRaises(ValueError):
                self.pay.create(employee, 5, "USD", "annual", self.JULY, self.NOW, "hr")
        made = self.july()
        for version in (True, 1.0, "1", 0, -1, None):
            with self.subTest(version=version), self.assertRaises(ValueError):
                self.pay.cancel(made["change_id"], version, self.NOW, "hr")
        self.assertEqual(self.pay.timeline("emp_123", self.NOW)[-1], made)

    def test_failed_move_changes_nothing(self):
        self.july()
        other = self.pay.create("emp_123", 7, "USD", "hourly", self.JULY + DAY, self.NOW, "hr")
        with self.assertRaises(ConflictError):
            self.pay.update(other["change_id"], 1, self.NOW, "hr", amount=8, effective_date=self.JULY)
        self.assertEqual(self.pay.timeline("emp_123", self.NOW)[-1], other)
        self.assertEqual(self.pay.events(other["change_id"]), [("created", "hr", 1)])

    def test_random_against_active_list(self):
        rng = random.Random(66)
        for _ in range(30):
            pay = SalarySchedule()
            pay.add_employee("e", self.NOW)
            active = {}  # effective day -> (change id, version, amount)
            for _ in range(40):
                day = self.NOW + rng.randint(1, 10) * DAY
                amount = rng.randint(1, 99)
                if day not in active:
                    made = pay.create("e", amount, "USD", "hourly", day, self.NOW, "x")
                    active[day] = (made["change_id"], 1, amount)
                elif rng.random() < 0.5:
                    pay.cancel(*active.pop(day)[:2], self.NOW, "x")
                else:
                    number, version, _ = active[day]
                    pay.update(number, version, self.NOW, "x", amount=amount)
                    active[day] = (number, version + 1, amount)
            for offset in range(13):
                day = self.NOW + offset * DAY
                known = [d for d in active if d <= day]
                got = pay.salary_on("e", day)
                self.assertEqual(got and got["amount"], active[max(known)][2] if known else None)
            pay.close()


if __name__ == "__main__":
    unittest.main()

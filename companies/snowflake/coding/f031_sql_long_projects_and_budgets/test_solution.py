import random
import sqlite3
import unittest
from datetime import date, datetime, timedelta
from fractions import Fraction

from solution import (
    average_share_by_employee,
    average_share_by_employee_rows,
    budget_per_employee,
    employee_project_cents,
    employee_project_shares,
    names_on_long_projects,
    names_on_long_projects_rows,
    overall_average_share,
)

SCHEMA = """
CREATE TABLE employees (
    employee_id INTEGER PRIMARY KEY,
    name        TEXT NOT NULL
);
CREATE TABLE projects (
    project_id INTEGER PRIMARY KEY,
    start_date TEXT NOT NULL CHECK (start_date IS date(start_date)),
    end_date   TEXT CHECK (end_date IS date(end_date)),
    budget     INTEGER NOT NULL CHECK (budget >= 0),
    CHECK (end_date >= start_date)
);
CREATE TABLE project_assignments (
    project_id  INTEGER NOT NULL REFERENCES projects (project_id),
    employee_id INTEGER NOT NULL REFERENCES employees (employee_id),
    role        TEXT NOT NULL
);
"""

AS_OF = date(2026, 6, 30)
EMPLOYEES = [(1, "Ana"), (2, "Ben"), (3, "Chen"), (4, "Dia"), (5, "Ben"), (6, "Eli")]
PROJECTS = [
    (10, date(2026, 1, 1), date(2026, 4, 1), 900),
    (11, date(2026, 1, 1), date(2026, 4, 2), 1000),
    (12, date(2025, 3, 1), None, 600),
    (13, date(2026, 2, 1), date(2026, 12, 31), 500),
    (14, date(2026, 1, 1), date(2026, 5, 1), 400),
]
ASSIGNMENTS = [
    (10, 1, "dev"), (10, 2, "dev"),
    (11, 1, "dev"), (11, 3, "dev"), (11, 5, "dev"), (11, 5, "lead"),
    (12, 4, "dev"),
    (13, 2, "dev"),
]
DATA = (EMPLOYEES, PROJECTS, ASSIGNMENTS)


def brute_names(employees, projects, assignments, as_of, min_days):
    """Scan every triple of rows, and count days one at a time."""
    found = []
    for employee_id, name in employees:
        hit = False
        for project_id, start, end, _ in projects:
            for a_project, a_employee, _ in assignments:
                if (a_project, a_employee) != (project_id, employee_id):
                    continue
                if end is None or end > as_of:
                    continue
                days, day = 0, start
                while day != end:
                    day += timedelta(days=1)
                    days += 1
                if days > min_days:
                    hit = True
        if hit:
            found.append((name, employee_id))
    return [name for name, _ in sorted(found)]


def brute_shares(employees, projects, assignments):
    """Return exact {(project_id, employee_id): share}."""
    shares = {}
    for project_id, _, _, budget in projects:
        people = [e for e, _ in employees
                  if any(a[:2] == (project_id, e) for a in assignments)]
        for e in people:
            shares[project_id, e] = Fraction(budget, len(people))
    return shares


class DatabaseCase(unittest.TestCase):
    def connect(self, employees=(), projects=(), assignments=()):
        connection = sqlite3.connect(":memory:")
        self.addCleanup(connection.close)
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(SCHEMA)
        connection.executemany("INSERT INTO employees VALUES (?, ?)", employees)
        connection.executemany(
            "INSERT INTO projects VALUES (?, ?, ?, ?)",
            [(i, s.isoformat(), e.isoformat() if e else None, b)
             for i, s, e, b in projects],
        )
        connection.executemany(
            "INSERT INTO project_assignments VALUES (?, ?, ?)", assignments)
        return connection

    def names(self, employees, projects, assignments, as_of=AS_OF, **kwargs):
        """Run the SQL and the Python version, and require the same answer."""
        connection = self.connect(employees, projects, assignments)
        by_sql = names_on_long_projects(connection, as_of, **kwargs)
        by_rows = names_on_long_projects_rows(
            employees, projects, assignments, as_of, **kwargs)
        self.assertEqual(by_sql, by_rows)
        return by_sql

    def assert_rows(self, actual, expected):
        """Compare rows exactly, except that the last value may be a near float."""
        self.assertEqual([tuple(r[:-1]) for r in actual], [r[:-1] for r in expected])
        for got, want in zip(actual, expected):
            if want[-1] is None:
                self.assertIsNone(got[-1], got)
            else:
                self.assertIsNotNone(got[-1], got)
                self.assertAlmostEqual(got[-1], float(want[-1]), places=6, msg=str(got))


class LongProjectNames(DatabaseCase):
    def one_project(self, start, end, as_of=AS_OF, **kwargs):
        return self.names([(1, "Ana")], [(1, start, end, 5)], [(1, 1, "dev")],
                          as_of, **kwargs)

    def test_example_1(self):
        self.assertEqual(self.names(*DATA), ["Ana", "Ben", "Chen"])

    def test_exactly_90_days_does_not_count(self):
        start = date(2026, 1, 1)
        self.assertEqual(self.one_project(start, start + timedelta(days=90)), [])
        self.assertEqual(self.one_project(start, start + timedelta(days=91)), ["Ana"])

    def test_leap_day_is_counted(self):
        self.assertEqual(self.one_project(date(2024, 1, 1), date(2024, 4, 1)), ["Ana"])
        self.assertEqual(self.one_project(date(2023, 1, 1), date(2023, 4, 1)), [])

    def test_end_date_against_as_of(self):
        start, end = date(2026, 1, 1), date(2026, 6, 1)
        self.assertEqual(self.one_project(start, end, end), ["Ana"])
        self.assertEqual(self.one_project(start, end, end - timedelta(days=1)), [])

    def test_open_project_is_not_finished(self):
        self.assertEqual(self.one_project(date(2020, 1, 1), None), [])

    def test_min_days_is_a_parameter(self):
        day = date(2026, 1, 1)
        self.assertEqual(self.one_project(day, day, min_days=0), [])
        self.assertEqual(
            self.one_project(day, day + timedelta(days=1), min_days=0), ["Ana"])

    def test_huge_min_days(self):
        start, end = date.min, date.max
        days = (end - start).days
        self.assertEqual(self.one_project(start, end, end, min_days=days - 1), ["Ana"])
        for min_days in (days, days + 1, 2**63, 10**30):
            self.assertEqual(self.one_project(start, end, end, min_days=min_days), [])

    def test_one_entry_per_employee(self):
        projects = [(i, date(2025, 1, 1), date(2025, 12, 31), 1) for i in (1, 2)]
        employees = [(1, "Zed"), (2, "Ben"), (3, "Ben")]
        assignments = [(1, 1, "dev"), (1, 1, "lead"), (2, 1, "dev"),
                       (1, 2, "dev"), (2, 3, "dev")]
        self.assertEqual(self.names(employees, projects, assignments),
                         ["Ben", "Ben", "Zed"])

    def test_empty_tables(self):
        self.assertEqual(self.names([], [], []), [])

    def test_bad_arguments(self):
        connection = self.connect(*DATA)
        for as_of in ("2026-06-30", None, datetime(2026, 6, 30)):
            with self.subTest(as_of=as_of):
                with self.assertRaises(ValueError):
                    names_on_long_projects(connection, as_of)
                with self.assertRaises(ValueError):
                    names_on_long_projects_rows(*DATA, as_of)
        for min_days in (-1, True, 90.0, "90", None):
            with self.subTest(min_days=min_days):
                with self.assertRaises(ValueError):
                    names_on_long_projects(connection, AS_OF, min_days)
                with self.assertRaises(ValueError):
                    names_on_long_projects_rows(*DATA, AS_OF, min_days)


class BudgetShares(DatabaseCase):
    def test_example_2_per_project(self):
        self.assert_rows(
            budget_per_employee(self.connect(*DATA)),
            [(10, 450), (11, Fraction(1000, 3)), (12, 600), (13, 500), (14, None)])

    def test_example_3_per_employee(self):
        expected = [
            (1, "Ana", Fraction(1175, 3)), (2, "Ben", 475),
            (3, "Chen", Fraction(1000, 3)), (4, "Dia", 600),
            (5, "Ben", Fraction(1000, 3)), (6, "Eli", None)]
        self.assert_rows(average_share_by_employee(self.connect(*DATA)), expected)
        self.assert_rows(average_share_by_employee_rows(*DATA), expected)

    def test_variant_1_share_rows(self):
        third = Fraction(1000, 3)
        self.assert_rows(
            employee_project_shares(self.connect(*DATA)),
            [(10, 1, 450), (10, 2, 450), (11, 1, third), (11, 3, third),
             (11, 5, third), (12, 4, 600), (13, 2, 500)])

    def test_variant_2_overall_average(self):
        self.assertAlmostEqual(overall_average_share(self.connect(*DATA)), 3000 / 7)

    def test_variant_3_cents(self):
        self.assertEqual(
            employee_project_cents(self.connect(*DATA)),
            [(10, 1, 45000), (10, 2, 45000), (11, 1, 33334), (11, 3, 33333),
             (11, 5, 33333), (12, 4, 60000), (13, 2, 50000)])

    def test_share_below_one_is_not_cut_to_zero(self):
        connection = self.connect(
            [(1, "Ana"), (2, "Ben")], [(1, AS_OF, None, 1)],
            [(1, 1, "dev"), (1, 2, "dev")])
        self.assertEqual(budget_per_employee(connection), [(1, 0.5)])
        self.assertEqual(overall_average_share(connection), 0.5)

    def test_more_people_than_cents(self):
        people = [(i, "Ana") for i in range(1, 102)]
        connection = self.connect(
            people, [(1, AS_OF, None, 1)], [(1, i, "dev") for i, _ in people])
        cents = [c for _, _, c in employee_project_cents(connection)]
        self.assertEqual(cents, [1] * 100 + [0])

    def test_largest_budget_keeps_exact_cents(self):
        connection = self.connect(
            [(1, "Ana"), (2, "Ben"), (3, "Chen")], [(1, AS_OF, None, 10**15)],
            [(1, 1, "dev"), (1, 2, "dev"), (1, 3, "dev")])
        third = 10**17 // 3
        self.assertEqual(employee_project_cents(connection),
                         [(1, 1, third + 1), (1, 2, third), (1, 3, third)])

    def test_zero_budget_is_a_zero_share(self):
        connection = self.connect([(1, "Ana")], [(1, AS_OF, None, 0)], [(1, 1, "dev")])
        self.assertEqual(budget_per_employee(connection), [(1, 0.0)])
        self.assertEqual(average_share_by_employee(connection), [(1, "Ana", 0.0)])
        self.assertEqual(employee_project_cents(connection), [(1, 1, 0)])

    def test_empty_tables(self):
        connection = self.connect()
        self.assertEqual(budget_per_employee(connection), [])
        self.assertEqual(average_share_by_employee(connection), [])
        self.assertEqual(employee_project_shares(connection), [])
        self.assertIsNone(overall_average_share(connection))
        self.assertEqual(employee_project_cents(connection), [])
        self.assertEqual(average_share_by_employee_rows([], [], []), [])


class BadRows(unittest.TestCase):
    def test_python_versions_refuse_bad_rows(self):
        day = date(2026, 1, 2)
        person, project = [(1, "Ana")], [(1, day, day, 5)]
        cases = {
            "repeated employee": (person * 2, project, []),
            "repeated project": (person, project * 2, []),
            "unknown employee": (person, project, [(1, 2, "dev")]),
            "unknown project": (person, project, [(-1, 1, "dev")]),
            "negative budget": (person, [(1, day, day, -1)], []),
            "end before start": (person, [(1, day, date(2026, 1, 1), 5)], []),
        }
        for label, rows in cases.items():
            with self.subTest(label):
                with self.assertRaises(ValueError):
                    average_share_by_employee_rows(*rows)
                with self.assertRaises(ValueError):
                    names_on_long_projects_rows(*rows, AS_OF)


class Randomized(DatabaseCase):
    def test_against_brute_force(self):
        rng = random.Random(31)
        for _ in range(250):
            employees = [(i, rng.choice(["Ana", "Ben", "Chen", "ana"]))
                         for i in rng.sample(range(1, 30), rng.randint(0, 6))]
            projects = []
            for i in rng.sample(range(1, 30), rng.randint(0, 6)):
                start = date(2026, 1, 1) + timedelta(days=rng.randint(0, 100))
                length = rng.choice([None, 0, 89, 90, 91, 92, rng.randint(0, 200)])
                end = None if length is None else start + timedelta(days=length)
                projects.append((i, start, end, rng.randint(0, 1000)))
            assignments = []
            if employees and projects:
                assignments = [
                    (rng.choice(projects)[0], rng.choice(employees)[0],
                     rng.choice(["dev", "lead"]))
                    for _ in range(rng.randint(0, 12))]
            data = (employees, projects, assignments)
            as_of = date(2026, 1, 1) + timedelta(days=rng.randint(60, 250))
            min_days = rng.choice([0, 89, 90, 91])
            self.assertEqual(self.names(*data, as_of, min_days=min_days),
                             brute_names(*data, as_of, min_days))

            shares = brute_shares(*data)
            connection = self.connect(*data)
            self.assert_rows(employee_project_shares(connection),
                             [(p, e, s) for (p, e), s in sorted(shares.items())])
            self.assert_rows(
                budget_per_employee(connection),
                [(p, next((s for (q, _), s in shares.items() if q == p), None))
                 for p in sorted(row[0] for row in projects)])
            per_employee = []
            for e, name in sorted(employees):
                mine = [s for (_, x), s in shares.items() if x == e]
                per_employee.append((e, name, sum(mine) / len(mine) if mine else None))
            self.assert_rows(average_share_by_employee(connection), per_employee)
            self.assert_rows(average_share_by_employee_rows(*data), per_employee)
            overall = sum(shares.values()) / len(shares) if shares else None
            self.assert_rows([(overall_average_share(connection),)], [(overall,)])
            self.check_cents(employee_project_cents(connection), projects, shares)

    def check_cents(self, rows, projects, shares):
        self.assertEqual([r[:2] for r in rows], sorted(shares))
        for project_id, _, _, budget in projects:
            cents = [c for p, _, c in rows if p == project_id]
            if cents:
                self.assertEqual(sum(cents), budget * 100)
                self.assertLessEqual(max(cents) - min(cents), 1)
                self.assertEqual(cents, sorted(cents, reverse=True))


if __name__ == "__main__":
    unittest.main()

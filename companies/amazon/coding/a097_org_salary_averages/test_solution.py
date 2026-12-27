"""Tests for a097. They import only the public names from solution."""

import random
import sqlite3
import unittest
from fractions import Fraction

from solution import (
    SalaryTracker,
    all_org_averages,
    average_direct_salary,
    average_org_salary,
    top_average_manager,
    top_org_average_manager,
)

COMPANY = [
    ("ana", None, 400),
    ("bo", "ana", 120),
    ("cy", "ana", 320),
    ("di", "bo", 100),
    ("ed", "bo", 140),
    ("flo", "cy", 210),
    ("gus", "flo", 200),
]
TIE = [
    ("root", None, 10),
    ("zed", "root", 10),
    ("amy", "root", 10),
    ("p", "zed", 50),
    ("q", "amy", 50),
]


def brute_below(records, manager):
    """Collect salaries by walking up from every employee."""
    boss = {e: m for e, m, _ in records}
    found = []
    for employee, _, salary in records:
        above = boss[employee]
        while above is not None and above != manager:
            above = boss[above]
        if above == manager:
            found.append(salary)
    return found


def brute_direct(records, manager):
    return [s for _, m, s in records if m == manager]


def brute_top(records, group_of):
    scored = []
    for employee, _, _ in records:
        group = group_of(records, employee)
        if group:
            scored.append((-Fraction(sum(group), len(group)), employee))
    return min(scored)[1] if scored else None


def random_company(rng, size, top_salary):
    names = [f"e{i}" for i in range(size)]
    rng.shuffle(names)
    rows = []
    for i, name in enumerate(names):
        boss = None if i == 0 or rng.random() < 0.1 else names[rng.randrange(i)]
        rows.append((name, boss, rng.randint(0, top_salary)))
    rng.shuffle(rows)
    return rows


class ExampleTests(unittest.TestCase):
    def test_direct_top(self):
        self.assertEqual(top_average_manager(COMPANY), "ana")

    def test_org_average(self):
        self.assertAlmostEqual(average_org_salary(COMPANY, "ana"), 1090 / 6)
        self.assertEqual(average_org_salary(COMPANY, "bo"), 120)
        self.assertEqual(average_org_salary(COMPANY, "cy"), 205)
        self.assertIsNone(average_org_salary(COMPANY, "gus"))

    def test_direct_average(self):
        self.assertEqual(average_direct_salary(COMPANY, "ana"), 220)
        self.assertEqual(average_direct_salary(COMPANY, "cy"), 210)
        self.assertIsNone(average_direct_salary(COMPANY, "gus"))
        self.assertEqual(average_direct_salary(iter(COMPANY), "bo"), 120)

    def test_include_manager(self):
        self.assertAlmostEqual(
            average_org_salary(COMPANY, "ana", include_manager=True), 1490 / 7
        )
        self.assertEqual(average_org_salary(COMPANY, "gus", include_manager=True), 200)

    def test_all_managers(self):
        self.assertEqual(
            all_org_averages(COMPANY),
            {"ana": 1090 / 6, "bo": 120.0, "cy": 205.0, "flo": 200.0},
        )

    def test_whole_org_winner_differs(self):
        self.assertEqual(top_org_average_manager(COMPANY), "cy")

    def test_tie_takes_first_id(self):
        for rows in (TIE, TIE[::-1]):
            self.assertEqual(top_average_manager(rows), "amy")
            self.assertEqual(top_org_average_manager(rows), "amy")

    def test_one_person(self):
        self.assertIsNone(top_average_manager([("solo", None, 70)]))


class EdgeTests(unittest.TestCase):
    def test_empty_list(self):
        self.assertIsNone(top_average_manager([]))
        self.assertIsNone(top_org_average_manager([]))
        self.assertEqual(all_org_averages([]), {})
        with self.assertRaises(ValueError):
            average_org_salary([], "ana")
        with self.assertRaises(ValueError):
            average_direct_salary([], "ana")

    def test_zero_salaries_count(self):
        rows = [("a", None, 9), ("b", "a", 0), ("c", "a", 10), ("d", "b", 0)]
        self.assertEqual(top_average_manager(rows), "a")
        self.assertEqual(average_org_salary(rows, "b"), 0)
        self.assertEqual(average_direct_salary(rows, "b"), 0)
        self.assertEqual(average_direct_salary(rows, "a"), 5)
        self.assertAlmostEqual(average_org_salary(rows, "a"), 10 / 3)

    def test_all_zero_still_has_a_winner(self):
        rows = [("b", None, 0), ("a", "b", 0), ("c", "a", 0)]
        self.assertEqual(top_average_manager(rows), "a")

    def test_average_beats_total(self):
        rows = [("r", None, 1), ("m", "r", 1), ("k", "r", 1), ("x", "k", 50)]
        rows += [(f"m{i}", "m", 40) for i in range(5)]
        self.assertEqual(top_average_manager(rows), "k")

    def test_close_averages_are_compared_exactly(self):
        # The two averages round to the same float.
        big = 2**53
        rows = [("r", None, 0), ("a", "r", 0), ("b", "r", 0)]
        rows += [("x", "a", big), ("y", "b", big + 1)]
        self.assertEqual(top_average_manager(rows), "b")
        self.assertEqual(top_org_average_manager(rows), "b")

    def test_several_people_at_the_top(self):
        rows = [("a", None, 5), ("b", None, 6), ("c", "a", 7), ("d", "b", 8)]
        self.assertEqual(all_org_averages(rows), {"a": 7.0, "b": 8.0})
        self.assertEqual(average_org_salary(rows, "a"), 7)

    def test_managers_at_the_top_can_tie(self):
        rows = [("b", None, 0), ("a", None, 0), ("p", "b", 5), ("q", "a", 4), ("r", "a", 6)]
        self.assertEqual(top_average_manager(rows), "a")
        self.assertEqual(top_org_average_manager(rows), "a")

    def test_large_salaries_do_not_lose_precision(self):
        top = 10**18
        rows = [("r", None, 0), ("a", "r", 0), ("b", "r", 0)]
        rows += [(f"a{i}", "a", top - 1) for i in range(3)]
        rows += [("b0", "b", top), ("b1", "b", top - 1), ("b2", "b", top - 1)]
        self.assertEqual(top_average_manager(rows), "b")

    def test_input_can_be_an_iterator(self):
        self.assertEqual(top_average_manager(iter(COMPANY)), "ana")

    def test_long_chain(self):
        n = 50_000
        rows = [(f"p{i}", f"p{i - 1}" if i else None, i) for i in range(n)][::-1]
        self.assertEqual(average_org_salary(rows, "p0"), n / 2)
        self.assertEqual(all_org_averages(rows)["p0"], n / 2)
        self.assertEqual(top_average_manager(rows), f"p{n - 2}")
        self.assertEqual(SalaryTracker(rows).average("p0"), n / 2)


class ValidationTests(unittest.TestCase):
    BAD = {
        "repeated employee": [("a", None, 1), ("a", None, 2)],
        "manager without record": [("a", "ghost", 1)],
        "self manager": [("a", "a", 1)],
        "cycle beside a tree": [("r", None, 1), ("a", "b", 1), ("b", "a", 1)],
        "negative salary": [("a", None, -1)],
        "float salary": [("a", None, 1.5)],
        "bool salary": [("a", None, True)],
        "empty employee": [("", None, 1)],
        "empty manager": [("a", "", 1)],
        "employee not a string": [(7, None, 1)],
        "short row": [("a", None)],
        "long row": [("a", None, 1, 2)],
        "row is not a sequence": [("a", None, 1), 5],
        "row is None": [None],
        "three-person cycle beside a tree": [("a", None, 1), ("x", "y", 1), ("y", "z", 1), ("z", "x", 1)],
    }

    def test_bad_records(self):
        calls = {
            "top": top_average_manager,
            "one": lambda rows: average_org_salary(rows, "a"),
            "direct": lambda rows: average_direct_salary(rows, "a"),
            "all": all_org_averages,
            "top org": top_org_average_manager,
            "tracker": SalaryTracker,
        }
        for label, rows in self.BAD.items():
            for name, call in calls.items():
                with self.subTest(label=label, call=name):
                    with self.assertRaises(ValueError):
                        call(rows)

    def test_unknown_person(self):
        with self.assertRaises(ValueError):
            average_org_salary(COMPANY, "Ana")  # IDs are case-sensitive.
        for unknown in ("Ana", "nobody", "", None):
            with self.assertRaises(ValueError):
                average_direct_salary(COMPANY, unknown)
        tracker = SalaryTracker(COMPANY)
        with self.assertRaises(ValueError):
            tracker.average("nobody")
        with self.assertRaises(ValueError):
            tracker.set_salary("nobody", 1)

    def test_rejected_update_changes_nothing(self):
        tracker = SalaryTracker(COMPANY)
        for bad in (-1, 2.0, False):
            with self.assertRaises(ValueError):
                tracker.set_salary("gus", bad)
        self.assertEqual(tracker.average("flo"), 200)


class TrackerTests(unittest.TestCase):
    def test_updates(self):
        tracker = SalaryTracker(COMPANY)
        self.assertEqual(tracker.average("cy"), 205)
        tracker.set_salary("gus", 0)
        self.assertEqual(tracker.average("cy"), 105)
        tracker.set_salary("cy", 9999)  # The manager's own salary is left out.
        self.assertEqual(tracker.average("cy"), 105)
        self.assertEqual(tracker.average("bo"), 120)
        self.assertIsNone(tracker.average("gus"))


class SqlTests(unittest.TestCase):
    """Run the queries of follow-up 9 on SQLite."""

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE staff (employee TEXT, manager TEXT, salary INTEGER)")
        self.db.executemany("INSERT INTO staff VALUES (?, ?, ?)", COMPANY)

    def one(self, query):
        return self.db.execute(query).fetchone()[0]

    def test_part_one(self):
        self.assertEqual(
            self.one(
                "SELECT manager FROM staff WHERE manager IS NOT NULL "
                "GROUP BY manager ORDER BY AVG(salary) DESC, manager LIMIT 1"
            ),
            top_average_manager(COMPANY),
        )

    def test_part_two(self):
        whole = self.one(
            "WITH RECURSIVE below(employee, salary) AS ("
            "SELECT employee, salary FROM staff WHERE manager = 'ana' UNION "
            "SELECT s.employee, s.salary FROM staff AS s "
            "JOIN below AS b ON s.manager = b.employee) "
            "SELECT AVG(salary) FROM below"
        )
        self.assertAlmostEqual(whole, average_org_salary(COMPANY, "ana"))
        direct = self.one("SELECT AVG(salary) FROM staff WHERE manager = 'ana'")
        self.assertAlmostEqual(direct, average_direct_salary(COMPANY, "ana"))


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(97)
        for _ in range(400):
            # Small salaries make exact ties common.
            rows = random_company(rng, rng.randint(1, 14), rng.choice([2, 100]))
            self.assertEqual(top_average_manager(rows), brute_top(rows, brute_direct))
            self.assertEqual(top_org_average_manager(rows), brute_top(rows, brute_below))
            expected_all = {}
            for name, _, salary in rows:
                group = brute_below(rows, name)
                expected = sum(group) / len(group) if group else None
                if group:
                    expected_all[name] = expected
                self.assertEqual(average_org_salary(rows, name), expected)
                team = brute_direct(rows, name)
                self.assertEqual(
                    average_direct_salary(rows, name),
                    sum(team) / len(team) if team else None,
                )
                self.assertEqual(
                    average_org_salary(rows, name, include_manager=True),
                    (sum(group) + salary) / (len(group) + 1),
                )
            self.assertEqual(all_org_averages(rows), expected_all)

    def test_tracker_against_brute_force(self):
        rng = random.Random(970)
        for _ in range(60):
            rows = random_company(rng, rng.randint(1, 20), 100)
            tracker = SalaryTracker(rows)
            for _ in range(30):
                i = rng.randrange(len(rows))
                name, boss, _ = rows[i]
                rows[i] = (name, boss, rng.randint(0, 100))
                tracker.set_salary(name, rows[i][2])
                asked = rng.choice(rows)[0]
                group = brute_below(rows, asked)
                self.assertEqual(
                    tracker.average(asked), sum(group) / len(group) if group else None
                )


class ReviewTests(unittest.TestCase):
    def test_tie_uses_plain_string_order(self):
        # Uppercase sorts before lowercase, and digits compare as text.
        for first, second in (("Zed", "amy"), ("m10", "m9"), ("z", "\u00e9")):
            rows = [("r", None, 0), (second, "r", 1), (first, "r", 1)]
            rows += [("x", second, 7), ("y", first, 7)]
            self.assertEqual(top_average_manager(rows), first)
            self.assertEqual(top_org_average_manager(rows), first)

    def test_tracker_every_position_and_the_last_slot(self):
        for size in (1, 2, 3, 4, 7, 8, 9):
            rows = [("boss", None, 0)] + [(f"w{i}", "boss", 1) for i in range(size)]
            tracker = SalaryTracker(rows)
            self.assertEqual(tracker.average("boss"), 1)
            for i in range(size):
                tracker.set_salary(f"w{i}", 1 + size * 10**18)
                self.assertEqual(tracker.average("boss"), (size + size * 10**18) / size)
                tracker.set_salary(f"w{i}", 1)


if __name__ == "__main__":
    unittest.main()

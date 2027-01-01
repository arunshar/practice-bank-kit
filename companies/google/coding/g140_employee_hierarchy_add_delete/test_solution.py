import random
import unittest

from solution import EmployeeHierarchy, SeniorityHierarchy, find_reporting_cycle


class Records:
    """Reference model: a plain list of [id, manager, level], in joining order."""

    def __init__(self, mode):
        self.mode = mode  # "base", "direct" or "subtree"
        self.rows = []

    def manager(self, person):
        return next(m for i, m, _ in self.rows if i == person)

    def chain(self, person):
        """Return the person and everyone above them."""
        out = [person]
        while self.manager(out[-1]) is not None:
            out.append(self.manager(out[-1]))
        return out

    def below(self, person):
        return [row for row in self.rows if row[0] != person and person in self.chain(row[0])]

    def add(self, person, manager, level):
        self.rows.append([person, manager, level])

    def move(self, person, manager):
        """Return False when the move is not legal."""
        if person in self.chain(manager):
            return False
        next(row for row in self.rows if row[0] == person)[1] = manager
        return True

    def delete(self, person):
        boss = self.manager(person)
        direct = [row for row in self.rows if row[1] == person]
        heir = None
        if self.mode == "base":
            if boss is None and direct:
                heir = direct[0]
        else:
            group = direct if self.mode == "direct" else self.below(person)
            for row in group:  # Joining order, so a tie keeps the earlier joiner.
                if heir is None or row[2] > heir[2]:
                    heir = row
        for row in direct:
            row[1] = boss if heir is None else heir[0]
        if heir is not None:
            heir[1] = boss
        self.rows = [row for row in self.rows if row[0] != person]


def snapshot(chart, ids):
    return {i: (chart.getManager(i), chart.getDirectReports(i)) for i in ids if i in chart}


def make(chart, rows):
    for row in rows:
        chart.addEmployee(*row)
    return chart


def example_1():
    return make(EmployeeHierarchy(), [(1, None), (2, 1), (3, 1), (4, 2), (5, 2)])


def example_3(group):
    rows = [(1, None, 9), (2, 1, 5), (3, 1, 7), (4, 1, 7), (5, 2, 8)]
    return make(SeniorityHierarchy(group), rows)


class BaseTests(unittest.TestCase):
    def test_example_1(self):
        chart = example_1()
        self.assertEqual(chart.getDirectReports(1), [2, 3])
        self.assertEqual(chart.getDirectReports(2), [4, 5])
        chart.deleteEmployee(2)
        self.assertEqual(chart.getDirectReports(1), [3, 4, 5])
        self.assertEqual(chart.getCeo(), 1)
        chart.deleteEmployee(1)
        self.assertEqual(chart.getCeo(), 3)
        self.assertIsNone(chart.getManager(3))
        self.assertEqual(chart.getDirectReports(3), [4, 5])
        self.assertEqual([chart.getManager(i) for i in (4, 5)], [3, 3])

    def test_example_2_loops(self):
        chart = example_1()
        before = snapshot(chart, range(1, 6))
        for person, manager in ((2, 4), (2, 2), (1, 5), (1, 1)):
            with self.subTest(person=person, manager=manager), self.assertRaises(ValueError):
                chart.moveEmployee(person, manager)
            self.assertEqual(snapshot(chart, range(1, 6)), before)
        chart.moveEmployee(4, 3)
        self.assertEqual(chart.getManager(4), 3)
        self.assertEqual(chart.getDirectReports(2), [5])

    def test_move_up_to_a_higher_manager_and_to_the_same_one(self):
        chart = example_1()
        chart.moveEmployee(4, 1)
        self.assertEqual(chart.getDirectReports(1), [2, 3, 4])
        chart.moveEmployee(4, 1)
        self.assertEqual(chart.getDirectReports(1), [2, 3, 4])

    def test_move_takes_the_whole_team(self):
        chart = example_1()
        chart.moveEmployee(2, 3)
        self.assertEqual(chart.getManager(2), 3)
        self.assertEqual(chart.getDirectReports(2), [4, 5])

    def test_delete_a_leaf(self):
        chart = example_1()
        chart.deleteEmployee(4)
        self.assertNotIn(4, chart)
        self.assertEqual(len(chart), 4)
        self.assertEqual(chart.getDirectReports(2), [5])

    def test_last_person_then_a_new_ceo(self):
        for chart in (EmployeeHierarchy(), EmployeeHierarchy("reject"), SeniorityHierarchy()):
            chart.addEmployee(7, None)
            chart.deleteEmployee(7)
            self.assertIsNone(chart.getCeo())
            self.assertEqual(len(chart), 0)
            chart.addEmployee(8, None)
            self.assertEqual(chart.getCeo(), 8)

    def test_rejoining_makes_a_new_joiner(self):
        chart = example_1()
        chart.deleteEmployee(2)
        chart.addEmployee(2, 1)
        self.assertEqual(chart.getDirectReports(1), [3, 4, 5, 2])

    def test_reject_policy(self):
        chart = make(EmployeeHierarchy(ceo_policy="reject"), [(1, None), (2, 1)])
        with self.assertRaises(ValueError):
            chart.deleteEmployee(1)
        self.assertEqual((chart.getCeo(), chart.getDirectReports(1)), (1, [2]))
        chart.deleteEmployee(2)
        chart.deleteEmployee(1)
        self.assertEqual(len(chart), 0)

    def test_errors_change_nothing(self):
        chart = example_1()
        before = snapshot(chart, range(1, 6))
        calls = (
            lambda: chart.addEmployee(2, 3),  # The id is taken.
            lambda: chart.addEmployee(6, 99),  # The manager is unknown.
            lambda: chart.addEmployee(6, 6),
            lambda: chart.addEmployee(6, None),  # This would be a second CEO.
            lambda: chart.addEmployee(None, 1),
            lambda: chart.deleteEmployee(99),
            lambda: chart.moveEmployee(99, 1),
            lambda: chart.moveEmployee(2, 99),
            lambda: chart.moveEmployee(2, None),
            lambda: chart.getManager(99),
            lambda: chart.getDirectReports(99),
        )
        for number, call in enumerate(calls):
            with self.subTest(number=number), self.assertRaises(ValueError):
                call()
        self.assertEqual(snapshot(chart, range(1, 6)), before)
        self.assertEqual(len(chart), 5)

    def test_bad_options(self):
        with self.assertRaises(ValueError):
            EmployeeHierarchy("ignore")
        with self.assertRaises(ValueError):
            SeniorityHierarchy("team")


class SeniorityTests(unittest.TestCase):
    def test_example_3_direct(self):
        chart = example_3("direct")
        chart.deleteEmployee(1)
        self.assertEqual(chart.getCeo(), 3)
        self.assertEqual(chart.getDirectReports(3), [2, 4])
        self.assertEqual(chart.getManager(5), 2)

    def test_example_3_subtree(self):
        chart = example_3("subtree")
        chart.deleteEmployee(1)
        self.assertEqual(chart.getCeo(), 5)
        self.assertEqual(chart.getDirectReports(5), [2, 3, 4])
        self.assertEqual(chart.getDirectReports(2), [])

    def test_replacement_keeps_their_own_team(self):
        rows = [(1, None, 9), (2, 1, 5), (3, 2, 4), (4, 2, 3), (5, 3, 1)]
        chart = make(SeniorityHierarchy(), rows)
        chart.deleteEmployee(2)
        self.assertEqual(chart.getManager(3), 1)
        self.assertEqual(chart.getDirectReports(1), [3])
        self.assertEqual(chart.getDirectReports(3), [4, 5])

    def test_tie_uses_joining_order_after_a_move(self):
        rows = [(1, None, 9), (2, 1, 5), (3, 1, 5), (4, 1, 1)]
        chart = make(SeniorityHierarchy(), rows)
        chart.moveEmployee(2, 4)
        chart.moveEmployee(2, 1)  # 2 is now the newest report, but joined before 3.
        chart.deleteEmployee(1)
        self.assertEqual(chart.getCeo(), 2)

    def test_levels(self):
        chart = make(SeniorityHierarchy(), [(1, None, 4), (2, 1)])
        self.assertEqual([chart.getLevel(1), chart.getLevel(2)], [4, 0])
        with self.assertRaises(ValueError):
            chart.getLevel(3)


class AdversarialTests(unittest.TestCase):
    def test_first_joiner_is_not_the_first_report(self):
        # Person 3 reaches the CEO's team after 4 does, but joined the company earlier.
        chart = make(EmployeeHierarchy(), [(1, None), (2, 1), (3, 2), (4, 1), (5, 4)])
        chart.deleteEmployee(2)
        self.assertEqual(chart.getDirectReports(1), [3, 4])
        chart.deleteEmployee(1)
        self.assertEqual(chart.getCeo(), 3)
        self.assertEqual(chart.getDirectReports(3), [4])
        self.assertEqual(chart.getDirectReports(4), [5])

    def test_replacement_from_deep_below_brings_their_team(self):
        rows = [(0, None, 9), (1, 0, 1), (2, 1, 1), (3, 2, 7), (4, 3, 2), (5, 1, 7), (6, 2, 0)]
        chart = make(SeniorityHierarchy("subtree"), rows)
        chart.deleteEmployee(1)  # 3 and 5 tie on level, and 3 joined first.
        self.assertEqual(chart.getDirectReports(0), [3])
        self.assertEqual(chart.getDirectReports(3), [2, 4, 5])
        self.assertEqual(chart.getDirectReports(2), [6])
        chart.deleteEmployee(3)
        self.assertEqual(chart.getDirectReports(0), [5])
        self.assertEqual(chart.getDirectReports(5), [2, 4])
        with self.assertRaises(ValueError):
            chart.moveEmployee(0, 6)


class CycleTests(unittest.TestCase):
    def test_small_maps(self):
        self.assertEqual(find_reporting_cycle({}), [])
        self.assertEqual(find_reporting_cycle({1: None, 2: 1, 3: 2}), [])
        self.assertEqual(find_reporting_cycle({2: 1}), [])  # 1 is not a key.
        self.assertEqual(find_reporting_cycle({1: 1}), [1])
        self.assertEqual(sorted(find_reporting_cycle({1: 2, 2: 3, 3: 1})), [1, 2, 3])
        # Person 9 leads into the loop and is not part of it.
        self.assertEqual(sorted(find_reporting_cycle({9: 1, 1: 2, 2: 1})), [1, 2])

    def test_random_maps(self):
        rng = random.Random(140)
        found = 0
        for _ in range(600):
            n = rng.randint(1, 8)
            chart = {i: rng.choice([None, *range(n)]) for i in range(n)}
            loops = set()
            for start in chart:
                person = start
                for _ in range(n):
                    person = None if person is None else chart[person]
                    if person == start:
                        loops.add(start)
            cycle = find_reporting_cycle(chart)
            self.assertEqual(bool(cycle), bool(loops))
            found += bool(cycle)
            self.assertLessEqual(set(cycle), loops)
            self.assertEqual(len(set(cycle)), len(cycle))
            for person, manager in zip(cycle, cycle[1:] + cycle[:1]):
                self.assertEqual(chart[person], manager)
        self.assertGreater(found, 100)


class RandomAndLargeTests(unittest.TestCase):
    def check_against_records(self, mode, seed):
        rng = random.Random(seed)
        for _ in range(60):
            chart = EmployeeHierarchy() if mode == "base" else SeniorityHierarchy(mode)
            model, fresh = Records(mode), 0
            for _ in range(45):
                ids = [row[0] for row in model.rows]
                action = rng.random()
                if not ids or action < 0.5:
                    manager, level = (rng.choice(ids) if ids else None), rng.randint(0, 3)
                    if mode == "base":
                        chart.addEmployee(fresh, manager)
                    else:
                        chart.addEmployee(fresh, manager, level)
                    model.add(fresh, manager, level)
                    fresh += 1
                elif action < 0.7:
                    person, manager = rng.choice(ids), rng.choice(ids)
                    if model.move(person, manager):
                        chart.moveEmployee(person, manager)
                    else:
                        with self.assertRaises(ValueError):
                            chart.moveEmployee(person, manager)
                else:
                    person = rng.choice(ids)
                    model.delete(person)
                    chart.deleteEmployee(person)
                expected = {
                    i: (m, [j for j, boss, _ in model.rows if boss == i]) for i, m, _ in model.rows
                }
                self.assertEqual(snapshot(chart, range(fresh)), expected)
                self.assertEqual(len(chart), len(model.rows))
                ceo = [i for i, m, _ in model.rows if m is None]
                self.assertEqual([chart.getCeo()], ceo or [None])

    def test_base(self):
        self.check_against_records("base", 1)

    def test_direct_group(self):
        self.check_against_records("direct", 2)

    def test_subtree_group(self):
        self.check_against_records("subtree", 3)

    def test_long_chain(self):
        n = 50_000
        chart = SeniorityHierarchy("subtree")
        chart.addEmployee(0, None, n)
        for i in range(1, n):
            chart.addEmployee(i, i - 1, i)
        with self.assertRaises(ValueError):
            chart.moveEmployee(0, n - 1)
        chart.deleteEmployee(0)
        self.assertEqual(chart.getCeo(), n - 1)
        self.assertEqual(chart.getDirectReports(n - 1), [1])
        cycle = find_reporting_cycle({i: (i + 1) % n for i in range(n)})
        # The list may start at any person on the loop.
        self.assertEqual(cycle, [(cycle[0] + i) % n for i in range(n)])
        # A climb to the top from every person would be far too slow here.
        self.assertEqual(find_reporting_cycle({i: i - 1 if i else None for i in range(n)}), [])


if __name__ == "__main__":
    unittest.main()

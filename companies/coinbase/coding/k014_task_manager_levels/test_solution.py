import random
import unittest

from solution import FrequentListingTaskManager, Task, TaskManager, run_commands


class BruteForce:
    """Flat lists and full scans that follow the written rules word for word."""

    def __init__(self, require_started=False):
        self.require_started = require_started
        self.tasks = {}
        self.quotas = {}
        self.records = []  # [user, task, start, ttl, completed], in call order

    def create_task(self, task_id, name, priority):
        if task_id in self.tasks:
            return False
        self.tasks[task_id] = (name, priority)
        return True

    def get_task(self, task_id):
        return self.tasks.get(task_id)

    def update_task(self, task_id, name, priority):
        if task_id not in self.tasks:
            return False
        self.tasks[task_id] = (name, priority)
        return True

    def list_top_n_tasks_by_priority(self, n):
        ids = sorted(self.tasks, key=lambda i: (-self.tasks[i][1], i))
        return ids[: max(n, 0)]

    def list_top_n_tasks_by_priority_with_substring(self, n, substring):
        ids = [i for i in self.tasks if substring in self.tasks[i][0]]
        return sorted(ids, key=lambda i: (-self.tasks[i][1], i))[: max(n, 0)]

    def add_user(self, user, quota):
        if user in self.quotas:
            return False
        self.quotas[user] = quota
        return True

    def _select(self, user, time, expired):
        found = []
        for record in self.records:
            owner, _, start, ttl, completed = record
            if owner != user or completed:
                continue
            if expired:
                keep = time >= start + ttl
            else:
                keep = time < start + ttl and (start <= time or not self.require_started)
            if keep:
                found.append(record)
        return sorted(found, key=lambda r: r[2])  # stable, so call order breaks ties

    def assign_task(self, user, task_id, start, ttl):
        if user not in self.quotas or task_id not in self.tasks:
            return False
        if len(self._select(user, start, False)) + 1 > self.quotas[user]:
            return False
        self.records.append([user, task_id, start, ttl, False])
        return True

    def list_active_tasks(self, user, time):
        return [r[1] for r in self._select(user, time, False)]

    def list_expired_tasks(self, user, time):
        return [r[1] for r in self._select(user, time, True)]

    def complete_task(self, user, task_id, time):
        for record in self._select(user, time, False):
            if record[1] == task_id:
                record[4] = True
                return True
        return False


def random_call(rng, clock):
    """Return a method name and arguments. Times lie near clock, or anywhere if it is None."""
    time = rng.randint(0, 30) if clock is None else clock
    task = rng.randint(-1, 6)
    user = rng.choice(["u", "v", 1, "1"])
    name = "".join(rng.choice("abA ") for _ in range(rng.randint(0, 4)))
    return rng.choice(
        [
            ("create_task", (task, name, rng.randint(-1, 2))),
            ("update_task", (task, name, rng.randint(-1, 2))),
            ("get_task", (task,)),
            ("list_top_n_tasks_by_priority", (rng.randint(-2, 9),)),
            ("list_top_n_tasks_by_priority_with_substring", (rng.randint(-2, 9), name[:2])),
            ("add_user", (user, rng.randint(0, 4))),
            ("assign_task", (user, task, time, rng.randint(1, 12))),
            ("assign_task", (user, task, time, rng.randint(1, 12))),
            ("assign_task", (user, task, time, rng.randint(1, 12))),
            ("complete_task", (user, task, time)),
            ("list_active_tasks", (user, time)),
            ("list_expired_tasks", (user, time)),
        ]
    )


def manager_with(tasks=(1, 2, 3), quota=10, **options):
    """A manager with some equal tasks and the user "ann"."""
    manager = TaskManager(**options)
    for task_id in tasks:
        manager.create_task(task_id, f"task {task_id}", 0)
    manager.add_user("ann", quota)
    return manager


class ExampleTests(unittest.TestCase):
    """The six examples of question.md."""

    def test_example_1_priority_and_substring(self):
        for make in (TaskManager, FrequentListingTaskManager):
            m = make()
            self.assertTrue(m.create_task(1, "pay rent", 5))
            self.assertTrue(m.create_task(2, "pay tax", 9))
            self.assertTrue(m.create_task(10, "call bank", 9))
            self.assertTrue(m.create_task(3, "repay loan", 5))
            self.assertEqual(m.list_top_n_tasks_by_priority(3), [2, 10, 1])
            self.assertEqual(m.list_top_n_tasks_by_priority_with_substring(5, "pay"), [2, 1, 3])
            self.assertTrue(m.update_task(3, "repay loan", 10))
            self.assertEqual(m.list_top_n_tasks_by_priority_with_substring(2, "pay"), [3, 2])

    def test_example_2_quota_at_start_time(self):
        m = manager_with(quota=1)
        self.assertTrue(m.assign_task("ann", 1, 0, 10))
        self.assertFalse(m.assign_task("ann", 2, 9, 5))
        self.assertTrue(m.assign_task("ann", 2, 10, 5))
        self.assertEqual(m.list_active_tasks("ann", 10), [2])

    def test_example_3_duplicates_earliest_start(self):
        m = manager_with()
        self.assertTrue(m.assign_task("ann", 1, 0, 100))
        self.assertTrue(m.assign_task("ann", 2, 1, 100))
        self.assertTrue(m.assign_task("ann", 1, 2, 10))
        self.assertEqual(m.list_active_tasks("ann", 3), [1, 2, 1])
        self.assertTrue(m.complete_task("ann", 1, 3))
        self.assertEqual(m.list_active_tasks("ann", 3), [2, 1])
        self.assertEqual(m.list_expired_tasks("ann", 12), [1])

    def test_example_4_expired_cannot_be_completed(self):
        m = manager_with()
        self.assertTrue(m.assign_task("ann", 1, 5, 10))
        self.assertFalse(m.complete_task("ann", 1, 15))
        self.assertEqual(m.list_expired_tasks("ann", 15), [1])
        self.assertTrue(m.complete_task("ann", 1, 14))
        self.assertEqual(m.list_expired_tasks("ann", 15), [])

    def test_example_5_active_and_expired_together(self):
        m = manager_with()
        self.assertTrue(m.assign_task("ann", 1, 0, 5))
        self.assertTrue(m.assign_task("ann", 2, 1, 20))
        self.assertTrue(m.assign_task("ann", 3, 2, 3))
        self.assertEqual(m.list_active_tasks("ann", 5), [2])
        self.assertEqual(m.list_expired_tasks("ann", 5), [1, 3])

    def test_example_6_commands(self):
        lines = [
            'createTask 1 "pay rent" 5',
            "createTask 1 again 7",
            "getTask 1",
            "getTask 2",
            "addUser ann 1",
            "assignTask ann 1 0 10",
            "assignTask ann 1 9 10",
            "listActiveTasks ann 9",
            "completeTask ann 1 10",
            "listExpiredTasks ann 10",
        ]
        expected = [
            "true", "false", '{"name":"pay rent","priority":5}', "null", "true",
            "true", "false", "[1]", "false", "[1]",
        ]
        self.assertEqual(run_commands(lines), expected)


class TaskTests(unittest.TestCase):
    def test_get_update_and_duplicates(self):
        m = TaskManager()
        self.assertIsNone(m.get_task(1))
        self.assertFalse(m.update_task(1, "a", 1))
        self.assertIsNone(m.get_task(1))
        self.assertTrue(m.create_task(1, "a", 1))
        self.assertFalse(m.create_task(1, "b", 2))
        self.assertEqual(m.get_task(1), Task("a", 1))
        self.assertTrue(m.update_task(1, "b", -2))
        self.assertEqual(m.get_task(1), Task("b", -2))

    def test_listing_edges(self):
        for make in (TaskManager, FrequentListingTaskManager):
            m = make()
            self.assertEqual(m.list_top_n_tasks_by_priority(3), [])
            for task_id, name, priority in ((-4, "", 0), (0, "Ab", 0), (7, "ab", 1)):
                m.create_task(task_id, name, priority)
            self.assertEqual(m.list_top_n_tasks_by_priority(0), [])
            self.assertEqual(m.list_top_n_tasks_by_priority(-1), [])
            self.assertEqual(m.list_top_n_tasks_by_priority_with_substring(-1, "b"), [])
            self.assertEqual(m.list_top_n_tasks_by_priority(99), [7, -4, 0])
            self.assertEqual(m.list_top_n_tasks_by_priority_with_substring(9, "a"), [7])
            self.assertEqual(m.list_top_n_tasks_by_priority_with_substring(9, ""), [7, -4, 0])
            self.assertEqual(m.list_top_n_tasks_by_priority_with_substring(9, "abc"), [])
            self.assertEqual(m.list_top_n_tasks_by_priority_with_substring(1, "b"), [7])

    def test_update_does_not_touch_assignments(self):
        m = manager_with()
        m.assign_task("ann", 1, 0, 5)
        m.update_task(1, "new", 9)
        self.assertEqual(m.list_active_tasks("ann", 4), [1])


class AssignmentTests(unittest.TestCase):
    def test_unknown_user_or_task(self):
        m = manager_with()
        self.assertFalse(m.assign_task("bob", 1, 0, 5))
        self.assertFalse(m.assign_task("ann", 9, 0, 5))
        self.assertFalse(m.complete_task("bob", 1, 0))
        self.assertFalse(m.complete_task("ann", 9, 0))
        self.assertEqual(m.list_active_tasks("bob", 0), [])
        self.assertEqual(m.list_expired_tasks("bob", 0), [])
        self.assertEqual(m.list_expired_tasks("ann", 99), [])

    def test_users_are_separate(self):
        m = manager_with(quota=1)
        self.assertFalse(m.add_user("ann", 5))
        self.assertTrue(m.add_user(1, 1))
        self.assertTrue(m.add_user("1", 1))
        self.assertTrue(m.assign_task("ann", 1, 0, 5))
        self.assertTrue(m.assign_task(1, 1, 0, 5))
        self.assertFalse(m.assign_task("ann", 2, 0, 5))  # the quota is still 1
        self.assertEqual(m.list_active_tasks("1", 0), [])
        self.assertFalse(m.complete_task("1", 1, 0))
        self.assertEqual(m.list_active_tasks(1, 0), [1])

    def test_quota_zero(self):
        self.assertFalse(manager_with(quota=0).assign_task("ann", 1, 0, 5))

    def test_completion_frees_a_slot_and_failure_records_nothing(self):
        m = manager_with(quota=1)
        self.assertTrue(m.assign_task("ann", 1, 0, 10))
        self.assertFalse(m.assign_task("ann", 2, 1, 10))
        self.assertEqual(m.list_active_tasks("ann", 1), [1])
        self.assertTrue(m.complete_task("ann", 1, 1))
        self.assertFalse(m.complete_task("ann", 1, 1))
        self.assertTrue(m.assign_task("ann", 2, 1, 10))
        self.assertEqual(m.list_expired_tasks("ann", 50), [2])

    def test_boundary_and_shortest_ttl(self):
        m = manager_with()
        m.assign_task("ann", 1, 5, 1)
        self.assertEqual(m.list_active_tasks("ann", 5), [1])
        self.assertEqual(m.list_expired_tasks("ann", 5), [])
        self.assertEqual(m.list_active_tasks("ann", 6), [])
        self.assertEqual(m.list_expired_tasks("ann", 6), [1])

    def test_equal_starts_complete_the_first_call(self):
        m = manager_with()
        m.assign_task("ann", 1, 0, 50)
        m.assign_task("ann", 1, 0, 10)
        self.assertTrue(m.complete_task("ann", 1, 1))
        self.assertEqual(m.list_expired_tasks("ann", 10), [1])

    def test_listing_order_is_start_then_call(self):
        m = manager_with()
        m.assign_task("ann", 3, 4, 2)
        m.assign_task("ann", 2, 1, 9)
        m.assign_task("ann", 1, 4, 1)
        self.assertEqual(m.list_active_tasks("ann", 4), [2, 3, 1])
        self.assertEqual(m.list_expired_tasks("ann", 10), [2, 3, 1])

    def test_expired_first_copy_leaves_the_second(self):
        m = manager_with()
        m.assign_task("ann", 1, 0, 5)
        m.assign_task("ann", 1, 3, 10)
        self.assertTrue(m.complete_task("ann", 1, 5))
        self.assertEqual(m.list_active_tasks("ann", 5), [])
        self.assertEqual(m.list_expired_tasks("ann", 5), [1])

    def test_future_start(self):
        m = manager_with(quota=1)
        self.assertTrue(m.assign_task("ann", 1, 100, 10))
        self.assertEqual(m.list_active_tasks("ann", 5), [1])
        self.assertFalse(m.assign_task("ann", 2, 5, 10))
        self.assertTrue(m.complete_task("ann", 1, 5))

        m = manager_with(quota=1, require_started=True)
        self.assertTrue(m.assign_task("ann", 1, 100, 10))
        self.assertEqual(m.list_active_tasks("ann", 99), [])
        self.assertEqual(m.list_active_tasks("ann", 100), [1])
        self.assertEqual(m.list_expired_tasks("ann", 99), [])
        self.assertFalse(m.complete_task("ann", 1, 99))
        self.assertTrue(m.assign_task("ann", 2, 5, 10))
        self.assertFalse(m.assign_task("ann", 2, 109, 10))
        self.assertTrue(m.complete_task("ann", 1, 100))

    def test_the_frequent_class_also_counts_future_starts_by_default(self):
        m = FrequentListingTaskManager()
        m.create_task(1, "a", 0)
        m.add_user("ann", 1)
        self.assertTrue(m.assign_task("ann", 1, 100, 1))
        self.assertEqual(m.list_active_tasks("ann", 0), [1])

    def test_huge_and_negative_numbers(self):
        big = 10 ** 30
        for make in (TaskManager, FrequentListingTaskManager):
            m = make()
            m.create_task(-1, "a", -big)
            m.create_task(-2, "a", -big)
            m.create_task(0, "a", big)
            self.assertEqual(m.list_top_n_tasks_by_priority(big), [0, -2, -1])
            m.add_user(-5, big)
            self.assertTrue(m.assign_task(-5, 0, -big, big))
            self.assertEqual(m.list_active_tasks(-5, -1), [0])
            self.assertEqual(m.list_expired_tasks(-5, 0), [0])

    def test_queries_may_go_back_in_time(self):
        m = manager_with()
        m.assign_task("ann", 1, 0, 5)
        self.assertEqual(m.list_expired_tasks("ann", 9), [1])
        self.assertEqual(m.list_active_tasks("ann", 4), [1])
        self.assertTrue(m.complete_task("ann", 1, 4))
        self.assertEqual(m.list_active_tasks("ann", 3), [])  # completion has no history


class BadArgumentTests(unittest.TestCase):
    def test_value_errors_change_nothing(self):
        m = manager_with(tasks=(1,))
        m.assign_task("ann", 1, 0, 5)
        calls = [
            ("create_task", ("7", "a", 1)),
            ("create_task", (True, "a", 1)),
            ("create_task", (7, None, 1)),
            ("create_task", (7, "a", 1.5)),
            ("update_task", (1, "a", "2")),
            ("update_task", (1, 3, 2)),
            ("get_task", ("1",)),
            ("get_task", (True,)),
            ("list_top_n_tasks_by_priority", ("3",)),
            ("list_top_n_tasks_by_priority_with_substring", (3, None)),
            ("add_user", (None, 1)),
            ("add_user", (True, 1)),
            ("add_user", ("bob", -1)),
            ("add_user", ("bob", True)),
            ("assign_task", ("ann", 1, 0, 0)),
            ("assign_task", ("ann", 1, 0, -3)),
            ("assign_task", ("ann", 1, 0.5, 3)),
            ("assign_task", ("ann", "1", 0, 3)),
            ("assign_task", (["ann"], 1, 0, 3)),
            ("complete_task", ("ann", 1, None)),
            ("complete_task", ("ann", "1", 0)),
            ("list_active_tasks", ("ann", "0")),
            ("list_expired_tasks", (2.0, 0)),
        ]
        for method, arguments in calls:
            with self.subTest(method=method, arguments=arguments):
                with self.assertRaises(ValueError):
                    getattr(m, method)(*arguments)
        self.assertEqual(m.get_task(1), Task("task 1", 0))
        self.assertEqual(m.list_top_n_tasks_by_priority(9), [1])
        self.assertEqual(m.list_active_tasks("ann", 0), [1])
        self.assertTrue(m.add_user("bob", 0))
        for bad in ("3", None, True):
            with self.assertRaises(ValueError):
                FrequentListingTaskManager().list_top_n_tasks_by_priority(bad)


class CommandTests(unittest.TestCase):
    def test_all_other_commands_and_blank_lines(self):
        lines = [
            "createTask 1 'a b' -5", "", "   ", 'createTask 2 "" 0', 'updateTask 1 "é b" 3',
            "getTask 1", "listTopNTasksByPriority 5",
            'listTopNTasksByPriorityWithSubstring 5 " b"', "addUser 7 1",
            "assignTask 7 2 -3 4", "completeTask 7 2 0", "listActiveTasks 7 0",
        ]
        expected = [
            "true", "true", "true", '{"name":"é b","priority":3}', "[1,2]", "[1]",
            "true", "true", "true", "[]",
        ]
        self.assertEqual(run_commands(lines), expected)
        self.assertEqual(run_commands([]), [])

    def test_shell_quoting(self):
        lines = [r"createTask 1 'a\b' 1", r"createTask 2 a\b 1", 'createTask 3 "don\'t" 1',
                 "createTask 4 #x 1", "getTask 1", "getTask 2", "getTask 3", "getTask 4"]
        names = [line.split('"')[3] for line in run_commands(lines)[4:]]
        self.assertEqual(names, ["a\\\\b", "ab", "don't", "#x"])  # JSON doubles the backslash
        with self.assertRaisesRegex(ValueError, "line 1"):
            run_commands(["createTask 1 don't 1"])
        with self.assertRaisesRegex(ValueError, "line 1"):
            run_commands(["createTask 1 a " + "9" * 5000])

    def test_given_manager_is_used(self):
        m = FrequentListingTaskManager()
        run_commands(["createTask 4 x 1"], m)
        self.assertEqual(m.get_task(4), Task("x", 1))

    def test_bad_lines(self):
        for line in (
            "dropTask 1", "getTask", "getTask 1 2", "getTask x", "getTask 1.0", "getTask +1",
            "getTask \u0661", "getTask \u00b2", "getTask 1_0", 'getTask "1', "addUser u -1",
            'getTask ""',
        ):
            with self.subTest(line=line):
                with self.assertRaisesRegex(ValueError, "line 2"):
                    run_commands(["createTask 1 a 1", line])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(14)
        for round_number in range(400):
            strict = round_number % 2 == 1
            in_order = round_number % 4 < 2
            slow = BruteForce(strict)
            managers = [TaskManager(strict), FrequentListingTaskManager(strict)]
            clock = 0
            for _ in range(120):
                clock += rng.randint(0, 2)
                method, arguments = random_call(rng, clock if in_order else None)
                expected = getattr(slow, method)(*arguments)
                for manager in managers:
                    self.assertEqual(
                        getattr(manager, method)(*arguments), expected, (method, arguments)
                    )

    def test_both_readings_agree_when_time_never_goes_back(self):
        rng = random.Random(41)
        for _ in range(150):
            loose, strict, clock = TaskManager(), TaskManager(True), 0
            for _ in range(100):
                clock += rng.randint(0, 2)
                method, arguments = random_call(rng, clock)
                self.assertEqual(
                    getattr(loose, method)(*arguments), getattr(strict, method)(*arguments)
                )


if __name__ == "__main__":
    unittest.main()

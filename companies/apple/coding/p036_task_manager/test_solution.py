import random
import unittest

from solution import CompactTaskManager, TaskBoard, TaskManager


class ScanManager:
    """Brute force: keep a plain map and scan all tasks for every answer."""

    def __init__(self, rows):
        self.tasks = {task: (user, priority) for user, task, priority in rows}

    def ranking(self, user=None):
        """All (userId, taskId, priority) rows, best first, for one user or for everyone."""
        rows = [(u, t, p) for t, (u, p) in self.tasks.items() if user is None or u == user]
        return sorted(rows, key=lambda row: (row[2], row[1]), reverse=True)

    def exec_top(self):
        rows = self.ranking()
        if not rows:
            return -1
        del self.tasks[rows[0][1]]
        return rows[0][0]

    def exec_top_for_user(self, user):
        rows = self.ranking(user)
        if not rows:
            return -1
        del self.tasks[rows[0][1]]
        return rows[0][1]


def random_rows(rng, id_limit):
    ids = rng.sample(range(id_limit), rng.randint(0, id_limit))
    return [[rng.randint(0, 3), task, rng.randint(-2, 3)] for task in ids]


def random_change(rng, id_limit, brute, manager):
    """Apply one random add, edit or rmv to both managers."""
    task = rng.randrange(id_limit)
    if task not in brute.tasks:
        user, priority = rng.randint(0, 3), rng.randint(-2, 3)
        brute.tasks[task] = (user, priority)
        manager.add(user, task, priority)
    elif rng.random() < 0.7:
        priority = rng.randint(-2, 3)
        brute.tasks[task] = (brute.tasks[task][0], priority)
        manager.edit(task, priority)
    else:
        del brute.tasks[task]
        manager.rmv(task)


class SharedBehavior:
    """Rules that all three classes must follow. Subclasses set `make`."""

    make = None

    def drain(self, manager):
        """Run every task and return the user ids in order."""
        users = []
        while (user := manager.execTop()) != -1:
            users.append(user)
        return users

    def test_source_example(self):
        m = self.make([[1, 101, 10], [2, 102, 20]])
        self.assertEqual(m.execTop(), 2)
        self.assertIsNone(m.add(3, 103, 15))
        self.assertIsNone(m.edit(101, 30))
        self.assertEqual([m.execTop() for _ in range(3)], [1, 3, -1])

    def test_tie_goes_to_larger_task_id(self):
        for rows in ([[7, 5, 10], [8, 6, 10]], [[8, 6, 10], [7, 5, 10]]):
            self.assertEqual(self.drain(self.make(rows)), [8, 7])

    def test_tie_is_numeric_and_ignores_the_user(self):
        # As text, "9" would beat "10". User 9 also has the larger user id.
        self.assertEqual(self.drain(self.make([[9, 9, 1], [1, 10, 1]])), [1, 9])

    def test_tie_made_by_an_edit(self):
        m = self.make([[1, 1, 5], [2, 2, 9]])
        m.edit(1, 9)
        self.assertEqual(self.drain(m), [2, 1])

    def test_reused_id_gets_new_user_and_priority(self):
        m = self.make([[1, 5, 10], [2, 6, 7]])
        m.rmv(5)
        m.add(3, 5, 4)
        self.assertEqual(self.drain(m), [2, 3])

    def test_reused_id_with_the_same_priority(self):
        m = self.make([[1, 5, 10]])
        m.rmv(5)
        m.add(3, 5, 10)
        self.assertEqual([m.execTop(), m.execTop()], [3, -1])

    def test_reuse_after_execution(self):
        m = self.make([[1, 5, 10]])
        self.assertEqual(m.execTop(), 1)
        m.add(2, 5, 1)
        self.assertEqual([m.execTop(), m.execTop()], [2, -1])

    def test_edit_down_and_up(self):
        m = self.make([[1, 1, 30], [2, 2, 20], [3, 3, 10]])
        m.edit(1, 5)
        m.edit(3, 25)
        self.assertEqual(self.drain(m), [3, 2, 1])

    def test_priority_returns_to_an_old_value_and_runs_once(self):
        m = self.make([[1, 1, 5], [2, 2, 4]])
        for priority in (9, 5, 9, 5, 5):
            m.edit(1, priority)
        self.assertEqual([m.execTop() for _ in range(3)], [1, 2, -1])

    def test_remove_top_middle_and_last(self):
        rows = [[u, u, u] for u in range(1, 8)]
        for gone in range(1, 8):
            m = self.make(rows)
            m.rmv(gone)
            self.assertEqual(self.drain(m), [u for u in range(7, 0, -1) if u != gone])

    def test_empty_start(self):
        m = self.make([])
        self.assertEqual([m.execTop(), m.execTop()], [-1, -1])
        m.add(4, 0, 0)
        self.assertEqual([m.execTop(), m.execTop()], [4, -1])

    def test_zero_ids_and_negative_priorities(self):
        self.assertEqual(self.drain(self.make([[0, 0, 0], [1, 1, -5], [2, 2, -1]])), [0, 2, 1])

    def test_large_values(self):
        self.assertEqual(self.drain(self.make([[1, 10**12, 10**15], [2, 1, 10**15 + 1]])), [2, 1])

    def test_input_list_is_copied_and_not_changed(self):
        rows = [[1, 1, 1], [2, 2, 2]]
        m = self.make(rows)
        self.assertEqual(rows, [[1, 1, 1], [2, 2, 2]])
        rows[0][2] = 99
        rows.append([3, 3, 3])
        self.assertEqual(self.drain(m), [2, 1])

    def test_bad_starting_rows(self):
        bad = [[[1, 1, 1], [2, 1, 2]], [[1, 1]], [[1, 1, 1, 1]], [[-1, 1, 1]], [[1, -1, 1]],
               [[1, 1, 1], 5], [None], [[]], [[1, 1, 1.5]], [[True, 1, 1]], [["1", 1, 1]], [[1, 1, None]]]
        for rows in bad:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.make(rows)

    def test_bad_calls_raise_and_change_nothing(self):
        m = self.make([[1, 1, 10], [2, 2, 20], [3, 3, 5]])
        m.rmv(3)
        calls = [lambda: m.add(9, 1, 99), lambda: m.add(-1, 4, 99), lambda: m.add(9, -4, 99),
                 lambda: m.add(9, 4, 1.5), lambda: m.add(9, True, 99),
                 lambda: m.edit(3, 99), lambda: m.edit(-1, 99), lambda: m.edit(1, "99"),
                 lambda: m.edit(1, True), lambda: m.edit(8, 99),
                 lambda: m.rmv(3), lambda: m.rmv(-1), lambda: m.rmv(8), lambda: m.rmv(True)]
        for index, call in enumerate(calls):
            with self.subTest(index=index), self.assertRaises(ValueError):
                call()
        self.assertEqual(self.drain(m), [2, 1])

    def test_starting_rows_may_be_tuples_from_a_generator(self):
        m = self.make((u, 10 - u, 0) for u in range(4))
        self.assertEqual(self.drain(m), [0, 1, 2, 3])

    def test_id_leaves_and_returns_to_its_first_user(self):
        # Every version of task 5 has priority 10, so all old records look alike.
        m = self.make([[1, 5, 10], [4, 4, 10]])
        for user in (2, 3, 1):
            m.rmv(5)
            m.add(user, 5, 10)
        self.assertEqual([m.execTop() for _ in range(3)], [1, 4, -1])

    def test_executed_task_no_longer_exists(self):
        m = self.make([[1, 1, 1]])
        m.execTop()
        with self.assertRaises(ValueError):
            m.edit(1, 2)
        with self.assertRaises(ValueError):
            m.rmv(1)

    def test_random_against_scan(self):
        rng = random.Random(3408)
        for _ in range(250):
            id_limit = rng.randint(1, 12)
            rows = random_rows(rng, id_limit)
            brute, m = ScanManager(rows), self.make(rows)
            for _ in range(60):
                if rng.random() < 0.3:
                    self.assertEqual(m.execTop(), brute.exec_top())
                else:
                    random_change(rng, id_limit, brute, m)
            self.assertEqual(self.drain(m), [row[0] for row in brute.ranking()])

    def test_full_size(self):
        rng = random.Random(7)
        n = 100_000
        # The user id equals the task id, so the answers show the exact order.
        priority = [rng.randrange(1000) for _ in range(n)]
        m = self.make([[t, t, priority[t]] for t in range(n)])
        for _ in range(50_000):
            task = rng.randrange(n)
            priority[task] = rng.randrange(1000)
            m.edit(task, priority[task])
        expected = sorted(range(n), key=lambda t: (priority[t], t), reverse=True)
        self.assertEqual([m.execTop() for _ in range(50_000)], expected[:50_000])


class TaskManagerTest(SharedBehavior, unittest.TestCase):
    make = TaskManager


class CompactTaskManagerTest(SharedBehavior, unittest.TestCase):
    make = CompactTaskManager

    def test_record_count_after_many_edits(self):
        m = CompactTaskManager([[1, 1, 0], [2, 2, 0]])
        for priority in range(2000):
            m.edit(1, priority)
            self.assertEqual(m.recordCount(), 2)
        m.rmv(1)
        self.assertEqual(m.recordCount(), 1)
        m.execTop()
        self.assertEqual(m.recordCount(), 0)
        m.execTop()
        self.assertEqual(m.recordCount(), 0)

    def test_record_count_random(self):
        rng = random.Random(11)
        for _ in range(100):
            rows = random_rows(rng, 20)
            brute, m = ScanManager(rows), CompactTaskManager(rows)
            self.assertEqual(m.recordCount(), len(brute.tasks))
            for _ in range(60):
                if rng.random() < 0.2:
                    self.assertEqual(m.execTop(), brute.exec_top())
                else:
                    random_change(rng, 20, brute, m)
                self.assertEqual(m.recordCount(), len(brute.tasks))


class TaskBoardTest(SharedBehavior, unittest.TestCase):
    make = TaskBoard

    def test_peek_order_and_sizes(self):
        b = TaskBoard([[1, 1, 5], [2, 2, 9], [1, 3, 5]])
        self.assertEqual(b.peekTop(0), [])
        self.assertEqual(b.peekTop(2), [(2, 2, 9), (1, 3, 5)])
        self.assertEqual(b.peekTop(3), [(2, 2, 9), (1, 3, 5), (1, 1, 5)])
        self.assertEqual(b.peekTop(50), b.peekTop(3))
        self.assertEqual(self.drain(b), [2, 1, 1])
        self.assertEqual(b.peekTop(2), [])

    def test_peek_lists_a_task_once(self):
        b = TaskBoard([[1, 1, 5], [2, 2, 1]])
        b.edit(1, 9)
        b.edit(1, 5)
        self.assertEqual(b.peekTop(2), [(1, 1, 5), (2, 2, 1)])

    def test_exec_for_user(self):
        b = TaskBoard([[1, 1, 5], [2, 2, 9], [1, 3, 5]])
        self.assertEqual(b.execTopForUser(1), 3)
        self.assertEqual(b.peekTop(5), [(2, 2, 9), (1, 1, 5)])
        self.assertEqual(b.execTop(), 2)
        self.assertEqual([b.execTopForUser(u) for u in (2, 1, 1, 77)], [-1, 1, -1, -1])
        self.assertEqual(b.execTop(), -1)

    def test_task_id_moves_to_another_user(self):
        b = TaskBoard([[1, 5, 10]])
        b.rmv(5)
        b.add(2, 5, 10)
        self.assertEqual(b.execTopForUser(1), -1)
        self.assertEqual(b.execTopForUser(2), 5)

    def test_task_id_returns_to_its_first_user(self):
        b = TaskBoard([[1, 5, 10], [1, 6, 3]])
        for user in (2, 1):
            b.rmv(5)
            b.add(user, 5, 10)
        self.assertEqual(b.peekTop(9), [(1, 5, 10), (1, 6, 3)])
        self.assertEqual([b.execTopForUser(u) for u in (2, 1, 1, 1)], [-1, 5, 6, -1])

    def test_user_returns_after_running_out(self):
        b = TaskBoard([[1, 5, 10]])
        self.assertEqual([b.execTopForUser(1), b.execTopForUser(1)], [5, -1])
        b.add(1, 6, 1)
        self.assertEqual(b.execTopForUser(1), 6)

    def test_bad_arguments(self):
        b = TaskBoard([[1, 1, 1]])
        for bad in (-1, 1.0, True, "1", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    b.peekTop(bad)
                with self.assertRaises(ValueError):
                    b.execTopForUser(bad)

    def test_random_board_against_scan(self):
        rng = random.Random(99)
        for _ in range(250):
            id_limit = rng.randint(1, 12)
            rows = random_rows(rng, id_limit)
            brute, b = ScanManager(rows), TaskBoard(rows)
            for _ in range(60):
                roll = rng.random()
                if roll < 0.12:
                    self.assertEqual(b.execTop(), brute.exec_top())
                elif roll < 0.3:
                    user = rng.randint(0, 4)
                    self.assertEqual(b.execTopForUser(user), brute.exec_top_for_user(user))
                elif roll < 0.5:
                    k = rng.randint(0, id_limit + 1)
                    self.assertEqual(b.peekTop(k), brute.ranking()[:k])
                else:
                    random_change(rng, id_limit, brute, b)


if __name__ == "__main__":
    unittest.main()

import json
import random
import unittest

from solution import TaskListStore, TaskManager


class SlowTaskManager:
    """Reference: flat records and a full scan for every call."""

    def __init__(self):
        self.tasks = []  # [name, priority], index + 1 is the number in the id
        self.users = {}
        self.records = []  # [start, finish, task_id, user_id, completed_at]

    def _number(self, task_id):
        for i in range(len(self.tasks)):
            if f"task_id_{i + 1}" == task_id:
                return i
        return None

    def add_task(self, t, name, priority):
        self.tasks.append([name, priority])
        return f"task_id_{len(self.tasks)}"

    def update_task(self, t, task_id, name, priority):
        i = self._number(task_id)
        if i is None:
            return False
        self.tasks[i] = [name, priority]
        return True

    def get_task(self, t, task_id):
        i = self._number(task_id)
        if i is None:
            return None
        return '{"name":"%s","priority":%d}' % tuple(self.tasks[i])

    def search_tasks(self, t, name_filter, k):
        found = [i for i, (name, _) in enumerate(self.tasks) if name.find(name_filter) >= 0]
        found.sort(key=lambda i: self.tasks[i][1], reverse=True)  # stable on ties
        return [f"task_id_{i + 1}" for i in found][: max(k, 0)]

    def list_tasks_sorted(self, t, k):
        return self.search_tasks(t, "", k)

    def add_user(self, t, user_id, quota):
        if user_id in self.users:
            return False
        self.users[user_id] = quota
        return True

    def _active(self, t, user_id):
        return [r for r in self.records if r[3] == user_id and r[4] is None and r[0] <= t < r[1]]

    def assign_task(self, t, task_id, user_id, finish):
        if self._number(task_id) is None or user_id not in self.users or finish <= t:
            return False
        if len(self._active(t, user_id)) >= self.users[user_id]:
            return False
        self.records.append([t, finish, task_id, user_id, None])
        return True

    def get_user_tasks(self, t, user_id):
        return [r[2] for r in sorted(self._active(t, user_id), key=lambda r: (r[1], r[0]))]

    def complete_task(self, t, task_id, user_id):
        for r in self._active(t, user_id):  # records are in start order
            if r[2] == task_id:
                r[4] = t
                return True
        return False

    def get_overdue_assignments(self, t, user_id):
        late = [r for r in self.records if r[3] == user_id and r[1] <= t and r[4] is None]
        return [r[2] for r in sorted(late, key=lambda r: (r[1], r[0]))]


    def get_user_tasks_at(self, t, user_id, past):
        held = [
            r for r in self.records
            if r[3] == user_id and r[0] <= past < (r[1] if r[4] is None else r[4])
        ]
        return [r[2] for r in sorted(held, key=lambda r: (r[1], r[0]))]


def replay(events, user, until):
    """Reference for the task lists: fold every accepted event of the user from the start."""
    state = {}
    for when, kind, who, task_id, text, ttl in events:
        if who != user or when > until:
            continue
        if kind == "add":
            if ttl is None or until < when + ttl:
                state[task_id] = text
        elif task_id in state:  # an expired add was skipped, so its later events are too
            if kind == "update":
                state[task_id] = text
            else:
                del state[task_id]
    return list(state.items())


class SlowTaskLists:
    """Reference: an event log, folded again for every call."""

    def __init__(self):
        self.events = []

    def _has(self, user, task_id, now):
        return task_id in dict(replay(self.events, user, now))

    def add_task(self, user, task_id, text, now, ttl=None):
        if self._has(user, task_id, now):
            return False
        self.events.append((now, "add", user, task_id, text, ttl))
        return True

    def update_task(self, user, task_id, text, now):
        if not self._has(user, task_id, now):
            return False
        self.events.append((now, "update", user, task_id, text, None))
        return True

    def complete_task(self, user, task_id, now):
        if not self._has(user, task_id, now):
            return False
        self.events.append((now, "complete", user, task_id, None, None))
        return True

    def get_task_list(self, user, at):
        return replay(self.events, user, at)


class TaskListExamples(unittest.TestCase):
    def test_levels_1_and_2(self):
        s = TaskListStore()
        self.assertIs(s.add_task("ann", "t1", "write draft", 1), True)
        self.assertIs(s.add_task("ann", "t2", "book room", 2), True)
        self.assertIs(s.add_task("ann", "t1", "again", 3), False)
        self.assertIs(s.update_task("ann", "t1", "edit draft", 4), True)
        self.assertEqual(s.get_task_list("ann"), [("t1", "edit draft"), ("t2", "book room")])
        self.assertIs(s.complete_task("ann", "t2", 5), True)
        self.assertEqual(s.get_task_list("ann"), [("t1", "edit draft")])
        self.assertEqual(s.get_task_list("bob"), [])

    def test_levels_3_and_4(self):
        s = TaskListStore()
        self.assertIs(s.add_task("ann", "t1", "call bank", 10, 5), True)
        self.assertIs(s.add_task("ann", "t2", "pack", 12), True)
        self.assertIs(s.update_task("ann", "t1", "call bank now", 13), True)
        self.assertEqual(s.get_task_list("ann", 14), [("t1", "call bank now"), ("t2", "pack")])
        self.assertEqual(s.get_task_list("ann", 15), [("t2", "pack")])
        self.assertIs(s.update_task("ann", "t1", "too late", 15), False)
        self.assertIs(s.complete_task("ann", "t2", 16), True)
        self.assertEqual(s.get_task_list("ann", 11), [("t1", "call bank")])
        self.assertEqual(s.get_task_list("ann", 12), [("t1", "call bank"), ("t2", "pack")])
        self.assertEqual(s.get_task_list("ann", 16), [])


class TaskLists(unittest.TestCase):
    def test_empty_store(self):
        s = TaskListStore()
        self.assertEqual(s.get_task_list("u"), [])
        self.assertEqual(s.get_task_list("u", 7), [])
        self.assertIs(s.update_task("u", "a", "x", 1), False)
        self.assertIs(s.complete_task("u", "a", 1), False)

    def test_users_are_separate(self):
        s = TaskListStore()
        self.assertTrue(s.add_task("u", "a", "of u", 1))
        self.assertTrue(s.add_task("v", "a", "of v", 2))
        self.assertTrue(s.complete_task("u", "a", 3))
        self.assertFalse(s.update_task("u", "a", "x", 3))
        self.assertEqual(s.get_task_list("v"), [("a", "of v")])

    def test_user_and_id_are_not_joined(self):
        s = TaskListStore()
        self.assertTrue(s.add_task("ab", "c", "1", 1))
        self.assertTrue(s.add_task("a", "bc", "2", 1))
        self.assertEqual(s.get_task_list("a"), [("bc", "2")])

    def test_ttl_boundary(self):
        s = TaskListStore()
        s.add_task("u", "a", "x", 5, 1)
        self.assertEqual(s.get_task_list("u", 4), [])
        self.assertEqual(s.get_task_list("u", 5), [("a", "x")])
        self.assertEqual(s.get_task_list("u", 6), [])
        s.add_task("u", "b", "y", 10, 5)
        self.assertTrue(s.update_task("u", "b", "z", 14))
        self.assertFalse(s.complete_task("u", "b", 15))
        self.assertFalse(s.update_task("u", "b", "w", 15))

    def test_update_does_not_extend_the_ttl(self):
        s = TaskListStore()
        s.add_task("u", "a", "x", 1, 10)
        s.update_task("u", "a", "y", 9)
        self.assertEqual(s.get_task_list("u", 10), [("a", "y")])
        self.assertEqual(s.get_task_list("u", 11), [])

    def test_id_can_return_after_expiry_or_completion(self):
        s = TaskListStore()
        s.add_task("u", "a", "one", 1, 5)
        s.add_task("u", "b", "other", 2)
        s.update_task("u", "a", "one edited", 3)
        self.assertFalse(s.add_task("u", "a", "two", 5))
        self.assertTrue(s.add_task("u", "a", "two", 6))
        self.assertEqual(s.get_task_list("u"), [("b", "other"), ("a", "two")])
        self.assertEqual(s.get_task_list("u", 5), [("a", "one edited"), ("b", "other")])
        self.assertTrue(s.complete_task("u", "a", 8))
        self.assertTrue(s.add_task("u", "a", "three", 8))
        self.assertEqual(s.get_task_list("u", 8), [("b", "other"), ("a", "three")])
        self.assertEqual(s.get_task_list("u", 7), [("b", "other"), ("a", "two")])
        self.assertEqual(s.get_task_list("u", 100), [("b", "other"), ("a", "three")])

    def test_completion_ends_a_task_before_its_ttl(self):
        s = TaskListStore()
        s.add_task("u", "a", "x", 1, 10)
        s.complete_task("u", "a", 4)
        self.assertEqual([len(s.get_task_list("u", t)) for t in (1, 3, 4, 10, 11)], [1, 1, 0, 0, 0])

    def test_several_changes_at_one_timestamp(self):
        s = TaskListStore()
        s.add_task("u", "a", "first", 3)
        s.update_task("u", "a", "second", 3)
        s.update_task("u", "a", "third", 3)
        s.add_task("u", "b", "gone", 3)
        s.complete_task("u", "b", 3)
        self.assertEqual(s.get_task_list("u", 3), [("a", "third")])
        self.assertEqual(s.get_task_list("u", 2), [])

    def test_reads_do_not_move_the_clock(self):
        s = TaskListStore()
        s.add_task("u", "a", "x", 5, 10)
        self.assertEqual(s.get_task_list("u", 1000), [])
        self.assertEqual(s.get_task_list("u"), [("a", "x")])
        self.assertTrue(s.update_task("u", "a", "y", 6))

    def test_default_time_is_the_latest_change_of_any_user(self):
        s = TaskListStore()
        s.add_task("u", "a", "x", 5, 10)
        s.add_task("v", "a", "x", 15)
        self.assertEqual(s.get_task_list("u"), [])

    def test_result_is_a_copy(self):
        s = TaskListStore()
        s.add_task("u", "a", "x", 5)
        s.get_task_list("u").clear()
        self.assertEqual(s.get_task_list("u"), [("a", "x")])

    def test_bad_arguments(self):
        s = TaskListStore()
        s.add_task("u", "a", "x", 5)
        bad_calls = [
            lambda: s.add_task("u", "b", "x", 4),
            lambda: s.add_task("u", "b", "x", 0),
            lambda: s.add_task("u", "b", "x", True),
            lambda: s.add_task("u", "b", "x", 9.5),
            lambda: s.add_task("u", "b", "x", 9, 0),
            lambda: s.add_task("u", "b", "x", 9, -1),
            lambda: s.add_task("u", "b", "x", 9, True),
            lambda: s.add_task("u", "b", None, 9),
            lambda: s.add_task(None, "b", "x", 9),
            lambda: s.add_task("u", 3, "x", 9),
            lambda: s.update_task("u", "a", "y", 4),
            lambda: s.update_task("u", "a", 7, 9),
            lambda: s.complete_task("u", "a", -9),
            lambda: s.get_task_list("u", 0),
            lambda: s.get_task_list("u", -1),
            lambda: s.get_task_list("u", 5.0),
        ]
        for i, call in enumerate(bad_calls):
            with self.subTest(i=i), self.assertRaises(ValueError):
                call()
        self.assertEqual(s.get_task_list("u"), [("a", "x")])
        self.assertTrue(s.add_task("u", "b", "y", 5))


class QuotaExamples(unittest.TestCase):
    def test_level_1(self):
        m = TaskManager()
        self.assertEqual(m.add_task(1, "Task 1", 5), "task_id_1")
        self.assertEqual(m.add_task(2, "Task 1", 5), "task_id_2")
        self.assertIs(m.update_task(3, "task_id_1", "Updated Task 1", 4), True)
        self.assertEqual(m.get_task(4, "task_id_1"), '{"name":"Updated Task 1","priority":4}')

    def test_level_2_with_repeated_timestamp(self):
        m = TaskManager()
        self.assertEqual(m.add_task(1, "Alpha", 10), "task_id_1")
        self.assertEqual(m.add_task(2, "Bravo", 15), "task_id_2")
        self.assertEqual(m.add_task(3, "Bravo Alpha", 5), "task_id_3")
        self.assertEqual(m.list_tasks_sorted(4, 2), ["task_id_2", "task_id_1"])
        self.assertEqual(m.search_tasks(6, "Bra", 5), ["task_id_2", "task_id_3"])
        self.assertIs(m.update_task(6, "task_id_1", "Alpha Updated", 20), True)
        self.assertEqual(m.search_tasks(7, "Al", 1), ["task_id_1"])

    def test_level_3_then_level_4(self):
        m = TaskManager()
        self.assertIs(m.add_user(1, "user1", 2), True)
        self.assertIs(m.add_user(2, "user1", 1), False)
        self.assertEqual(m.add_task(3, "Task X", 10), "task_id_1")
        self.assertEqual(m.add_task(4, "Task Y", 5), "task_id_2")
        self.assertIs(m.assign_task(6, "task_id_1", "user1", 15), True)
        self.assertEqual(m.get_user_tasks(7, "user1"), ["task_id_1"])

        # The level 4 example written for this bank continues from here.
        self.assertIs(m.assign_task(8, "task_id_1", "user1", 12), True)
        self.assertIs(m.assign_task(9, "task_id_2", "user1", 30), False)
        self.assertIs(m.complete_task(10, "task_id_1", "user1"), True)
        self.assertEqual(m.get_user_tasks(11, "user1"), ["task_id_1"])
        self.assertEqual(m.get_user_tasks(12, "user1"), [])
        self.assertEqual(m.get_overdue_assignments(12, "user1"), ["task_id_1"])
        self.assertEqual(m.get_overdue_assignments(20, "user1"), ["task_id_1"])


class Level1And2(unittest.TestCase):
    def test_unknown_ids(self):
        m = TaskManager()
        m.add_task(1, "A", 1)
        for bad in ("task_id_0", "task_id_-1", "task_id_2", "task_id_01", "task_id_\u0661", "1", ""):
            self.assertIsNone(m.get_task(2, bad))
            self.assertIs(m.update_task(2, bad, "B", 2), False)
        self.assertEqual(m.get_task(3, "task_id_1"), '{"name":"A","priority":1}')

    def test_json_keeps_spaces_and_escapes(self):
        m = TaskManager()
        m.add_task(1, "  a:  b, c ", 0)
        self.assertEqual(m.get_task(2, "task_id_1"), '{"name":"  a:  b, c ","priority":0}')
        m.add_task(3, 'say "hi"\\', 1)
        self.assertEqual(m.get_task(4, "task_id_2"), '{"name":"say \\"hi\\"\\\\","priority":1}')
        m.add_task(5, "caf\u00e9", 1)
        self.assertEqual(m.get_task(6, "task_id_3"), '{"name":"caf\u00e9","priority":1}')
        self.assertEqual(json.loads(m.get_task(7, "task_id_2"))["name"], 'say "hi"\\')

    def test_creation_order_is_numeric(self):
        m = TaskManager()
        for t in range(1, 13):
            m.add_task(t, "same", 3)
        expected = [f"task_id_{i}" for i in range(1, 13)]
        self.assertEqual(m.list_tasks_sorted(13, 100), expected)
        self.assertEqual(m.search_tasks(14, "same", 11), expected[:11])

    def test_update_keeps_creation_order(self):
        m = TaskManager()
        m.add_task(1, "a", 1)
        m.add_task(2, "b", 1)
        m.update_task(3, "task_id_1", "c", 1)
        self.assertEqual(m.list_tasks_sorted(4, 5), ["task_id_1", "task_id_2"])

    def test_limits_and_filters(self):
        m = TaskManager()
        self.assertEqual(m.list_tasks_sorted(1, 3), [])
        m.add_task(2, "Alpha", 1)
        m.add_task(3, "alpha", 2)
        for limit in (0, -1):
            self.assertEqual(m.search_tasks(4, "a", limit), [])
            self.assertEqual(m.list_tasks_sorted(4, limit), [])
        self.assertEqual(m.search_tasks(5, "Al", 5), ["task_id_1"])
        self.assertEqual(m.search_tasks(6, "", 5), ["task_id_2", "task_id_1"])
        self.assertEqual(m.search_tasks(7, "zzz", 5), [])


class Level3And4(unittest.TestCase):
    def setUp(self):
        self.m = TaskManager()
        for t in (1, 2, 3):
            self.m.add_task(t, f"T{t}", t)
        self.m.add_user(4, "u", 2)

    def test_quota_and_expiry_boundary(self):
        m = self.m
        self.assertTrue(m.assign_task(5, "task_id_1", "u", 20))
        self.assertTrue(m.assign_task(6, "task_id_2", "u", 30))
        self.assertFalse(m.assign_task(7, "task_id_3", "u", 40))
        self.assertFalse(m.assign_task(19, "task_id_3", "u", 40))
        self.assertEqual(m.get_user_tasks(19, "u"), ["task_id_1", "task_id_2"])
        self.assertEqual(m.get_overdue_assignments(19, "u"), [])
        self.assertTrue(m.assign_task(20, "task_id_3", "u", 40))
        self.assertEqual(m.get_user_tasks(20, "u"), ["task_id_2", "task_id_3"])
        self.assertEqual(m.get_overdue_assignments(20, "u"), ["task_id_1"])

    def test_missing_task_user_and_zero_quota(self):
        m = self.m
        self.assertFalse(m.assign_task(5, "task_id_9", "u", 20))
        self.assertFalse(m.assign_task(6, "task_id_1", "nobody", 20))
        m.add_user(7, "zero", 0)
        self.assertFalse(m.assign_task(8, "task_id_1", "zero", 20))
        self.assertEqual(m.get_user_tasks(9, "nobody"), [])
        self.assertEqual(m.get_overdue_assignments(9, "nobody"), [])
        self.assertEqual(m.get_overdue_assignments(9, "u"), [])

    def test_duplicate_user_keeps_first_quota(self):
        m = self.m
        self.assertFalse(m.add_user(5, "u", 9))
        m.assign_task(6, "task_id_1", "u", 90)
        m.assign_task(7, "task_id_2", "u", 90)
        self.assertFalse(m.assign_task(8, "task_id_3", "u", 90))

    def test_quota_is_per_user(self):
        m = self.m
        m.add_user(5, "v", 1)
        self.assertTrue(m.assign_task(6, "task_id_1", "u", 90))
        self.assertTrue(m.assign_task(7, "task_id_1", "v", 90))
        self.assertFalse(m.assign_task(8, "task_id_2", "v", 90))
        self.assertTrue(m.complete_task(9, "task_id_1", "v"))
        self.assertEqual(m.get_user_tasks(10, "u"), ["task_id_1"])

    def test_finish_not_after_start_is_refused(self):
        m = self.m
        self.assertIs(m.assign_task(10, "task_id_1", "u", 10), False)
        self.assertIs(m.assign_task(11, "task_id_1", "u", 5), False)
        self.assertEqual(m.get_overdue_assignments(12, "u"), [])
        self.assertTrue(m.assign_task(13, "task_id_1", "u", 14))
        self.assertEqual(m.get_user_tasks(13, "u"), ["task_id_1"])

    def test_equal_finish_orders_by_start(self):
        m = self.m
        m.assign_task(5, "task_id_3", "u", 20)
        m.assign_task(6, "task_id_1", "u", 20)
        self.assertEqual(m.get_user_tasks(7, "u"), ["task_id_3", "task_id_1"])
        self.assertEqual(m.get_overdue_assignments(20, "u"), ["task_id_3", "task_id_1"])

    def test_equal_finish_and_start_orders_by_call(self):
        m = self.m
        m.assign_task(5, "task_id_3", "u", 20)
        m.assign_task(5, "task_id_1", "u", 20)
        self.assertEqual(m.get_user_tasks(5, "u"), ["task_id_3", "task_id_1"])

    def test_complete_picks_earliest_start_not_earliest_finish(self):
        m = self.m
        m.assign_task(5, "task_id_1", "u", 50)
        m.assign_task(6, "task_id_1", "u", 20)
        self.assertTrue(m.complete_task(7, "task_id_1", "u"))  # ends the one until 50
        self.assertEqual(m.get_user_tasks(8, "u"), ["task_id_1"])
        self.assertEqual(m.get_user_tasks(20, "u"), [])
        self.assertEqual(m.get_overdue_assignments(60, "u"), ["task_id_1"])

    def test_complete_with_equal_starts_ends_the_first_made(self):
        m = self.m
        m.assign_task(5, "task_id_1", "u", 50)
        m.assign_task(5, "task_id_1", "u", 20)
        self.assertTrue(m.complete_task(6, "task_id_1", "u"))  # ends the one until 50
        self.assertEqual(m.get_overdue_assignments(20, "u"), ["task_id_1"])
        self.assertEqual(m.get_overdue_assignments(60, "u"), ["task_id_1"])

    def test_complete_frees_slot_at_once(self):
        m = self.m
        m.assign_task(5, "task_id_1", "u", 50)
        m.assign_task(6, "task_id_2", "u", 50)
        self.assertTrue(m.complete_task(7, "task_id_1", "u"))
        self.assertFalse(m.complete_task(7, "task_id_1", "u"))
        self.assertTrue(m.assign_task(7, "task_id_3", "u", 50))
        self.assertEqual(m.get_overdue_assignments(50, "u"), ["task_id_2", "task_id_3"])

    def test_complete_boundary_and_missing(self):
        m = self.m
        m.assign_task(5, "task_id_1", "u", 10)
        m.assign_task(6, "task_id_2", "u", 10)
        self.assertFalse(m.complete_task(7, "task_id_3", "u"))
        self.assertFalse(m.complete_task(7, "task_id_9", "u"))
        self.assertFalse(m.complete_task(7, "task_id_1", "nobody"))
        self.assertTrue(m.complete_task(9, "task_id_1", "u"))
        self.assertFalse(m.complete_task(10, "task_id_2", "u"))
        self.assertEqual(m.get_overdue_assignments(10, "u"), ["task_id_2"])

    def test_overdue_repeats_and_survives_update(self):
        m = self.m
        m.assign_task(5, "task_id_1", "u", 10)
        m.assign_task(6, "task_id_1", "u", 8)
        m.update_task(7, "task_id_1", "renamed", 0)
        self.assertEqual(m.get_overdue_assignments(8, "u"), ["task_id_1"])
        self.assertEqual(m.get_overdue_assignments(10, "u"), ["task_id_1", "task_id_1"])

    def test_returned_lists_are_copies(self):
        m = self.m
        m.assign_task(5, "task_id_1", "u", 10)
        m.get_user_tasks(6, "u").clear()
        self.assertEqual(m.get_user_tasks(7, "u"), ["task_id_1"])
        m.get_overdue_assignments(10, "u").clear()
        self.assertEqual(m.get_overdue_assignments(11, "u"), ["task_id_1"])

    def test_neighboring_finish_times_expire_one_by_one(self):
        m = self.m
        m.add_user(5, "w", 3)
        for finish in (12, 10, 11):
            self.assertTrue(m.assign_task(6, "task_id_1", "w", finish))
        for now, left in ((9, 3), (10, 2), (11, 1), (12, 0)):
            self.assertEqual(len(m.get_user_tasks(now, "w")), left)
            self.assertEqual(len(m.get_overdue_assignments(now, "w")), 3 - left)

    def test_long_gap_moves_mixed_records_in_order(self):
        # Nothing is called between 8 and 1000, and one record is still active then.
        m = self.m
        m.add_user(5, "w", 4)
        m.assign_task(5, "task_id_1", "w", 5000)
        m.assign_task(6, "task_id_2", "w", 30)
        m.assign_task(7, "task_id_3", "w", 20)
        m.assign_task(8, "task_id_1", "w", 30)
        self.assertEqual(
            m.get_overdue_assignments(1000, "w"), ["task_id_3", "task_id_2", "task_id_1"]
        )
        self.assertTrue(m.complete_task(1001, "task_id_1", "w"))
        self.assertEqual(m.get_user_tasks(1002, "w"), [])
        self.assertEqual(len(m.get_overdue_assignments(9000, "w")), 3)


class QuotaLookBack(unittest.TestCase):
    def setUp(self):
        self.m = TaskManager()
        for t in (1, 2, 3):
            self.m.add_task(t, f"T{t}", t)
        self.m.add_user(4, "u", 3)

    def test_example(self):
        m = self.m
        m.assign_task(5, "task_id_1", "u", 20)
        m.assign_task(6, "task_id_2", "u", 10)
        m.complete_task(8, "task_id_1", "u")
        self.assertEqual(m.get_user_tasks_at(30, "u", 5), ["task_id_1"])
        self.assertEqual(m.get_user_tasks_at(30, "u", 7), ["task_id_2", "task_id_1"])
        self.assertEqual(m.get_user_tasks_at(30, "u", 8), ["task_id_2"])
        self.assertEqual(m.get_user_tasks_at(30, "u", 10), [])

    def test_boundaries_and_unknown_user(self):
        m = self.m
        m.assign_task(5, "task_id_1", "u", 9)
        seen = [len(m.get_user_tasks_at(12, "u", t)) for t in (4, 5, 8, 9, 12)]
        self.assertEqual(seen, [0, 1, 1, 0, 0])
        self.assertEqual(m.get_user_tasks_at(12, "nobody", 5), [])

    def test_ties_follow_the_order_of_assignment(self):
        m = self.m
        for task in ("task_id_3", "task_id_1", "task_id_2"):
            m.assign_task(5, task, "u", 9)
        m.complete_task(7, "task_id_3", "u")
        self.assertEqual(
            m.get_user_tasks_at(12, "u", 6), ["task_id_3", "task_id_1", "task_id_2"]
        )

    def test_look_back_after_a_long_silence(self):
        # No call touches the user between the assignments and the look-back.
        m = self.m
        m.assign_task(5, "task_id_1", "u", 8)
        m.assign_task(6, "task_id_2", "u", 500)
        self.assertEqual(m.get_user_tasks_at(400, "u", 7), ["task_id_1", "task_id_2"])
        self.assertEqual(m.get_user_tasks_at(400, "u", 8), ["task_id_2"])
        self.assertTrue(m.complete_task(400, "task_id_2", "u"))
        self.assertEqual(m.get_user_tasks_at(400, "u", 399), ["task_id_2"])
        self.assertEqual(m.get_user_tasks_at(400, "u", 400), [])
        self.assertEqual(m.get_overdue_assignments(400, "u"), ["task_id_1"])

    def test_bad_times(self):
        m = self.m
        for now, past in ((9, 10), (9, 0), (9, -1), (9, True), (3, 2), (None, 1)):
            with self.subTest(now=now, past=past), self.assertRaises(ValueError):
                m.get_user_tasks_at(now, "u", past)
        self.assertEqual(m.add_task(4, "clock still at 4", 0), "task_id_4")


class Validation(unittest.TestCase):
    def test_bad_arguments(self):
        m = TaskManager()
        m.add_task(5, "A", 1)
        m.add_user(5, "u", 1)
        bad_calls = [
            lambda: m.add_task(0, "B", 1),
            lambda: m.add_task(-1, "B", 1),
            lambda: m.add_task(4, "B", 1),
            lambda: m.add_task(True, "B", 1),
            lambda: m.add_task(100, "B", -1),
            lambda: m.add_task(100, "B", 1.5),
            lambda: m.add_task(100, None, 1),
            lambda: m.update_task(100, "task_id_1", "B", -1),
            lambda: m.add_user(100, "v", -1),
            lambda: m.assign_task(100, "task_id_1", "u", 0),
            lambda: m.assign_task(100, "task_id_1", "u", -3),
        ]
        for i, call in enumerate(bad_calls):
            with self.subTest(i=i), self.assertRaises(ValueError):
                call()
        # None of the calls changed anything, and the clock still shows 5.
        self.assertEqual(m.list_tasks_sorted(5, 9), ["task_id_1"])
        self.assertEqual(m.add_task(6, "C", 1), "task_id_2")


class Randomized(unittest.TestCase):
    def test_task_manager(self):
        rng = random.Random(12)
        for _ in range(150):
            fast, slow, t = TaskManager(), SlowTaskManager(), 1
            for _ in range(120):
                t += rng.choice((0, 1, 1, 2, 5))
                task = f"task_id_{rng.randint(0, 13)}"
                user = rng.choice("uvw")
                name = "".join(rng.choice("abA ") for _ in range(rng.randint(0, 5)))
                call = rng.choice([
                    ("add_task", name, rng.randint(0, 3)),
                    ("update_task", task, name, rng.randint(0, 3)),
                    ("get_task", task),
                    ("search_tasks", name[:2], rng.randint(-1, 12)),
                    ("list_tasks_sorted", rng.randint(-1, 15)),
                    ("add_user", user, rng.randint(0, 4)),
                    ("assign_task", task, user, t + rng.randint(-min(1, t - 1), 12)),
                    ("assign_task", "task_id_1", user, t + rng.randint(1, 12)),
                    ("get_user_tasks", user),
                    ("complete_task", rng.choice((task, "task_id_1")), user),
                    ("get_overdue_assignments", user),
                    ("get_user_tasks_at", user, rng.randint(1, t)),
                ])
                got = getattr(fast, call[0])(t, *call[1:])
                want = getattr(slow, call[0])(t, *call[1:])
                self.assertEqual(got, want, (t, call))

    def test_task_lists(self):
        rng = random.Random(13)
        for _ in range(150):
            fast, slow, t = TaskListStore(), SlowTaskLists(), 1
            for _ in range(80):
                t += rng.choice((0, 0, 1, 1, 3))
                user, task, text = rng.choice("uv"), rng.choice("abcd"), str(rng.randint(0, 99))
                call = rng.choice([
                    ("add_task", user, task, text, t, rng.choice((None, 1, 2, 5, 9))),
                    ("update_task", user, task, text, t),
                    ("complete_task", user, task, t),
                    ("get_task_list", user, rng.randint(1, t + 5)),
                ])
                got = getattr(fast, call[0])(*call[1:])
                want = getattr(slow, call[0])(*call[1:])
                self.assertEqual(got, want, (t, call))
            for user in "uv":
                for at in range(1, t + 11):
                    self.assertEqual(fast.get_task_list(user, at), slow.get_task_list(user, at))

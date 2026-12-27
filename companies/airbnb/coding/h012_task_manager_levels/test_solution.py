import json
import random
import unittest

from solution import TaskManager, TaskQuerySystem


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


class SlowQuerySystem:
    """Reference: keeps every task and assignment for good, with the time at which it ended."""

    def __init__(self):
        self.tasks = []  # dicts, in creation order
        self.users = {}
        self.spans = []  # [user_id, task, start, end or None]

    def _find(self, t, task_id):
        for task in self.tasks:
            if task["id"] == task_id and (task["end"] is None or t < task["end"]):
                return task
        return None

    def _held(self, user_id, at):
        total = 0
        for user, task, start, end in self.spans:
            ends = [e for e in (end, task["end"]) if e is not None]
            if user == user_id and start <= at and all(at < e for e in ends):
                total += 1
        return total

    def create_task(self, t, task_id, text, priority=0, expires_at=None):
        if self._find(t, task_id) or (expires_at is not None and expires_at <= t):
            return False
        self.tasks.append({"id": task_id, "text": text, "p": priority, "end": expires_at})
        return True

    def get_task(self, t, task_id):
        task = self._find(t, task_id)
        return task["text"] if task else None

    def update_task(self, t, task_id, text):
        task = self._find(t, task_id)
        if task:
            task["text"] = text
        return task is not None

    def delete_task(self, t, task_id):
        task = self._find(t, task_id)
        if task:
            task["end"] = t
        return task is not None

    def set_priority(self, t, task_id, priority):
        task = self._find(t, task_id)
        if task:
            task["p"] = priority
        return task is not None

    def list_tasks(self, t):
        live = [x for x in self.tasks if x["end"] is None or t < x["end"]]
        return [x["id"] for x in sorted(live, key=lambda x: -x["p"])]

    def add_user(self, t, user_id, quota):
        if user_id in self.users:
            return False
        self.users[user_id] = quota
        return True

    def _span(self, t, task, user_id):
        for span in self.spans:
            if span[0] == user_id and span[1] is task and span[3] is None:
                return span
        return None

    def assign_task(self, t, task_id, user_id):
        task = self._find(t, task_id)
        if not task or user_id not in self.users or self._span(t, task, user_id):
            return False
        if self._held(user_id, t) >= self.users[user_id]:
            return False
        self.spans.append([user_id, task, t, None])
        return True

    def unassign_task(self, t, task_id, user_id):
        task = self._find(t, task_id)
        span = self._span(t, task, user_id) if task else None
        if span:
            span[3] = t
        return span is not None

    def assigned_count_at(self, t, user_id, past):
        return self._held(user_id, past) if user_id in self.users else None


class SourceExamples(unittest.TestCase):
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
        for bad in ("task_id_0", "task_id_-1", "task_id_2", "task_id_01", "1", ""):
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


class QuerySystem(unittest.TestCase):
    def test_crud(self):
        s = TaskQuerySystem()
        self.assertTrue(s.create_task(1, "a", "first"))
        self.assertFalse(s.create_task(2, "a", "again"))
        self.assertEqual(s.get_task(3, "a"), "first")
        self.assertTrue(s.update_task(4, "a", "new"))
        self.assertEqual(s.get_task(5, "a"), "new")
        self.assertTrue(s.delete_task(6, "a"))
        self.assertFalse(s.delete_task(7, "a"))
        self.assertFalse(s.update_task(7, "a", "x"))
        self.assertFalse(s.set_priority(7, "a", 1))
        self.assertIsNone(s.get_task(8, "a"))

    def test_order(self):
        s = TaskQuerySystem()
        s.create_task(1, "z", "")
        s.create_task(2, "a", "")
        s.create_task(3, "m", "", 5)
        self.assertEqual(s.list_tasks(4), ["m", "z", "a"])
        self.assertTrue(s.set_priority(5, "a", 7))
        self.assertEqual(s.list_tasks(6), ["a", "m", "z"])

    def test_assign_rules(self):
        s = TaskQuerySystem()
        s.create_task(1, "a", "")
        s.create_task(2, "b", "")
        self.assertTrue(s.add_user(3, "u", 1))
        self.assertFalse(s.add_user(3, "u", 5))
        s.add_user(3, "v", 1)
        self.assertTrue(s.assign_task(4, "a", "u"))
        self.assertFalse(s.assign_task(5, "a", "u"))
        self.assertFalse(s.assign_task(5, "b", "u"))
        self.assertTrue(s.assign_task(5, "a", "v"))
        self.assertFalse(s.unassign_task(6, "b", "u"))
        self.assertFalse(s.unassign_task(6, "zz", "u"))
        self.assertTrue(s.unassign_task(6, "a", "u"))
        self.assertTrue(s.assign_task(6, "b", "u"))
        self.assertFalse(s.assign_task(7, "b", "nobody"))
        self.assertFalse(s.assign_task(7, "zz", "v"))

    def test_history_uses_expiry_time_not_discovery_time(self):
        s = TaskQuerySystem()
        s.add_user(2, "u", 2)
        s.create_task(3, "a", "", 0, 10)
        s.create_task(4, "b", "")
        s.assign_task(5, "a", "u")
        s.assign_task(6, "b", "u")
        # Nothing runs between 6 and 50.
        expected = {1: 0, 2: 0, 4: 0, 5: 1, 6: 2, 9: 2, 10: 1, 49: 1, 50: 1}
        for past, count in expected.items():
            self.assertEqual(s.assigned_count_at(50, "u", past), count, past)
        self.assertIsNone(s.get_task(50, "a"))

    def test_expiry_frees_slot_at_the_boundary(self):
        s = TaskQuerySystem()
        s.add_user(1, "u", 1)
        s.create_task(1, "a", "", 0, 10)
        s.create_task(1, "b", "")
        s.assign_task(2, "a", "u")
        self.assertFalse(s.assign_task(9, "b", "u"))
        self.assertEqual(s.list_tasks(9), ["a", "b"])
        self.assertTrue(s.assign_task(10, "b", "u"))
        self.assertEqual(s.list_tasks(10), ["b"])
        self.assertFalse(s.create_task(11, "c", "", 0, 11))

    def test_reused_id_does_not_inherit_old_expiry(self):
        s = TaskQuerySystem()
        s.create_task(1, "a", "old", 0, 10)
        s.delete_task(2, "a")
        s.create_task(3, "a", "new", 0, 20)
        self.assertEqual(s.get_task(10, "a"), "new")
        self.assertIsNone(s.get_task(20, "a"))

    def test_calls_at_the_expiry_time_itself(self):
        s = TaskQuerySystem()
        s.add_user(1, "u", 1)
        s.create_task(2, "a", "old", 0, 10)
        s.assign_task(3, "a", "u")
        self.assertFalse(s.unassign_task(10, "a", "u"))
        self.assertFalse(s.delete_task(10, "a"))
        self.assertTrue(s.create_task(10, "a", "new"))
        self.assertTrue(s.assign_task(10, "a", "u"))
        # The release and the new assignment share time 10, and the last change counts.
        self.assertEqual([s.assigned_count_at(11, "u", p) for p in (2, 3, 9, 10)], [0, 1, 1, 1])

    def test_history_errors(self):
        s = TaskQuerySystem()
        s.add_user(1, "u", 1)
        self.assertIsNone(s.assigned_count_at(2, "nobody", 1))
        with self.assertRaises(ValueError):
            s.assigned_count_at(3, "u", 4)
        with self.assertRaises(ValueError):
            s.assigned_count_at(3, "u", 0)
        with self.assertRaises(ValueError):
            s.create_task(1, "a", "")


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
                ])
                got = getattr(fast, call[0])(t, *call[1:])
                want = getattr(slow, call[0])(t, *call[1:])
                self.assertEqual(got, want, (t, call))

    def test_query_system(self):
        rng = random.Random(34)
        for _ in range(150):
            fast, slow, t = TaskQuerySystem(), SlowQuerySystem(), 1
            for _ in range(100):
                t += rng.choice((0, 1, 1, 2, 6))
                task, user = rng.choice("abcde"), rng.choice("uv")
                expires = rng.choice((None, t + rng.randint(0, 15)))
                call = rng.choice([
                    ("create_task", task, str(t), rng.randint(0, 2), expires),
                    ("create_task", task, str(t)),
                    ("get_task", task),
                    ("update_task", task, "x" + str(t)),
                    ("delete_task", task),
                    ("set_priority", task, rng.randint(0, 2)),
                    ("list_tasks",),
                    ("add_user", user, rng.randint(1, 3)),
                    ("assign_task", task, user),
                    ("assign_task", task, user),
                    ("unassign_task", task, user),
                    ("assigned_count_at", user, rng.randint(1, t)),
                ])
                got = getattr(fast, call[0])(t, *call[1:])
                want = getattr(slow, call[0])(t, *call[1:])
                self.assertEqual(got, want, (t, call))
            for user in "uv":
                for past in range(1, t + 1):
                    self.assertEqual(
                        fast.assigned_count_at(t, user, past),
                        slow.assigned_count_at(t, user, past),
                    )


if __name__ == "__main__":
    unittest.main()

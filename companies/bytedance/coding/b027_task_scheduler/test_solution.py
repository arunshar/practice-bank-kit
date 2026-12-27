"""Tests for b027. Every shared rule runs against all three designs."""
import random
import time
import unittest

from solution import CompactingTaskScheduler, IndexedTaskScheduler, TaskScheduler


class SlowScheduler:
    """Reference model: a plain list in order of addition, sorted at each pop."""

    def __init__(self):
        self.tasks = []

    def __len__(self):
        return len(self.tasks)

    def addTask(self, task_id, timestamp):
        self.removeTask(task_id)
        self.tasks.append((task_id, timestamp))

    def removeTask(self, task_id):
        kept = [task for task in self.tasks if task[0] != task_id]
        found = len(kept) < len(self.tasks)
        self.tasks = kept
        return found

    def popTask(self, num):
        # sorted() is stable, so equal timestamps keep their order of addition.
        chosen = [t[0] for t in sorted(self.tasks, key=lambda t: t[1])[:num]]
        self.tasks = [task for task in self.tasks if task[0] not in chosen]
        return chosen


class SharedRules:
    """The rules that each design must follow. Subclasses set `kind`."""

    kind = None

    def build(self, *tasks):
        scheduler = self.kind()
        for task_id, timestamp in tasks:
            scheduler.addTask(task_id, timestamp)
        return scheduler

    # Examples from question.md

    def test_example_1_removal_between_adds_and_pop(self):
        s = self.build(("a", 30), ("b", 10), ("c", 20))
        self.assertIs(s.removeTask("b"), True)
        self.assertEqual(s.popTask(2), ["c", "a"])
        self.assertEqual(s.popTask(1), [])

    def test_example_2_ties_and_short_pop(self):
        s = self.build(("x", 5), ("y", 5), ("z", 3))
        self.assertEqual(s.popTask(2), ["z", "x"])
        self.assertEqual(s.popTask(5), ["y"])
        self.assertEqual(s.popTask(1), [])

    def test_example_3_repeated_id(self):
        s = self.build(("a", 10), ("b", 20), ("a", 30))
        self.assertEqual(s.popTask(1), ["b"])
        self.assertIs(s.removeTask("b"), False)
        self.assertEqual(s.popTask(1), ["a"])

    # Empty scheduler and pop counts

    def test_empty(self):
        s = self.build()
        self.assertEqual(len(s), 0)
        self.assertEqual(s.popTask(0), [])
        self.assertEqual(s.popTask(3), [])
        self.assertIs(s.removeTask("a"), False)

    def test_pop_zero_changes_nothing(self):
        s = self.build(("a", 1), ("b", 2))
        self.assertEqual(s.popTask(0), [])
        self.assertEqual(len(s), 2)
        self.assertEqual(s.popTask(2), ["a", "b"])

    def test_pop_takes_exactly_num(self):
        s = self.build(("a", 1), ("b", 2), ("c", 3))
        self.assertEqual(s.popTask(1), ["a"])
        self.assertEqual(len(s), 2)
        self.assertEqual(s.popTask(2), ["b", "c"])

    def test_bad_num(self):
        s = self.build(("a", 1))
        for bad in (-1, -5, 1.0, "1", None, True):
            with self.subTest(num=bad), self.assertRaises(ValueError):
                s.popTask(bad)
        self.assertEqual(s.popTask(1), ["a"])

    # Ties

    def test_ties_ignore_id_order(self):
        s = self.build(("c", 7), ("a", 7), ("b", 7))
        self.assertEqual(s.popTask(3), ["c", "a", "b"])

    def test_ties_with_ids_that_cannot_be_compared(self):
        s = self.build(("a", 7), (3, 7), (("t", 1), 7), ("b", 7))
        self.assertEqual(s.popTask(4), ["a", 3, ("t", 1), "b"])

    def test_equal_integer_and_float_are_a_tie(self):
        s = self.build(("a", 2.0), ("b", 2), ("c", 1.5))
        self.assertEqual(s.popTask(3), ["c", "a", "b"])

    # Repeated IDs

    def test_replace_with_earlier_time(self):
        s = self.build(("a", 30), ("b", 20), ("a", 10))
        self.assertEqual(len(s), 2)
        self.assertEqual(s.popTask(3), ["a", "b"])

    def test_same_time_again_moves_behind_its_ties(self):
        s = self.build(("a", 5), ("b", 5), ("a", 5))
        self.assertEqual(s.popTask(3), ["b", "a"])

    def test_old_record_does_not_return_after_remove_and_add(self):
        # A staleness check that compares timestamps would return "a" before "b".
        s = self.build(("a", 5))
        self.assertIs(s.removeTask("a"), True)
        s.addTask("b", 5)
        s.addTask("a", 5)
        self.assertEqual(s.popTask(3), ["b", "a"])

    def test_id_can_be_used_again_after_pop(self):
        s = self.build(("a", 1))
        self.assertEqual(s.popTask(1), ["a"])
        s.addTask("a", 9)
        self.assertEqual(len(s), 1)
        self.assertEqual(s.popTask(1), ["a"])

    # Removal

    def test_remove_twice(self):
        s = self.build(("a", 1), ("b", 2))
        self.assertIs(s.removeTask("a"), True)
        self.assertIs(s.removeTask("a"), False)
        self.assertEqual(len(s), 1)
        self.assertEqual(s.popTask(2), ["b"])

    def test_stale_records_do_not_use_up_num(self):
        s = self.build(("a", 1), ("b", 2), ("c", 3), ("d", 4))
        s.removeTask("a")
        s.removeTask("b")
        self.assertEqual(s.popTask(2), ["c", "d"])

    def test_remove_each_position(self):
        times = [1, 10, 2, 11, 12, 3, 4]  # already in heap order
        for gone in range(len(times)):
            with self.subTest(gone=gone):
                s = self.build(*enumerate(times))
                self.assertIs(s.removeTask(gone), True)
                expected = sorted((t, i) for i, t in enumerate(times) if i != gone)
                self.assertEqual(s.popTask(9), [i for _, i in expected])

    # Timestamps

    def test_zero_negative_float_and_huge_times(self):
        s = self.build(("huge", 10**400), ("zero", 0), ("neg", -5), ("half", 0.5))
        self.assertEqual(s.popTask(4), ["neg", "zero", "half", "huge"])

    def test_bad_time_leaves_the_state_alone(self):
        s = self.build(("a", 1), ("b", 2))
        bad_times = (float("nan"), float("inf"), float("-inf"), "3", None, True)
        for bad in bad_times:
            for task_id in ("a", "new"):
                with self.subTest(time=bad, id=task_id):
                    with self.assertRaises(ValueError):
                        s.addTask(task_id, bad)
        self.assertEqual(len(s), 2)
        self.assertEqual(s.popTask(5), ["a", "b"])

    def test_unhashable_id_leaves_the_state_alone(self):
        s = self.build(("a", 1))
        with self.assertRaises(TypeError):
            s.addTask(["list"], 0)
        with self.assertRaises(TypeError):
            s.removeTask(["list"])
        self.assertEqual(len(s), 1)
        self.assertEqual(s.popTask(5), ["a"])

    def test_unhashable_id_on_an_empty_scheduler(self):
        s = self.build()
        with self.assertRaises(TypeError):
            s.removeTask(["list"])
        with self.assertRaises(TypeError):
            s.addTask(["list"], 0)
        self.assertEqual(len(s), 0)

    # Unusual IDs and close timestamps

    def test_ids_that_count_as_false(self):
        s = self.build((None, 4), ("", 3), (0, 2), ((), 1))
        self.assertIs(s.removeTask(None), True)
        self.assertIs(s.removeTask(None), False)
        self.assertIs(s.removeTask(0), True)
        self.assertEqual(s.popTask(9), [(), ""])

    def test_equal_ids_of_different_types_are_one_task(self):
        s = self.build((1, 5), ("b", 6), (1.0, 7))
        self.assertEqual(len(s), 2)
        self.assertEqual(s.popTask(1), ["b"])
        self.assertIs(s.removeTask(True), True)
        self.assertEqual(s.popTask(1), [])

    def test_times_that_a_float_cannot_separate(self):
        # Converting to float would turn the first two times into a tie.
        s = self.build(("late", 2**53 + 1), ("early", 2**53), ("tie", float(2**53)))
        self.assertEqual(s.popTask(3), ["early", "tie", "late"])
        s = self.build(("a", 0), ("b", -0.0), ("c", 0.0))
        self.assertEqual(s.popTask(3), ["a", "b", "c"])

    def test_scheduler_can_be_used_again_after_it_is_emptied(self):
        s = self.build(("a", 9), ("b", 1), ("a", 2))
        self.assertEqual(s.popTask(2), ["b", "a"])  # a lazy heap still holds (9, a)
        s.addTask("c", 10)
        s.addTask("a", 11)
        self.assertEqual(s.popTask(1), ["c"])
        self.assertEqual(s.popTask(2), ["a"])

    # Random runs

    def test_random_against_slow_model(self):
        rng = random.Random(27)
        for trial in range(250):
            fast, slow = self.kind(), SlowScheduler()
            id_count, time_count = rng.choice([(3, 2), (8, 4), (25, 100)])
            for step in range(100):
                roll = rng.random()
                if roll < 0.55:
                    task = (rng.randrange(id_count), rng.randrange(time_count))
                    fast.addTask(*task)
                    slow.addTask(*task)
                elif roll < 0.80:
                    task_id = rng.randrange(id_count)
                    self.assertIs(fast.removeTask(task_id), slow.removeTask(task_id))
                else:
                    num = rng.randrange(5)
                    self.assertEqual(fast.popTask(num), slow.popTask(num),
                                     f"trial {trial}, step {step}")
                self.assertEqual(len(fast), len(slow))
            self.assertEqual(fast.popTask(99), slow.popTask(99))

    def test_large_input_is_fast(self):
        rng = random.Random(1)
        count = 30_000
        start = time.perf_counter()
        s = self.build(*((i, rng.randrange(10**9)) for i in range(count)))
        for i in range(0, count, 2):
            s.removeTask(i)
        popped = []
        while len(s):
            popped += s.popTask(7)
        self.assertEqual(sorted(popped), list(range(1, count, 2)))
        # A scan of the whole list per call would need far longer than this.
        self.assertLess(time.perf_counter() - start, 3)


class TestLazyHeap(SharedRules, unittest.TestCase):
    kind = TaskScheduler


class TestCompactingHeap(SharedRules, unittest.TestCase):
    kind = CompactingTaskScheduler

    def assert_bound(self, s):
        self.assertLessEqual(s.stored_entries(), 2 * len(s))
        self.assertGreaterEqual(s.stored_entries(), len(s))

    def test_bound_when_one_id_is_rescheduled(self):
        s = self.build(("keep", 0))
        for t in range(1000):
            s.addTask("a", t)
            self.assert_bound(s)
        self.assertEqual(s.popTask(3), ["keep", "a"])

    def test_bound_after_removals(self):
        s = self.build(*((i, i) for i in range(100)))
        for i in range(99, -1, -1):
            s.removeTask(i)
            self.assert_bound(s)
        self.assertEqual(s.stored_entries(), 0)

    def test_bound_after_pops(self):
        # The stale records sit behind the live ones, so a pop never reaches them.
        s = self.build(*((i, i) for i in range(100)))
        for i in range(60, 100):
            s.removeTask(i)
        for _ in range(60):
            s.popTask(1)
            self.assert_bound(s)

    def test_bound_in_random_runs(self):
        rng = random.Random(5)
        s = self.build()
        for _ in range(5000):
            roll = rng.random()
            if roll < 0.5:
                s.addTask(rng.randrange(40), rng.randrange(50))
            elif roll < 0.8:
                s.removeTask(rng.randrange(40))
            else:
                s.popTask(rng.randrange(4))
            self.assert_bound(s)


class TestIndexedHeap(SharedRules, unittest.TestCase):
    kind = IndexedTaskScheduler

    def test_never_stores_an_old_record(self):
        rng = random.Random(6)
        s, slow = self.build(), SlowScheduler()
        for _ in range(3000):
            task_id = rng.randrange(30)
            if rng.random() < 0.6:
                task = (task_id, rng.randrange(50))
                s.addTask(*task)
                slow.addTask(*task)
            else:
                s.removeTask(task_id)
                slow.removeTask(task_id)
            self.assertEqual(s.stored_entries(), len(slow))


if __name__ == "__main__":
    unittest.main()

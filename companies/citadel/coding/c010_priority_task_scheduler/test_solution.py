"""Tests for c010. They import only from the module solution."""

import random
import time
import tracemalloc
import unittest

from solution import CallScheduler, StrictTaskScheduler, TaskScheduler


class BruteForce:
    """A plain list of [task_id, priority, order] that is scanned every time."""

    def __init__(self):
        self.rows = []
        self.clock = 0

    def find(self, task_id):
        for row in self.rows:
            if row[0] == task_id:
                return row
        return None

    def insert(self, task_id, priority):
        self.clock += 1
        self.rows.append([task_id, priority, self.clock])

    def delete(self, task_id):
        row = self.find(task_id)
        if row is None:
            return False
        self.rows.remove(row)
        return True

    def change_priority(self, task_id, priority):
        row = self.find(task_id)
        if row is None:
            return False
        if row[1] != priority:
            self.clock += 1
            row[1], row[2] = priority, self.clock
        return True

    def peek(self):
        if not self.rows:
            return None
        return min(self.rows, key=lambda row: (-row[1], row[2]))[0]

    def execute(self):
        best = self.peek()
        if best is not None:
            self.delete(best)
        return best


def drain(scheduler):
    """Execute every active task. The count is fixed first, so a bug cannot hang."""
    return [scheduler.execute() for _ in range(len(scheduler))]


class SchedulerCases:
    """Cases that both scheduler classes must pass."""

    make = None

    def build(self, *tasks):
        scheduler = self.make()
        for task_id, priority in tasks:
            scheduler.insert(task_id, priority)
        return scheduler

    def test_example_1_cancelled_task_is_skipped(self):
        s = self.build(("a", 5), ("b", 9), ("c", 7))
        self.assertIs(s.delete("b"), True)
        self.assertEqual([s.execute() for _ in range(3)], ["c", "a", None])

    def test_example_2_ties_and_unknown_id(self):
        s = self.build(("x", 4), ("y", 4))
        self.assertIs(s.delete("zzz"), False)
        self.assertEqual([s.execute(), s.execute()], ["x", "y"])

    def test_example_3_reused_id_after_cancel(self):
        s = self.build(("a", 9), ("b", 5))
        self.assertIs(s.delete("a"), True)
        s.insert("a", 1)
        self.assertEqual([s.execute() for _ in range(3)], ["b", "a", None])

    def test_reused_id_with_same_priority_goes_last(self):
        s = self.build(("a", 5), ("b", 5))
        s.delete("a")
        s.insert("a", 5)
        self.assertEqual([s.execute() for _ in range(3)], ["b", "a", None])

    def test_empty(self):
        s = self.make()
        self.assertIsNone(s.execute())
        self.assertIsNone(s.peek())
        self.assertEqual(len(s), 0)
        self.assertIs(s.delete("a"), False)
        self.assertIs(s.change_priority("a", 1), False)

    def test_every_task_cancelled(self):
        s = self.build(("a", 1), ("b", 2), ("c", 3))
        for task_id in "abc":
            self.assertIs(s.delete(task_id), True)
        self.assertEqual(len(s), 0)
        self.assertIsNone(s.peek())
        self.assertIsNone(s.execute())
        s.insert("d", 0)
        self.assertEqual(s.execute(), "d")

    def test_delete_twice_and_delete_after_execute(self):
        s = self.build(("a", 1), ("b", 2))
        self.assertEqual(s.execute(), "b")
        self.assertIs(s.delete("b"), False)
        self.assertIs(s.delete("a"), True)
        self.assertIs(s.delete("a"), False)

    def test_reinsert_after_execute(self):
        s = self.build(("a", 1))
        self.assertEqual(s.execute(), "a")
        s.insert("a", 3)
        self.assertEqual([s.execute(), s.execute()], ["a", None])

    def test_zero_and_negative_priorities(self):
        s = self.build(("low", -3), ("zero", 0), ("high", 2), ("lower", -10))
        self.assertEqual(drain(s), ["high", "zero", "low", "lower"])

    def test_many_ties_keep_insertion_order(self):
        s = self.build(*[(i, 7) for i in range(50)])
        self.assertEqual(drain(s), list(range(50)))

    def test_ids_of_mixed_types_with_equal_priority(self):
        s = self.build(("a", 1), (0, 1), ((2, "t"), 1), ("", 1))
        self.assertEqual(
            [s.execute() for _ in range(5)], ["a", 0, (2, "t"), "", None]
        )

    def test_duplicate_insert_is_rejected_and_changes_nothing(self):
        s = self.build(("a", 1), ("b", 2))
        with self.assertRaises(ValueError):
            s.insert("a", 9)
        self.assertEqual(len(s), 2)
        self.assertEqual([s.execute() for _ in range(3)], ["b", "a", None])

    def test_bad_input(self):
        s = self.build(("a", 1))
        with self.assertRaises(ValueError):
            s.insert(None, 1)
        for bad in (True, 1.5, float("nan"), "3", None):
            with self.assertRaises(ValueError):
                s.insert("b", bad)
            with self.assertRaises(ValueError):
                s.change_priority("a", bad)
        self.assertEqual([s.execute(), s.execute()], ["a", None])

    def test_peek_keeps_the_task_and_skips_cancelled(self):
        s = self.build(("a", 1), ("b", 2))
        self.assertEqual([s.peek(), s.peek()], ["b", "b"])
        s.delete("b")
        self.assertEqual(s.peek(), "a")
        self.assertEqual(len(s), 1)

    def test_change_priority_up_and_down(self):
        s = self.build(("a", 1), ("b", 5), ("c", 3))
        self.assertIs(s.change_priority("a", 9), True)
        self.assertIs(s.change_priority("b", 0), True)
        self.assertEqual(len(s), 3)
        self.assertEqual([s.execute() for _ in range(4)], ["a", "c", "b", None])

    def test_change_priority_tie_rule(self):
        s = self.build(("a", 1), ("b", 5), ("c", 5))
        s.change_priority("a", 5)
        s.change_priority("b", 5)  # The same value keeps the place of b.
        self.assertEqual(drain(s), ["b", "c", "a"])

    def test_change_priority_away_and_back(self):
        s = self.build(("a", 5), ("b", 5))
        s.change_priority("a", 1)
        s.change_priority("a", 5)
        self.assertEqual([s.execute() for _ in range(3)], ["b", "a", None])

    def test_delete_after_change_priority(self):
        s = self.build(("a", 5), ("b", 3))
        s.change_priority("a", 8)
        self.assertIs(s.delete("a"), True)
        self.assertEqual([s.execute(), s.execute()], ["b", None])

    def test_equal_ids_are_one_task(self):
        s = self.build((1, 5))
        with self.assertRaises(ValueError):
            s.insert(1.0, 9)
        self.assertIs(s.delete(1.0), True)
        self.assertIsNone(s.execute())

    def test_same_id_cancelled_many_times(self):
        # Every old entry of "a" outranks its live one.
        s = self.build(("b", 50))
        for priority in range(300, 0, -1):
            s.insert("a", priority)
            if priority > 1:
                self.assertIs(s.delete("a"), True)
        self.assertEqual([s.execute() for _ in range(3)], ["b", "a", None])

    def test_cancel_most_of_a_large_heap_then_drain(self):
        # The cancels cross every rebuild limit, one task at a time.
        s = self.build(*[(i, i % 10) for i in range(500)])
        for i in range(500):
            if i % 25:
                s.delete(i)
                self.assertEqual(len(s), 500 - (i + 1) + (i // 25 + 1))
        expected = sorted(range(0, 500, 25), key=lambda i: (-(i % 10), i))
        self.assertEqual(drain(s), expected)

    def test_huge_priorities(self):
        big = 10**30
        s = self.build(("a", big), ("b", big + 1), ("c", -big))
        self.assertEqual(drain(s), ["b", "a", "c"])

    def test_random_against_brute_force(self):
        rng = random.Random(10)
        for round_number in range(120):
            s, brute = self.make(), BruteForce()
            ids = range(rng.choice([3, 12, 150]))
            top = rng.choice([1, 5, 1000])
            for _ in range(250):
                action = rng.random()
                task_id = rng.choice(ids)
                priority = rng.randint(-top, top)
                if action < 0.40:
                    if brute.find(task_id) is None:
                        s.insert(task_id, priority)
                        brute.insert(task_id, priority)
                    else:
                        with self.assertRaises(ValueError):
                            s.insert(task_id, priority)
                elif action < 0.60:
                    self.assertIs(s.delete(task_id), brute.delete(task_id))
                elif action < 0.80:
                    self.assertIs(
                        s.change_priority(task_id, priority),
                        brute.change_priority(task_id, priority),
                    )
                elif action < 0.90:
                    self.assertEqual(s.peek(), brute.peek())
                else:
                    self.assertEqual(s.execute(), brute.execute())
                self.assertEqual(len(s), len(brute.rows))
            while brute.rows:
                self.assertEqual(s.execute(), brute.execute(), round_number)
            self.assertIsNone(s.execute())

    def test_large_input_is_fast(self):
        n = 40_000
        rng = random.Random(3)
        priorities = [rng.randint(0, 1000) for _ in range(n)]
        started = time.perf_counter()
        s = self.build(*enumerate(priorities))
        for task_id in range(0, n, 2):
            s.delete(task_id)
        result = drain(s)
        elapsed = time.perf_counter() - started
        expected = sorted(range(1, n, 2), key=lambda i: (-priorities[i], i))
        self.assertEqual(result, expected)
        self.assertLess(elapsed, 4.0)

    def check_memory(self, step):
        """Run step many times next to 50 waiting tasks and bound the growth."""
        s = self.build(*[(i, 100) for i in range(50)])
        tracemalloc.start()
        try:
            before = tracemalloc.get_traced_memory()[0]
            for i in range(20_000):
                step(s, i)
            grown = tracemalloc.get_traced_memory()[0] - before
        finally:
            tracemalloc.stop()
        self.assertLess(grown, 300_000)
        self.assertEqual(sorted(drain(s)), list(range(50)))

    def test_memory_stays_small_when_most_tasks_are_cancelled(self):
        def step(s, i):
            s.insert(1000 + i, 1)
            s.delete(1000 + i)

        self.check_memory(step)

    def test_memory_stays_small_when_priorities_change_often(self):
        self.check_memory(lambda s, i: s.change_priority(i % 50, 50 - i // 50 % 2))


class TaskSchedulerTest(SchedulerCases, unittest.TestCase):
    make = TaskScheduler


class StrictTaskSchedulerTest(SchedulerCases, unittest.TestCase):
    make = StrictTaskScheduler


class CallSchedulerTest(unittest.TestCase):
    def test_priority_policy_passes_arguments(self):
        s = CallScheduler("priority")
        self.assertEqual(s.add(pow, 2, 5, priority=1), 1)
        self.assertEqual(s.add(max, 4, 9, 7, priority=3), 2)
        self.assertEqual(s.add(len, "abc", priority=3), 3)
        self.assertEqual(len(s), 3)
        self.assertEqual(
            [s.run_next() for _ in range(4)], [(2, 9), (3, 3), (1, 32), None]
        )

    def test_fifo_policy_ignores_priority(self):
        s = CallScheduler("fifo")
        for value, priority in ((1, 0), (2, 9), (3, 5)):
            s.add(abs, value, priority=priority, run_at=-value)
        self.assertEqual([s.run_next()[1] for _ in range(3)], [1, 2, 3])

    def test_time_policy_boundary_and_ties(self):
        s = CallScheduler("time")
        s.add(abs, 1, run_at=10)
        s.add(abs, 2, run_at=5, priority=-4)
        s.add(abs, 3, run_at=5, priority=99)
        self.assertIsNone(s.run_next(4))
        self.assertEqual(len(s), 3)
        self.assertEqual(s.run_next(5), (2, 2))
        self.assertEqual(s.run_next(5), (3, 3))
        self.assertIsNone(s.run_next(9))
        self.assertEqual(s.run_next(100), (1, 1))
        self.assertIsNone(s.run_next(100))

    def test_time_policy_accepts_negative_times(self):
        s = CallScheduler("time")
        s.add(abs, 1, run_at=0)
        s.add(abs, 2, run_at=-7)
        self.assertIsNone(s.run_next(-8))
        self.assertEqual(s.run_next(-7), (2, 2))
        self.assertIsNone(s.run_next(-1))
        self.assertEqual(s.run_next(), (1, 1))

    def test_running_call_can_cancel_others_but_not_itself(self):
        s = CallScheduler("fifo")
        s.add(lambda: (s.cancel(1), s.cancel(2)))
        s.add(abs, -2)
        self.assertEqual(s.run_next(), (1, (False, True)))
        self.assertIsNone(s.run_next())

    def test_cancel(self):
        for policy in ("priority", "fifo", "time"):
            s = CallScheduler(policy)
            first, second = s.add(abs, -1), s.add(abs, -2)
            self.assertIs(s.cancel(first), True)
            self.assertIs(s.cancel(first), False)
            self.assertIs(s.cancel(77), False)
            self.assertEqual(len(s), 1)
            self.assertEqual(s.run_next(), (second, 2))
            self.assertIs(s.cancel(second), False)
            self.assertIsNone(s.run_next())

    def test_result_none_differs_from_empty(self):
        s = CallScheduler()
        s.add(lambda: None)
        self.assertEqual(s.run_next(), (1, None))
        self.assertIsNone(s.run_next())

    def test_failing_call_is_removed(self):
        s = CallScheduler()
        s.add(int, "not a number", priority=2)
        s.add(abs, -6)
        with self.assertRaises(ValueError):
            s.run_next()
        self.assertEqual(len(s), 1)
        self.assertEqual(s.run_next(), (2, 6))

    def test_call_can_add_another_call(self):
        s = CallScheduler()
        s.add(lambda: s.add(abs, -8, priority=5))
        self.assertEqual(s.run_next(), (1, 2))
        self.assertEqual(s.run_next(), (2, 8))

    def test_bad_input(self):
        for policy in ("lifo", "", None):
            with self.assertRaises(ValueError):
                CallScheduler(policy)
        s = CallScheduler()
        with self.assertRaises(ValueError):
            s.add("not callable")
        with self.assertRaises(ValueError):
            s.add(abs, 1, priority=1.5)
        with self.assertRaises(ValueError):
            s.add(abs, 1, run_at="soon")
        with self.assertRaises(ValueError):
            s.run_next(now=0.5)
        self.assertEqual(len(s), 0)


if __name__ == "__main__":
    unittest.main()

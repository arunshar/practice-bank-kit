"""Tests for f028. Run with: practicebank test f028 --target solution"""

import random
import time
import unittest

from solution import CompactTaskExecutor, TaskExecutor, TaskRunner


class BruteForce:
    """Keep a plain list and scan all of it on every execute call."""

    def __init__(self, larger_first=True, earlier_first=True):
        self.larger_first = larger_first
        self.earlier_first = earlier_first
        self.requests = []
        self.done = set()

    def addTask(self, task_id, priority, timestamp):
        self.requests.append((task_id, priority, timestamp))

    def goes_before(self, a, b):
        if a[1] != b[1]:
            return (a[1] > b[1]) == self.larger_first
        if a[2] != b[2]:
            return (a[2] < b[2]) == self.earlier_first
        return False  # The request that was added first stays ahead.

    def executeTask(self):
        best = None
        for request in self.requests:
            if request[0] in self.done:
                continue
            if best is None or self.goes_before(request, best):
                best = request
        if best is None:
            return None
        self.done.add(best[0])
        return best[0]

    def waiting(self):
        return len({r[0] for r in self.requests} - self.done)


def drain(executor):
    order = []
    while (task_id := executor.executeTask()) is not None:
        order.append(task_id)
    return order


def fill(executor, requests):
    for request in requests:
        executor.addTask(*request)
    return executor


class SharedCases:
    """Cases that both executors must pass."""

    make = None

    def test_example_1_duplicate_next_to_competitor(self):
        ex = fill(self.make(), [("a", 5, 10), ("b", 7, 20), ("a", 9, 30)])
        self.assertEqual([ex.executeTask() for _ in range(3)], ["a", "b", None])

    def test_example_2_ties(self):
        ex = fill(self.make(), [("x", 4, 50), ("y", 4, 40), ("z", 4, 40)])
        self.assertEqual(drain(ex), ["y", "z", "x"])

    def test_example_3_add_after_execution(self):
        ex = self.make()
        self.assertIsNone(ex.executeTask())
        ex.addTask("a", 1, 1)
        self.assertEqual(ex.executeTask(), "a")
        ex.addTask("a", 100, 2)
        ex.addTask("b", 1, 3)
        self.assertEqual(ex.executeTask(), "b")
        self.assertIsNone(ex.executeTask())
        self.assertIsNone(ex.executeTask())

    def test_full_tie_uses_insertion_order_not_id(self):
        ex = fill(self.make(), [(i, 0, 0) for i in (3, 1, 2, 9, 0)])
        self.assertEqual(drain(ex), [3, 1, 2, 9, 0])

    def test_tied_ids_that_cannot_be_compared(self):
        ids = ["a", 1, (2, 3), frozenset({4})]
        ex = fill(self.make(), [(i, 1, 1) for i in ids])
        self.assertEqual(drain(ex), ids)

    def test_identical_repeat_keeps_first_place(self):
        ex = fill(self.make(), [("a", 1, 1), ("b", 1, 1), ("a", 1, 1)])
        self.assertEqual(drain(ex), ["a", "b"])

    def test_earlier_timestamp_of_repeat_wins(self):
        ex = fill(self.make(), [("a", 1, 9), ("b", 1, 5), ("a", 1, 2)])
        self.assertEqual(drain(ex), ["a", "b"])

    def test_weaker_repeat_does_not_hurt(self):
        ex = fill(self.make(), [("a", 9, 1), ("b", 5, 1), ("a", 1, 0)])
        self.assertEqual(drain(ex), ["a", "b"])

    def test_zero_negative_and_falsy_values(self):
        ex = fill(self.make(), [(0, -5, -1), ("", 0, 0), (7, -5, -2)])
        self.assertEqual(drain(ex), ["", 7, 0])

    def test_large_integers_keep_precision(self):
        ex = fill(self.make(), [("low", 2**60, 0), ("high", 2**60 + 1, 0)])
        self.assertEqual(drain(ex), ["high", "low"])

    def test_bad_input_changes_nothing(self):
        ex = self.make()
        bad = [
            (None, 1, 1), ("a", True, 1), ("a", 1, False), ("a", 1.0, 1),
            ("a", 1, 1.5), ("a", "1", 1), ("a", 1, None), ("a", None, 1),
        ]
        for request in bad:
            with self.subTest(request=request), self.assertRaises(ValueError):
                ex.addTask(*request)
        with self.assertRaises(TypeError):
            ex.addTask(["a"], 1, 1)
        self.assertIsNone(ex.executeTask())

    def test_random_against_brute_force(self):
        rng = random.Random(28)
        for _ in range(400):
            ex, brute = self.make(), BruteForce()
            for _ in range(rng.randint(1, 60)):
                if rng.random() < 0.65:
                    request = (rng.randint(0, 12), rng.randint(-3, 3), rng.randint(-3, 3))
                    ex.addTask(*request)
                    brute.addTask(*request)
                else:
                    self.assertEqual(ex.executeTask(), brute.executeTask())
                if hasattr(ex, "recordCount"):
                    self.assertEqual(ex.recordCount(), brute.waiting())
            self.assertEqual(drain(ex), drain(brute))

    def test_long_run_of_skipped_requests(self):
        # One call must pass thousands of stale requests without recursion.
        ex = fill(self.make(), [("hot", i, 0) for i in range(5000)])
        ex.addTask("cold", -1, 0)
        self.assertEqual([ex.executeTask() for _ in range(3)], ["hot", "cold", None])

    def test_ids_that_look_alike_stay_separate(self):
        ids = ["1", 1, "\u0661", " 1"]  # the third is a non-ASCII digit
        ex = fill(self.make(), [(i, 0, -k) for k, i in enumerate(ids)])
        self.assertEqual(drain(ex), ids[::-1])

    def test_equal_ids_of_different_types_run_once(self):
        ex = fill(self.make(), [(1, 5, 0), (1.0, 4, 0), (True, 3, 0)])
        self.assertEqual(drain(ex), [1])

    def test_speed(self):
        rng = random.Random(1)
        requests = [
            (rng.randrange(50_000), rng.randrange(1000), rng.randrange(1000))
            for _ in range(100_000)
        ]
        start = time.perf_counter()
        order = drain(fill(self.make(), requests))
        self.assertLess(time.perf_counter() - start, 4.0)
        self.assertEqual(len(order), len({r[0] for r in requests}))


class TaskExecutorTest(SharedCases, unittest.TestCase):
    make = TaskExecutor

    def test_each_direction(self):
        requests = [("a", 1, 1), ("b", 1, 2), ("c", 2, 1), ("d", 2, 2), ("e", 2, 2)]
        expected = {
            (True, True): ["c", "d", "e", "a", "b"],
            (True, False): ["d", "e", "c", "b", "a"],
            (False, True): ["a", "b", "c", "d", "e"],
            (False, False): ["b", "a", "d", "e", "c"],
        }
        for (larger, earlier), order in expected.items():
            with self.subTest(larger=larger, earlier=earlier):
                ex = TaskExecutor(larger_first=larger, earlier_first=earlier)
                self.assertEqual(drain(fill(ex, requests)), order)

    def test_random_directions_against_brute_force(self):
        rng = random.Random(82)
        for _ in range(200):
            larger, earlier = rng.random() < 0.5, rng.random() < 0.5
            requests = [
                (rng.randint(0, 9), rng.randint(0, 3), rng.randint(0, 3))
                for _ in range(rng.randint(0, 30))
            ]
            ex = TaskExecutor(larger_first=larger, earlier_first=earlier)
            brute = BruteForce(larger, earlier)
            self.assertEqual(drain(fill(ex, requests)), drain(fill(brute, requests)))


class CompactTaskExecutorTest(SharedCases, unittest.TestCase):
    make = CompactTaskExecutor

    def test_record_count_with_many_repeats(self):
        ex = CompactTaskExecutor()
        self.assertEqual(ex.recordCount(), 0)
        for i in range(1000):
            ex.addTask("hot", i, i)
            ex.addTask("cold", -i, i)
        self.assertEqual(ex.recordCount(), 2)
        self.assertEqual(ex.executeTask(), "hot")
        ex.addTask("hot", 5, 5)
        self.assertEqual(ex.recordCount(), 1)
        self.assertEqual(ex.executeTask(), "cold")
        self.assertEqual(ex.recordCount(), 0)


class TaskRunnerTest(unittest.TestCase):
    def make(self, failures, consume):
        """Return a runner whose work fails failures[task_id] times, and its log."""
        left, log = dict(failures), []

        def work(task_id):
            log.append(task_id)
            if left.get(task_id, 0) > 0:
                left[task_id] -= 1
                raise OSError(task_id)
            return f"done {task_id}"

        return TaskRunner(work, consume), log

    def test_success_runs_each_id_once(self):
        for consume in (True, False):
            with self.subTest(consume=consume):
                runner, log = self.make({}, consume)
                fill(runner, [("a", 5, 10), ("b", 7, 20), ("a", 9, 30)])
                self.assertEqual(runner.runTask(), ("a", "done a"))
                runner.addTask("a", 99, 0)
                self.assertEqual(runner.runTask(), ("b", "done b"))
                self.assertIsNone(runner.runTask())
                self.assertEqual(log, ["a", "b"])

    def test_failure_uses_up_the_id(self):
        runner, log = self.make({"a": 1}, True)
        fill(runner, [("a", 9, 1), ("a", 5, 1), ("b", 1, 1)])
        with self.assertRaises(OSError):
            runner.runTask()
        runner.addTask("a", 100, 1)
        self.assertEqual(runner.runTask(), ("b", "done b"))
        self.assertIsNone(runner.runTask())
        self.assertEqual(log, ["a", "b"])

    def test_failure_keeps_the_id_for_other_requests(self):
        runner, log = self.make({"a": 1}, False)
        fill(runner, [("a", 9, 1), ("b", 7, 1), ("a", 5, 1), ("a", 4, 1)])
        with self.assertRaises(OSError):
            runner.runTask()
        self.assertEqual(runner.runTask(), ("b", "done b"))
        self.assertEqual(runner.runTask(), ("a", "done a"))
        self.assertIsNone(runner.runTask())
        self.assertEqual(log, ["a", "b", "a"])

    def test_failed_request_is_not_kept(self):
        runner, log = self.make({"a": 5}, False)
        runner.addTask("a", 1, 1)
        with self.assertRaises(OSError):
            runner.runTask()
        self.assertIsNone(runner.runTask())
        runner.addTask("a", 1, 1)
        with self.assertRaises(OSError):
            runner.runTask()
        self.assertEqual(log, ["a", "a"])

    def test_result_may_be_none(self):
        runner = TaskRunner(lambda task_id: None, True)
        runner.addTask("a", 1, 1)
        self.assertEqual(runner.runTask(), ("a", None))
        self.assertIsNone(runner.runTask())

    def test_calls_from_inside_work(self):
        def work(task_id):
            runner.addTask("child", 1, 1)
            if task_id == "bad":
                runner.runTask()
            return task_id

        runner = TaskRunner(work, True)
        runner.addTask("bad", 9, 1)
        with self.assertRaises(RuntimeError):
            runner.runTask()
        self.assertEqual(runner.runTask(), ("child", "child"))
        self.assertIsNone(runner.runTask())

    def test_bad_input(self):
        runner, _ = self.make({}, True)
        for request in [(None, 1, 1), ("a", True, 1), ("a", 1, 2.0)]:
            with self.subTest(request=request), self.assertRaises(ValueError):
                runner.addTask(*request)
        with self.assertRaises(TypeError):
            runner.addTask({}, 1, 1)
        self.assertIsNone(runner.runTask())


if __name__ == "__main__":
    unittest.main()

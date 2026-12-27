"""Tests for c025. Every wait has a time limit, so a deadlock fails and does not hang."""
import random
import sys
import threading
import time
import unittest
import weakref
from unittest import mock

from solution import PriorityTaskScheduler, TaskScheduler, TimedTaskScheduler

LIMIT = 5.0  # seconds before a blocked call counts as a deadlock


def add(a, b):
    return a + b


def in_thread(fn, *args):
    thread = threading.Thread(target=fn, args=args, daemon=True)
    thread.start()
    return thread


class SchedulerCase(unittest.TestCase):
    def limited(self, fn):
        """Run fn in its own thread. Fail when it does not return, and pass on its error."""
        errors = []

        def run():
            try:
                fn()
            except BaseException as error:
                errors.append(error)

        thread = in_thread(run)
        thread.join(LIMIT)
        self.assertFalse(thread.is_alive(), "the call did not return")
        if errors:
            raise errors[0]

    def close(self, scheduler):
        self.limited(scheduler.shutdown)

    def hold_worker(self, scheduler):
        """Occupy one worker. Return the event that frees it."""
        started, release = threading.Event(), threading.Event()

        def block():
            started.set()
            release.wait(LIMIT)

        scheduler.submit(block)
        self.assertTrue(started.wait(LIMIT))
        self.addCleanup(release.set)
        return release


class BaseProblem(SchedulerCase):
    def test_source_example(self):
        effects = []
        scheduler = TaskScheduler(2)
        f1 = scheduler.submit(lambda a, b: a + b, 3, 4)
        f2 = scheduler.submit(lambda: effects.append("ran"))
        self.assertEqual(f1.result(LIMIT), 7)
        self.assertIsNone(f2.result(LIMIT))
        self.assertEqual(effects, ["ran"])
        self.close(scheduler)

    def test_example_error_reaches_only_its_caller(self):
        scheduler = TaskScheduler(1)
        bad = scheduler.submit(int, "x7")
        good = scheduler.submit(int, "7")
        with self.assertRaises(ValueError):
            bad.result(LIMIT)
        self.assertEqual(good.result(LIMIT), 7)
        self.close(scheduler)

    def test_example_shutdown_finishes_waiting_work(self):
        scheduler = TaskScheduler(1)
        release = self.hold_worker(scheduler)
        done = []
        handles = [scheduler.submit(done.append, i) for i in range(3)]
        closer = in_thread(scheduler.shutdown)
        closer.join(0.05)
        self.assertTrue(closer.is_alive())
        self.assertEqual(done, [])
        release.set()
        closer.join(LIMIT)
        self.assertFalse(closer.is_alive())
        self.assertEqual(done, [0, 1, 2])
        self.assertTrue(all(h.done() for h in handles))
        with self.assertRaises(RuntimeError):
            scheduler.submit(add, 1, 2)

    def test_keyword_arguments(self):
        scheduler = TaskScheduler(1)
        # Names such as fn and self must stay free for the caller's own function.
        handle = scheduler.submit(lambda *a, **k: (a, k), 1, fn=2, self=3)
        self.assertEqual(handle.result(LIMIT), ((1,), {"fn": 2, "self": 3}))
        self.close(scheduler)

    def test_mutable_argument_is_shared(self):
        scheduler = TaskScheduler(1)
        items = [1]
        scheduler.submit(items.append, 2).result(LIMIT)
        self.assertEqual(items, [1, 2])
        self.close(scheduler)

    def test_result_that_is_an_exception_object_is_returned(self):
        scheduler = TaskScheduler(1)
        error = KeyError("value")
        self.assertIs(scheduler.submit(lambda: error).result(LIMIT), error)
        self.close(scheduler)

    def test_system_exit_does_not_kill_the_worker(self):
        scheduler = TaskScheduler(1)
        bad = scheduler.submit(sys.exit, 3)
        good = scheduler.submit(add, 1, 1)
        with self.assertRaises(SystemExit):
            bad.result(LIMIT)
        self.assertEqual(good.result(LIMIT), 2)
        self.close(scheduler)

    def test_other_unusual_exceptions_reach_the_caller(self):
        scheduler = TaskScheduler(1)
        for kind in (KeyboardInterrupt, StopIteration, GeneratorExit):
            with self.subTest(kind=kind.__name__):
                error = kind("raised by the task")

                def fail():
                    raise error

                handle = scheduler.submit(fail)
                for _ in range(2):  # every read raises the same error
                    with self.assertRaises(kind) as caught:
                        handle.result(LIMIT)
                    self.assertIs(caught.exception, error)
        self.assertEqual(scheduler.submit(add, 1, 1).result(LIMIT), 2)
        self.close(scheduler)

    def test_idle_worker_does_not_keep_old_arguments_alive(self):
        class Payload:
            pass

        scheduler = TaskScheduler(1)
        payload = Payload()
        watcher = weakref.ref(payload)
        scheduler.submit(id, payload).result(LIMIT)
        del payload
        end = time.monotonic() + LIMIT
        while watcher() is not None and time.monotonic() < end:
            time.sleep(0.001)
        self.assertIsNone(watcher())
        self.close(scheduler)

    def test_wrong_arguments_fail_in_the_handle(self):
        scheduler = TaskScheduler(1)
        with self.assertRaises(TypeError):
            scheduler.submit(add, 1).result(LIMIT)
        self.close(scheduler)

    def test_result_timeout_done_and_repeat(self):
        scheduler = TaskScheduler(1)
        release = self.hold_worker(scheduler)
        handle = scheduler.submit(add, 2, 3)
        self.assertFalse(handle.done())
        with self.assertRaises(TimeoutError):
            handle.result(0.01)
        with self.assertRaises(TimeoutError):
            handle.result(0)
        release.set()
        self.assertEqual(handle.result(LIMIT), 5)
        self.assertEqual(handle.result(0), 5)
        self.assertTrue(handle.done())
        self.close(scheduler)

    def test_worker_count_validation(self):
        for bad in (0, -1, True, 2.0, "2", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                TaskScheduler(bad)

    def test_not_callable(self):
        scheduler = TaskScheduler(1)
        with self.assertRaises(TypeError):
            scheduler.submit(7)
        self.assertEqual(scheduler.submit(add, 1, 2).result(LIMIT), 3)
        self.close(scheduler)

    def test_shutdown_when_idle_repeated_and_joined(self):
        before = threading.active_count()
        scheduler = TaskScheduler(4)
        self.assertEqual(threading.active_count(), before + 4)
        time.sleep(0.02)  # let the workers go to sleep
        self.close(scheduler)
        self.assertEqual(threading.active_count(), before)
        self.close(scheduler)

    def test_context_manager_drains_and_keeps_the_exception(self):
        done = []
        scheduler = TaskScheduler(2)

        def body():
            with scheduler as entered:
                self.assertIs(entered, scheduler)
                for i in range(20):
                    scheduler.submit(done.append, i)
                raise KeyError("from the body")

        with self.assertRaises(KeyError):
            self.limited(body)
        self.assertEqual(sorted(done), list(range(20)))
        with self.assertRaises(RuntimeError):
            scheduler.submit(add, 1, 2)

    def test_arrival_order_with_one_worker(self):
        scheduler = TaskScheduler(1)
        release = self.hold_worker(scheduler)
        order = []
        for i in range(200):
            scheduler.submit(order.append, i)
        release.set()
        self.close(scheduler)
        self.assertEqual(order, list(range(200)))

    def test_tasks_overlap(self):
        # Each task waits for the other two, so all three must run at the same time.
        scheduler = TaskScheduler(3)
        barrier = threading.Barrier(3)
        handles = [scheduler.submit(barrier.wait, LIMIT) for _ in range(3)]
        self.assertEqual(sorted(h.result(LIMIT) for h in handles), [0, 1, 2])
        self.close(scheduler)

    def test_task_may_submit(self):
        scheduler = TaskScheduler(1)
        outer = scheduler.submit(lambda: scheduler.submit(add, 20, 22))
        self.assertEqual(outer.result(LIMIT).result(LIMIT), 42)
        self.close(scheduler)

    def test_submit_from_a_task_during_shutdown_is_rejected(self):
        scheduler = TaskScheduler(1)
        release = self.hold_worker(scheduler)
        late = scheduler.submit(lambda: scheduler.submit(add, 1, 2))
        closer = in_thread(scheduler.shutdown)
        # Wait until the shutdown has taken effect.
        end = time.monotonic() + LIMIT
        accepted = 0
        while time.monotonic() < end:
            try:
                scheduler.submit(add, 0, 0)
                accepted += 1
                time.sleep(0.001)
            except RuntimeError:
                break
        release.set()
        closer.join(LIMIT)
        self.assertFalse(closer.is_alive())
        with self.assertRaises(RuntimeError):
            late.result(LIMIT)

    def test_shutdown_from_own_task_is_refused(self):
        scheduler = TaskScheduler(2)
        with self.assertRaises(RuntimeError):
            scheduler.submit(scheduler.shutdown).result(LIMIT)
        self.assertEqual(scheduler.submit(add, 1, 2).result(LIMIT), 3)
        self.close(scheduler)

    def test_every_concurrent_shutdown_waits(self):
        scheduler = TaskScheduler(2)
        release = self.hold_worker(scheduler)
        closers = [in_thread(scheduler.shutdown) for _ in range(3)]
        for closer in closers:
            closer.join(0.05)
            self.assertTrue(closer.is_alive(), "shutdown returned before the work ended")
        release.set()
        for closer in closers:
            closer.join(LIMIT)
            self.assertFalse(closer.is_alive())

    def test_idle_workers_do_not_burn_cpu(self):
        for kind in (TaskScheduler, PriorityTaskScheduler, TimedTaskScheduler):
            with self.subTest(kind=kind.__name__):
                scheduler = kind(4)
                if kind is TimedTaskScheduler:
                    scheduler.submit_at(time.monotonic() + 0.35, add, 1, 2)
                time.sleep(0.02)
                start = time.process_time()
                time.sleep(0.25)
                self.assertLess(time.process_time() - start, 0.1)
                self.close(scheduler)

    def test_failed_thread_start_leaks_no_worker(self):
        before = threading.active_count()
        real_start = threading.Thread.start
        calls = []

        def flaky(thread):
            if threading.current_thread() is threading.main_thread():
                return real_start(thread)  # the helper thread of this test
            calls.append(thread)
            if len(calls) == 3:
                raise RuntimeError("no more threads")
            real_start(thread)

        with mock.patch.object(threading.Thread, "start", flaky):
            with self.assertRaisesRegex(RuntimeError, "no more threads"):
                self.limited(lambda: TaskScheduler(4))
        end = time.monotonic() + LIMIT
        while threading.active_count() > before and time.monotonic() < end:
            time.sleep(0.005)
        self.assertEqual(threading.active_count(), before)

    def test_race_between_submit_and_shutdown(self):
        old = sys.getswitchinterval()
        sys.setswitchinterval(1e-5)
        self.addCleanup(sys.setswitchinterval, old)
        for trial in range(25):
            scheduler = TaskScheduler(3)
            ran, accepted, rejected = [], [], []
            start = threading.Barrier(5)

            def producer(base):
                start.wait(LIMIT)
                for i in range(200):
                    try:
                        accepted.append((base + i, scheduler.submit(ran.append, base + i)))
                    except RuntimeError:
                        rejected.append(base + i)

            producers = [in_thread(producer, 1000 * k) for k in range(4)]
            start.wait(LIMIT)
            time.sleep(0.0005 * (trial % 5))
            self.close(scheduler)
            for thread in producers:
                thread.join(LIMIT)
                self.assertFalse(thread.is_alive())
            self.assertEqual(len(accepted) + len(rejected), 800)
            self.assertTrue(all(handle.done() for _, handle in accepted))
            self.assertEqual(sorted(ran), sorted(i for i, _ in accepted))

    def test_random_against_direct_calls(self):
        rng = random.Random(25)

        def divide(a, b, *, shift=0):
            return a // b + shift

        for _ in range(40):
            scheduler = TaskScheduler(rng.randint(1, 5))
            expected, handles = [], []
            for _ in range(rng.randint(0, 60)):
                a, b, shift = rng.randint(-9, 9), rng.randint(-2, 2), rng.randint(0, 3)
                try:
                    expected.append(divide(a, b, shift=shift))
                except ZeroDivisionError:
                    expected.append("error")
                handles.append(scheduler.submit(divide, a, b, shift=shift))
            actual = []
            for handle in handles:
                try:
                    actual.append(handle.result(LIMIT))
                except ZeroDivisionError:
                    actual.append("error")
            self.assertEqual(actual, expected)
            self.close(scheduler)


class PriorityVariant(SchedulerCase):
    def run_order(self, priorities):
        scheduler = PriorityTaskScheduler(1)
        release = self.hold_worker(scheduler)
        order = []
        for i, priority in enumerate(priorities):
            if priority is None:
                scheduler.submit(order.append, i)
            else:
                scheduler.submit_with_priority(priority, order.append, i)
        release.set()
        self.close(scheduler)
        return order

    def test_example(self):
        self.assertEqual(self.run_order([1, 5, 5, -2, None]), [1, 2, 0, 4, 3])

    def test_random_against_repeated_scan(self):
        rng = random.Random(7)
        for _ in range(60):
            priorities = [rng.choice([None, -2, -1, 0, 1, 2, 10**20])
                          for _ in range(rng.randint(0, 40))]
            left, expected = list(range(len(priorities))), []
            while left:  # max returns the first of equal items, so ties keep arrival order
                best = max(left, key=lambda i: priorities[i] or 0)
                left.remove(best)
                expected.append(best)
            self.assertEqual(self.run_order(priorities), expected)

    def test_result_and_validation(self):
        scheduler = PriorityTaskScheduler(2)
        self.assertEqual(scheduler.submit_with_priority(3, add, 3, 4).result(LIMIT), 7)
        for bad in (True, 1.5, "1", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                scheduler.submit_with_priority(bad, add, 1, 2)
        with self.assertRaises(TypeError):
            scheduler.submit_with_priority(1, None)
        self.close(scheduler)
        with self.assertRaises(RuntimeError):
            scheduler.submit_with_priority(1, add, 1, 2)


class TimedVariant(SchedulerCase):
    def test_example_order_by_time(self):
        scheduler = TimedTaskScheduler(1)
        release = self.hold_worker(scheduler)
        base = time.monotonic()
        order = []
        for name, offset in (("a", 0.03), ("b", 0.01), ("c", 0.03), ("d", -1.0)):
            scheduler.submit_at(base + offset, order.append, name)
        release.set()
        self.close(scheduler)
        self.assertEqual(order, ["d", "b", "a", "c"])

    def test_never_early(self):
        scheduler = TimedTaskScheduler(3)
        base = time.monotonic()
        targets = [base + 0.02 * k for k in (5, 1, 3, 2, 4, 1)]
        handles = [scheduler.submit_at(t, time.monotonic) for t in targets]
        for target, handle in zip(targets, handles):
            self.assertGreaterEqual(handle.result(LIMIT), target)
        self.close(scheduler)

    def test_never_early_when_almost_due(self):
        scheduler = TimedTaskScheduler(1)
        for step in range(60):
            target = time.monotonic() + 0.0005 * (step % 20 + 1)
            handle = scheduler.submit_at(target, time.monotonic)
            self.assertGreaterEqual(handle.result(LIMIT), target)
        self.close(scheduler)

    def test_earlier_task_wakes_a_sleeping_worker(self):
        scheduler = TimedTaskScheduler(1)
        far = scheduler.submit_at(time.monotonic() + 0.5, add, 1, 1)
        time.sleep(0.02)
        self.assertEqual(scheduler.submit(add, 2, 2).result(LIMIT), 4)
        self.assertFalse(far.done())
        self.close(scheduler)  # shutdown waits for the accepted future task
        self.assertTrue(far.done())
        self.assertEqual(far.result(0), 2)

    def test_two_tasks_due_together_overlap(self):
        scheduler = TimedTaskScheduler(2)
        time.sleep(0.02)
        barrier = threading.Barrier(2)
        when = time.monotonic() + 0.05
        handles = [scheduler.submit_at(when, barrier.wait, LIMIT) for _ in range(2)]
        self.assertEqual(sorted(h.result(LIMIT) for h in handles), [0, 1])
        self.close(scheduler)

    def check_second_task_is_watched(self):
        # One worker takes the first task and stays busy, so the other must watch the second time.
        scheduler = TimedTaskScheduler(2)
        time.sleep(0.02)  # both workers go to sleep with nothing to watch
        release = threading.Event()
        base = time.monotonic()
        first = scheduler.submit_at(base + 0.05, release.wait, LIMIT)
        time.sleep(0.01)
        second = scheduler.submit_at(base + 0.08, add, 1, 2)
        try:
            self.assertEqual(second.result(LIMIT / 5), 3)
            self.assertFalse(first.done())
        finally:
            release.set()
            self.close(scheduler)

    def test_later_task_starts_while_the_earlier_one_still_runs(self):
        self.check_second_task_is_watched()

    def test_later_task_starts_when_the_newest_sleeper_wakes_first(self):
        # CPython wakes the longest sleeper, but the language does not promise that. Here the
        # newest sleeper wakes, so both wake-ups reach the same worker.
        if not hasattr(threading.Condition(), "_waiters"):
            self.skipTest("this Python has no waiter list to reorder")

        class NewestFirst(threading.Condition):
            def notify(self, n=1):
                self._waiters.rotate(n)
                super().notify(n)

        with mock.patch.object(threading, "Condition", NewestFirst):
            self.check_second_task_is_watched()

    def test_random_against_stable_sort(self):
        rng = random.Random(11)
        for _ in range(40):
            scheduler = TimedTaskScheduler(1)
            release = self.hold_worker(scheduler)
            base = time.monotonic()
            offsets = [rng.randint(-5, 2) for _ in range(rng.randint(0, 30))]
            order = []
            for i, offset in enumerate(offsets):
                scheduler.submit_at(base + 0.001 * offset, order.append, i)
            release.set()
            self.close(scheduler)
            self.assertEqual(order, sorted(range(len(offsets)), key=lambda i: offsets[i]))

    def test_validation(self):
        scheduler = TimedTaskScheduler(1)
        for bad in (float("nan"), float("inf"), float("-inf"), 10**400, True, "1", None):
            with self.subTest(bad=str(bad)[:10]), self.assertRaises(ValueError):
                scheduler.submit_at(bad, add, 1, 2)
        self.assertEqual(scheduler.submit_at(0, add, 1, 2).result(LIMIT), 3)
        self.close(scheduler)
        with self.assertRaises(RuntimeError):
            scheduler.submit_at(0, add, 1, 2)


if __name__ == "__main__":
    unittest.main()

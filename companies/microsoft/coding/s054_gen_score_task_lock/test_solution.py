"""Tests for s054. Every blocking call runs under a deadline, so a deadlock fails the test."""

import random
import threading
import time
import unittest

from solution import (GenFailedError, MissingGenError, Task, TaskLock, TaskPool, TaskResult,
                      run_pool)

DEADLINE = 3.0
SHORT = 0.05


class Call:
    """Run a function in a daemon thread and keep its result or its exception."""

    def __init__(self, function, *args, **kwargs):
        self.value = None
        self.error = None

        def target():
            try:
                self.value = function(*args, **kwargs)
            except BaseException as error:
                self.error = error

        self.thread = threading.Thread(target=target, daemon=True)
        self.thread.start()

    def blocked(self):
        self.thread.join(SHORT)
        return self.thread.is_alive()

    def result(self):
        self.thread.join(DEADLINE)
        if self.thread.is_alive():
            raise AssertionError("deadlock: the call did not finish")
        if self.error is not None:
            raise self.error
        return self.value


def finish(function, *args, **kwargs):
    return Call(function, *args, **kwargs).result()


def nothing():
    return None


def boom():
    raise KeyError("boom")


def wait_for(event):
    if not event.wait(DEADLINE):
        raise TimeoutError("the event never came")


def run_in_task_pool(tasks, workers):
    pool = TaskPool(workers)
    for task in tasks:
        pool.submit(task)
    return pool.close()


def brute_force(specs):
    """Serial model: run every gen, then every score. specs holds (kind, id, fails)."""
    good = {task_id for kind, task_id, fails in specs if kind == "gen" and not fails}
    statuses = []
    for kind, task_id, fails in specs:
        if kind == "score" and task_id not in good:
            statuses.append("skipped")
        else:
            statuses.append("failed" if fails else "ok")
    return statuses


class TaskLockTest(unittest.TestCase):
    def test_example_1(self):
        lock = TaskLock()
        score = Call(lock.acquire, "score", 7)
        self.assertTrue(score.blocked())
        self.assertIs(finish(lock.acquire, "gen", 7), True)
        self.assertIs(finish(lock.acquire, "gen", 8), True)
        self.assertTrue(score.blocked())
        lock.release("gen", 8)
        self.assertTrue(score.blocked())
        lock.release("gen", 7)
        self.assertIs(score.result(), True)

    def test_score_after_gen_does_not_wait(self):
        lock = TaskLock()
        lock.acquire("gen", "a")
        lock.release("gen", "a")
        for timeout in (0, 0.0, 5, float("inf"), None):
            self.assertIs(finish(lock.acquire, "score", "a", timeout), True)

    def test_every_waiting_score_wakes(self):
        lock = TaskLock()
        lock.acquire("gen", 1)
        scores = [Call(lock.acquire, "score", 1) for _ in range(5)]
        self.assertTrue(all(score.blocked() for score in scores))
        lock.release("gen", 1)
        self.assertEqual([score.result() for score in scores], [True] * 5)

    def test_timeout(self):
        lock = TaskLock()
        self.assertIs(finish(lock.acquire, "score", 1, 0), False)
        lock.acquire("gen", 1)
        start = time.monotonic()
        self.assertIs(finish(lock.acquire, "score", 1, timeout=SHORT), False)
        self.assertGreaterEqual(time.monotonic() - start, SHORT * 0.9)
        with self.assertRaises(RuntimeError):  # The timed-out score never started.
            lock.release("score", 1)
        lock.release("gen", 1)
        self.assertIs(finish(lock.acquire, "score", 1, 0), True)

    def test_infinite_timeout_really_waits(self):
        lock = TaskLock()
        lock.acquire("gen", 0)
        for timeout in (float("inf"), 1e300):
            score = Call(lock.acquire, "score", 0, timeout)
            self.assertTrue(score.blocked())
            self.assertIsNone(score.error)
        lock.release("gen", 0)
        self.assertIs(score.result(), True)

    def test_failed_gen(self):
        lock = TaskLock()
        lock.acquire("gen", 1)
        waiting = [Call(lock.acquire, "score", 1) for _ in range(3)]
        self.assertTrue(waiting[0].blocked())
        lock.release("gen", 1, ok=False)
        for score in waiting:
            with self.assertRaises(GenFailedError):
                score.result()
        with self.assertRaises(GenFailedError):
            finish(lock.acquire, "score", 1, 0)
        with self.assertRaises(ValueError):
            lock.acquire("gen", 1)

    def test_bad_calls(self):
        lock = TaskLock()
        for kind in ("", "GEN", "grade", None):
            with self.assertRaises(ValueError):
                lock.acquire(kind, 1)
            with self.assertRaises(ValueError):
                lock.release(kind, 1)
        for timeout in (-1, -0.001, float("nan")):
            with self.assertRaises(ValueError):
                lock.acquire("score", 1, timeout)
        for kind in ("gen", "score"):
            with self.assertRaises(RuntimeError):
                lock.release(kind, 1)
        lock.acquire("gen", 1)
        with self.assertRaises(ValueError):
            lock.acquire("gen", 1)
        lock.release("gen", 1)
        with self.assertRaises(RuntimeError):
            lock.release("gen", 1)
        with self.assertRaises(ValueError):
            lock.acquire("gen", 1)

    def test_score_releases_are_counted(self):
        lock = TaskLock()
        lock.acquire("gen", 1)
        lock.release("gen", 1)
        lock.acquire("score", 1)
        lock.acquire("score", 1)
        lock.release("score", 1)
        lock.release("score", 1, ok=False)
        with self.assertRaises(RuntimeError):
            lock.release("score", 1)


class BothPoolsTest(unittest.TestCase):
    """Rules that run_pool and TaskPool share."""

    runners = (run_pool, run_in_task_pool)

    def each(self, tasks, workers):
        for runner in self.runners:
            with self.subTest(runner=runner.__name__, workers=workers):
                yield finish(runner, tasks, workers)

    def test_example_2_scores_first(self):
        for workers in (1, 2, 3, 8):
            tasks = [Task("score", 1, lambda: "s1"), Task("score", 2, lambda: "s2"),
                     Task("gen", 1, lambda: "g1"), Task("gen", 2, lambda: "g2")]
            for results in self.each(tasks, workers):
                self.assertEqual(results, [TaskResult("ok", v) for v in ("s1", "s2", "g1", "g2")])

    def test_example_3_failed_gen(self):
        ran = []
        tasks = [Task("gen", 1, boom), Task("score", 1, lambda: ran.append(1)),
                 Task("gen", 2, nothing), Task("score", 2, nothing)]
        for workers in (1, 4):
            for results in self.each(tasks, workers):
                self.assertEqual([r.status for r in results], ["failed", "skipped", "ok", "ok"])
                self.assertIsInstance(results[0].error, KeyError)
                self.assertIsInstance(results[1].error, GenFailedError)
        self.assertEqual(ran, [])

    def test_failed_score_is_isolated(self):
        tasks = [Task("gen", 1, nothing), Task("score", 1, boom), Task("score", 1, nothing)]
        for results in self.each(tasks, 1):
            self.assertEqual([r.status for r in results], ["ok", "failed", "ok"])

    def test_system_exit_does_not_kill_the_worker(self):
        def leave():
            raise SystemExit

        tasks = [Task("gen", 1, leave), Task("score", 1, nothing), Task("gen", 2, nothing)]
        for results in self.each(tasks, 1):
            self.assertEqual([r.status for r in results], ["failed", "skipped", "ok"])

    def test_gen_failed_error_from_an_action_is_a_failure(self):
        def raise_it():
            raise GenFailedError("raised by the action")

        tasks = [Task("gen", 1, nothing), Task("score", 1, raise_it)]
        for results in self.each(tasks, 2):
            self.assertEqual([r.status for r in results], ["ok", "failed"])

    def test_empty(self):
        for results in self.each([], 3):
            self.assertEqual(results, [])

    def test_gens_run_in_parallel_and_so_do_scores_of_one_id(self):
        for runner in self.runners:
            gens = threading.Barrier(3, timeout=DEADLINE)
            scores = threading.Barrier(3, timeout=DEADLINE)
            tasks = [Task("gen", i, gens.wait) for i in range(3)]
            tasks += [Task("score", 0, scores.wait) for _ in range(3)]
            results = finish(runner, tasks, 3)
            self.assertEqual([r.status for r in results], ["ok"] * 6)

    def test_worker_count_is_a_limit(self):
        for runner in self.runners:
            mutex = threading.Lock()
            running, peak = 0, 0

            def action():
                nonlocal running, peak
                with mutex:
                    running += 1
                    peak = max(peak, running)
                time.sleep(0.002)
                with mutex:
                    running -= 1

            tasks = [Task(kind, i, action) for i in range(10) for kind in ("gen", "score")]
            finish(runner, tasks, 3)
            self.assertLessEqual(peak, 3)

    def test_bad_input(self):
        for workers in (0, -1, 1.5, True, None):
            with self.assertRaises(ValueError):
                run_pool([], workers)
            with self.assertRaises(ValueError):
                TaskPool(workers)
        ran = []
        note = lambda: ran.append(1)
        for bad in (Task("score", 2, note), Task("gen", 1, note), Task("grade", 1, note)):
            with self.assertRaises(ValueError):
                finish(run_pool, [Task("gen", 1, note), bad], 2)
        self.assertEqual(ran, [])

    def test_random_against_brute_force(self):
        rng = random.Random(54)
        for _ in range(150):
            ids = range(rng.randint(1, 8))
            specs = [("gen", i, rng.random() < 0.25) for i in ids]
            specs += [("score", rng.choice(ids), rng.random() < 0.2)
                      for _ in range(rng.randint(0, 15))]
            rng.shuffle(specs)
            workers = rng.randint(1, 6)
            delays = [rng.choice((0, 0, 0.0005)) for _ in specs]
            for runner in self.runners:
                log = []  # list.append is atomic in CPython.

                def make(index, fails, delay):
                    def action():
                        log.append(("start", index))
                        time.sleep(delay)
                        log.append(("end", index))
                        if fails:
                            raise ValueError(index)
                        return index
                    return action

                tasks = [Task(kind, i, make(n, fails, delays[n]))
                         for n, (kind, i, fails) in enumerate(specs)]
                results = finish(runner, tasks, workers)
                expected = brute_force(specs)
                self.assertEqual([r.status for r in results], expected)
                at = {entry: place for place, entry in enumerate(log)}
                self.assertEqual(len(log), 2 * sum(s != "skipped" for s in expected))
                gen_of = {i: n for n, (kind, i, _) in enumerate(specs) if kind == "gen"}
                for n, (kind, i, _) in enumerate(specs):
                    if expected[n] == "ok":
                        self.assertEqual(results[n].value, n)
                    if kind == "score" and expected[n] != "skipped":
                        self.assertLess(at["end", gen_of[i]], at["start", n])


class TaskPoolTest(unittest.TestCase):
    def test_tickets_and_late_gen(self):
        pool = TaskPool(1)
        self.assertEqual(pool.submit(Task("score", 1, lambda: "s")), 0)
        self.assertEqual(pool.submit(Task("score", 1, lambda: "t")), 1)
        self.assertEqual(pool.submit(Task("gen", 1, lambda: "g")), 2)
        self.assertEqual([r.value for r in finish(pool.close)], ["s", "t", "g"])

    def test_waiting_score_occupies_no_worker(self):
        # Gen A ends only after score B ran. Score A is submitted before score B, so a pool
        # whose second worker waits on score A would never reach score B.
        b_scored = threading.Event()
        pool = TaskPool(2)
        pool.submit(Task("gen", "A", lambda: wait_for(b_scored)))
        pool.submit(Task("score", "A", nothing))
        pool.submit(Task("score", "A", nothing))
        pool.submit(Task("gen", "B", nothing))
        pool.submit(Task("score", "B", b_scored.set))
        self.assertEqual([r.status for r in finish(pool.close)], ["ok"] * 5)

    def test_one_gen_wakes_enough_idle_workers(self):
        # All three scores must be in the barrier together, so three workers have to wake.
        gate = threading.Event()
        together = threading.Barrier(3, timeout=DEADLINE / 2)
        pool = TaskPool(3)
        for _ in range(3):
            pool.submit(Task("score", None, together.wait))
        pool.submit(Task("gen", None, lambda: wait_for(gate)))
        time.sleep(SHORT)  # The other two workers are asleep by now.
        gate.set()
        self.assertEqual([r.status for r in finish(pool.close)], ["ok"] * 4)

    def test_score_submitted_after_gen_ended(self):
        for action, status in ((nothing, "ok"), (boom, "skipped")):
            pool = TaskPool(1)
            pool.submit(Task("gen", 1, action))
            marker = threading.Event()
            pool.submit(Task("gen", 2, marker.set))  # With one worker, gen 1 ended before this.
            wait_for(marker)
            pool.submit(Task("score", 1, nothing))
            self.assertEqual(finish(pool.close)[2].status, status)

    def test_missing_gen(self):
        pool = TaskPool(2)
        pool.submit(Task("score", 9, nothing))
        pool.submit(Task("gen", 1, nothing))
        results = finish(pool.close)
        self.assertEqual([r.status for r in results], ["skipped", "ok"])
        self.assertIsInstance(results[0].error, MissingGenError)

    def test_close_waits_for_a_gen_that_still_runs(self):
        gate = threading.Event()
        pool = TaskPool(2)
        pool.submit(Task("score", 1, nothing))
        pool.submit(Task("gen", 1, lambda: wait_for(gate)))
        closing = Call(pool.close)
        self.assertTrue(closing.blocked())
        gate.set()
        self.assertEqual([r.status for r in closing.result()], ["ok", "ok"])

    def test_rejected_submissions(self):
        pool = TaskPool(1)
        pool.submit(Task("gen", 1, nothing))
        with self.assertRaises(ValueError):
            pool.submit(Task("gen", 1, nothing))
        with self.assertRaises(ValueError):
            pool.submit(Task("grade", 1, nothing))
        first = finish(pool.close)
        self.assertEqual(first, [TaskResult("ok")])
        self.assertEqual(finish(pool.close), first)
        with self.assertRaises(RuntimeError):
            pool.submit(Task("gen", 2, nothing))

    def test_action_may_submit_but_not_close(self):
        pool = TaskPool(1)
        done = threading.Event()

        def parent():
            pool.submit(Task("score", 1, done.set))

        pool.submit(Task("gen", 1, parent))
        wait_for(done)
        pool.submit(Task("gen", 2, pool.close))
        results = finish(pool.close)
        self.assertEqual([r.status for r in results], ["ok", "ok", "failed"])
        self.assertIsInstance(results[2].error, RuntimeError)


if __name__ == "__main__":
    unittest.main()

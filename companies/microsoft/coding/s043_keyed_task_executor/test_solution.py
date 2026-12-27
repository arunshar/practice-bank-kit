import random
import threading
import time
import unittest
from unittest import mock

from solution import CAPACITY, MAX_RUNNING, KeyedTaskExecutor, Task, WaitingKeyedTaskExecutor

LONG = 5.0  # Seconds that a helper waits before it declares a failure.


class Recorder:
    """A shared, thread-safe event log that also tracks how many tasks overlap."""

    def __init__(self):
        self.lock = threading.Lock()
        self.events = []
        self.active = {}
        self.peak = 0
        self.key_overlap = False

    def start(self, key, name):
        with self.lock:
            self.events.append(("start", name))
            self.active[key] = self.active.get(key, 0) + 1
            self.key_overlap |= self.active[key] > 1
            self.peak = max(self.peak, sum(self.active.values()))

    def end(self, key, name):
        with self.lock:
            self.events.append(("end", name))
            self.active[key] -= 1

    def add(self, kind, name):
        with self.lock:
            self.events.append((kind, name))

    def names(self, kind):
        with self.lock:
            return [name for k, name in self.events if k == kind]


class Job(Task):
    """Record start and end. Optionally wait at a gate, sleep, or raise."""

    def __init__(self, log, key, name, gate=None, error=None, sleep=0.0):
        self.log, self.key, self.name = log, key, name
        self.gate, self.error, self.sleep = gate, error, sleep

    def run(self):
        self.log.start(self.key, self.name)
        try:
            if self.gate is not None:
                self.gate.wait(LONG)
            if self.sleep:
                time.sleep(self.sleep)
            if self.error is not None:
                raise self.error
        finally:
            self.log.end(self.key, self.name)

    def cancel(self):
        self.log.add("cancel", self.name)


class Call(Task):
    def __init__(self, fn):
        self.fn = fn

    def run(self):
        self.fn()


def eventually(condition, limit=LONG):
    end = time.monotonic() + limit
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.0005)
    return condition()


class Base(unittest.TestCase):
    def setUp(self):
        self.log = Recorder()
        self.gates = []
        self.errors = []

    def tearDown(self):
        for gate in self.gates:
            gate.set()

    def gate(self):
        self.gates.append(threading.Event())
        return self.gates[-1]

    def make(self, *args, cls=KeyedTaskExecutor, **kwargs):
        kwargs.setdefault("on_error", lambda key, task, err: self.errors.append((key, task, err)))
        pool = cls(*args, **kwargs)
        self.addCleanup(pool.shutdown, 0)
        return pool

    def job(self, key, name, **kwargs):
        return Job(self.log, key, name, **kwargs)

    def drain(self, pool):
        self.assertTrue(eventually(lambda: pool.counts() == (0, 0)), pool.counts())


class OrderAndConcurrency(Base):
    def test_example_1_two_keys(self):
        pool, gate = self.make(), self.gate()
        self.assertIs(pool.submit("A", self.job("A", "a1", gate=gate)), True)
        self.assertIs(pool.submit("A", self.job("A", "a2")), True)
        self.assertIs(pool.submit("B", self.job("B", "b1")), True)
        self.assertTrue(eventually(lambda: "b1" in self.log.names("end")))
        self.assertTrue(eventually(lambda: pool.counts() == (1, 1)))
        self.assertNotIn("a2", self.log.names("start"))
        gate.set()
        self.drain(pool)
        self.assertLess(self.log.events.index(("end", "a1")), self.log.events.index(("start", "a2")))

    def test_defaults_are_four_and_one_thousand(self):
        self.assertEqual((MAX_RUNNING, CAPACITY), (4, 1000))
        pool, gate = self.make(), self.gate()
        results = [pool.submit(f"k{i % 7}", self.job(f"k{i % 7}", i, gate=gate)) for i in range(1002)]
        self.assertEqual(results, [True] * 1000 + [False] * 2)
        self.assertTrue(eventually(lambda: pool.counts() == (996, 4)))
        time.sleep(0.02)
        self.assertEqual(len(self.log.names("start")), 4)
        gate.set()
        self.drain(pool)
        self.assertEqual(self.log.peak, 4)
        self.assertFalse(self.log.key_overlap)

    def test_four_keys_really_run_together(self):
        pool = self.make()
        barrier = threading.Barrier(4)
        for i in range(4):
            pool.submit(f"k{i}", Call(lambda: barrier.wait(LONG)))
        self.drain(pool)
        self.assertEqual(self.errors, [])

    def test_a_busy_key_does_not_hold_up_other_keys(self):
        pool, gate = self.make(2), self.gate()
        for i in range(5):
            pool.submit("hot", self.job("hot", f"h{i}", gate=gate))
        for i in range(5):
            pool.submit(f"c{i}", self.job(f"c{i}", f"c{i}"))
        self.assertTrue(eventually(lambda: len(self.log.names("end")) == 5))
        self.assertEqual(self.log.names("start").count("h1"), 0)

    def test_keys_take_turns(self):
        pool, gate = self.make(1), self.gate()
        for name in ("a1", "a2", "a3", "b1"):
            pool.submit(name[0], self.job(name[0], name, gate=gate))
        gate.set()
        self.drain(pool)
        self.assertEqual(self.log.names("start"), ["a1", "b1", "a2", "a3"])

    def test_empty_and_similar_keys_are_distinct(self):
        pool, gate = self.make(), self.gate()
        for key in ("", " ", "a", "A"):
            self.assertTrue(pool.submit(key, self.job(key, key, gate=gate)))
        self.assertTrue(eventually(lambda: pool.counts() == (0, 4)))

    def test_same_task_object_twice_is_two_submissions(self):
        pool, job = self.make(), self.job("a", "x")
        self.assertTrue(pool.submit("a", job) and pool.submit("a", job))
        self.drain(pool)
        self.assertEqual(self.log.names("end"), ["x", "x"])


class Capacity(Base):
    def test_example_2_exact_bound_and_reopened_slot(self):
        pool, first, rest = self.make(1, 3), self.gate(), self.gate()
        self.assertTrue(pool.submit("a", self.job("a", 1, gate=first)))
        self.assertTrue(pool.submit("a", self.job("a", 2, gate=rest)))
        self.assertTrue(pool.submit("b", self.job("b", 3, gate=rest)))
        self.assertIs(pool.submit("c", self.job("c", 4)), False)
        first.set()
        self.assertTrue(eventually(lambda: sum(pool.counts()) == 2))
        self.assertTrue(pool.submit("c", self.job("c", 5)))
        self.assertFalse(pool.submit("c", self.job("c", 6)))
        rest.set()
        self.drain(pool)
        self.assertNotIn(4, self.log.names("start"))
        self.assertEqual(self.log.names("cancel"), [])  # A refused task gets no cancel call.

    def test_capacity_below_running_limit(self):
        pool, gate = self.make(4, 1), self.gate()
        self.assertTrue(pool.submit("a", self.job("a", 1, gate=gate)))
        self.assertFalse(pool.submit("b", self.job("b", 2)))

    def test_submit_from_inside_a_task_counts_the_running_task(self):
        pool, seen = self.make(1, 2), []
        pool.submit("a", Call(lambda: seen.extend(
            pool.submit("a", self.job("a", i)) for i in range(2))))
        self.drain(pool)
        self.assertEqual((seen, self.log.names("end")), ([True, False], [0]))

    def test_racing_submitters_accept_exactly_capacity(self):
        pool, gate, go = self.make(4, 50), self.gate(), threading.Barrier(8)
        results = []

        def produce(p):
            go.wait(LONG)
            for i in range(20):
                results.append(pool.submit(f"{p}-{i % 3}", self.job(f"{p}-{i % 3}", (p, i), gate=gate)))

        threads = [threading.Thread(target=produce, args=(p,), daemon=True) for p in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(LONG)
        self.assertEqual((len(results), results.count(True)), (160, 50))


class Errors(Base):
    def test_example_3_failure_does_not_block_the_key(self):
        pool = self.make(1, 2)
        boom = ValueError("x")
        for round_ in range(4):  # More failures than workers and slots.
            bad = self.job("a", "bad", error=boom)
            self.assertTrue(pool.submit("a", bad))
            self.assertTrue(pool.submit("a", self.job("a", f"good{round_}")))
            self.drain(pool)
            self.assertEqual(self.errors[-1], ("a", bad, boom))
        self.assertEqual(self.log.names("end").count("bad"), 4)
        self.assertEqual(len(self.log.names("end")), 8)

    def test_system_exit_and_bad_handler_leave_workers_alive(self):
        def handler(*_):
            raise RuntimeError("handler")

        pool = self.make(1, on_error=handler)
        with self.assertLogs(level="ERROR"):
            pool.submit("a", self.job("a", 1, error=SystemExit()))
            pool.submit("a", self.job("a", 2))
            self.drain(pool)
        self.assertEqual(self.log.names("end"), [1, 2])

    def test_default_handler_logs(self):
        pool = self.make(on_error=None)
        with self.assertLogs(level="ERROR") as logs:
            pool.submit("a", Task())  # The base class has no work to run.
            self.drain(pool)
        self.assertEqual(len(logs.records), 1)

    def test_handler_object_that_is_falsy_is_still_used(self):
        class Collector(list):
            def __call__(self, key, task, error):
                self.append((key, type(error)))

        collector = Collector()  # An empty list is falsy.
        pool = self.make(on_error=collector)
        pool.submit("a", self.job("a", 1, error=ValueError("x")))
        self.drain(pool)
        self.assertEqual(collector, [("a", ValueError)])

    def test_bad_arguments(self):
        for bad in (0, -1, True, 2.0, "3", None):
            with self.assertRaises(ValueError):
                KeyedTaskExecutor(bad)
            with self.assertRaises(ValueError):
                KeyedTaskExecutor(1, bad)
        pool = self.make(cls=WaitingKeyedTaskExecutor)
        for bad in (-1, True, 1.5, None, "1"):
            with self.assertRaises(ValueError):
                pool.shutdown(bad)
            with self.assertRaises(ValueError):
                pool.submit_wait("a", self.job("a", 1), bad)
        for submit in (pool.submit, lambda k, t: pool.submit_wait(k, t, 0)):
            with self.assertRaises(TypeError):
                submit(1, self.job("a", 1))
            with self.assertRaises(TypeError):
                submit("a", lambda: None)
        self.assertTrue(pool.submit("a", self.job("a", "still open")))


class Shutdown(Base):
    def test_example_4_mixed_work_is_split(self):
        pool, gate = self.make(1), self.gate()
        for name in ("a1", "a2", "b1", "a3"):
            pool.submit(name[0], self.job(name[0], name, gate=gate))
        self.assertTrue(eventually(lambda: self.log.names("start") == ["a1"]))
        threading.Timer(0.05, gate.set).start()
        self.assertIs(pool.shutdown(4000), True)
        self.assertEqual(self.log.names("end"), ["a1"])
        self.assertEqual(sorted(self.log.names("cancel")), ["a2", "a3", "b1"])
        self.assertLess(self.log.names("cancel").index("a2"), self.log.names("cancel").index("a3"))
        self.assertIs(pool.submit("a", self.job("a", "late")), False)
        time.sleep(0.01)
        self.assertEqual(self.log.names("start"), ["a1"])
        self.assertEqual(pool.counts(), (0, 0))

    def test_task_outlives_timeout(self):
        pool, gate = self.make(1), self.gate()
        pool.submit("a", self.job("a", "slow", gate=gate))
        pool.submit("a", self.job("a", "next"))
        self.assertTrue(eventually(lambda: pool.counts() == (1, 1)))
        begin = time.monotonic()
        self.assertIs(pool.shutdown(60), False)
        took = time.monotonic() - begin
        self.assertGreaterEqual(took, 0.055)
        self.assertLess(took, 1.5)
        self.assertEqual(pool.counts(), (0, 1))
        self.assertIs(pool.shutdown(0), False)
        gate.set()
        self.assertIs(pool.shutdown(4000), True)
        self.assertEqual(self.log.names("start"), ["slow"])
        self.assertEqual(self.log.names("cancel"), ["next"])  # Only one cancel call.

    def test_only_waiting_work_and_nothing_running(self):
        # Every thread that starts during this test waits for the gate before its first step.
        gate, real_run = self.gate(), threading.Thread.run

        def late_run(thread):
            gate.wait(LONG)
            real_run(thread)

        patcher = mock.patch.object(threading.Thread, "run", late_run)
        patcher.start()
        self.addCleanup(patcher.stop)
        before = set(threading.enumerate())
        pool = self.make()
        for i in range(6):
            self.assertTrue(pool.submit("ab"[i % 2], self.job("ab"[i % 2], i)))
        self.assertEqual(pool.counts(), (6, 0))
        self.assertIs(pool.shutdown(0), True)  # Nothing runs, so there is no wait.
        self.assertEqual(sorted(self.log.names("cancel")), list(range(6)))
        self.assertFalse(pool.submit("a", self.job("a", "late")))
        mine = set(threading.enumerate()) - before
        gate.set()
        self.assertTrue(eventually(lambda: not any(t.is_alive() for t in mine)))
        self.assertEqual(self.log.names("start"), [])
        self.assertEqual(pool.counts(), (0, 0))

    def test_waiting_work_behind_busy_workers_is_cancelled_at_once(self):
        # Every worker is held by key "a" to "d", so all of key "q" is still waiting.
        pool, gate = self.make(), self.gate()
        for key in "abcd":
            pool.submit(key, self.job(key, key, gate=gate))
        for i in range(20):
            pool.submit("q", self.job("q", i))
        self.assertTrue(eventually(lambda: pool.counts() == (20, 4)))
        self.assertFalse(pool.shutdown(0))
        self.assertEqual(self.log.names("cancel"), list(range(20)))
        gate.set()
        self.assertTrue(pool.shutdown(4000))
        self.assertEqual(sorted(self.log.names("end")), list("abcd"))

    def test_idle_shutdown_is_quick_repeats_and_ends_the_threads(self):
        before = set(threading.enumerate())
        pool = self.make()
        mine = set(threading.enumerate()) - before
        self.assertEqual(len(mine), 4)
        begin = time.monotonic()
        self.assertTrue(pool.shutdown(4000))
        self.assertTrue(pool.shutdown(0))
        self.assertTrue(pool.shutdown(10 ** 400))
        self.assertLess(time.monotonic() - begin, 1.0)
        self.assertTrue(eventually(lambda: not any(t.is_alive() for t in mine)))

    def test_huge_timeout_with_a_running_task(self):
        pool, gate = self.make(), self.gate()
        pool.submit("a", self.job("a", 1, gate=gate))
        self.assertTrue(eventually(lambda: pool.counts() == (0, 1)))
        threading.Timer(0.03, gate.set).start()
        self.assertTrue(pool.shutdown(10 ** 400))

    def test_two_shutdown_calls_both_notice_the_last_task(self):
        pool, gate, results = self.make(), self.gate(), []
        pool.submit("a", self.job("a", 1, gate=gate))
        self.assertTrue(eventually(lambda: pool.counts() == (0, 1)))
        threads = [threading.Thread(target=lambda: results.append(pool.shutdown(4000)), daemon=True)
                   for _ in range(2)]
        for t in threads:
            t.start()
        time.sleep(0.05)
        self.assertEqual(results, [])
        begin = time.monotonic()
        gate.set()
        for t in threads:
            t.join(LONG)
        self.assertEqual(results, [True, True])
        self.assertLess(time.monotonic() - begin, 1.5)

    def test_shutdown_inside_a_task_raises_and_changes_nothing(self):
        pool, seen = self.make(), []

        def attempt():
            try:
                pool.shutdown(0)
            except RuntimeError as error:
                seen.append(error)

        pool.submit("a", Call(attempt))
        self.drain(pool)
        self.assertEqual(len(seen), 1)
        self.assertTrue(pool.submit("a", self.job("a", 1)))

    def test_cancel_may_raise_or_call_back(self):
        pool, gate, seen = self.make(1), self.gate(), []

        class Rude(Task):
            def cancel(self):
                seen.append((pool.submit("z", Task()), pool.counts()))
                raise ValueError("cancel")

        pool.submit("a", self.job("a", 1, gate=gate))
        self.assertTrue(eventually(lambda: pool.counts() == (0, 1)))
        pool.submit("a", Rude())
        pool.submit("a", self.job("a", 2))
        self.assertFalse(pool.shutdown(0))
        self.assertEqual(seen, [(False, (0, 1))])
        self.assertEqual((len(self.errors), self.log.names("cancel")), (1, [2]))

    def test_every_accepted_task_runs_or_is_cancelled_in_a_race(self):
        for seed in range(15):
            rng, log = random.Random(seed), Recorder()
            pool, accepted, refused = self.make(4, 40), [], []

            def produce(p):
                for i in range(60):
                    key = f"{p}-{i % 2}"
                    name = (p, i)
                    ok = pool.submit(key, Job(log, key, name, sleep=0.0002))
                    (accepted if ok else refused).append(name)

            threads = [threading.Thread(target=produce, args=(p,), daemon=True) for p in range(4)]
            for t in threads:
                t.start()
            time.sleep(rng.random() * 0.006)
            self.assertTrue(pool.shutdown(4000))
            started = log.names("start")
            for t in threads:
                t.join(LONG)
            self.assertEqual(log.names("start"), started)  # Nothing starts afterwards.
            done, dropped = log.names("end"), log.names("cancel")
            self.assertEqual(sorted(done + dropped), sorted(accepted))
            self.assertFalse(log.key_overlap)
            self.assertLessEqual(log.peak, 4)
            for p in range(4):
                for parity in range(2):
                    ran = [i for q, i in done if q == p and i % 2 == parity]
                    cut = [i for q, i in dropped if q == p and i % 2 == parity]
                    self.assertEqual(ran + cut, sorted(ran + cut))


class SubmitWait(Base):
    def test_full_executor_times_out(self):
        pool, gate = self.make(1, 1, cls=WaitingKeyedTaskExecutor), self.gate()
        self.assertTrue(pool.submit_wait("a", self.job("a", 1, gate=gate), 0))
        begin = time.monotonic()
        self.assertIs(pool.submit_wait("a", self.job("a", 2), 40), False)
        self.assertGreaterEqual(time.monotonic() - begin, 0.035)
        self.assertIs(pool.submit_wait("a", self.job("a", 3), 0), False)

    def _blocked(self, pool, count):
        results = []
        threads = [threading.Thread(daemon=True, target=lambda n=n: results.append(
            pool.submit_wait("w", self.job("w", ("w", n)), 4000))) for n in range(count)]
        for t in threads:
            t.start()
        time.sleep(0.03)
        self.assertEqual(results, [])
        return threads, results

    def test_waiters_get_in_when_slots_free_up(self):
        pool, gate = self.make(1, 1, cls=WaitingKeyedTaskExecutor), self.gate()
        pool.submit("a", self.job("a", 1, gate=gate))
        threads, results = self._blocked(pool, 5)
        gate.set()
        for t in threads:
            t.join(LONG)
        self.assertEqual(results, [True] * 5)
        self.drain(pool)
        self.assertEqual(len(self.log.names("end")), 6)

    def test_shutdown_releases_waiters_at_once(self):
        pool, gate = self.make(1, 1, cls=WaitingKeyedTaskExecutor), self.gate()
        pool.submit("a", self.job("a", 1, gate=gate))
        threads, results = self._blocked(pool, 3)
        begin = time.monotonic()
        pool.shutdown(0)
        for t in threads:
            t.join(LONG)
        self.assertLess(time.monotonic() - begin, 1.5)
        self.assertEqual(results, [False] * 3)


class RandomAgainstBruteForce(Base):
    """Drive the executor step by step and compare it with a plain list of unfinished tasks."""

    def test_random_steps(self):
        for seed in range(60):
            rng = random.Random(seed)
            limit, capacity = rng.randint(1, 4), rng.randint(1, 9)
            keys = "abcdef"[:rng.randint(1, 6)]
            log, pool = Recorder(), self.make(limit, capacity)
            unfinished, gates, name = [], {}, 0  # unfinished holds (name, key), oldest first.
            for _ in range(40):
                running = set(log.names("start")) - set(log.names("end"))
                if running and rng.random() < 0.45:
                    chosen = rng.choice(sorted(running))
                    gates[chosen].set()
                    unfinished = [item for item in unfinished if item[0] != chosen]
                    self.assertTrue(eventually(lambda: sum(pool.counts()) == len(unfinished)))
                else:
                    key, name = rng.choice(keys), name + 1
                    gates[name] = self.gate()
                    accepted = pool.submit(key, Job(log, key, name, gate=gates[name]))
                    self.assertEqual(accepted, len(unfinished) < capacity, seed)
                    if accepted:
                        unfinished.append((name, key))
                heads = {}
                for item, key in unfinished:
                    heads.setdefault(key, item)
                expected = min(limit, len(heads))

                def now():
                    return set(log.names("start")) - set(log.names("end"))

                self.assertTrue(eventually(lambda: len(now()) == expected), seed)
                self.assertLessEqual(now(), set(heads.values()), seed)
                self.assertEqual(pool.counts(), (len(unfinished) - expected, expected))
            running = now()
            self.assertEqual(pool.shutdown(0), not running)
            self.assertEqual(sorted(log.names("cancel")),
                             [n for n, _ in unfinished if n not in running])
            for gate in gates.values():
                gate.set()
            self.assertTrue(pool.shutdown(4000))
            self.assertFalse(log.key_overlap)


if __name__ == "__main__":
    unittest.main()

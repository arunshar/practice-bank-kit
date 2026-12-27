"""Tests for p019. The tests may use library locks, but the solution may not.

Two tools find races:

* Stepper runs the workers one bytecode at a time. The test picks the next worker
  by a script or a seeded random generator, so every interleaving can be repeated.
* The stress tests run free threads with a very short switch interval.
"""

import queue
import random
import sys
import threading
import time
import unittest
from unittest import mock

from solution import (
    BasicLock,
    FairLock,
    ManyThreadLock,
    ReentrantLock,
    TwoThreadLock,
)

SOLUTION_FILE = BasicLock.acquire.__code__.co_filename


class Slotless:
    """Give the locks without slots the same acquire(slot) form as the others."""

    def __init__(self, lock):
        self.lock = lock

    def acquire(self, slot):
        self.lock.acquire()

    def release(self, slot):
        self.lock.release()


# name, function that builds a lock for n workers, worker counts to test
LOCKS = [
    ("BasicLock", lambda n: Slotless(BasicLock()), (2, 3)),
    ("FairLock", lambda n: Slotless(FairLock()), (2, 3)),
    ("ReentrantLock", lambda n: Slotless(ReentrantLock()), (2, 3)),
    ("TwoThreadLock", lambda n: TwoThreadLock(), (2,)),
    ("ManyThreadLock", lambda n: ManyThreadLock(n), (2, 3)),
]
ORDERED = [entry for entry in LOCKS if entry[0] in ("FairLock", "ManyThreadLock")]


class Abort(BaseException):
    """Stops a worker after the test has already failed."""


class Stepper:
    """Run workers so that only one moves at a time, one bytecode per step.

    choose(alive) returns the worker that moves next. The running worker calls
    it itself, so a step costs a thread switch only when the worker changes.
    """

    def __init__(self, bodies, max_steps=60000):
        self.max_steps = max_steps
        self.count = len(bodies)
        self.go = [threading.Semaphore(0) for _ in bodies]
        self.done = [False] * self.count
        self.finished = threading.Event()
        self.problem = None
        self.steps = 0
        self.choose = None
        self.threads = [
            threading.Thread(target=self._main, args=(i, body), daemon=True)
            for i, body in enumerate(bodies)
        ]

    def _fail(self, problem):
        """Record the first problem and wake every worker so that it can stop."""
        if self.problem is None:
            self.problem = problem
        self.finished.set()
        for semaphore in self.go:
            semaphore.release()

    def _pick(self):
        return self.choose([i for i in range(self.count) if not self.done[i]])

    def step(self, who):
        """Called by the running worker: decide who moves next."""
        if self.problem is None:
            self.steps += 1
            if self.steps > self.max_steps:
                self._fail("the workers made no progress")
            else:
                chosen = self._pick()
                if chosen != who:
                    self.go[chosen].release()
                    self.go[who].acquire()
        if self.problem is not None:
            raise Abort()

    def _main(self, who, body):
        def tracer(frame, event, arg):
            if frame.f_code.co_filename != SOLUTION_FILE:
                return None
            if event == "call":
                frame.f_trace_opcodes = True
                frame.f_trace_lines = False
            elif event == "opcode":
                self.step(who)
            return tracer

        self.go[who].acquire()
        try:
            if self.problem is None:
                sys.settrace(tracer)
                body(lambda: self.step(who))
        except Abort:
            pass
        except BaseException as error:  # reported by run()
            sys.settrace(None)
            self._fail(f"a worker failed: {error!r}")
        finally:
            sys.settrace(None)
        self.done[who] = True
        if self.problem is None:
            if all(self.done):
                self.finished.set()
            else:
                self.go[self._pick()].release()

    def run(self, choose):
        self.choose = choose
        real_sleep = time.sleep

        def sleep(seconds):
            # Stepped workers must not really sleep. A thread that an earlier
            # failed test left behind still must, or it would slow this one down.
            if threading.current_thread() not in self.threads:
                real_sleep(seconds)

        with mock.patch("time.sleep", sleep):
            for thread in self.threads:
                thread.start()
            self.go[self._pick()].release()
            if not self.finished.wait(10):
                self._fail("a worker blocked inside the operating system")
            for thread in self.threads:
                thread.join(2)
        if self.problem is not None:
            raise AssertionError(self.problem)


def random_choice(seed):
    """Seeded scheduler. Some seeds switch often and some run long bursts."""
    rng = random.Random(seed)
    switch = rng.choice([0.03, 0.2, 1.0])
    current = [None]

    def choose(alive):
        if current[0] not in alive or rng.random() < switch:
            current[0] = rng.choice(alive)
        return current[0]

    return choose


def run_in_thread(function):
    """Run function in a new thread. Return its result or raise its error."""
    box = {}

    def main():
        try:
            box["result"] = function()
        except BaseException as error:
            box["error"] = error

    thread = threading.Thread(target=main, daemon=True)
    thread.start()
    thread.join(5)
    if thread.is_alive():
        raise AssertionError("the call did not return")
    if "error" in box:
        raise box["error"]
    return box["result"]


class Actor:
    """A thread that runs one command at a time and reports the outcome."""

    def __init__(self):
        self.inbox = queue.Queue()
        self.outbox = queue.Queue()
        self.thread = threading.Thread(target=self._main, daemon=True)
        self.thread.start()

    def _main(self):
        while True:
            command = self.inbox.get()
            if command is None:
                return
            try:
                self.outbox.put(command())
            except RuntimeError:
                self.outbox.put("RuntimeError")

    def do(self, command):
        self.inbox.put(command)
        return self.outbox.get(timeout=5)

    def stop(self):
        self.inbox.put(None)
        self.thread.join(5)


class ExampleTests(unittest.TestCase):
    def test_example_1_counter(self):
        lock = BasicLock()
        total = [0]

        def work():
            for _ in range(10000):
                with lock:
                    total[0] = total[0] + 1

        threads = [threading.Thread(target=work) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(total[0], 40000)

    def test_example_2_calls_from_two_threads(self):
        lock = BasicLock()
        a, b = Actor(), Actor()
        try:
            self.assertIs(lock.locked(), False)
            self.assertIs(a.do(lambda: lock.acquire()), True)
            self.assertIs(lock.locked(), True)
            self.assertIs(b.do(lambda: lock.acquire(timeout=0)), False)
            self.assertEqual(b.do(lock.release), "RuntimeError")
            self.assertIs(lock.locked(), True)
            self.assertIsNone(a.do(lock.release))
            self.assertIs(b.do(lambda: lock.acquire(timeout=0)), True)
        finally:
            a.stop()
            b.stop()


class StepTests(unittest.TestCase):
    """Exclusion and progress under repeatable interleavings."""

    def exclusion(self, build, workers, seed, rounds=2):
        lock = build(workers)
        inside = []
        entries = []

        def body_for(who):
            def body(step):
                for _ in range(rounds):
                    lock.acquire(who)
                    inside.append(who)
                    if len(inside) != 1:
                        raise AssertionError(f"seed {seed}: inside {inside}")
                    entries.append(who)
                    step()
                    step()
                    if inside != [who]:
                        raise AssertionError(f"seed {seed}: inside {inside}")
                    inside.pop()
                    lock.release(who)

            return body

        Stepper([body_for(i) for i in range(workers)]).run(random_choice(seed))
        self.assertEqual(sorted(entries), sorted(list(range(workers)) * rounds))

    def test_exclusion_under_seeded_interleavings(self):
        for name, build, sizes in LOCKS:
            for workers in sizes:
                with self.subTest(lock=name, workers=workers):
                    for seed in range(40 if workers == 2 else 25):
                        self.exclusion(build, workers, seed)

    def pause_once(self, build, first, pause_after):
        """Pause one worker in the middle of acquire, and let the other enter.

        Return False when the first worker was inside before the pause.
        """
        second = 1 - first
        lock = build(2)
        inside = []
        entered = []

        def body_for(who):
            def body(step):
                lock.acquire(who)
                inside.append(who)
                entered.append(who)
                if len(inside) != 1:
                    raise AssertionError(f"pause {pause_after}: inside {inside}")
                step()
                inside.pop()
                lock.release(who)

            return body

        moves = {"before": pause_after, "second": 250, "after": 250}
        early = [False]
        rng = random.Random(pause_after)

        def choose(alive):
            if moves["before"] > 0:
                moves["before"] -= 1
                early[0] = bool(entered)
                if not early[0]:
                    return first
                moves["before"] = 0
            # The second worker moves until it is inside, and then it stays there.
            if moves["second"] > 0 and not entered:
                moves["second"] -= 1
                return second
            moves["second"] = 0
            if moves["after"] > 0 and first in alive:
                moves["after"] -= 1
                return first
            return rng.choice(alive)

        Stepper([body_for(0), body_for(1)]).run(choose)
        self.assertEqual(sorted(entered), [0, 1])
        return not early[0]

    def test_pause_at_every_point_of_acquire(self):
        for name, build, _ in LOCKS:
            for first in (0, 1):
                with self.subTest(lock=name, first=first):
                    pause_after = 1
                    while pause_after < 1000:
                        if not self.pause_once(build, first, pause_after):
                            break
                        pause_after += 1

    def test_exclusion_when_workers_start_in_step(self):
        # Strict turns make the workers run the same steps side by side, so two
        # of them can reach the same value at once. The holder stays inside for
        # a long time, which gives every other worker time to get in wrongly.
        for name, build, sizes in LOCKS:
            for workers in sizes:
                with self.subTest(lock=name, workers=workers):
                    lock = build(workers)
                    inside = []
                    entries = []

                    def body_for(who):
                        def body(step):
                            lock.acquire(who)
                            inside.append(who)
                            entries.append(who)
                            for _ in range(300):
                                step()
                                if inside != [who]:
                                    raise AssertionError(f"inside {inside}")
                            inside.pop()
                            lock.release(who)

                        return body

                    turn = [0]

                    def choose(alive):
                        turn[0] += 1
                        return alive[turn[0] % len(alive)]

                    Stepper([body_for(i) for i in range(workers)]).run(choose)
                    self.assertEqual(sorted(entries), list(range(workers)))

    def test_arrival_order(self):
        # Worker 0 holds the lock while 3, 1 and 2 start to wait in that order.
        for name, build, _ in ORDERED:
            with self.subTest(lock=name):
                lock = build(4)
                entries = []
                may_leave = [False]

                def body_for(who):
                    def body(step):
                        lock.acquire(who)
                        entries.append(who)
                        while not may_leave[0]:
                            step()
                        lock.release(who)

                    return body

                script = [3] * 800 + [1] * 800 + [2] * 800
                rng = random.Random(7)

                def choose(alive):
                    if not entries:
                        return 0
                    if script:
                        return script.pop(0)
                    may_leave[0] = True
                    return rng.choice(alive)

                Stepper([body_for(i) for i in range(4)]).run(choose)
                self.assertEqual(entries, [0, 3, 1, 2])

    def test_holder_cannot_overtake_a_waiting_thread(self):
        # Worker 0 releases and asks again at once while worker 1 is waiting.
        two = [entry for entry in LOCKS if entry[0] == "TwoThreadLock"]
        for name, build, _ in ORDERED + two:
            with self.subTest(lock=name):
                lock = build(2)
                entries = []

                def first(step):
                    for _ in range(2):
                        lock.acquire(0)
                        entries.append(0)
                        step()
                        lock.release(0)

                def second(step):
                    lock.acquire(1)
                    entries.append(1)
                    lock.release(1)

                script = [1] * 800 + [0] * 800
                rng = random.Random(8)

                def choose(alive):
                    if not entries:
                        return 0
                    if script:
                        return script.pop(0)
                    return rng.choice(alive)

                Stepper([first, second]).run(choose)
                self.assertEqual(entries, [0, 1, 0])


class StressTests(unittest.TestCase):
    def setUp(self):
        interval = sys.getswitchinterval()
        self.addCleanup(sys.setswitchinterval, interval)
        sys.setswitchinterval(1e-5)

    def test_no_lost_update_with_free_threads(self):
        for name, build, sizes in LOCKS:
            workers = 2 if sizes == (2,) else 4
            with self.subTest(lock=name):
                lock = build(workers)
                total = [0]

                def work(who):
                    for turn in range(200):
                        lock.acquire(who)
                        seen = total[0]
                        if turn % 20 == 0:
                            time.sleep(0)
                        total[0] = seen + 1
                        lock.release(who)

                threads = [
                    threading.Thread(target=work, args=(i,), daemon=True)
                    for i in range(workers)
                ]
                for thread in threads:
                    thread.start()
                for thread in threads:
                    thread.join(8)
                self.assertFalse(any(thread.is_alive() for thread in threads))
                self.assertEqual(total[0], workers * 200)


class RandomCallTests(unittest.TestCase):
    """Compare random calls with a tiny model that keeps (owner, depth)."""

    def compare(self, lock, reentrant, seed):
        rng = random.Random(seed)
        actors = [Actor() for _ in range(3)]
        owner, depth = None, 0
        try:
            for _ in range(300):
                who = rng.randrange(3)
                if rng.random() < 0.5:
                    got = actors[who].do(lambda: lock.acquire(timeout=0))
                    if owner is None:
                        expected, owner, depth = True, who, 1
                    elif owner == who and reentrant:
                        expected, depth = True, depth + 1
                    else:
                        expected = False
                else:
                    got = actors[who].do(lock.release)
                    if owner != who:
                        expected = "RuntimeError"
                    else:
                        expected = None
                        depth -= 1
                        if depth == 0:
                            owner = None
                self.assertIs(type(got), type(expected))
                self.assertEqual(got, expected)
                self.assertIs(lock.locked(), owner is not None)
        finally:
            for actor in actors:
                actor.stop()

    def test_basic_lock_matches_the_model(self):
        for seed in range(5):
            self.compare(BasicLock(), False, seed)

    def test_reentrant_lock_matches_the_model(self):
        for seed in range(5):
            self.compare(ReentrantLock(), True, seed)


class TimeoutTests(unittest.TestCase):
    def test_timeout_runs_out(self):
        for lock in (BasicLock(), ReentrantLock()):
            with self.subTest(lock=type(lock).__name__):
                lock.acquire()
                start = time.monotonic()
                self.assertIs(run_in_thread(lambda: lock.acquire(timeout=0.05)), False)
                elapsed = time.monotonic() - start
                self.assertGreaterEqual(elapsed, 0.05)
                self.assertLess(elapsed, 2)
                lock.release()

    def test_waiter_gets_the_lock_before_the_timeout(self):
        lock = BasicLock()
        lock.acquire()
        started = threading.Event()
        results = []

        def wait():
            started.set()
            results.append(lock.acquire(timeout=5))
            lock.release()

        thread = threading.Thread(target=wait, daemon=True)
        thread.start()
        started.wait(5)
        time.sleep(0.02)
        self.assertEqual(results, [])
        lock.release()
        thread.join(5)
        self.assertEqual(results, [True])

    def test_zero_timeout_takes_a_free_lock(self):
        self.assertIs(BasicLock().acquire(timeout=0), True)
        self.assertIs(ReentrantLock().acquire(timeout=0), True)

    def test_timed_out_waiters_leave_no_trace(self):
        for lock in (BasicLock(), ReentrantLock()):
            with self.subTest(lock=type(lock).__name__):
                a, b, c = Actor(), Actor(), Actor()
                try:
                    self.assertIs(a.do(lock.acquire), True)
                    for _ in range(3):
                        self.assertIs(b.do(lambda: lock.acquire(timeout=0.002)), False)
                    # The failed calls must not have changed who the holder is.
                    self.assertEqual(b.do(lock.release), "RuntimeError")
                    self.assertIsNone(a.do(lock.release))
                    self.assertIs(lock.locked(), False)
                    self.assertIs(c.do(lambda: lock.acquire(timeout=float("inf"))), True)
                    self.assertIsNone(c.do(lock.release))
                finally:
                    for actor in (a, b, c):
                        actor.stop()

    def test_huge_integer_timeouts(self):
        for lock in (BasicLock(), ReentrantLock()):
            with self.subTest(lock=type(lock).__name__):
                self.assertIs(lock.acquire(timeout=10**400), True)
                lock.release()
                with self.assertRaises(ValueError):
                    lock.acquire(timeout=-(10**400))
                self.assertIs(lock.locked(), False)

    def test_bad_timeout_by_the_holder_keeps_the_depth(self):
        lock = ReentrantLock()
        lock.acquire()
        for bad in (-1, float("nan"), "1"):
            with self.assertRaises(ValueError):
                lock.acquire(timeout=bad)
        lock.release()  # One release must still be enough.
        self.assertIs(lock.locked(), False)

    def test_bad_timeouts(self):
        for lock in (BasicLock(), ReentrantLock()):
            for bad in (-1, -0.001, float("nan"), True, False, "1"):
                with self.subTest(lock=type(lock).__name__, timeout=bad):
                    with self.assertRaises(ValueError):
                        lock.acquire(timeout=bad)
                    self.assertIs(lock.locked(), False)


class MisuseTests(unittest.TestCase):
    def test_release_without_acquire(self):
        for lock in (BasicLock(), FairLock(), ReentrantLock()):
            with self.subTest(lock=type(lock).__name__):
                with self.assertRaises(RuntimeError):
                    lock.release()
                lock.acquire()
                lock.release()
                with self.assertRaises(RuntimeError):
                    lock.release()

    def test_release_by_another_thread(self):
        for lock in (BasicLock(), FairLock(), ReentrantLock()):
            with self.subTest(lock=type(lock).__name__):
                lock.acquire()
                with self.assertRaises(RuntimeError):
                    run_in_thread(lock.release)
                lock.release()

    def test_second_acquire_by_the_holder(self):
        for lock in (BasicLock(), FairLock()):
            with self.subTest(lock=type(lock).__name__):

                def twice():
                    lock.acquire()
                    lock.acquire()

                with self.assertRaises(RuntimeError):
                    run_in_thread(twice)

    def test_holder_attempt_with_a_timeout_returns_false(self):
        lock = BasicLock()
        lock.acquire()
        self.assertIs(lock.acquire(timeout=0), False)
        self.assertIs(lock.acquire(timeout=0.01), False)
        lock.release()
        self.assertIs(lock.locked(), False)

    def test_with_block_releases_after_an_error(self):
        for lock in (BasicLock(), FairLock(), ReentrantLock()):
            with self.subTest(lock=type(lock).__name__):
                with self.assertRaises(KeyError):
                    with lock:
                        raise KeyError("body failed")
                # The lock must be free, so a new thread can take it.
                run_in_thread(lambda: (lock.acquire(), lock.release()))

    def test_reentrant_needs_one_release_per_acquire(self):
        lock = ReentrantLock()
        for _ in range(3):
            self.assertIs(lock.acquire(), True)
        for _ in range(2):
            lock.release()
            self.assertIs(run_in_thread(lambda: lock.acquire(timeout=0)), False)
        lock.release()
        self.assertIs(lock.locked(), False)


class SlotTests(unittest.TestCase):
    def test_bad_slots(self):
        for lock, bad_slots in (
            (TwoThreadLock(), (-1, 2, True, 0.0, None)),
            (ManyThreadLock(3), (-1, 3, False, "0", None)),
        ):
            for slot in bad_slots:
                with self.subTest(lock=type(lock).__name__, slot=slot):
                    with self.assertRaises(ValueError):
                        lock.acquire(slot)
                    with self.assertRaises(ValueError):
                        lock.release(slot)

    def test_bad_slot_counts(self):
        for bad in (0, -1, True, 2.0, None):
            with self.subTest(slots=bad):
                with self.assertRaises(ValueError):
                    ManyThreadLock(bad)

    def test_one_side_can_enter_again_and_again(self):
        # The other side never shows up, so strict turn taking would hang.
        for lock in (TwoThreadLock(), ManyThreadLock(3)):
            for slot in (0, 1):
                with self.subTest(lock=type(lock).__name__, slot=slot):

                    def loop():
                        for _ in range(5):
                            lock.acquire(slot)
                            lock.release(slot)

                    run_in_thread(loop)

    def test_single_slot(self):
        lock = ManyThreadLock(1)
        run_in_thread(lambda: (lock.acquire(0), lock.release(0), lock.acquire(0)))

    def test_highest_slot_waits_for_every_other_slot(self):
        # Slot 4 must look at all lower slots, and slot 0 at all higher ones.
        for holder, waiter in ((0, 4), (4, 0), (3, 4), (4, 3)):
            with self.subTest(holder=holder, waiter=waiter):
                lock = ManyThreadLock(5)
                lock.acquire(holder)
                entered = threading.Event()

                def wait():
                    lock.acquire(waiter)
                    entered.set()
                    lock.release(waiter)

                thread = threading.Thread(target=wait, daemon=True)
                thread.start()
                self.assertFalse(entered.wait(0.03))
                lock.release(holder)
                self.assertTrue(entered.wait(5))
                thread.join(5)

    def test_slot_misuse(self):
        for lock in (TwoThreadLock(), ManyThreadLock(2)):
            with self.subTest(lock=type(lock).__name__):
                with self.assertRaises(RuntimeError):
                    lock.release(0)
                run_in_thread(lambda: lock.acquire(0))
                with self.assertRaises(RuntimeError):
                    lock.release(1)
                with self.assertRaises(RuntimeError):
                    run_in_thread(lambda: lock.acquire(0))
                lock.release(0)
                with self.assertRaises(RuntimeError):
                    lock.release(0)
                run_in_thread(lambda: (lock.acquire(1), lock.release(1)))


if __name__ == "__main__":
    unittest.main()

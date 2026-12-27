"""Tests for o026. Run: practicebank test o026 --target solution

The tests drive real threads. They never sleep and hope that a grant has
happened: each step waits for the expected state with a long deadline, and only
the check for an extra grant uses a short pause.
"""

from __future__ import annotations

import queue
import random
import signal
import sys
import threading
import time
import unittest

from solution import FairModalLock, ModalLock, TimedFairModalLock

MODES = {"W": "water", "L": "land", "V": "lava"}
DEADLINE = 5.0
PAUSE = 0.002


class Crew:
    """Worker threads that run queued acquires and releases on one lock."""

    def __init__(self, lock, size):
        self.lock = lock
        self.clock = 0
        self.guard = threading.Lock()
        self.log = {i: [] for i in range(size)}  # (clock, state) per thread
        self.holders = {}  # thread -> mode, as seen from outside the lock
        self.errors = []
        self.queues = [queue.Queue() for _ in range(size)]
        self.threads = [
            threading.Thread(target=self._work, args=(i,), daemon=True)
            for i in range(size)
        ]
        for thread in self.threads:
            thread.start()

    def _note(self, who, state, mode):
        with self.guard:
            if state == "hold":
                self.holders[who] = mode
                if len(set(self.holders.values())) > 1:
                    self.errors.append(f"modes overlap: {self.holders}")
            elif state == "releasing":
                del self.holders[who]
            self.log[who].append((self.clock, state))

    def _work(self, who):
        while (job := self.queues[who].get()) is not None:
            op, mode = job
            try:
                if op == "a":
                    self._note(who, "acquiring", mode)
                    self.lock.acquire(mode)
                    self._note(who, "hold", mode)
                else:
                    self._note(who, "releasing", mode)
                    self.lock.release(mode)
                    self._note(who, "idle", mode)
            except BaseException as error:
                self.errors.append(repr(error))
                return

    def put(self, who, op, mode):
        self.queues[who].put((op, mode))

    def check(self):
        if self.errors:
            raise AssertionError(self.errors[0])

    def wait_until(self, ready, what):
        end = time.monotonic() + DEADLINE
        while True:
            with self.guard:
                done = ready()
            self.check()
            if done:
                return
            if time.monotonic() > end:
                raise AssertionError(f"timed out: {what()}")
            time.sleep(0.0001)

    def wait_parked(self, who):
        """Wait until a blocked acquire has really started to wait.

        This fixes the arrival order. A lock that does not wait inside the
        threading module gets a grace period of 0.1 seconds instead.
        """
        end = time.monotonic() + 0.1
        while time.monotonic() < end:
            frame = sys._current_frames().get(self.threads[who].ident)
            if frame is not None and frame.f_code.co_name == "wait":
                return
            time.sleep(0.0001)

    def close(self):
        for q in self.queues:
            q.put(None)
        for thread in self.threads:
            thread.join(DEADLINE)
        self.check()
        if any(thread.is_alive() for thread in self.threads):
            raise AssertionError("a worker is still blocked")


def run_schedule(lock, schedule, expected):
    """Replay a schedule and compare the full timeline after every clock step.

    `expected` maps a thread to its (acquire, hold, release) clock times.
    """
    crew = Crew(lock, len(expected))
    full = {
        who: [
            event
            for start, hold, end in cycles
            for event in (
                (start, "acquiring"),
                (hold, "hold"),
                (end, "releasing"),
                (end, "idle"),
            )
        ]
        for who, cycles in expected.items()
    }
    steps = [[]]
    for token in schedule.split():
        if token == ".":
            steps.append([])
        else:
            steps[-1].append((int(token[1:-1]), token[0], MODES[token[-1]]))
    for clock, jobs in enumerate(steps):
        crew.clock = clock
        for job in jobs:
            crew.put(*job)
        want = {w: [e for e in log if e[0] <= clock] for w, log in full.items()}

        def describe():
            return f"clock {clock}: want {want}, got {crew.log}"

        crew.wait_until(
            lambda: all(len(crew.log[w]) >= len(want[w]) for w in want), describe
        )
        for who, log in want.items():
            if log and log[-1][1] == "acquiring":
                crew.wait_parked(who)
        time.sleep(PAUSE)
        crew.check()
        if crew.log != want:
            raise AssertionError(describe())
    crew.close()
    if crew.log != full:
        raise AssertionError(f"want {full}, got {crew.log}")


EXAMPLE = (
    "a0W . a1L . a2W . . r0W . r1L . a3L a4L . r2W . . r3L r4L . a0W r0W"
)
STAGGERED = (
    "a0W . a1L . a2W . a3W . a4L . a5L . a6W . a7L . r7L . r0W . r1L . r2W . "
    "r3W . r4L . r5L . r6W"
)
HERD = (
    "a0W . a1L r1L a2L r2L a3L r3L a4L r4L . r0W . "
    "a0W . a1L r1L a2L r2L a3L r3L a4L r4L . r0W"
)
TRIMODAL = (
    "a0W . a1L . a2V . a3W . a4L . a5V . a6L . a7W . r0W . r1L . r2V . a0W . "
    "a1W . a2L . a8V . r3W . r4L . r5V . r6L . r7W . r0W . r1W . r2L . r8V ."
)


class ModalLockTest(unittest.TestCase):
    def test_source_simple(self):
        run_schedule(
            ModalLock(),
            "a0W . a1L . . r0W . . r1L",
            {0: [(0, 0, 3)], 1: [(1, 3, 5)]},
        )

    def test_source_level_1_example(self):
        run_schedule(
            ModalLock(),
            EXAMPLE,
            {
                0: [(0, 0, 4), (10, 10, 10)],
                1: [(1, 7, 7)],
                2: [(2, 2, 7)],
                3: [(6, 7, 9)],
                4: [(6, 7, 9)],
            },
        )

    def test_last_release_wakes_every_waiter_of_the_mode(self):
        run_schedule(
            ModalLock(),
            "a0W a1W . a2L . a3L . a4L . r0W . r1W . r2L r3L r4L",
            {
                0: [(0, 0, 4)],
                1: [(0, 0, 5)],
                2: [(1, 5, 6)],
                3: [(2, 5, 6)],
                4: [(3, 5, 6)],
            },
        )

    def test_random_schedules_keep_the_rules(self):
        # Which waiting mode wins an idle lock is free, so check the rules:
        # no overlap, no idle lock with waiters, no waiter of the current mode.
        rng = random.Random(26)
        for _ in range(25):
            crew = Crew(ModalLock(), 5)
            waiting = {}
            for step in range(24):
                free = [
                    w for w in range(5) if w not in waiting and w not in crew.holders
                ]
                held = dict(crew.holders)
                if step < 12 and free and (not held or rng.random() < 0.6):
                    who, mode = rng.choice(free), rng.choice(list(MODES.values()))
                    waiting[who] = mode
                    crew.put(who, "a", mode)
                elif held:
                    who = rng.choice(sorted(held))
                    crew.put(who, "r", held[who])
                    crew.wait_until(
                        lambda: crew.log[who][-1][1] == "idle", lambda: "release"
                    )
                else:
                    break

                def settled():
                    left = {m for w, m in waiting.items() if w not in crew.holders}
                    now = set(crew.holders.values())
                    return not left or (bool(now) and not left & now)

                crew.wait_until(settled, lambda: f"{waiting} {crew.holders}")
                for w in list(waiting):
                    if w in crew.holders:
                        del waiting[w]
            crew.close()


class FairScheduleMixin:
    """Run for FairModalLock and for the version whose waiters may give up."""

    lock_class: type

    def test_source_level_2_example(self):
        run_schedule(
            self.lock_class(),
            EXAMPLE,
            {
                0: [(0, 0, 4), (10, 10, 10)],
                1: [(1, 4, 5)],
                2: [(2, 5, 7)],
                3: [(6, 7, 9)],
                4: [(6, 7, 9)],
            },
        )

    def test_source_level_3_staggered(self):
        run_schedule(
            self.lock_class(),
            STAGGERED,
            {
                0: [(0, 0, 9)],
                1: [(1, 9, 10)],
                2: [(2, 10, 11)],
                3: [(3, 10, 12)],
                4: [(4, 12, 13)],
                5: [(5, 12, 14)],
                6: [(6, 14, 15)],
                7: [(7, 15, 15)],
            },
        )

    def test_source_level_4_herd(self):
        land = [(1, 2, 2), (4, 5, 5)]
        run_schedule(
            self.lock_class(),
            HERD,
            {0: [(0, 0, 2), (3, 3, 5)], 1: land, 2: land, 3: land, 4: land},
        )

    def test_source_level_5_trimodal(self):
        run_schedule(
            self.lock_class(),
            TRIMODAL,
            {
                0: [(0, 0, 8), (11, 18, 20)],
                1: [(1, 8, 9), (12, 18, 21)],
                2: [(2, 9, 10), (13, 21, 22)],
                3: [(3, 10, 15)],
                4: [(4, 15, 16)],
                5: [(5, 16, 17)],
                6: [(6, 17, 18)],
                7: [(7, 18, 19)],
                8: [(14, 22, 23)],
            },
        )

    def test_same_mode_shares_when_nobody_waits(self):
        run_schedule(
            self.lock_class(),
            "a0W . a1W . r0W . a0W . r1W . r0W",
            {0: [(0, 0, 2), (3, 3, 5)], 1: [(1, 1, 4)]},
        )

    def test_same_mode_waiters_split_by_another_mode_stay_apart(self):
        run_schedule(
            self.lock_class(),
            "a0W . a1L . a2V . a3L . r0W . r1L . r2V . r3L",
            {0: [(0, 0, 4)], 1: [(1, 4, 5)], 2: [(2, 5, 6)], 3: [(3, 6, 7)]},
        )

    def test_one_of_two_holders_leaving_admits_nobody(self):
        run_schedule(
            self.lock_class(),
            "a0W a1W . a2L . a3W . r0W . r1W . r2L . r3W",
            {0: [(0, 0, 3)], 1: [(0, 0, 4)], 2: [(1, 4, 5)], 3: [(2, 5, 6)]},
        )

    def test_release_then_acquire_cannot_jump_the_queue(self):
        # Thread 0 asks again at once, before the land thread has woken up.
        for _ in range(20):
            run_schedule(
                self.lock_class(),
                "a0W . a1L . r0W a0W . r1L . r0W",
                {0: [(0, 0, 2), (2, 3, 4)], 1: [(1, 2, 3)]},
            )

    def test_random_schedules_match_brute_force(self):
        rng = random.Random(2026)
        for _ in range(40):
            crew = Crew(self.lock_class(), 7)
            requests = []  # [thread, mode, granted] in arrival order
            for step in range(60):
                busy = {r[0] for r in requests}
                free = [w for w in range(7) if w not in busy]
                granted = [r for r in requests if r[2]]
                if step < 20 and free and (not granted or rng.random() < 0.65):
                    who, mode = rng.choice(free), rng.choice(list(MODES.values()))
                    requests.append([who, mode, False])
                    crew.put(who, "a", mode)
                elif granted:
                    gone = rng.choice(granted)
                    requests.remove(gone)
                    crew.put(gone[0], "r", gone[1])
                    crew.wait_until(
                        lambda: crew.log[gone[0]][-1][1] == "idle", lambda: "release"
                    )
                else:
                    break
                # Brute force: a request may enter when no earlier request of
                # another mode is unfinished, and no holder has another mode.
                for i, request in enumerate(requests):
                    if all(r[1] == request[1] for r in requests[:i]):
                        request[2] = True
                want = {r[0]: r[1] for r in requests if r[2]}
                crew.wait_until(
                    lambda: want.items() <= crew.holders.items(),
                    lambda: f"want {want}, got {crew.holders}",
                )
                for who, _mode, is_granted in requests:
                    if not is_granted:
                        # An idle worker also sits in a wait, on its job queue.
                        crew.wait_until(
                            lambda: crew.log[who]
                            and crew.log[who][-1][1] == "acquiring",
                            lambda: "start",
                        )
                        crew.wait_parked(who)
                time.sleep(0.0005)
                self.assertEqual(crew.holders, want)
            self.assertEqual(requests, [])
            crew.close()


class FairModalLockTest(FairScheduleMixin, unittest.TestCase):
    lock_class = FairModalLock


class TimedFairModalLockTest(FairScheduleMixin, unittest.TestCase):
    lock_class = TimedFairModalLock

    def start(self, lock, results, name, *args):
        def work():
            try:
                results[name] = lock.acquire(*args)
            except BaseException as error:
                results[name] = repr(error)

        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        end = time.monotonic() + DEADLINE
        while name not in results and time.monotonic() < end:
            frame = sys._current_frames().get(thread.ident)
            if frame is not None and frame.f_code.co_name == "wait":
                break  # it is waiting, so its place in line is fixed
            time.sleep(0.0001)
        return thread

    def finish(self, thread):
        thread.join(DEADLINE)
        self.assertFalse(thread.is_alive(), "a waiter is still blocked")

    def test_returns_true_or_false(self):
        lock = TimedFairModalLock()
        self.assertIs(lock.acquire("water"), True)
        self.assertIs(lock.acquire("water", 0), True)
        self.assertIs(lock.acquire("land", 0), False)
        self.assertIs(lock.acquire("land", 0.01), False)
        lock.release("water")
        lock.release("water")
        self.assertIs(lock.acquire("land", 0), True)
        lock.release("land")
        with self.assertRaises(RuntimeError):
            lock.release("land")

    def test_bad_timeout(self):
        lock = TimedFairModalLock()
        for bad in (-1, -0.001, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                lock.acquire("water", bad)
        with self.assertRaises(RuntimeError):
            lock.release("water")

    def test_giving_up_frees_the_waiters_behind(self):
        lock, results = TimedFairModalLock(), {}
        lock.acquire("water")
        land = self.start(lock, results, "land", "land", 0.05)
        water = self.start(lock, results, "water", "water")
        self.finish(land)
        self.finish(water)  # while the first water hold is still in place
        self.assertEqual(results, {"land": False, "water": True})
        lock.release("water")
        self.assertFalse(lock.acquire("land", 0))
        lock.release("water")
        self.assertTrue(lock.acquire("land", 0))

    def test_giving_up_lets_two_groups_enter_together(self):
        lock, results = TimedFairModalLock(), {}
        lock.acquire("water")
        first = self.start(lock, results, "first", "land")
        lava = self.start(lock, results, "lava", "lava", 0.05)
        second = self.start(lock, results, "second", "land")
        self.finish(lava)
        self.assertEqual(results, {"lava": False})
        lock.release("water")
        self.finish(first)
        self.finish(second)
        self.assertEqual(results, {"lava": False, "first": True, "second": True})

    def test_one_of_a_group_gives_up(self):
        lock, results = TimedFairModalLock(), {}
        lock.acquire("water")
        stays = self.start(lock, results, "stays", "land")
        leaves = self.start(lock, results, "leaves", "land", 0.02)
        self.finish(leaves)
        self.assertFalse(lock.acquire("water", 0))  # land still waits
        lock.release("water")
        self.finish(stays)
        self.assertEqual(results, {"stays": True, "leaves": False})
        lock.release("land")
        self.assertTrue(lock.acquire("lava", 0))

    def interrupt_a_land_wait(self, lock, before_raising):
        class Interrupted(Exception):
            pass

        def handler(_number, _frame):
            before_raising()
            raise Interrupted

        old = signal.signal(signal.SIGALRM, handler)
        try:
            signal.setitimer(signal.ITIMER_REAL, 0.1)
            with self.assertRaises(Interrupted):
                lock.acquire("land", DEADLINE)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, old)

    @unittest.skipUnless(hasattr(signal, "setitimer"), "needs POSIX signals")
    def test_exception_during_the_wait_leaves_no_trace(self):
        lock = TimedFairModalLock()
        lock.acquire("water")
        self.interrupt_a_land_wait(lock, lambda: None)
        self.assertTrue(lock.acquire("water", 0))
        lock.release("water")
        lock.release("water")
        self.assertTrue(lock.acquire("lava", 0))

    @unittest.skipUnless(hasattr(signal, "setitimer"), "needs POSIX signals")
    def test_exception_just_after_the_grant_leaves_no_trace(self):
        # The release grants land to the waiter, and then the waiter fails.
        lock = TimedFairModalLock()
        lock.acquire("water")
        self.interrupt_a_land_wait(lock, lambda: lock.release("water"))
        with self.assertRaises(RuntimeError):
            lock.release("land")
        self.assertTrue(lock.acquire("lava", 0))


class SharedRulesTest(unittest.TestCase):
    CLASSES = (ModalLock, FairModalLock, TimedFairModalLock)

    def test_bad_release_changes_nothing(self):
        for cls in self.CLASSES:
            with self.subTest(cls=cls.__name__):
                lock = cls()
                with self.assertRaises(RuntimeError):
                    lock.release("water")
                lock.acquire("water")
                with self.assertRaises(RuntimeError):
                    lock.release("land")
                lock.release("water")  # the good hold survived
                with self.assertRaises(RuntimeError):
                    lock.release("water")
                lock.acquire("land")
                lock.release("land")

    def test_mode_must_be_a_string(self):
        for cls in self.CLASSES:
            for bad in (None, 0, b"water", ["water"]):
                with self.subTest(cls=cls.__name__, bad=bad):
                    lock = cls()
                    with self.assertRaises(ValueError):
                        lock.acquire(bad)
                    with self.assertRaises(ValueError):
                        lock.release(bad)

    def test_any_string_is_a_mode(self):
        for cls in self.CLASSES:
            with self.subTest(cls=cls.__name__):
                lock = cls()
                lock.acquire("")
                with self.assertRaises(RuntimeError):
                    lock.release("Water")
                lock.release("")

    def test_another_thread_may_release(self):
        for cls in self.CLASSES:
            with self.subTest(cls=cls.__name__):
                lock = cls()
                lock.acquire("water")
                helper = threading.Thread(target=lock.release, args=("water",))
                helper.start()
                helper.join(DEADLINE)
                with self.assertRaises(RuntimeError):
                    lock.release("water")

    def test_stress(self):
        old = sys.getswitchinterval()
        sys.setswitchinterval(1e-5)
        try:
            for cls in self.CLASSES:
                with self.subTest(cls=cls.__name__):
                    self.stress(cls)
        finally:
            sys.setswitchinterval(old)

    def stress(self, cls):
        lock, guard = cls(), threading.Lock()
        inside = dict.fromkeys(MODES.values(), 0)
        errors = []
        timed = cls is TimedFairModalLock

        def work(seed):
            rng = random.Random(seed)
            try:
                for _ in range(150):
                    mode = rng.choice(list(inside))
                    if timed and rng.random() < 0.5:
                        if not lock.acquire(mode, rng.random() * 0.0005):
                            continue
                    else:
                        lock.acquire(mode)
                    with guard:
                        inside[mode] += 1
                        if sum(n > 0 for n in inside.values()) != 1:
                            errors.append(dict(inside))
                    with guard:
                        inside[mode] -= 1
                    lock.release(mode)
            except BaseException as error:
                errors.append(repr(error))

        threads = [
            threading.Thread(target=work, args=(i,), daemon=True) for i in range(8)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(DEADLINE)
        self.assertFalse(any(t.is_alive() for t in threads), "deadlock")
        self.assertEqual(errors, [])
        for mode in inside:  # every hold was returned
            with self.assertRaises(RuntimeError):
                lock.release(mode)


if __name__ == "__main__":
    unittest.main()

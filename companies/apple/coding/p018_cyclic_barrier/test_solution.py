"""Tests for the reusable barrier. Every blocking step has a deadline, so a bug cannot hang the run."""
from __future__ import annotations

import json
import random
import sys
import threading
import time
import unittest
from unittest import mock

from solution import (
    MAX_PARTIES,
    MAX_ROUNDS,
    CyclicBarrier,
    LockOnlyBarrier,
    PollingBarrier,
    run_json,
    run_rounds,
)

BARRIER_TYPES = (CyclicBarrier, LockOnlyBarrier, PollingBarrier)
FULL_DEADLINE = 5.0  # Seconds before a blocked thread counts as stuck.
SHORT_DEADLINE = 0.3  # Used once something was stuck, so that a broken barrier fails fast.
stuck_reports = []
WORKER = "team-worker"


def deadline():
    """Return how many seconds the next blocking step may take."""
    return SHORT_DEADLINE if stuck_reports else FULL_DEADLINE


def report_stuck(what):
    """Remember that something was stuck, and return the error to raise."""
    stuck_reports.append(what)
    return AssertionError(f"{what} is stuck")


class NoBarrier:
    """A broken barrier that never holds anyone."""

    def __init__(self, parties: int) -> None:
        pass

    def wait(self) -> None:
        pass


class RaisingBarrier(NoBarrier):
    def wait(self) -> None:
        raise RuntimeError("planned failure")


class RoundListBarrier:
    """Brute force: keep one counter per round forever, and poll the counter of your round."""

    def __init__(self, parties: int) -> None:
        self.parties = parties
        self.calls = 0
        self.lock = threading.Lock()

    def wait(self) -> None:
        with self.lock:
            my_round = self.calls // self.parties
            self.calls += 1
        while self.calls < (my_round + 1) * self.parties:
            time.sleep(0)


def run_with_deadline(function, *args):
    """Return function(*args), and raise AssertionError if it does not finish in time."""
    box = {}

    def call():
        try:
            box["value"] = function(*args)
        except BaseException as error:
            box["error"] = error

    thread = threading.Thread(target=call, daemon=True)
    thread.start()
    thread.join(deadline())
    if thread.is_alive():
        raise report_stuck("the call")
    if "error" in box:
        raise box["error"]
    return box["value"]


def run_team(make_barrier, parties, rounds, seed=None):
    """Send a team through the barrier and return the log of (kind, round, thread) events."""
    log = []
    errors = []
    log_lock = threading.Lock()
    holder = {}

    def work(index):
        rng = random.Random(f"{seed}-{index}")
        try:
            for r in range(rounds):
                if seed is not None and rng.random() < 0.2:
                    time.sleep(rng.random() * 0.001)
                with log_lock:
                    log.append(("arrive", r, index))
                holder["barrier"].wait()
                with log_lock:
                    log.append(("pass", r, index))
        except Exception as error:
            errors.append(error)

    # The threads exist before the barrier, so a test may restrict what the barrier builds.
    threads = [
        threading.Thread(target=work, args=(i,), name=f"{WORKER}-{i}", daemon=True)
        for i in range(parties)
    ]
    holder["barrier"] = make_barrier(parties)
    for thread in threads:
        thread.start()
    end = time.monotonic() + deadline()
    for thread in threads:
        thread.join(max(0.0, end - time.monotonic()))
    if errors:
        raise errors[0]
    if any(thread.is_alive() for thread in threads):
        raise report_stuck("the team")
    return log


def rounds_are_separate(log, parties, rounds):
    """Check from the log alone that nobody passed a round before its last arrival."""
    arrived = [0] * rounds
    passed = [0] * rounds
    for kind, r, _ in log:
        if kind == "arrive":
            arrived[r] += 1
        else:
            if arrived[r] != parties:
                return False
            passed[r] += 1
    return arrived == passed == [parties] * rounds


class DriverTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            run_with_deadline(run_json, '{"parties":3,"rounds":2}'),
            '{"passed":[3,3],"valid":true}',
        )

    def test_own_examples(self):
        self.assertEqual(
            run_with_deadline(run_json, '{"parties":1,"rounds":4}'),
            '{"passed":[1,1,1,1],"valid":true}',
        )
        self.assertEqual(
            run_with_deadline(run_json, '{"parties":5,"rounds":0}'),
            '{"passed":[],"valid":true}',
        )

    def test_limits_from_the_question(self):
        self.assertEqual((MAX_PARTIES, MAX_ROUNDS), (32, 1000))
        self.assertEqual(
            run_with_deadline(run_rounds, 32, 100), {"passed": [32] * 100, "valid": True}
        )
        self.assertEqual(
            run_with_deadline(run_rounds, 2, 1000), {"passed": [2] * 1000, "valid": True}
        )

    def test_driver_accepts_every_barrier_type(self):
        for kind in BARRIER_TYPES:
            with self.subTest(kind=kind.__name__):
                self.assertEqual(
                    run_with_deadline(run_rounds, 4, 50, kind),
                    {"passed": [4] * 50, "valid": True},
                )

    def test_driver_reports_early_release(self):
        # One run could look fine by luck, so the test allows many tries.
        for _ in range(200):
            result = run_with_deadline(run_rounds, 8, 20, NoBarrier)
            self.assertEqual(result["passed"], [8] * 20)
            if not result["valid"]:
                return
        self.fail("the driver never noticed a barrier that holds nobody")

    def test_driver_raises_errors_from_wait(self):
        with self.assertRaisesRegex(RuntimeError, "planned failure"):
            run_with_deadline(run_rounds, 3, 2, RaisingBarrier)

    def test_bad_driver_input(self):
        for parties, rounds in [(0, 1), (-1, 1), (33, 1), (2, -1), (2, 1001),
                                (True, 1), (2, False), (2.0, 1), ("2", 1), (None, 1)]:
            with self.subTest(parties=parties, rounds=rounds), self.assertRaises(ValueError):
                run_with_deadline(run_rounds, parties, rounds)

    def test_key_order_spaces_and_huge_values(self):
        self.assertEqual(
            run_with_deadline(run_json, ' { "rounds" : 1 , "parties" : 2 } '),
            '{"passed":[2],"valid":true}',
        )
        for parties, rounds in [(10**400, 1), (2, 10**400), (-(10**400), 1)]:
            with self.subTest(rounds=rounds > 1), self.assertRaises(ValueError):
                run_with_deadline(run_rounds, parties, rounds)

    def test_bad_json(self):
        bad = ["", "{", "[]", "3", "{}", '{"parties":2}', '{"rounds":2}',
               '{"parties":2,"rounds":1,"x":0}', '{"parties":"2","rounds":1}',
               '{"parties":true,"rounds":1}', '{"parties":0,"rounds":1}',
               '{"parties":\u0662,"rounds":1}', "[" * 200_000]
        for text in bad:
            with self.subTest(text=text[:40]), self.assertRaises(ValueError):
                run_with_deadline(run_json, text)


class BarrierTests(unittest.TestCase):
    def test_bad_parties(self):
        for kind in BARRIER_TYPES:
            for parties in (0, -1, 1.0, "2", None, True):
                with self.subTest(kind=kind.__name__, parties=parties):
                    with self.assertRaises(ValueError):
                        kind(parties)

    def test_one_party_never_blocks_and_returns_none(self):
        for kind in BARRIER_TYPES:
            with self.subTest(kind=kind.__name__):
                barrier = kind(1)
                for _ in range(10):
                    self.assertIsNone(run_with_deadline(barrier.wait))

    def test_unfinished_round_holds_until_the_last_call(self):
        for kind in BARRIER_TYPES:
            with self.subTest(kind=kind.__name__):
                barrier = kind(3)
                done = []
                threads = [
                    threading.Thread(target=lambda b=barrier, d=done: (b.wait(), d.append(1)),
                                     daemon=True)
                    for _ in range(2)
                ]
                for thread in threads:
                    thread.start()
                time.sleep(0.02)
                self.assertEqual(done, [])
                run_with_deadline(barrier.wait)
                for thread in threads:
                    thread.join(deadline())
                self.assertEqual(len(done), 2)

    def test_class_itself_has_no_upper_limit(self):
        for kind in BARRIER_TYPES:
            with self.subTest(kind=kind.__name__):
                log = run_team(kind, 40, 3)
                self.assertTrue(rounds_are_separate(log, 40, 3))

    def test_fast_reentry_many_rounds(self):
        # Threads re-enter at once, so a round that leaks into the next one shows up here.
        for kind in BARRIER_TYPES:
            for parties in (2, 3, 8):
                with self.subTest(kind=kind.__name__, parties=parties):
                    log = run_team(kind, parties, 200)
                    self.assertTrue(rounds_are_separate(log, parties, 200))

    def test_frequent_thread_switches(self):
        """Switch threads after almost every step, so that a small gap in the logic shows."""
        old_interval = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            for kind in BARRIER_TYPES:
                with self.subTest(kind=kind.__name__):
                    log = run_team(kind, 4, 1000)
                    self.assertTrue(rounds_are_separate(log, 4, 1000))
        finally:
            sys.setswitchinterval(old_interval)

    def test_two_barriers_do_not_share_state(self):
        for kind in BARRIER_TYPES:
            with self.subTest(kind=kind.__name__):
                first, second = kind(2), kind(2)
                done = []
                for barrier in (first, second):
                    threading.Thread(
                        target=lambda b=barrier, d=done: (b.wait(), d.append(1)), daemon=True
                    ).start()
                time.sleep(0.02)
                self.assertEqual(done, [])
                run_with_deadline(first.wait)
                run_with_deadline(second.wait)

    def test_wake_without_a_reason(self):
        """A waiter that wakes too soon must go back to waiting."""
        real_wait = threading.Condition.wait

        def jumpy_wait(condition, timeout=None):
            if threading.current_thread().name.startswith(WORKER):
                real_wait(condition, 0.0002)
                return True
            return real_wait(condition, timeout)

        with mock.patch.object(threading.Condition, "wait", jumpy_wait):
            log = run_team(CyclicBarrier, 4, 40, seed=7)
        self.assertTrue(rounds_are_separate(log, 4, 40))

    def test_waiter_that_misses_two_whole_rounds(self):
        """Hold one woken waiter back while other threads finish the next round too.

        A flag that only flips between two values looks unchanged to that waiter.
        """
        real_wait, real_sleep = threading.Condition.wait, time.sleep
        for kind in (CyclicBarrier, PollingBarrier):
            for extra_rounds in (1, 2, 3):
                hold = threading.Lock()
                hold.acquire()
                asleep = []

                def pause():
                    with hold:
                        pass

                def slow_wait(condition, timeout=None):
                    if threading.current_thread().name != "slow":
                        return real_wait(condition, timeout)
                    asleep.append(True)
                    result = real_wait(condition, timeout)
                    condition.release()
                    pause()
                    condition.acquire()
                    return result

                def slow_sleep(seconds):
                    if threading.current_thread().name == "slow":
                        asleep.append(True)
                        pause()
                    else:
                        real_sleep(seconds)

                with self.subTest(kind=kind.__name__, extra_rounds=extra_rounds), \
                        mock.patch.object(threading.Condition, "wait", slow_wait), \
                        mock.patch("time.sleep", slow_sleep):
                    barrier = kind(2)
                    slow = threading.Thread(target=barrier.wait, name="slow", daemon=True)
                    slow.start()
                    end = time.monotonic() + deadline()
                    while not asleep and time.monotonic() < end:
                        real_sleep(0.0002)
                    run_with_deadline(barrier.wait)  # This completes the slow waiter's round.
                    for _ in range(extra_rounds):
                        partner = threading.Thread(target=barrier.wait, daemon=True)
                        partner.start()
                        run_with_deadline(barrier.wait)
                        partner.join(deadline())
                        self.assertFalse(partner.is_alive())
                    hold.release()
                    slow.join(deadline())
                    if slow.is_alive():
                        raise report_stuck("the slow waiter")

    def test_only_allowed_tools(self):
        """The ready-made barrier is banned, and two classes may use plain locks only."""
        banned = {
            CyclicBarrier: ["Barrier"],
            LockOnlyBarrier: ["Barrier", "Condition", "Event", "Semaphore", "BoundedSemaphore"],
            PollingBarrier: ["Barrier", "Condition", "Event", "Semaphore", "BoundedSemaphore"],
        }
        for kind, names in banned.items():
            building = []

            def guard(name, real):
                def make(*args, **kwargs):
                    in_worker = threading.current_thread().name.startswith(WORKER)
                    if in_worker or building:
                        raise AssertionError(f"{kind.__name__} used threading.{name}")
                    return real(*args, **kwargs)
                return make

            def build(parties):
                building.append(True)
                try:
                    return kind(parties)
                finally:
                    building.clear()

            fakes = {name: guard(name, getattr(threading, name)) for name in names}
            with self.subTest(kind=kind.__name__), mock.patch.multiple(threading, **fakes):
                log = run_team(build, 3, 5)
                self.assertTrue(rounds_are_separate(log, 3, 5))


class RandomTests(unittest.TestCase):
    def test_one_call_at_a_time_against_grouping(self):
        """Start calls one by one. Brute force cuts the call list into full groups."""
        rng = random.Random(18)
        for kind in BARRIER_TYPES:
            for _ in range(6):
                parties = rng.randint(1, 6)
                calls = parties * rng.randint(1, 4) + rng.randint(0, parties - 1)
                with self.subTest(kind=kind.__name__, parties=parties, calls=calls):
                    self.check_grouping(kind(parties), parties, calls)

    def check_grouping(self, barrier, parties, calls):
        returned = []
        started = []

        def one_call(index):
            barrier.wait()
            returned.append(index)

        for index in range(calls):
            started.append(index)
            threading.Thread(target=one_call, args=(index,), daemon=True).start()
            expected = []
            for start in range(0, len(started), parties):
                group = started[start:start + parties]
                if len(group) == parties:
                    expected.extend(group)
            end = time.monotonic() + deadline()
            while len(returned) < len(expected) and time.monotonic() < end:
                time.sleep(0.0002)
            if len(returned) < len(expected):
                raise report_stuck("a full group")
            time.sleep(0.002)  # Leave time for a wrong extra release to appear.
            self.assertEqual(sorted(returned), expected)
        # Fill the last group, so that no thread stays blocked after the test.
        for _ in range(-calls % parties):
            threading.Thread(target=barrier.wait, daemon=True).start()

    def test_random_teams_against_round_list(self):
        rng = random.Random(2026)
        for case in range(12):
            parties, rounds = rng.randint(1, 8), rng.randint(0, 25)
            brute = run_team(RoundListBarrier, parties, rounds, seed=case)
            self.assertTrue(rounds_are_separate(brute, parties, rounds))
            for kind in BARRIER_TYPES:
                with self.subTest(kind=kind.__name__, parties=parties, rounds=rounds):
                    log = run_team(kind, parties, rounds, seed=case)
                    self.assertTrue(rounds_are_separate(log, parties, rounds))
                    self.assertEqual(sorted(log), sorted(brute))

    def test_random_driver_results(self):
        rng = random.Random(99)
        for _ in range(15):
            parties, rounds = rng.randint(1, 10), rng.randint(0, 40)
            text = json.dumps({"rounds": rounds, "parties": parties})
            self.assertEqual(
                json.loads(run_with_deadline(run_json, text)),
                {"passed": [parties] * rounds, "valid": True},
            )


if __name__ == "__main__":
    unittest.main()

"""Tests for c012. They import only from the module `solution`."""
from __future__ import annotations

import inspect
import os
import random
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from solution import (
    ConcurrentKeyCallCounter,
    EstimatingKeyCallCounter,
    KeyCallCounter,
    SharedKeyCallCounter,
    ThreadSafeKeyCallCounter,
)


class BruteForceCounter:
    """Keep the full call log and rescan it for every answer."""

    def __init__(self):
        self.log = []

    def count(self, key):
        self.log.append(key)
        return self.peek(key)

    def peek(self, key):
        return sum(1 for old in self.log if old == key)


class YieldingKey:
    """A key whose hash hands the processor to another thread.

    Any gap between reading a count and writing it back then shows up as a lost call."""

    def __init__(self, name):
        self.name = name

    def __hash__(self):
        time.sleep(0.00002)
        return hash(self.name)

    def __eq__(self, other):
        return isinstance(other, YieldingKey) and self.name == other.name


class BlockingKey:
    """A key whose comparison waits for a gate, so one call can be held in the middle."""

    def __init__(self, gate, entered):
        self.gate, self.entered = gate, entered

    def __hash__(self):
        return 7

    def __eq__(self, other):
        if not isinstance(other, BlockingKey):
            return NotImplemented
        self.entered.set()
        self.gate.wait(8)
        return True


class SlowConnection(sqlite3.Connection):
    """Pause after each statement, so that a gap between two statements is easy to hit.

    A solution that stores its counts without sqlite3 never meets this class."""

    def execute(self, *args):
        cursor = super().execute(*args)
        time.sleep(0.0002)
        return cursor


def run_threads(jobs):
    """Run every job at once, wait for all of them, and re-raise the first error."""
    errors = []
    barrier = threading.Barrier(len(jobs))

    def wrapped(job):
        try:
            barrier.wait(5)
            job()
        except BaseException as exc:  # reported in the main thread below
            errors.append(exc)

    threads = [threading.Thread(target=wrapped, args=(j,), daemon=True) for j in jobs]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    if errors:
        raise errors[0]
    if any(t.is_alive() for t in threads):
        raise AssertionError("a thread did not finish")


class CounterChecks:
    """Checks that every exact counter must pass. Subclasses supply make()."""

    def make(self):
        raise NotImplementedError

    def test_example_mixed_keys(self):
        c = self.make()
        calls = ["AAPL", "MSFT", "AAPL", "AAPL", "MSFT"]
        self.assertEqual([c.count(k) for k in calls], [1, 1, 2, 3, 2])

    def test_example_peek_does_not_count(self):
        c = self.make()
        self.assertEqual(c.peek("AAPL"), 0)
        self.assertEqual(c.peek("AAPL"), 0)
        self.assertEqual(c.count("AAPL"), 1)
        self.assertEqual(c.peek("AAPL"), 1)
        self.assertEqual(c.count("AAPL"), 2)

    def test_text_keys_are_exact(self):
        c = self.make()
        keys = ["", " ", "a", "A", "a ", "\u00e9", "e\u0301", "a\0b", "a\0c", "1", "01"]
        for expected in (1, 2):
            for key in keys:
                self.assertEqual(c.count(key), expected, repr(key))

    def test_two_counters_are_independent(self):
        a, b = self.make(), self.make()
        a.count("k")
        a.count("k")
        self.assertEqual(b.count("k"), 1)

    def test_bad_key_raises_and_counter_still_works(self):
        c = self.make()
        with self.assertRaises(TypeError):
            c.count([1, 2])
        self.assertEqual(c.count("k"), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(4):
            c, slow = self.make(), BruteForceCounter()
            keys = [f"k{i}" for i in range(rng.randint(1, 8))]
            for _ in range(100):
                key = rng.choice(keys)
                if rng.random() < 0.7:
                    self.assertEqual(c.count(key), slow.count(key))
                else:
                    self.assertEqual(c.peek(key), slow.peek(key))


class HashableKeyChecks:
    def test_python_equality_decides_what_one_key_is(self):
        c = self.make()
        self.assertEqual([c.count(k) for k in (1, 1.0, True, "1", (1, 2), (1, 2), None, -1, -2)],
                         [1, 2, 3, 1, 1, 2, 1, 1, 1])


class ThreadChecks:
    """Each of the N calls on a key must return a different number from 1 to N."""

    make_key = staticmethod(YieldingKey)
    calls_per_thread = 150
    thread_count = 8

    def hammer(self, names):
        c = self.make()
        got = [[] for _ in range(self.thread_count)]

        def job(slot):
            rng = random.Random(slot)
            for _ in range(self.calls_per_thread):
                name = rng.choice(names)
                got[slot].append((name, c.count(self.make_key(name))))

        run_threads([lambda s=s: job(s) for s in range(self.thread_count)])
        for name in names:
            every = sorted(n for part in got for k, n in part if k == name)
            self.assertEqual(every, list(range(1, len(every) + 1)))
            self.assertEqual(c.peek(self.make_key(name)), len(every))
            for part in got:  # one thread must see its own answers rise
                mine = [n for k, n in part if k == name]
                self.assertEqual(mine, sorted(mine))

    def test_threads_on_one_hot_key(self):
        self.hammer(["hot"])

    def test_threads_on_several_keys(self):
        self.hammer(["a", "b", "c", "d", "e"])

    def test_threads_race_on_first_insert(self):
        for _ in range(10):
            c, got = self.make(), []
            run_threads([lambda c=c, got=got: got.append(c.count(self.make_key("new")))] * 6)
            self.assertEqual(sorted(got), [1, 2, 3, 4, 5, 6])


class TestBase(CounterChecks, HashableKeyChecks, unittest.TestCase):
    def make(self):
        return KeyCallCounter()


class TestThreadSafe(CounterChecks, HashableKeyChecks, ThreadChecks, unittest.TestCase):
    def make(self):
        return ThreadSafeKeyCallCounter()


class TestConcurrent(CounterChecks, HashableKeyChecks, ThreadChecks, unittest.TestCase):
    def make(self):
        return ConcurrentKeyCallCounter(4)

    def test_level_one_still_works(self):
        c = ConcurrentKeyCallCounter(1)
        self.assertEqual([c.count(k) for k in ("a", "b", "a")], [1, 1, 2])

    def test_bad_level(self):
        for bad in (0, -1, 2.0, "4", True, None):
            with self.assertRaises(ValueError, msg=repr(bad)):
                ConcurrentKeyCallCounter(bad)

    def test_a_stuck_call_does_not_block_every_other_key(self):
        c = ConcurrentKeyCallCounter(8)
        gate, entered, progress = threading.Event(), threading.Event(), threading.Event()
        c.count(BlockingKey(gate, entered))
        stuck = threading.Thread(target=lambda: c.count(BlockingKey(gate, entered)), daemon=True)
        others = [threading.Thread(target=lambda i=i: (c.count(f"other{i}"), progress.set()), daemon=True)
                  for i in range(64)]
        stuck.start()
        try:
            self.assertTrue(entered.wait(5), "the second call never compared its key")
            for t in others:
                t.start()
            self.assertTrue(progress.wait(3), "no other key made progress")
            self.assertTrue(stuck.is_alive())
        finally:
            gate.set()
        for t in [stuck, *others]:
            t.join(5)
        self.assertEqual([c.peek(f"other{i}") for i in range(64)], [1] * 64)


CHILD = """
import runpy, sys
source, path, calls, tag = sys.argv[1:]
counter = runpy.run_path(source, run_name="child")["SharedKeyCallCounter"](path)
print("ready", 0, flush=True)
sys.stdin.readline()  # wait for the parent, so that all processes start together
for i in range(int(calls)):
    # Every process sends the same shared ids, and its own private calls.
    print("hot", counter.count("hot"))
    print("once", counter.count("once", request_id=f"r{i}"))
    print("own", counter.count("own" + tag))
counter.close()
"""


class TestShared(CounterChecks, ThreadChecks, unittest.TestCase):
    make_key = staticmethod(str)
    calls_per_thread = 25
    thread_count = 4

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.made = 0

    def open(self, name):
        c = SharedKeyCallCounter(os.path.join(self.folder.name, name))
        self.addCleanup(c.close)
        return c

    def make(self):
        self.made += 1
        return self.open(f"counter{self.made}.db")

    def test_two_openers_see_one_count(self):
        a, b = self.open("same.db"), self.open("same.db")
        self.assertEqual([a.count("k"), b.count("k"), a.count("k")], [1, 2, 3])
        self.assertEqual(b.peek("k"), 3)

    def test_counts_survive_close_and_reopen(self):
        a = self.open("same.db")
        a.count("k")
        a.count("k", request_id="r1")
        a.close()
        b = self.open("same.db")
        self.assertEqual(b.count("k", request_id="r1"), 2)
        self.assertEqual(b.count("k"), 3)

    def test_repeated_request_counts_once(self):
        c = self.make()
        self.assertEqual(c.count("k", request_id="r1"), 1)
        self.assertEqual(c.count("k", request_id="r2"), 2)
        self.assertEqual(c.count("k", request_id="r1"), 1)  # the first answer again
        self.assertEqual(c.peek("k"), 2)
        self.assertEqual(c.count("k", request_id=""), 3)  # an empty id is still an id
        self.assertEqual(c.count("k", request_id=""), 3)

    def test_request_id_reused_for_another_key(self):
        c = self.make()
        c.count("a", request_id="r1")
        with self.assertRaises(ValueError):
            c.count("b", request_id="r1")
        self.assertEqual((c.peek("a"), c.peek("b")), (1, 0))
        self.assertEqual(c.count("b"), 1)

    def test_only_text_is_accepted(self):
        c = self.make()
        for bad in (1, None, b"k", ("k",)):
            with self.assertRaises(TypeError):
                c.count(bad)
            with self.assertRaises(TypeError):
                c.peek(bad)
        with self.assertRaises(TypeError):
            c.count("k", request_id=5)
        self.assertEqual(c.peek("k"), 0)

    def test_text_without_utf8_form_changes_nothing(self):
        c = self.make()
        with self.assertRaises(ValueError):
            c.count("\ud800")
        with self.assertRaises(ValueError):
            c.peek("\ud800")
        with self.assertRaises(ValueError):
            c.count("k", request_id="\udfff")  # the count must not go up without its id
        self.assertEqual(c.peek("k"), 0)
        self.assertEqual(c.count("k"), 1)

    def test_a_blocked_call_times_out_and_counts_nothing(self):
        path = os.path.join(self.folder.name, "busy.db")
        c = SharedKeyCallCounter(path, timeout_seconds=0.05)
        self.addCleanup(c.close)
        other = sqlite3.connect(path, isolation_level=None)
        self.addCleanup(other.close)
        other.execute("BEGIN EXCLUSIVE")  # another application is stuck in a write
        with self.assertRaises(Exception):
            c.count("k")
        other.execute("ROLLBACK")
        self.assertEqual(c.count("k"), 1)

    def test_many_openers_race(self):
        """Each thread opens the file for itself, as a separate application would."""
        openers, calls = 6, 30
        real_connect = sqlite3.connect
        with mock.patch("sqlite3.connect",
                        lambda *a, **k: real_connect(*a, **{"factory": SlowConnection, **k})):
            counters = [self.open("race.db") for _ in range(openers)]
        plain, tagged = [], []

        def job(slot):
            rng = random.Random(slot)
            for i in range(calls):
                time.sleep(rng.random() * 0.0005)  # stop one thread from taking long turns
                plain.append(counters[slot].count("plain"))
                tagged.append(counters[slot].count("tagged", request_id=f"{slot}-{i}"))

        run_threads([lambda s=s: job(s) for s in range(openers)])
        self.assertEqual(sorted(plain), list(range(1, openers * calls + 1)))
        self.assertEqual(sorted(tagged), list(range(1, openers * calls + 1)))

    def test_real_processes(self):
        path = os.path.join(self.folder.name, "processes.db")
        source = inspect.getfile(SharedKeyCallCounter)
        processes, calls = 4, 20
        children = [
            subprocess.Popen([sys.executable, "-c", CHILD, source, path, str(calls), str(p)],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            for p in range(processes)
        ]
        got = {"hot": [], "once": [], "own": []}
        for child in children:
            self.assertEqual(child.stdout.readline().strip(), "ready 0")
        for child in children:
            child.stdin.write("go\n")
            child.stdin.flush()
        for child in children:
            out, err = child.communicate(timeout=30)
            self.assertEqual(child.returncode, 0, err)
            for line in out.splitlines():
                name, n = line.split()
                got[name].append(int(n))
        total = processes * calls
        self.assertEqual(sorted(got["hot"]), list(range(1, total + 1)))
        # Each shared id was sent by all four processes and counted once.
        self.assertEqual(sorted(got["once"]), sorted(list(range(1, calls + 1)) * processes))
        self.assertEqual(got["own"], list(range(1, calls + 1)) * processes)
        self.assertEqual(self.open("processes.db").peek("once"), calls)


class TestEstimating(unittest.TestCase):
    def test_zero_held_is_exact(self):
        c = EstimatingKeyCallCounter(0)
        for expected in range(1, 6):
            self.assertIsNone(c.record("k"))
            self.assertEqual(c.estimate("k"), expected)
        self.assertEqual(c.estimate("other"), 0)

    def test_error_bound_and_flush_with_random_calls(self):
        rng = random.Random(5)
        for max_held in (1, 2, 7):
            c, slow = EstimatingKeyCallCounter(max_held), BruteForceCounter()
            for _ in range(200):
                key = rng.choice("abc")
                c.record(key)
                slow.count(key)
                missing = [slow.peek(k) - c.estimate(k) for k in "abc"]
                self.assertTrue(all(m >= 0 for m in missing))
                self.assertLessEqual(sum(missing), max_held)
            c.flush()
            c.flush()  # a second flush adds nothing
            self.assertEqual([c.estimate(k) for k in "abc"], [slow.peek(k) for k in "abc"])

    def test_threads_agree_after_every_thread_flushes(self):
        c = EstimatingKeyCallCounter(3)

        def job():
            for _ in range(100):
                c.record(YieldingKey("hot"))
            c.flush()

        run_threads([job] * 6)
        self.assertEqual(c.estimate(YieldingKey("hot")), 600)

    def test_unhashable_key_is_not_recorded(self):
        c = EstimatingKeyCallCounter(1)
        for _ in range(3):
            with self.assertRaises(TypeError):
                c.record([1])
        c.record("k")
        c.flush()
        self.assertEqual(c.estimate("k"), 1)

    def test_bad_limit(self):
        for bad in (-1, 1.5, "3", False, None):
            with self.assertRaises(ValueError, msg=repr(bad)):
                EstimatingKeyCallCounter(bad)


if __name__ == "__main__":
    unittest.main()

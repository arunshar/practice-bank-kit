import concurrent.futures
import random
import sys
import threading
import time
import unittest
from unittest.mock import Mock

from solution import (
    CounterTimeMap,
    KeyLockedTimeMap,
    LiveTimeMap,
    LockedTimeMap,
    NudgedTimeMap,
    ReadWriteLock,
    ReadWriteLockedTimeMap,
    StrictTimeMap,
    TimeMap,
    VersionedStore,
)

THREAD_SAFE = (LockedTimeMap, KeyLockedTimeMap, ReadWriteLockedTimeMap)
EVERY_TIME_MAP = (TimeMap, *THREAD_SAFE)
INF = float("inf")
# None means "use the clock" in TimeMap, and floats and negative times are fine there.
BAD_SECONDS = ("1", "\u0661", True, float("nan"), INF, -INF, 10**400, 1j, b"1")

# "\u0661" is the Arabic-Indic digit one, which int() would accept.
BAD_TIMES = (-1, -100, 1.0, "1", "\u0661", None, True)
BAD_KEYS = ("", None, 3)
BAD_VALUES = (None, 3, b"x")


class BruteStore:
    """Keeps every call in a flat log and scans all of it for each read."""

    def __init__(self):
        self.log = []

    def put(self, key, value, timestamp):
        self.log.append((key, timestamp, value))

    def events(self, key):
        latest = {}
        for k, t, v in self.log:
            if k == key:
                latest[t] = v
        return sorted(latest.items(), key=lambda pair: pair[0])

    def at(self, key, timestamp):
        best_time, best = -INF, None
        for k, t, v in self.log:
            if k == key and best_time <= t <= timestamp:
                best_time, best = t, v
        return best


class FakeClock:
    """A clock that moves only when a test sets it."""

    def __init__(self, now=0):
        self.now = now

    def __call__(self):
        return self.now


class PausingKey(str):
    """A key that stops its first lookup until another thread is done."""

    def __new__(cls, text, inside, resume):
        key = super().__new__(cls, text)
        key.inside, key.resume, key.used = inside, resume, False
        return key

    def __hash__(self):
        if not self.used:
            self.used = True
            self.inside.set()
            # This wait times out when writes exclude each other.
            self.resume.wait(0.2)
        return str.__hash__(self)


def run_threads(jobs):
    """Run every job in its own thread and return the errors they raised."""
    errors = []

    def guarded(job):
        try:
            job()
        except BaseException as error:
            errors.append(error)

    threads = [threading.Thread(target=guarded, args=(j,), daemon=True) for j in jobs]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)
        if thread.is_alive():
            errors.append(RuntimeError("a thread did not finish"))
    return errors


class TimeMapTests(unittest.TestCase):
    """Parts 1 and 2. The rules hold for the three thread-safe classes as well."""

    def test_source_example_1(self):
        t1 = 1678901234.567
        t2, t3 = t1 + 0.1, t1 + 0.2
        for make in EVERY_TIME_MAP:
            s = make()
            self.assertEqual(s.set("user:1:status", "online", t1), t1)
            self.assertEqual(s.get("user:1:status", t2), "online")
            s.set("user:1:status", "away", t3)
            self.assertEqual(s.get("user:1:status", t2 + 0.01), "online")
            self.assertEqual(s.get("user:1:status", t3), "away")
            self.assertEqual(s.get("user:1:status", t1 - 100), "")
            self.assertEqual(s.get("unknown", t3), "")

    def test_source_example_2_fake_clock(self):
        for make in EVERY_TIME_MAP:
            clock = Mock(return_value=1000.0)
            s = make(clock)
            self.assertEqual(s.set("user:status", "online"), 1000.0)
            self.assertEqual(s.get("user:status"), "online")
            clock.return_value = 2000.0
            s.set("user:status", "away")
            self.assertEqual(s.get("user:status"), "away")
            self.assertEqual(s.get("user:status", 1500.0), "online")

    def test_source_example_3_late_writes(self):
        for make in EVERY_TIME_MAP:
            s = make()
            for when, value in ((3000.0, "value3"), (1000.0, "value1"), (2000.0, "value2")):
                s.set("key1", value, when)
            got = [s.get("key1", t) for t in (500.0, 1000.0, 1500.0, 2500.0, 3000.0, 3500.0)]
            self.assertEqual(got, ["", "value1", "value1", "value2", "value3", "value3"])

    def test_source_example_4_equal_times(self):
        for make in EVERY_TIME_MAP:
            s = make()
            s.set("key1", "value2", 1000.0)
            s.set("key1", "value1", 1000.0)
            self.assertEqual(s.get("key1", 1000.0), "value1")
            s.set("key1", "later", 2000.0)
            s.set("key1", "value3", 1000.0)  # a late tie also replaces
            self.assertEqual(s.get("key1", 1999.0), "value3")
            self.assertEqual(s.get("key1", 2000.0), "later")

    def test_edges_of_a_write(self):
        s = TimeMap()
        t = 1678901234.567
        just_before, just_after = t - 2.5e-7, t + 2.5e-7
        self.assertLess(just_before, t)
        s.set("k", "v", t)
        self.assertEqual([s.get("k", x) for x in (just_before, t, just_after)], ["", "v", "v"])

    def test_times_before_1970_and_integers(self):
        s = TimeMap()
        s.set("k", "old", -5)
        s.set("k", "new", 3)
        self.assertEqual([s.get("k", t) for t in (-5.5, -5.0, 2.9, 3.0)], ["", "old", "old", "new"])

    def test_empty_value_and_separate_keys(self):
        s = TimeMap()
        s.set("a", "x", 100.0)
        s.set("a", "", 200.0)
        s.set("b", "y", 1.0)
        self.assertEqual([s.get("a", t) for t in (99.0, 150.0, 200.0)], ["", "x", ""])
        self.assertEqual(s.get("b", 1.0), "y")

    def test_read_uses_the_clock_even_after_a_step_back(self):
        clock = Mock(return_value=2000.0)
        s = TimeMap(clock)
        s.set("k", "a")
        clock.return_value = 1999.0
        self.assertEqual(s.get("k"), "")
        self.assertEqual(s.get("k", 2000.0), "a")

    def test_given_time_does_not_ask_the_clock(self):
        clock = Mock(side_effect=AssertionError("the clock was used"))
        for make in EVERY_TIME_MAP:
            s = make(clock)
            s.set("k", "a", 0.0)
            self.assertEqual(s.get("k", 0.0), "a")

    def test_default_clock_is_the_system_clock_in_seconds(self):
        for make in (*EVERY_TIME_MAP, StrictTimeMap, NudgedTimeMap):
            self.assertLess(abs(make().set("k", "a") - time.time()), 5)

    def test_bad_arguments_change_nothing(self):
        for make in EVERY_TIME_MAP:
            s = make()
            s.set("k", "a", 1.0)
            for t in BAD_SECONDS:
                with self.subTest(make=make, time=t):
                    self.assertRaises(ValueError, s.set, "k", "v", t)
                    self.assertRaises(ValueError, s.get, "k", t)
                    self.assertRaises(ValueError, make(lambda: t).set, "k", "v")
            for k in BAD_KEYS:
                self.assertRaises(ValueError, s.set, k, "v", 1.0)
                self.assertRaises(ValueError, s.get, k, 1.0)
            for v in BAD_VALUES:
                self.assertRaises(ValueError, s.set, "k", v, 2.0)
            self.assertEqual(s.get("k", 9.0), "a")

    def test_unicode_and_case(self):
        s = TimeMap()
        s.set("Key", "\u00e9\U0001f600", 1.0)
        s.set("key", "low", 1.0)
        self.assertEqual(s.get("Key", 1.0), "\u00e9\U0001f600")
        self.assertEqual(s.get("key", 1.0), "low")

    def test_random_against_scan(self):
        rng = random.Random(83)
        for make in EVERY_TIME_MAP:
            for _ in range(60):
                s, brute = make(), BruteStore()
                for step in range(40):
                    key, t = rng.choice("abc"), rng.randint(-20, 20) / 4
                    if rng.random() < 0.5:
                        s.set(key, str(step), t)
                        brute.put(key, str(step), t)
                    else:
                        self.assertEqual(s.get(key, t), brute.at(key, t) or "")

    def test_long_history_is_fast(self):
        s = TimeMap()
        n = 50_000
        began = time.perf_counter()
        for i in range(n):
            s.set("hot", str(i), 2.0 * i)
        for i in range(n):
            self.assertEqual(s.get("hot", 2.0 * i + 1), str(i))
        self.assertLess(time.perf_counter() - began, 4)


class IncreasingTimeTests(unittest.TestCase):
    """Part 3."""

    def test_example_5(self):
        strict, nudged, counter = StrictTimeMap(), NudgedTimeMap(0.5), CounterTimeMap()
        self.assertEqual(strict.set("k", "a", 10.0), 10.0)
        with self.assertRaises(ValueError):
            strict.set("k", "b", 9.0)
        self.assertEqual(strict.get("k", 99.0), "a")
        self.assertEqual([nudged.set("k", v, t) for v, t in (("a", 10.0), ("b", 9.0))], [10.0, 10.5])
        self.assertEqual([nudged.get("k", t) for t in (9.0, 10.0, 10.4, 10.5)], ["", "a", "a", "b"])
        self.assertEqual([counter.set("k", v) for v in "ab"], [1, 2])
        self.assertEqual([counter.get("k", n) for n in (0, 1, 2, 3)], ["", "a", "b", "b"])
        self.assertEqual(counter.get("k"), "b")

    def test_strict_rejects_an_equal_time_for_one_key_only(self):
        s = StrictTimeMap()
        s.set("a", "x", 5.0)
        self.assertRaises(ValueError, s.set, "a", "y", 5.0)
        self.assertEqual(s.get("a", 5.0), "x")
        s.set("b", "z", 1.0)
        self.assertEqual(s.get("b", 1.0), "z")
        s.set("a", "y", 5.000001)
        self.assertEqual(s.get("a", 6.0), "y")

    def test_strict_with_a_clock_that_steps_back(self):
        clock = Mock(return_value=100.0)
        s = StrictTimeMap(clock)
        s.set("k", "a")
        clock.return_value = 99.0
        self.assertRaises(ValueError, s.set, "k", "b")
        clock.return_value = 101.0
        self.assertEqual(s.set("k", "c"), 101.0)

    def test_nudged_times_are_strictly_increasing(self):
        rng = random.Random(6)
        for epsilon in (0.001, 1, 1e-12, 5e-324):
            clock = Mock()
            s = NudgedTimeMap(epsilon, clock)
            stamps = []
            for step in range(200):
                clock.return_value = 1.7e9 + rng.randint(-3, 3) / 1000
                stamps.append(s.set("k", str(step)))
            self.assertTrue(all(a < b for a, b in zip(stamps, stamps[1:])))
            self.assertEqual([s.get("k", t) for t in stamps], [str(n) for n in range(200)])

    def test_nudge_leaves_good_times_and_other_keys_alone(self):
        s = NudgedTimeMap()
        self.assertEqual(s.set("a", "x", 5.0), 5.0)
        self.assertEqual(s.set("b", "y", 5.0), 5.0)
        self.assertEqual(s.set("a", "z", 5.0005), 5.0005)
        self.assertEqual(s.set("a", "w", 5.0), 5.0005 + 0.001)

    def test_nudge_of_an_equal_time_keeps_both_writes(self):
        s = NudgedTimeMap(0.5)
        self.assertEqual([s.set("k", v, 10.0) for v in "abc"], [10.0, 10.5, 11.0])
        self.assertEqual([s.get("k", t) for t in (10.0, 10.5, 11.0)], ["a", "b", "c"])

    def test_no_room_above_the_largest_float(self):
        # No finite time lies above the last one, so the write fails and stores nothing.
        s = NudgedTimeMap()
        s.set("k", "a", sys.float_info.max)
        self.assertRaises(ValueError, s.set, "k", "b", 1.0)
        self.assertEqual(s.get("k", sys.float_info.max), "a")
        self.assertEqual(s.get("k", 1.0), "")
        self.assertEqual(s.set("other", "c", 1.0), 1.0)

    def test_bad_epsilon(self):
        for epsilon in (0, -0.1, *BAD_SECONDS, None):
            with self.subTest(epsilon=epsilon):
                self.assertRaises(ValueError, NudgedTimeMap, epsilon)

    def test_counter_is_per_key(self):
        s = CounterTimeMap()
        self.assertEqual([s.set(k, v) for k, v in (("a", "x"), ("b", "y"), ("a", "z"))], [1, 1, 2])
        self.assertEqual((s.get("a", 1), s.get("b", 1), s.get("b", 9)), ("x", "y", "y"))
        self.assertEqual((s.get("c"), s.get("c", 1)), ("", ""))

    def test_counter_bad_arguments(self):
        s = CounterTimeMap()
        for k in BAD_KEYS:
            self.assertRaises(ValueError, s.set, k, "v")
            self.assertRaises(ValueError, s.get, k)
        for v in BAD_VALUES:
            self.assertRaises(ValueError, s.set, "k", v)
        for version in (-1, 1.0, True, "1"):
            self.assertRaises(ValueError, s.get, "k", version)
        self.assertEqual(s.set("k", "first"), 1)


class PausingSeconds(float):
    """A time that stops in the middle of a write until another thread is done."""

    def __new__(cls, seconds, inside, resume, patience):
        number = super().__new__(cls, seconds)
        number.inside, number.resume, number.patience = inside, resume, patience
        number.resumed = None
        return number

    def __gt__(self, other):
        if self.resumed is None:
            self.inside.set()
            self.resumed = self.resume.wait(self.patience)
        return float.__gt__(self, other)


class ThreadSafeTimeMapTests(unittest.TestCase):
    """Part 4."""

    def overlap(self, s, second_key, patience):
        """Write to "k" at time 5, pause inside that write, and write to second_key at 6."""
        s.set("k", "one", 1.0)
        inside, second_is_done = threading.Event(), threading.Event()
        five = PausingSeconds(5.0, inside, second_is_done, patience)

        def second():
            inside.wait(5)
            s.set(second_key, "six", 6.0)
            second_is_done.set()

        self.assertEqual(run_threads([lambda: s.set("k", "five", five), second]), [])
        return five.resumed

    def test_forced_overlap_on_one_key(self):
        for make in THREAD_SAFE:
            with self.subTest(make=make):
                s = make()
                # The second writer has to wait, so the pause ends by its timeout.
                self.assertIs(self.overlap(s, "k", 0.1), False)
                got = [s.get("k", t) for t in (1.0, 5.0, 5.5, 6.0)]
                self.assertEqual(got, ["one", "five", "five", "six"])

    def test_writers_of_two_keys_overlap_only_with_a_lock_per_key(self):
        self.assertIs(self.overlap(KeyLockedTimeMap(), "other", 5), True)
        self.assertIs(self.overlap(LockedTimeMap(), "other", 0.1), False)
        self.assertIs(self.overlap(ReadWriteLockedTimeMap(), "other", 0.1), False)

    def test_two_reads_overlap_with_a_read_write_lock(self):
        # Each read waits inside the clock until the other read is there as well.
        both_inside = threading.Barrier(2, timeout=5)

        def clock():
            both_inside.wait()
            return 10.0

        s = ReadWriteLockedTimeMap(clock)
        s.set("k", "a", 1.0)
        got = []
        self.assertEqual(run_threads([lambda: got.append(s.get("k"))] * 2), [])
        self.assertEqual(got, ["a", "a"])

    def test_first_writes_of_new_keys_at_the_same_moment(self):
        # Two threads that create one key together must end up with one shared history.
        for make in THREAD_SAFE:
            s = make()
            start = threading.Barrier(8, timeout=5)

            def writer(number):
                for round_number in range(40):
                    start.wait()
                    s.set("new%d" % round_number, str(number), float(number))

            old = sys.getswitchinterval()
            sys.setswitchinterval(1e-6)
            try:
                self.assertEqual(run_threads([lambda n=n: writer(n) for n in range(8)]), [])
            finally:
                sys.setswitchinterval(old)
            for round_number in range(40):
                got = [s.get("new%d" % round_number, float(n)) for n in range(8)]
                self.assertEqual(got, [str(n) for n in range(8)])

    def test_source_stress_run_with_10_writers(self):
        for make in THREAD_SAFE:
            s = make()

            def writer(number):
                for i in range(100):
                    s.set("key%d" % number, "val%d" % i, 1000.0 + i)

            with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
                for job in [pool.submit(writer, number) for number in range(10)]:
                    job.result()  # raises the error of the thread, if there was one
            for number in range(10):
                got = [s.get("key%d" % number, 1000.5 + i) for i in range(100)]
                self.assertEqual(got, ["val%d" % i for i in range(100)])

    def test_stress_on_one_key_with_readers(self):
        for make in THREAD_SAFE:
            s = make()
            s.set("hot", "0", 0.0)

            def writer(number):
                times = [10 * i + number for i in range(1, 60)]
                random.Random(number).shuffle(times)
                for t in times:
                    s.set("hot", str(t), float(t))

            def reader():
                for t in range(0, 600, 3):
                    # A read may miss a write that is still on its way, but it never sees
                    # a value from the future, a mixed-up pair or an empty store.
                    value = s.get("hot", float(t))
                    if not 0 <= int(value) <= t:
                        raise AssertionError("read %r at %r" % (value, t))

            old = sys.getswitchinterval()
            sys.setswitchinterval(1e-5)
            try:
                jobs = [lambda n=n: writer(n) for n in range(10)] + [reader] * 3
                self.assertEqual(run_threads(jobs), [])
            finally:
                sys.setswitchinterval(old)
            self.assertEqual([s.get("hot", float(t)) for t in range(10, 600)],
                             [str(t) for t in range(10, 600)])

    def test_clock_error_leaves_the_store_usable(self):
        for make in THREAD_SAFE:
            s = make(Mock(side_effect=[OSError("clock is down"), 4.0]))
            self.assertRaises(OSError, s.set, "k", "a")
            # A thread is used so that a lock left held fails and does not hang.
            self.assertEqual(run_threads([lambda: s.set("k", "b")]), [])
            self.assertEqual(s.get("k", 4.0), "b")


class ReadWriteLockTests(unittest.TestCase):
    def test_writer_waits_for_readers_and_goes_before_new_ones(self):
        lock, log = ReadWriteLock(), []
        release = threading.Event()
        first_is_inside = threading.Event()

        def first_reader():
            with lock.reading():
                first_is_inside.set()
                release.wait(5)
                log.append("first reader")

        def writer():
            first_is_inside.wait(5)
            with lock.writing():
                log.append("writer")

        def second_reader():
            deadline = time.monotonic() + 5
            while lock.waiting_writers == 0 and time.monotonic() < deadline:
                time.sleep(0.001)
            threading.Timer(0.05, release.set).start()
            with lock.reading():
                log.append("second reader")

        self.assertEqual(run_threads([first_reader, writer, second_reader]), [])
        self.assertEqual(log, ["first reader", "writer", "second reader"])
        self.assertEqual(lock.waiting_writers, 0)

    def test_writers_exclude_each_other_and_readers(self):
        lock, state = ReadWriteLock(), {"inside": 0, "total": 0}

        def writer():
            for _ in range(50):
                with lock.writing():
                    state["inside"] += 1
                    time.sleep(0)
                    if state["inside"] != 1:
                        raise AssertionError("two writers at once")
                    state["inside"] -= 1
                    state["total"] += 1

        def reader():
            for _ in range(50):
                with lock.reading():
                    if state["inside"] != 0:
                        raise AssertionError("a reader beside a writer")

        self.assertEqual(run_threads([writer] * 4 + [reader] * 4), [])
        self.assertEqual(state, {"inside": 0, "total": 200})

    def test_error_inside_releases_the_lock(self):
        lock = ReadWriteLock()
        for hold in (lock.reading, lock.writing):
            with self.assertRaises(KeyError):
                with hold():
                    raise KeyError("stop")

        def writer():
            with lock.writing():
                pass

        self.assertEqual(run_threads([writer]), [])


class VersionedStoreTests(unittest.TestCase):
    def test_late_write(self):
        s = VersionedStore()
        s.set("k", "new", 20)
        s.set("k", "old", 10)
        s.set("k", "mid", 15)
        got = [s.get("k", t) for t in (9, 10, 14, 15, 19, 20, 21)]
        self.assertEqual(got, ["", "old", "old", "mid", "mid", "new", "new"])

    def test_writes_in_reverse_order(self):
        s = VersionedStore()
        for t in range(50, -1, -1):
            s.set("k", str(t), 2 * t)
        self.assertEqual([s.get("k", t) for t in range(102)], [str(t // 2) for t in range(102)])

    def test_repeated_deletes_around_the_cutoff(self):
        s = VersionedStore()
        for t in (2, 4, 6):
            s.delete("k", t)
        self.assertEqual(s.drop_before(6), 2)
        self.assertEqual(s.history("k", 6, 6), [(6, None)])
        self.assertEqual(s.drop_before(7), 1)
        self.assertEqual(s.snapshot(7), {})
        s.set("k", "back", 7)
        self.assertEqual(s.get("k", 7), "back")

    def test_late_tie_replaces(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.set("k", "b", 2)
        s.set("k", "c", 1)
        self.assertEqual(s.history("k", 0, 9), [(1, "c"), (2, "b")])

    def test_delete(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.delete("k", 5)
        s.set("k", "b", 8)
        got = [s.get("k", t) for t in (4, 5, 7, 8)]
        self.assertEqual(got, ["a", "", "", "b"])

    def test_delete_tie_follows_call_order(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.delete("k", 1)
        self.assertEqual(s.get("k", 1), "")
        s.set("k", "b", 1)
        self.assertEqual(s.get("k", 1), "b")

    def test_delete_of_absent_key_meets_late_write(self):
        s = VersionedStore()
        s.delete("k", 5)
        s.set("k", "a", 3)
        self.assertEqual(s.get("k", 4), "a")
        self.assertEqual(s.get("k", 5), "")

    def test_history_bounds(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.delete("k", 3)
        s.set("k", "b", 5)
        self.assertEqual(s.history("k", 1, 5), [(1, "a"), (3, None), (5, "b")])
        self.assertEqual(s.history("k", 3, 3), [(3, None)])
        self.assertEqual(s.history("k", 2, 4), [(3, None)])
        self.assertEqual(s.history("k", 2, 2), [])
        self.assertEqual(s.history("none", 0, 9), [])
        self.assertRaises(ValueError, s.history, "k", 4, 3)

    def test_snapshot(self):
        s = VersionedStore()
        s.set("a", "", 1)
        s.set("b", "x", 2)
        s.delete("b", 4)
        self.assertEqual(s.snapshot(0), {})
        self.assertEqual(s.snapshot(2), {"a": "", "b": "x"})
        self.assertEqual(s.snapshot(4), {"a": ""})

    def test_reads_do_not_create_keys(self):
        s = VersionedStore()
        s.get("k", 1)
        s.history("k", 0, 1)
        self.assertEqual(s.snapshot(1), {})
        self.assertEqual(s.drop_before(9), 0)

    def test_drop_keeps_the_value_live_at_the_cutoff(self):
        s = VersionedStore()
        for t in (1, 3, 5, 9):
            s.set("k", "v%d" % t, t)
        self.assertEqual(s.drop_before(6), 2)
        self.assertEqual(s.get("k", 6), "v5")
        self.assertEqual(s.get("k", 9), "v9")
        self.assertEqual(s.history("k", 6, 9), [(9, "v9")])

    def test_drop_with_event_exactly_at_the_cutoff(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.set("k", "b", 5)
        s.set("d", "a", 1)
        s.delete("d", 5)
        self.assertEqual(s.drop_before(5), 2)
        self.assertEqual(s.history("k", 5, 5), [(5, "b")])
        self.assertEqual(s.history("d", 5, 5), [(5, None)])

    def test_drop_old_delete_and_untouched_future(self):
        s = VersionedStore()
        s.set("gone", "a", 1)
        s.delete("gone", 2)
        s.set("later", "z", 50)
        self.assertEqual(s.drop_before(10), 2)
        self.assertEqual(s.snapshot(10), {})
        self.assertEqual(s.get("later", 50), "z")

    def test_times_before_cutoff_are_rejected(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.drop_before(5)
        self.assertRaises(ValueError, s.get, "k", 4)
        self.assertRaises(ValueError, s.set, "k", "v", 4)
        self.assertRaises(ValueError, s.delete, "k", 4)
        self.assertRaises(ValueError, s.history, "k", 4, 6)
        self.assertRaises(ValueError, s.snapshot, 4)
        self.assertEqual(s.get("k", 5), "a")
        self.assertEqual(s.drop_before(5), 0)
        self.assertEqual(s.drop_before(2), 0)
        self.assertRaises(ValueError, s.get, "k", 4)

    def test_drop_keeps_events_that_are_all_after_the_cutoff(self):
        s = VersionedStore()
        s.delete("k", 7)
        s.set("k", "a", 8)
        self.assertEqual(s.drop_before(6), 0)
        self.assertEqual(s.history("k", 6, 9), [(7, None), (8, "a")])

    def test_late_write_after_an_old_delete_was_dropped(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.delete("k", 4)
        s.set("k", "c", 9)
        self.assertEqual(s.drop_before(6), 2)
        self.assertEqual(s.get("k", 6), "")
        s.set("k", "b", 6)
        got = [s.get("k", t) for t in (6, 8, 9)]
        self.assertEqual(got, ["b", "b", "c"])

    def test_empty_value_is_not_treated_as_a_delete(self):
        s = VersionedStore()
        s.set("k", "", 1)
        self.assertEqual(s.drop_before(5), 0)
        self.assertEqual(s.snapshot(5), {"k": ""})

    def test_returned_history_and_snapshot_are_copies(self):
        s = VersionedStore()
        s.set("k", "a", 1)
        s.history("k", 0, 9).clear()
        s.snapshot(1).clear()
        self.assertEqual(s.get("k", 1), "a")

    def test_repeated_cutoff_removes_nothing(self):
        s = VersionedStore()
        s.set("k", "a", 3)
        self.assertEqual(s.drop_before(5), 0)
        s.set("k", "b", 5)
        self.assertEqual(s.drop_before(5), 0)
        self.assertEqual(s.get("k", 5), "b")
        self.assertEqual(s.drop_before(6), 1)

    def test_bad_arguments(self):
        s = VersionedStore()
        for t in BAD_TIMES:
            with self.subTest(time=t):
                self.assertRaises(ValueError, s.set, "k", "v", t)
                self.assertRaises(ValueError, s.get, "k", t)
                self.assertRaises(ValueError, s.delete, "k", t)
                self.assertRaises(ValueError, s.history, "k", t, 5)
                self.assertRaises(ValueError, s.history, "k", 0, t)
                self.assertRaises(ValueError, s.snapshot, t)
                self.assertRaises(ValueError, s.drop_before, t)
        for k in BAD_KEYS:
            with self.subTest(key=k):
                self.assertRaises(ValueError, s.set, k, "v", 1)
                self.assertRaises(ValueError, s.get, k, 1)
                self.assertRaises(ValueError, s.delete, k, 1)
                self.assertRaises(ValueError, s.history, k, 0, 1)
        for v in BAD_VALUES:
            with self.subTest(value=v):
                self.assertRaises(ValueError, s.set, "k", v, 1)
        self.assertEqual(s.snapshot(9), {})

    def test_random_against_scan(self):
        rng = random.Random(830)
        for _ in range(200):
            s, brute, cutoff = VersionedStore(), BruteStore(), 0
            for step in range(50):
                key = rng.choice("abc")
                t = rng.randint(cutoff, 30)
                action = rng.random()
                if action < 0.35:
                    s.set(key, str(step), t)
                    brute.put(key, str(step), t)
                elif action < 0.5:
                    s.delete(key, t)
                    brute.put(key, None, t)
                elif action < 0.7:
                    self.assertEqual(s.get(key, t), brute.at(key, t) or "")
                elif action < 0.8:
                    end = rng.randint(t, 30)
                    want = [e for e in brute.events(key) if t <= e[0] <= end]
                    self.assertEqual(s.history(key, t, end), want)
                elif action < 0.95:
                    want = {k: brute.at(k, t) for k in "abc"}
                    want = {k: v for k, v in want.items() if v is not None}
                    self.assertEqual(s.snapshot(t), want)
                elif cutoff < 20:
                    cutoff += rng.randint(0, 5)
                    s.drop_before(cutoff)


class LiveTimeMapTests(unittest.TestCase):
    def test_example_clock_steps_back(self):
        clock = FakeClock()
        s = LiveTimeMap(clock)
        stamps = []
        for now, value in ((100, "a"), (90, "b"), (101, "c")):
            clock.now = now
            stamps.append(s.set("k", value))
        self.assertEqual(stamps, [100, 100, 101])
        got = [s.get_at("k", t) for t in (89, 90, 99, 100, 101, 999)]
        self.assertEqual(got, ["", "", "", "b", "c", "c"])

    def test_tie_after_a_step_back_belongs_to_one_key(self):
        # Both keys share a stamp, and neither write may hide the other.
        clock = FakeClock(9)
        s = LiveTimeMap(clock)
        s.set("a", "x")
        clock.now = 0
        self.assertEqual(s.set("b", "y"), 9)
        self.assertEqual((s.get("a"), s.get("b")), ("x", "y"))
        self.assertEqual((s.get_at("a", 8), s.get_at("b", 8)), ("", ""))

    def test_time_passes_without_waiting(self):
        day = 24 * 60 * 60 * 1000
        clock = FakeClock(day)
        s = LiveTimeMap(clock)
        s.set("k", "old")
        clock.now = 366 * day
        self.assertEqual(s.get("k"), "old")
        self.assertEqual(s.set("k", "new"), 366 * day)
        self.assertEqual(s.get_at("k", 366 * day - 1), "old")
        self.assertEqual(s.get("k"), "new")

    def test_writer_reads_its_own_write_after_a_step_back(self):
        clock = FakeClock(50)
        s = LiveTimeMap(clock)
        s.set("k", "a")
        clock.now = 10
        self.assertEqual(s.get("k"), "a")
        s.set("k", "b")
        self.assertEqual(s.get("k"), "b")

    def test_stamps_never_go_down_across_keys(self):
        clock = FakeClock(50)
        s = LiveTimeMap(clock)
        self.assertEqual(s.set("a", "x"), 50)
        clock.now = 10
        self.assertEqual(s.set("b", "y"), 50)
        self.assertEqual(s.get_at("b", 49), "")

    def test_forward_jump_holds_later_stamps(self):
        clock = FakeClock(100)
        s = LiveTimeMap(clock)
        s.set("k", "before")
        clock.now = 5000
        s.set("k", "jump")
        for now in (101, 102, 4999):
            clock.now = now
            self.assertEqual(s.set("k", "at %d" % now), 5000)
        self.assertEqual(s.get_at("k", 4999), "before")
        self.assertEqual(s.get("k"), "at 4999")
        clock.now = 5001
        self.assertEqual(s.set("k", "normal"), 5001)

    def test_integer_times_above_float_precision_stay_apart(self):
        # 2**53 and 2**53 + 1 become the same float, so a conversion would merge the writes.
        clock = FakeClock(2**53)
        s = LiveTimeMap(clock)
        s.set("k", "a")
        clock.now = 2**53 + 1
        self.assertEqual(s.set("k", "b"), 2**53 + 1)
        self.assertEqual([s.get_at("k", 2**53), s.get_at("k", 2**53 + 1)], ["a", "b"])

    def test_time_zero_and_unknown_key(self):
        s = LiveTimeMap(FakeClock(0))
        self.assertEqual(s.get("k"), "")
        self.assertEqual(s.set("k", "a"), 0)
        self.assertEqual(s.get("k"), "a")
        self.assertEqual(s.get("other"), "")

    def test_bad_clock_result_changes_nothing_and_store_still_works(self):
        clock = FakeClock(7)
        s = LiveTimeMap(clock)
        s.set("k", "a")
        for now in BAD_TIMES:
            with self.subTest(now=now):
                clock.now = now
                self.assertRaises(ValueError, s.set, "k", "bad")
                self.assertEqual(s.get("k"), "a")
        clock.now = 8
        self.assertEqual(s.set("k", "b"), 8)

    def test_clock_error_reaches_the_caller_and_store_still_works(self):
        script = [3, OSError("clock is down"), 4]

        def clock():
            item = script.pop(0)
            if isinstance(item, Exception):
                raise item
            return item

        s = LiveTimeMap(clock)
        s.set("k", "a")
        self.assertRaises(OSError, s.set, "k", "b")
        # A thread is used so that a lock left held fails and does not hang.
        self.assertEqual(run_threads([lambda: s.set("k", "c")]), [])
        self.assertEqual(s.get_at("k", 3), "a")
        self.assertEqual(s.get("k"), "c")

    def test_rejected_write_does_not_move_the_last_stamp(self):
        clock = FakeClock(5)
        s = LiveTimeMap(clock)
        s.set("k", "a")
        clock.now = 900
        for k in BAD_KEYS:
            self.assertRaises(ValueError, s.set, k, "v")
            self.assertRaises(ValueError, s.get, k)
            self.assertRaises(ValueError, s.get_at, k, 5)
        for v in BAD_VALUES:
            self.assertRaises(ValueError, s.set, "k", v)
        for t in BAD_TIMES:
            self.assertRaises(ValueError, s.get_at, "k", t)
        clock.now = 6
        self.assertEqual(s.set("k", "b"), 6)

    def test_default_clock_is_the_system_clock_in_milliseconds(self):
        s = LiveTimeMap()
        before = time.time_ns() // 1_000_000
        stamp = s.set("k", "a")
        # The wide margin allows for a small correction of the real clock.
        self.assertLess(abs(stamp - before), 5000)
        self.assertEqual(s.get("k"), "a")

    def test_random_clock_against_scan(self):
        rng = random.Random(42)
        for _ in range(200):
            clock, brute, last = FakeClock(), BruteStore(), 0
            s = LiveTimeMap(clock)
            for step in range(40):
                key = rng.choice("abc")
                clock.now = max(0, clock.now + rng.randint(-3, 4))
                if rng.random() < 0.5:
                    last = max(last, clock.now)
                    self.assertEqual(s.set(key, str(step)), last)
                    brute.put(key, str(step), last)
                else:
                    t = rng.randint(0, 40)
                    self.assertEqual(s.get_at(key, t), brute.at(key, t) or "")
                    self.assertEqual(s.get(key), brute.at(key, last) or "")

    def test_forced_overlap_between_stamp_and_storage(self):
        # The first writer has its stamp and stops while it stores the value.
        clock = FakeClock(5)
        inside, second_is_done = threading.Event(), threading.Event()
        slow_key = PausingKey("k", inside, second_is_done)
        s = LiveTimeMap(clock)
        stamps = {}

        def first():
            stamps["first"] = s.set(slow_key, "first")

        def second():
            inside.wait(5)
            clock.now = 6
            stamps["second"] = s.set("k", "second")
            second_is_done.set()

        self.assertEqual(run_threads([first, second]), [])
        self.assertEqual(stamps["second"], 6)
        self.assertIn(stamps["first"], (5, 6))
        newest = "second" if stamps["first"] == 5 else "first"
        self.assertEqual(s.get("k"), newest)

    def test_forced_overlap_while_reading_the_clock(self):
        # The first writer stops while it reads the clock. The second writer
        # then tries to finish a whole write with a later time.
        first_is_inside = threading.Event()
        second_is_done = threading.Event()
        guard = threading.Lock()
        times = [5, 6]

        def clock():
            with guard:
                now = times.pop(0)
            if now == 5:
                first_is_inside.set()
                # This wait times out when writes exclude each other.
                second_is_done.wait(0.2)
            return now

        s = LiveTimeMap(clock)
        stamps = {}

        def first():
            stamps["first"] = s.set("k", "first")

        def second():
            first_is_inside.wait(5)
            stamps["second"] = s.set("k", "second")
            second_is_done.set()

        self.assertEqual(run_threads([first, second]), [])
        self.assertEqual(stamps["second"], 6)
        self.assertIn(stamps["first"], (5, 6))
        newest = "second" if stamps["first"] == 5 else "first"
        self.assertEqual(s.get("k"), newest)

    def test_many_threads_lose_no_write(self):
        ticks = iter(range(1, 10**9))
        guard = threading.Lock()

        def clock():
            with guard:
                return next(ticks)

        s = LiveTimeMap(clock)
        writers, writes = 6, 300
        log = [[] for _ in range(writers)]

        def writer(w):
            for i in range(writes):
                value = "%d:%d" % (w, i)
                log[w].append((s.set("hot", value), value))

        def reader():
            seen = {}
            for _ in range(writes):
                value = s.get("hot")
                if value:
                    w, i = map(int, value.split(":"))
                    # One writer's values must never appear to go back.
                    self.assertGreaterEqual(i, seen.get(w, -1))
                    seen[w] = i

        old = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            jobs = [lambda w=w: writer(w) for w in range(writers)]
            errors = run_threads(jobs + [reader, reader])
        finally:
            sys.setswitchinterval(old)
        self.assertEqual(errors, [])
        for part in log:
            stamps = [stamp for stamp, _ in part]
            self.assertEqual(stamps, sorted(stamps))
        everything = [pair for part in log for pair in part]
        self.assertEqual(len({stamp for stamp, _ in everything}), writers * writes)
        for stamp, value in everything:
            self.assertEqual(s.get_at("hot", stamp), value)
        self.assertEqual(s.get("hot"), max(everything)[1])


if __name__ == "__main__":
    unittest.main()

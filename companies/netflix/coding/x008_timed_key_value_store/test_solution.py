import contextlib
import io
import math
import random
import sys
import threading
import time
import tracemalloc
import unittest
import weakref

from solution import (
    BoundedTimedStore,
    ConcurrentTimedCache,
    ConcurrentTimedStore,
    KeyValueStore,
    PeriodicCleaner,
    PeriodicTask,
    PrintDeduper,
    SharedExpiryCache,
    TimedCache,
    TimedKeyValueStore,
)

WAIT = 5  # Seconds after which a thread that should have ended counts as stuck.
PAUSE = 0.04  # Seconds in which a thread that does not have to wait should finish.


class FakeClock:
    def __init__(self, now=0):
        self.now = now

    def __call__(self):
        return self.now


class SlowReferenceStore:
    """One list, oldest use first. Every call scans all of it."""

    def __init__(self, clock, capacity=None):
        self.clock, self.capacity, self.rows = clock, capacity, []

    def _find(self, key):
        self.rows = [row for row in self.rows if row[2] > self.clock()]
        return next((row for row in self.rows if row[0] == key), None)

    def set(self, key, value, ttl=None):
        old = self._find(key)
        if old:
            self.rows.remove(old)
        elif self.capacity is not None and len(self.rows) == self.capacity:
            self.rows.pop(0)
        deadline = math.inf if ttl is None else self.clock() + ttl
        self.rows.append((key, value, deadline))

    def get(self, key, default=None):
        row = self._find(key)
        if row is None:
            return default
        self.rows.remove(row)
        self.rows.append(row)
        return row[1]

    def delete(self, key):
        row = self._find(key)
        if row:
            self.rows.remove(row)
        return row is not None

    def update(self, key, function, default=None, ttl=None):
        row = self._find(key)
        value = function(row[1] if row else default)
        self.set(key, value, ttl)
        if row and ttl is None:
            self.rows[-1] = (key, value, row[2])
        return value

    def __len__(self):
        self._find(None)
        return len(self.rows)


def run_threads(count, work):
    """Run work(0) .. work(count - 1) at once and re-raise the first error."""
    errors = []
    gate = threading.Barrier(count)

    def body(index):
        try:
            gate.wait(WAIT)
            work(index)
        except BaseException as error:
            errors.append(error)

    threads = [
        threading.Thread(target=body, args=(i,), daemon=True) for i in range(count)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(WAIT)
        if thread.is_alive():
            raise AssertionError("a thread is stuck")
    if errors:
        raise errors[0]


def slow_add_one(value):
    time.sleep(0)  # Invite a thread switch between the read and the write.
    return value + 1


ALL_STORES = {
    "plain": KeyValueStore,
    "timed": TimedKeyValueStore,
    "concurrent": ConcurrentTimedStore,
    "concurrency 1": lambda: ConcurrentTimedStore(1),
    "bounded": lambda: BoundedTimedStore(5000),
}
TIMED_STORES = {
    "timed": TimedKeyValueStore,
    "concurrent": lambda clock: ConcurrentTimedStore(4, clock),
    "bounded": lambda clock: BoundedTimedStore(1000, clock),
}


class StressCase(unittest.TestCase):
    def setUp(self):
        old = sys.getswitchinterval()
        self.addCleanup(sys.setswitchinterval, old)
        sys.setswitchinterval(1e-5)


class SlowTimedCache:
    """A list of (key, value, expiry time). Every call scans all of it."""

    def __init__(self, clock):
        self.clock, self.rows = clock, []

    def put(self, key, value, ttl):
        self.rows = [row for row in self.rows if row[0] != key]
        self.rows.append((key, value, self.clock() + ttl))

    def get(self, key, default=None):
        for row_key, value, expiry in self.rows:
            if row_key == key and self.clock() < expiry:
                return value
        return default

    def delete_expired(self, now):
        before = len(self.rows)
        self.rows = [row for row in self.rows if row[2] > now]
        return before - len(self.rows)

    def stored_count(self):
        return len(self.rows)


class WatchedTime(float):
    """A time that calls on_compare() whenever it is compared with another number."""

    on_compare = staticmethod(lambda: None)


def _watch(name):
    def compare(self, other):
        self.on_compare()
        return getattr(float, name)(self, other)

    return compare


for _name in ("__lt__", "__le__", "__gt__", "__ge__"):
    setattr(WatchedTime, _name, _watch(_name))


TIMED_CACHES = {
    "timed": TimedCache,
    "concurrent": lambda clock: ConcurrentTimedCache(4, clock),
    "concurrency 1": lambda clock: ConcurrentTimedCache(1, clock),
}


class TimedCacheTests(unittest.TestCase):
    """The main problem. Variant 4 has the same contract, so it runs the same tests."""

    def each(self):
        for name, make in TIMED_CACHES.items():
            with self.subTest(name):
                clock = FakeClock()
                yield make(clock), clock

    def test_example_expired_entries_are_hidden_and_then_freed(self):
        for cache, clock in self.each():
            cache.put("a", "x", 10)
            cache.put("b", "y", 30)
            clock.now = 9
            self.assertEqual((cache.get("a"), cache.stored_count()), ("x", 2))
            clock.now = 10
            self.assertEqual((cache.get("a"), cache.stored_count()), (None, 2))
            self.assertEqual((cache.delete_expired(10), cache.stored_count()), (1, 1))
            self.assertEqual(cache.get("b"), "y")
            self.assertEqual(cache.delete_expired(10), 0)

    def test_example_new_put_starts_a_new_life(self):
        for cache, clock in self.each():
            cache.put("a", 1, 10)
            clock.now = 6
            cache.put("a", 2, 10)
            self.assertEqual(cache.stored_count(), 1)
            clock.now = 10
            self.assertEqual(cache.delete_expired(10), 0)
            clock.now = 15
            self.assertEqual(cache.get("a"), 2)
            clock.now = 16
            self.assertIsNone(cache.get("a"))

    def test_example_sweep_with_an_older_time(self):
        for cache, clock in self.each():
            cache.put("a", 1, 5)
            cache.put("b", 2, 6)
            clock.now = 6
            self.assertEqual(cache.delete_expired(5), 1)
            self.assertEqual(cache.stored_count(), 1)
            self.assertIsNone(cache.get("b"))
            self.assertEqual(cache.delete_expired(6), 1)

    def test_example_memory_between_two_sweeps(self):
        for cache, clock in self.each():
            for clock.now in range(301):
                if clock.now and clock.now % 30 == 0:
                    if clock.now >= 90:
                        self.assertEqual(cache.stored_count(), 89)
                        live = sum(cache.get(k) is not None for k in range(clock.now))
                        self.assertEqual(live, 59)
                    cache.delete_expired(clock.now)
                    if clock.now >= 90:
                        self.assertEqual(cache.stored_count(), 59)
                cache.put(clock.now, "v", 60)

    def test_sweep_with_a_later_time_frees_live_entries(self):
        for cache, clock in self.each():
            cache.put("a", 1, 5)
            cache.put("b", 1, 6)
            self.assertEqual(cache.delete_expired(5), 1)
            self.assertIsNone(cache.get("a"))
            self.assertEqual(cache.get("b"), 1)

    def test_get_never_frees_and_never_extends(self):
        for cache, clock in self.each():
            for key in range(20):
                cache.put(key, key, 5)
            for clock.now in range(5):
                self.assertEqual([cache.get(k) for k in range(20)], list(range(20)))
            clock.now = 5
            self.assertEqual([cache.get(k) for k in range(20)], [None] * 20)
            self.assertEqual(cache.stored_count(), 20)
            self.assertEqual(cache.delete_expired(5), 20)
            self.assertEqual(cache.stored_count(), 0)

    def test_put_on_an_expired_key_that_is_still_held(self):
        for cache, clock in self.each():
            cache.put("a", 1, 5)
            clock.now = 5
            cache.put("a", 2, 5)
            self.assertEqual(cache.delete_expired(5), 0)
            self.assertEqual((cache.get("a"), cache.stored_count()), (2, 1))

    def test_empty_cache_and_default(self):
        for cache, clock in self.each():
            self.assertIsNone(cache.get("a"))
            self.assertEqual(cache.get("a", -1), -1)
            self.assertEqual((cache.delete_expired(0), cache.stored_count()), (0, 0))

    def test_falsy_values_are_not_misses(self):
        for cache, clock in self.each():
            for key, value in enumerate((None, 0, "", False, [])):
                cache.put(key, value, 5)
                self.assertEqual(cache.get(key, "miss"), value)
            clock.now = 5
            self.assertEqual(cache.get(0, "miss"), "miss")

    def test_bad_ttl_changes_nothing(self):
        bad_values = [0, 0.0, -1, math.nan, math.inf, True, "5", None, 10**400]
        for cache, clock in self.each():
            cache.put("a", 1, 10)
            for bad in bad_values:
                with self.assertRaises(ValueError, msg=repr(bad)):
                    cache.put("a", 2, bad)
            self.assertEqual(cache.get("a"), 1)
            clock.now = 10
            self.assertEqual(cache.delete_expired(10), 1)

    def test_keys(self):
        for cache, clock in self.each():
            with self.assertRaises(TypeError):
                cache.put([], 1, 5)
            with self.assertRaises(TypeError):
                cache.get([])
            cache.put(1, "int", 5)
            cache.put(1.0, "float", 5)
            cache.put("a", "text", 5)
            self.assertEqual((cache.get(True), cache.stored_count()), ("float", 2))
            self.assertEqual(cache.delete_expired(5), 2)

    def test_rewriting_one_key_does_not_grow_memory(self):
        for cache, clock in self.each():
            tracemalloc.start()
            self.addCleanup(tracemalloc.stop)
            for step in range(10000):
                cache.put("a", step, 1000 + step)
            held, _ = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            self.assertLess(held, 100_000)

    def test_random_calls_match_the_slow_cache(self):
        rng = random.Random(80)
        for trial in range(150):
            clock = FakeClock()
            slow = SlowTimedCache(clock)
            cache = (
                ConcurrentTimedCache(rng.randint(1, 5), clock)
                if trial % 2
                else TimedCache(clock)
            )
            for step in range(150):
                clock.now += rng.choice((0, 0, 1, 2))
                key = rng.randint(-3, 4)
                kind = rng.randrange(6)
                if kind <= 1:
                    ttl = rng.choice((1, 2, 3, 8, 0.5))
                    cache.put(key, step, ttl)
                    slow.put(key, step, ttl)
                elif kind <= 3:
                    self.assertEqual(cache.get(key, "no"), slow.get(key, "no"))
                elif kind == 4:
                    now = clock.now - rng.choice((0, 0, 1, 3))
                    self.assertEqual(cache.delete_expired(now), slow.delete_expired(now))
                self.assertEqual(cache.stored_count(), slow.stored_count())

    def test_bad_concurrency(self):
        for bad in (0, -1, 2.0, True, "3", None):
            with self.assertRaises(ValueError):
                ConcurrentTimedCache(bad)


class HostileValue:
    """A value that refuses to be compared or used as a condition."""

    def __eq__(self, other):
        raise AssertionError("the cache must not compare values")

    def __bool__(self):
        raise AssertionError("the cache must not test the truth of a value")

    __hash__ = None


class AdversarialCacheTests(unittest.TestCase):
    """Cases that a plausible wrong cache passes only by luck."""

    def each(self):
        makers = dict(TIMED_CACHES, shared=lambda clock: SharedExpiryCache(5, clock))
        for name, make in makers.items():
            with self.subTest(name):
                clock = FakeClock()
                cache = make(clock)
                if name == "shared":
                    yield cache, clock, cache.put
                else:
                    yield cache, clock, lambda k, v, cache=cache: cache.put(k, v, 5)

    def test_sweeps_with_any_time_match_the_slow_cache(self):
        rng = random.Random(82)
        for _ in range(40):
            for cache, clock, put in self.each():
                slow = SlowTimedCache(clock)
                for step in range(100):
                    clock.now += rng.choice((0, 0, 1, 2))
                    key = rng.randrange(6)
                    if rng.random() < 0.5:
                        put(key, step)
                        slow.put(key, step, 5)
                    elif rng.random() < 0.5:
                        now = clock.now + rng.randint(-4, 4)
                        self.assertEqual(
                            cache.delete_expired(now), slow.delete_expired(now)
                        )
                    self.assertEqual(cache.get(key, "no"), slow.get(key, "no"))
                    self.assertEqual(cache.stored_count(), slow.stored_count())

    def test_a_sweep_gives_back_the_keys_and_values(self):
        class Thing:
            pass

        for cache, clock, put in self.each():
            key, old, new = Thing(), Thing(), Thing()
            held = [weakref.ref(thing) for thing in (key, old, new)]
            put(key, old)
            clock.now = 1
            put(key, new)
            del key, old, new
            self.assertEqual([ref() is None for ref in held], [False, True, False])
            clock.now = 6
            self.assertEqual(cache.delete_expired(6), 1)
            self.assertEqual([ref() for ref in held], [None] * 3)

    def test_values_are_never_compared(self):
        for cache, clock, put in self.each():
            first, second = HostileValue(), HostileValue()
            put("a", first)
            put("a", second)
            self.assertIs(cache.get("a"), second)
            clock.now = 5
            self.assertIsNone(cache.get("a"))
            self.assertEqual(cache.delete_expired(5), 1)


class TimedCacheThreadTests(StressCase):
    def test_puts_gets_and_sweeps_at_the_same_time(self):
        for name, make in TIMED_CACHES.items():
            with self.subTest(name):
                cache = make(time.monotonic)

                def work(index):
                    if index == 0:  # The sweeper.
                        for _ in range(60):
                            cache.delete_expired(time.monotonic())
                            time.sleep(0)
                        return
                    for step in range(300):
                        cache.put((index, step), step, 1000)
                        cache.put("shared", ("shared", step), 0.0005)
                        found = cache.get("shared", ("shared", None))
                        self.assertEqual(found[0], "shared")
                        self.assertEqual(cache.get((index, step)), step)

                run_threads(6, work)
                time.sleep(0.001)
                cache.delete_expired(time.monotonic())
                self.assertEqual(cache.stored_count(), 5 * 300)

    def start_paused_sweep(self, cache, now):
        """Begin delete_expired(now) and stop it at its first comparison."""
        entered, resume = threading.Event(), threading.Event()
        self.addCleanup(resume.set)
        freed = []

        def pause():
            if not entered.is_set():
                entered.set()
                resume.wait(WAIT)

        watched = WatchedTime(now)
        watched.on_compare = pause
        sweeper = threading.Thread(
            target=lambda: freed.append(cache.delete_expired(watched)), daemon=True
        )
        sweeper.start()
        self.assertTrue(entered.wait(WAIT))
        return sweeper, resume, freed

    def test_sweep_keeps_a_fresh_put(self):
        for name, make in TIMED_CACHES.items():
            with self.subTest(name):
                clock = FakeClock()
                cache = make(clock)
                cache.put("k", "old", 10)
                clock.now = 10
                sweeper, resume, _ = self.start_paused_sweep(cache, 10)
                putter = threading.Thread(
                    target=lambda: cache.put("k", "new", 10), daemon=True
                )
                putter.start()
                putter.join(PAUSE)
                resume.set()
                sweeper.join(WAIT)
                putter.join(WAIT)
                self.assertEqual(cache.get("k"), "new")

    def test_waiting_calls_use_the_time_of_their_turn(self):
        for name, make in TIMED_CACHES.items():
            with self.subTest(name):
                clock = FakeClock()
                cache = make(clock)
                cache.put("k", "v", 20)
                clock.now = 10
                sweeper, resume, _ = self.start_paused_sweep(cache, 10)
                seen = []
                getter = threading.Thread(
                    target=lambda: seen.append(cache.get("k")), daemon=True
                )
                getter.start()
                getter.join(PAUSE)
                had_to_wait = getter.is_alive()
                clock.now = 20
                resume.set()
                sweeper.join(WAIT)
                getter.join(WAIT)
                self.assertEqual(seen, [None] if had_to_wait else ["v"])

                sweeper, resume, _ = self.start_paused_sweep(cache, 20)
                putter = threading.Thread(
                    target=lambda: cache.put("k", "new", 10), daemon=True
                )
                putter.start()
                putter.join(PAUSE)
                start = 27 if putter.is_alive() else 20
                clock.now = 27
                resume.set()
                sweeper.join(WAIT)
                putter.join(WAIT)
                clock.now = start + 9
                self.assertEqual(cache.get("k"), "new")
                clock.now = start + 10
                self.assertIsNone(cache.get("k"))

    def test_long_sweep_does_not_block_most_other_calls(self):
        clock = FakeClock()
        cache = ConcurrentTimedCache(8, clock)
        for key in range(64):
            cache.put(("old", key), key, 10)
        clock.now = 10
        for key in range(64):  # Evenly spaced integers must not wait either.
            cache.put(key * 8, key, 10)
        sweeper, resume, freed = self.start_paused_sweep(cache, 10)
        done = []
        getters = [
            threading.Thread(
                target=lambda key=key: done.append(cache.get(key * 8)),
                daemon=True,
            )
            for key in range(64)
        ]
        for getter in getters:
            getter.start()
        limit = time.monotonic() + WAIT / 2  # The pause itself ends after WAIT.
        while len(done) < 32 and time.monotonic() < limit:
            time.sleep(0.005)
        finished_early = len(done)
        resume.set()
        for thread in (sweeper, *getters):
            thread.join(WAIT)
        # About 56 of the 64 calls should get through, so 32 leaves room for luck.
        self.assertGreaterEqual(finished_early, 32)
        self.assertEqual(freed, [64])
        self.assertEqual(sorted(done), list(range(64)))


class PrintDeduperTests(StressCase):
    def make(self, window=10):
        clock, printed = FakeClock(), []
        return PrintDeduper(window, clock, printed.append), clock, printed

    def test_example_ten_seconds(self):
        deduper, clock, printed = self.make()
        calls = [
            (0, "a", 1, True),
            (3, "b", 5, True),
            (9, "a", 2, False),
            (10, "a", 3, True),
            (12, "b", 6, False),
            (13, "b", 7, True),
            (19, "a", 4, False),
            (20, "a", 5, True),
        ]
        for clock.now, key, value, expected in calls:
            self.assertIs(deduper.print_value(key, value), expected)
        self.assertEqual(printed, [1, 5, 3, 7, 5])

    def test_default_window_and_output(self):
        clock, text = FakeClock(), io.StringIO()
        deduper = PrintDeduper(clock=clock)
        with contextlib.redirect_stdout(text):
            for clock.now in (0, 9.5, 10):
                deduper.print_value("a", clock.now)
        self.assertEqual(text.getvalue(), "0\n10\n")

    def test_falsy_keys_and_values(self):
        deduper, clock, printed = self.make()
        self.assertTrue(deduper.print_value(None, None))
        self.assertFalse(deduper.print_value(None, 1))
        self.assertTrue(deduper.print_value(0, 0))
        self.assertEqual(printed, [None, 0])

    def test_failed_output_keeps_the_window(self):
        clock, seen = FakeClock(), []

        def output(value):
            seen.append(value)
            if value == "bad":
                raise OSError("no paper")

        deduper = PrintDeduper(10, clock, output)
        with self.assertRaises(OSError):
            deduper.print_value("a", "bad")
        clock.now = 9
        self.assertFalse(deduper.print_value("a", "good"))
        clock.now = 10
        self.assertTrue(deduper.print_value("a", "good"))
        self.assertEqual(seen, ["bad", "good"])

    def test_bad_window(self):
        for bad in (0, -1, math.nan, math.inf, True, "10", None):
            with self.assertRaises(ValueError):
                PrintDeduper(bad)

    def test_old_keys_are_freed_without_a_sweep(self):
        class Key:
            pass

        deduper, clock, printed = self.make()
        key = Key()
        alive = weakref.ref(key)
        deduper.print_value(key, 1)
        del key
        clock.now = 9
        deduper.print_value("other", 2)
        self.assertIsNotNone(alive())
        clock.now = 10
        deduper.print_value("other", 3)  # Prints nothing, and still frees the old key.
        self.assertIsNone(alive())

    def test_one_of_many_threads_prints(self):
        now, printed = [0], []
        deduper = PrintDeduper(10, lambda: now[0], printed.append)
        for now[0] in (0, 10, 20):
            answers = []
            run_threads(8, lambda i: answers.append(deduper.print_value("k", i)))
            self.assertEqual(sorted(answers), [False] * 7 + [True])
        self.assertEqual(len(printed), 3)

    def test_second_call_during_a_pause_at_any_key_lookup(self):
        slow_thread = []

        class Key:
            """All keys are equal. The slow thread pauses in one chosen hash call."""

            def __hash__(self):
                if threading.current_thread() in slow_thread:
                    calls.append(1)
                    if len(calls) == pause_at:
                        paused.set()
                        resume.wait(WAIT)
                return 7

            def __eq__(self, other):
                return isinstance(other, Key)

        for pause_at in range(1, 5):
            with self.subTest(pause_at=pause_at):
                calls, answers = [], []
                paused, resume = threading.Event(), threading.Event()
                self.addCleanup(resume.set)
                deduper, _, printed = self.make()
                first, second = (
                    threading.Thread(
                        target=lambda: answers.append(deduper.print_value(Key(), 1)),
                        daemon=True,
                    )
                    for _ in range(2)
                )
                slow_thread[:] = [first]
                first.start()
                while first.is_alive() and not paused.wait(0.001):
                    pass
                second.start()
                second.join(PAUSE)
                resume.set()
                first.join(WAIT)
                second.join(WAIT)
                self.assertEqual(sorted(answers), [False, True])
                self.assertEqual(printed, [1])

    def test_slow_output_does_not_block_other_calls(self):
        entered, resume = threading.Event(), threading.Event()
        self.addCleanup(resume.set)

        def output(value):
            if value == "slow":
                entered.set()
                resume.wait(WAIT)

        deduper = PrintDeduper(10, FakeClock(), output)
        printer = threading.Thread(
            target=lambda: deduper.print_value("a", "slow"), daemon=True
        )
        printer.start()
        self.assertTrue(entered.wait(WAIT))
        answers = []
        others = threading.Thread(
            target=lambda: answers.extend(
                [deduper.print_value("b", 1), deduper.print_value("a", 2)]
            ),
            daemon=True,
        )
        others.start()
        others.join(WAIT / 5)
        had_to_wait = others.is_alive()
        resume.set()
        printer.join(WAIT)
        others.join(WAIT)
        self.assertFalse(had_to_wait)
        self.assertEqual(answers, [True, False])

    def test_random_calls_match_a_full_log(self):
        rng = random.Random(10)
        for _ in range(100):
            window = rng.randint(1, 6)
            deduper, clock, printed = self.make(window)
            log = []  # (time, key, value) of every print.
            for step in range(120):
                clock.now += rng.choice((0, 0, 1, 2))
                key = rng.randrange(5)
                fresh = all(k != key or clock.now - t >= window for t, k, _ in log)
                self.assertIs(deduper.print_value(key, step), fresh)
                if fresh:
                    log.append((clock.now, key, step))
            self.assertEqual(printed, [value for _, _, value in log])


class SharedExpiryCacheTests(StressCase):
    def test_example(self):
        clock = FakeClock()
        cache = SharedExpiryCache(10, clock)
        cache.put("a", 1)
        clock.now = 4
        cache.put("b", 2)
        clock.now = 6
        cache.put("a", 3)
        clock.now = 14
        self.assertEqual((cache.get("a"), cache.get("b")), (3, None))
        self.assertEqual(cache.stored_count(), 2)
        self.assertEqual(cache.delete_expired(14), 1)
        self.assertEqual((cache.get("a"), cache.stored_count()), (3, 1))
        clock.now = 16
        self.assertEqual(cache.get("a", "miss"), "miss")
        self.assertEqual((cache.delete_expired(16), cache.stored_count()), (1, 0))
        self.assertEqual(cache.delete_expired(16), 0)

    def test_sweep_looks_at_few_live_entries(self):
        clock = FakeClock()
        cache = SharedExpiryCache(10, clock)
        for key in range(3):
            cache.put(key, key)
        clock.now = 1
        for key in range(3, 5000):
            cache.put(key, key)
        compared = []
        now = WatchedTime(10)
        now.on_compare = lambda: compared.append(1)
        self.assertEqual(cache.delete_expired(now), 3)
        self.assertLessEqual(len(compared), 20)

    def test_bad_ttl(self):
        for bad in (0, -1, math.nan, math.inf, True, "1", None):
            with self.assertRaises(ValueError):
                SharedExpiryCache(bad)

    def test_random_calls_match_the_slow_cache(self):
        rng = random.Random(81)
        for _ in range(100):
            clock, ttl = FakeClock(), rng.randint(1, 6)
            slow, cache = SlowTimedCache(clock), SharedExpiryCache(ttl, clock)
            for step in range(150):
                clock.now += rng.choice((0, 0, 1, 2))
                key = rng.randrange(6)
                kind = rng.randrange(5)
                if kind <= 1:
                    cache.put(key, step)
                    slow.put(key, step, ttl)
                elif kind <= 3:
                    self.assertEqual(cache.get(key, "no"), slow.get(key, "no"))
                else:
                    self.assertEqual(
                        cache.delete_expired(clock.now), slow.delete_expired(clock.now)
                    )
                self.assertEqual(cache.stored_count(), slow.stored_count())

    def test_puts_and_sweeps_at_the_same_time(self):
        cache = SharedExpiryCache(1000)

        def work(index):
            for step in range(300):
                if index == 0:
                    self.assertEqual(cache.delete_expired(time.monotonic()), 0)
                else:
                    cache.put((index, step), step)
                    self.assertEqual(cache.get((index, step)), step)

        run_threads(5, work)
        self.assertEqual(cache.stored_count(), 4 * 300)


class PeriodicTaskTests(StressCase):
    def test_sidecar_sweep_of_a_timed_cache(self):
        for name, make in TIMED_CACHES.items():
            with self.subTest(name):
                clock = FakeClock()
                cache = make(clock)
                for key in range(100):
                    cache.put(key, key, 1)
                cache.put("stay", 1, 2)
                with PeriodicTask(lambda: cache.delete_expired(clock()), 0.003):
                    time.sleep(0.015)
                    self.assertEqual(cache.stored_count(), 101)
                    clock.now = 1
                    limit = time.monotonic() + WAIT
                    while cache.stored_count() > 1 and time.monotonic() < limit:
                        time.sleep(0.003)
                self.assertEqual(cache.get("stay"), 1)
                self.assertEqual(cache.stored_count(), 1)

    def test_first_call_comes_after_the_interval(self):
        calls = []
        with PeriodicTask(lambda: calls.append(1), 3600):
            time.sleep(0.01)
        self.assertEqual(calls, [])

    def test_no_call_after_stop(self):
        calls = []
        task = PeriodicTask(lambda: calls.append(1), 0.002)
        task.start()
        limit = time.monotonic() + WAIT
        while len(calls) < 2 and time.monotonic() < limit:
            time.sleep(0.002)
        task.stop()
        count = len(calls)
        self.assertGreaterEqual(count, 2)
        time.sleep(0.01)
        self.assertEqual(len(calls), count)

    def test_bad_interval(self):
        for bad in (0, -1, math.nan, math.inf, True, "1", 1e300):
            with self.assertRaises(ValueError):
                PeriodicTask(lambda: None, bad)


class RequestedTests(StressCase):
    """The five tests that the November report asks for (variant 5)."""

    def test_threads_set_and_get_at_the_same_time(self):
        for name, make in ALL_STORES.items():
            with self.subTest(name):
                store = make()

                def work(index):
                    for step in range(200):
                        store.set(step % 10, (index, step))
                        writer, seen = store.get(step % 10)
                        # Only whole values that some thread wrote under this key.
                        self.assertIn(writer, range(8))
                        self.assertEqual(seen % 10, step % 10)

                run_threads(8, work)

    def test_more_than_1000_operations_without_conflicts(self):
        for name, make in ALL_STORES.items():
            with self.subTest(name):
                store = make()

                def work(index):
                    for step in range(250):
                        store.set((index, step), index * 1000 + step)
                        self.assertEqual(store.get((index, step)), index * 1000 + step)

                run_threads(8, work)
                for index in range(8):
                    for step in range(250):
                        self.assertEqual(store.get((index, step)), index * 1000 + step)

    def test_no_lost_update_on_one_key(self):
        for name, make in ALL_STORES.items():
            with self.subTest(name):
                store = make()

                def work(index):
                    for _ in range(200):
                        store.update("hits", slow_add_one, 0)

                run_threads(8, work)
                self.assertEqual(store.get("hits"), 1600)

    def test_last_write_of_some_thread_wins(self):
        for name, make in ALL_STORES.items():
            with self.subTest(name):
                store = make()

                def work(index):
                    for step in range(100):
                        store.set("k", (index, step))

                run_threads(8, work)
                self.assertEqual(store.get("k")[1], 99)

    def test_many_concurrent_reads(self):
        for name, make in ALL_STORES.items():
            with self.subTest(name):
                store = make()
                for key in range(100):
                    store.set(key, key * key)

                def work(index):
                    for step in range(2000):
                        key = (index + step) % 100
                        self.assertEqual(store.get(key), key * key)

                run_threads(8, work)


class AdversarialStoreTests(unittest.TestCase):
    """Cases that a plausible wrong store passes only by luck."""

    def test_update_receives_a_stored_none_and_not_the_default(self):
        for name, make in ALL_STORES.items():
            with self.subTest(name):
                store = make()
                store.set("k", None)
                self.assertEqual(store.update("k", lambda v: [v], "default"), [None])
                self.assertEqual(store.update("new", lambda v: [v], None), [None])

    def test_values_are_never_compared(self):
        for name, make in ALL_STORES.items():
            with self.subTest(name):
                store, first, second = make(), HostileValue(), HostileValue()
                store.set("k", first)
                store.set("k", second)
                self.assertIs(store.get("k"), second)
                self.assertIs(store.update("k", lambda v: v), second)


class PlainStoreTests(unittest.TestCase):
    def test_set_get_and_replace(self):
        store = KeyValueStore()
        self.assertIsNone(store.get("a"))
        self.assertEqual(store.get("a", -1), -1)
        store.set("a", 1)
        store.set("a", None)
        self.assertIsNone(store.get("a", -1))

    def test_update(self):
        store = KeyValueStore()
        self.assertEqual(store.update("a", lambda v: v + 2, 5), 7)
        with self.assertRaises(ZeroDivisionError):
            store.update("a", lambda v: v // 0)
        self.assertEqual(store.get("a"), 7)


class TimedStoreTests(unittest.TestCase):
    def each(self):
        for name, make in TIMED_STORES.items():
            with self.subTest(name):
                clock = FakeClock()
                yield make(clock), clock

    def test_example_expiry(self):
        for store, clock in self.each():
            store.set("a", "x", 10)
            store.set("b", "y")
            clock.now = 9
            self.assertEqual(store.get("a"), "x")
            clock.now = 10
            self.assertIsNone(store.get("a"))
            self.assertEqual(store.get("b"), "y")

    def test_example_new_write_replaces_the_life(self):
        for store, clock in self.each():
            store.set("a", 1, 10)
            clock.now = 6
            store.set("a", 2, 10)
            clock.now = 15
            self.assertEqual(store.get("a"), 2)
            clock.now = 16
            self.assertIsNone(store.get("a"))

    def test_old_deadline_does_not_remove_a_new_write(self):
        for store, clock in self.each():
            store.set("a", 1, 5)
            store.set("a", 2)
            store.set("b", 1, 5)
            store.set("b", 2, 20)
            clock.now = 5
            self.assertEqual(store.remove_expired(), 0)
            self.assertEqual((store.get("a"), store.get("b")), (2, 2))

    def test_example_update(self):
        for store, clock in self.each():
            store.set("n", 5, 10)
            clock.now = 4
            self.assertEqual(store.update("n", lambda v: v + 1, 0), 6)
            clock.now = 9
            self.assertEqual(store.get("n"), 6)
            clock.now = 10
            self.assertIsNone(store.get("n"))
            self.assertEqual(store.update("n", lambda v: v + 1, 0), 1)
            clock.now = 10**6
            self.assertEqual(store.get("n"), 1)

    def test_update_at_the_expiry_time_starts_from_default(self):
        for store, clock in self.each():
            store.set("n", 5, 10)
            clock.now = 10
            self.assertEqual(store.update("n", lambda v: v + 1, 0, ttl=3), 1)
            clock.now = 12
            self.assertEqual(store.get("n"), 1)
            clock.now = 13
            self.assertIsNone(store.get("n"))

    def test_update_with_ttl_starts_a_new_life(self):
        for store, clock in self.each():
            store.set("n", 5, 10)
            clock.now = 4
            store.update("n", lambda v: v, ttl=2)
            clock.now = 6
            self.assertIsNone(store.get("n"))

    def test_failed_update_changes_nothing(self):
        for store, clock in self.each():
            store.set("n", 5, 10)
            with self.assertRaises(ZeroDivisionError):
                store.update("n", lambda v: v // 0, ttl=99)
            self.assertEqual(store.get("n"), 5)
            clock.now = 10
            self.assertIsNone(store.get("n"))

    def test_reading_does_not_extend_life(self):
        for store, clock in self.each():
            store.set("a", 1, 10)
            for clock.now in range(10):
                self.assertEqual(store.get("a"), 1)
            clock.now = 10
            self.assertIsNone(store.get("a"))

    def test_none_and_default(self):
        for store, clock in self.each():
            store.set("a", None, 5)
            self.assertIsNone(store.get("a", "miss"))
            clock.now = 5
            self.assertEqual(store.get("a", "miss"), "miss")

    def test_delete(self):
        for store, clock in self.each():
            store.set("a", 1)
            self.assertIs(store.delete("a"), True)
            self.assertIs(store.delete("a"), False)
            store.set("b", 1, 5)
            clock.now = 5
            self.assertIs(store.delete("b"), False)

    def test_example_cleanup(self):
        for store, clock in self.each():
            store.set("a", 1, 5)
            store.set("b", 2, 5)
            store.set("c", 3, 6)
            store.set("d", 4)
            clock.now = 5
            self.assertEqual(store.stored_count(), 4)
            self.assertIsNone(store.get("a"))
            self.assertEqual(store.stored_count(), 3)
            self.assertEqual(store.remove_expired(), 1)
            self.assertEqual(store.stored_count(), 2)
            clock.now = 6
            self.assertEqual(len(store), 1)
            self.assertEqual(store.stored_count(), 1)

    def test_cleanup_limit(self):
        for store, clock in self.each():
            for key in range(10):
                store.set(key, key, 1)
            clock.now = 1
            self.assertEqual(store.remove_expired(3), 3)
            self.assertEqual(store.stored_count(), 7)
            self.assertEqual(store.remove_expired(7), 7)
            self.assertEqual(store.remove_expired(1), 0)
            for bad in (0, -1, 1.5, True, "2"):
                with self.assertRaises(ValueError):
                    store.remove_expired(bad)

    def test_cleanup_limit_covers_the_whole_store(self):
        for store, clock in self.each():
            for key in range(100):
                store.set(key, key, 1)
            clock.now = 1
            self.assertEqual(store.remove_expired(30), 30)
            self.assertEqual(store.stored_count(), 70)

    def test_limit_counts_only_entries_that_were_freed(self):
        for store, clock in self.each():
            for _ in range(3):  # Old writes of one key that all expire first.
                store.set("again", 0, 1)
            store.set("again", 1)
            store.set("gone", 1, 1)
            store.delete("gone")
            store.set("x", 1, 2)
            store.set("y", 1, 2)
            clock.now = 2
            self.assertEqual(store.remove_expired(1), 1)
            self.assertEqual(store.stored_count(), 2)
            self.assertEqual(store.remove_expired(1), 1)
            self.assertEqual(store.remove_expired(1), 0)
            self.assertEqual(store.get("again"), 1)

    def test_bad_ttl_changes_nothing(self):
        bad_values = [0, 0.0, -1, math.nan, math.inf, -math.inf, True, "5", 10**400]
        for store, clock in self.each():
            store.set("a", 1, 10)
            for bad in bad_values:
                with self.assertRaises(ValueError, msg=repr(bad)):
                    store.set("a", 2, bad)
                with self.assertRaises(ValueError, msg=repr(bad)):
                    store.update("a", lambda v: 3, ttl=bad)
            self.assertEqual(store.get("a"), 1)

    def test_unhashable_key_leaves_the_store_usable(self):
        for store, clock in self.each():
            with self.assertRaises(TypeError):
                store.set([], 1, 5)
            with self.assertRaises(TypeError):
                store.get([])
            store.set("a", 1)
            self.assertEqual(store.get("a"), 1)
            self.assertEqual(len(store), 1)

    def test_keys_that_cannot_be_ordered(self):
        for store, clock in self.each():
            store.set("a", 1, 5)
            store.set(1, 2, 5)
            store.set((1, "a"), 3, 5)
            clock.now = 5
            self.assertEqual(store.remove_expired(), 3)

    def test_equal_keys_are_one_key(self):
        for store, clock in self.each():
            store.set(1, "int")
            store.set(1.0, "float")
            self.assertEqual(store.get(True), "float")
            self.assertEqual(len(store), 1)

    def test_rewriting_one_key_does_not_grow_memory(self):
        for store, clock in self.each():
            tracemalloc.start()
            self.addCleanup(tracemalloc.stop)
            for step in range(20000):
                store.set("a", step, 1000 + step)
            held, _ = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            self.assertLess(held, 200_000)

    def test_random_calls_match_the_slow_store(self):
        rng = random.Random(8)
        for trial in range(150):
            clock = FakeClock()
            capacity = rng.randint(1, 5) if trial % 3 == 2 else None
            slow = SlowReferenceStore(clock, capacity)
            if trial % 3 == 0:
                store = TimedKeyValueStore(clock)
            elif trial % 3 == 1:
                store = ConcurrentTimedStore(rng.randint(1, 5), clock)
            else:
                store = BoundedTimedStore(capacity, clock)
            for step in range(200):
                clock.now += rng.choice((0, 0, 1, 2))
                key = rng.randint(-3, 4)
                ttl = rng.choice((None, 1, 2, 3, 8))
                kind = rng.randrange(7)
                if kind <= 1:
                    store.set(key, step, ttl)
                    slow.set(key, step, ttl)
                elif kind <= 3:
                    self.assertEqual(store.get(key, "no"), slow.get(key, "no"))
                elif kind == 4:
                    self.assertEqual(store.delete(key), slow.delete(key))
                elif kind == 5:
                    self.assertEqual(
                        store.update(key, lambda v: v + 1, 0, ttl),
                        slow.update(key, lambda v: v + 1, 0, ttl),
                    )
                elif rng.random() < 0.3:
                    self.assertEqual(len(store), len(slow))
                    self.assertEqual(store.stored_count(), len(slow))


class BoundedStoreTests(unittest.TestCase):
    def test_example_capacity(self):
        clock = FakeClock()
        store = BoundedTimedStore(2, clock)
        store.set("a", 1)
        store.set("b", 2, 5)
        clock.now = 5
        store.set("c", 3)  # b has expired, so a stays.
        self.assertEqual(store.get("a"), 1)
        store.set("d", 4)  # Nothing has expired, and c is the least used.
        self.assertIsNone(store.get("c"))
        self.assertEqual((store.get("a"), store.get("d")), (1, 4))

    def test_replacing_a_key_removes_nothing(self):
        store = BoundedTimedStore(2, FakeClock())
        store.set("a", 1)
        store.set("b", 2)
        store.set("a", 3)
        self.assertEqual((store.get("b"), store.get("a")), (2, 3))

    def test_writing_a_held_expired_key_removes_no_other_key(self):
        for write in (
            lambda store: store.set("b", 9),
            lambda store: store.update("b", lambda v: v + 9, 0),
        ):
            clock = FakeClock()
            store = BoundedTimedStore(2, clock)
            store.set("a", 1)
            store.set("b", 2, 5)
            clock.now = 5
            write(store)
            self.assertEqual((store.get("a"), store.get("b")), (1, 9))

    def test_failed_update_at_capacity_evicts_nothing(self):
        store = BoundedTimedStore(1, FakeClock())
        store.set("a", 1)
        with self.assertRaises(ZeroDivisionError):
            store.update("new", lambda v: v // 0, 1)
        self.assertEqual((store.get("a"), len(store)), (1, 1))

    def test_missed_get_is_not_a_use_and_count_stays_bounded(self):
        clock = FakeClock()
        store = BoundedTimedStore(3, clock)
        for key in range(100):
            store.set(key, key, 1000)
            store.get("absent")
            self.assertLessEqual(store.stored_count(), 3)
        self.assertEqual([store.get(k) for k in (96, 97, 98, 99)], [None, 97, 98, 99])

    def test_capacity_holds_under_many_threads(self):
        store = BoundedTimedStore(10)
        run_threads(8, lambda i: [store.set((i, s), s, 60) for s in range(200)])
        self.assertEqual(len(store), 10)

    def test_bad_sizes(self):
        for bad in (0, -1, 2.0, True, "3", None):
            with self.assertRaises(ValueError):
                BoundedTimedStore(bad)
            with self.assertRaises(ValueError):
                ConcurrentTimedStore(bad)


class OrderingTests(unittest.TestCase):
    """Force one exact overlap of two calls and check the result."""

    def start(self, work):
        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        return thread

    def finish(self, *threads):
        for thread in threads:
            thread.join(WAIT)
            self.assertFalse(thread.is_alive(), "a thread is stuck")

    def start_paused_update(self, store, key="k"):
        """Begin an update of key that adds 1 and waits until resume is set."""
        entered, resume = threading.Event(), threading.Event()
        self.addCleanup(resume.set)

        def function(value):
            entered.set()
            resume.wait(WAIT)
            return value + 1

        thread = self.start(lambda: store.update(key, function, 0))
        self.assertTrue(entered.wait(WAIT))
        return thread, resume

    def test_set_during_an_update(self):
        for name, make in ALL_STORES.items():
            with self.subTest(name):
                store = make()
                store.set("k", 5)
                updater, resume = self.start_paused_update(store)
                setter = self.start(lambda: store.set("k", 100))
                setter.join(PAUSE)
                resume.set()
                self.finish(updater, setter)
                self.assertIn(store.get("k"), (100, 101))

    def test_delete_during_an_update(self):
        for name, make in TIMED_STORES.items():
            with self.subTest(name):
                store = make(FakeClock())
                store.set("k", 5)
                updater, resume = self.start_paused_update(store)
                deleter = self.start(lambda: store.delete("k"))
                deleter.join(PAUSE)
                resume.set()
                self.finish(updater, deleter)
                self.assertIn(store.get("k"), (None, 1))

    def test_waiting_get_uses_the_time_of_its_turn(self):
        for name, make in TIMED_STORES.items():
            with self.subTest(name):
                clock = FakeClock()
                store = make(clock)
                store.set("k", 5, 10)
                updater, resume = self.start_paused_update(store)
                seen = []
                getter = self.start(lambda: seen.append(store.get("k")))
                getter.join(PAUSE)
                had_to_wait = getter.is_alive()
                clock.now = 10
                resume.set()
                self.finish(updater, getter)
                self.assertEqual(seen, [None] if had_to_wait else [5])

    def test_waiting_set_starts_its_life_at_its_turn(self):
        for name, make in TIMED_STORES.items():
            with self.subTest(name):
                clock = FakeClock()
                store = make(clock)
                updater, resume = self.start_paused_update(store)
                setter = self.start(lambda: store.set("k", 100, 10))
                setter.join(PAUSE)
                if not setter.is_alive():
                    self.fail("set must not finish inside an update of its key")
                clock.now = 7
                resume.set()
                self.finish(updater, setter)
                clock.now = 16
                self.assertEqual(store.get("k"), 100)
                clock.now = 17
                self.assertIsNone(store.get("k"))

    def check_fresh_write_survives(self, call):
        for name, make in TIMED_STORES.items():
            with self.subTest(name):
                reading, resume = threading.Event(), threading.Event()
                self.addCleanup(resume.set)
                now = [0]
                slow_thread = []

                def clock():
                    if threading.current_thread() in slow_thread:
                        reading.set()
                        resume.wait(WAIT)
                    return now[0]

                store = make(clock)
                store.set("k", "old", 10)
                now[0] = 10
                remover = threading.Thread(target=lambda: call(store), daemon=True)
                slow_thread.append(remover)
                remover.start()
                self.assertTrue(reading.wait(WAIT))
                setter = self.start(lambda: store.set("k", "new"))
                setter.join(PAUSE)
                resume.set()
                self.finish(remover, setter)
                self.assertEqual(store.get("k"), "new")

    def test_get_of_an_expired_key_keeps_a_fresh_write(self):
        self.check_fresh_write_survives(lambda store: store.get("k"))

    def test_cleanup_keeps_a_fresh_write(self):
        self.check_fresh_write_survives(lambda store: store.remove_expired())

    def test_fresh_write_survives_a_pause_at_any_key_lookup(self):
        slow_thread = []

        class Key:
            """All keys are equal. The slow thread pauses in one chosen hash call."""

            def __hash__(self):
                if threading.current_thread() in slow_thread:
                    calls.append(1)
                    if len(calls) == pause_at:
                        paused.set()
                        resume.wait(WAIT)
                return 7

            def __eq__(self, other):
                return isinstance(other, Key)

        for name, make in TIMED_STORES.items():
            for call in (lambda: store.get(key), lambda: store.remove_expired()):
                for pause_at in range(1, 5):
                    with self.subTest(name, pause_at=pause_at):
                        calls = []
                        paused, resume = threading.Event(), threading.Event()
                        self.addCleanup(resume.set)
                        clock = FakeClock()
                        store, key = make(clock), Key()
                        store.set(key, "old", 10)
                        clock.now = 10
                        remover = threading.Thread(target=call, daemon=True)
                        slow_thread[:] = [remover]
                        remover.start()
                        while remover.is_alive() and not paused.wait(0.001):
                            pass
                        setter = self.start(lambda: store.set(Key(), "new"))
                        setter.join(PAUSE)
                        resume.set()
                        self.finish(remover, setter)
                        self.assertEqual(store.get(Key()), "new")

    def check_other_keys_do_not_wait(self, busy_key, keys):
        store = ConcurrentTimedStore(8, FakeClock())
        updater, resume = self.start_paused_update(store, busy_key)
        done = []
        getters = [
            self.start(lambda key=key: done.append(store.get(key, key)))
            for key in keys
        ]
        limit = time.monotonic() + WAIT / 2  # The pause itself ends after WAIT.
        while len(done) < 32 and time.monotonic() < limit:
            time.sleep(0.005)
        finished_early = len(done)
        resume.set()
        self.finish(updater, *getters)
        # About 56 of the 64 calls should get through, so 32 leaves room for luck.
        self.assertGreaterEqual(finished_early, 32)

    def test_different_keys_rarely_wait(self):
        self.check_other_keys_do_not_wait(-1, range(64))

    def test_evenly_spaced_integer_keys_rarely_wait(self):
        self.check_other_keys_do_not_wait(0, range(8, 65 * 8, 8))


class CleanerTests(StressCase):
    def test_frees_entries_that_nobody_reads(self):
        for name, make in TIMED_STORES.items():
            with self.subTest(name):
                clock = FakeClock()
                store = make(clock)
                for key in range(100):
                    store.set(key, key, 1)
                store.set("stay", 1)
                with PeriodicCleaner(store, 0.005, batch=7):
                    time.sleep(0.03)
                    self.assertEqual(store.stored_count(), 101)
                    clock.now = 1
                    limit = time.monotonic() + WAIT
                    while store.stored_count() > 1 and time.monotonic() < limit:
                        time.sleep(0.005)
                self.assertEqual(store.stored_count(), 1)
                self.assertEqual(store.get("stay"), 1)

    def test_one_wake_up_frees_every_batch(self):
        clock = FakeClock()
        store = TimedKeyValueStore(clock)
        for key in range(100):
            store.set(key, key, 1)
        clock.now = 1
        # One batch per wake-up would need 20 seconds.
        with PeriodicCleaner(store, 0.2, batch=1):
            limit = time.monotonic() + WAIT
            while store.stored_count() and time.monotonic() < limit:
                time.sleep(0.01)
        self.assertEqual(store.stored_count(), 0)

    def test_no_cleanup_after_stop(self):
        clock = FakeClock()
        store = TimedKeyValueStore(clock)
        store.set("a", 1, 1)
        cleaner = PeriodicCleaner(store, 0.005)
        cleaner.start()
        cleaner.stop()
        cleaner.stop()
        clock.now = 1
        time.sleep(0.03)
        self.assertEqual(store.stored_count(), 1)

    def test_stop_does_not_wait_for_the_interval(self):
        cleaner = PeriodicCleaner(TimedKeyValueStore(), 3600)
        cleaner.start()
        with self.assertRaises(RuntimeError):
            cleaner.start()
        began = time.monotonic()
        cleaner.stop()
        self.assertLess(time.monotonic() - began, WAIT)

    def test_stop_without_start(self):
        PeriodicCleaner(TimedKeyValueStore(), 1).stop()

    def test_bad_arguments(self):
        store = TimedKeyValueStore()
        for bad in (0, -1, math.nan, math.inf, True, "1", 1e300):
            with self.assertRaises(ValueError):
                PeriodicCleaner(store, bad)
        for bad in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                PeriodicCleaner(store, 1, bad)

    def test_real_clock_with_readers_writers_and_cleaner(self):
        for name, make in TIMED_STORES.items():
            with self.subTest(name):
                store = make(time.monotonic)

                def work(index):
                    rng = random.Random(index)
                    for step in range(500):
                        key = rng.randrange(50)
                        store.set(key, (key, step), rng.choice((0.0005, 0.002, None)))
                        found = store.get(key, (key, None))
                        self.assertEqual(found[0], key)
                        if step % 50 == 0:
                            store.delete(key)

                with PeriodicCleaner(store, 0.0005, batch=5):
                    run_threads(6, work)
                for key in range(50):
                    store.set(key, "last")
                self.assertEqual(len(store), 50)


if __name__ == "__main__":
    unittest.main()

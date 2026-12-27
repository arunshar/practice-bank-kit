import math
import random
import sys
import threading
import time
import tracemalloc
import unittest

from solution import (
    BoundedTimedStore,
    KeyValueStore,
    PartitionedTimedStore,
    PeriodicCleaner,
    TimedKeyValueStore,
)

WAIT = 5  # Seconds after which a thread that should have ended counts as stuck.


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
    "partitioned": PartitionedTimedStore,
    "one part": lambda: PartitionedTimedStore(1),
    "bounded": lambda: BoundedTimedStore(5000),
}
TIMED_STORES = {
    "timed": TimedKeyValueStore,
    "partitioned": lambda clock: PartitionedTimedStore(4, clock),
    "bounded": lambda clock: BoundedTimedStore(1000, clock),
}


class StressCase(unittest.TestCase):
    def setUp(self):
        old = sys.getswitchinterval()
        self.addCleanup(sys.setswitchinterval, old)
        sys.setswitchinterval(1e-5)


class RequestedTests(StressCase):
    """The five tests that the source asks for."""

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
                store = PartitionedTimedStore(rng.randint(1, 5), clock)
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
                PartitionedTimedStore(bad)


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
                setter.join(0.1)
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
                deleter.join(0.1)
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
                getter.join(0.1)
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
                setter.join(0.1)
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
                setter.join(0.1)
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
                        setter.join(0.05)
                        resume.set()
                        self.finish(remover, setter)
                        self.assertEqual(store.get(Key()), "new")

    def check_other_keys_do_not_wait(self, busy_key, keys):
        store = PartitionedTimedStore(8, FakeClock())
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
        # With an even spread, about 56 of the 64 keys are outside the busy part.
        self.assertGreaterEqual(finished_early, 32)

    def test_different_parts_do_not_wait(self):
        self.check_other_keys_do_not_wait(-1, range(64))

    def test_evenly_spaced_integer_keys_use_many_parts(self):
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

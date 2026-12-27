import random
import threading
import time
import unittest
from unittest import mock

from solution import EagerShared, FirstPublishedShared, LazyShared, SimpleShared

WAIT = 5.0  # Upper limit for any wait, so a broken version fails and does not hang.
LAZY_KINDS = (SimpleShared, LazyShared, FirstPublishedShared)
ONCE_KINDS = (SimpleShared, LazyShared)


class Thing:
    """An object whose last field shows that its setup has finished."""

    def __init__(self, delay=0.0):
        self.ready = False
        if delay:
            time.sleep(delay)
        self.ready = True


class CountingFactory:
    """Fail for the first `failures` calls, then return new objects."""

    def __init__(self, failures=0, delay=0.0):
        self.failures = failures
        self.delay = delay
        self.calls = 0
        self.guard = threading.Lock()

    def __call__(self):
        with self.guard:
            self.calls += 1
            number = self.calls
        if number <= self.failures:
            raise OSError("not ready")
        return Thing(self.delay)


class CountingLock:
    """Wrap a real lock and count the acquire calls."""

    def __init__(self, real, counter):
        self._real = real
        self._counter = counter

    def acquire(self, *args, **kwargs):
        self._counter.append(threading.get_ident())  # list.append is thread-safe
        return self._real.acquire(*args, **kwargs)

    def release(self):
        self._real.release()

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *exc):
        self.release()

    def __getattr__(self, name):
        return getattr(self._real, name)


def build_with_counted_locks(kind, factory):
    """Construct kind(factory) so that every lock it makes is counted."""
    counter = []
    real_lock, real_rlock = threading.Lock, threading.RLock
    with mock.patch("threading.Lock", lambda: CountingLock(real_lock(), counter)), \
            mock.patch("threading.RLock", lambda: CountingLock(real_rlock(), counter)):
        return kind(factory), counter


def run_threads(count, work):
    """Start count threads together. Return one (kind, value) list per thread."""
    barrier = threading.Barrier(count)
    results = [[] for _ in range(count)]

    def body(index):
        barrier.wait(WAIT)
        work(index, results[index])

    threads = [threading.Thread(target=body, args=(i,), daemon=True) for i in range(count)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(WAIT)
    if any(t.is_alive() for t in threads):
        raise AssertionError("a thread did not finish")
    return results


def record(shared, out):
    try:
        out.append(("ok", shared.get_instance()))
    except OSError:
        out.append(("error", None))


class ReferenceShared:
    """Brute force: one lock around everything, plus a plain flag."""

    def __init__(self, factory):
        self.factory, self.made, self.value = factory, False, None
        self.lock = threading.Lock()

    def get_instance(self):
        with self.lock:
            if not self.made:
                self.value = self.factory()
                self.made = True
            return self.value


class Examples(unittest.TestCase):
    def test_example_1_creation_waits_for_first_call(self):
        for kind in LAZY_KINDS:
            with self.subTest(kind=kind.__name__):
                factory = CountingFactory()
                shared = kind(factory)
                self.assertEqual(factory.calls, 0)
                first = shared.get_instance()
                self.assertIs(shared.get_instance(), first)
                self.assertIs(shared.get_instance(), first)
                self.assertEqual(factory.calls, 1)

    def test_example_2_eight_threads_one_object(self):
        for kind in ONCE_KINDS:
            with self.subTest(kind=kind.__name__):
                factory = CountingFactory(delay=0.03)
                shared = kind(factory)
                results = run_threads(8, lambda i, out: record(shared, out))
                self.assertEqual(factory.calls, 1)
                self.assertEqual(len({id(r[0][1]) for r in results}), 1)
                self.assertTrue(all(r[0][1].ready for r in results))

    def test_example_3_failure_then_success(self):
        for kind in LAZY_KINDS:
            with self.subTest(kind=kind.__name__):
                factory = CountingFactory(failures=1)
                shared = kind(factory)
                with self.assertRaises(OSError):
                    shared.get_instance()
                first = shared.get_instance()
                self.assertIs(shared.get_instance(), first)
                self.assertEqual(factory.calls, 2)


class EdgeCases(unittest.TestCase):
    def test_none_and_falsy_results_are_kept(self):
        for kind in LAZY_KINDS + (EagerShared,):
            for result in (None, 0, "", False):
                with self.subTest(kind=kind.__name__, result=result):
                    calls = []
                    shared = kind(lambda: calls.append(1) or result)
                    for _ in range(3):
                        self.assertIs(shared.get_instance(), result)
                    self.assertEqual(len(calls), 1)

    def test_factory_must_be_callable(self):
        for kind in LAZY_KINDS + (EagerShared,):
            with self.subTest(kind=kind.__name__), self.assertRaises(TypeError):
                kind(42)
        with self.assertRaises(TypeError):
            FirstPublishedShared(Thing, on_discard=42)

    def test_two_holders_are_independent(self):
        for kind in LAZY_KINDS:
            with self.subTest(kind=kind.__name__):
                a, b = kind(Thing), kind(Thing)
                self.assertIsNot(a.get_instance(), b.get_instance())

    def test_factory_that_asks_for_itself(self):
        for kind in LAZY_KINDS:
            with self.subTest(kind=kind.__name__):
                holder = {}
                ask_itself = [True]

                def factory():
                    if ask_itself[0]:
                        holder["shared"].get_instance()
                    return Thing()

                shared = holder["shared"] = kind(factory)
                errors = []

                def work(_, out):
                    try:
                        shared.get_instance()
                    except RuntimeError as error:
                        errors.append(type(error))

                run_threads(1, work)
                self.assertEqual(errors, [RuntimeError])
                # The failed attempt must leave the holder usable.
                ask_itself[0] = False
                got = []
                run_threads(1, lambda _, out: got.append(shared.get_instance()))
                self.assertIs(shared.get_instance(), got[0])

    def test_factory_may_use_another_holder(self):
        for kind in LAZY_KINDS:
            with self.subTest(kind=kind.__name__):
                inner = kind(Thing)
                outer = kind(lambda: [inner.get_instance()])
                self.assertIs(outer.get_instance()[0], inner.get_instance())


class Concurrency(unittest.TestCase):
    def test_no_caller_returns_before_the_object_is_complete(self):
        for kind in ONCE_KINDS:
            with self.subTest(kind=kind.__name__):
                started, finish, second_done = (threading.Event() for _ in range(3))
                thing = Thing()
                thing.ready = False

                def factory():
                    started.set()
                    finish.wait(WAIT)
                    thing.ready = True
                    return thing

                shared = kind(factory)
                seen = []
                one = threading.Thread(target=shared.get_instance, daemon=True)

                def second():
                    seen.append(shared.get_instance().ready)
                    second_done.set()

                two = threading.Thread(target=second, daemon=True)
                one.start()
                self.assertTrue(started.wait(WAIT))
                two.start()
                self.assertFalse(second_done.wait(0.05))
                finish.set()
                one.join(WAIT)
                two.join(WAIT)
                self.assertEqual(seen, [True])

    def test_waiter_retries_after_a_failure(self):
        for kind in ONCE_KINDS:
            with self.subTest(kind=kind.__name__):
                factory = CountingFactory(failures=1)
                shared = kind(factory)
                results = run_threads(6, lambda i, out: record(shared, out))
                outcomes = [r[0] for r in results]
                self.assertEqual(sum(o[0] == "error" for o in outcomes), 1)
                self.assertEqual(len({id(o[1]) for o in outcomes if o[0] == "ok"}), 1)
                self.assertEqual(factory.calls, 2)

    def test_calls_after_creation_take_no_lock(self):
        for kind in (LazyShared, FirstPublishedShared, EagerShared):
            with self.subTest(kind=kind.__name__):
                shared, acquired = build_with_counted_locks(kind, Thing)
                shared.get_instance()
                before = len(acquired)
                run_threads(4, lambda i, out: [shared.get_instance() for _ in range(200)])
                self.assertEqual(len(acquired), before)

    def test_falsy_objects_also_take_no_lock_after_creation(self):
        for kind in (LazyShared, FirstPublishedShared):
            for result in (None, 0, ""):
                with self.subTest(kind=kind.__name__, result=result):
                    shared, acquired = build_with_counted_locks(kind, lambda r=result: r)
                    shared.get_instance()
                    before = len(acquired)
                    self.assertIs(shared.get_instance(), result)
                    self.assertEqual(len(acquired), before)

    def test_lock_count_is_at_most_threads_plus_failures(self):
        factory = CountingFactory(failures=3, delay=0.02)
        shared, acquired = build_with_counted_locks(LazyShared, factory)
        run_threads(8, lambda i, out: [record(shared, out) for _ in range(50)])
        self.assertGreaterEqual(len(acquired), 1)
        self.assertLessEqual(len(acquired), 8 + 3)


class Alternatives(unittest.TestCase):
    def test_eager_builds_at_construction(self):
        factory = CountingFactory()
        shared = EagerShared(factory)
        self.assertEqual(factory.calls, 1)
        results = run_threads(8, lambda i, out: record(shared, out))
        self.assertEqual(len({id(r[0][1]) for r in results}), 1)
        self.assertEqual(factory.calls, 1)
        with self.assertRaises(OSError):
            EagerShared(CountingFactory(failures=1))

    def test_first_published_keeps_one_and_discards_the_rest(self):
        count = 5
        everyone_inside = threading.Barrier(count)
        built, discarded = [], []

        def factory():
            thing = Thing()
            built.append(thing)
            everyone_inside.wait(WAIT)  # Forces all threads to build together.
            return thing

        shared = FirstPublishedShared(factory, on_discard=discarded.append)
        results = run_threads(count, lambda i, out: record(shared, out))
        kept = shared.get_instance()
        self.assertEqual(len(built), count)
        self.assertTrue(all(r[0][1] is kept for r in results))
        self.assertEqual({id(x) for x in discarded},
                         {id(x) for x in built} - {id(kept)})
        self.assertEqual(len(discarded), count - 1)

    def test_first_published_does_not_wait_for_a_slow_factory(self):
        slow_started, release = threading.Event(), threading.Event()
        discarded = []
        first_call = [True]

        def factory():
            if first_call[0]:
                first_call[0] = False
                slow_started.set()
                release.wait(WAIT)
                return "slow"
            return "fast"

        shared = FirstPublishedShared(factory, on_discard=discarded.append)
        slow_result = []
        slow = threading.Thread(
            target=lambda: slow_result.append(shared.get_instance()), daemon=True)
        slow.start()
        self.assertTrue(slow_started.wait(WAIT))
        begun = time.monotonic()
        self.assertEqual(shared.get_instance(), "fast")
        self.assertLess(time.monotonic() - begun, WAIT / 2)
        release.set()
        slow.join(WAIT)
        self.assertEqual(slow_result, ["fast"])
        self.assertEqual(discarded, ["slow"])


    def test_kept_object_is_never_discarded(self):
        # Every run of the factory returns one existing object.
        for only in (Thing(), None, 0):
            count = 4
            everyone_inside = threading.Barrier(count)
            discarded = []

            def factory(only=only, barrier=everyone_inside):
                barrier.wait(WAIT)
                return only

            shared = FirstPublishedShared(factory, on_discard=discarded.append)
            results = run_threads(count, lambda i, out: record(shared, out))
            self.assertTrue(all(r == [("ok", only)] for r in results))
            self.assertEqual(discarded, [])

    def test_factory_that_returns_an_exception_object_or_itself(self):
        for kind in LAZY_KINDS:
            with self.subTest(kind=kind.__name__):
                error = OSError("a value, not a failure")
                self.assertIs(kind(lambda: error).get_instance(), error)
                self.assertIs(kind(Thing).get_instance().ready, True)
                self.assertIs(kind(lambda k=kind: k).get_instance(), kind)


class RandomizedAgainstReference(unittest.TestCase):
    @staticmethod
    def summary(kind, threads, calls, failures, delay):
        """Return (errors, successes, distinct objects, factory calls)."""
        factory = CountingFactory(failures, delay)
        shared = kind(factory)

        def work(_, out):
            for _ in range(calls):
                record(shared, out)

        flat = [x for r in run_threads(threads, work) for x in r]
        good = [value for status, value in flat if status == "ok"]
        assert all(value.ready for value in good)
        return (len(flat) - len(good), len(good), len({id(v) for v in good}),
                factory.calls)

    def test_random_schedules(self):
        rng = random.Random(25)
        for trial in range(120):
            threads = rng.randint(1, 8)
            calls = rng.randint(1, 5)
            failures = rng.choice([0, 0, 1, 2, 5, threads * calls])
            delay = rng.choice([0.0, 0.0, 0.001])
            case = (threads, calls, failures, delay)
            expected = self.summary(ReferenceShared, *case)
            with self.subTest(trial=trial, case=case):
                self.assertEqual(self.summary(LazyShared, *case), expected)
                self.assertEqual(self.summary(SimpleShared, *case), expected)
                errors, _, distinct, made = self.summary(FirstPublishedShared, *case)
                self.assertEqual(errors, expected[0])
                self.assertEqual(distinct, expected[2])
                self.assertLessEqual(made, failures + threads)


if __name__ == "__main__":
    unittest.main()

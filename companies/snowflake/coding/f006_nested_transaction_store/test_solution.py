import os
import random
import shutil
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest import mock

from solution import (
    ConflictError,
    DeepNestingKeyValueStore,
    DiskKeyValueStore,
    KeyValueStore,
    NoTransactionError,
    ThreadSafeKeyValueStore,
)

STORES = (KeyValueStore, DeepNestingKeyValueStore, ThreadSafeKeyValueStore)
KEYS = ("a", "b", "c", "d")


class FullCopyModel:
    """Brute force: begin copies everything, so rollback is a plain swap."""

    def __init__(self):
        self.now, self.saved = {}, []

    def get(self, key):
        return self.now.get(key)

    def set(self, key, value):
        self.now[key] = value

    def delete(self, key):
        self.now.pop(key, None)

    def begin(self):
        self.saved.append(dict(self.now))

    def commit(self):
        self.saved.pop()

    def rollback(self):
        self.now = self.saved.pop()


class ReplayModel:
    """Brute force for threads: keep raw write lists and replay them for every read."""

    def __init__(self, workers):
        self.shared = []
        self.open = [[] for _ in range(workers)]

    def get(self, worker, key):
        value = None
        for log in [self.shared, *self.open[worker]]:
            for written, new in log:
                if written == key:
                    value = new
        return value

    def write(self, worker, key, value):
        (self.open[worker][-1] if self.open[worker] else self.shared).append((key, value))

    def commit(self, worker):
        log = self.open[worker].pop()
        (self.open[worker][-1] if self.open[worker] else self.shared).extend(log)


class CountingKey(str):
    """A str that counts how often a dict asks for its hash."""

    calls = 0

    def __hash__(self):
        CountingKey.calls += 1
        return super().__hash__()


def hashes_used(action):
    before = CountingKey.calls
    action()
    return CountingKey.calls - before


def run_threads(test, targets, timeout=8):
    """Run every target in its own thread. Fail on an exception or on a hang."""
    errors = []

    def guarded(target):
        try:
            target()
        except BaseException as error:  # noqa: BLE001
            errors.append(error)

    threads = [threading.Thread(target=guarded, args=(t,), daemon=True) for t in targets]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout)
    test.assertFalse(any(t.is_alive() for t in threads), "a thread did not finish")
    test.assertEqual(errors, [])


class ContractTests(unittest.TestCase):
    """Every store must follow the same single-caller contract."""

    def each(self):
        for cls in STORES:
            with self.subTest(store=cls.__name__):
                yield cls()

    def test_source_example(self):
        for kv in self.each():
            kv.set("a", 1)
            kv.begin()
            kv.set("a", 2)
            self.assertEqual(kv.get("a"), 2)
            kv.begin()
            kv.set("a", 3)
            kv.rollback()
            self.assertEqual(kv.get("a"), 2)
            kv.commit()
            self.assertEqual(kv.get("a"), 2)

    def test_delete_then_rollback_and_commit(self):
        for kv in self.each():
            kv.set("a", 1)
            kv.begin()
            kv.delete("a")
            self.assertIsNone(kv.get("a"))
            kv.begin()
            self.assertIsNone(kv.get("a"))
            kv.set("a", 5)
            self.assertEqual(kv.get("a"), 5)
            kv.rollback()
            self.assertIsNone(kv.get("a"))
            kv.rollback()
            self.assertEqual(kv.get("a"), 1)
            kv.begin()
            kv.delete("a")
            kv.commit()
            self.assertIsNone(kv.get("a"))

    def test_nested_delete_commits_through_parent(self):
        for kv in self.each():
            kv.set("a", 1)
            kv.begin()
            kv.set("a", 2)
            kv.begin()
            kv.delete("a")
            kv.commit()
            self.assertIsNone(kv.get("a"))
            kv.commit()
            self.assertIsNone(kv.get("a"))

    def test_parent_rollback_undoes_committed_child(self):
        for kv in self.each():
            kv.set("a", 1)
            kv.begin()
            kv.begin()
            kv.set("a", 2)
            kv.set("new", 3)
            kv.commit()
            self.assertEqual((kv.get("a"), kv.get("new")), (2, 3))
            kv.rollback()
            self.assertEqual((kv.get("a"), kv.get("new")), (1, None))

    def test_rollback_after_sibling_commit(self):
        for kv in self.each():
            kv.set("a", 0)
            kv.begin()
            kv.begin()
            kv.set("a", 1)
            kv.commit()
            kv.begin()
            kv.set("a", 2)
            kv.set("b", 2)
            kv.rollback()
            self.assertEqual((kv.get("a"), kv.get("b")), (1, None))
            kv.commit()
            self.assertEqual(kv.get("a"), 1)

    def test_commit_and_rollback_need_a_transaction(self):
        for kv in self.each():
            kv.set("a", 1)
            for _ in range(2):
                self.assertRaises(NoTransactionError, kv.commit)
                self.assertRaises(NoTransactionError, kv.rollback)
            kv.begin()
            kv.commit()
            self.assertRaises(NoTransactionError, kv.rollback)
            self.assertEqual(kv.get("a"), 1)

    def test_missing_keys_and_falsy_values(self):
        for kv in self.each():
            kv.delete("nope")
            self.assertIsNone(kv.get("nope"))
            kv.set("", "empty key")
            self.assertEqual(kv.get(""), "empty key")
            for value in (0, "", False, None, []):
                kv.set("v", "old")
                kv.begin()
                kv.delete("nope")
                kv.set("v", value)
                self.assertIs(kv.get("v"), value)
                kv.commit()
                self.assertIs(kv.get("v"), value)

    def test_non_string_key_is_rejected(self):
        for kv in self.each():
            for bad in (1, None, b"a", ("a",)):
                self.assertRaises(TypeError, kv.get, bad)
                self.assertRaises(TypeError, kv.set, bad, 1)
                self.assertRaises(TypeError, kv.delete, bad)

    def test_very_deep_nesting(self):
        depth = 5000
        for kv in self.each():
            kv.set("a", -1)
            for level in range(depth):
                kv.begin()
                kv.set("a", level)
            kv.rollback()
            self.assertEqual(kv.get("a"), depth - 2)
            for _ in range(depth - 1):
                kv.commit()
            self.assertEqual(kv.get("a"), depth - 2)
            self.assertRaises(NoTransactionError, kv.commit)

    def test_random_scripts_match_full_copies(self):
        for cls in STORES:
            rng = random.Random(6)
            for script in range(250):
                kv, model, trace = cls(), FullCopyModel(), []
                for step in range(60):
                    name = rng.choice(("set", "set", "delete", "begin", "commit", "rollback"))
                    if name in ("commit", "rollback") and not model.saved:
                        self.assertRaises(NoTransactionError, getattr(kv, name))
                        continue
                    args = ()
                    if name in ("set", "delete"):
                        args = (rng.choice(KEYS),)
                    if name == "set":
                        args += (rng.choice((None, 0, step)),)
                    getattr(kv, name)(*args)
                    getattr(model, name)(*args)
                    trace.append((name, *args))
                    self.assertEqual(
                        [kv.get(k) for k in KEYS],
                        [model.get(k) for k in KEYS],
                        (cls.__name__, trace),
                    )


class CostTests(unittest.TestCase):
    """Costs are counted in hash calls, so no test depends on a clock."""

    def test_single_transaction_cost_does_not_depend_on_size(self):
        for cls in STORES:
            with self.subTest(store=cls.__name__):
                costs = []
                for size in (10, 5000):
                    kv, key = cls(), CountingKey("k")
                    for i in range(size):
                        kv.set(f"x{i}", i)
                    kv.set(key, 1)
                    kv.begin()
                    costs.append(
                        [
                            hashes_used(lambda: kv.get(key)),
                            hashes_used(lambda: kv.set(key, 2)),
                            hashes_used(lambda: kv.delete(key)),
                        ]
                    )
                self.assertEqual(costs[0], costs[1])
                self.assertLessEqual(max(costs[0]), 6)

    def test_get_cost_does_not_grow_with_depth(self):
        kv, key = DeepNestingKeyValueStore(), CountingKey("k")
        kv.set(key, 1)
        flat = hashes_used(lambda: kv.get(key))
        for level in range(400):
            kv.begin()
            kv.set("other", level)
        self.assertEqual(kv.get(key), 1)
        self.assertEqual(hashes_used(lambda: kv.get(key)), flat)


class ThreadTests(unittest.TestCase):
    def setUp(self):
        # Two one-thread pools let a test choose the exact order of steps in two threads.
        self.pools = [ThreadPoolExecutor(1), ThreadPoolExecutor(1)]
        interval = sys.getswitchinterval()
        self.addCleanup(sys.setswitchinterval, interval)
        for pool in self.pools:
            self.addCleanup(pool.shutdown)

    def on(self, worker, method, *args):
        return self.pools[worker].submit(method, *args).result(timeout=5)

    def test_uncommitted_changes_are_private(self):
        kv = ThreadSafeKeyValueStore()
        kv.set("a", 1)
        self.on(0, kv.begin)
        self.on(1, kv.begin)
        self.on(0, kv.set, "a", 2)
        self.on(1, kv.delete, "a")
        self.assertEqual(self.on(0, kv.get, "a"), 2)
        self.assertIsNone(self.on(1, kv.get, "a"))
        self.assertEqual(kv.get("a"), 1)
        self.assertRaises(NoTransactionError, kv.commit)
        self.on(0, kv.begin)
        self.on(0, kv.set, "b", 7)
        self.on(0, kv.commit)  # The inner commit must stay private.
        self.assertIsNone(kv.get("b"))
        self.on(0, kv.commit)
        self.assertEqual((kv.get("a"), kv.get("b")), (2, 7))
        self.assertIsNone(self.on(1, kv.get, "a"))
        self.on(1, kv.rollback)
        self.assertEqual(self.on(1, kv.get, "a"), 2)

    def test_last_commit_wins_by_default(self):
        kv = ThreadSafeKeyValueStore()
        for worker in (0, 1):
            self.on(worker, kv.begin)
            self.on(worker, kv.get, "a")
            self.on(worker, kv.set, "a", worker)
        self.on(1, kv.commit)
        self.on(0, kv.commit)
        self.assertEqual(kv.get("a"), 0)

    def test_random_interleavings_match_replay(self):
        rng = random.Random(60)
        for _ in range(25):
            kv, model = ThreadSafeKeyValueStore(), ReplayModel(2)
            for step in range(40):
                worker = rng.randrange(2)
                name = rng.choice(("set", "set", "delete", "begin", "commit", "rollback"))
                key = rng.choice(KEYS)
                if name == "set":
                    self.on(worker, kv.set, key, step)
                    model.write(worker, key, step)
                elif name == "delete":
                    self.on(worker, kv.delete, key)
                    model.write(worker, key, None)
                elif name == "begin":
                    self.on(worker, kv.begin)
                    model.open[worker].append([])
                elif not model.open[worker]:
                    with self.assertRaises(NoTransactionError):
                        self.on(worker, getattr(kv, name))
                else:
                    self.on(worker, getattr(kv, name))
                    model.commit(worker) if name == "commit" else model.open[worker].pop()
                for w in (0, 1):
                    seen = self.on(w, lambda: [kv.get(k) for k in KEYS])
                    self.assertEqual(seen, [model.get(w, k) for k in KEYS])

    def test_conflict_is_reported_and_transaction_is_discarded(self):
        kv = ThreadSafeKeyValueStore(detect_conflicts=True)
        kv.set("a", 1)
        self.on(0, kv.begin)
        self.assertEqual(self.on(0, kv.get, "a"), 1)
        self.on(0, kv.set, "a", 10)
        self.on(0, kv.set, "b", 10)
        self.on(1, kv.set, "a", 2)
        with self.assertRaises(ConflictError):
            self.on(0, kv.commit)
        self.assertEqual((kv.get("a"), kv.get("b")), (2, None))
        with self.assertRaises(NoTransactionError):
            self.on(0, kv.rollback)
        self.on(0, kv.begin)  # A retry starts clean.
        self.assertEqual(self.on(0, kv.get, "a"), 2)
        self.on(0, kv.set, "a", 20)
        self.on(0, kv.commit)
        self.assertEqual(kv.get("a"), 20)

    def test_conflict_rules_for_missing_keys_blind_writes_and_inner_rollback(self):
        kv = ThreadSafeKeyValueStore(detect_conflicts=True)
        self.on(0, kv.begin)
        self.on(0, kv.get, "new")  # Reading a missing key counts as a read.
        self.on(1, kv.set, "new", 1)
        with self.assertRaises(ConflictError):
            self.on(0, kv.commit)

        self.on(0, kv.begin)
        self.on(0, kv.set, "x", 1)  # A write without a read cannot conflict.
        self.on(0, kv.get, "x")
        self.on(1, kv.set, "x", 2)
        self.on(0, kv.commit)
        self.assertEqual(kv.get("x"), 1)

        self.on(0, kv.begin)
        self.on(0, kv.begin)
        self.on(0, kv.get, "x")
        self.on(0, kv.rollback)  # The outer code may still have used what the inner one read.
        self.on(1, kv.delete, "x")
        with self.assertRaises(ConflictError):
            self.on(0, kv.commit)

        self.on(0, kv.begin)
        self.on(0, kv.get, "x")
        self.on(0, kv.rollback)
        self.on(1, kv.set, "x", 9)
        self.on(0, kv.begin)  # Reads of a finished transaction are forgotten.
        self.on(0, kv.commit)

    def test_commit_becomes_visible_all_at_once(self):
        sys.setswitchinterval(1e-6)
        kv = ThreadSafeKeyValueStore()
        names = [f"k{i}" for i in range(60)]
        for name in names:
            kv.set(name, 0)
        done = threading.Event()

        def writer():
            try:
                for round_number in range(1, 400):
                    kv.begin()
                    for name in names:
                        kv.set(name, round_number)
                    kv.commit()
            finally:
                done.set()

        def reader(first, second):
            while not done.is_set():
                earlier = kv.get(first)
                self.assertGreaterEqual(kv.get(second), earlier)

        run_threads(
            self,
            [writer, lambda: reader(names[0], names[-1]), lambda: reader(names[-1], names[0])],
        )

    def test_concurrent_counters_lose_no_update(self):
        sys.setswitchinterval(1e-6)
        kv = ThreadSafeKeyValueStore(detect_conflicts=True)

        def add_many():
            for _ in range(150):
                while True:
                    kv.begin()
                    kv.set("n", (kv.get("n") or 0) + 1)
                    try:
                        kv.commit()
                        break
                    except ConflictError:
                        pass

        run_threads(self, [add_many] * 4)
        self.assertEqual(kv.get("n"), 600)


class SimulatedCrash(BaseException):
    """The process dies here. After it, no file operation of this process has any effect."""


class DiskTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def open(self):
        return DiskKeyValueStore(self.directory)

    def test_basic_operations_survive_reopening(self):
        kv = self.open()
        self.assertIsNone(kv.get("a"))
        kv.delete("a")
        blob = bytes(range(256)) * 2000
        kv.set("a", blob)
        kv.set("../odd/key", b"")
        kv.set("gone", b"x")
        kv.delete("gone")
        for store in (kv, self.open()):
            self.assertEqual(store.get("a"), blob)
            self.assertEqual(store.get("../odd/key"), b"")
            self.assertIsNone(store.get("gone"))

    def test_batch_and_validation(self):
        kv = self.open()
        kv.set("a", b"1")
        kv.commit_batch({})
        kv.commit_batch({"a": None, "b": b"2"})
        self.assertEqual((kv.get("a"), kv.get("b")), (None, b"2"))
        for bad in ({"c": b"3", 4: b"4"}, {"c": b"3", "d": "text"}):
            self.assertRaises(TypeError, kv.commit_batch, bad)
            self.assertIsNone(kv.get("c"))
        self.assertRaises(TypeError, kv.set, "b", None)
        self.assertRaises(TypeError, kv.get, 1)
        self.assertEqual(kv.get("b"), b"2")

    def test_update_rules(self):
        kv = self.open()
        kv.update("a", lambda old: b"first" if old is None else b"wrong")
        kv.update("a", lambda old: old + b"!")
        self.assertEqual(kv.get("a"), b"first!")
        with self.assertRaises(ZeroDivisionError):
            kv.update("a", lambda old: 1 // 0)
        self.assertRaises(TypeError, kv.update, "a", lambda old: "text")
        self.assertEqual(kv.get("a"), b"first!")
        kv.update("a", lambda old: None)
        self.assertIsNone(kv.get("a"))

    def fail_at_every_step(self, function, error):
        """Fail the n-th call of an os function for n = 1, 2, ... and check the state after it."""
        old = {"a": b"old-a", "b": b"old-b", "c": None}
        new = {"a": b"new-a", "b": None, "c": b"new-c"}
        outcomes = []
        for fail_at in range(1, 40):
            self.open().commit_batch(old)
            kv, calls, dead = self.open(), 0, False

            def wrap(name):
                real = getattr(os, name)

                def flaky(*args, **kwargs):
                    nonlocal calls, dead
                    calls += name == function
                    if dead or (name == function and calls == fail_at):
                        dead = error is SimulatedCrash
                        raise error("injected")
                    return real(*args, **kwargs)

                return mock.patch(f"os.{name}", flaky)

            failed = False
            with wrap("replace"), wrap("fsync"), wrap("unlink"):
                try:
                    kv.commit_batch(new)
                except error:
                    failed = True
            if not failed:
                self.assertEqual({k: kv.get(k) for k in new}, new)
                return outcomes
            if error is OSError:  # The process lives on. It shows a whole state or refuses.
                try:
                    self.assertIn({k: kv.get(k) for k in new}, (old, new))
                except RuntimeError:
                    self.assertRaises(RuntimeError, kv.set, "a", b"later")
            reopened = self.open()
            state = {k: reopened.get(k) for k in new}
            self.assertIn(state, (old, new), f"{function} failed at call {fail_at}")
            outcomes.append(state == new)
        self.fail("the commit never succeeded")

    def test_commit_is_all_or_nothing_when_a_step_fails(self):
        for function in ("replace", "fsync", "unlink"):
            for error in (OSError, SimulatedCrash):
                with self.subTest(function=function, error=error.__name__):
                    outcomes = self.fail_at_every_step(function, error)
                    self.assertTrue(outcomes)
                    # Early failures keep the old state. Late failures are finished on reopening.
                    self.assertEqual(outcomes, sorted(outcomes))
                    self.assertTrue(outcomes[-1])
                    if function != "unlink":
                        self.assertFalse(outcomes[0])

    def test_failed_commit_leaves_store_usable(self):
        kv = self.open()
        kv.set("a", b"1")
        with mock.patch("os.fsync", side_effect=OSError("disk full")):
            self.assertRaises(OSError, kv.set, "a", b"2")
        self.assertEqual(kv.get("a"), b"1")
        kv.set("a", b"3")
        self.assertEqual(kv.get("a"), b"3")

    def test_early_failure_does_not_hide_a_late_failure_of_another_thread(self):
        kv = self.open()
        kv.commit_batch({"a": b"0", "b": b"0", "c": b"0"})
        real_fsync, real_replace = os.fsync, os.replace
        main, moved = threading.current_thread(), []

        def replace(source, target):
            if os.path.basename(os.path.dirname(target)) == "data":
                moved.append(target)
                if len(moved) == 2:  # One key is new now, and the other one is still old.
                    raise OSError("injected late failure")
            return real_replace(source, target)

        def other_thread():
            self.assertRaises(OSError, kv.commit_batch, {"b": b"1", "c": b"1"})

        def fsync(descriptor):
            if threading.current_thread() is main:
                run_threads(self, [other_thread])
                raise OSError("injected early failure")
            return real_fsync(descriptor)

        with mock.patch("os.fsync", fsync), mock.patch("os.replace", replace):
            self.assertRaises(OSError, kv.set, "a", b"1")
        for key in ("b", "c"):
            self.assertRaises(RuntimeError, kv.get, key)
        reopened = self.open()
        self.assertEqual([reopened.get(k) for k in "abc"], [b"0", b"1", b"1"])

    def test_unusual_keys_on_disk(self):
        kv = self.open()
        keys = ["", "k" * 5000, "\u0663", "\ud800", "a\x00b", "A", "a"]
        kv.commit_batch({key: str(i).encode() for i, key in enumerate(keys)})
        reopened = self.open()
        self.assertEqual([reopened.get(k) for k in keys], [str(i).encode() for i in range(7)])

    def test_updates_of_one_key_do_not_overlap(self):
        interval = sys.getswitchinterval()
        self.addCleanup(sys.setswitchinterval, interval)
        sys.setswitchinterval(1e-5)
        kv = self.open()

        def add_many():
            for _ in range(15):
                kv.update("n", lambda old: str(int(old or b"0") + 1).encode())

        run_threads(self, [add_many] * 4)
        self.assertEqual(kv.get("n"), b"60")

    def test_a_slow_update_blocks_only_its_own_key(self):
        kv = self.open()
        kv.set("slow", b"old")
        entered, release = threading.Event(), threading.Event()

        def change(old):
            entered.set()
            release.wait(5)
            return b"new"

        with ThreadPoolExecutor(3) as pool:
            slow = pool.submit(kv.update, "slow", change)
            try:
                self.assertTrue(entered.wait(5))
                pool.submit(kv.set, "other", b"1").result(timeout=2)
                blocked = pool.submit(kv.get, "slow")
                with self.assertRaises(TimeoutError):
                    blocked.result(timeout=0.1)
            finally:
                release.set()
            slow.result(timeout=5)
            self.assertEqual(blocked.result(timeout=5), b"new")

    def test_batches_with_opposite_key_order_do_not_deadlock(self):
        interval = sys.getswitchinterval()
        self.addCleanup(sys.setswitchinterval, interval)
        sys.setswitchinterval(1e-6)
        kv = self.open()
        names = [f"k{i}" for i in range(80)]

        def commit(keys, value):
            for _ in range(40):  # Deletes of missing keys take the locks but write no blobs.
                kv.commit_batch(dict.fromkeys(keys))
            kv.commit_batch({keys[0]: value, keys[-1]: value})

        run_threads(self, [lambda: commit(names, b"1"), lambda: commit(names[::-1], b"2")], 5)
        self.assertIsNotNone(kv.get(names[0]))
        self.assertEqual(kv.get(names[0]), kv.get(names[-1]))


if __name__ == "__main__":
    unittest.main()
